"""Tests for the Qolsys Panel integration setup."""

import asyncio
from collections.abc import Callable, Generator
import logging
from unittest.mock import AsyncMock, MagicMock, patch

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)
from qolsys_controller.enum_qolsys import ControllerState, QolsysNotification
from qolsys_controller.errors import QolsysConfigError, QolsysMqttError, QolsysSslError

from custom_components.qolsys_panel import (
    _DEVICE_CHANGE_NOTIFICATIONS,
    _RELOAD_COOLDOWN_SECONDS,
    _async_remove_stale_devices,
    async_migrate_entry,
    async_remove_config_entry_device,
)
from custom_components.qolsys_panel.const import (
    CONF_PLUGIN_IP,
    DOMAIN,
    OPTION_ARM_CODE,
    OPTION_DISARM_CODE,
    OPTION_MQTT_COMMAND_TIMEOUT,
    OPTION_MQTT_QOS,
    OPTION_MQTT_TIMEOUT,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr

LOST_MESSAGE = "Connection to Qolsys Panel lost, reconnecting"
RESTORED_MESSAGE = "Connection to Qolsys Panel restored"


async def _block_forever(*_args, **_kwargs) -> None:
    """Simulate a controller call that never completes (blocks until cancelled)."""
    await asyncio.Event().wait()


class _FakeRunForever:
    """Stand-in for run_forever that runs until cancelled, counting both."""

    def __init__(self) -> None:
        self.started = 0
        self.cancelled = 0

    async def run(self, *_args, **_kwargs) -> None:
        self.started += 1
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            self.cancelled += 1
            raise


@pytest.fixture(autouse=True)
def _zeroconf(mock_async_zeroconf: MagicMock) -> None:
    """Mock zeroconf: the integration manifest depends on it."""


@pytest.fixture
def mock_controller() -> Generator[MagicMock]:
    """Mock the qolsys_controller used by async_setup_entry."""
    controller = MagicMock()
    controller.run_forever = AsyncMock()
    controller.wait_until_connected = AsyncMock()
    controller.stop = AsyncMock()
    controller.controller_state = ControllerState.CONNECTED
    controller.panel.HARDWARE_VERSION = "IQ Panel 4"

    with (
        patch(
            "custom_components.qolsys_panel.qolsys_controller",
            return_value=controller,
        ),
        patch(
            "custom_components.qolsys_panel.get_local_ip",
            return_value="192.168.1.2",
        ),
        patch("custom_components.qolsys_panel.PLATFORMS", []),
    ):
        yield controller


def _get_status_callback(controller: MagicMock):
    """Return the PANEL_STATUS_UPDATE callback registered during setup."""
    callbacks = [
        call.args[1]
        for call in controller.state.register.call_args_list
        if call.args[0] is QolsysNotification.PANEL_STATUS_UPDATE
    ]
    assert len(callbacks) == 1
    return callbacks[0]


async def test_setup_keeps_controller_mqtt_defaults(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_controller: MagicMock,
):
    """Without advanced options the controller's MQTT settings are untouched."""
    mock_controller.settings.mqtt_qos = 0
    mock_controller.settings.mqtt_timeout = 30
    mock_controller.settings.mqtt_command_timeout = 30

    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_controller.settings.mqtt_qos == 0
    assert mock_controller.settings.mqtt_timeout == 30
    assert mock_controller.settings.mqtt_command_timeout == 30


async def test_setup_applies_advanced_mqtt_options(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_controller: MagicMock,
):
    """Advanced options are passed to the controller settings."""
    mock_config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        mock_config_entry,
        options={
            OPTION_MQTT_QOS: 2,
            OPTION_MQTT_TIMEOUT: 60,
            OPTION_MQTT_COMMAND_TIMEOUT: 45,
        },
    )
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_controller.settings.mqtt_qos == 2
    assert mock_controller.settings.mqtt_timeout == 60
    assert mock_controller.settings.mqtt_command_timeout == 45


