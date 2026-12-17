"""Support for Qolsys Panel binary sensors."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import logging
import time
from typing import Any

from qolsys_controller import qolsys_controller
from qolsys_controller.automation.service_notification import NotificationService
from qolsys_controller.automation.service_status import StatusService
from qolsys_controller.enum_qolsys import (
    PartitionAlarmType,
    PartitionQuickExitState,
    QolsysNotification,
    QolsysNotificationType,
    ZoneSensorType,
)

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import CALLBACK_TYPE, HomeAssistant
from homeassistant.exceptions import ConfigEntryError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_call_later

from . import QolsysPanelConfigEntry
from .const import DOMAIN
from .entity import (
    QolsysAutomationDeviceEntity,
    QolsysIpCameraEntity,
    QolsysPanelEntity,
    QolsysPanelSensorEntity,
    QolsysPartitionEntity,
    QolsysZoneEntity,
)

_LOGGER = logging.getLogger(__name__)

PARALLEL_UPDATES = 0


PRESS_RESET_SECONDS = 0.5
DEBOUNCE_SECONDS = 0.3
ALARM_TYPE_ARRAY = ["Police", "Fire", "Auxiliary", "Gaz"]

PANEL_SENSOR = [
    BinarySensorEntityDescription(
        key="AC_STATUS",
        entity_registry_enabled_default=True,
        translation_key="panel_ac_status",
        device_class=BinarySensorDeviceClass.PLUG,
    ),
    BinarySensorEntityDescription(
        key="PANEL_TAMPER_STATE",
        translation_key="panel_tamper_state",
        entity_registry_enabled_default=True,
        device_class=BinarySensorDeviceClass.TAMPER,
    ),
    BinarySensorEntityDescription(
        key="BATTERY_STATUS",
        translation_key="panel_battery_status",
        entity_registry_enabled_default=True,
        device_class=BinarySensorDeviceClass.BATTERY,
    ),
    BinarySensorEntityDescription(
        key="FAIL_TO_COMMUNICATE",
        translation_key="panel_fail_to_communicate",
        entity_registry_enabled_default=True,
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
    ),
    BinarySensorEntityDescription(
        key="ZWAVE_CONTROLLER",
        translation_key="panel_zwave_controller",
        entity_registry_enabled_default=True,
    ),
    BinarySensorEntityDescription(
        key="SECURE_ARMING",
        translation_key="panel_secure_arming",
        entity_registry_enabled_default=True,
    ),
    BinarySensorEntityDescription(
        key="AUTO_STAY",
        translation_key="panel_auto_stay",
        entity_registry_enabled_default=True,
    ),
    BinarySensorEntityDescription(
        key="AUTO_ARM_STAY",
        translation_key="panel_auto_arm_stay",
        entity_registry_enabled_default=True,
    ),
    BinarySensorEntityDescription(
        key="CONTROL_4",
        translation_key="panel_control_4",
        entity_registry_enabled_default=True,
    ),
    BinarySensorEntityDescription(
        key="AUTO_BYPASS",
        translation_key="panel_auto_bypass",
        entity_registry_enabled_default=True,
    ),
]


@dataclass(frozen=True, kw_only=True)
class QolsysNotificationBinarySensorEntityDescription(BinarySensorEntityDescription):
    """Describes a binary sensor backed by an automation device notification state."""

    notification_type: QolsysNotificationType


# Mirrors the Z-Wave JS notification binary sensors for the same event groups.
NOTIFICATION_SENSORS: tuple[QolsysNotificationBinarySensorEntityDescription, ...] = (
    QolsysNotificationBinarySensorEntityDescription(
        key="intrusion",
        translation_key="notification_intrusion",
        notification_type=QolsysNotificationType.INTRUSION,
        device_class=BinarySensorDeviceClass.SAFETY,
    ),
    QolsysNotificationBinarySensorEntityDescription(
        key="door",
        translation_key="notification_door",
        notification_type=QolsysNotificationType.DOOR,
        device_class=BinarySensorDeviceClass.DOOR,
    ),
    QolsysNotificationBinarySensorEntityDescription(
        key="motion",
        translation_key="notification_motion",
        notification_type=QolsysNotificationType.MOTION,
        device_class=BinarySensorDeviceClass.MOTION,
    ),
    QolsysNotificationBinarySensorEntityDescription(
        key="glass_breakage",
        translation_key="notification_glass_breakage",
        notification_type=QolsysNotificationType.GLASS_BREAKAGE,
        device_class=BinarySensorDeviceClass.SAFETY,
    ),
    QolsysNotificationBinarySensorEntityDescription(
        key="tamper",
        translation_key="notification_tamper",
        notification_type=QolsysNotificationType.TAMPER,
        device_class=BinarySensorDeviceClass.TAMPER,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: QolsysPanelConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up binary sensors."""
    entities: list[BinarySensorEntity] = []
    QolsysPanel = config_entry.runtime_data

    if (unique_id := config_entry.unique_id) is None:
        raise ConfigEntryError(
            translation_domain=DOMAIN, translation_key="missing_unique_id"
        )

    # Add Doorbell Binary Sensor
    entities.append(QolsysDoorbellSensor(hass, QolsysPanel, unique_id))

    # Add Chime Binary Sensor
    entities.append(QolsysChimeSensor(hass, QolsysPanel, unique_id))

    # Add Zones Binary Sensor (status)
    for zone in QolsysPanel.state.zones:
        entities.append(ZonesSensor(QolsysPanel, zone.zone_id, unique_id))
        entities.append(ZoneSensor_Unreachable(QolsysPanel, zone.zone_id, unique_id))
        entities.append(ZoneSensor_Tamper(QolsysPanel, zone.zone_id, unique_id))

        if zone.is_battery_enabled() and not zone.is_powerg_battery_level_enabled():
            entities.append(
                ZoneSensor_BatteryStatus(QolsysPanel, zone.zone_id, unique_id)
            )

        if zone.is_ac_enabled():
            entities.append(ZoneSensor_ACStatus(QolsysPanel, zone.zone_id, unique_id))

    for sensor in PANEL_SENSOR:
        entities.append(PanelSensor(QolsysPanel, unique_id, sensor))

    # Add Partition Binary Sensors
    for partition in QolsysPanel.state.partitions:
        # Add Partition Alarm Type Binary Sensors (Police, Fire, Auxiliary, Gaz)
        for alarm_type in ALARM_TYPE_ARRAY:
            entities.append(
                PartitionAlarmSensor(QolsysPanel, partition.id, unique_id, alarm_type)
            )

        entities.append(PartitionExitSoundSensor(QolsysPanel, partition.id, unique_id))
        entities.append(PartitionEntryDelaySensor(QolsysPanel, partition.id, unique_id))
        entities.append(PartitionQuickExitSensor(QolsysPanel, partition.id, unique_id))

    # Add Automation Device Status Sensors
    for device in QolsysPanel.state.automation_devices:
        for service in device.service_get_protocol(StatusService):  # type: ignore[type-abstract]
            entities.append(
                AutomationDevice_Status(
                    QolsysPanel,
                    device.virtual_node_id,
                    service.endpoint,
                    unique_id,
                )
            )

    # Add Automation Device Notification Sensors (intrusion, door, motion, glass breakage, tamper)
    for device in QolsysPanel.state.automation_devices:
        for service in device.service_get_protocol(NotificationService):
            if not isinstance(service, NotificationService):
                continue
            entities.extend(
                AutomationDevice_Notification(
                    QolsysPanel,
                    device.virtual_node_id,
                    service.endpoint,
                    unique_id,
                    description,
                )
                for description in NOTIFICATION_SENSORS
                if service.supports(description.notification_type)
            )

    # Add IP (doorbell) Camera Binary Sensors (motion and key press)
    for camera in QolsysPanel.state.ip_cameras:
        entities.append(
            QolsysIpCameraMotionSensor(QolsysPanel, camera.camera_id, unique_id)
        )
        entities.append(
            QolsysIpCameraPressSensor(QolsysPanel, camera.camera_id, unique_id)
        )

    async_add_entities(entities)


