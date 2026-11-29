# Home Assistant compatibility schedule

[← Back to the README](../README.MD)

## Policy

The integration supports every Home Assistant release from the last 12 months.

When HA introduces a new API in release `X.Y`, the integration may keep a shim for older releases. The shim is dropped once HA `(X+1).Y` ships, because by then every supported release has the new API.

HA ships on the first Wednesday of each month, and its beta starts a week earlier. The dates below are those first Wednesdays.

## Current minimum: HA 2026.5.0

The minimum is declared in `hacs.json` and the README. It is newer than the 12-month window, which starts at HA 2025.12 from 2026-12-02. The integration already depended on these APIs before the policy was adopted:

| API | Added in HA | Used in | Required since |
|---|---|---|---|
| `homeassistant.helpers.service.async_get_config_entry` | 2026.3.0 | `services.py` | v1.7.0 |
| `homeassistant.components.event.DoorbellEventType` | 2026.5.0 | `event.py` | v1.12.1 |

The window catches up with HA 2027.5 (around 2027-05-05), when 2026.5 becomes its oldest release. From then on, the minimum follows the drop schedule below.

The tests need more than the integration does. They use `EventEntityStateAttribute` (HA 2026.7) and `DeviceEntry(config_entry_id=...)` and `async_get_device_by_identifier` (both HA 2026.8). A CI job on the minimum HA would have to rework those tests first.

## Drop schedule

| Drop with HA | Around | Shim | New API since | HA removes the old API |
|---|---|---|---|---|
| **2027.8** | 2027-08-04 | `via_device` fallback for the parent-device link | 2026.8.0 | 2027.8.0 |
| **2027.11** | 2027-11-03 | Climate `current_temperature`, `target_temperature*` and `temperature_unit` aliases | 2026.11.0 | 2027.11 |
| **2027.11** | 2027-11-03 | `DeviceInfo` TypedDict branch (assume `DeviceInfo` is a dataclass) | 2026.11.0 | 2027.12.0 |

In each case, HA removes the old API in the same release that the policy drops it, or a month later. The cleanups can't be put off.

### 2027.8: use `via_device_id` only

Since HA 2026.8.0, `DeviceInfo` takes `via_device_id`, the parent device's registry id. HA 2027.8.0 removes the `via_device` identifiers tuple.

- `custom_components/qolsys_panel/entity.py`: remove `_SUPPORTS_VIA_DEVICE_ID`, its check in `_resolve_via_device_id`, and the `via_device` branch in `device_info`.
- When the parent device can't be resolved, return the device info without a link, not the `via_device` fallback. Once HA removes the field, `dataclasses.replace(info, via_device=...)` raises `TypeError`. In practice the parent always resolves: `async_setup_entry` registers the panel device before it forwards the platforms.
- `test/test_entity.py`:
  - Delete `test_device_info_via_device_fallback`.
  - Change `test_device_info_via_device_id_parent_missing` to expect no link.
  - Drop the `via_device` case from `test_device_info_dataclass`.
  - Remove the `_SUPPORTS_VIA_DEVICE_ID` monkeypatches.
- **Hard deadline:** this has to ship by HA 2027.8.0.

### 2027.11: native climate temperature properties only

Since HA 2026.11.0, the climate entity reads `native_current_temperature`, `native_target_temperature`, `native_target_temperature_high`, `native_target_temperature_low` and `native_temperature_unit`. HA 2027.11 removes the old names.

- `custom_components/qolsys_panel/climate.py`: remove the `current_temperature`, `target_temperature`, `target_temperature_high`, `target_temperature_low` and `temperature_unit` aliases, along with the comment block above them. `current_humidity` is not an alias, so keep it.
- `test/test_climate.py`:
  - Point the tests that read the aliases at the `native_*` properties.
  - Delete `test_deprecated_aliases_delegate_to_native`.

### 2027.11: `DeviceInfo` is a dataclass

HA 2026.11.0 turned `DeviceInfo` into a dataclass, keeping dict-style access through a silent compatibility layer. HA 2026.12 made that layer log a deprecation, and HA 2027.12.0 removes it.

- `custom_components/qolsys_panel/entity.py`: in `device_info`, remove the `dataclasses.is_dataclass` check and the `{**info, **link}` TypedDict branch, and always use `dataclasses.replace`. With the 2027.8 change already done, this becomes `dataclasses.replace(info, via_device_id=via_device_id)`.
- `test/test_entity.py`:
  - Replace `_as_dict(info)` with `info.as_dict()`.
  - Delete the `_DataclassDeviceInfo` stand-in and run `test_device_info_dataclass` against the real `DeviceInfo`.
- The TypedDict branch never runs on HA 2026.11 or later, so no harm comes from leaving it until 2027.12.

## Each time a shim is dropped

- Raise the minimum HA version in `hacs.json` (for example `"homeassistant": "2026.8.0"`) and in the README, so HACS doesn't offer the release to older HA installs.
- Move CI's `pytest-homeassistant-custom-component` pin to an HA release that has the new API. It is `0.13.367` (HA 2026.9.4) today, so the dataclass `DeviceInfo` branch is only tested through a stand-in.

## Adding a new shim

1. Look up the release that introduced the new API in the HA core repo by checking out its `YYYY.M.0` tag. Don't rely on deprecation messages for this: the `DeviceInfo` dataclass arrived a release before its deprecation warning.
2. Add a row above with drop date `X.Y + 12 months` and the release in which HA removes the old API.
3. In the shim's code comment, name the drop release and link to this page.
