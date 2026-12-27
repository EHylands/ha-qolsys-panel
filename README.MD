# HA Qolsys Panel

[![Build](https://github.com/EHylands/ha-qolsys-panel/actions/workflows/publish.yml/badge.svg)](https://github.com/EHylands/ha-qolsys-panel/actions/workflows/publish.yml)
[![latest release](https://img.shields.io/github/v/release/EHylands/ha-qolsys-panel?logo=github&sort=semver)](https://github.com/EHylands/ha-qolsys-panel/releases)

This is a HACS custom integration for **Qolsys Panels** (such as IQ Panel 2+/4/5), allowing local pairing and control via Home Assistant.

## 🧩 Installation

This integration is now part of the official HACS store. 

Requires **Home Assistant 2026.5** or newer.

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=EHylands&repository=ha-qolsys-panel&category=Integration+)

## ⚙️ Pairing Configuration

You can pair with your Qolsys Panel using one of the following two methods:

### 🔍 1. Panel Autodiscovery and Pairing

**Requirements:**

- Home Assistant server and Qolsys Panel must be on the **same network subnet** for automatic mDNS pairing to work.
- You must have the **installer code** for your Qolsys Panel.

**Steps:**

1. On your Qolsys Panel, access the IQ Remote pairing page:  
   `Settings → Advanced Settings → Installation → Devices → WI-FI Devices → IQ Remote Devices`

2. In Home Assistant, go to:  
   `Settings → Devices & Services → Integrations → Add Integration`

3. Search for **Qolsys Panel**.

4. When prompted for the pairing method, choose:  **Automatic Panel Discovery and Pairing**

### 🔐 2. Pairing with an Existing Signed Client Certificate (PKI)

If you already have a **signed client certificate**, you can use it to securely pair with your Qolsys panel.  

With this method, **Home Assistant and the Qolsys Panel do not need to be on the same subnet**, since it doesn’t rely on mDNS discovery.

**Requirements:**

- Qolsys Panel IP address
- A valid PKI folder located at:  
  `/homeassistant/qolsys_panel/pki/[***random_mac***]/`

  Example contents of the PKI folder (`f2163e3a5fb1` is the random_mac):

  ```
  /homeassistant/qolsys_panel/pki/f2163e3a5fb1/
    ├── f2163e3a5fb1.key
    ├── f2163e3a5fb1.cer
    ├── f2163e3a5fb1.csr
    ├── f2163e3a5fb1.qolsys
    ├── f2163e3a5fb1.secure
  ```

**Steps:**

1. **In Home Assistant**:
   - Navigate to:  
`Settings → Devices & Services → Integrations → Add Integration`

2. Search for **Qolsys Panel**.

3. When prompted for the pairing method, choose: **Use Existing PKI**

4. Enter your **Qolsys Panel IP**

5. Select the appropriate PKI folder from the dropdown menu (it will list folders from `/homeassistant/qolsys_panel/pki/`)

## 🛠️ PKI Auto-Discovery and Pairing Troubleshooting

If pairing is not working, please verify the following:

1. **Same subnet**: Ensure the Home Assistant server and Qolsys Panel are on the same subnet.

2. **mDNS filtering**: Check your network equipment for mDNS filtering or storm-control features. Some Wi-Fi systems and managed switches may block or limit mDNS traffic, which can prevent device discovery.

3. **Pairing service advertisement**: Verify that the pairing service is being advertised. While the integration is in pairing mode, use a discovery tool (for example, the **Discovery** app on iPhone) to confirm that the `.http NsdPairService` service is visible on the network.

4. **Key-exchange server interface**: Review the Home Assistant logs when starting pairing. Confirm that the key-exchange server is listening on the expected IP address and network interface. If Home Assistant has several network interfaces (VLANs, macvlan containers) and the wrong one is used, pick the address on the panel's network in the **Home Assistant IP Address** field of the pairing form (it defaults to the default network adapter's address). The list only shows adapters enabled in `Settings → System → Network → Network Adapter`. If the panel's interface is missing, turn off auto-configure and enable it there first: Home Assistant only announces the pairing service on enabled adapters.

## 🎛️ Integration Configuration Options

After pairing, you can adjust the integration's behavior at any time from:
`Settings → Devices & Services → Qolsys Panel → Configure`

| Option | Description | Default |
| --- | --- | --- |
| **User Code required to Arm** | Require a user code to arm the panel. | `off` |
| **User Code required to Disarm** | Require a user code to disarm the panel. | `on` |
| **Enable Trigger Police Alarm** | Expose the panic/police alarm trigger. | `off` |
| **Enable Trigger Auxiliary Alarm** | Expose the auxiliary (medical) alarm trigger. | `off` |
| **Enable Trigger Fire Alarm** | Expose the fire alarm trigger. | `off` |
| **Enable Peek In Picture** | Enable retrieval of Peek-In pictures from supported cameras. | `on` |
| **Enable Motion Sensor Delay** | Apply a delay before a motion sensor returns to its cleared state. | `off` |
| **Motion Sensor Delay (seconds)** | Delay, in seconds, applied when the motion sensor delay is enabled. | `310` |
| **Advanced Settings → MQTT QoS** | MQTT quality of service used with the panel (`0`, `1` or `2`). | `0` |
| **Advanced Settings → MQTT Timeout (seconds)** | MQTT keepalive interval for the panel connection. | `30` |
| **Advanced Settings → MQTT Command Timeout (seconds)** | How long to wait for the panel to respond to a command. | `30` |

> Changing an option reloads the integration so the new settings take effect immediately.

### 🔑 User Codes (`users.conf`)

For **User Code required to Arm** and **User Code required to Disarm** to work as intended, you must add a `users.conf` file. The panel does not expose user codes over the API, so the integration needs this file to validate the code you enter when arming or disarming.

Create the file at:

```
<config>/qolsys_panel/users.conf
```

(where `<config>` is your Home Assistant configuration directory — the one containing `configuration.yaml`).

The file is a JSON array of users, where each entry maps a panel **user id** to its **user code**:

```json
[
  { "id": 1, "user_code": "1234" },
  { "id": 2, "user_code": "5678" }
]
```

- `id` must match an existing user id in your Qolsys Panel's user database. If an id is not found on the panel, it is logged as an error and ignored.
- `user_code` is the code that user enters to arm/disarm.

After creating or editing `users.conf`, reload the integration (or restart Home Assistant) for the changes to be picked up. If the arm/disarm code options are enabled but `users.conf` is missing or empty, user-code validation will not work as intended.

#### 🔒 Why user codes are stored in plain text

Hashing or encrypting `users.conf` wouldn't make your codes meaningfully safer:

- **Hashing:** a 4-digit code has only 10,000 possible values (a 6-digit code has 1,000,000). Anyone with the file can simply try them all. Salting doesn't change that, and even a deliberately slow hash only delays it.
- **Encryption:** Home Assistant must read the codes on its own at startup, so the key would have to be stored on the same system, readable by anyone who can read the file.
- **The pairing certificate:** the `pki` folder next to `users.conf` holds the integration's paired IQ Remote certificate, which can arm and disarm the panel without a code. The integration checks the code itself; the panel never sees it.

The user code options control who can arm and disarm **from Home Assistant**. They don't protect the panel from someone who can read your configuration directory. Treat `<config>/qolsys_panel/` like `secrets.yaml`: limit access to your Home Assistant host, its file-sharing and SSH add-ons, and its backups.

## ✅ Supported Devices

Any **Qolsys Panel** that can be paired with an **IQ Remote**:

- IQ Panel 2+
- IQ Panel 4
- IQ 4 Hub
- IQ 4 NS (IQ Installer app)
- IQ Hub
- IQ Panel 5
- IQ Pro (IQ Installer app)

## 📦 Supported Functionality

The integration emulates an IQ Remote and exposes the panel's capabilities to Home Assistant through the entities and actions below, grouped by what each represents on the panel.

### Partitions

- **Alarm Control Panel** (`alarm_control_panel`): one per partition; reports the arming status and alarm state, and supports arming (home, away, night) and disarming.
- **Binary sensors** (`binary_sensor`): Exit Sounds, Entry Delays and Quick Exit status, plus dedicated Fire, Police, CO and Auxiliary alarm-active sensors.
- **Switches** (`switch`): toggle Exit Sounds and Entry Delay, and set the Arm Stay Instant (Arm Home with no exit delay) and Arm Stay Silent Disarming modifiers for the partition.
- **Sensor** (`sensor`): the last error reported by the partition.

### Panel

- **Diagnostic binary sensors** (`binary_sensor`): AC status, tamper, battery status, communication failure, Z-Wave controller, secure arming, auto stay, auto arm stay, auto bypass and Control4.
- **Doorbell** and **Chime** (`binary_sensor`): pulse when the panel reports a doorbell press or a chime.
- **Media Player** (`media_player`): text-to-speech. Send plain text with `media_player.play_media` and `media_content_type: text`, and the panel speaks it (see [Make the panel speak](https://github.com/EHylands/ha-qolsys-panel/blob/main/docs/automation-examples.md#make-the-panel-speak)). `tts.speak` and the `tts.*_say` actions send audio, which the panel can't play, so it ignores them.
- **Scenes** (`scene`): activate scenes defined on the panel.
- **Weather** (`weather`): the panel's weather forecast.
- **Peek In Picture** (`image`): the most recent Peek In snapshot; refreshed by the `update_picture_peek_in` action.

### Panel configuration controls

Panel-wide configuration switches are added only when the synchronized panel database reports a recognized boolean value: trouble beeps (all, sensor low battery, sensor tamper, panel tamper), touch sounds, LED indicator, screen lock, auto stay, secure arming, auto exit extension, auto bypass, final exit door arming, and refusal to arm with a low battery. Missing or unrecognized settings create no entity. These controls do not add optional doorbell, camera, or external-siren features.

A number entity exposes the trouble-beep interval (3–60 minutes) when reported. Master volume (0–15) is also exposed as a number only when its current value is available; the existing master-volume action remains unchanged.

Setup, state refresh, and reload read the panel's existing values and never apply defaults or restore configuration values to the panel. Changes occur only when a user explicitly operates a control. The new setting commands require acknowledgment and a matching panel update before reporting success. Trouble-setting changes are refused when EN Grade 2 is enabled or its state is unknown. The integration's existing panel compatibility checks are unchanged.

### Zones (security sensors)

- **Binary sensor** (`binary_sensor`): open/closed (or motion, etc.) status for each zone, plus per-zone Unreachable, Tamper, Battery and AC-status sensors.
- **Sensors** (`sensor`): Latest and Average signal strength (dBm) and Battery Level/Voltage, plus Temperature and Light on supported PowerG devices.

### Automation devices (Z-Wave, PowerG, Zigbee, Alarm.com)

Depending on the device type, the integration creates the matching platform entity:

- **Lock** (`lock`): door locks.
- **Light** (`light`) and **Switch** (`switch`): dimmers and outlets.
- **Climate** (`climate`): Z-Wave and Alarm.com thermostats. Alarm.com thermostats report the current temperature and humidity, and support Off, Heat, Cool and Heat/Cool modes, heat and cool setpoints, and fan modes (On, Auto).
- **Cover** (`cover`) and **Valve** (`valve`): controllable openings.
- **Siren** (`siren`).
- **Sensors** (`sensor`): battery level, generic sensor readings and energy-meter values.
- **Binary sensor** (`binary_sensor`): device reachability/status, and the states of Z-Wave devices that report through **Notifications** (contact, motion, glass-break and tamper sensors paired to the panel's Z-Wave controller, often listed as *Other Devices*). Depending on the events the device advertises, the integration creates `Intrusion` (Home Security intrusion, e.g. contact sensors such as the Ring Alarm Contact Sensor), `Door` (Access Control door/window open/closed), `Motion`, `Glass Breakage` and `Tamper` sensors.
- **Event** (`event`): Z-Wave **Central Scene** buttons (scene controllers, wall remotes, etc.). The integration creates one `button`-class event entity per supported scene (button) on each Central Scene endpoint — named `Scene <n>` (with `Endpoint <e>` appended for multi-endpoint devices). These entities are stateless: each key press reported by the panel fires the matching event type (`single_tap`, `double_tap`, `hold`, `release`, …, as advertised by the device), letting you trigger Home Assistant automations directly from button presses.
- **Lock activity** (`event`): one `Activity` event entity per Z-Wave lock, fed by the panel's Z-Wave history. It fires `invalid_code` when someone enters a wrong code at the keypad, plus `keypad_unlock`, `keypad_lock`, `manual_unlock`, `manual_lock`, `remote_unlock`, `remote_lock` and `auto_lock`. Anything it doesn't recognize fires `other`. The panel's original text is in the `panel_event` attribute. The panel doesn't report which user code was used.

### Actions

Most actions target a partition's `alarm_control_panel` entity; `change_master_volume` and `update_picture_peek_in` target the Qolsys Panel itself.

| Action | Target | Description | Options |
|--------|--------|-------------|---------|
| `qolsys_panel.trigger_police` | Partition | Trigger a Police alarm on the panel | `silent` (boolean) |
| `qolsys_panel.trigger_auxilliary` | Partition | Trigger an Auxiliary alarm on the panel | `silent` (boolean) |
| `qolsys_panel.trigger_fire` | Partition | Trigger a Fire alarm on the panel | — |
| `qolsys_panel.quick_exit` | Partition | Open a door while Armed-Stay without triggering an alarm | `duration` (seconds) |
| `qolsys_panel.change_master_volume` | Panel | Change the panel's master volume | `volume` (0–15) |
| `qolsys_panel.update_picture_peek_in` | Panel | Capture a Peek In snapshot and update the panel's Peek In Picture (`image`) entity | — |

## 💡 Automation Examples

Ready-to-paste automations are in [Automation Examples](https://github.com/EHylands/ha-qolsys-panel/blob/main/docs/automation-examples.md):

- [Make the panel speak](https://github.com/EHylands/ha-qolsys-panel/blob/main/docs/automation-examples.md#make-the-panel-speak): announce on the panel when the garage door has been left open.
- [Send a Peek In snapshot when the doorbell rings](https://github.com/EHylands/ha-qolsys-panel/blob/main/docs/automation-examples.md#send-a-peek-in-snapshot-when-the-doorbell-rings): capture a Peek In picture and send it to your phone.
- [Arm away when everyone leaves](https://github.com/EHylands/ha-qolsys-panel/blob/main/docs/automation-examples.md#arm-away-when-everyone-leaves): force-arm the partition when nobody is home.
- [Toggle lights from a scene controller button](https://github.com/EHylands/ha-qolsys-panel/blob/main/docs/automation-examples.md#toggle-lights-from-a-scene-controller-button): double-tap a Z-Wave Central Scene button to toggle a light.

## 🔄 Data Updates

This integration is **local push**. It maintains a persistent local MQTT connection to the panel (by emulating an IQ Remote) and receives state changes in real time as the panel reports them within moments of a change. The integration does **not** poll the panel on an interval. If the connection drops it reconnects automatically.

### Adding and Removing Devices

When a partition, zone, automation device or camera is added to or removed from the panel, the integration reloads itself automatically about 10 seconds later (several changes in a row cause a single reload). New devices appear and removed ones are cleaned up.

## ⚠️ Known Limitations

- **IQ Remote emulation** — The integration communicates with the panel by emulating an IQ Remote device. Only features and devices the panel exposes to IQ Remotes can be monitored or controlled

## 🔧 Removing the Integration

This integration follows the standard Home Assistant integration removal process — **no extra steps are required**.

To remove an integration instance from Home Assistant:

1. Go to **Settings** > **Devices & Services**.
2. Find and select the **integration card** you want to remove.
3. From the list of devices, locate the specific **integration instance**.
4. Click the **three dots menu** (⋮) next to the entry.
5. Select **Delete**.

The integration will be cleanly removed from your system.

### 🧹 Removing Stale Devices

When a zone, automation device or camera is removed from the Qolsys Panel, its device in Home Assistant is cleaned up **automatically**: the integration reloads itself when the panel reports the removal.

You can also remove a stale device **manually** at any time:

1. Go to **Settings** > **Devices & Services** > **Qolsys Panel**.
2. Open the device you want to remove.
3. Click the **three dots menu** (⋮) and select **Delete**.

Only devices that the panel no longer reports are removed. Devices still present on the panel — and the main **Panel** device itself — are kept; to remove those, delete the integration instead.

## ✨ Functionality Highlights

| Category               | Feature                              | Status |
|------------------------|--------------------------------------|--------|
| **Panel**              | Diagnostic Sensors                   | ✅     |
|                        | Panel Scenes                         | ✅     |
|                        | Speak Command                        | ✅     |
|                        | Weather Forecast                     | ✅     |
| **Partition**          | Arming Status and Alarm State        | ✅     |
|                        | Home Instant Arming                  | ✅     |
|                        | Home Silent Disarming (Firmware 4.6.1)| ✅     |
|                        | Trigger Alarm                         | ✅     |
|                        | Enable or Disable User Code           | ✅     |
|                        | Set Exit Sounds and Entry Delay       | ✅     |
| **Zones**              | Sensor Status                        | ✅     |
|                        | Tamper State                         | ✅     |
|                        | Battery Level                        | ✅     |
|                        | Temperature (supported PowerG device)| ✅     |
|                        | Light (supported PowerG device)      | ✅     |
|                        | Average and Latest dBm               | ✅     |

| Automation Devices| Z-Wave | PowerG | Zigbee | Alarm.com |
|-----------------|--------|--------|-------|-------|
| Door Lock        | ✅     | ✅     | ✅    | ❌    |
| Energy Clamp     | ✅     | ❌     | ❌    | ❌    |
| External Siren   | ✅     | ❌     | ❌    | ❌    |
| Garage Door      | ✅     | ❌     | ❌    | ✅    |
| Light            | ✅     | ✅     | ✅    | ✅    |
| Notification Sensor (contact, motion, glass break, tamper) | 🛠️     | ❌     | ❌    | ❌    |
| Scene Controller (Central Scene) | ✅     | ❌     | ❌    | ❌    |
| Smart Outlet     | 🛠️     | ❌     | ❌    | ❌    |
| Thermometer      | ✅     | ❌     | ❌    | ❌    |
| Thermostat       | ✅     | ❌     | ❌    | ✅    |
| Water Valve      | ✅     | ❌     | ❌    | ❌    |

🛠️ = partially supported or untested