class PartitionExitSoundSensor(QolsysPartitionEntity, BinarySensorEntity):
    """A binary sensor entity for partition exit sound."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self, QolsysPanel: qolsys_controller, partition_id: str, unique_id: str
    ) -> None:
        """Binary sensor entity for partition exit sound status."""
        super().__init__(QolsysPanel, partition_id, unique_id)
        self._attr_unique_id = f"{self._partition_unique_id}_panel_exit_sounds"
        self._attr_translation_key = "partition_exit_sounds"

    @property
    def is_on(self) -> bool:
        """Return if this partition exit sound is on."""
        return self._partition.exit_sounds


class PartitionEntryDelaySensor(QolsysPartitionEntity, BinarySensorEntity):
    """A binary sensor entity for partition entry delay."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self, QolsysPanel: qolsys_controller, partition_id: str, unique_id: str
    ) -> None:
        """Set up a binary sensor entity partition entry delay."""
        super().__init__(QolsysPanel, partition_id, unique_id)
        self._attr_unique_id = f"{self._partition_unique_id}_panel_entry_delays"
        self._attr_translation_key = "partition_entry_delays"

    @property
    def is_on(self) -> bool:
        """Return if this partition entry delay is on."""
        return self._partition.entry_delays


class PartitionQuickExitSensor(QolsysPartitionEntity, BinarySensorEntity):
    """A binary sensor entity for a partition quick exit window."""

    _attr_device_class = BinarySensorDeviceClass.RUNNING

    def __init__(
        self, QolsysPanel: qolsys_controller, partition_id: str, unique_id: str
    ) -> None:
        """Set up a binary sensor entity for partition quick exit."""
        super().__init__(QolsysPanel, partition_id, unique_id)
        self._attr_unique_id = f"{self._partition_unique_id}_quick_exit"
        self._attr_translation_key = "partition_quick_exit"

    @property
    def is_on(self) -> bool:
        """Return True while a quick exit window is active on this partition."""
        return self._partition.quick_exit_state == PartitionQuickExitState.STARTED

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose quick exit state and countdown timing for dashboards."""
        return {
            "quick_exit_state": self._partition.quick_exit_state,
            "delay": self._partition.quick_exit_delay,
            "start_time": self._partition.quick_exit_start_time,
        }


class PartitionAlarmSensor(QolsysPartitionEntity, BinarySensorEntity):
    """A binary sensor entity showing partition alarm."""

    alarm_type_array = ["Police", "Fire", "Auxiliary", "Gaz"]

    def __init__(
        self,
        QolsysPanel: qolsys_controller,
        partition_id: str,
        unique_id: str,
        alarm_type: str,
    ) -> None:
        """Set up a binary sensor entity for partition alarm type."""
        super().__init__(QolsysPanel, partition_id, unique_id)
        self.QolsysPanel = QolsysPanel
        self._alarm_type = alarm_type
        self._attr_translation_key = f"partition_alarm_{alarm_type.lower()}"
        self._attr_unique_id = f"{self._partition_unique_id}_alarm_{alarm_type.lower()}"

    @property
    def is_on(self) -> bool:
        """Return if this partition alarm status."""
        partition_alarm = self._partition.alarm_type_array

        match self._alarm_type:
            case "Police":
                if (
                    PartitionAlarmType.POLICE_EMERGENCY in partition_alarm
                    or PartitionAlarmType.SILENT_POLICE_EMERGENCY in partition_alarm
                ):
                    return True

            case "Fire":
                if PartitionAlarmType.FIRE_EMERGENCY in partition_alarm:
                    return True

            case "Auxiliary":
                if (
                    PartitionAlarmType.AUXILIARY_EMERGENCY in partition_alarm
                    or PartitionAlarmType.SILENT_AUXILIARY_EMERGENCY in partition_alarm
                ):
                    return True

            case "Gaz":
                if PartitionAlarmType.GAZ_CO in partition_alarm:
                    return True

        return False


class PanelSensor(QolsysPanelSensorEntity, BinarySensorEntity):
    """A binary sensor entity for each panel sensor on Qolsys Panel."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    entity_description: BinarySensorEntityDescription

    def __init__(
        self,
        QolsysPanel: qolsys_controller,
        unique_id: str,
        entity_description: BinarySensorEntityDescription,
    ) -> None:
        """Set up a binary sensor entity for each panel sensor on Qolsys Panel."""
        super().__init__(QolsysPanel, entity_description.key, unique_id)
        self.entity_description = entity_description
        self._attr_unique_id = self._panelsensor_unique_id
        self._attr_translation_key = f"panel_{entity_description.key.lower()}"

    @property
    def is_on(self) -> bool:
        """Return if this fault has occurred."""

        match self.entity_description.key:
            case "AC_STATUS":
                return self.QolsysPanel.panel.AC_STATUS == "ON"

            case "PANEL_TAMPER_STATE":
                return self.QolsysPanel.panel.PANEL_TAMPER_STATE == "1"

            case "BATTERY_STATUS":
                return self.QolsysPanel.panel.BATTERY_STATUS != "OKAY"

            case "FAIL_TO_COMMUNICATE":
                return self.QolsysPanel.panel.FAIL_TO_COMMUNICATE != "true"

            case "ZWAVE_CONTROLLER":
                return self.QolsysPanel.panel.ZWAVE_CONTROLLER == "true"

            case "SECURE_ARMING":
                return self.QolsysPanel.panel.SECURE_ARMING == "true"

            case "AUTO_STAY":
                return self.QolsysPanel.panel.AUTO_STAY == "true"

            case "AUTO_ARM_STAY":
                return self.QolsysPanel.panel.AUTO_ARM_STAY == "true"

            case "CONTROL_4":
                return self.QolsysPanel.panel.CONTROL_4 == "true"

            case "AUTO_BYPASS":
                return self.QolsysPanel.panel.AUTO_BYPASS == "true"

            case _:
                return False  # Default case if no match found, should not happen with current descriptions


