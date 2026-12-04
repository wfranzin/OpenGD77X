# OpenGD77X 1.0: Release Notes

The first shared release, for the club's tech meetup.

| | |
|---|---|
| Version | 1.0 |
| Source | commit `0bb86af` (shown on the radio and on the web page) |
| Based on | OpenGD77 R20260131 (hard fork) |
| Images | `OpenGD77X-1.0-GD-77.bin`, `OpenGD77X-1.0-DM-1801.bin` (about 97 % of the program flash) |
| SV air format | version 2 |

## What's in it

**The radio**

- **Analog FM radio:** OpenGD77's, on 2 m and 70 cm.
- **SVW and SVN digital voice** on 70 cm, simplex or through a repeater (split frequencies), push to talk, with no
  busy-channel lockout:
  - SILK speech at 8.8 or 5.6 kbit/s;
  - convolutional code with interleaving;
  - callsign in every frame;
  - access codes, emergency flag, busy lockout;
  - 15 courtesy tones;
  - optional AES-256 encryption with published keys, Canada only (Device Settings, **Encryption Features**: on by
    default, can be hidden).
- **Demo Zone** on the first start, with frequencies valid in both RAC and ARRL band plans.

**Security** ([docs/encryption-design.md](docs/encryption-design.md))

- **Encrypted storage, always:** every first start makes a new random AES-256 key (the chip's hardware random number
  generator); everything saved on the SPI flash and EEPROM is encrypted with it. The radio's memory chips read alone
  show only ciphertext.
- **High Security** (Menu > Radio Settings): **Secure Start** makes the radio start looking dead (no screen, light, sound
  or USB) until `*`, an 8-digit unlock code and `#` are keyed; a **duress code** keyed instead wipes the radio in the
  dark and starts it as new. Reflashing a Secure Start radio destroys its key: a forgotten code costs the data, never
  the radio. Both take the calibration files with them (they are encrypted too): keep copies to upload afterwards.

**The network**

- **USB network adapter** (CDC-NCM): plug in and the radio gives the computer its address (DHCP). A new radio is
  in **Captive Portal** mode: its **web interface** opens by itself (192.168.77.1) on systems that look for a hotel-style
  sign-in page (Windows, macOS, Android; Linux desktops may need the address typed), with:
  - user and admin accounts;
  - codeplug editing;
  - backup and restore;
  - a file store;
  - calibration charts.
- **Wireless Ethernet bridge** between two radios on 70 cm:
  - 4FSK at 4800, 8000 or 9600 baud;
  - Reed-Solomon FEC, ARQ, compression;
  - Wi-Fi style Wireless Modes: Ad-Hoc (roles settle themselves), Access Point, Station;
  - the callsign in every control frame; an optional AFSK (AX.25) station ID, off by default.

**Calibration**

- **RF calibration** with an RTL-SDR (`tools/rfcal.py`): deviation within 1 % and the carrier trimmed, in about a
  minute per radio.
- **Mic and speaker self-test** on the radio: SV audio EQ for that particular radio.
- Both calibrations are files on the radio that survive reflashing.

## New in this build

- **High Security and encrypted storage** (above).
- **Menus regrouped:** the main menu has 9 entries; everything set once is under **Radio Settings** (My Callsign, General
  Setup, Scan & Transmit, Display & Lights, Audio & Tones, SV Settings, Network Settings, High Security, Memory &
  Reset, Calibration). Labels tidied: VOX Level, Freq Bind, Batt Cal, DTMF Contacts.
- **Memory & Reset:** Factory Reset restarts into the first start and keeps the calibration files; Secure Erase,
  last in the list, is the total wipe (the storage key and calibration files too). Old DMR and Erase Old DMR are
  gone (every first start erases that area).
- **Removed:** the location features (channel location, Show Distance, Roaming, the Location page: these radios have
  no GPS), OpenGD77's start-up PIN (Secure Start replaces it), OpenGD77's "Settings Updated" box.
- **First start:** clearer stages (Initializing Flash, Initializing EEPROM, Loading Defaults, Restarting Radio);
  boot screen placeholders My Radio / MYCALL; DM-1801 default contrast one step lighter.
- **Fixed:** a duress wipe ended in a fault (the backlight timer was touched before it was started), so the radio
  came back on OpenGD77's defaults with a "Settings Updated" box; Restore stopped with an error at the storage key
  sectors; the radio's device info and the start-up PIN block are kept unencrypted, so another firmware flashed
  later starts cleanly.
- **Renamed:** SV9 / SV6 are now **SVW** / **SVN** (wide / narrow; the same on-air modes); the "USB Connected" status
  page is **Network Started**; Networking is **Network Startup**.

## Fixed earlier in this release cycle

- **Mic calibration lost on reflash:** a reflash deleted `miccal.json`, so Mic Cal had to be run again after every
  flash. It's now kept, like `rfcal.json`.
- **Power-on tone sputter:** the first note sputtered on radios with a mic calibration. Reading the file at boot
  paused the tone; the file is now read after the tone.
- **Mic Cal looked hung:** it showed "0%" while it waited for a busy channel to clear. It now shows "Channel Busy /
  Waiting".
