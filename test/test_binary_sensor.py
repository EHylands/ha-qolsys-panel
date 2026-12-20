"""Tests for the Qolsys Panel binary sensors."""

from datetime import UTC, datetime
import json
from pathlib import Path
from typing import NamedTuple, cast
from unittest.mock import MagicMock, patch

from conftest import PANEL_MAC, set_zone_status
import pytest
from qolsys_controller.automation.service_notification import NotificationService
from qolsys_controller.enum_qolsys import (
    ControllerState,
    PartitionAlarmType,
    PartitionQuickExitState,
    QolsysNotification,
    QolsysNotificationType,
    ZoneSensorType,
    ZoneStatus,
)
from qolsys_controller.zone import QolsysZone

from custom_components.qolsys_panel.binary_sensor import (
    NOTIFICATION_SENSORS,
    PANEL_SENSOR,
    AutomationDevice_Notification,
    AutomationDevice_Status,
    PanelSensor,
    PartitionAlarmSensor,
    PartitionEntryDelaySensor,
    PartitionExitSoundSensor,
    PartitionQuickExitSensor,
    QolsysChimeSensor,
    QolsysDoorbellSensor,
    QolsysIpCameraMotionSensor,
    QolsysIpCameraPressSensor,
    QolsysNotificationBinarySensorEntityDescription,
    ZoneSensor_ACStatus,
    ZoneSensor_BatteryStatus,
    ZoneSensor_Tamper,
    ZoneSensor_Unreachable,
    ZonesSensor,
    async_setup_entry,
)
from custom_components.qolsys_panel.entity import QolsysZoneEntity
from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryError

UID = PANEL_MAC
INTEGRATION_DIR = Path(__file__).parents[1] / "custom_components" / "qolsys_panel"
CALL_LATER = "custom_components.qolsys_panel.binary_sensor.async_call_later"


@pytest.fixture
def controller() -> MagicMock:
    """A controller mock exposing one zone, partition and automation device."""
    c = MagicMock()

    zone = MagicMock()
    zone.zone_id = "1"
    zone.is_battery_enabled.return_value = True
    zone.is_powerg_battery_level_enabled.return_value = False
    zone.is_ac_enabled.return_value = True
    c.state.zones = [zone]

    partition = MagicMock()
    partition.id = "1"
    c.state.partitions = [partition]

    service = MagicMock()
    service.endpoint = 0
    device = MagicMock()
    device.virtual_node_id = "5"
    device.service_get_protocol.return_value = [service]
    c.state.automation_devices = [device]

    camera = MagicMock()
    camera.camera_id = "100"
    camera.camera_name = "Front Door"
    c.state.ip_cameras = [camera]

    return c


async def test_async_setup_entry_missing_unique_id_raises(
    hass: HomeAssistant, controller: MagicMock
) -> None:
    """Setup raises ConfigEntryError when the config entry has no unique_id."""
    config_entry = MagicMock()
    config_entry.runtime_data = controller
    config_entry.unique_id = None
    add_entities = MagicMock()

    with pytest.raises(ConfigEntryError) as exc_info:
        await async_setup_entry(hass, config_entry, add_entities)

    assert exc_info.value.translation_key == "missing_unique_id"
    add_entities.assert_not_called()


async def test_async_setup_entry_creates_entities(
    hass: HomeAssistant, controller: MagicMock
) -> None:
    """Setup builds the full set of binary sensors from controller state."""
    config_entry = MagicMock()
    config_entry.runtime_data = controller
    config_entry.unique_id = UID
    add_entities = MagicMock()

    await async_setup_entry(hass, config_entry, add_entities)

    add_entities.assert_called_once()
    entities = add_entities.call_args.args[0]
    # 2 (doorbell+chime) + 5 (zone) + 10 (panel) + 7 (partition) + 1 (autdev)
    # + 2 (camera motion+press)
    assert len(entities) == 27
    types = {type(e).__name__ for e in entities}
    assert {
        "QolsysDoorbellSensor",
        "QolsysChimeSensor",
        "ZonesSensor",
        "PanelSensor",
        "PartitionAlarmSensor",
        "AutomationDevice_Status",
        "QolsysIpCameraMotionSensor",
        "QolsysIpCameraPressSensor",
    } <= types


