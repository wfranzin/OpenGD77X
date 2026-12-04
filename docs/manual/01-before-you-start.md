# 01 Before You Start

## Supported radios

| Radio | Status |
|---|---|
| Radioddity GD-77 (UHF/VHF) | Tested: two units |
| Baofeng DM-1801 | Tested: one unit |
| GD-77S, RD-5R, other OpenGD77 radios | **Not supported.** No images are provided, and these images must not be flashed to them |

SV voice and the network link work on **70 cm only** (UHF). On 2 m the radios' digital modulation is too narrow for
our modes. Analog FM works on both bands as before.

## The licence, in plain words

There are two layers ([LICENSING.md](../../LICENSING.md)):

- **The firmware images** contain OpenGD77's code, so they're under OpenGD77's licence
  ([LICENSE.txt](../../LICENSE.txt)): BSD-style, with a **non-commercial** clause.
  - **You can:** use them, change them and share them, with the notices kept.
  - **You can't:** sell radios with them, sell them, or put them into a commercial product.
- **The parts OpenGD77X wrote** are **MIT** ([LICENSE-MIT.txt](../../LICENSE-MIT.txt)): SV voice, the network link, the
  modem layer, USB networking, the web pages and the tools. Reuse them anywhere, including other radio firmware.
- **The SV air format specification** is **CC BY 4.0**: anyone may build SV-compatible equipment.

## Amateur radio rules

- **You need an amateur licence to transmit** in SV or over the network link. OpenGD77X doesn't stop an unlicensed
  or callsign-less radio from transmitting. That's deliberate: in an emergency the radio must just work. The rules
  are still yours to follow.
- **Set your callsign.**
  - SV voice sends it in every frame.
  - The network link identifies with it: an AX.25 UI frame on AFSK 1200 at the start, every 10 minutes and at the
    end.
  - Until you set it, the radio sends **NOCALL** and the web page shows a reminder.
- **Band plans.** The default frequencies fit both the RAC (Canada) and ARRL (US) band plans:
  - SVW on 445.900 MHz.
  - SVN on 446.900 MHz.
  - FM on 446.000 and 146.520 MHz.
  - The network link on 430.750 MHz. That's Canada's 430.025–431.500 digital segment; in the US use 433.000–435.000.

  The link refuses the 435–438 MHz satellite sub-band, and so does the calibration tool. In Canada, 420–430 MHz is
  not amateur spectrum.
- **Encryption.**
  - SV voice can be encrypted, but only when the radio's country is set to Canada. Canada's rules allow encryption only
    with a published key: register it with RAC first ([05 SV Voice](05-sv-voice.md)).
  - The US doesn't allow encrypted amateur communications, so the radio won't encrypt with any other country set.
  - The network link itself never encrypts. Whatever you send through it (HTTPS, for example) is your
    responsibility under your country's rules.
- **Power.** The defaults are 50 mW for the link and the "L" channels, and 5 W for the "H" channels.

## What flashing does to your radio

**Erased** (at the first start after every flash):

- **Your channels, zones and contacts.** They're replaced by a "Demo Zone". Save your codeplug with your
  usual CPS **first**.
- **All settings in the radio's EEPROM.** The EEPROM is overwritten with zeros and read back, like a sanitize. The
  only things kept are the radio's model and device info, and the DTMF timing.
- **The radio's external flash,** apart from the protected areas listed under "never touched" below.
- **Any DMR leftovers,** including the DMR ID database.

**Encrypted from then on:** every first start makes a new random AES-256 storage key. Everything OpenGD77X saves on
the radio's memory chips is encrypted with it; only the calibration, the device info and the start-up PIN setting
stay readable to other firmware. Going back to another firmware therefore means writing your saved codeplug again
([10-going-back.md](10-going-back.md)).

**Never touched:**

- **The factory calibration** in the external flash. No part of OpenGD77X writes it.
- **The bootloader.** The loader rewrites only the application area. If something goes wrong, the radio can always
  return to DFU (firmware-update) mode and be flashed again.
- **The radio's own calibration files**, if you made them: `rfcal.json` (RF calibration) and `miccal.json` (mic
  self-test). They're kept across a reflash and a **Factory Reset**. **Secure Erase** deletes them on purpose.

## Getting back

You can always flash stock firmware or OpenGD77 again; see [10-going-back.md](10-going-back.md). You'll need your
saved codeplug.

## The risks, honestly

- **It's experimental.** It has been used daily on three radios for a short time. Expect rough edges, and read
  [RELEASE-NOTES.md](../../RELEASE-NOTES.md#known-issues).
- **Interrupting the flash:** pulling the cable or switching off during a flash leaves the radio without firmware.
  It isn't bricked: put it back in DFU mode and flash again.
- **Interrupting the first start:** switching off during the set-up screens ("Initializing Flash", "Initializing
  EEPROM", "Loading Defaults", "Restarting Radio"; about 10 seconds) just makes setup run again at the next start.
- **Opening the radio isn't needed** for anything here. Nothing in this package asks you to.
