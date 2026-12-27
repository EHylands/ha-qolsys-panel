"""No live panel writes: command transport is mocked throughout."""

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from qolsys_controller.enum_qolsys import ControllerState

from custom_components.qolsys_panel.number import (
    DEFINITIONS,
    PanelSettingNumber,
    async_setup_entry as number_setup,
    read_int,
)
from custom_components.qolsys_panel.panel_settings import (
    SWITCH_SETTINGS,
    observed_settings,
    read_bool,
)
from custom_components.qolsys_panel.switch import PanelSettingSwitch, async_setup_entry
from homeassistant.exceptions import HomeAssistantError


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("true", True),
        ("false", False),
        ("TRUE", True),
        ("", None),
        ("unknown", None),
        (None, None),
        ("1", None),
    ],
)
def test_boolean_fail_closed(value, expected):
    assert read_bool(value) is expected


def controller(values):
    c = MagicMock()
    c.controller_state = ControllerState.CONNECTED
    c.panel.db.get_setting_panel.side_effect = lambda k: values.get(k, "")
    c.state.partitions = []
    c.state.automation_devices = []
    c.settings.random_mac = "existing-client"
    return c


async def test_setup_creates_only_observed_controls_and_never_writes(hass):
    c = controller({"TROUBLEBEEPS_FOR_SENSOR_LOW_BATTERY": "true"})
    entry = MagicMock()
    entry.runtime_data = c
    entry.unique_id = "panel"
    add = MagicMock()
    await async_setup_entry(hass, entry, add)
    entities = add.call_args.args[0]
    assert len(entities) == 1
    assert entities[0].is_on is True
    c.enqueue_mqtt_command.assert_not_called()
    assert not any("doorbell" in d.key.lower() for d in SWITCH_SETTINGS)


@pytest.mark.parametrize("grade", ["true", "", "unknown"])
async def test_compliance_unknown_or_locked_rejects_writes(grade):
    c = controller({"TROUBLEBEEPS_FOR_SENSOR_LOW_BATTERY": "true", "EN_GRADE_2": grade})
    d = next(d for d in SWITCH_SETTINGS if d.enum_id == 75)
    entity = PanelSettingSwitch(c, "panel", d)
    with pytest.raises(HomeAssistantError):
        await entity.async_turn_off()
    c.enqueue_mqtt_command.assert_not_called()


async def test_write_uses_audited_command_and_requires_state_confirmation():
    vals = {"TROUBLEBEEPS_FOR_SENSOR_LOW_BATTERY": "true", "EN_GRADE_2": "false"}
    c = controller(vals)
    d = next(d for d in SWITCH_SETTINGS if d.enum_id == 75)
    e = PanelSettingSwitch(c, "panel", d)
    e.async_write_ha_state = MagicMock()
    cmd = MagicMock()

    async def confirm():
        vals[d.key] = "false"
        return {"responseStatus": "success"}

    cmd.send_command = confirm
    with patch(
        "custom_components.qolsys_panel.panel_settings.MQTTCommand_Panel",
        return_value=cmd,
    ):
        await e.async_turn_off()
    payload = json.loads(cmd.append_ipc_request.call_args.args[0][0]["dataValue"])
    assert payload == {
        "operation_name": "updatePanelSetting",
        "partitionID": 0,
        "key": d.key,
        "value": False,
        "enumID": 75,
        "operation_source": 1,
        "macAddress": "existing-client",
    }
    e.async_write_ha_state.assert_called_once()


async def test_rejected_ack_never_sets_optimistic_state():
    c = controller({"TOUCH_SOUNDS": "true"})
    e = PanelSettingSwitch(
        c, "panel", next(d for d in SWITCH_SETTINGS if d.key == "TOUCH_SOUNDS")
    )
    cmd = MagicMock()
    cmd.send_command = AsyncMock(return_value={"responseStatus": "fail"})
    with (
        patch(
            "custom_components.qolsys_panel.panel_settings.MQTTCommand_Panel",
            return_value=cmd,
        ),
        pytest.raises(HomeAssistantError),
    ):
        await e.async_turn_off()
    assert e.is_on is True


def test_observed_snapshot_does_not_include_secrets():
    c = controller({"PANEL_VOLUME": "5", "CUSTOMER_ACCOUNT": "secret"})
    assert observed_settings(c)["PANEL_VOLUME"] == "5"
    assert "CUSTOMER_ACCOUNT" not in observed_settings(c)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("3", 3),
        ("60", 60),
        ("2", None),
        ("61", None),
        ("", None),
        ("3.0", None),
        ("unknown", None),
    ],
)
def test_numeric_capability_range(value, expected):
    assert read_int(value, 3, 60) == expected


def test_native_number_state_is_numeric_not_bound_method():
    d, lo, hi, unit = DEFINITIONS[1]
    c = controller({d.key: "30"})
    e = PanelSettingNumber(c, "panel", d, minimum=lo, maximum=hi, unit=unit)
    assert e.native_value == 30
    assert e.state == 30
    assert e.available is True


async def test_unknown_and_absent_settings_stay_hidden(hass):
    for values in ({}, {"TOUCH_SOUNDS": "unknown", "SCREEN_LOCK": "1"}):
        c = controller(values)
        entry = MagicMock()
        entry.runtime_data = c
        entry.unique_id = "panel"
        add = MagicMock()
        await async_setup_entry(hass, entry, add)
        assert add.call_args.args[0] == []
        c.enqueue_mqtt_command.assert_not_called()


async def test_number_setup_and_entity_lifecycle_never_write(hass):
    c = controller({"TROBLEBEEPSTIMEOUT": "30", "TOUCH_SOUNDS": "true"})
    entry = MagicMock()
    entry.runtime_data = c
    entry.unique_id = "panel"
    for setup in (async_setup_entry, number_setup):
        for _ in range(2):
            add = MagicMock()
            await setup(hass, entry, add)
            for entity in add.call_args.args[0]:
                await entity.async_added_to_hass()
                await entity.async_will_remove_from_hass()
    c.enqueue_mqtt_command.assert_not_called()
    c.commands.panel.change_master_volume_level.assert_not_called()