def test_partition_exit_sound(controller: MagicMock) -> None:
    """Exit-sound sensor reflects the partition flag."""
    sensor = PartitionExitSoundSensor(controller, "1", UID)
    sensor._partition.exit_sounds = True
    assert sensor.is_on is True
    sensor._partition.exit_sounds = False
    assert sensor.is_on is False


def test_partition_entry_delay(controller: MagicMock) -> None:
    """Entry-delay sensor reflects the partition flag."""
    sensor = PartitionEntryDelaySensor(controller, "1", UID)
    sensor._partition.entry_delays = True
    assert sensor.is_on is True
    sensor._partition.entry_delays = False
    assert sensor.is_on is False


def test_partition_quick_exit(controller: MagicMock) -> None:
    """Quick-exit sensor is on only while a quick exit window is active."""
    sensor = PartitionQuickExitSensor(controller, "1", UID)
    sensor._partition.quick_exit_state = PartitionQuickExitState.STARTED
    assert sensor.is_on is True
    sensor._partition.quick_exit_state = PartitionQuickExitState.COMPLETED
    assert sensor.is_on is False

    attrs = sensor.extra_state_attributes
    assert set(attrs) == {"quick_exit_state", "delay", "start_time"}


@pytest.mark.parametrize(
    ("alarm_type", "present"),
    [
        ("Police", PartitionAlarmType.POLICE_EMERGENCY),
        ("Police", PartitionAlarmType.SILENT_POLICE_EMERGENCY),
        ("Fire", PartitionAlarmType.FIRE_EMERGENCY),
        ("Auxiliary", PartitionAlarmType.AUXILIARY_EMERGENCY),
        ("Auxiliary", PartitionAlarmType.SILENT_AUXILIARY_EMERGENCY),
        ("Gaz", PartitionAlarmType.GAZ_CO),
    ],
)
def test_partition_alarm_sensor(
    controller: MagicMock, alarm_type: str, present: PartitionAlarmType
) -> None:
    """Each alarm sensor is on when its alarm type is active on the partition."""
    sensor = PartitionAlarmSensor(controller, "1", UID, alarm_type)
    sensor._partition.alarm_type_array = [present]
    assert sensor.is_on is True
    sensor._partition.alarm_type_array = []
    assert sensor.is_on is False


@pytest.mark.parametrize(
    ("key", "attr", "on_value", "off_value"),
    [
        ("AC_STATUS", "AC_STATUS", "ON", "OFF"),
        ("PANEL_TAMPER_STATE", "PANEL_TAMPER_STATE", "1", "0"),
        ("BATTERY_STATUS", "BATTERY_STATUS", "LOW", "OKAY"),
        ("FAIL_TO_COMMUNICATE", "FAIL_TO_COMMUNICATE", "false", "true"),
        ("ZWAVE_CONTROLLER", "ZWAVE_CONTROLLER", "true", "false"),
        ("SECURE_ARMING", "SECURE_ARMING", "true", "false"),
        ("AUTO_STAY", "AUTO_STAY", "true", "false"),
        ("AUTO_ARM_STAY", "AUTO_ARM_STAY", "true", "false"),
        ("CONTROL_4", "CONTROL_4", "true", "false"),
        ("AUTO_BYPASS", "AUTO_BYPASS", "true", "false"),
    ],
)
def test_panel_sensor(
    controller: MagicMock, key: str, attr: str, on_value: str, off_value: str
) -> None:
    """Each panel diagnostic sensor maps its panel attribute to on/off."""
    description = next(d for d in PANEL_SENSOR if d.key == key)
    sensor = PanelSensor(controller, UID, description)

    setattr(controller.panel, attr, on_value)
    assert sensor.is_on is True
    setattr(controller.panel, attr, off_value)
    assert sensor.is_on is False