class ZoneSensor_Unreachable(QolsysZoneEntity, BinarySensorEntity):
    """A binary sensor entity for a zone unreachable."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self, QolsysPanel: qolsys_controller, zone_id: str, unique_id: str
    ) -> None:
        """Set up a binary sensor entity for a zone unreachable."""
        super().__init__(QolsysPanel, zone_id, unique_id)
        self._attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
        self._attr_unique_id = f"{self._zone_unique_id}_unreachable"
        self._attr_translation_key = "zone_unreachable"

    @property
    def is_on(self) -> bool:
        """Return True while this zone is reachable (CONNECTIVITY: on == connected)."""
        return not self._zone.is_trouble()


class ZoneSensor_Tamper(QolsysZoneEntity, BinarySensorEntity):
    """A binary sensor entity for a zone tamper."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self, QolsysPanel: qolsys_controller, zone_id: str, unique_id: str
    ) -> None:
        """Set up a binary sensor entity for a zone tamper."""
        super().__init__(QolsysPanel, zone_id, unique_id)
        self._attr_device_class = BinarySensorDeviceClass.TAMPER
        self._attr_unique_id = f"{self._zone_unique_id}_tamper"
        self._attr_translation_key = "zone_tamper"

    @property
    def available(self) -> bool:
        """Return False while the zone's tamper state is unknown ."""
        return super().available and self._zone.is_available_tamper()

    @property
    def is_on(self) -> bool:
        """Return if this zone is tampered."""
        return self._zone.is_tampered()


