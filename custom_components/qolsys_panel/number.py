"""Panel volume and firmware-audited trouble beep interval."""

from qolsys_controller import qolsys_controller

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN
from .panel_settings import PanelSetting, PanelSettingEntity
from .types import QolsysPanelConfigEntry

DEFINITIONS = (
    (PanelSetting("PANEL_VOLUME", "Master volume", -1), 0, 15, None),
    (
        PanelSetting("TROBLEBEEPSTIMEOUT", "Trouble beep interval", 77),
        3,
        60,
        UnitOfTime.MINUTES,
    ),
)


def read_int(value: object, minimum: float, maximum: float) -> int | None:
    try:
        n = int(str(value))
    except (TypeError, ValueError):
        return None
    return n if str(n) == str(value) and minimum <= n <= maximum else None


async def async_setup_entry(
    hass: HomeAssistant,
    entry: QolsysPanelConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    controller = entry.runtime_data
    entities: list[PanelSettingNumber] = []
    for description, minimum, maximum, unit in DEFINITIONS:
        value = controller.panel.db.get_setting_panel(description.key)
        if read_int(value, minimum, maximum) is not None:
            entities.append(
                PanelSettingNumber(
                    controller,
                    entry.unique_id or entry.entry_id,
                    description,
                    minimum=minimum,
                    maximum=maximum,
                    unit=unit,
                )
            )
    async_add_entities(entities)


class PanelSettingNumber(PanelSettingEntity, NumberEntity):
    _attr_native_step = 1
    _attr_mode = NumberMode.BOX

    def __init__(
        self,
        controller: qolsys_controller,
        uid: str,
        description: PanelSetting,
        *,
        minimum: int,
        maximum: int,
        unit: str | None,
    ) -> None:
        super().__init__(controller, uid, description)
        self._attr_native_min_value = minimum
        self._attr_native_max_value = maximum
        self._attr_native_unit_of_measurement = unit

    @property
    def native_value(self) -> int | None:
        return read_int(
            self.setting_value(), self.native_min_value, self.native_max_value
        )

    @property
    def available(self) -> bool:
        return super().available and self.native_value is not None

    async def async_set_native_value(self, value: float) -> None:
        if (
            isinstance(value, bool)
            or not float(value).is_integer()
            or not self.native_min_value <= value <= self.native_max_value
        ):
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="panel_setting_range"
            )
        if self.description.key == "PANEL_VOLUME":
            if not self.available:
                raise HomeAssistantError(
                    translation_domain=DOMAIN,
                    translation_key="panel_setting_unavailable",
                )
            await self.QolsysPanel.commands.panel.change_master_volume_level(int(value))
        else:
            await self.write(int(value))
