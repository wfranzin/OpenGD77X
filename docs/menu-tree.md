# Menu Tree: the Radio's Screens and the Web Pages

How OpenGD77X's screens and pages connect, with a picture of each. The pictures come from the firmware itself, run on
a PC by the radio simulator (`tools/radio-sim/screenshots.sh`, see [tools/README.md](../tools/README.md)). Every
screen, every line of every list, and every web page at desktop and phone size are in
[screenshots/](../screenshots/README.md).

The radio in the pictures is a GD-77 just after its first boot: the Demo Zone, no callsign yet (NOCALL), the boot
screen's placeholder lines (My Radio, MYCALL). Values the simulator cannot know are placeholders: no signal, a 7.8 V
battery, 24.5 °C, and the factory calibration screen's numbers. The simulator does not run the radio chips, so its
channel screen shows the analog mode line (FMW 25 kHz) even on an SV channel. On the real radio the case hides the
outermost pixel columns of the LCD.

## The keys

| Key | On the channel or VFO screen | In a menu or list |
|---|---|---|
| **Green** | Open the main menu | Open the entry; in a settings list: keep the changes and go back to the channel screen |
| **Red** | Switch between the channel screen and the VFO screen (GD-77; the DM-1801 has a VFO/MR key) | Back one level; in a settings list the changes are undone |
| **Up / Down** | Next / previous channel (VFO: frequency step) | Move through the list; it wraps round |
| **Left / Right** | - | Change the selected value |
| **Orange** (top) | Quick menu | - |
| **SK1** (held) | Show the channel's tones and squelch | - |
| **SK2 + Green** | Channel Settings directly | - |
| **SK2 + #** | Contacts quick list | - |
| **#** | Type a channel number | - |
| **PTT** | Transmit | - |

Menus remember where they were: opened again, a list comes back on the entry used last.

## The radio

```
Start-up screen (OpenGD77X / boot line 1 / boot line 2)   (High Security, Secure Start on: dark until * code #)
└── Channel screen  ⇄ Red ⇄  VFO screen
    ├── SK1 held ............ channel details (tones, squelch)
    ├── PTT ................. transmit screen
    ├── Orange .............. Quick Menu (channel: 5 entries; VFO: 10)
    ├── Link running ........ Network status, 4 pages (instead of the channel screen; Green: Menu)
    └── Green ............... Menu
        ├── Channel Zones            the zones; Green picks one
        ├── Channel Settings         15 lines (SV channel) / 16 (FM): the channel (or VFO) in use
        ├── Stations Heard           the last SV stations
        ├── Signal Meter
        ├── DTMF Contacts            the DTMF contact list
        ├── Network Startup          start / stop the link with no computer (Green)
        ├── Radio Settings
        │   ├── My Callsign          the callsign editor
        │   ├── General Setup        11 lines: keys, lock, calibration offsets, power saving
        │   ├── Scan & Transmit      10 lines: power, band limits, scan, squelch, PTT latch
        │   ├── Display & Lights     13 lines: backlight, contrast, screen, LEDs, time zone
        │   ├── Audio & Tones        9 lines: mic gains, VOX, prompts, beeps, courtesy tone
        │   ├── SV Settings          12 lines: SV EQ, mic calibration, RF calibration state
        │   ├── Network Settings     12 lines: Network Mode, the radio link, addresses
        │   ├── High Security        4 lines: Secure Start, unlock and duress codes, storage encryption
        │   ├── Memory & Reset       15 lines: memory use, erase, Factory Reset, Secure Erase
        │   └── Calibration          OpenGD77's power calibration (saved only with SK2 + Green)
        ├── Battery & Temp           5 pages: battery, time, date, temperature, battery history
        └── About OpenGD77X          build, then the credits
```

### Start-up and the two main screens

At power-on the radio shows OpenGD77X and the two boot lines (Radio Settings on the web: Boot Screen) briefly, then
the channel screen. Red switches to the VFO screen (a frequency typed or tuned directly) and back.

| Start-up | Channel screen | VFO screen |
|---|---|---|
| ![Start-up screen](../screenshots/radio/start-up.png) | ![Channel screen](../screenshots/radio/channel-screen.png) | ![VFO screen](../screenshots/radio/vfo-screen.png) |

