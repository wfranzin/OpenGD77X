# OpenGD77X Architecture

How the firmware fits together: who runs where, which code owns the radio when, how data moves, and where things are
kept. For using the radio, see the [manual](manual/); for the SV air format, [sv-air-format.md](sv-air-format.md).
Every OpenGD77X source file starts with a comment saying what it does, and every function in OpenGD77X's own headers
is described where it is declared; this page is the map between them.

## The big picture

OpenGD77X is OpenGD77 (an FM/DMR firmware for the GD-77 family) with DMR removed and three things added:

```
                 ┌──────────────────────── radio (MK22FN512: Cortex-M4, 512 KB flash, 128 KB RAM) ───────────────────────┐
 computer ─USB─► │ CDC-NCM ─► ncm_netif ─┬─► lwIP ─► portal (web server, /api) ─► files, mem_api, settings              │
 (Ethernet)      │  (USB class)          │                                                                              │
                 │                       └─► bridge ─► glink (ARQ, RS, LZ) ─► gl_port ─┐                                │
                 │ CDC-ACM serial ─► usb_com (CPS protocol, lab commands)              │                                │
                 │                                                                     ▼                                │
                 │ PTT, mic ─► sv_voice (SILK, convolutional code, AES) ─────────► lab modem ─► HR-C6000 + AT1846S ─► air│
                 │                                                                     ▲                                │
                 │ OpenGD77: keypad, display, menus, codeplug, analog FM ──────────────┘ (when no modem user is active) │
                 └──────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

- **The analog radio** is OpenGD77's, unchanged in behaviour: menus, channels, zones, VFOs, CTCSS/DCS, APRS beacons.
- **The modem layer** (`source/lab`, "lab" after the bench firmware it grew from) uses the HR-C6000, the DMR chip,
  as a 4FSK modem at 4800 to 9600 baud. While the modem layer owns the radio, OpenGD77's own receive and transmit are
  paused; when it lets go, OpenGD77 gets the radio back exactly as before.
- **Two users of the modem**, never at the same time:
  - **SV voice** (`source/sv`): push to talk on an SV channel, SILK speech, docs/sv-air-format.md.
  - **The wireless bridge** (`source/hamnet/bridge.c` + `source/glink`): while the USB network is up, Ethernet
    frames from the computer cross the air to the other radio.
- **The USB network** (`source/usb/usb_device_cdc_ncm.c`, `source/hamnet`): the radio is a USB Ethernet adapter. Frames
  addressed to the radio itself go to its small IP stack (lwIP) and web server; everything else goes to the bridge.

## Source layout

| Path | What | Origin |
|---|---|---|
| `firmware/source/hardware`, `interfaces`, `io` | Chips (AT1846S, HR-C6000, UC1701 display, EEPROM, SPI flash), buses, keys, LEDs | OpenGD77 (the EEPROM and SPI flash drivers encrypt: `secure_store.h`) |
| `firmware/source/functions` | Radio logic: trx, codeplug, settings, calibration, sound, APRS | OpenGD77 (+ `fault_log`, `fw_version`) |
| `firmware/source/user_interface` | Screens and menus | OpenGD77 (+ `menuSvCal`, `menuSvHeard`, `menuNetwork`, `menuStorage`, `menuSecurity`, `menuCallsign`, `uiNetStatus`, `uiLab`) |
| `firmware/source/lab` | The 4FSK modem on the HR-C6000: framing (`labFrame.c`); the modem task, the bench and calibration modes and the AFSK station ID (`labTask.c`) | OpenGD77X |
| `firmware/source/glink` | The link protocol: Reed-Solomon (`gl_rs`), compression (`gl_lzr`), ARQ and rate profiles (`gl_link`), frame direction (`gl_dir`), multipoint prototype (`gl_mac`, PC only) | OpenGD77X |
| `firmware/source/sv` | SV voice: the task (`sv_voice.c`), FEC (`sv_fec.c`), SILK wrapper (`sv_codec.c`), AES (`sv_aes.c`), mic self-test (`sv_miccal.c`) | OpenGD77X |
| `firmware/source/hamnet` | USB network glue (`ncm_netif`), bridge, web server (`portal`), file store (`files`), memory API, first boot, storage menu back end, link settings, RF calibration, storage encryption and High Security (`secure_store`, `sha256`) | OpenGD77X |
| `firmware/source/usb` | USB device: OpenGD77's serial port (`usb_com.c`) plus our NCM network class and `usb_guard` | NXP / OpenGD77 / OpenGD77X |
| `firmware/third_party` | lwIP (IPv4 core only) and SILK (from Opus, fixed point) | third party |
| `firmware/amazon-freertos`, `drivers`, `device`, `CMSIS`, `usb`, `board` | FreeRTOS and NXP's SDK | third party |
| `firmware/tests` | PC tests (`make -C firmware/tests check`) | OpenGD77X |
| `web/` | The web pages (built into the image) and their tests | OpenGD77X |
| `tools/` | PC tools: see [tools/README.md](../tools/README.md) | OpenGD77X (loader: OpenGD77) |

## Tasks and timing

FreeRTOS, 1 ms tick, five priority levels.

| Task | Priority | Stack | Runs |
|---|---|---|---|
| `mainTask` (main.c) | 3 | 5000 B | OpenGD77's UI loop, once per 1 ms tick (`vTaskDelayUntil`; stock OpenGD77 spins). OpenGD77X adds: `hamnetPoll()` (USB network frames, lwIP, web server, bridge, link), `svPoll()` (SV on or off with the channel), `labHandbackPoll()` |
| `hrc6000Task` (HR-C6000.c) | 3; **4 while the modem layer owns the radio** | 5000 B | OpenGD77's DMR engine (idle: no DMR); becomes `labTaskMain()` when the modem layer takes the chip: burst timing, frame transmit and receive, the station ID |
| `svvoice` (sv_voice.c) | 3 | 5000 B, static | SV voice: PTT, mic, SILK encode and decode, FEC, playback. Preempted by the modem task, which keeps the slot deadlines |
| `beepTask` (sound.c) | 3 | 1000 B | OpenGD77's tones and melodies |
| FreeRTOS timer task | 4 | | Kernel timers |

Interrupts: the HR-C6000's PORTC interrupt goes to OpenGD77's handler, or to `labIsr()` while the modem layer owns the
chip. USB interrupts fill the NCM receive buffer (`ncm_netif.c`), and the main task empties it; nothing in an
interrupt touches lwIP.

lwIP runs with `NO_SYS` (no threads), entirely inside the main task. The web server can block the main task for a
moment (flash writes, `/api/at` waits for the modem task); that pauses the UI, never the modem's timing.

## Who owns the radio

```
            channel is SV (digital) and USB network idle                USB network up (link mode not Off)
 OpenGD77 FM ─────────────────────────────────────────► SV voice      OpenGD77 FM ──────────────────────► bridge
     ▲      ◄───────────── svStop / svPoll ────────────     │              ▲      ◄── USB gone 2 s / Off ──   │
     │                                                       │              │                                │
     └────────── labStop() → labHandbackPoll(): chips re-initialised, channel reloaded ────────────────────────┘