class ZoneSensor_BatteryStatus(QolsysZoneEntity, BinarySensorEntity):
    """A binary sensor entity for a zone battery status."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self, QolsysPanel: qolsys_controller, zone_id: str, unique_id: str
    ) -> None:
        """Set up a binary sensor entity for a zone battery status."""
        super().__init__(QolsysPanel, zone_id, unique_id)
        self._attr_device_class = BinarySensorDeviceClass.BATTERY
        self._attr_unique_id = f"{self._zone_unique_id}_battery_status"
        self._attr_translation_key = "zone_battery_status"

    @property
    def available(self) -> bool:
        """Return False while the zone's readings are stale."""
        return super().available and self._zone.is_available_reading()

    @property
    def is_on(self) -> bool:
        """Return if this zone battery status is low."""
        return self._zone.battery_status != "Normal"


class ZoneSensor_ACStatus(QolsysZoneEntity, BinarySensorEntity):
    """A binary sensor entity for a zone ac status."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self, QolsysPanel: qolsys_controller, zone_id: str, unique_id: str
    ) -> None:
        """Set up a binary sensor entity for a zone ac status."""
        super().__init__(QolsysPanel, zone_id, unique_id)
        self._attr_device_class = BinarySensorDeviceClass.PLUG
        self._attr_unique_id = f"{self._zone_unique_id}_ac_status"
        self._attr_translation_key = "zone_ac_status"

    @property
    def available(self) -> bool:
        """Return False while the zone's readings are stale."""
        return super().available and self._zone.is_available_reading()

    @property
    def is_on(self) -> bool:
        """Return True while this zone has AC power (device_class PLUG: on == plugged in)."""
        return self._zone.ac_status == "Normal"


