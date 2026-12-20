"""Support for Qolsys Panel."""

from __future__ import annotations

from collections.abc import Awaitable
import dataclasses
import logging
from typing import Any, cast

from qolsys_controller import qolsys_controller
from qolsys_controller.automation.device import QolsysAutomationDevice
from qolsys_controller.automation.protocol_status import StatusProtocol
from qolsys_controller.camera_ip import QolsysIpCamera
from qolsys_controller.enum_qolsys import ControllerState, QolsysNotification
from qolsys_controller.errors import QolsysError, QolsysOperationTimeoutError
from qolsys_controller.partition import QolsysPartition
from qolsys_controller.zone import QolsysZone

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN

# `via_device` (the identifiers tuple) is deprecated in favour of `via_device_id`
# (the parent device's registry id) and is removed in HA 2027.8.0. Older HA
# releases don't accept `via_device_id` yet, so detect support at import time and
# fall back to the tuple form there. Drop with HA 2027.8 (see
# docs/ha-compatibility.md).
_SUPPORTS_VIA_DEVICE_ID = "via_device_id" in DeviceInfo.__annotations__


class QolsysPanelEntity(Entity):
    """A base entity for Qolsys Panel Entity."""

    _attr_has_entity_name = True

    def __init__(self, QolsysPanel: qolsys_controller, unique_id: str) -> None:
        """Set up a entity for a Qolsys Panel."""
        self.QolsysPanel = QolsysPanel
        self._attr_should_poll = False
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, unique_id)},
            manufacturer="Johnson Controls",
        )
        # Identifiers of the parent (panel) device this device links to, if any.
        # Resolved to `via_device_id` in `device_info`.
        self._via_device_identifier: tuple[str, str] | None = None

    @property
    def device_info(self) -> DeviceInfo | dr.ChildDeviceInfo | None:
        """Return device info, linking child devices to the parent panel.

        Prefers `via_device_id` (resolving the parent device's registry id) on
        HA versions that support it, and falls back to the deprecated
        `via_device` tuple on older versions.
        """
        info = self._attr_device_info
        via = self._via_device_identifier
        if info is None or via is None:
            return info

        via_device_id = self._resolve_via_device_id(via)
        link: dict[str, Any] = (
            {"via_device_id": via_device_id}
            if via_device_id is not None
            else {"via_device": via}
        )
        # HA 2026.11 turned DeviceInfo into a dataclass (dict-style access is
        # deprecated, removed in 2027.12.0); older HA has it as a TypedDict. Drop
        # the TypedDict branch with HA 2027.11 (see docs/ha-compatibility.md).
        if dataclasses.is_dataclass(info):
            return cast("DeviceInfo", dataclasses.replace(info, **link))
        return cast("DeviceInfo", {**info, **link})

    def _resolve_via_device_id(self, via: tuple[str, str]) -> str | None:
        """Resolve the parent (panel) device's registry id.

        Returns ``None`` on HA versions that don't support ``via_device_id``, or
        before the parent device exists, so the caller can fall back to the
        deprecated ``via_device`` tuple.
        """
        if not _SUPPORTS_VIA_DEVICE_ID or self.hass is None:
            return None
        config_entry = self.platform.config_entry if self.platform else None
        if config_entry is None:
            return None
        device = dr.async_get(self.hass).async_get_device_by_identifier(
            via, config_entry.entry_id
        )
        return device.id if device is not None else None

    @property
    def available(self) -> bool:
        """Return True if entity is available."""
        return self.QolsysPanel.controller_state == ControllerState.CONNECTED

    async def async_added_to_hass(self) -> None:
        """Observe connection_status changes."""
        self.QolsysPanel.state.register(
            QolsysNotification.PANEL_STATUS_UPDATE, self.schedule_update_ha_state
        )

    async def async_will_remove_from_hass(self) -> None:
        """Stop observing connection_status changes."""
        self.QolsysPanel.state.unregister(
            QolsysNotification.PANEL_STATUS_UPDATE, self.schedule_update_ha_state
        )


_LOGGER = logging.getLogger(__name__)


