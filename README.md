<!-- The release folder's front page: tools/dev/make_package.sh copies it to the folder's top, so its links are relative to that. -->
# OpenGD77X 1.0

**OpenGD77X** ("X" for Experimental) is firmware for the **Radioddity GD-77** and **Baofeng DM-1801** handhelds,
built on OpenGD77. It turns a cheap DMR handheld into:

- **A full analog FM radio.** OpenGD77's FM radio and menus, unchanged.
- **SV digital voice.** Our own digital voice mode, using the SILK speech codec (from Opus) with error correction
  and the callsign in every frame. Press PTT and talk, radio to radio, no computer. It comes in two widths:
  - **SVW:** 8.8 kbit/s speech on 25 kHz channels.
  - **SVN:** 5.6 kbit/s speech on 12.5 kHz channels.
- **An IP network radio.** Plug the radio into a computer's USB port and it becomes a network adapter with a web
  interface. Two radios form a **wireless Ethernet bridge** on 70 cm: 4FSK at up to 9600 baud, error correction,
  retransmission and compression. Web pages cross the link at about 35 kbit/s.
- **A high-security radio.** Everything it stores is encrypted (AES-256, a new random key at every first start).
  With **Secure Start** on it looks dead until `*`, an 8-digit code and `#` are keyed; a duress code wipes it instead.

It also calibrates itself better than the factory does:

- **RF calibration.** A 1-minute alignment with a $30 RTL-SDR dongle puts each radio's deviation within 1 % and
  trims its carrier frequency.
- **Mic and speaker self-test.** The radio plays a tone sweep through its own speaker and listens with its own mic,
  then sets up the SV audio EQ for that particular unit.

DMR and the AMBE vocoder are **not** part of OpenGD77X. If you need DMR, keep stock firmware or OpenGD77.

> This is experimental amateur radio firmware, shared for the club's tech meetup. It works well on the three radios
> it was developed on. Read [docs/01-before-you-start.md](docs/manual/01-before-you-start.md) before you flash anything.

## What's in this folder

| Path | What |
|---|---|
| `firmware/` | Ready-to-flash images for GD-77 and DM-1801, with `SHA256SUMS` |
| `tools/flash.sh` | Safe flashing wrapper (Linux) around the bundled OpenGD77 firmware loader |
| `tools/radio_backup.py` | Read-only backup of the radio's EEPROM and external flash over USB |
| `tools/rfcal.py` | RF calibration with an RTL-SDR |
| `tools/linux/` | udev rules, so flashing and backups need no sudo |
| `tools/loader/` | The OpenGD77 firmware loader (Roger Clark VK3KYY, Daniel Caujolle-Bert F1RMB), unchanged |
| `tools/README.md` | What each tool does, including the developer tools in the source |
| `source/` | The complete source code of this release, as a tarball |
| `docs/manual/` | The manual, listed below |
| `docs/menu-tree.md` | Every radio screen and web page with a picture, and how they connect |
| `screenshots/` | All the pictures: every line of every radio menu, every web page on a desktop and a phone |
| `docs/architecture.md` | How the firmware works inside |
| `docs/sv-air-format.md` | The SVW/SVN over-the-air specification |
| `docs/glink-air-format.md` | The GLINK data link's over-the-air specification (identification, frames) |
| `docs/encryption-design.md` | Storage encryption, High Security, voice encryption |
| `docs/results/` | Our measurements: what you should be able to reproduce |
| `CLUB-HANDOUT.md` | One page for the meetup table |
| `RELEASE-NOTES.md` | What is new, what was tested, known issues |
| `LICENSING.md`, `LICENSE.txt`, `LICENSE-MIT.txt` | Licences (firmware non-commercial; our own code MIT) and credits |
| `SHA256SUMS` | Checksums of every file in this folder |

## The short path

1. **Read** [docs/01-before-you-start.md](docs/manual/01-before-you-start.md): licences, what gets erased, how to get back.
2. **Save your codeplug** with your usual CPS. Flashing replaces your channels with a demonstration set.
3. **Flash:** see [docs/03-flashing.md](docs/manual/03-flashing.md).

   ```
   sudo tools/flash.sh GD-77 firmware/OpenGD77X-1.0-GD-77.bin
   ```
4. **Back up the radio:** see [docs/02-backup.md](docs/manual/02-backup.md). Plug the radio into USB: its page opens by
   itself (otherwise open **http://192.168.77.1**). Sign in as `admin` / `admin`, then go to **Backup Restore** and **Download Backup**.
   Keep that file.
5. **Set your callsign** in the banner on the web page, then try SV voice with a second radio:
   [docs/05-sv-voice.md](docs/manual/05-sv-voice.md).
6. **Optional:**
   - Network bridge: [docs/06-network-link.md](docs/manual/06-network-link.md)
   - RF calibration: [docs/07-rf-calibration.md](docs/manual/07-rf-calibration.md)
   - Mic Cal: [docs/08-mic-calibration.md](docs/manual/08-mic-calibration.md)

## All documents

| | |
|---|---|
| [01 Before You Start](docs/manual/01-before-you-start.md) | Licences, legal, risks, what is erased, what is never touched |
| [02 Backup](docs/manual/02-backup.md) | Backing up before and after, and restoring |
| [03 Flashing](docs/manual/03-flashing.md) | Flashing from Linux; Windows and macOS notes |
| [04 First Use](docs/manual/04-first-use.md) | The radio's screens, the USB network, the web interface, the defaults |
| [05 SV Voice](docs/manual/05-sv-voice.md) | SVW and SVN digital voice: channels, callsign, tones, encryption |
| [06 Network Link](docs/manual/06-network-link.md) | Two radios as a wireless Ethernet bridge |
| [07 RF Calibration](docs/manual/07-rf-calibration.md) | RTL-SDR alignment of deviation and carrier |
| [08 Mic Calibration](docs/manual/08-mic-calibration.md) | The mic and speaker self-test and what it changes |
| [09 Building](docs/manual/09-building.md) | Building the firmware from source, and checking it matches |
| [10 Going Back](docs/manual/10-going-back.md) | Back to stock firmware or OpenGD77 |
| [11 Troubleshooting](docs/manual/11-troubleshooting.md) | Problems we hit, and what fixed them |
| [SV Air Format](docs/sv-air-format.md) | The SVW/SVN over-the-air specification, published so anyone can build compatible gear |
| [GLINK Air Format](docs/glink-air-format.md) | The data link's over-the-air specification: how to identify and decode it |
| [Encryption Design](docs/encryption-design.md) | Storage encryption, High Security (Secure Start, duress code), voice encryption |
| [Architecture](docs/architecture.md) | How the firmware works inside: tasks, data paths, memory |
| [Tools](tools/README.md) | Every tool, for users and developers |
| [Results](docs/results/RESULTS.md) | Measurements from our three radios |

## Credits

OpenGD77X stands on **OpenGD77**: Roger VK3KYY, Daniel F1RMB, Kai DG4KLU, Colin G4EML, Alex DL4LEX, Jason
VK7ZJA (SK) and many others. It also uses NXP's MCUXpresso SDK, FreeRTOS, lwIP and SILK from the Opus
project, and borrows techniques from RadioFoundry. Details are in [LICENSING.md](LICENSING.md).

OpenGD77X was developed by William VE4VR, with Claude Code by Anthropic as engineering assistant.
