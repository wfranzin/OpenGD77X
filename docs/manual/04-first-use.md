# 04 First Use

## On the radio, without a computer

After the first start the radio is on channel 1 of the **Demo Zone**:

| Channel | Mode | Frequency | Power |
|---|---|---|---|
| SVW 445.900 L / H | SVW digital voice, 25 kHz | 445.900 MHz | 50 mW / 5 W |
| SVN 446.900 L / H | SVN digital voice, 12.5 kHz | 446.900 MHz | 50 mW / 5 W |
| FM 446.000 L / H | Analog FM | 446.000 MHz | 50 mW / 5 W |
| FM 146.520 L / H | Analog FM | 146.520 MHz | 50 mW / 5 W |

The frequencies fit both the RAC and ARRL band plans. Everything else on the radio is OpenGD77's FM radio, so the
OpenGD77 user guide still applies to the analog side.

In the menu (every screen, with pictures: [the menu tree](../menu-tree.md)):

- **Network Startup:** puts the radio on the air as a network radio with no computer (for a demonstration, or the
  far end of a link). Green starts, Green stops.
- **Radio Settings:** everything set once.
  - **My Callsign:** your callsign (or set it on the web page).
  - **Network Settings:** the Network Mode, both addresses, and the link. "Mode Off" makes the USB port a plain web
    connection with no link.
  - **SV Settings:** the mic self-test, plus what the SV audio and RF calibration are currently using.
  - **High Security:** Secure Start (the radio starts dark until `*` code `#`), a duress code, and the storage
    encryption state. See [the encryption design](../encryption-design.md).
  - **Memory & Reset:** memory use, Erase Files, Erase Network, Factory Reset and Secure Erase. Read
    [02 Backup](02-backup.md) first.

The radio's storage is always encrypted: every first boot makes a new random AES-256 key, so nothing kept on the
radio's memory chips can be read without that radio.

## The USB network

Plug the radio into a computer with its USB programming cable. It appears as a **USB network adapter** (CDC-NCM:
built into Linux, macOS and Windows 10/11), and **the radio gives the computer its address**. There's nothing to set
on the computer.

The radio has two **Network Modes**:

| Network Mode | What happens | The radio's address | Your computer gets |
|---|---|---|---|
| **Captive Portal** (a new radio) | The radio's page opens by itself, as on a hotel Wi-Fi network. Every web address leads to the radio. The radio stays off the air, and the computer has no internet through it | 192.168.77.1 | 192.168.77.2 |
| **Ethernet Bridge** | The computer's traffic crosses the air to the other radio's computer, like a cable. The computer keeps its own internet (Wi-Fi) | its own, e.g. 192.168.77.6 | the next one, e.g. 192.168.77.7 |

If the page doesn't open by itself in Captive Portal mode, open **http://192.168.77.1** (any other address, such as
`http://radio`, works too).

Switch modes on the web page (**Network Settings**), on the radio (**Settings > Network Settings > Network**), or simply with
**Network Startup** in the radio's menu. After a switch, the computer fetches its new address by itself.

**Each radio's bridge address is its own.** Each radio picks a block of four addresses from its chip ID (.2, .6,
.10 ... .246): the radio takes the first, its computer the next. So two radios on one link don't collide. The radio
shows its address on the **Network Started** status page and in **Network Startup**. In Ethernet Bridge mode, **each radio's
page also opens from the far end** of the link, read-only: changes are only accepted from the radio's own USB cable.
The link is unencrypted by law, so your `user` password crosses the air when you sign in from the far end.

- **Windows 10** may not load the driver by itself ("driver is unavailable"): in Device Manager, update the driver
  for the radio's network device, choose "Let me pick", and select **Microsoft**, then **UsbNcm Host Device**.
  Windows 11 loads it by itself.
- **Linux** (NetworkManager) and **macOS** ask for an address by themselves.
- **Android phones** (through a USB-C OTG adapter) are untested with this release. An earlier development build
  with the same address server worked in Firefox (not Chrome) with the phone in airplane mode.

Use **one radio at a time** on a computer in Captive Portal mode: every radio there is 192.168.77.1.

In Ethernet Bridge mode, while the link runs, the radio's screen shows status pages: **Network Started**, **USB
Traffic**, **RF Traffic** and **RF Modem Diag**. The arrow keys move between them; Green opens the menu.

| Network Started | USB Traffic | RF Traffic | RF Modem Diag |
|---|---|---|---|
| ![Network Started](../../screenshots/radio/network-status-1.png) | ![USB Traffic](../../screenshots/radio/network-status-2.png) | ![RF Traffic](../../screenshots/radio/network-status-3.png) | ![RF Modem Diag](../../screenshots/radio/network-status-4.png) |

(Drawn by the radio simulator, with sample traffic: [the menu tree](../menu-tree.md) has every screen.)

## The web interface

On a new radio the page opens by itself; otherwise open **http://192.168.77.1** (in Ethernet Bridge mode: the
radio's own address, shown on its screen).

| Account | Password | Can |
|---|---|---|
| `user` | `user` | Look at everything |
| `admin` | `admin` | Change things |

The page reminds you about the default passwords (change them under **Device Settings**) and about an unset
callsign. Type your callsign into the banner and press **Save**.

| Menu | Entry | What it does |
|---|---|---|
| Radio | Voice Channel | The channel the radio is on |
| | Voice Channels, Voice Zones, DTMF Contacts | The codeplug, edited in the browser (no CPS needed) |
| | Radio Settings | The boot screen text and picture, the VFOs |
| | Voice Encryption | SV encryption keys (published keys; transmitting encrypted is allowed in Canada only) |
| Network | Data Status | The link: both ends, signal, rate |
| | Wireless Link | The link's mode, frequency, power, country |
| | Network Settings | The Network Mode and the radio's two addresses |
| System | Device Settings | Callsign, Encryption Features, station ID, accounts and passwords |
| | Backup Restore | Whole-radio backup and restore |
| | File Storage | Files on the radio (about 730 KB), including the calibration files |
| | Calibration | The RF and audio calibration in use, with charts, and why it's needed |
| | About | Version, credits and licences |

## USB and SV voice

While the USB network is running the **link**, the radio is a data radio and SV voice pauses. To use SV voice with
USB plugged in, for example to watch the web page while you talk, set **Wireless Mode** to **Off** first.