class ZonesSensor(QolsysZoneEntity, BinarySensorEntity):
    "A binary sensor entity for a zone in a Qolsys Panel."

    _attr_name = None

    def __init__(
        self, QolsysPanel: qolsys_controller, zone_id: str, unique_id: str
    ) -> None:
        """Set up a binary sensor entity for a zone in a Qolsys Panel."""
        super().__init__(QolsysPanel, zone_id, unique_id)
        self._attr_unique_id = self._zone_unique_id

    @property
    def available(self) -> bool:
        """Return False while the zone's open/closed state is unknown."""
        return super().available and self._zone.is_available_status()

    @property
    def is_on(self) -> bool:
        return self._zone.is_on()

    @property
    def device_class(self) -> BinarySensorDeviceClass | None:
        """Return the device class of this point sensor."""

        if self._zone.sensortype == ZoneSensorType.PANEL_MOTION:
            return BinarySensorDeviceClass.MOTION

        if self._zone.sensortype == ZoneSensorType.MOTION:
            return BinarySensorDeviceClass.MOTION

        if self._zone.sensortype == ZoneSensorType.DOOR_WINDOW:
            return BinarySensorDeviceClass.DOOR

        if self._zone.sensortype == ZoneSensorType.PANEL_GLASS_BREAK:
            return BinarySensorDeviceClass.PROBLEM

        if self._zone.sensortype == ZoneSensorType.GLASS_BREAK:
            return BinarySensorDeviceClass.PROBLEM

        if self._zone.sensortype == ZoneSensorType.SMOKE_DETECTOR:
            return BinarySensorDeviceClass.SMOKE

        if self._zone.sensortype == ZoneSensorType.SMOKE_M:
            return BinarySensorDeviceClass.SMOKE

        if self._zone.sensortype == ZoneSensorType.CO_DETECTOR:
            return BinarySensorDeviceClass.CO

        if self._zone.sensortype == ZoneSensorType.AUXILIARY_PENDANT:
            return BinarySensorDeviceClass.SAFETY

        if self._zone.sensortype == ZoneSensorType.WATER:
            return BinarySensorDeviceClass.MOISTURE

        if self._zone.sensortype == ZoneSensorType.BLUETOOTH:
            return None

        if self._zone.sensortype == ZoneSensorType.KEYPAD:
            return BinarySensorDeviceClass.PROBLEM

        if self._zone.sensortype == ZoneSensorType.KEY_FOB:
            return BinarySensorDeviceClass.SAFETY

        if self._zone.sensortype == ZoneSensorType.TILT:
            return BinarySensorDeviceClass.PROBLEM

        if self._zone.sensortype == ZoneSensorType.FREEZE:
            return BinarySensorDeviceClass.COLD

        if self._zone.sensortype == ZoneSensorType.HEAT:
            return BinarySensorDeviceClass.HEAT

        if self._zone.sensortype == ZoneSensorType.DOORBELL:
            return BinarySensorDeviceClass.PRESENCE

        if self._zone.sensortype == ZoneSensorType.TRANSLATOR:
            return BinarySensorDeviceClass.PROBLEM

        return None


class QolsysDoorbellSensor(QolsysPanelEntity, BinarySensorEntity):
    """Binary sensor for a Qolsys doorbell."""

    _attr_has_entity_name = True
    _attr_translation_key = "doorbell"
    _attr_device_class = BinarySensorDeviceClass.OCCUPANCY

    def __init__(
        self, hass: HomeAssistant, QolsysPanel: qolsys_controller, unique_id: str
    ) -> None:
        super().__init__(QolsysPanel, unique_id)
        self.hass = hass
        self._attr_is_on = False
        self._last_press = 0.0
        self._cancel_reset: CALLBACK_TYPE | None = None
        self._attr_unique_id = f"{unique_id}_panel_doorbell"

        # Subscribe to Qolsys doorbell events
        QolsysPanel.state.register(
            QolsysNotification.PANEL_DOORBELL, self._handle_doorbell_event
        )

    def _handle_doorbell_event(self, event_dict: dict[str, Any]) -> None:
        """Called when Qolsys doorbell is pressed."""
        now = time.monotonic()

        # Debounce: ignore rapid presses
        if now - self._last_press < DEBOUNCE_SECONDS:
            return
        self._last_press = now

        # Valid press: update sensor state
        self._attr_is_on = True
        self.async_write_ha_state()

        # Cancel previous reset if exists
        if self._cancel_reset:
            self._cancel_reset()

        # Schedule auto-reset to OFF
        self._cancel_reset = async_call_later(
            self.hass,
            PRESS_RESET_SECONDS,
            self._async_reset,
        )

    async def _async_reset(self, _: datetime) -> None:
        """Reset the sensor to OFF after pulse."""
        self._attr_is_on = False
        self.async_write_ha_state()
        self._cancel_reset = None


