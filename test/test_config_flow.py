"""Tests for the Qolsys Panel config flow."""

import asyncio
from collections.abc import Iterable
import logging
from pathlib import Path
from ssl import SSLError
from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock, patch

from conftest import (
    OTHER_PLUGIN_IP,
    PANEL_HOST,
    PANEL_IMEI,
    PANEL_MAC,
    PANEL_MODEL,
    PLUGIN_IP,
    RANDOM_MAC,
)
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from qolsys_controller import qolsys_controller
from qolsys_controller.errors import QolsysConfigError, QolsysMqttError, QolsysSslError
import voluptuous as vol

from custom_components.qolsys_panel.config_flow import _CONFIG_FLOW_DEBUG_LOGGERS
from custom_components.qolsys_panel.const import (
    CONF_IMEI,
    CONF_PLUGIN_IP,
    CONF_RANDOM_MAC,
    DOMAIN,
    OPTION_ARM_CODE,
    OPTION_DISARM_CODE,
    OPTION_MOTION_SENSOR_DELAY,
    OPTION_MOTION_SENSOR_DELAY_ENABLED,
    OPTION_MQTT_COMMAND_TIMEOUT,
    OPTION_MQTT_QOS,
    OPTION_MQTT_TIMEOUT,
    OPTION_PEEK_IN_PICTURE,
    OPTION_TRIGGER_AUXILLIARY,
    OPTION_TRIGGER_FIRE,
    OPTION_TRIGGER_POLICE,
    SECTION_ADVANCED,
)
from homeassistant.config_entries import SOURCE_DHCP, SOURCE_USER
from homeassistant.const import CONF_HOST, CONF_MAC, CONF_MODEL
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import AbortFlow, FlowResultType, InvalidData
from homeassistant.helpers.service_info.dhcp import DhcpServiceInfo

# PKI folders on disk are the random MAC without separators
PKI_DIR_NAME = RANDOM_MAC.replace(":", "")

NO_PKI_ERROR = "no_pki_found"

EXPECTED_ENTRY_DATA = {
    CONF_MAC: PANEL_MAC,
    CONF_HOST: PANEL_HOST,
    CONF_MODEL: PANEL_MODEL,
    CONF_IMEI: PANEL_IMEI,
    CONF_RANDOM_MAC: RANDOM_MAC,
    CONF_PLUGIN_IP: PLUGIN_IP,
}

EXISTING_PKI_USER_INPUT = {
    CONF_HOST: PANEL_HOST,
    CONF_RANDOM_MAC: RANDOM_MAC,
}

OPTIONS_USER_INPUT = {
    OPTION_ARM_CODE: True,
    OPTION_DISARM_CODE: True,
    OPTION_TRIGGER_POLICE: True,
    OPTION_TRIGGER_AUXILLIARY: False,
    OPTION_TRIGGER_FIRE: True,
    OPTION_PEEK_IN_PICTURE: False,
    OPTION_MOTION_SENSOR_DELAY_ENABLED: True,
    OPTION_MOTION_SENSOR_DELAY: 120,
}


@pytest.fixture(autouse=True)
def _zeroconf(mock_async_zeroconf: MagicMock) -> None:
    """Mock zeroconf: the integration manifest depends on it."""


@pytest.fixture
def tmp_config_dir(hass: HomeAssistant, tmp_path: Path) -> Path:
    """Point the Home Assistant config dir at an empty temporary directory."""
    hass.config.config_dir = str(tmp_path)
    return tmp_path


@pytest.fixture
def pki_dir(tmp_config_dir: Path) -> Path:
    """Create an existing PKI directory in the config dir."""
    path: Path = tmp_config_dir / "qolsys_panel" / "pki" / PKI_DIR_NAME
    path.mkdir(parents=True)
    return path


@pytest.fixture
def restore_debug_loggers():
    """Snapshot and restore the levels the config flow raises to DEBUG.

    The flow sets a process-global level on these loggers; without restoring it,
    one test would leak its level into the next.
    """
    saved = {name: logging.getLogger(name).level for name in _CONFIG_FLOW_DEBUG_LOGGERS}
    for name in _CONFIG_FLOW_DEBUG_LOGGERS:
        logging.getLogger(name).setLevel(logging.WARNING)
    yield
    for name, level in saved.items():
        logging.getLogger(name).setLevel(level)