def test_panel_sensor_unknown_key(controller: MagicMock) -> None:
    """An unrecognised panel sensor key is always off."""
    description = BinarySensorEntityDescription(key="UNKNOWN")
    sensor = PanelSensor(controller, UID, description)
    assert sensor.is_on is False


def test_zone_unreachable(controller: MagicMock) -> None:
    """Connectivity sensor is on unless the zone is unreachable."""
    sensor = ZoneSensor_Unreachable(controller, "1", UID)
    cast(MagicMock, sensor._zone).is_trouble.side_effect = lambda: (
        QolsysZone.is_trouble(sensor._zone)
    )
    sensor._zone.sensorstatus = ZoneStatus.CLOSED
    assert sensor.is_on is True
    sensor._zone.sensorstatus = ZoneStatus.UNREACHABLE
    assert sensor.is_on is False


def test_zone_tamper(controller: MagicMock) -> None:
    """Tamper sensor is on when the zone reports tampered."""
    sensor = ZoneSensor_Tamper(controller, "1", UID)
    zone = cast(MagicMock, sensor._zone)
    set_zone_status(zone, ZoneStatus.TAMPERED)
    assert sensor.is_on is True
    set_zone_status(zone, ZoneStatus.CLOSED)
    assert sensor.is_on is False


def test_zone_battery_status(controller: MagicMock) -> None:
    """Battery sensor is on when battery status is not normal."""
    sensor = ZoneSensor_BatteryStatus(controller, "1", UID)
    sensor._zone.battery_status = "Low"
    assert sensor.is_on is True
    sensor._zone.battery_status = "Normal"
    assert sensor.is_on is False


def test_zone_ac_status(controller: MagicMock) -> None:
    """AC sensor is on when the zone AC status is normal."""
    sensor = ZoneSensor_ACStatus(controller, "1", UID)
    sensor._zone.ac_status = "Normal"
    assert sensor.is_on is True
    sensor._zone.ac_status = "Fault"
    assert sensor.is_on is False


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (ZoneStatus.OPEN, True),
        (ZoneStatus.ALARMED, True),
        (ZoneStatus.CLOSED, False),
    ],
)
def test_zones_sensor_is_on(
    controller: MagicMock, status: ZoneStatus, expected: bool
) -> None:
    """The main zone sensor is on for open/active states."""
    sensor = ZonesSensor(controller, "1", UID)
    cast(MagicMock, sensor._zone).is_on.side_effect = lambda: QolsysZone.is_on(
        sensor._zone
    )
    sensor._zone.sensorstatus = status
    assert sensor.is_on is expected


@pytest.mark.parametrize(
    ("controller_state", "zone_available", "expected"),
    [
        (ControllerState.CONNECTED, True, True),
        (ControllerState.CONNECTED, False, False),
        (ControllerState.RECONNECTING, True, False),
        (ControllerState.RECONNECTING, False, False),
        (ControllerState.CONNECTING, True, False),
        (ControllerState.STOPPED, True, False),
    ],
)
def test_zones_sensor_available(
    controller: MagicMock,
    controller_state: ControllerState,
    zone_available: bool,
    expected: bool,
) -> None:
    """The main zone sensor needs both a connected panel and an available zone."""
    controller.controller_state = controller_state
    sensor = ZonesSensor(controller, "1", UID)
    cast(MagicMock, sensor._zone).is_available_status.return_value = zone_available
    assert sensor.available is expected


def test_zones_sensor_tracks_zone_availability(controller: MagicMock) -> None:
    """Availability is re-read from the zone on every access, not cached."""
    controller.controller_state = ControllerState.CONNECTED
    sensor = ZonesSensor(controller, "1", UID)
    zone = cast(MagicMock, sensor._zone)

    zone.is_available_status.return_value = False
    assert sensor.available is False

    zone.is_available_status.return_value = True
    assert sensor.available is True