class QolsysChimeSensor(QolsysPanelEntity, BinarySensorEntity):
    """Binary sensor for a Qolsys chime."""

    _attr_has_entity_name = True
    _attr_translation_key = "chime"
    _attr_device_class = BinarySensorDeviceClass.OCCUPANCY

    def __init__(
        self, hass: HomeAssistant, QolsysPanel: qolsys_controller, unique_id: str
    ) -> None:
        super().__init__(QolsysPanel, unique_id)
        self.hass = hass
        self._attr_is_on = False
        self._last_press = 0.0
        self._cancel_reset: CALLBACK_TYPE | None = None
        self._attr_unique_id = f"{unique_id}_panel_chime"

        # Subscribe to Qolsys doorbell events
        QolsysPanel.state.register(
            QolsysNotification.PANEL_CHIME, self._handle_chime_event
        )

    def _handle_chime_event(self, event_dict: dict[str, Any]) -> None:
        """Called when Qolsys chime is called."""
        now = time.monotonic()

        # Debounce: ignore rapid presses
        if now - self._last_press < DEBOUNCE_SECONDS:
            return
        self._last_press = now

        # Valid press: update sensor state
        self._attr_is_on = True
        self.async_write_ha_state()

        # Cancel previous reset if exists
        if self._cancel_reset:
            self._cancel_reset()

        # Schedule auto-reset to OFF
        self._cancel_reset = async_call_later(
            self.hass,
            PRESS_RESET_SECONDS,
            self._async_reset,
        )

    async def _async_reset(self, _: datetime) -> None:
        """Reset the sensor to OFF after pulse."""
        self._attr_is_on = False
        self.async_write_ha_state()
        self._cancel_reset = None


class QolsysIpCameraMotionSensor(QolsysIpCameraEntity, BinarySensorEntity):
    """Binary sensor pulsed by an IP camera motion event.

    IP (doorbell) camera motion events are stateless pulses: the sensor turns
    on when the camera reports motion and auto-resets to off a short time later.
    """

    _attr_device_class = BinarySensorDeviceClass.MOTION
    _attr_translation_key = "camera_motion"

    def __init__(
        self, QolsysPanel: qolsys_controller, camera_id: str, unique_id: str
    ) -> None:
        """Set up an IP camera motion binary sensor."""
        super().__init__(QolsysPanel, camera_id, unique_id)
        self._attr_is_on = False
        self._cancel_reset: CALLBACK_TYPE | None = None
        self._attr_unique_id = f"{self._camera_unique_id}_motion"

    def _handle_motion_event(self, event: Any) -> None:
        """Pulse the sensor on when the camera reports motion."""
        self._attr_is_on = True
        self.async_write_ha_state()

        # Cancel any pending reset and schedule a fresh auto-reset to OFF.
        if self._cancel_reset:
            self._cancel_reset()
        self._cancel_reset = async_call_later(
            self.hass,
            PRESS_RESET_SECONDS,
            self._async_reset,
        )

    async def _async_reset(self, _: datetime) -> None:
        """Reset the sensor to OFF after the pulse."""
        self._attr_is_on = False
        self.async_write_ha_state()
        self._cancel_reset = None

    async def async_added_to_hass(self) -> None:
        """Observe the camera motion event."""
        await super().async_added_to_hass()
        self._camera.register(
            QolsysNotification.CAMERA_MOTION_EVENT, self._handle_motion_event
        )

    async def async_will_remove_from_hass(self) -> None:
        """Stop observing the motion event and cancel any pending reset."""
        await super().async_will_remove_from_hass()
        self._camera.unregister(
            QolsysNotification.CAMERA_MOTION_EVENT, self._handle_motion_event
        )
        if self._cancel_reset:
            self._cancel_reset()
            self._cancel_reset = None