async def _start_menu_step(hass: HomeAssistant, next_step_id: str):
    """Start a user flow and select a menu option."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": next_step_id}
    )


async def _drive_pairing(hass: HomeAssistant, result):
    """Drive an in-progress pairing task to completion (result is the SHOW_PROGRESS)."""
    assert result["type"] is FlowResultType.SHOW_PROGRESS
    assert result["progress_action"] == "pairing"
    await hass.async_block_till_done()
    return await hass.config_entries.flow.async_configure(result["flow_id"])


async def _run_pairing_flow(hass: HomeAssistant):
    """Select autodiscovery, submit the instructions form, and drive pairing to done."""
    result = await _start_menu_step(hass, "pki_autodiscovery")
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    return await _drive_pairing(hass, result)


def _plugin_ip_select(result) -> dict[str, Any]:
    """Return the plugin IP select selector config from a form result."""
    schema = result["data_schema"].schema
    key = next(k for k in schema if k == CONF_PLUGIN_IP)
    default = key.default() if callable(key.default) else key.default
    return {"default": default, **schema[key].config}


async def test_user_menu(hass: HomeAssistant, mock_qolsys_controller: MagicMock):
    """Test the initial user step shows the menu."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )

    assert result["type"] is FlowResultType.MENU
    assert set(cast("Iterable[str]", result["menu_options"])) == {
        "pki_autodiscovery",
        "existing_pki",
    }


DISCOVERY_IP = "192.168.1.77"
# DHCP reports the MAC without separators; it normalises back to PANEL_MAC.
PANEL_MAC_NO_SEP = PANEL_MAC.replace(":", "")


def _dhcp_info(macaddress: str, ip: str = DISCOVERY_IP) -> DhcpServiceInfo:
    """Build a DHCP discovery payload."""
    return DhcpServiceInfo(ip=ip, hostname="qolsys", macaddress=macaddress)


async def test_dhcp_discovery_shows_menu(
    hass: HomeAssistant, mock_qolsys_controller: MagicMock
):
    """A newly discovered panel routes DHCP discovery into the setup menu."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": SOURCE_DHCP},
        data=_dhcp_info("3c317800abcd"),
    )

    assert result["type"] is FlowResultType.MENU
    assert set(cast("Iterable[str]", result["menu_options"])) == {
        "pki_autodiscovery",
        "existing_pki",
    }


async def test_dhcp_discovery_updates_host_and_aborts(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_config_entry: MockConfigEntry,
    mock_setup_entry: AsyncMock,
):
    """Re-discovering a configured panel updates its host and aborts."""
    mock_config_entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": SOURCE_DHCP},
        data=_dhcp_info(PANEL_MAC_NO_SEP, ip="192.168.1.99"),
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert mock_config_entry.data[CONF_HOST] == "192.168.1.99"


async def test_dhcp_discovery_abort_does_not_raise_log_level(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_config_entry: MockConfigEntry,
    mock_setup_entry: AsyncMock,
    restore_debug_loggers: None,
):
    """A discovery that aborts (already configured) must not change log levels.

    DHCP discovery of an already-configured panel runs ~1 min after boot; it
    must not force the running integration to DEBUG for the whole session.
    """
    mock_config_entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": SOURCE_DHCP},
        data=_dhcp_info(PANEL_MAC_NO_SEP, ip="192.168.1.99"),
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    for name in _CONFIG_FLOW_DEBUG_LOGGERS:
        assert logging.getLogger(name).level == logging.WARNING


async def test_user_flow_raises_log_level(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    restore_debug_loggers: None,
):
    """A user-initiated flow raises the integration loggers to DEBUG (issue #115)."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )

    assert result["type"] is FlowResultType.MENU
    for name in _CONFIG_FLOW_DEBUG_LOGGERS:
        assert logging.getLogger(name).level == logging.DEBUG


async def test_user_flow_restores_log_level_after_finish(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_setup_entry: AsyncMock,
    restore_debug_loggers: None,
):
    """A completed user flow restores the log levels recorded at its start."""
    result = await _run_pairing_flow(hass)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    for name in _CONFIG_FLOW_DEBUG_LOGGERS:
        assert logging.getLogger(name).level == logging.WARNING


async def test_reconfigure_flow_raises_log_level(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_config_entry: MockConfigEntry,
    pki_dir: Path,
    restore_debug_loggers: None,
):
    """A reconfigure flow raises the integration loggers to DEBUG."""
    mock_config_entry.add_to_hass(hass)

    result = await mock_config_entry.start_reconfigure_flow(hass)

    assert result["type"] is FlowResultType.FORM
    for name in _CONFIG_FLOW_DEBUG_LOGGERS:
        assert logging.getLogger(name).level == logging.DEBUG


async def test_reauth_flow_raises_log_level(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_config_entry: MockConfigEntry,
    restore_debug_loggers: None,
):
    """A reauth flow raises the integration loggers to DEBUG."""
    mock_config_entry.add_to_hass(hass)

    result = await mock_config_entry.start_reauth_flow(hass)

    assert result["type"] is FlowResultType.MENU
    for name in _CONFIG_FLOW_DEBUG_LOGGERS:
        assert logging.getLogger(name).level == logging.DEBUG


async def test_dhcp_discovery_matches_newline_suffixed_unique_id(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_setup_entry: AsyncMock,
):
    r"""IQ2+ panels store the MAC with a trailing newline; discovery still matches.

    The clean MAC from DHCP must abort against the "\n"-suffixed entry, and the
    entry's unique_id must be left untouched (every entity/device id is derived
    from it, so changing it would re-create them and break automations).
    """
    dirty_unique_id = f"{PANEL_MAC}\n"
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=f"Qolsys Panel ({PANEL_MAC})",
        data={
            CONF_HOST: PANEL_HOST,
            CONF_MAC: dirty_unique_id,
            CONF_MODEL: PANEL_MODEL,
            CONF_IMEI: PANEL_IMEI,
            CONF_RANDOM_MAC: RANDOM_MAC,
        },
        unique_id=dirty_unique_id,
        version=1,
        minor_version=0,
    )
    entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": SOURCE_DHCP},
        data=_dhcp_info(PANEL_MAC_NO_SEP, ip="192.168.1.99"),
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    # Host refreshed, but the newline-suffixed unique_id is preserved untouched.
    assert entry.data[CONF_HOST] == "192.168.1.99"
    assert entry.unique_id == dirty_unique_id