@pytest.mark.parametrize(
    ("stored", "expected"),
    [(None, "192.168.1.2"), ("10.0.20.2", "10.0.20.2")],
)
async def test_setup_plugin_ip(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_controller: MagicMock,
    stored: str | None,
    expected: str,
):
    """A stored plugin IP is used; legacy entries without one auto-detect it."""
    mock_config_entry.add_to_hass(hass)
    if stored is not None:
        hass.config_entries.async_update_entry(
            mock_config_entry, data={**mock_config_entry.data, CONF_PLUGIN_IP: stored}
        )
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_controller.settings.plugin_ip == expected


async def test_log_when_unavailable(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_controller: MagicMock,
    caplog: pytest.LogCaptureFixture,
):
    """Test the connection loss is logged once and the recovery once."""
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_config_entry.state is ConfigEntryState.LOADED

    status_callback = _get_status_callback(mock_controller)
    caplog.set_level(logging.INFO)
    caplog.clear()

    # Connection lost: logged once, repeated reconnect attempts stay silent
    mock_controller.controller_state = ControllerState.RECONNECTING
    status_callback()
    status_callback()
    await hass.async_block_till_done()
    assert caplog.text.count(LOST_MESSAGE) == 1
    assert RESTORED_MESSAGE not in caplog.text

    # Connection restored: logged once
    mock_controller.controller_state = ControllerState.CONNECTED
    status_callback()
    status_callback()
    await hass.async_block_till_done()
    assert caplog.text.count(LOST_MESSAGE) == 1
    assert caplog.text.count(RESTORED_MESSAGE) == 1


async def test_no_log_on_shutdown(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_controller: MagicMock,
    caplog: pytest.LogCaptureFixture,
):
    """Test an intentional shutdown is not logged as a lost connection."""
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    status_callback = _get_status_callback(mock_controller)
    caplog.set_level(logging.INFO)
    caplog.clear()

    mock_controller.controller_state = ControllerState.SHUTTING_DOWN
    status_callback()
    await hass.async_block_till_done()
    assert LOST_MESSAGE not in caplog.text


async def test_unload_unregisters_connection_logger(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_controller: MagicMock,
):
    """Test unloading the entry cancels the controller and unregisters."""
    run_forever = _FakeRunForever()
    mock_controller.run_forever.side_effect = run_forever.run
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    status_callback = _get_status_callback(mock_controller)

    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.NOT_LOADED
    assert run_forever.cancelled == 1
    # stop() can hang while the controller is waiting to reconnect.
    mock_controller.stop.assert_not_awaited()
    mock_controller.state.unregister.assert_any_call(
        QolsysNotification.PANEL_STATUS_UPDATE, status_callback
    )


def _get_device_change_callbacks(
    controller: MagicMock,
) -> dict[QolsysNotification, Callable[[], None]]:
    """Return the add/delete callbacks registered during setup, by notification."""
    return {
        call.args[0]: call.args[1]
        for call in controller.state.register.call_args_list
        if call.args[0] in _DEVICE_CHANGE_NOTIFICATIONS
    }


@pytest.mark.parametrize("notification", _DEVICE_CHANGE_NOTIFICATIONS)
async def test_device_change_reloads_entry(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_controller: MagicMock,
    freezer: FrozenDateTimeFactory,
    notification: QolsysNotification,
) -> None:
    """A device added to or deleted from the panel reloads the entry."""
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    callbacks = _get_device_change_callbacks(mock_controller)
    assert callbacks.keys() == set(_DEVICE_CHANGE_NOTIFICATIONS)

    with patch.object(hass.config_entries, "async_schedule_reload") as mock_reload:
        callbacks[notification]()
        await hass.async_block_till_done()
        mock_reload.assert_not_called()

        freezer.tick(_RELOAD_COOLDOWN_SECONDS)
        async_fire_time_changed(hass)
        await hass.async_block_till_done()

    mock_reload.assert_called_once_with(mock_config_entry.entry_id)