The channel screen: the top line holds the mode (FMW = FM 25 kHz, FMN = FM 12.5 kHz, SVW = SV 25 kHz, SVN = SV
12.5 kHz), the power and the battery; the large line the mode in full (or, receiving SV, the caller); then the
channel's name and the zone with the channel number. The VFO screen shows the receive and transmit frequencies; `>`
marks the one the keypad edits.

With High Security's **Secure Start** on, the radio starts dark instead (no screen, light, sound or USB) until
`*`, the 8-digit unlock code and `#` are keyed; see [encryption-design.md](encryption-design.md).

| SK1 held (channel) | SK1 held (VFO) | PTT held |
|---|---|---|
| ![Channel details](../screenshots/radio/channel-details-sk1.png) | ![VFO details](../screenshots/radio/vfo-details-sk1.png) | ![Transmitting](../screenshots/radio/transmit.png) |

Transmitting, the screen counts the seconds and shows the channel.

### Quick menu (Orange)

| Channel | VFO |
|---|---|
| ![Channel quick menu](../screenshots/radio/channel-quick-menu.png) | ![VFO quick menu](../screenshots/radio/vfo-quick-menu.png) |

- Channel: Mute, Channel --> VFO, VFO --> Channel, Filter (CTCSS/DCS), Talkaround.
- VFO: Mute, VFO A / B, Tx <--> Rx, Rx --> Tx, Tx --> Rx, Filter, VFO --> New Chan, Tone Scan, Dual Watch, Freq Bind.

### The main menu (Green)

What is used while operating comes first; everything set once is under **Radio Settings**.

| | | |
|---|---|---|
| ![Menu](../screenshots/radio/menu.png) | ![Menu, further down](../screenshots/radio/menu-05.png) | ![Menu, the end](../screenshots/radio/menu-08.png) |

#### Channel Zones, Channel Settings

| Channel Zones | Channel Settings |
|---|---|
| ![Channel Zones](../screenshots/radio/channel-zones.png) | ![Channel Settings](../screenshots/radio/channel-settings.png) |

Channel Settings edits the channel in use (on the VFO screen: the VFO): name, mode, RX, TX, then on an SV channel SV
Code and SV Key (SV Key only while Encryption Features are on), on an FM channel the RX and TX tones (CSS) and
squelch; then power, time-out, VOX, step, RX only, beep, eco, zone and all-channel scan skips. Green keeps the
changes, Red undoes them.

#### Stations Heard, Signal Meter, DTMF Contacts

| Stations Heard | Signal Meter | DTMF Contacts |
|---|---|---|
| ![Stations Heard](../screenshots/radio/stations-heard.png) | ![Signal Meter](../screenshots/radio/signal-meter.png) | ![DTMF Contacts](../screenshots/radio/dtmf-contacts.png) |

Both lists are empty on a new radio.

#### Network Startup

![Network Startup](../screenshots/radio/network-startup.png)

**Network Startup** puts the radio on the air as a network radio with no computer plugged in (for a demonstration,
or the far end of a link): Green starts, switching the radio to Ethernet Bridge mode, and Green stops. It shows the
radio's bridge address, where its pages open from the far end. While the link runs, the channel screen shows the
network status pages; Green there opens the menu.

#### Radio Settings

| Radio Settings | My Callsign | General Setup |
|---|---|---|
| ![Radio Settings](../screenshots/radio/radio-settings.png) | ![My Callsign](../screenshots/radio/radio-settings-my-callsign.png) | ![General Setup](../screenshots/radio/radio-settings-general-setup.png) |

| Scan & Transmit | Display & Lights | Audio & Tones |
|---|---|---|
| ![Scan & Transmit](../screenshots/radio/radio-settings-scan-transmit.png) | ![Display & Lights](../screenshots/radio/radio-settings-display-lights.png) | ![Audio & Tones](../screenshots/radio/radio-settings-audio-tones.png) |

| SV Settings | Network Settings | High Security |
|---|---|---|
| ![SV Settings](../screenshots/radio/radio-settings-sv-settings.png) | ![Network Settings](../screenshots/radio/radio-settings-network-settings.png) | ![High Security](../screenshots/radio/radio-settings-high-security.png) |

| Memory & Reset | Calibration | |
|---|---|---|
| ![Memory & Reset](../screenshots/radio/radio-settings-memory-reset.png) | ![Calibration](../screenshots/radio/radio-settings-calibration.png) | |