async def test_dhcp_discovery_prefills_existing_pki_host(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    pki_dir: Path,
):
    """The discovered host is the default in the existing PKI step."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": SOURCE_DHCP},
        data=_dhcp_info("3c317800abcd"),
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "existing_pki"}
    )

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "existing_pki"
    data_schema = result["data_schema"]
    assert data_schema is not None
    host_key = next(k for k in data_schema.schema if k == CONF_HOST)
    assert host_key.default() == DISCOVERY_IP
    assert _plugin_ip_select(result)["default"] == PLUGIN_IP


async def test_existing_pki_ignores_non_mac_directories(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    pki_dir: Path,
):
    """Non-MAC-shaped directories in the pki folder are excluded from the dropdown."""
    (pki_dir.parent / ".DS_Store").mkdir()

    result = await _start_menu_step(hass, "existing_pki")

    assert result["type"] is FlowResultType.FORM
    data_schema = result["data_schema"]
    assert data_schema is not None
    random_mac_key = next(k for k in data_schema.schema if k == CONF_RANDOM_MAC)
    options = data_schema.schema[random_mac_key].config["options"]
    assert options == [RANDOM_MAC]


async def test_pki_autodiscovery_flow(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_setup_entry: AsyncMock,
):
    """Test the full automatic discovery and pairing flow."""
    result = await _run_pairing_flow(hass)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == f"Qolsys Panel ({PANEL_MAC})"
    assert result["data"] == {
        CONF_MAC: PANEL_MAC,
        CONF_HOST: "",
        CONF_MODEL: PANEL_MODEL,
        CONF_IMEI: PANEL_IMEI,
        CONF_RANDOM_MAC: "",
        CONF_PLUGIN_IP: PLUGIN_IP,
    }
    assert result["result"].unique_id == PANEL_MAC
    mock_qolsys_controller.run_forever.assert_awaited_once_with(
        reconnect=False, run_once=True, start_pairing=True
    )
    assert len(mock_setup_entry.mock_calls) == 1


async def test_pki_autodiscovery_offers_local_ips(
    hass: HomeAssistant, mock_qolsys_controller: MagicMock
):
    """The pairing form lists each local address, preselecting the default interface's."""
    result = await _start_menu_step(hass, "pki_autodiscovery")
    assert result["type"] is FlowResultType.FORM

    select = _plugin_ip_select(result)
    assert select["default"] == PLUGIN_IP
    assert select["custom_value"] is True
    assert [option["value"] for option in select["options"]] == [
        PLUGIN_IP,
        OTHER_PLUGIN_IP,
    ]
    assert select["options"][1]["label"] == f"{OTHER_PLUGIN_IP} (eth1)"