@pytest.mark.parametrize(
    ("sensor_cls", "status", "expected"),
    [
        # Open/closed shares sensorstatus, so trouble, tamper and unknown hide it.
        (ZonesSensor, ZoneStatus.CLOSED, True),
        (ZonesSensor, ZoneStatus.OPEN, True),
        (ZonesSensor, ZoneStatus.TAMPERED, False),
        (ZonesSensor, ZoneStatus.UNREACHABLE, False),
        (ZonesSensor, ZoneStatus.FAILURE, False),
        (ZonesSensor, ZoneStatus.UNKNOWN, False),
        # Battery and AC have fields of their own: current through a tamper,
        # stale while the device is in trouble.
        (ZoneSensor_BatteryStatus, ZoneStatus.CLOSED, True),
        (ZoneSensor_BatteryStatus, ZoneStatus.TAMPERED, True),
        (ZoneSensor_BatteryStatus, ZoneStatus.UNKNOWN, True),
        (ZoneSensor_BatteryStatus, ZoneStatus.UNREACHABLE, False),
        (ZoneSensor_BatteryStatus, ZoneStatus.FAILURE, False),
        (ZoneSensor_ACStatus, ZoneStatus.CLOSED, True),
        (ZoneSensor_ACStatus, ZoneStatus.TAMPERED, True),
        (ZoneSensor_ACStatus, ZoneStatus.UNKNOWN, True),
        (ZoneSensor_ACStatus, ZoneStatus.UNREACHABLE, False),
        (ZoneSensor_ACStatus, ZoneStatus.FAILURE, False),
        # Connectivity reports the trouble itself, so it stays available.
        (ZoneSensor_Unreachable, ZoneStatus.UNREACHABLE, True),
        (ZoneSensor_Unreachable, ZoneStatus.TAMPERED, True),
        (ZoneSensor_Unreachable, ZoneStatus.UNKNOWN, True),
        # Tamper shares sensorstatus: trouble or unknown hides whether it's tampered.
        (ZoneSensor_Tamper, ZoneStatus.CLOSED, True),
        (ZoneSensor_Tamper, ZoneStatus.TAMPERED, True),
        (ZoneSensor_Tamper, ZoneStatus.UNREACHABLE, False),
        (ZoneSensor_Tamper, ZoneStatus.FAILURE, False),
        (ZoneSensor_Tamper, ZoneStatus.UNKNOWN, False),
    ],
)
def test_zone_entity_available_by_status(
    controller: MagicMock,
    sensor_cls: type[QolsysZoneEntity],
    status: ZoneStatus,
    expected: bool,
) -> None:
    """Each zone entity is unavailable only for statuses that hide its value."""
    controller.controller_state = ControllerState.CONNECTED
    sensor = sensor_cls(controller, "1", UID)
    set_zone_status(cast(MagicMock, sensor._zone), status)
    assert sensor.available is expected


@pytest.mark.parametrize(
    "sensor_cls",
    [
        ZoneSensor_Unreachable,
        ZoneSensor_Tamper,
        ZoneSensor_BatteryStatus,
        ZoneSensor_ACStatus,
    ],
)
def test_zone_diagnostic_sensors_unavailable_when_panel_disconnected(
    controller: MagicMock, sensor_cls: type[QolsysZoneEntity]
) -> None:
    """A lost panel connection makes every zone entity unavailable."""
    controller.controller_state = ControllerState.RECONNECTING
    sensor = sensor_cls(controller, "1", UID)
    set_zone_status(cast(MagicMock, sensor._zone), ZoneStatus.CLOSED)
    assert sensor.available is False


def test_tampered_zone_unavailable_with_tamper_sensor_on(
    controller: MagicMock,
) -> None:
    """A tampered zone is unavailable while its tamper sensor shows why."""
    controller.controller_state = ControllerState.CONNECTED
    main = ZonesSensor(controller, "1", UID)
    tamper = ZoneSensor_Tamper(controller, "1", UID)
    battery = ZoneSensor_BatteryStatus(controller, "1", UID)
    set_zone_status(cast(MagicMock, main._zone), ZoneStatus.TAMPERED)

    assert main.available is False
    assert tamper.available is True
    assert tamper.is_on is True
    assert battery.available is True