class QolsysIpCameraPressSensor(QolsysIpCameraEntity, BinarySensorEntity):
    """Binary sensor pulsed by an IP camera key-press (doorbell) event.

    IP (doorbell) camera press events are stateless pulses: the sensor turns on
    when the camera reports a key press and auto-resets to off a short time later.
    """

    _attr_device_class = BinarySensorDeviceClass.OCCUPANCY
    _attr_translation_key = "camera_press"

    def __init__(
        self, QolsysPanel: qolsys_controller, camera_id: str, unique_id: str
    ) -> None:
        """Set up an IP camera key-press binary sensor."""
        super().__init__(QolsysPanel, camera_id, unique_id)
        self._attr_is_on = False
        self._cancel_reset: CALLBACK_TYPE | None = None
        self._attr_unique_id = f"{self._camera_unique_id}_press"

    def _handle_press_event(self, event: Any) -> None:
        """Pulse the sensor on when the camera reports a key press."""
        self._attr_is_on = True
        self.async_write_ha_state()

        # Cancel any pending reset and schedule a fresh auto-reset to OFF.
        if self._cancel_reset:
            self._cancel_reset()
        self._cancel_reset = async_call_later(
            self.hass,
            PRESS_RESET_SECONDS,
            self._async_reset,
        )

    async def _async_reset(self, _: datetime) -> None:
        """Reset the sensor to OFF after the pulse."""
        self._attr_is_on = False
        self.async_write_ha_state()
        self._cancel_reset = None

    async def async_added_to_hass(self) -> None:
        """Observe the camera key-press event."""
        await super().async_added_to_hass()
        self._camera.register(
            QolsysNotification.CAMERA_PRESS_EVENT, self._handle_press_event
        )

    async def async_will_remove_from_hass(self) -> None:
        """Stop observing the key-press event and cancel any pending reset."""
        await super().async_will_remove_from_hass()
        self._camera.unregister(
            QolsysNotification.CAMERA_PRESS_EVENT, self._handle_press_event
        )
        if self._cancel_reset:
            self._cancel_reset()
            self._cancel_reset = None


class AutomationDevice_Status(QolsysAutomationDeviceEntity, BinarySensorEntity):
    """A binary sensor entity for an Automation Device service status."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self,
        QolsysPanel: qolsys_controller,
        virtual_node_id: str,
        endpoint: int,
        unique_id: str,
    ) -> None:
        super().__init__(QolsysPanel, virtual_node_id, unique_id)
        self._attr_unique_id = f"{self._autdev_unique_id}_status_{endpoint}"
        self._attr_device_class = BinarySensorDeviceClass.PROBLEM

        self._attr_name = (
            "Node Status"
            if endpoint == 0
            else f"Node Status{virtual_node_id} - Service{endpoint}"
        )

        service = self._autdev.service_get(StatusService, endpoint)  # type: ignore[type-abstract]
        assert service is not None
        self._service: StatusService = service

    @property
    def is_on(self) -> bool:
        return self._service.is_malfunctioning


class AutomationDevice_Notification(QolsysAutomationDeviceEntity, BinarySensorEntity):
    """A binary sensor entity for an Automation Device notification state."""

    entity_description: QolsysNotificationBinarySensorEntityDescription

    def __init__(
        self,
        QolsysPanel: qolsys_controller,
        virtual_node_id: str,
        endpoint: int,
        unique_id: str,
        description: QolsysNotificationBinarySensorEntityDescription,
    ) -> None:
        super().__init__(QolsysPanel, virtual_node_id, unique_id)
        self.entity_description = description
        self._attr_unique_id = (
            f"{self._autdev_unique_id}_notification{endpoint}_{description.key}"
        )
        if endpoint != 0:
            self._attr_translation_key = f"{description.translation_key}_endpoint"
            self._attr_translation_placeholders = {"endpoint": str(endpoint)}

        service = self._autdev.service_get(NotificationService, endpoint)
        assert service is not None
        self._service: NotificationService = service

    @property
    def is_on(self) -> bool | None:
        """Return the notification state, or None until it is known."""
        return self._service.state(self.entity_description.notification_type)