async def test_pki_autodiscovery_no_default_interface(
    hass: HomeAssistant, mock_qolsys_controller: MagicMock
):
    """With no default interface address, nothing is preselected."""
    with patch(
        "custom_components.qolsys_panel.config_flow.get_local_ip", return_value=""
    ):
        result = await _start_menu_step(hass, "pki_autodiscovery")

    assert result["type"] is FlowResultType.FORM
    assert _plugin_ip_select(result)["default"] is vol.UNDEFINED


async def test_pki_autodiscovery_selected_plugin_ip(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_setup_entry: AsyncMock,
):
    """Pairing uses the chosen address, shows it while waiting, and stores it."""
    result = await _start_menu_step(hass, "pki_autodiscovery")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_PLUGIN_IP: OTHER_PLUGIN_IP}
    )
    assert result["type"] is FlowResultType.SHOW_PROGRESS
    placeholders = result["description_placeholders"]
    assert placeholders is not None
    assert placeholders["plugin_ip"] == OTHER_PLUGIN_IP

    result = await _drive_pairing(hass, result)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_PLUGIN_IP] == OTHER_PLUGIN_IP
    assert mock_qolsys_controller.settings.plugin_ip == OTHER_PLUGIN_IP


async def test_pki_autodiscovery_invalid_plugin_ip(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_setup_entry: AsyncMock,
):
    """A custom value that isn't an IPv4 address re-shows the form, then recovers."""
    result = await _start_menu_step(hass, "pki_autodiscovery")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_PLUGIN_IP: "not-an-ip"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "pki_autodiscovery"
    assert result["errors"] == {"base": "invalid_plugin_ip"}
    assert result["description_placeholders"] == {"plugin_ip": "not-an-ip"}
    mock_qolsys_controller.run_forever.assert_not_awaited()

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_PLUGIN_IP: "10.0.30.2"}
    )
    result = await _drive_pairing(hass, result)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_PLUGIN_IP] == "10.0.30.2"


async def test_pki_autodiscovery_empty_mac_aborts(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_setup_entry: AsyncMock,
):
    """A pairing that completes without a panel MAC aborts instead of creating an entry."""
    mock_qolsys_controller.panel.MAC_ADDRESS = ""

    result = await _run_pairing_flow(hass)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "pairing_failed"
    assert len(mock_setup_entry.mock_calls) == 0


@pytest.mark.parametrize(
    "stop_side_effect",
    [
        RuntimeError("stop boom"),
        BaseExceptionGroup("teardown", [asyncio.CancelledError()]),
    ],
)
async def test_pki_autodiscovery_empty_mac_aborts_even_if_stop_raises(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_setup_entry: AsyncMock,
    *,
    stop_side_effect: BaseException,
):
    """Abort on the empty-MAC guard even when controller.stop() raises.

    Covers a BaseExceptionGroup from the controller's internal task groups.
    """
    mock_qolsys_controller.panel.MAC_ADDRESS = ""
    mock_qolsys_controller.stop.side_effect = stop_side_effect

    result = await _run_pairing_flow(hass)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "pairing_failed"
    assert len(mock_setup_entry.mock_calls) == 0


async def test_pki_autodiscovery_timeout_aborts(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_setup_entry: AsyncMock,
):
    """A pairing timeout (plain QolsysConfigError from run_forever) aborts with the reason."""
    mock_qolsys_controller.run_forever.side_effect = QolsysConfigError(
        "Pairing timed out after 300 seconds"
    )

    result = await _run_pairing_flow(hass)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "pairing_failed"
    assert "timed out" in result["description_placeholders"]["reason"]
    assert len(mock_setup_entry.mock_calls) == 0