class QolsysPartitionEntity(QolsysPanelEntity):
    """Qolsys Partiton Entity."""

    def __init__(
        self,
        QolsysPanel: qolsys_controller,
        partition_id: str,
        unique_id: str,
    ) -> None:
        """Set up Qolsys Partition Entity."""
        super().__init__(QolsysPanel, unique_id)
        self._partition_id = partition_id
        self._partition_unique_id = f"{unique_id}_partition{partition_id}"
        partition = QolsysPanel.state.partition(self._partition_id)
        if partition is None:
            _LOGGER.error("Invalid partition_id:%s", self._partition_id)
            raise ValueError(f"Unknown partition id: {self._partition_id}")
        self._partition: QolsysPartition = partition
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, self._partition_unique_id)},
            name=f"Partition{self._partition_id} - {self._partition.name}",
            model="Qolsys Partition",
            manufacturer="Johnson Controls",
        )
        self._via_device_identifier = (DOMAIN, unique_id)

    async def async_added_to_hass(self) -> None:
        """Observe changes."""
        await super().async_added_to_hass()
        self._partition.register(
            QolsysNotification.PARTITION_UPDATE, self.schedule_update_ha_state
        )

    async def async_will_remove_from_hass(self) -> None:
        """Stop observing changes."""
        await super().async_will_remove_from_hass()
        self._partition.unregister(
            QolsysNotification.PARTITION_UPDATE, self.schedule_update_ha_state
        )


class QolsysZoneEntity(QolsysPanelEntity):
    """Qolsys Zone Entity."""

    def __init__(
        self, QolsysPanel: qolsys_controller, zone_id: str, unique_id: str
    ) -> None:
        """Set up Qolsys Zone."""
        super().__init__(QolsysPanel, unique_id)
        self._zone_id = zone_id
        self._zone_unique_id = f"{unique_id}_zone{zone_id}"
        zone = QolsysPanel.state.zone(self._zone_id)
        if zone is None:
            _LOGGER.error("Invalid zone_id:%s", self._zone_id)
            raise ValueError(f"Unknown zone id: {self._zone_id}")
        self._zone: QolsysZone = zone
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, self._zone_unique_id)},
            name=f"Zone{self._zone_id} - {self._zone.sensorname}",
            model="Qolsys Zone",
            manufacturer="Johnson Controls",
        )
        self._via_device_identifier = (DOMAIN, unique_id)

    async def async_added_to_hass(self) -> None:
        """Observe changes."""
        await super().async_added_to_hass()
        self._zone.register(
            QolsysNotification.ZONE_UPDATE, self.schedule_update_ha_state
        )

    async def async_will_remove_from_hass(self) -> None:
        """Stop observing changes."""
        await super().async_will_remove_from_hass()
        self._zone.unregister(
            QolsysNotification.ZONE_UPDATE, self.schedule_update_ha_state
        )


class QolsysAutomationDeviceEntity(QolsysPanelEntity):
    """Qolsys Automation Device Entity."""

    def __init__(
        self, QolsysPanel: qolsys_controller, virtual_node_id: str, unique_id: str
    ) -> None:
        """Set up Qolsys Automation Device Entity."""
        super().__init__(QolsysPanel, unique_id)
        self._virtual_node_id = virtual_node_id
        self._autdev_unique_id = f"{unique_id}_autdev_{virtual_node_id}"
        autdev = QolsysPanel.state.automation_device(virtual_node_id)

        if autdev is None:
            _LOGGER.error("Invalid AutDev virtual_node_id:%s", virtual_node_id)
            raise ValueError(
                f"Unknown automation device virtual_node_id: {virtual_node_id}"
            )
        self._autdev: QolsysAutomationDevice = autdev

        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, self._autdev_unique_id)},
            name=f"Device{virtual_node_id} - {self._autdev.device_type} - {self._autdev.device_name}",
            model="Automation Device [%s]" % self._autdev.protocol,
            manufacturer="Johnson Controls",
        )
        self._via_device_identifier = (DOMAIN, unique_id)

    @property
    def available(self) -> bool:
        """Return True if entity is available."""
        status_services = cast(
            "list[StatusProtocol]",
            self._autdev.service_get_protocol(StatusProtocol),  # type: ignore[type-abstract]
        )
        for service in status_services:
            if service.is_malfunctioning:
                return False

        return self.QolsysPanel.controller_state == ControllerState.CONNECTED

    async def _async_command(self, command: Awaitable[Any]) -> None:
        """Await an automation device command, translating library failures.

        Panel timeouts, MQTT disconnects and rejected commands surface from
        qolsys-controller as QolsysError subclasses; re-raise them as
        HomeAssistantError so the caller gets a readable message instead of an
        unexpected-error traceback.
        """
        try:
            await command
        except QolsysOperationTimeoutError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="operation_timeout"
            ) from err
        except QolsysError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="automation_command_failed",
                translation_placeholders={
                    "device": self._autdev.device_name,
                    "error": str(err),
                },
            ) from err

    async def async_added_to_hass(self) -> None:
        """Observe changes."""
        await super().async_added_to_hass()
        self._autdev.register(
            QolsysNotification.AUTOMATION_UPDATE, self.schedule_update_ha_state
        )

    async def async_will_remove_from_hass(self) -> None:
        """Stop observing changes."""
        await super().async_will_remove_from_hass()
        self._autdev.unregister(
            QolsysNotification.AUTOMATION_UPDATE, self.schedule_update_ha_state
        )


