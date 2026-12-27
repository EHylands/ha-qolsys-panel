"""Switch platform for Qolsys Panel."""

from __future__ import annotations

from typing import Any

from qolsys_controller import qolsys_controller
from qolsys_controller.automation.service_outlet import OutletService

from homeassistant.components.switch import SwitchDeviceClass, SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from . import QolsysPanelConfigEntry
from .const import DOMAIN
from .entity import QolsysAutomationDeviceEntity, QolsysPartitionEntity
from .panel_settings import SWITCH_SETTINGS, PanelSettingEntity, read_bool

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: QolsysPanelConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up switch."""
    QolsysPanel = config_entry.runtime_data
    if (unique_id := config_entry.unique_id) is None:
        raise ConfigEntryError(
            translation_domain=DOMAIN, translation_key="missing_unique_id"
        )

    entities: list[SwitchEntity] = []

    for partition in QolsysPanel.state.partitions:
        switch_exit_sounds = PartitionSwitch_ExitSounds(
            QolsysPanel, partition.id, unique_id
        )
        switch_arm_instant_stay = PartitionSwitch_ArmStayInstant(
            QolsysPanel, partition.id, unique_id
        )
        switch_silent_disarming = PartitionSwitch_SilentDisarming(
            QolsysPanel, partition.id, unique_id
        )
        switch_entry_delay = PartitionSwitch_EntryDelay(
            QolsysPanel, partition.id, unique_id
        )
        switch_force_arm = PartitionSwitch_ForceArm(
            QolsysPanel, partition.id, unique_id
        )
        entities.append(switch_exit_sounds)
        entities.append(switch_arm_instant_stay)
        entities.append(switch_silent_disarming)
        entities.append(switch_entry_delay)
        entities.append(switch_force_arm)

    # Append Automation Device Outlets
    for device in QolsysPanel.state.automation_devices:
        for service in device.service_get_protocol(OutletService):  # type: ignore[type-abstract]
            entities.append(
                AutomationDevice_Outlet(
                    QolsysPanel,
                    device.virtual_node_id,
                    service.endpoint,
                    unique_id,
                )
            )

    for description in SWITCH_SETTINGS:
        if (
            read_bool(QolsysPanel.panel.db.get_setting_panel(description.key))
            is not None
        ):
            entities.append(PanelSettingSwitch(QolsysPanel, unique_id, description))
    async_add_entities(entities)


class AutomationDevice_Outlet(QolsysAutomationDeviceEntity, SwitchEntity):
    """Automation Device Switch Entity"""

    def __init__(
        self,
        QolsysPanel: qolsys_controller,
        virtual_node_id: str,
        endpoint: int,
        unique_id: str,
    ) -> None:
        super().__init__(QolsysPanel, virtual_node_id, unique_id)
        self._attr_unique_id = f"{self._autdev_unique_id}_outlet{endpoint}"
        service = self._autdev.service_get(OutletService, endpoint)  # type: ignore[type-abstract]
        assert service is not None
        self._service: OutletService = service
        self._attr_name = f"Outlet{'' if endpoint == 0 else endpoint} - {self._service.automation_device.device_name}"
        self._attr_device_class = SwitchDeviceClass.OUTLET

    @property
    def is_on(self) -> bool | None:
        return self._service.is_on

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._async_command(self._service.turn_on())

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._async_command(self._service.turn_off())


class PartitionSwitch_ExitSounds(QolsysPartitionEntity, SwitchEntity, RestoreEntity):
    """A switch entity for partition exit sounds."""

    def __init__(
        self, QolsysPanel: qolsys_controller, partition_id: str, unique_id: str
    ) -> None:
        """Set up a switch entity for a partition exit sounds."""
        super().__init__(QolsysPanel, partition_id, unique_id)
        self._attr_unique_id = f"{self._partition_unique_id}_arming_exit_sounds"
        self._attr_name = "Exit Sounds"
        self._attr_translation_key = "exit_sounds"
        self._attr_device_class = SwitchDeviceClass.SWITCH

    async def async_added_to_hass(self) -> None:
        """Restore previous state on restart."""
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()

        if last_state and last_state.state == "on":
            self._partition.command_exit_sounds = True
        else:
            self._partition.command_exit_sounds = False

    @property
    def is_on(self) -> bool:
        """Return if the switch is on."""
        return self._partition.command_exit_sounds

    def turn_on(self, **kwargs: Any) -> None:
        """Turn the switch on."""
        self._partition.command_exit_sounds = True

    def turn_off(self, **kwargs: Any) -> None:
        """Turn the switch off."""
        self._partition.command_exit_sounds = False


class PartitionSwitch_EntryDelay(QolsysPartitionEntity, SwitchEntity, RestoreEntity):
    """A switch entity for partition entry_delay."""

    def __init__(
        self, QolsysPanel: qolsys_controller, partition_id: str, unique_id: str
    ) -> None:
        """Set up a switch entity for a partition entry_delay."""
        super().__init__(QolsysPanel, partition_id, unique_id)
        self._attr_unique_id = f"{self._partition_unique_id}_command_arm_entry_delay"
        self._attr_name = "Entry Delay"
        self._attr_translation_key = "entry_delay"
        self._attr_device_class = SwitchDeviceClass.SWITCH

    async def async_added_to_hass(self) -> None:
        """Restore previous state on restart."""
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()

        if last_state and last_state.state == "on":
            self._partition.command_arm_entry_delay = True
        else:
            self._partition.command_arm_entry_delay = False

    @property
    def is_on(self) -> bool:
        """Return if the switch is on."""
        return self._partition.command_arm_entry_delay

    def turn_on(self, **kwargs: Any) -> None:
        """Turn the switch on."""
        self._partition.command_arm_entry_delay = True

    def turn_off(self, **kwargs: Any) -> None:
        """Turn the switch off."""
        self._partition.command_arm_entry_delay = False


class PartitionSwitch_ForceArm(QolsysPartitionEntity, SwitchEntity):
    """A switch entity for partition force arm.

    Force arm is a one-shot flag: when on, the next arm command bypasses open
    zones even when the panel's auto-bypass setting is disabled. The library
    resets the flag to off after a successful arm, so (unlike the other
    partition switches) this switch is not a persisted preference and does not
    restore its state across restarts.
    """

    def __init__(
        self, QolsysPanel: qolsys_controller, partition_id: str, unique_id: str
    ) -> None:
        """Set up a switch entity for a partition force arm."""
        super().__init__(QolsysPanel, partition_id, unique_id)
        self._attr_unique_id = f"{self._partition_unique_id}_command_force_arm"
        self._attr_name = "Force Arm"
        self._attr_translation_key = "force_arm"
        self._attr_device_class = SwitchDeviceClass.SWITCH

    @property
    def is_on(self) -> bool:
        """Return if the switch is on."""
        return self._partition.command_force_arm

    def turn_on(self, **kwargs: Any) -> None:
        """Turn the switch on."""
        self._partition.command_force_arm = True

    def turn_off(self, **kwargs: Any) -> None:
        """Turn the switch off."""
        self._partition.command_force_arm = False


class PartitionSwitch_ArmStayInstant(
    QolsysPartitionEntity, SwitchEntity, RestoreEntity
):
    """A switch entity for partition exit sounds."""

    def __init__(
        self, QolsysPanel: qolsys_controller, partition_id: str, unique_id: str
    ) -> None:
        """Set up a switch entity for a partition exit sounds."""
        super().__init__(QolsysPanel, partition_id, unique_id)
        self._attr_unique_id = f"{self._partition_unique_id}_arm_stay_instant"
        self._attr_name = "Arm Stay Instant"
        self._attr_translation_key = "arm_stay_instant"
        self._attr_device_class = SwitchDeviceClass.SWITCH

    async def async_added_to_hass(self) -> None:
        """Restore previous state on restart."""
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()

        if last_state and last_state.state == "on":
            self._partition.command_arm_stay_instant = True
        else:
            self._partition.command_arm_stay_instant = False

    @property
    def is_on(self) -> bool:
        """Return if the switch is on."""
        return self._partition.command_arm_stay_instant

    def turn_on(self, **kwargs: Any) -> None:
        """Turn the switch on."""
        self._partition.command_arm_stay_instant = True

    def turn_off(self, **kwargs: Any) -> None:
        """Turn the switch off."""
        self._partition.command_arm_stay_instant = False


class PartitionSwitch_SilentDisarming(
    QolsysPartitionEntity, SwitchEntity, RestoreEntity
):
    """A switch entity for partition silent disarming."""

    def __init__(
        self, QolsysPanel: qolsys_controller, partition_id: str, unique_id: str
    ) -> None:
        """Set up a switch entity for a partition silent disarming."""
        super().__init__(QolsysPanel, partition_id, unique_id)
        self._attr_unique_id = f"{self._partition_unique_id}_arm_stay_silent_disarming"
        self._attr_name = "Arm Stay Silent Disarming"
        self._attr_translation_key = "arm_stay_silent_disarming"
        self._attr_device_class = SwitchDeviceClass.SWITCH

    async def async_added_to_hass(self) -> None:
        """Restore previous state on restart."""
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()

        if last_state and last_state.state == "on":
            self._partition.command_arm_stay_silent_disarming = True
        else:
            self._partition.command_arm_stay_silent_disarming = False

    @property
    def is_on(self) -> bool:
        """Return if the switch is on."""
        return self._partition.command_arm_stay_silent_disarming

    def turn_on(self, **kwargs: Any) -> None:
        """Turn the switch on."""
        self._partition.command_arm_stay_silent_disarming = True

    def turn_off(self, **kwargs: Any) -> None:
        """Turn the switch off."""
        self._partition.command_arm_stay_silent_disarming = False


class PanelSettingSwitch(PanelSettingEntity, SwitchEntity):
    @property
    def available(self) -> bool:
        return super().available and read_bool(self.setting_value()) is not None

    @property
    def is_on(self) -> bool | None:
        return read_bool(self.setting_value())

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.write(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.write(False)