def test_troubled_zone_unavailable_with_connectivity_sensor_off(
    controller: MagicMock,
) -> None:
    """A troubled zone is unavailable while its connectivity sensor shows why."""
    controller.controller_state = ControllerState.CONNECTED
    main = ZonesSensor(controller, "1", UID)
    connectivity = ZoneSensor_Unreachable(controller, "1", UID)
    tamper = ZoneSensor_Tamper(controller, "1", UID)
    battery = ZoneSensor_BatteryStatus(controller, "1", UID)
    set_zone_status(cast(MagicMock, main._zone), ZoneStatus.UNREACHABLE)

    assert main.available is False
    assert connectivity.available is True
    assert connectivity.is_on is False
    assert tamper.available is False
    assert battery.available is False


@pytest.mark.parametrize(
    ("sensortype", "expected"),
    [
        (ZoneSensorType.PANEL_MOTION, BinarySensorDeviceClass.MOTION),
        (ZoneSensorType.MOTION, BinarySensorDeviceClass.MOTION),
        (ZoneSensorType.DOOR_WINDOW, BinarySensorDeviceClass.DOOR),
        (ZoneSensorType.PANEL_GLASS_BREAK, BinarySensorDeviceClass.PROBLEM),
        (ZoneSensorType.GLASS_BREAK, BinarySensorDeviceClass.PROBLEM),
        (ZoneSensorType.SMOKE_DETECTOR, BinarySensorDeviceClass.SMOKE),
        (ZoneSensorType.SMOKE_M, BinarySensorDeviceClass.SMOKE),
        (ZoneSensorType.CO_DETECTOR, BinarySensorDeviceClass.CO),
        (ZoneSensorType.AUXILIARY_PENDANT, BinarySensorDeviceClass.SAFETY),
        (ZoneSensorType.WATER, BinarySensorDeviceClass.MOISTURE),
        (ZoneSensorType.BLUETOOTH, None),
        (ZoneSensorType.KEYPAD, BinarySensorDeviceClass.PROBLEM),
        (ZoneSensorType.KEY_FOB, BinarySensorDeviceClass.SAFETY),
        (ZoneSensorType.TILT, BinarySensorDeviceClass.PROBLEM),
        (ZoneSensorType.FREEZE, BinarySensorDeviceClass.COLD),
        (ZoneSensorType.HEAT, BinarySensorDeviceClass.HEAT),
        (ZoneSensorType.DOORBELL, BinarySensorDeviceClass.PRESENCE),
        (ZoneSensorType.UNKNOWN, None),
    ],
)
def test_zones_sensor_device_class(
    controller: MagicMock, sensortype: ZoneSensorType, expected
) -> None:
    """The main zone sensor maps sensor type to a device class."""
    sensor = ZonesSensor(controller, "1", UID)
    sensor._zone.sensortype = sensortype
    assert sensor.device_class == expected


@pytest.mark.parametrize(("endpoint", "name"), [(0, "Node Status"), (2, None)])
def test_automation_device_status(
    controller: MagicMock, endpoint: int, name: str | None
) -> None:
    """Automation status sensor reflects the service malfunction flag."""
    sensor = AutomationDevice_Status(controller, "5", endpoint, UID)
    sensor._service.is_malfunctioning = True
    assert sensor.is_on is True
    sensor._service.is_malfunctioning = False
    assert sensor.is_on is False
    if name is not None:
        assert sensor._attr_name == name


def test_doorbell_press_turns_on(hass: HomeAssistant, controller: MagicMock) -> None:
    """A doorbell event turns the sensor on and schedules an auto-reset."""
    with patch(CALL_LATER, return_value=MagicMock()) as call_later:
        sensor = QolsysDoorbellSensor(hass, controller, UID)
        sensor.async_write_ha_state = MagicMock()

        sensor._handle_doorbell_event({})

        assert sensor.is_on is True
        sensor.async_write_ha_state.assert_called_once()
        call_later.assert_called_once()


def test_doorbell_debounces_rapid_presses(
    hass: HomeAssistant, controller: MagicMock
) -> None:
    """A second press within the debounce window is ignored."""
    with patch(CALL_LATER, return_value=MagicMock()):
        sensor = QolsysDoorbellSensor(hass, controller, UID)
        sensor.async_write_ha_state = MagicMock()

        sensor._handle_doorbell_event({})
        sensor._handle_doorbell_event({})

        assert sensor.async_write_ha_state.call_count == 1