- **My Callsign:** type with the keypad, Green saves, Red leaves. Without a callsign the radio identifies as NOCALL;
  it warns but never refuses to transmit.
- **General Setup:** Auto Lock, Key Long, Key Rpt, Ch Read-Only, Batt Cal, Temp Cal, APO, APO with RF, Eco Level,
  Suspend, Safe Pwr-On.
- **Scan & Transmit:** TX Inhibit, PTT Latch, User Power, Band Limits, UHF and VHF Squelch, Scan Mode, Scan Delay,
  Scan Dwell, Scan On Boot.
- **Display & Lights:** Brightness, Nite Bright, Min Bright, Contrast, Mode, Timeout, Screen, Auto Night, Battery,
  Info, LEDs, Timezone, UTC.
- **Audio & Tones:** FM Mic, SV Mic, VOX Level, VOX Tail, Prompt, Beep Vol, RX Beep, CT (courtesy tone), Timeout Beep.
- **SV Settings:** SV EQ, Mic Cal (the stored mic calibration), Mic Low, Mic High, Mic Test, Rx EQ, Tx EQ, Mic Clips,
  RF Cal (built-in or the radio's rfcal.json), RF Points, Carrier, Erase Mic Cal. See
  [manual 07](manual/07-rf-calibration.md) and [manual 08](manual/08-mic-calibration.md).
- **Network Settings:** Network (Captive Portal or Ethernet Bridge), Mode (Ad-Hoc, Access Point, Station, Off),
  Country, Freq (Fixed or from the channel), MHz, Max Rate, Power, LBT (listen before talk), the Portal and Bridge
  addresses (the title names the one selected), Mask, Link (Up / Off). The same settings are on the web pages
  **Network Settings** and **Wireless Link**; see [manual 04](manual/04-first-use.md) and
  [manual 06](manual/06-network-link.md).
- **High Security:** Secure Start (On / Off), Unlock Code (8 digits, keyed twice), Duress Code (keyed at start-up
  instead of the unlock code, it wipes the radio in the dark; Left / Right clears it), Storage (AES-256 or Plain,
  information only). See [encryption-design.md](encryption-design.md).
- **Memory & Reset:** what the SPI flash holds (Total and File Used / Free, Max File, Files, Link Cfg, Channels, Boot
  Pic, Key Store, Calibration), then the actions: **Erase Files**, **Erase Network** (link settings, logins, SV
  keys), **Factory Reset** (restarts into the first boot: everything erased, a new storage key, the defaults; the
  calibration files are kept), **Secure Erase** (the total wipe: everything but the factory calibration, the storage
  key and calibration files included). Each asks Yes / No first. See [manual 02](manual/02-backup.md) before using
  them.
- **Calibration:** OpenGD77's transmit power calibration, four pages (Freq, Power Level, Adjust). Changes are only
  written with SK2 + Green, and only to the working copy: the factory copy is never touched. The picture's values are
  the simulator's placeholder (255); a radio shows its own.

#### Battery & Temp, About

| Battery & Temp | (Down: Time, Date, Temperature, history) | About OpenGD77X | Credits |
|---|---|---|---|
| ![Battery](../screenshots/radio/battery-temp.png) | ![Temperature](../screenshots/radio/battery-temp-04.png) | ![About](../screenshots/radio/about-opengd77x.png) | ![Credits](../screenshots/radio/about-opengd77x-02.png) |

### Network status (the link running)

While the link runs (Ethernet Bridge mode with a computer plugged in, or Network Startup from the menu), the channel
screen gives way to its status. Up / Down / Left / Right change the page; Green opens the menu. (The simulator runs
the link with sample traffic for these.)

| Network Started | USB Traffic | RF Traffic | RF Modem Diag |
|---|---|---|---|
| ![Network status 1](../screenshots/radio/network-status-1.png) | ![Network status 2](../screenshots/radio/network-status-2.png) | ![Network status 3](../screenshots/radio/network-status-3.png) | ![Network status 4](../screenshots/radio/network-status-4.png) |

## The web interface

Plugged into USB, the radio is a network adapter and gives the computer its address; its pages are at
http://192.168.77.1 in Captive Portal mode (a new radio: they open by itself) and at the radio's bridge address in
Ethernet Bridge mode (see [manual 04](manual/04-first-use.md)). `/` opens **Data Status**. Every page has the same side menu; on a phone it
folds behind the Menu button. User apps (files named `apps/<name>.html` in File Storage) appear in the menu too.

```
http://<radio>/         ->  /radio#status
Radio
├── Voice Channel ......... /voice          the channel in use, signal, battery, station
├── Voice Channels ........ /cps#channels   the channel list; a row opens the channel editor
├── Voice Zones ........... /cps#zones
├── DTMF Contacts ......... /cps#dtmf
├── Radio Settings ........ /cps#radio      boot screen text and picture, the VFOs
└── Voice Encryption ...... /radio#keys     SV keys (AES-256), 8 slots
Network
├── Data Status ........... /radio#status   the link, both ends, traffic, modem, USB, radio system
├── Wireless Link ......... /radio#wireless mode, frequency, rate, power; band plan, MCS table
└── Network Settings ...... /radio#network  Network Mode, the radio's two addresses
System
├── Device Settings ....... /radio#system   device, callsign, Encryption Features, station ID, logins, maintenance
├── Backup Restore ........ /backup         the whole radio to a file and back
├── File Storage .......... /files          the file store (rfcal.json, miccal.json, apps)
├── Calibration ........... /radio#rfcal    RF calibration (state, deviation chart), SV EQ, mic and speaker self-test
└── About ................. /about          version, credits, licences
```

The CPS pages (`/cps`) read the whole codeplug from the radio when they open, keep changes in the page until **Save
to Radio**, and take effect after the radio restarts. The `/radio` pages save each card with its own button.

### First use

A new radio has no callsign and the default logins (user/user, admin/admin). Until both are set, every page opens
with a reminder; the callsign can be saved right there.

![First use](../screenshots/web/desktop/first-use.png)

### The pages

| Page | Desktop | Phone |
|---|---|---|
| Voice Channel | ![Voice Channel](../screenshots/web/desktop/voice-channel.png) | [phone](../screenshots/web/mobile/voice-channel.png) |
| Voice Channels | ![Voice Channels](../screenshots/web/desktop/voice-channels.png) | [phone](../screenshots/web/mobile/voice-channels.png) |
| A channel opened | ![Channel editor](../screenshots/web/desktop/voice-channel-editor.png) | [phone](../screenshots/web/mobile/voice-channel-editor.png) |
| Voice Zones | ![Voice Zones](../screenshots/web/desktop/voice-zones.png) | [phone](../screenshots/web/mobile/voice-zones.png) |
| DTMF Contacts | ![DTMF Contacts](../screenshots/web/desktop/dtmf-contacts.png) | [phone](../screenshots/web/mobile/dtmf-contacts.png) |
| Radio Settings | ![Radio Settings](../screenshots/web/desktop/radio-settings.png) | [phone](../screenshots/web/mobile/radio-settings.png) |
| Voice Encryption | ![Voice Encryption](../screenshots/web/desktop/voice-encryption.png) | [phone](../screenshots/web/mobile/voice-encryption.png) |
| Data Status | ![Data Status](../screenshots/web/desktop/data-status.png) | [phone](../screenshots/web/mobile/data-status.png) |
| Wireless Link | ![Wireless Link](../screenshots/web/desktop/wireless-link.png) | [phone](../screenshots/web/mobile/wireless-link.png) |
| Network Settings | ![Network Settings](../screenshots/web/desktop/network-settings.png) | [phone](../screenshots/web/mobile/network-settings.png) |
| Device Settings | ![Device Settings](../screenshots/web/desktop/device-settings.png) | [phone](../screenshots/web/mobile/device-settings.png) |
| Backup Restore | ![Backup Restore](../screenshots/web/desktop/backup-restore.png) | [phone](../screenshots/web/mobile/backup-restore.png) |
| File Storage | ![File Storage](../screenshots/web/desktop/file-storage.png) | [phone](../screenshots/web/mobile/file-storage.png) |
| Calibration | ![Calibration](../screenshots/web/desktop/calibration.png) | [phone](../screenshots/web/mobile/calibration.png) |
| About | ![About](../screenshots/web/desktop/about.png) | [phone](../screenshots/web/mobile/about.png) |

On a phone the side menu opens over the page:

<img src="../screenshots/web/mobile/menu-open.png" alt="The side menu on a phone" width="300">

The web pictures show a radio just plugged in, with no second radio on the air: the link is searching. Apart from the
first-use picture its passwords have been changed; no callsign is set, so the callsign reminder stays at the top.
