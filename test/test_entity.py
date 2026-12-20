"""Tests for the Qolsys Panel base entities."""

import dataclasses
from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock

from conftest import PANEL_MAC
import pytest
from qolsys_controller.enum_qolsys import ControllerState, QolsysNotification
from qolsys_controller.errors import (
    InvalidVirtualNodeError,
    QolsysMqttError,
    QolsysOperationTimeoutError,
)

from custom_components.qolsys_panel import entity as entity_module
from custom_components.qolsys_panel.const import DOMAIN
from custom_components.qolsys_panel.entity import (
    QolsysAutomationDeviceEntity,
    QolsysIpCameraEntity,
    QolsysPanelEntity,
    QolsysPanelSensorEntity,
    QolsysPartitionEntity,
    QolsysWeatherEntity,
    QolsysZoneEntity,
)
from homeassistant.exceptions import HomeAssistantError

UID = PANEL_MAC


def _as_dict(info: Any) -> dict[str, Any]:
    """Return a device info's set fields on HA with TypedDict or dataclass infos."""
    return info.as_dict() if hasattr(info, "as_dict") else dict(info)


@pytest.fixture
def controller() -> MagicMock:
    """A generic controller mock."""
    return MagicMock()


@pytest.mark.parametrize(
    ("state", "expected"),
    [(ControllerState.CONNECTED, True), (ControllerState.RECONNECTING, False)],
)
def test_panel_entity_available(
    controller: MagicMock, state: ControllerState, expected: bool
) -> None:
    """The base entity is available only while the controller is connected."""
    controller.controller_state = state
    entity = QolsysPanelEntity(controller, UID)
    assert entity.available is expected


async def test_panel_entity_register_unregister(controller: MagicMock) -> None:
    """The base entity subscribes and unsubscribes to panel status updates."""
    entity = QolsysPanelEntity(controller, UID)

    await entity.async_added_to_hass()
    controller.state.register.assert_any_call(
        QolsysNotification.PANEL_STATUS_UPDATE, entity.schedule_update_ha_state
    )

    await entity.async_will_remove_from_hass()
    controller.state.unregister.assert_any_call(
        QolsysNotification.PANEL_STATUS_UPDATE, entity.schedule_update_ha_state
    )


async def test_partition_entity_register_unregister(controller: MagicMock) -> None:
    """The partition entity subscribes/unsubscribes to partition updates."""
    entity = QolsysPartitionEntity(controller, "1", UID)

    await entity.async_added_to_hass()
    cast(MagicMock, entity._partition).register.assert_any_call(
        QolsysNotification.PARTITION_UPDATE, entity.schedule_update_ha_state
    )

    await entity.async_will_remove_from_hass()
    cast(MagicMock, entity._partition).unregister.assert_any_call(
        QolsysNotification.PARTITION_UPDATE, entity.schedule_update_ha_state
    )


async def test_zone_entity_register_unregister(controller: MagicMock) -> None:
    """The zone entity subscribes/unsubscribes to zone updates."""
    entity = QolsysZoneEntity(controller, "1", UID)

    await entity.async_added_to_hass()
    cast(MagicMock, entity._zone).register.assert_any_call(
        QolsysNotification.ZONE_UPDATE, entity.schedule_update_ha_state
    )

    await entity.async_will_remove_from_hass()
    cast(MagicMock, entity._zone).unregister.assert_any_call(
        QolsysNotification.ZONE_UPDATE, entity.schedule_update_ha_state
    )


async def test_panel_sensor_entity_register_unregister(controller: MagicMock) -> None:
    """The panel-sensor entity subscribes/unsubscribes to settings updates."""
    entity = QolsysPanelSensorEntity(controller, "AC_STATUS", UID)

    await entity.async_added_to_hass()
    controller.state.register.assert_any_call(
        QolsysNotification.PANEL_SETTINGS_UPDATE, entity.schedule_update_ha_state
    )

    await entity.async_will_remove_from_hass()
    controller.state.unregister.assert_any_call(
        QolsysNotification.PANEL_SETTINGS_UPDATE, entity.schedule_update_ha_state
    )


async def test_weather_entity_register_unregister(controller: MagicMock) -> None:
    """The weather entity subscribes/unsubscribes to weather updates."""
    entity = QolsysWeatherEntity(controller, UID)

    await entity.async_added_to_hass()
    controller.state.weather.register.assert_any_call(
        QolsysNotification.WEATHER_UPDATE, entity.schedule_update_ha_state
    )

    await entity.async_will_remove_from_hass()
    controller.state.weather.unregister.assert_any_call(
        QolsysNotification.WEATHER_UPDATE, entity.schedule_update_ha_state
    )