async def test_device_change_burst_reloads_once(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_controller: MagicMock,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A burst of add/delete notifications is coalesced into one reload."""
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    callbacks = _get_device_change_callbacks(mock_controller)

    with patch.object(hass.config_entries, "async_schedule_reload") as mock_reload:
        for callback in callbacks.values():
            callback()
        freezer.tick(_RELOAD_COOLDOWN_SECONDS)
        async_fire_time_changed(hass)
        await hass.async_block_till_done()

    mock_reload.assert_called_once_with(mock_config_entry.entry_id)


async def test_device_change_reload_end_to_end(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_controller: MagicMock,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The scheduled reload restarts the controller and the entry comes back."""
    run_forever = _FakeRunForever()
    mock_controller.run_forever.side_effect = run_forever.run
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    _get_device_change_callbacks(mock_controller)[QolsysNotification.ZONE_ADD]()
    freezer.tick(_RELOAD_COOLDOWN_SECONDS)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.LOADED
    assert run_forever.started == 2
    assert run_forever.cancelled == 1


async def test_unload_unregisters_device_change_listener(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_controller: MagicMock,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Unloading unregisters the listener and drops a pending reload."""
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    callbacks = _get_device_change_callbacks(mock_controller)

    with patch.object(hass.config_entries, "async_schedule_reload") as mock_reload:
        # Pending reload when the entry is unloaded.
        callbacks[QolsysNotification.ZONE_DELETE]()
        assert await hass.config_entries.async_unload(mock_config_entry.entry_id)
        await hass.async_block_till_done()

        freezer.tick(_RELOAD_COOLDOWN_SECONDS)
        async_fire_time_changed(hass)
        await hass.async_block_till_done()

    mock_reload.assert_not_called()
    for notification, callback in callbacks.items():
        mock_controller.state.unregister.assert_any_call(notification, callback)


@pytest.mark.parametrize(
    ("error", "expected_state"),
    [
        (QolsysConfigError("boom"), ConfigEntryState.SETUP_RETRY),
        (QolsysSslError("boom"), ConfigEntryState.SETUP_ERROR),
        (QolsysMqttError("boom"), ConfigEntryState.SETUP_RETRY),
    ],
)
async def test_setup_controller_startup_errors(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_controller: MagicMock,
    error: Exception,
    expected_state: ConfigEntryState,
) -> None:
    """A fatal run_forever failure during setup surfaces the specific reason.

    The controller task exits first (before wait_until_connected), so its plain
    exception is classified into the matching ConfigEntry* error.
    """
    mock_controller.run_forever.side_effect = error
    mock_controller.wait_until_connected.side_effect = _block_forever
    mock_config_entry.add_to_hass(hass)

    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.state is expected_state


async def test_setup_connection_timeout(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_controller: MagicMock,
) -> None:
    """No connection and no fatal error within the timeout leaves the entry retrying.

    The controller task is cancelled rather than stopped: stop() can hang while
    the controller is waiting to reconnect.
    """
    run_forever = _FakeRunForever()
    mock_controller.run_forever.side_effect = run_forever.run
    mock_controller.wait_until_connected.side_effect = _block_forever
    mock_config_entry.add_to_hass(hass)

    with patch("custom_components.qolsys_panel._CONNECT_TIMEOUT_SECONDS", 0.05):
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY
    assert run_forever.cancelled == 1
    mock_controller.stop.assert_not_awaited()


async def test_migrate_future_version_fails(hass: HomeAssistant) -> None:
    """A downgrade from a future version is refused."""
    entry = MockConfigEntry(domain=DOMAIN, version=2, minor_version=0)
    entry.add_to_hass(hass)
    assert await async_migrate_entry(hass, entry) is False


async def test_migrate_current_version_noop(hass: HomeAssistant) -> None:
    """A current-version entry migrates successfully with no changes."""
    entry = MockConfigEntry(domain=DOMAIN, version=1, minor_version=0)
    entry.add_to_hass(hass)
    assert await async_migrate_entry(hass, entry) is True


async def test_migrate_from_v0_adds_disarm_option(hass: HomeAssistant) -> None:
    """Migrating from v0 carries the arm-code option into the new disarm option."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=0,
        minor_version=0,
        options={OPTION_ARM_CODE: True},
    )
    entry.add_to_hass(hass)

    assert await async_migrate_entry(hass, entry) is True
    assert entry.options[OPTION_DISARM_CODE] is True
    assert entry.version == 1


def _device(*identifiers: str) -> dr.DeviceEntry:
    """Build a minimal device entry carrying the given domain identifiers."""
    return dr.DeviceEntry(
        config_entry_id="mock-entry-id",
        identifiers={(DOMAIN, ident) for ident in identifiers},
        name="Test Device",
    )


def _controller_with_state(
    *,
    zone: object | None = None,
    partition: object | None = None,
    automation_device: object | None = None,
    ip_camera: object | None = None,
) -> MagicMock:
    """A controller whose state reports the given objects as present (else None)."""
    controller = MagicMock()
    controller.state.zone.return_value = zone
    controller.state.partition.return_value = partition
    controller.state.automation_device.return_value = automation_device
    controller.state.ip_camera.return_value = ip_camera
    return controller


async def test_remove_device_rejects_panel_root(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    """The panel's own (root) device cannot be deleted individually."""
    mock_config_entry.runtime_data = _controller_with_state()
    device = _device(mock_config_entry.unique_id)
    assert (
        await async_remove_config_entry_device(hass, mock_config_entry, device) is False
    )


async def test_remove_device_rejects_present_zone(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    """A zone the panel still reports is kept and parsed by its id."""
    controller = _controller_with_state(zone=object())
    mock_config_entry.runtime_data = controller
    device = _device(f"{mock_config_entry.unique_id}_zone5")
    assert (
        await async_remove_config_entry_device(hass, mock_config_entry, device) is False
    )
    controller.state.zone.assert_called_once_with("5")


@pytest.mark.parametrize(
    "suffix",
    ["zone5", "partition0", "autdev_12", "camera3", "mystery9"],
)
async def test_remove_device_allows_stale_devices(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
    suffix: str,
) -> None:
    """Devices no longer reported by the panel (or unknown) are removable."""
    mock_config_entry.runtime_data = _controller_with_state()
    device = _device(f"{mock_config_entry.unique_id}_{suffix}")
    caplog.set_level(logging.INFO)
    assert (
        await async_remove_config_entry_device(hass, mock_config_entry, device) is True
    )
    assert "Removing device Test Device" in caplog.text


async def test_remove_device_allows_when_not_loaded(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    """Without the loaded controller, removal is permitted."""
    mock_config_entry.runtime_data = None
    device = _device(f"{mock_config_entry.unique_id}_zone5")
    assert (
        await async_remove_config_entry_device(hass, mock_config_entry, device) is True
    )


async def test_async_remove_stale_devices(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Stale devices are pruned on setup; root and present devices are kept."""
    mock_config_entry.add_to_hass(hass)
    uid = mock_config_entry.unique_id
    registry = dr.async_get(hass)

    # Register the panel root, a zone the panel still has, and a stale zone.
    for ident in (uid, f"{uid}_zone5", f"{uid}_zone9"):
        registry.async_get_or_create(
            config_entry_id=mock_config_entry.entry_id,
            identifiers={(DOMAIN, ident)},
            name=ident,
        )

    controller = _controller_with_state()
    # Only zone 5 is still present on the panel.
    controller.state.zone.side_effect = lambda zid: object() if zid == "5" else None

    caplog.set_level(logging.INFO)
    _async_remove_stale_devices(hass, mock_config_entry, controller)

    entry_id = mock_config_entry.entry_id
    assert registry.async_get_device_by_identifier((DOMAIN, uid), entry_id) is not None
    assert (
        registry.async_get_device_by_identifier((DOMAIN, f"{uid}_zone5"), entry_id)
        is not None
    )
    assert (
        registry.async_get_device_by_identifier((DOMAIN, f"{uid}_zone9"), entry_id)
        is None
    )
    assert "Removing stale device" in caplog.text