- **GD-77 mic ceiling:** a mic that reaches full scale (GD-77) was recorded with a wrong ceiling, which switched the
  clip counter off.

## Cleaned up earlier in this release cycle

After the first build (commit `36b42ab`), the source was cleaned up and documented:

- **OpenGD77's code for other radios and build options removed:** about 14,000 lines the compiler never saw. The
  images built before and after each step were compared byte for byte.
- **Removed, never used by this release:** the DMR-data network path (chat, routed mode, band scope), the SILK speed
  test, the old lab screens and host transmit queue, the hotspot and satellite screens, 19 unused language files and
  the Japanese font, OpenGD77's IDE project files and DMR linker scripts.
- **Plug in, nothing to set (new after the first club test).** Setting a fixed address on the computer was the
  hardest part of first use, so the radio hands out addresses again, now built for two radios on one link. Two
  **Network Modes** ([04-first-use.md](docs/manual/04-first-use.md)):
  - **Captive Portal** (a new radio, 192.168.77.1): the page opens by itself, like hotel Wi-Fi; off the air.
  - **Ethernet Bridge:** the link. Each radio has its own address, and its pages open from both ends of the link
    (read-only from the far end). The computer keeps its own internet.
  - **Network Startup** in the radio's menu puts a radio with no computer on the air, for demonstrations.
- **Web API endpoints removed:** `/api/chat`, `/api/net/mode`, `/api/scan`, `/status.json`. `/api/net` reports
  less (no DHCP leases).
- **The web CPS** no longer carries the hidden DMR ID database, contacts and TG-list editors. The database writer
  could have overwritten the file store, which now lives in that flash area.
- **Fixed:** keys 5 and 6 on the radio's USB status screens restarted the link wired to the removed routed mode,
  so the bridge stopped passing traffic until the next restart; the web pages' JSON could carry control characters
  from a callsign or file name.
- **Documented:** every OpenGD77X source file says what it is, and every public function has a comment. New:
  [docs/architecture.md](docs/architecture.md) and [tools/README.md](tools/README.md); the SV link simulator is now
  in the source (`tools/sv/sim`).
- **Fixed, found with the new radio simulator:** on the VFO screen, holding SK1 drew the mode line over the channel
  details; Up/Down in an empty list (DTMF Contacts on a new radio) divided by zero; the web Calibration page stayed
  blank when opened from another page; two rows of the USB status pages touched the line under them.
- **New: pictures of every screen.** [docs/menu-tree.md](docs/menu-tree.md) shows the radio's whole menu tree and
  every web page, and `screenshots/` holds all the pictures (the radio's own code, run on a PC by
  `tools/radio-sim`).

## What was tested

| | GD-77 A | GD-77 B | DM-1801 |
|---|---|---|---|
| Flash and first start | yes | yes | yes |
| SV voice on air | yes (GD-77 ↔ GD-77) | yes | transmit measured with the SDR; a voice contact not recorded |
| Network bridge on air | yes (GD-77 ↔ GD-77) | yes | yes (with a GD-77) |
| RF calibration (quick) | worst 0.9 % | worst 0.7 % | worst 0.6 % |
| Mic Cal | OK | OK | OK |

Everything was tested on Linux, apart from one check: the DM-1801's USB network and link also worked from a Windows
PC.

## Known issues

- **Experimental.** Three radios and a few weeks of development. Expect rough edges.
- **This exact image (commit `0bb86af`)** is checked on a radio before the meetup; the table above is from the
  development builds before the clean-up.
- **High Security** (Secure Start, unlock and duress codes, encrypted storage) was tested on a DM-1801; the duress
  fix and the Restore fix of this build are checked on the PC (the storage code against a chip emulator, the screens
  in the simulator) and are to be confirmed on a radio.
- **Backup tools:** the web page's Backup Restore and `tools/radio_backup.py` are to be re-checked on this release.
- **USB ID:** the USB network device uses the pid.codes **test** ID (1209:0001). Fine for experimenting, not for
  wide distribution.
- **One radio at a time** in Captive Portal mode: every radio there is 192.168.77.1. In Ethernet Bridge mode each
  radio has its own address.
- **USB network after a restart:** it can occasionally come back stuck after the radio restarts. Replug the cable.
- **DM-1801 adjacent-channel power** measures 10–15 dB worse than the GD-77's in our SDR set-up. The cause (radio or
  measurement) is open.
- **Carrier calibration:** good to about ±50–100 Hz. Our SDR has an ~82 Hz step near 444.5 MHz that we haven't
  resolved.
- **Mic Cal on GD-77s** repeats to about 2 dB, against 0.6 dB on the DM-1801. Its level search needs more headroom
  for the GD-77's mic.
- **SDR receiver for SV:** `tools/sv/svrx.py` (in the source), written from the specification alone, still decodes
  only air format version 1. The specification in `docs/sv-air-format.md` is complete.
- **Bands and links:** SV voice and the link are 70 cm only, and point-to-point only. Point-to-multipoint is
  designed but not built.
- **No DMR,** and no AMBE voice prompts.
- **Windows and macOS:** flashing is untested on both, and USB networking on macOS. On Windows, USB networking
  worked once.

## Thanks

To the OpenGD77 team, on whose work all of this stands; see [LICENSING.md](LICENSING.md).
