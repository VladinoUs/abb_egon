# ABB Egon — Home Assistant integration

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/VladinoUs/abb_egon)
[![GitHub release](https://img.shields.io/github/v/release/VladinoUs/abb_egon?label=version&color=blue)](https://github.com/VladinoUs/abb_egon/releases/latest)
![License](https://img.shields.io/badge/license-MIT-green)

A custom Home Assistant integration for the **ABB Egon** smart electrical installation system. The integration communicates directly with the local HTTP/XML API of the ABB Egon communication module, without cloud services or third-party dependencies.

---

## Overview

This integration allows ABB Egon to be connected to Home Assistant over a local network or through external access if the device is available via port forwarding. Configuration is done through the native Home Assistant config flow, so there is no need to edit `configuration.yaml`.

### Key features

- Local HTTP/XML API communication without cloud access.
- Configuration through the Home Assistant UI.
- Automatic login and session renewal.
- Adjustable polling interval through the Options flow.
- Automatic discovery of available device elements.
- Support for multiple entity types.
- Multi-language user interface.

---

## What's new in version 0.1.4

This release optimizes state polling and session recovery for the ABB Ego-n communication module.

- **Automatic WEB group selection:** when specific entities are selected, the integration uses the smallest group containing all required stateful elements. Membership is taken from the ABB configuration, not inferred from state responses.
- **Full polling:** when all entities are used (no checkboxes selected), no common group exists, or an element has no group membership, the integration uses `group=0`. Additional group reads are available as fallbacks for incomplete or invalid responses.
- **Disabled WEB groups:** a group with `enabled="no"` can also be used if the communication module allows it to be read.
- **Session recovery:** `No authorization.` is recognized even in an HTTP 200 response. Reads are retried at most once after session renewal; control commands are not automatically replayed.
- **42 automated tests:** now also covering group selection, fallback reads and session recovery.

Real ABB Ego-n hardware was used to verify groups containing 50, 13 and 2 elements, ungrouped elements, and automatic recovery after disconnecting the test Home Assistant from the network without restarting it. Average regular polling times were approximately 5.6 s, 1.6 s and 0.6 s (about 71% and 89% shorter than the full read). Results depend on the module, configuration and concurrent traffic.

The existing control logic is retained. Commands may still be delayed by concurrent polling; during very rapid switching, confirmation may temporarily rely on a previous state. Stateless ACT buttons have no persistent state, and their `???` value is not itself an error.

### Updating from an earlier version

We recommend creating a Home Assistant backup before updating. Install the new version through HACS and then restart Home Assistant. For manual installations, replace the integration files with those from release 0.1.4 and restart Home Assistant. There is no need to remove and re-add the existing integration.

The global polling interval and entity selection remain unchanged. Individual polling intervals per entity are not included in this release.

---

## What's new in version 0.1.3

This release focuses on communication reliability and correct handling of device states.

- **Automatic communication recovery:** after a network outage, loss of power to the communication module or an invalid session, the integration attempts to renew the session and resume polling without a manual Home Assistant restart.
- **Safer retries:** state reads are retried on a limited basis after session renewal when the session is invalid or expected states are missing. Control commands are not automatically replayed to avoid duplicate execution.
- **Numeric sensors:** invalid values (such as `???`) from temperature and illuminance sensors are treated as unknown (`unknown`) instead of causing a program error. Valid numeric values, including zero and negative temperatures, are preserved.
- **Switches and dimmable lights:** unknown states are no longer incorrectly reported as off. States recover automatically when valid values are received.
- **Automated testing:** 28 tests cover communication recovery, sensor values, and switch and dimmer states. GitHub Actions runs the tests and Python syntax checks on pushes and pull requests, alongside HACS and Hassfest validation.

Communication recovery was verified on a real ABB Ego-n system after disconnecting the Ethernet cable and interrupting the module's power supply. Invalid temperature handling and unknown dimmer states were also verified in real operation. Unknown switch states were verified using automated tests.

> **Note:** A `???` value in an ABB response does not necessarily indicate a lost session. It may represent temporarily unavailable data, a problem in the ABB installation, or an element without a persistent state. The integration cannot repair hardware faults or verify the physical accuracy of a valid numeric reading.


---

## About ABB Ego-n

The **ABB Ego-n** home electrical installation system was introduced on the market in 2007 and ABB presented it as an affordable solution for both new builds and renovations.

Development and distribution of the system ended in **2017**, and according to IQinstalace, that company later took over service, technical support, and spare part supply for the system.

Spare parts, service, and technical support can be found here:
- [iqinstalace.cz/elektroinstalace](http://iqinstalace.cz/elektroinstalace/)
- [viktorstrouhal@seznam.cz](mailto:viktorstrouhal@seznam.cz)

---

## Supported platforms

The integration currently supports these entities:

- `sensor`
- `switch`
- `light`
- `cover`
- `number`
- `button`

The exact number of created entities depends on the configuration and the available elements in a specific ABB Egon installation.

---

## Installation via HACS

If you use HACS, you can add the integration as a custom repository:

1. Open **HACS**.
2. Go to **Integrations**.
3. Open the three-dot menu and select **Custom repositories**.
4. Add the repository URL:
   `https://github.com/VladinoUs/abb_egon`
5. Select **Integration** as the repository type.
6. Install the integration.
7. Restart Home Assistant.

---

## Manual installation

If you do not use HACS, copy the integration folder manually:

1. Download this repository from GitHub.
2. Copy the folder:

```text
custom_components/abb_egon
```

into your Home Assistant folder:

```text
/config/custom_components/abb_egon
```

3. Restart Home Assistant.

---

## Configuration

After restarting Home Assistant:

1. Open **Settings** → **Devices & Services**.
2. Click **Add Integration**.
3. Search for **ABB Egon**.
4. Enter the ABB Egon module credentials.

### Local network access

```text
Host: 192.168.1.XXX
Port: 80
```

Use the local IP address of the ABB Egon communication module in your home network.

### External access via port forwarding

If you access ABB Egon from outside through a router and NAT/port mapping, enter the public IP address or hostname and the external port configured in your router:

```text
Host: your-public-ip-or-domain.com
Port: 8888
```

### Default credentials

If you have not changed them in the ABB Egon system, the integration assumes these default values:

```text
Username: ABB
Password: egon
```

---

## Settings

The integration supports user settings through the Options flow.

The following settings can be configured:

- polling interval (`scan_interval`),
- entity selection (`selected_elements`).

After changing the settings, the integration reloads automatically so that the new values take effect without manually restarting Home Assistant.

### Polling interval

The polling interval determines how often Home Assistant retrieves current states from the ABB Ego-n communication module.

A shorter interval provides faster state updates but may increase the number of communication requests and the load on the communication module.

### Entity selection

- If no entities are selected, the integration uses and refreshes all available entities.
- If one or more entities are selected, only the selected entities are used and refreshed in Home Assistant.
- Clearing the entire selection makes all available entities accessible again.

### Recommended ABB Ego-n communication module configuration

For more efficient communication, we recommend the following configuration:

1. Open the ABB Ego-n configuration software.
2. Navigate to the WEB tab.
3. Create a dedicated group, for example `HomeAssistant`.
4. Assign all elements that you want to use in Home Assistant to this group.
5. Write the configuration to the communication module's memory.
6. Select the desired entities in the Home Assistant integration settings.

Creating a dedicated WEB group is optional. Since version 0.1.4, the integration automatically finds the smallest common group using membership from the ABB configuration. If selected entities have no common group or have no group membership, it uses the full `group=0` read. Additional fallback reads may be used if required states are missing.

A common group containing as few unnecessary elements as possible can substantially shorten polling. The group does not need to be enabled in the WEB configuration if the module allows it to be read. Unselected elements in responses are filtered out; stateless ACT buttons do not need to belong to the common state polling group. Reload the integration after changing the WEB configuration so that it obtains the updated membership.

> **Warning:** When selecting specific entities, unselected entities are removed from the Home Assistant entity registry. Their individual settings may be lost when they are added again.

---

## Security

> ⚠️ **Important:** If ABB Egon is exposed directly to the public internet over HTTP, the communication is not encrypted. Login credentials and traffic may be intercepted.

Recommended measures:
- use a **VPN**,
- restrict access with **firewall rules**,
- allow access only from selected IP addresses,
- avoid exposing the device directly to the internet without additional protection.

---

## About the project

This project is a community integration for ABB Egon users who want to control and monitor their devices through Home Assistant. It uses local communication only and does not require cloud services or external accounts.

---

## Important information

- This is not an official ABB product.
- The project is not officially supported by ABB.
- Use at your own risk.
- Functionality may depend on the specific communication module version or the way ABB Egon is deployed.

---

## Support the project

This project is free and open source. If it saved you time or improved your smart home, you can support further development with a small contribution:

☕ **Buy me a coffee via Revolut:**  
[https://revolut.me/sdaddy](https://revolut.me/sdaddy)

![Revolut QR](https://raw.githubusercontent.com/VladinoUs/abb_egon/main/revolut_qr.png)

---

## License

This project is distributed under the **MIT** license.