async def test_automation_device_register_unregister(controller: MagicMock) -> None:
    """The automation-device entity subscribes/unsubscribes to updates."""
    entity = QolsysAutomationDeviceEntity(controller, "5", UID)

    await entity.async_added_to_hass()
    cast(MagicMock, entity._autdev).register.assert_any_call(
        QolsysNotification.AUTOMATION_UPDATE, entity.schedule_update_ha_state
    )

    await entity.async_will_remove_from_hass()
    cast(MagicMock, entity._autdev).unregister.assert_any_call(
        QolsysNotification.AUTOMATION_UPDATE, entity.schedule_update_ha_state
    )


def test_automation_device_available_malfunction(controller: MagicMock) -> None:
    """A malfunctioning status service makes the device unavailable."""
    entity = QolsysAutomationDeviceEntity(controller, "5", UID)
    cast(MagicMock, entity._autdev).service_get_protocol.return_value = [
        MagicMock(is_malfunctioning=True)
    ]
    assert entity.available is False


@pytest.mark.parametrize(
    ("state", "expected"),
    [(ControllerState.CONNECTED, True), (ControllerState.RECONNECTING, False)],
)
def test_automation_device_available_connected(
    controller: MagicMock, state: ControllerState, expected: bool
) -> None:
    """With no malfunction, availability follows the controller state."""
    entity = QolsysAutomationDeviceEntity(controller, "5", UID)
    cast(MagicMock, entity._autdev).service_get_protocol.return_value = [
        MagicMock(is_malfunctioning=False)
    ]
    controller.controller_state = state
    assert entity.available is expected


def test_automation_device_missing_raises(controller: MagicMock) -> None:
    """A missing automation device raises a clear error."""
    controller.state.automation_device.return_value = None
    with pytest.raises(ValueError, match="virtual_node_id"):
        QolsysAutomationDeviceEntity(controller, "5", UID)


async def test_automation_device_command_success(controller: MagicMock) -> None:
    """A successful command is awaited and nothing is raised."""
    entity = QolsysAutomationDeviceEntity(controller, "5", UID)
    command = AsyncMock()

    await entity._async_command(command())

    command.assert_awaited_once()


async def test_automation_device_command_timeout(controller: MagicMock) -> None:
    """A panel timeout is surfaced as a translated HomeAssistantError."""
    entity = QolsysAutomationDeviceEntity(controller, "5", UID)
    command = AsyncMock(side_effect=QolsysOperationTimeoutError())

    with pytest.raises(HomeAssistantError) as exc_info:
        await entity._async_command(command())

    assert exc_info.value.translation_domain == DOMAIN
    assert exc_info.value.translation_key == "operation_timeout"
    assert isinstance(exc_info.value.__cause__, QolsysOperationTimeoutError)


@pytest.mark.parametrize(
    "error",
    [
        QolsysMqttError("MQTT Command failed due to disconnection"),
        InvalidVirtualNodeError("5"),
    ],
)
async def test_automation_device_command_failed(
    controller: MagicMock, error: Exception
) -> None:
    """Other library errors name the device and carry the library message."""
    entity = QolsysAutomationDeviceEntity(controller, "5", UID)
    entity._autdev.device_name = "Front Door"
    command = AsyncMock(side_effect=error)

    with pytest.raises(HomeAssistantError) as exc_info:
        await entity._async_command(command())

    assert exc_info.value.translation_domain == DOMAIN
    assert exc_info.value.translation_key == "automation_command_failed"
    assert exc_info.value.translation_placeholders == {
        "device": "Front Door",
        "error": str(error),
    }
    assert exc_info.value.__cause__ is error


async def test_automation_device_command_unexpected_error(
    controller: MagicMock,
) -> None:
    """Non-library exceptions are not swallowed, so real bugs keep their traceback."""
    entity = QolsysAutomationDeviceEntity(controller, "5", UID)
    command = AsyncMock(side_effect=RuntimeError("boom"))

    with pytest.raises(RuntimeError, match="boom"):
        await entity._async_command(command())


async def test_ip_camera_entity_register_unregister(controller: MagicMock) -> None:
    """The IP camera base entity subscribes/unsubscribes to panel status updates."""
    entity = QolsysIpCameraEntity(controller, "100", UID)

    await entity.async_added_to_hass()
    controller.state.register.assert_any_call(
        QolsysNotification.PANEL_STATUS_UPDATE, entity.schedule_update_ha_state
    )

    await entity.async_will_remove_from_hass()
    controller.state.unregister.assert_any_call(
        QolsysNotification.PANEL_STATUS_UPDATE, entity.schedule_update_ha_state
    )