async def test_pki_autodiscovery_unpaired_aborts(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_setup_entry: AsyncMock,
):
    """A pairing that 'succeeds' without the PKI artifacts aborts (is_paired False)."""
    mock_qolsys_controller.is_paired = AsyncMock(return_value=False)

    result = await _run_pairing_flow(hass)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "pairing_failed"
    assert len(mock_setup_entry.mock_calls) == 0


async def test_pki_autodiscovery_error_aborts(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_setup_entry: AsyncMock,
):
    """Test a pairing failure interrupts (aborts) the flow with the specific reason."""
    mock_qolsys_controller.run_forever.side_effect = QolsysMqttError("boom")
    result = await _run_pairing_flow(hass)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "pairing_failed"
    assert result["description_placeholders"] == {"reason": "boom"}
    mock_qolsys_controller.stop.assert_awaited_once()


@pytest.mark.parametrize(
    "side_effect",
    [
        RuntimeError("boom"),
        BaseExceptionGroup("pairing", [asyncio.CancelledError()]),
    ],
)
async def test_pki_autodiscovery_unexpected_task_error_aborts(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_setup_entry: AsyncMock,
    *,
    side_effect: BaseException,
):
    """An error escaping the pairing task itself stops the controller and aborts.

    run_forever errors are mapped inside the task; this covers anything raised
    outside it, including a BaseExceptionGroup from the controller's task groups.
    """
    mock_qolsys_controller.settings.check_plugin_ip.side_effect = side_effect

    result = await _run_pairing_flow(hass)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "pairing_failed"
    assert result["description_placeholders"] == {
        "reason": "unexpected error during pairing (see logs)"
    }
    mock_qolsys_controller.stop.assert_awaited_once()
    assert len(mock_setup_entry.mock_calls) == 0


async def test_pki_autodiscovery_task_abort_flow_propagates(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_setup_entry: AsyncMock,
):
    """An AbortFlow from the pairing task keeps its reason, not pairing_failed."""
    mock_qolsys_controller.settings.check_plugin_ip.side_effect = AbortFlow(
        "already_configured"
    )

    result = await _run_pairing_flow(hass)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert len(mock_setup_entry.mock_calls) == 0


async def test_pki_autodiscovery_duplicate_aborts(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_config_entry: MockConfigEntry,
):
    """Test pairing aborts when the panel is already configured."""
    mock_config_entry.add_to_hass(hass)

    result = await _run_pairing_flow(hass)

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_existing_pki_flow(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_setup_entry: AsyncMock,
    pki_dir: Path,
):
    """Test the full existing PKI flow."""
    result = await _start_menu_step(hass, "existing_pki")
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "existing_pki"
    assert result["errors"] is None

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], EXISTING_PKI_USER_INPUT
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == f"Qolsys Panel ({PANEL_MAC})"
    assert result["data"] == EXPECTED_ENTRY_DATA
    assert result["result"].unique_id == PANEL_MAC
    mock_qolsys_controller.run_forever.assert_awaited_once_with(
        reconnect=False, run_once=True, start_pairing=False
    )
    assert len(mock_setup_entry.mock_calls) == 1


async def test_existing_pki_custom_plugin_ip(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_setup_entry: AsyncMock,
    pki_dir: Path,
):
    """An invalid custom plugin IP is rejected; a valid one is used and stored."""
    result = await _start_menu_step(hass, "existing_pki")
    assert _plugin_ip_select(result)["default"] == PLUGIN_IP

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**EXISTING_PKI_USER_INPUT, CONF_PLUGIN_IP: "10.0.20"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_plugin_ip"}
    assert result["description_placeholders"] == {"plugin_ip": "10.0.20"}
    mock_qolsys_controller.run_forever.assert_not_awaited()

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**EXISTING_PKI_USER_INPUT, CONF_PLUGIN_IP: OTHER_PLUGIN_IP}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_PLUGIN_IP] == OTHER_PLUGIN_IP
    assert mock_qolsys_controller.settings.plugin_ip == OTHER_PLUGIN_IP


async def test_existing_pki_no_pki_found(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    tmp_config_dir: Path,
):
    """Test the existing PKI step when no PKI directory exists."""
    result = await _start_menu_step(hass, "existing_pki")

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == NO_PKI_ERROR
    mock_qolsys_controller.stop.assert_awaited_once()