def test_doorbell_cancels_previous_reset(
    hass: HomeAssistant, controller: MagicMock
) -> None:
    """A fresh press cancels the pending reset from the previous one."""
    with patch(CALL_LATER, return_value=MagicMock()):
        sensor = QolsysDoorbellSensor(hass, controller, UID)
        sensor.async_write_ha_state = MagicMock()

        sensor._handle_doorbell_event({})
        first_cancel = cast(MagicMock, sensor._cancel_reset)
        sensor._last_press = 0.0  # bypass debounce
        sensor._handle_doorbell_event({})

        first_cancel.assert_called_once()


async def test_doorbell_reset(hass: HomeAssistant, controller: MagicMock) -> None:
    """The scheduled reset turns the sensor back off."""
    sensor = QolsysDoorbellSensor(hass, controller, UID)
    sensor.async_write_ha_state = MagicMock()
    sensor._attr_is_on = True

    await sensor._async_reset(datetime.now(UTC))

    assert sensor.is_on is False
    assert sensor._cancel_reset is None


def test_chime_press_turns_on(hass: HomeAssistant, controller: MagicMock) -> None:
    """A chime event turns the sensor on and schedules an auto-reset."""
    with patch(CALL_LATER, return_value=MagicMock()) as call_later:
        sensor = QolsysChimeSensor(hass, controller, UID)
        sensor.async_write_ha_state = MagicMock()

        sensor._handle_chime_event({})

        assert sensor.is_on is True
        sensor.async_write_ha_state.assert_called_once()
        call_later.assert_called_once()


def test_chime_debounces_rapid_presses(
    hass: HomeAssistant, controller: MagicMock
) -> None:
    """A second chime within the debounce window is ignored."""
    with patch(CALL_LATER, return_value=MagicMock()):
        sensor = QolsysChimeSensor(hass, controller, UID)
        sensor.async_write_ha_state = MagicMock()

        sensor._handle_chime_event({})
        sensor._handle_chime_event({})

        assert sensor.async_write_ha_state.call_count == 1


def test_chime_cancels_previous_reset(
    hass: HomeAssistant, controller: MagicMock
) -> None:
    """A fresh chime cancels the pending reset from the previous one."""
    with patch(CALL_LATER, return_value=MagicMock()):
        sensor = QolsysChimeSensor(hass, controller, UID)
        sensor.async_write_ha_state = MagicMock()

        sensor._handle_chime_event({})
        first_cancel = cast(MagicMock, sensor._cancel_reset)
        sensor._last_press = 0.0  # bypass debounce
        sensor._handle_chime_event({})

        first_cancel.assert_called_once()


async def test_chime_reset(hass: HomeAssistant, controller: MagicMock) -> None:
    """The scheduled reset turns the chime sensor back off."""
    sensor = QolsysChimeSensor(hass, controller, UID)
    sensor.async_write_ha_state = MagicMock()
    sensor._attr_is_on = True

    await sensor._async_reset(datetime.now(UTC))

    assert sensor.is_on is False
    assert sensor._cancel_reset is None


class _CameraCase(NamedTuple):
    """Parametrization bundle describing one IP camera binary sensor."""

    cls: type
    handler: str
    notification: QolsysNotification
    device_class: BinarySensorDeviceClass
    suffix: str


_CAMERA_CASES = [
    _CameraCase(
        QolsysIpCameraMotionSensor,
        "_handle_motion_event",
        QolsysNotification.CAMERA_MOTION_EVENT,
        BinarySensorDeviceClass.MOTION,
        "_motion",
    ),
    _CameraCase(
        QolsysIpCameraPressSensor,
        "_handle_press_event",
        QolsysNotification.CAMERA_PRESS_EVENT,
        BinarySensorDeviceClass.OCCUPANCY,
        "_press",
    ),
]


