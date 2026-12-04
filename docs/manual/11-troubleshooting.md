# 11 Troubleshooting

Problems we hit while building this, and what fixed them.

## Flashing

| Symptom | Cause, fix |
|---|---|
| `found 2 radios in DFU mode` / the loader times out | Two radios in DFU mode, or a radio still in its post-flash state. Unplug everything but one radio, then switch it off and back into DFU mode |
| `the loader did not take the FM-only path` | The loader found a remembered official firmware. Use `tools/flash.sh`, which hides it; on Windows, see [03-flashing.md](03-flashing.md) |
| Permission denied (USB) | Run with `sudo`, or install `tools/linux/99-opengd77x.rules` |
| Blank screen after flashing | Still in DFU mode: switch the radio off and on normally |

## The USB network and web page

| Symptom | Cause, fix |
|---|---|
| The page doesn't open by itself | Open http://192.168.77.1 (Captive Portal mode) or the address on the radio's **Network Started** status page (Ethernet Bridge mode). The pop-up needs the browser to try a web page: some systems wait until you open one |
| Still nothing | The computer must get its address from the radio (DHCP, the usual setting). If you gave the radio's network adapter a fixed address in an earlier version, set it back to automatic (Linux: delete the old `tools/linux/radio-network-profile.sh` profile, `sudo nmcli connection delete "OpenGD77X radio"`) |
| The computer lost its internet while the radio is plugged in | Captive Portal mode: the radio is the computer's gateway, with no internet behind it. Switch to Ethernet Bridge, or unplug when done |
| Two radios plugged in, the wrong one answers | In Captive Portal mode both are 192.168.77.1. Use one at a time, or switch them to Ethernet Bridge (each has its own address) |
| The far radio's page refuses a change | Over the air the pages are read-only. Change it from the computer on its own cable |
| The page stops responding after the radio restarted | Rare: the USB network can come back stuck. Unplug and replug the cable |
| `rfcal.py`: "the link is not running on this radio" | Set **Network Mode** to Ethernet Bridge and **Wireless Mode** to anything but Off; the tool uses the link's modem |

## SV voice

| Symptom | Cause, fix |
|---|---|
| "SV: 70 cm only" / "SV: TX freq not allowed" | SV runs only on 70 cm: both frequencies of a split inside the country's band (Canada 430–450 MHz) |
| PTT gives a busy tone | Someone else is transmitting SV on the channel |
| You hear nothing from a station you see on screen | The access code (colour code) differs, or it's encrypted with a key you don't have |
| No SV at all while USB is plugged in | The link has the radio. Set **Wireless Mode** to **Off** to use SV with USB plugged in |

## Calibration

| Symptom | Cause, fix |
|---|---|
| Mic Cal says "Clipping" or "Compressed" | Volume too high: set the knob to half |
| Mic Cal says "Too Quiet" | Volume too low, or the speaker or mic is covered |
| Mic Cal shows "Channel Busy / Waiting" | Something is transmitting on the channel; it starts by itself when the channel is quiet |
| Mic Cal says "Interrupted" | USB came up or you left the SV channel during the test |
| `rfcal.py`: "SDR clipping" | Lower `--gain` (12.5, 9, 7.7) or move the dongle away from the radio |
| `rfcal.py quick`: "no timed SDR clock yet" | Run `rfcal.py carrier` once first |
| The carrier figure moves between runs | The radio's crystal warms up: run after a few minutes on. Our SDR also has an ~82 Hz step near 444.5 MHz; see [07-rf-calibration.md](07-rf-calibration.md) |

## Getting more information

- **On the radio:** **Menu**, then **Radio Settings**, then **SV Settings** shows the state of both calibrations. With USB plugged in,
  the status pages show the network and modem.
- **On the web page:** **Data Status**, then **Diagnostics** (collapsed by default). For the raw numbers:
  `http://<radio>/api/diag` has the SV voice counters, and `http://<radio>/api/link` the link's state and,
  under `sys.fault`, the last crash record, if there was one.