async def test_stop_controller_propagates_cancellation(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    tmp_config_dir: Path,
):
    """Cancelling the flow while the controller stops propagates the cancellation.

    Teardown errors are logged and swallowed, but a CancelledError from the flow
    itself being cancelled (e.g. Home Assistant shutting down) must not be.
    """
    stopping = asyncio.Event()

    async def _stop() -> None:
        stopping.set()
        await asyncio.Event().wait()  # block until the flow is cancelled

    mock_qolsys_controller.stop.side_effect = _stop

    # No PKI on disk, so the existing_pki step stops the controller and aborts.
    task = hass.async_create_task(_start_menu_step(hass, "existing_pki"))
    await stopping.wait()
    task.cancel()

    with pytest.raises(asyncio.CancelledError):
        await task


@pytest.mark.parametrize(
    ("target", "check", "error", "placeholders"),
    [
        ("_pki", "check_key_file", "private_key_not_found", {"random_mac": RANDOM_MAC}),
        (
            "_pki",
            "check_secure_file",
            "client_certificate_not_found",
            {"random_mac": RANDOM_MAC},
        ),
        (
            "_pki",
            "check_qolsys_cer_file",
            "qolsys_certificate_not_found",
            {"random_mac": RANDOM_MAC},
        ),
        ("settings", "check_panel_ip", "invalid_panel_ip", {"panel_ip": PANEL_HOST}),
        ("settings", "check_plugin_ip", "invalid_plugin_ip", {"plugin_ip": PLUGIN_IP}),
    ],
)
async def test_existing_pki_validation_errors(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_setup_entry: AsyncMock,
    pki_dir: Path,
    *,
    target: str,
    check: str,
    error: str,
    placeholders: dict[str, str],
):
    """Test PKI and IP validation errors, then recover."""
    mock_check = getattr(getattr(mock_qolsys_controller, target), check)
    mock_check.return_value = False

    result = await _start_menu_step(hass, "existing_pki")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], EXISTING_PKI_USER_INPUT
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "existing_pki"
    assert result["errors"] == {"base": error}
    assert result["description_placeholders"] == placeholders

    mock_check.return_value = True
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], EXISTING_PKI_USER_INPUT
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY


@pytest.mark.parametrize(
    "side_effect",
    [
        QolsysSslError("boom"),
        SSLError(),
        QolsysMqttError("boom"),
        QolsysConfigError("boom"),
        RuntimeError("boom"),
    ],
)
async def test_existing_pki_connection_errors_abort(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_setup_entry: AsyncMock,
    pki_dir: Path,
    *,
    side_effect: Exception,
):
    """Test connection failures during the existing PKI flow interrupt (abort) the flow."""
    mock_qolsys_controller.run_forever.side_effect = side_effect

    result = await _start_menu_step(hass, "existing_pki")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], EXISTING_PKI_USER_INPUT
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "pairing_failed"
    mock_qolsys_controller.stop.assert_awaited()


async def test_existing_pki_duplicate_aborts(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_config_entry: MockConfigEntry,
    pki_dir: Path,
):
    """Test the existing PKI flow aborts when the panel is already configured."""
    mock_config_entry.add_to_hass(hass)

    result = await _start_menu_step(hass, "existing_pki")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], EXISTING_PKI_USER_INPUT
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reconfigure_flow(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_setup_entry: AsyncMock,
    mock_config_entry: MockConfigEntry,
    pki_dir: Path,
):
    """Test the full reconfigure flow."""
    mock_config_entry.add_to_hass(hass)

    result = await mock_config_entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reconfigure"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_HOST: "192.168.1.60", CONF_RANDOM_MAC: RANDOM_MAC},
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert mock_config_entry.data[CONF_HOST] == "192.168.1.60"