@pytest.mark.parametrize("case", _CAMERA_CASES, ids=lambda c: c.cls.__name__)
class TestIpCameraSensors:
    """Shared behaviour of the two IP camera binary sensors."""

    def test_attributes(self, controller: MagicMock, case: _CameraCase) -> None:
        """The sensor advertises its device class and a camera-scoped unique id."""
        sensor = case.cls(controller, "100", UID)
        assert sensor.device_class == case.device_class
        assert sensor.unique_id is not None
        assert sensor.unique_id.endswith(case.suffix)
        assert sensor.is_on is False

    def test_event_turns_on(
        self, hass: HomeAssistant, controller: MagicMock, case: _CameraCase
    ) -> None:
        """A camera event turns the sensor on and schedules an auto-reset."""
        with patch(CALL_LATER, return_value=MagicMock()) as call_later:
            sensor = case.cls(controller, "100", UID)
            sensor.hass = hass
            sensor.async_write_ha_state = MagicMock()

            getattr(sensor, case.handler)(MagicMock())

            assert sensor.is_on is True
            sensor.async_write_ha_state.assert_called_once()
            call_later.assert_called_once()

    def test_event_cancels_previous_reset(
        self, hass: HomeAssistant, controller: MagicMock, case: _CameraCase
    ) -> None:
        """A fresh event cancels the pending reset from the previous one."""
        with patch(CALL_LATER, return_value=MagicMock()):
            sensor = case.cls(controller, "100", UID)
            sensor.hass = hass
            sensor.async_write_ha_state = MagicMock()

            getattr(sensor, case.handler)(MagicMock())
            first_cancel = cast(MagicMock, sensor._cancel_reset)
            getattr(sensor, case.handler)(MagicMock())

            first_cancel.assert_called_once()

    async def test_reset(
        self, hass: HomeAssistant, controller: MagicMock, case: _CameraCase
    ) -> None:
        """The scheduled reset turns the sensor back off."""
        sensor = case.cls(controller, "100", UID)
        sensor.async_write_ha_state = MagicMock()
        sensor._attr_is_on = True

        await sensor._async_reset(datetime.now(UTC))

        assert sensor.is_on is False
        assert sensor._cancel_reset is None

    async def test_register_unregister(
        self, controller: MagicMock, case: _CameraCase
    ) -> None:
        """The sensor subscribes/unsubscribes to its camera event."""
        sensor = case.cls(controller, "100", UID)
        callback = getattr(sensor, case.handler)

        await sensor.async_added_to_hass()
        cast(MagicMock, sensor._camera).register.assert_any_call(
            case.notification, callback
        )

        await sensor.async_will_remove_from_hass()
        cast(MagicMock, sensor._camera).unregister.assert_any_call(
            case.notification, callback
        )


def _notification_service(
    controller: MagicMock,
    supported: list[QolsysNotificationType],
    endpoint: int = 0,
) -> NotificationService:
    """Attach a real NotificationService to the fixture's automation device."""
    device = controller.state.automation_devices[0]
    service = NotificationService(device, endpoint)
    for kind in supported:
        service.add_supported(kind)
    device.service_get.return_value = service
    controller.state.automation_device.return_value = device
    device.service_get_protocol.side_effect = lambda service_type: (
        [service] if service_type is NotificationService else []
    )
    return service


def _description(
    kind: QolsysNotificationType,
) -> QolsysNotificationBinarySensorEntityDescription:
    return next(d for d in NOTIFICATION_SENSORS if d.notification_type is kind)


async def test_async_setup_entry_creates_notification_sensors(
    hass: HomeAssistant, controller: MagicMock
) -> None:
    """Only the notification sensors the device supports are created."""
    _notification_service(
        controller,
        [
            QolsysNotificationType.DOOR,
            QolsysNotificationType.INTRUSION,
            QolsysNotificationType.TAMPER,
            QolsysNotificationType.GLASS_BREAKAGE,
        ],
    )
    config_entry = MagicMock()
    config_entry.runtime_data = controller
    config_entry.unique_id = UID
    add_entities = MagicMock()

    await async_setup_entry(hass, config_entry, add_entities)

    entities = add_entities.call_args.args[0]
    notification = [e for e in entities if isinstance(e, AutomationDevice_Notification)]
    assert sorted(e.entity_description.key for e in notification) == [
        "door",
        "glass_breakage",
        "intrusion",
        "tamper",
    ]