```

- `svPoll()` (main loop) calls `svStart()` when an SV channel is selected and the USB network is idle, and `svStop()`
  otherwise. `svChannelCheck()` refuses anything outside 70 cm (both frequencies of a split).
- `bridgePoll()` starts the link when the USB network comes up (`labStartOnFrequency()`), and gives the radio back 2 s
  after USB goes away, or at once when the link mode is set to Off. **The USB network wins**: a running SV session is
  stopped first.
- `labStop()` can be called from any task; the modem task finishes its burst, then the main task's
  `labHandbackPoll()` re-initialises the chips and reloads the channel (OpenGD77's set-up code is not safe to run in a
  critical section, so it runs there).
- While the modem layer owns the chips, `labHardwareLocked()` makes OpenGD77's register writes no-ops, so a menu that
  changes, say, the volume cannot disturb a transmission.

## Data paths

### Computer → air → computer (the bridge)

1. The computer sends an Ethernet frame. The NCM class receives an NTB (a USB transfer holding frames) into
   `s_rxBuf` (interrupt); `hamnetPoll()` in the main task takes the frames out.
2. `ncm_netif.c` decides: a frame for the radio's own MAC, an ARP request for its address (`linkOwnIp()`:
   192.168.77.1/24 in Captive Portal mode, its bridge address in Ethernet Bridge mode), or a DHCP request goes to
   lwIP (the web server, and `netsvc.c`'s DHCP and DNS servers). Everything else goes to `bridgeTakeFrame()`, which
   drops it in Captive Portal mode. From the air, frames for the radio go to lwIP too (`hamnetFromAir`), and the
   radio's own answers leave on the side their destination is on, so its pages answer from both ends of a link
   (read-only over the air).
3. `bridge.c` filters for airtime (IPv4 and ARP pass; IPv6 and multicast chatter do not) and hands the frame to glink.
4. `gl_link.c` compresses it (`gl_lzr`), packs records into its byte stream, splits the stream into 21-byte data
   frames, protects each with RS(30,24) (`gl_rs`), and sends bursts when its turn in the superframe comes (the access
   point, `isBase` in the code, runs the superframe; in Ad-Hoc mode the roles are settled automatically). Lost frames are resent (selective ACK).
5. `gl_port.c` hands each burst to the modem (`labModem` hooks); the modem task transmits at the profile (symbol rate
   and deviation) the access point chose from both directions' quality.
6. The other radio's modem task queues received frames; its main task feeds them to glink, which rebuilds the stream
   and passes whole Ethernet frames to `ncm_netif`, which sends them to its computer.

The radio adds no encryption and inspects no content. The callsign is in every control frame; in addition an AX.25
UI station ID goes out in AFSK 1200 between bursts, at the start and every 9.5 minutes (`gl_port.c` decides,
`labTask.c` sends it with OpenGD77's APRS encoder on the AT1846S tone generator).

### The radio's web pages

lwIP (TCP, ICMP, ARP; no UDP, no DHCP, one interface, no forwarding) → `portal.c`, a small HTTP/1.1 server with up to
four connections. The core pages (`web/apps/*`, `web/cps/index.html`) are compiled into the image as gzip
(`webapps_builtin.h`, made by `tools/gen_webapps.py` during the build). Files uploaded to the file store can be served
as extra apps (`/apps/<name>.html`, listed by the side menu) or plain files (`/f/<name>`, sandboxed).

| Endpoint | Account | What |
|---|---|---|
| `/api/whoami`, `/api/auth` | any | Who is signed in; sign-in check |
| `/api/radio` | user | Model, versions, callsign, channel state (the Voice Channel page) |
| `/api/link` | user (GET), admin (POST) | Link settings and status; system state: calibration (`sys.rfcal`), the last fault (`sys.fault`), reset cause, temperature |
| `/api/net` | user | USB network counters, USB restarts and their cause |
| `/api/diag` | user | SV counters (`svStats`) and the factory modulation table (the Calibration page's chart) |
| `/api/meminfo` | user | EEPROM and flash sizes and their protected ranges (for the web CPS and Backup Restore) |
| `/api/files`, `/api/files/delete` | user (list, read), admin (write) | The file store |
| `/api/mem` | admin | Raw EEPROM and SPI flash bytes, for the web CPS and Backup Restore; protected areas refused (`mem_api.c`) |
| `/api/keys` | admin | SV encryption keys |
| `/api/at` | admin | Read one radio chip register while the link runs (diagnosis; read only) |
| `/api/reboot` | admin | Restart |
| `/setup` | admin | Callsign form target (the callsign banner) |

Any other host name in a request is answered with a redirect to the radio's own address. Accounts: `user`/`user` and
`admin`/`admin` until changed (link settings sector). Three wrong sign-ins block sign-in for 3 s.

### SV voice

Transmit (`sv_voice.c`): PTT → the HR-C6000's I2S mic samples at 8 kHz → high-pass and the per-radio EQ from
`miccal.json` → SILK (8.8 kbit/s for SVW, 5.6 kbit/s for SVN) in 20 ms frames → optional AES-256-CTR → a group of 4
radio frames: group byte, slow data (station ID blocks), CRC-8, SILK frames each with CRC-16 → convolutional code
(K = 7, punctured, interleaved over the group: `sv_fec.c`) → 4FSK frames to the modem. Headers start an over;
end-of-transmission frames close it.

Receive: frames from the modem with soft values → Viterbi per group → CRC checks → decrypt → SILK decode (lost frames
concealed) → I2S to the speaker; courtesy tone at the end; Last Heard updated. `svStats` counts every step.

### The serial port (CDC-ACM)

The radio also appears as a serial port. `usb_com.c` speaks OpenGD77's CPS protocol (`R` read, `W` write, `C`
control) and OpenGD77X's modem commands:

| Command | Use |
|---|---|
| `X` | Modem test modes (TX test, RX test, bench modes), used by `tools/rfcal.py` |
| `Y` | Chip register read or write through the modem task, used by `tools/rfcal.py` |
| `Z` | Calibration progress text for the radio's screen, sent by `tools/rfcal.py` |
| `F` | Received modem frames with erasure marks (diagnosis) |
| `J` | FM receive audio copy (diagnosis) |
| `K` | Raw HR-C6000 receive records (diagnosis; `firmware/tests/lab/capDecode`) |

`radio_backup.py` uses only `R`. The bench scripts that used `F`, `J` and `K` are not part of this release. Every
transmit path is time-limited (`LAB_TX_MAX_MS`).

## Memory

### Internal flash (512 KB)

| Range | What |
|---|---|
| 0x00000–0x03FFF | The bootloader (DFU). Never written: the loader writes only the application area |
| 0x04000–0x7F7FF | The firmware image (about 476 KB of 494 KB), web pages included |

### RAM (two 64 KB blocks)

| Block | Holds |
|---|---|
| SRAM_UPPER (0x20000000) | The **overlay**: the link's buffers (`gl_port`, `gl_link`, 24 KB) and SV voice's buffers (`sv_voice`, 24 KB) at the **same address**, because the two never run at once (`include/sv/overlay.h`, the linker script's `OVERLAY`). Then `.bss`, including the FreeRTOS heap (15.5 KB, heap_4: the task stacks) |
| SRAM_LOWER (0x1FFF0000) | Initialised data, OpenGD77's buffers placed there, lwIP's heap (`MEM_SIZE` 8 KB), the main stack, the reset-surviving fault log (`.noinit`) |

The overlay is not zeroed at boot; its users initialise it when they start (`glInit`, the SV codec inits).

### SPI flash (1 MB, 4 KB sectors)

Everything is stored encrypted (AES-256-CTR per 16-byte block, in the drivers) except the calibration sectors and
0xE0000 upward: see [encryption-design.md](encryption-design.md) section 3.

| Range | What | Who writes it |
|---|---|---|
| 0x00000–0x0EFFF | OpenGD77 custom data: boot picture, boot melody | Web CPS (Radio Settings) |
| 0x0F000 | **Calibration, working copy** | Nobody: protected (`mem_api.c`, `storage.c`) |
| 0x10000, 0x11000 | File store directory (two copies, sequence numbered) | `files.c` |
| 0x12000–0x7AFFF | File store, region 1 (DM-1801: stops at 0x6F000) | `files.c` |
| 0x6F000 (DM-1801) / 0x8F000 (GD-77) | **Factory calibration** | Nobody: protected |
| 0x7B000–0x87FFF | Codeplug channel banks (channels 129–1024) | OpenGD77, web CPS |
| 0x88000–0x8EFFF | Old DMR contacts and TG lists (erased at the first start, unused) | Web CPS round trip only |
| 0x90000–0xB6FFF | File store, region 2 | `files.c` |
| 0xB7000 | Link settings, web accounts, management address | `link_config.c` |
| 0xB8000–0xDFFFF | File store, region 3 | `files.c` |
| 0xE0000–0xFDFFF | Old voice prompts area (unused: OpenGD77X does not play AMBE prompts); not encrypted | Secure Erase only |
| 0xFE000, 0xFF000 | **Storage key records** (two copies); raw access shows them erased and refuses writes | `secure_store.c` |

The file store (about 730 KB) holds the user's files, web apps, and the calibration files `rfcal.json` and
`miccal.json`. Each file is one contiguous run of sectors, so downloads stream straight from flash.

### EEPROM (64 KB)

OpenGD77's codeplug (channels 1–128, zones, general settings) and its settings block at 0x6000. The settings block is
the radio's own; `/api/mem` refuses to write it. Encrypted like the SPI flash, except the device info (0x80–0xDF) and
the boot screen / start-up PIN block (0x7510–0x751F).

## Boot and first boot

1. OpenGD77's start-up: clocks, chips, the SPI flash.
2. `ssBoot()` (`secure_store.c`): loads the storage key. With Secure Start on, the radio waits here in the dark for
   `*` code `#`; the duress code instead destroys the key and asks for a dark first boot.
3. `firstBootInit()` (`first_boot.c`): if the image differs from the one that last set the radio up (an image hash),
   a Factory Reset or Secure Erase asked for it, or the duress code was keyed, the radio is reset to known defaults:
   a new storage key, EEPROM zeroed and read back (device info and DTMF timing kept), SPI flash erased apart from the
   protected areas, the Demo Zone and boot screen written, `rfcal.json` and `miccal.json` put back. The screens
   "Initializing Flash", "Initializing EEPROM", "Loading Defaults", "Restarting Radio" show meanwhile (nothing in
   the dark); an interrupted setup runs again at the next start. The radio then restarts.
4. Settings load, the boot screen and power-on tone; then `miccal.json` is read (after the tone, so the tone never
   stutters).
5. `hamnetInit()`: the USB network, lwIP and the web server; `svVoiceStart()`: the SV task.
6. The main loop.

## Calibration overlays

The factory calibration drives every stock mode and is never written. OpenGD77X's own modes can take corrections from
two files in the file store, each tied to one radio by its chip ID:

- **`rfcal.json`** (`rf_cal.c`, made by `tools/rfcal.py` with an RTL-SDR): 4FSK deviation per symbol clock and
  frequency, and the carrier offset, for the link profiles and SV. Absent or invalid: the built-in reference is used.
- **`miccal.json`** (`sv_miccal.c`, made by the radio's own Mic Cal): the SV audio EQ for this radio's mic and
  speaker.

Deleting either file returns to the defaults at once.

## Faults

`fault_log.c` records the last hard fault or watchdog timeout (where it happened, the reset cause) in RAM that
survives the reset that follows; `/api/link` reports it as `sys.fault`. A SILK internal error stops the SV task, so
the watchdog catches it too. `usb_guard.c` watches the USB controller, restarts the USB network when it stalls (the
computer sees a quick re-plug) and keeps register snapshots for `/api/net`.

## Building and testing

One configuration, built by `firmware/Makefile.gnu` for `RADIO=GD77` or `RADIO=DM1801`
([manual/09-building.md](manual/09-building.md)). The PC tests (`make -C firmware/tests check`) run the link's coder,
compressor and protocol over simulated channels, the modem framing and the callsign check;
`firmware/tests/secure_store/run.sh` runs the storage encryption with the real drivers against a chip emulator; `make -C tools/sv` builds
the SV link simulator from the firmware's own SV and SILK sources ([sv-link-simulation.md](sv-link-simulation.md)).
Clean-ups that must not change the firmware are checked byte for byte with `tools/dev/check_identical.sh`.
