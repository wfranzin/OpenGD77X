# Licensing and Credits

OpenGD77X has two licence layers, plus the third-party code it builds on.

## 1. The firmware as a whole: OpenGD77's licence

The radio firmware is built on OpenGD77, and most of its code is OpenGD77's. That code keeps the licence it was
distributed under: [LICENSE.txt](LICENSE.txt), BSD-style with a **non-commercial** clause. Every firmware image
contains that code, so **the firmware images are non-commercial**: free to use, change and share, but not to sell or
put in a commercial product.

OpenGD77 files that OpenGD77X modified stay under OpenGD77's licence, changes included.

## 2. New work by the OpenGD77X project: MIT

Files created by this project are under the **MIT licence** ([LICENSE-MIT.txt](LICENSE-MIT.txt)). Each source file
says so with `SPDX-License-Identifier: MIT`. This covers:

| Path | What |
|---|---|
| `firmware/source/glink`, `firmware/include/glink` | The network link |
| `firmware/source/sv`, `firmware/include/sv` | SV digital voice |
| `firmware/source/lab`, `firmware/include/lab` | The HR-C6000 modem layer |
| `firmware/source/hamnet` | USB networking, web server, file store, first boot, RF calibration |
| `firmware/source/usb/usb_device_cdc_ncm.*`, `usb_guard.*` | The USB network device class |
| New screens in `firmware/source/user_interface` | `menuSvCal`, `menuSvHeard`, `menuNetwork`, `menuStorage`, `menuCallsign`, `uiNetStatus`, `uiLab` |
| `firmware/source/functions/fault_log.*`, `fw_version.*`, `firmware/source/dmr_codec/codec_none.c` | Small new modules |
| `firmware/Makefile.gnu`, `firmware/tests/` | The build and the PC tests |
| `web/` | The web pages and their tests |
| `tools/`, except `tools/loader/` | The PC tools, the SV simulator, the developer tools |
| `docs/` written by this project | All of them, except `docs/OpenGD77-README.md` (OpenGD77's) and `docs/sv-air-format.md` (see below) |

The MIT licence lets these parts be reused on their own: SV voice or the link in another radio firmware, a hotspot,
a repeater or a PC program, GPL projects included. Used inside the radio firmware, they're part of the
non-commercial whole described in section 1.

## 3. The air format specifications: CC BY 4.0

[docs/sv-air-format.md](docs/sv-air-format.md) (SV voice) and [docs/glink-air-format.md](docs/glink-air-format.md)
(the GLINK data link) are under Creative Commons Attribution 4.0. Anyone may implement SVW, SVN and GLINK, in any
equipment, commercial or not, with credit to the specification.

## Third-party code (unchanged licences)

| Component | Path | Licence |
|---|---|---|
| **OpenGD77**: Roger VK3KYY, Daniel F1RMB, Kai DG4KLU, Colin G4EML, Alex DL4LEX, Jason VK7ZJA (SK) and others | `firmware/` (most of it): hardware layer, FM radio, menus, codeplug | OpenGD77 licence ([LICENSE.txt](LICENSE.txt)) |
| **OpenGD77 firmware loader**: Roger Clark VK3KYY, Daniel Caujolle-Bert F1RMB | `tools/loader/`, unchanged | BSD-3-Clause (in the file's header) |
| **NXP MCUXpresso SDK**, CMSIS, and USB descriptors derived from NXP's (`usb_device_descriptor_hamnet.*`) | `firmware/drivers`, `device`, `CMSIS`, `usb`, `source/usb` | BSD-3-Clause (NXP / Freescale) |
| **FreeRTOS** kernel | `firmware/amazon-freertos` | MIT |
| **lwIP** TCP/IP stack | `firmware/third_party/lwip` | BSD-3-Clause |
| **SILK** speech codec, from Xiph.Org's Opus | `firmware/third_party/opus-silk` | BSD-3-Clause (its COPYING and AUTHORS), plus the Opus project's royalty-free patent licences |
| **RadioFoundry**: HR-C6000 register sequences and the FM-copy technique, credited in the modem layer | used in `firmware/source/lab` | MIT |

## Not included

- **No AMBE / DMR vocoder code or data**, in the source or the images. OpenGD77X doesn't do DMR.
- **No MCUXpresso compiler.** It's NXP's to distribute: see [docs/manual/09-building.md](docs/manual/09-building.md).

## USB identity

The radio keeps OpenGD77's USB product strings, so existing drivers and tools still recognise it. In this
experimental release, its USB network device uses the pid.codes **test** ID 1209:0001. That's fine for
experimenting. A wider release needs an ID of its own.