@pytest.mark.parametrize(
    ("kind", "key", "device_class"),
    [
        (QolsysNotificationType.INTRUSION, "intrusion", BinarySensorDeviceClass.SAFETY),
        (QolsysNotificationType.DOOR, "door", BinarySensorDeviceClass.DOOR),
        (QolsysNotificationType.MOTION, "motion", BinarySensorDeviceClass.MOTION),
        (
            QolsysNotificationType.GLASS_BREAKAGE,
            "glass_breakage",
            BinarySensorDeviceClass.SAFETY,
        ),
        (QolsysNotificationType.TAMPER, "tamper", BinarySensorDeviceClass.TAMPER),
    ],
)
def test_notification_sensor_state(
    controller: MagicMock,
    kind: QolsysNotificationType,
    key: str,
    device_class: BinarySensorDeviceClass,
) -> None:
    """Each sensor is unknown until reported, then follows its notification state."""
    service = _notification_service(controller, [kind])
    sensor = AutomationDevice_Notification(controller, "5", 0, UID, _description(kind))
    assert sensor.unique_id == f"{UID}_autdev_5_notification0_{key}"
    assert sensor.translation_key == f"notification_{key}"
    assert sensor.device_class == device_class
    assert sensor.is_on is None

    service.set_state(kind, True)
    assert sensor.is_on is True
    service.set_state(kind, False)
    assert sensor.is_on is False


def test_notification_sensor_ignores_other_states(controller: MagicMock) -> None:
    """A sensor only reflects its own notification type."""
    service = _notification_service(
        controller, [QolsysNotificationType.INTRUSION, QolsysNotificationType.TAMPER]
    )
    sensor = AutomationDevice_Notification(
        controller, "5", 0, UID, _description(QolsysNotificationType.TAMPER)
    )

    service.set_states(
        {QolsysNotificationType.INTRUSION: True, QolsysNotificationType.TAMPER: False}
    )
    assert sensor.is_on is False


def test_notification_tamper_sensor_is_diagnostic(controller: MagicMock) -> None:
    """Tamper is a diagnostic sensor; the others are primary entities."""
    _notification_service(controller, list(QolsysNotificationType))
    for description in NOTIFICATION_SENSORS:
        sensor = AutomationDevice_Notification(controller, "5", 0, UID, description)
        expected = (
            EntityCategory.DIAGNOSTIC
            if description.notification_type is QolsysNotificationType.TAMPER
            else None
        )
        assert sensor.entity_category == expected


def test_notification_sensor_endpoint_name(controller: MagicMock) -> None:
    """Sensors on a secondary endpoint carry the endpoint in name and unique id."""
    _notification_service(controller, [QolsysNotificationType.MOTION], endpoint=2)
    sensor = AutomationDevice_Notification(
        controller, "5", 2, UID, _description(QolsysNotificationType.MOTION)
    )
    assert sensor.unique_id == f"{UID}_autdev_5_notification2_motion"
    assert sensor.translation_key == "notification_motion_endpoint"
    assert sensor.translation_placeholders == {"endpoint": "2"}


def test_notification_sensors_cover_all_types() -> None:
    """Every notification type the library reports has a binary sensor."""
    assert {d.notification_type for d in NOTIFICATION_SENSORS} == set(
        QolsysNotificationType
    )


@pytest.mark.parametrize(
    "path", ["strings.json", "translations/en.json", "translations/fr-CA.json"]
)
def test_notification_sensor_translations(path: str) -> None:
    """Every notification sensor has a name, and an endpoint variant, in each language."""
    strings = json.loads((INTEGRATION_DIR / path).read_text(encoding="utf-8"))
    names = strings["entity"]["binary_sensor"]
    for description in NOTIFICATION_SENSORS:
        assert description.translation_key in names
        endpoint_name = names[f"{description.translation_key}_endpoint"]["name"]
        assert "{endpoint}" in endpoint_name