class QolsysPanelSensorEntity(QolsysPanelEntity):
    """Qolsys Panel Sensor Entity (Panel diagnostic sensors)."""

    def __init__(
        self, QolsysPanel: qolsys_controller, key: str, unique_id: str
    ) -> None:
        """Set up a Qolsys Panel Sensor."""
        super().__init__(QolsysPanel, unique_id)
        self._panelsensor_unique_id = f"{unique_id}_panelsensor_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, unique_id)},
            manufacturer="Johnson Controls",
            model="Qolsys Panel Sensor",
        )

    async def async_added_to_hass(self) -> None:
        """Observe changes."""
        await super().async_added_to_hass()
        self.QolsysPanel.state.register(
            QolsysNotification.PANEL_SETTINGS_UPDATE, self.schedule_update_ha_state
        )

    async def async_will_remove_from_hass(self) -> None:
        """Stop observing changes."""
        await super().async_will_remove_from_hass()
        self.QolsysPanel.state.unregister(
            QolsysNotification.PANEL_SETTINGS_UPDATE, self.schedule_update_ha_state
        )


class QolsysIpCameraEntity(QolsysPanelEntity):
    """Qolsys IP Camera Entity."""

    def __init__(
        self, QolsysPanel: qolsys_controller, camera_id: str, unique_id: str
    ) -> None:
        """Set up a Qolsys IP Camera Entity."""
        super().__init__(QolsysPanel, unique_id)
        self._camera_id = camera_id
        self._camera_unique_id = f"{unique_id}_camera{camera_id}"
        camera = QolsysPanel.state.ip_camera(camera_id)
        if camera is None:
            _LOGGER.error("Invalid camera_id:%s", camera_id)
            raise ValueError(f"Unknown camera id: {camera_id}")
        self._camera: QolsysIpCamera = camera
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, self._camera_unique_id)},
            name=f"Camera - {self._camera.camera_name}",
            model="Qolsys IP Camera",
            manufacturer="Johnson Controls",
        )
        self._via_device_identifier = (DOMAIN, unique_id)


class QolsysWeatherEntity(QolsysPanelEntity):
    """Qolsys weather entity."""

    def __init__(self, QolsysPanel: qolsys_controller, unique_id: str) -> None:
        """Set up a Qolsys Weather Entity."""
        super().__init__(QolsysPanel, unique_id)
        self._weather_unique_id = f"{unique_id}_weather"
        self._weather = QolsysPanel.state.weather
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, unique_id)},
            manufacturer="Johnson Controls",
            model="Qolsys Weather",
        )

    async def async_added_to_hass(self) -> None:
        """Observe changes."""
        await super().async_added_to_hass()
        self.QolsysPanel.state.weather.register(
            QolsysNotification.WEATHER_UPDATE, self.schedule_update_ha_state
        )

    async def async_will_remove_from_hass(self) -> None:
        """Stop observing changes."""
        await super().async_will_remove_from_hass()
        self.QolsysPanel.state.weather.unregister(
            QolsysNotification.WEATHER_UPDATE, self.schedule_update_ha_state
        )
