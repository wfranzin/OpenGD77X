# OpenGD77X Tools

Everything here runs on a Linux PC. Each tool explains itself: `--help` for the Python tools, running a shell script
with no arguments, or the comment at the top of the file. This page says which tool is for what, in the order you are
likely to need them.

Python packages: `pip install -r tools/requirements.txt` (or Debian/Ubuntu: `sudo apt install python3-usb
python3-urllib3 python3-numpy`). For RF calibration also `rtl-sdr`.

## For everyone

### `flash.sh`: put OpenGD77X on a radio

```
sudo tools/flash.sh GD-77   firmware/OpenGD77X-<version>-GD-77.bin
sudo tools/flash.sh DM-1801 firmware/OpenGD77X-<version>-DM-1801.bin
```

The radio must be in firmware-update (DFU) mode, and it must be the only one ([manual 03](../docs/manual/03-flashing.md)).
The script refuses an image for the other model or one that is not OpenGD77X, refuses when not exactly one radio is
in DFU mode, and runs the OpenGD77 loader (`loader/`) with nothing remembered, so the loader cannot merge an official
DMR vocoder into the image. Never writes the bootloader or the calibration.

### `radio_backup.py`: read-only copy of the whole radio

```
python3 tools/radio_backup.py /dev/ttyACM0 my-gd77-20261202
```

Writes `<prefix>_flash.bin` (1 MB, factory calibration included) and `<prefix>_eeprom.bin` (64 KB) and prints their
SHA-256. Reads only; refuses to overwrite an earlier backup. Works on OpenGD77X and OpenGD77 ([manual 02](../docs/manual/02-backup.md)). On OpenGD77X the radio decrypts what it
sends, so the files are plain: keep them safe; the storage key records read as erased.

### `rfcal.py`: RF calibration with an RTL-SDR

```
python3 tools/rfcal.py carrier --out my-cal-runs   # once per SDR: times its clock (12+ minutes), trims the carrier
python3 tools/rfcal.py quick   --out my-cal-runs   # each radio, about 1 minute: deviation and carrier -> rfcal.json
python3 tools/rfcal.py check   --out my-cal-runs   # measure with the radio's current calibration, change nothing
```

Without the udev rules in `linux/`, run it with `sudo`. Also `survey` (measure only) and `write` (a full survey over
the band, then write). It transmits at 50 mW in
430–450 MHz, never in 435–438 MHz, with listen-before-talk and station ID. The radio's factory calibration is never
read or written: the result is the file `rfcal.json` on the radio, and deleting it undoes everything
([manual 07](../docs/manual/07-rf-calibration.md)).

### `linux/`: one-time set-up

| File | What |
|---|---|
| `99-opengd77x.rules` | udev rules: flash and calibrate without `sudo` (install instructions inside) |

### `loader/`

The OpenGD77 firmware loader (Roger Clark VK3KYY, Daniel Caujolle-Bert F1RMB), unchanged, under its own licence.
Use it through `flash.sh`.

## For developers

### Building and testing

| Command | What |
|---|---|
| `make -C firmware -f Makefile.gnu RADIO=GD77` | The firmware ([manual 09](../docs/manual/09-building.md)) |
| `make -C firmware/tests check` | PC tests: the link's Reed-Solomon coder, compressor and protocol over simulated channels, the multipoint prototype, the modem framing, the callsign check, the radio's DHCP and DNS servers in both Network Modes, SHA-256/PBKDF2, and the storage encryption against a flash/EEPROM emulator |
| `python3 tools/gen_webapps.py` | Turns `web/apps/*` and `web/cps/index.html` into `firmware/source/hamnet/webapps_builtin.h`. The Makefile runs it when a page changes; to add a page, add it to the list in the script and a link in `web/apps/nav.js` |
| `node web/test/cps_roundtrip.js <backup prefix>` | The web CPS against a radio backup (from `radio_backup.py`), no radio needed: decode and re-encode every record, edits read back, codeplug file round trip |
| `node web/test/cps_live.js web/cps/index.html http://192.168.77.1 <backup prefix>` | The web CPS against a live radio, read only: what it reads must match a serial backup taken just before |
| `sudo tools/radio-proxy.py` | Several radios' web pages on one PC: every radio is 192.168.77.1 on its own USB interface, so the proxy gives each one a local port (http://localhost:8077/, :8078, ...) |

### Radio simulator and screenshots: `radio-sim/`

The radio's own UI code on the PC: `main.c`, every `user_interface/*.c`, the settings, codeplug, first boot, file store,
link settings and SV screen code, compiled unchanged with the release build's switches (GD-77). `sim.c` is the radio
around it: EEPROM and SPI flash as memory images (blank at first, so the real first boot runs and makes the
Demo Zone; a placeholder calibration marker, no real radio's data), the LCD frames, the keypad and side keys
under OpenGD77's own debounce and long-press logic, the 1 ms clock in simulated time (a minute of radio time takes
well under a second). The radio chips, the modem, SV audio, USB and the RTOS are stubs (`sim_stubs.c` by hand,
`stubs_auto.c` generated). What it cannot show: anything received or transmitted, so signal, battery and temperature
are fixed placeholders.