def test_ip_camera_entity_missing_raises(controller: MagicMock) -> None:
    """A missing IP camera raises a clear error."""
    controller.state.ip_camera.return_value = None
    with pytest.raises(ValueError, match="camera id"):
        QolsysIpCameraEntity(controller, "100", UID)


def test_device_info_via_device_fallback(
    controller: MagicMock, monkeypatch: pytest.MonkeyPatch
) -> None:
    """On HA without via_device_id support, parent link uses the via_device tuple."""
    monkeypatch.setattr(entity_module, "_SUPPORTS_VIA_DEVICE_ID", False)
    entity = QolsysZoneEntity(controller, "1", UID)

    info = entity.device_info
    assert info is not None
    data = _as_dict(info)
    assert data["via_device"] == (DOMAIN, UID)
    assert "via_device_id" not in data


def test_device_info_via_device_id(
    controller: MagicMock, monkeypatch: pytest.MonkeyPatch
) -> None:
    """On HA with via_device_id support, the parent registry id is used."""
    monkeypatch.setattr(entity_module, "_SUPPORTS_VIA_DEVICE_ID", True)
    registry = MagicMock()
    registry.async_get_device_by_identifier.return_value = MagicMock(id="dev-123")
    monkeypatch.setattr(entity_module.dr, "async_get", lambda hass: registry)

    entity = QolsysZoneEntity(controller, "1", UID)
    entity.hass = MagicMock()
    entity.platform = MagicMock()
    entity.platform.config_entry.entry_id = "entry-1"

    info = entity.device_info
    assert info is not None
    data = _as_dict(info)
    assert data["via_device_id"] == "dev-123"
    assert "via_device" not in data
    registry.async_get_device_by_identifier.assert_called_once_with(
        (DOMAIN, UID), "entry-1"
    )


def test_device_info_via_device_id_parent_missing(
    controller: MagicMock, monkeypatch: pytest.MonkeyPatch
) -> None:
    """If the parent device is not registered yet, fall back to via_device."""
    monkeypatch.setattr(entity_module, "_SUPPORTS_VIA_DEVICE_ID", True)
    registry = MagicMock()
    registry.async_get_device_by_identifier.return_value = None
    monkeypatch.setattr(entity_module.dr, "async_get", lambda hass: registry)

    entity = QolsysZoneEntity(controller, "1", UID)
    entity.hass = MagicMock()
    entity.platform = MagicMock()
    entity.platform.config_entry.entry_id = "entry-1"

    info = entity.device_info
    assert info is not None
    data = _as_dict(info)
    assert data["via_device"] == (DOMAIN, UID)
    assert "via_device_id" not in data


@dataclasses.dataclass(kw_only=True, slots=True)
class _DataclassDeviceInfo:
    """Stand-in for HA 2026.11+'s dataclass DeviceInfo (no dict-style access)."""

    __iter__ = None

    identifiers: set[tuple[str, str]] | None = None
    name: str | None = None
    via_device: tuple[str, str] | None = None
    via_device_id: str | None = None

    def keys(self) -> None:
        """Fail like the deprecated mapping access would eventually."""
        raise AssertionError("dict-style access on a dataclass DeviceInfo")


@pytest.mark.parametrize(
    ("device_id", "expected"),
    [
        ("dev-123", {"via_device_id": "dev-123", "via_device": None}),
        (None, {"via_device_id": None, "via_device": (DOMAIN, UID)}),
    ],
)
def test_device_info_dataclass(
    controller: MagicMock,
    monkeypatch: pytest.MonkeyPatch,
    device_id: str | None,
    expected: dict[str, Any],
) -> None:
    """On HA with dataclass device infos, the link is set without dict access."""
    monkeypatch.setattr(
        QolsysZoneEntity, "_resolve_via_device_id", lambda self, via: device_id
    )
    entity = QolsysZoneEntity(controller, "1", UID)
    original = _DataclassDeviceInfo(identifiers={(DOMAIN, "zone1")}, name="Zone1")
    entity._attr_device_info = cast("Any", original)

    info = cast("Any", entity.device_info)
    assert isinstance(info, _DataclassDeviceInfo)
    assert info is not original
    assert info.identifiers == {(DOMAIN, "zone1")}
    assert info.name == "Zone1"
    assert info.via_device_id == expected["via_device_id"]
    assert info.via_device == expected["via_device"]


def test_device_info_no_parent_link(controller: MagicMock) -> None:
    """Entities that are not children of the panel expose neither via key."""
    entity = QolsysPanelEntity(controller, UID)

    info = entity.device_info
    assert info is not None
    data = _as_dict(info)
    assert "via_device" not in data
    assert "via_device_id" not in data
