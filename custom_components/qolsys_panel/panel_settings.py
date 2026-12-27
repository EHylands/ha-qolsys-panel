"""Firmware-audited panel settings. Never write during setup or state refresh."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
import json

from qolsys_controller import qolsys_controller
from qolsys_controller.enum_qolsys import QolsysNotification
from qolsys_controller.mqtt_command import MQTTCommand_Panel

from homeassistant.const import EntityCategory
from homeassistant.exceptions import HomeAssistantError

from .const import DOMAIN
from .entity import QolsysPanelEntity


@dataclass(frozen=True)
class PanelSetting:
    key: str
    name: str
    enum_id: int


# Each ID is traced to the shipped IQ2 2.8.1 preference and PanelInfo enum.
# Only panel-wide features; no doorbell, siren, camera or optional-radio controls.
SWITCH_SETTINGS = (
    PanelSetting("ENABLE_ALL_TROUBLE_BEEPS", "Trouble beeps", 111),
    PanelSetting(
        "TROUBLEBEEPS_FOR_SENSOR_LOW_BATTERY", "Sensor low battery trouble beeps", 75
    ),
    PanelSetting(
        "TROUBLEBEEPS_FOR_SENSOR_TAMPERED_STATE", "Sensor tamper trouble beeps", 76
    ),
    PanelSetting(
        "TROUBLEBEEPS_FOR_PANEL_TAMPERED_STATE", "Panel tamper trouble beeps", 112
    ),
    PanelSetting("TOUCH_SOUNDS", "Touch sounds", 140),
    PanelSetting("LED_INDICATOR_ALWAYS", "LED indicator always on", 226),
    PanelSetting("SCREEN_LOCK", "Screen lock", 197),
    PanelSetting("AUTO_STAY", "Auto stay", 20),
    PanelSetting("SECURE_ARMING", "Secure arming", 35),
    PanelSetting("AUTO_EXIT_EXTENSION", "Auto exit time extension", 84),
    PanelSetting("AUTO_BYPASS", "Auto bypass", 19),
    PanelSetting("FINAL_EXIT_DOOR_ARMING", "Final exit door arming", 248),
    PanelSetting("NO_ARM_LOW_BATTERY", "Refuse arming on low battery", 36),
)


def read_bool(value: object) -> bool | None:
    if isinstance(value, bool):
        return value
    if isinstance(value, str) and value.lower() in ("true", "false"):
        return value.lower() == "true"
    return None


def observed_settings(controller: qolsys_controller) -> dict[str, str]:
    """Read the existing synchronized database; no panel request or credential output."""
    keys = {d.key for d in SWITCH_SETTINGS} | {
        "EN_GRADE_2",
        "PANEL_VOLUME",
        "TROBLEBEEPSTIMEOUT",
        "LAST_UPDATED_PATCH",
        "PATCH_LEVEL",
        "ANDROID_VERSION",
        "SYSTEM_PIC_VERSION",
    }
    return {k: controller.panel.db.get_setting_panel(k) for k in sorted(keys)}


class PanelSettingEntity(QolsysPanelEntity):
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(
        self, controller: qolsys_controller, unique_id: str, description: PanelSetting
    ) -> None:
        super().__init__(controller, unique_id)
        self.description = description
        self._attr_unique_id = f"{unique_id}_setting_{description.key.lower()}"
        self._attr_translation_key = description.key.lower()

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.QolsysPanel.state.register(
            QolsysNotification.PANEL_SETTINGS_UPDATE, self.schedule_update_ha_state
        )

    async def async_will_remove_from_hass(self) -> None:
        self.QolsysPanel.state.unregister(
            QolsysNotification.PANEL_SETTINGS_UPDATE, self.schedule_update_ha_state
        )
        await super().async_will_remove_from_hass()

    def setting_value(self) -> str:
        return self.QolsysPanel.panel.db.get_setting_panel(self.description.key)

    async def write(self, value: bool | int) -> None:
        if not self.available:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="panel_setting_unavailable"
            )
        # Preserve the firmware's EN Grade 2 restriction. Unknown is fail-closed.
        if self.description.enum_id in {75, 76, 77, 111, 112}:
            grade = read_bool(self.QolsysPanel.panel.db.get_setting_panel("EN_GRADE_2"))
            if grade is not False:
                raise HomeAssistantError(
                    "Trouble settings are locked or compliance mode is unknown"
                )
        operation = {
            "operation_name": "updatePanelSetting",
            "partitionID": 0,
            "key": self.description.key,
            "value": value,
            "enumID": self.description.enum_id,
            "operation_source": 1,
            "macAddress": self.QolsysPanel.settings.random_mac,
        }
        command = MQTTCommand_Panel(self.QolsysPanel)
        command.append_ipc_request(
            [{"dataType": "string", "dataValue": json.dumps(operation)}]
        )
        response = await command.send_command()
        if (
            not isinstance(response, dict)
            or response.get("responseStatus") != "success"
        ):
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="panel_setting_rejected"
            )
        # Only the authoritative database update establishes success; never optimistic.
        expected = str(value).lower()
        for _ in range(50):
            if str(self.setting_value()).lower() == expected:
                self.async_write_ha_state()
                return
            await asyncio.sleep(0.1)
        raise HomeAssistantError(
            "Panel acknowledged the request but did not confirm the new setting"
        )