| Command | What |
|---|---|
| `tools/radio-sim/screenshots.sh` | Remakes [screenshots/](../screenshots/README.md) from the current source (about 2.5 minutes): the three below, in order. Commit the result with the change that altered a screen |
| `python3 tools/radio-sim/capture.py` | Every radio screen into `screenshots/radio/`: walks the menus with the keys, every line of every list (Down until the list comes round), the quick menus, VFO mode, SK1, PTT; the network status pages, with the link running on sample traffic (`sim_net.c`). Presses no Left/Right, so no setting changes |
| `python3 tools/radio-sim/webshots.py` | Every web page into `screenshots/web/desktop/` (1280 px) and `mobile/` (390 px at 2x): a stand-in radio on 127.0.0.1, the browser's proxy (so the pages open at the radio's own address, as on a radio), serves the pages and the firmware's own `/api/link`, `/api/radio`, `/api/files`, `/api/meminfo` answers from the simulator, and `/api/mem` from its memory images (so the CPS shows the first-boot codeplug); `shoot.mjs` drives a headless Chromium over the DevTools protocol. `--serve PORT` only runs the stand-in, for working on the pages without a radio (`http://127.0.0.1:PORT/radio`): the Radio page's saves then go through the firmware's own checks in the running simulator, so a refused frequency or callsign gets the radio's own message |
| `python3 tools/radio-sim/gallery.py` | `screenshots/README.md` from the two `index.json` files |
| `python3 tools/radio-sim/build.py` | Only builds `tools/radio-sim/build-GD77/radiosim`; prints which symbols got stubs |
| `radiosim <script> <out> <mem>` | The simulator itself, driven by a script of `wait`, `press`, `hold`, `down`/`up`, `shot`, `frame`, `json`, `net`, `menus`, `linkset` lines (the list is at the top of `sim.c`); `-` reads the script from stdin |
| `python3 tools/radio-sim/lcd2png.py <frame.pbm>...` | An LCD frame (128x64) as the screen looks, scaled up |

Needs gcc, Python 3 with Pillow, Node 22 or later and a Chromium. On Ubuntu 23.10 and later only the snap Chromium
may use its sandbox, so `webshots.py` takes `/snap/bin/chromium` first. Where the firmware does something a PC traps
on (reading through address 0, dividing by zero), the simulator stops: two such places were found and fixed this way,
and a screen drawn wrong in the simulator is drawn wrong on the radio too (the VFO screen's SK1 details were, and two
status page rows touched the line under them).

The menu walk takes the menu names from the firmware (`menus`), so a renamed or added entry needs no change here. The
radio pictures come out identical on every run; a web picture may differ by a few pixels of layout between runs.

### SV voice: `sv/`

`make -C tools/sv` builds two programs from the firmware's own SV and SILK sources:

| Program | What |
|---|---|
| `sv/sim/svsim` | The SV link simulator: 4FSK through noise and Rayleigh fading, the real frame format and code, the resulting SILK frame loss; or speech through a chosen condition; or a transmission as IQ samples. Usage at the top of `sim/svsim.c`; results and decisions in [docs/sv-link-simulation.md](../docs/sv-link-simulation.md) |
| `sv/sim/run.sh` | Reruns every curve of the published version 2 table and prints it (about 15 minutes, four processes) |
| `sv/sim/summary.py` | The table from a folder of sweep CSV files |
| `sv/svrx.py` | An SDR receiver for SV, written from [docs/sv-air-format.md](../docs/sv-air-format.md) alone, as a check of the specification (version 1 frames for now) |
| `sv/svdec` | SILK frames from `svrx.py --silk` to a WAV file |

### Bench and maintenance: `dev/`

| Tool | What |
|---|---|
| `dev/bridge_bench.sh` | Two radios on one PC: each radio's USB network in its own network namespace, so a ping between them must cross the air |
| `dev/webfwd.sh` | With `bridge_bench.sh`: opens both radios' web pages from an ordinary browser |
| `dev/make_package.sh` | Builds the release folder from one commit: both images from scratch, the user tools, the manual and docs, the source tarball; checks every link, the images and the checksums |
| `dev/check_identical.sh` | Proves that a clean-up did not change the firmware: builds a commit and the working tree, compares both radios' images byte for byte |
| `dev/strip_dead_ifdefs.py` | Removes preprocessor branches no OpenGD77X build compiles (other radios, old options); check with `check_identical.sh` |

## Safety rules the tools keep

- **Bootloader and calibration:** nothing here writes the radio's bootloader or its factory calibration. The firmware
  refuses writes to the calibration sectors too (`firmware/source/hamnet/mem_api.c`).
- **Transmitting:** only `rfcal.py` and the bench set-up transmit: 50 mW, 430–450 MHz without 435–438 MHz, with
  station ID. You need your amateur licence, and your callsign set on the radio.
- **One radio at a time** in DFU mode for `flash.sh`, and on USB for `rfcal.py`.