async def test_reconfigure_plugin_ip(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_setup_entry: AsyncMock,
    mock_config_entry: MockConfigEntry,
    pki_dir: Path,
):
    """Reconfigure defaults to the stored plugin IP and can switch to another."""
    mock_config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        mock_config_entry,
        data={**mock_config_entry.data, CONF_PLUGIN_IP: OTHER_PLUGIN_IP},
    )

    result = await mock_config_entry.start_reconfigure_flow(hass)
    assert _plugin_ip_select(result)["default"] == OTHER_PLUGIN_IP

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**EXISTING_PKI_USER_INPUT, CONF_PLUGIN_IP: PLUGIN_IP}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert mock_config_entry.data[CONF_PLUGIN_IP] == PLUGIN_IP
    assert mock_qolsys_controller.settings.plugin_ip == PLUGIN_IP


async def test_reconfigure_legacy_entry_preselects_default_interface(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_config_entry: MockConfigEntry,
    pki_dir: Path,
):
    """An entry without a stored plugin IP preselects the default interface's."""
    mock_config_entry.add_to_hass(hass)
    assert CONF_PLUGIN_IP not in mock_config_entry.data

    result = await mock_config_entry.start_reconfigure_flow(hass)
    assert _plugin_ip_select(result)["default"] == PLUGIN_IP


async def test_reconfigure_no_pki_found(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_config_entry: MockConfigEntry,
    tmp_config_dir: Path,
):
    """Test the reconfigure step when no PKI directory exists."""
    mock_config_entry.add_to_hass(hass)

    result = await mock_config_entry.start_reconfigure_flow(hass)

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == NO_PKI_ERROR
    mock_qolsys_controller.stop.assert_awaited_once()


async def test_reconfigure_error_and_recover(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_setup_entry: AsyncMock,
    mock_config_entry: MockConfigEntry,
    pki_dir: Path,
):
    """Test the reconfigure flow shows an error on failure and can recover."""
    mock_config_entry.add_to_hass(hass)
    mock_qolsys_controller.run_forever.side_effect = QolsysMqttError("boom")

    result = await mock_config_entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], EXISTING_PKI_USER_INPUT
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reconfigure"
    assert result["errors"] == {"base": "cannot_connect"}

    mock_qolsys_controller.run_forever.side_effect = None
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], EXISTING_PKI_USER_INPUT
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"


async def test_reconfigure_unique_id_mismatch(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_config_entry: MockConfigEntry,
    pki_dir: Path,
):
    """Test the reconfigure flow aborts when a different panel answers."""
    mock_config_entry.add_to_hass(hass)
    mock_qolsys_controller.panel.MAC_ADDRESS = "11:22:33:44:55:66"

    result = await mock_config_entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], EXISTING_PKI_USER_INPUT
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "unique_id_mismatch"


async def test_reauth_existing_pki_flow(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_setup_entry: AsyncMock,
    mock_config_entry: MockConfigEntry,
    pki_dir: Path,
):
    """Reauth via the existing-PKI path updates the entry and reloads."""
    mock_config_entry.add_to_hass(hass)

    result = await mock_config_entry.start_reauth_flow(hass)
    assert result["type"] is FlowResultType.MENU
    assert result["step_id"] == "reauth_confirm"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "existing_pki"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "existing_pki"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_HOST: "192.168.1.77", CONF_RANDOM_MAC: RANDOM_MAC},
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert mock_config_entry.data[CONF_HOST] == "192.168.1.77"
    assert mock_config_entry.data[CONF_PLUGIN_IP] == PLUGIN_IP


async def test_reauth_pki_autodiscovery_flow(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_setup_entry: AsyncMock,
    mock_config_entry: MockConfigEntry,
):
    """Reauth via re-pairing generates a fresh PKI and reloads the entry."""
    mock_config_entry.add_to_hass(hass)

    result = await mock_config_entry.start_reauth_flow(hass)
    assert result["type"] is FlowResultType.MENU

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "pki_autodiscovery"}
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    result = await _drive_pairing(hass, result)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    mock_qolsys_controller.run_forever.assert_awaited_once_with(
        reconnect=False, run_once=True, start_pairing=True
    )


@pytest.mark.parametrize("next_step_id", ["pki_autodiscovery", "existing_pki"])
async def test_reauth_prefills_plugin_ip(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_config_entry: MockConfigEntry,
    pki_dir: Path,
    next_step_id: str,
):
    """Both re-auth paths offer the entry's stored plugin IP as the default."""
    mock_config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        mock_config_entry,
        data={**mock_config_entry.data, CONF_PLUGIN_IP: OTHER_PLUGIN_IP},
    )

    result = await mock_config_entry.start_reauth_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": next_step_id}
    )
    assert result["step_id"] == next_step_id
    assert _plugin_ip_select(result)["default"] == OTHER_PLUGIN_IP


async def test_reauth_unique_id_mismatch(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_setup_entry: AsyncMock,
    mock_config_entry: MockConfigEntry,
    pki_dir: Path,
):
    """Reauth aborts when a different panel answers, protecting the entry."""
    mock_config_entry.add_to_hass(hass)
    mock_qolsys_controller.panel.MAC_ADDRESS = "11:22:33:44:55:66"

    result = await mock_config_entry.start_reauth_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "existing_pki"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], EXISTING_PKI_USER_INPUT
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "unique_id_mismatch"


async def test_options_flow(
    hass: HomeAssistant,
    mock_setup_entry: AsyncMock,
    mock_config_entry: MockConfigEntry,
):
    """Test the options flow."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(mock_config_entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"

    advanced = {
        OPTION_MQTT_QOS: "1",
        OPTION_MQTT_TIMEOUT: 60,
        OPTION_MQTT_COMMAND_TIMEOUT: 45,
    }
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**OPTIONS_USER_INPUT, SECTION_ADVANCED: advanced}
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert dict(mock_config_entry.options) == {
        **OPTIONS_USER_INPUT,
        **advanced,
        OPTION_MQTT_QOS: 1,
    }


async def test_options_flow_keeps_stored_qos(
    hass: HomeAssistant,
    mock_setup_entry: AsyncMock,
    mock_config_entry: MockConfigEntry,
):
    """A QoS already stored as an int pre-fills the select and stays an int."""
    mock_config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        mock_config_entry, options={OPTION_MQTT_QOS: 2}
    )
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(mock_config_entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**OPTIONS_USER_INPUT, SECTION_ADVANCED: {}}
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert mock_config_entry.options[OPTION_MQTT_QOS] == 2
    assert type(mock_config_entry.options[OPTION_MQTT_QOS]) is int


async def test_options_flow_advanced_defaults_from_controller(
    hass: HomeAssistant,
    mock_setup_entry: AsyncMock,
    mock_config_entry: MockConfigEntry,
):
    """Advanced options default to the qolsys-controller settings."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    defaults = qolsys_controller().settings

    result = await hass.config_entries.options.async_init(mock_config_entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**OPTIONS_USER_INPUT, SECTION_ADVANCED: {}}
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert mock_config_entry.options[OPTION_MQTT_QOS] == defaults.mqtt_qos
    assert mock_config_entry.options[OPTION_MQTT_TIMEOUT] == defaults.mqtt_timeout
    assert (
        mock_config_entry.options[OPTION_MQTT_COMMAND_TIMEOUT]
        == defaults.mqtt_command_timeout
    )


@pytest.mark.parametrize(
    "advanced",
    [
        {OPTION_MQTT_QOS: "3"},
        {OPTION_MQTT_TIMEOUT: 0},
        {OPTION_MQTT_TIMEOUT: 65536},
        {OPTION_MQTT_COMMAND_TIMEOUT: 0},
    ],
)
async def test_options_flow_rejects_invalid_advanced(
    hass: HomeAssistant,
    mock_setup_entry: AsyncMock,
    mock_config_entry: MockConfigEntry,
    advanced: dict[str, int | str],
):
    """Out-of-range advanced options are rejected by the form."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(mock_config_entry.entry_id)
    with pytest.raises(InvalidData):
        await hass.config_entries.options.async_configure(
            result["flow_id"], {**OPTIONS_USER_INPUT, SECTION_ADVANCED: advanced}
        )


async def test_reauth_tolerates_newline_unique_id(
    hass: HomeAssistant,
    mock_qolsys_controller: MagicMock,
    mock_setup_entry: AsyncMock,
    pki_dir: Path,
):
    """An IQ2+ trailing-newline unique_id still matches the clean panel MAC."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=f"Qolsys Panel ({PANEL_MAC})",
        data=EXPECTED_ENTRY_DATA,
        unique_id=f"{PANEL_MAC}\n",
        version=1,
        minor_version=0,
    )
    entry.add_to_hass(hass)

    result = await entry.start_reauth_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "existing_pki"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], EXISTING_PKI_USER_INPUT
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
