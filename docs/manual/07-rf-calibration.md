# 07 RF Calibration

## Why the radios need it

The GD-77 and DM-1801 were calibrated at the factory for **DMR**: 4800 baud 4FSK with a ±1944 Hz outer deviation.
OpenGD77X runs the same HR-C6000 modem chip in modes it was never calibrated for: 8000 and **9600 baud (double
rate)**, with deviation scaled to match. The factory table is a per-frequency staircase tuned for DMR, and it doesn't
carry over exactly.

Out of the box, our three radios were off by these amounts:

| Radio | Deviation before | After RF calibration | Carrier before (at 440 MHz) |
|---|---|---|---|
| DM-1801 | 8–12 % low | worst 0.6 % | about 250 Hz low |
| GD-77 A | −1 to +4 %, rising with frequency | worst 0.9 % | about 120 Hz low |
| GD-77 B | +2 to +6.5 % | worst 0.7 % | about 240 Hz low |

Wrong deviation costs sensitivity, because the receiver's decision levels are in the wrong place. Too much
deviation also widens the signal. The radios also differ from each other, which is why each radio gets its own
calibration rather than a fixed per-model correction.

The calibration is a small file on the radio, `rfcal.json`, used **only by OpenGD77X's own modes** (SV and the
link). Analog FM and the factory calibration are never changed. Delete the file and the radio goes back to the
built-in values. The web page's **Calibration** section draws the factory table and your calibration as a chart.

## What you need

- **An RTL-SDR dongle with an R820T tuner and a TCXO.** We used an RTL-SDR Blog v2 (1 ppm TCXO). The tool's exact
  tuning assumes the R820T. The Blog v4 uses an R828D tuner and is untested.
- **A Linux computer:**
  - `rtl-sdr` (provides `rtl_tcp` and `rtl_test`), `python3-numpy`;
  - the radio's USB network set up ([04-first-use.md](04-first-use.md));
  - the clock synced by NTP (`chronyc tracking` or `timedatectl`), for the carrier measurement.
- **The radio on USB in Ethernet Bridge mode, with the link enabled** (Network Mode Ethernet Bridge, Wireless Mode
  not Off). The tool finds the radio's address on its USB network by itself (or give `--ip`) and also uses its
  serial port.
- **Somewhere to transmit.** The radio sends short bursts at 50 mW on 430–450 MHz, never 435–438 MHz (the satellite
  sub-band). A dummy load on the radio, with the SDR's antenna close by, keeps it off the air. Otherwise the tool
  listens before every burst and sends your callsign as station ID at the start, every 5 minutes and at the end. Set
  your callsign first.

## First time with a new SDR: time its clock (about 15 minutes)

```
python3 tools/rfcal.py carrier --out my-cal-runs --sdr-name "RTL-SDR Blog v2 (1 ppm TCXO)"
```

This times the SDR's own crystal against your computer's NTP-disciplined clock for at least 12 minutes, then
measures the radio's carrier at 8 frequencies. The SDR's clock is saved to `my-cal-runs/sdr-clock.json`. Quick runs
reuse that timing, so you only need this once per SDR, and again if the SDR's temperature environment changes a lot.

**Leave the computer alone during it.** A busy CPU (compiling, for example) upsets the timing.

## Each radio: the 1-minute alignment

```
python3 tools/rfcal.py quick --gain 12.5 --out my-cal-runs --sdr-name "RTL-SDR Blog v2 (1 ppm TCXO)"
```

It runs in four steps:

1. **Deviation:** measured at the four ends of the two band segments (430.025, 434.975, 438.025 and 449.975 MHz) at
   all three symbol rates. That's 12 bursts with the radio's built-in values.
2. **Carrier:** worked out from those bursts, with the SDR's timed clock.
3. **File:** `rfcal.json` is written to the radio.
4. **Check:** 6 more bursts in the middle of each segment, now with the file. The tool prints the worst error.

The radio shows its progress on screen and restarts at the end. The report goes into `--out`.

- Ours took 57 seconds per radio, with a worst error of 0.6–0.9 %.
- If it prints **"SDR clipping"**, lower `--gain` (try 9 or 7.7). A strong radio close to the dongle overloads it.

The longer modes are for when you want more detail:

| Command | What it does | Time |
|---|---|---|
| `survey` | Measures every 1 MHz plus refinement points; writes nothing | 5–10 min |
| `write` | `survey`, then writes the file and checks it | 10–15 min |
| `check` | Measures with the radio's current file | 5–10 min |
| `carrier` | Times the SDR clock and measures the carrier error only | 15+ min |

Without the udev rules in `tools/linux/` and membership of the `dialout` group, run the tool with `sudo`.

## How good the carrier figure is

The deviation figures repeat within about 0.2 %. The carrier is harder:

- **R820T tuning:** the R820T tunes in steps of its own. Off its 28.125 kHz grid, readings were up to ±150 Hz wrong.
  The tool always tunes exactly on the grid.
- **The ~82 Hz step:** our dongle's reading jumps by about 82 Hz when its local oscillator crosses about 444.5 MHz.
  We proved it's the dongle, not the radio, but haven't yet worked out which side is true. The tool's carrier uses
  only readings below the step.
- **The radios drift:** a radio's crystal moved about 45 Hz between a cold and a warmed-up state. Calibrate a radio
  after it has been on for a few minutes.

So treat the carrier as good to about **±50–100 Hz at 440 MHz** (0.1–0.2 ppm). That's far better than the factory,
but not lab grade.

## Afterwards

- Download `rfcal.json` and keep it ([02-backup.md](02-backup.md)). It survives reflashing and Factory Reset, but not Secure Erase, a duress code, or reflashing with Secure Start on.
- **Recheck once a year.** Crystals age.
- On the radio: **Menu**, then **Radio Settings**, then **SV Settings**, shows RF Cal, RF Points and Carrier.
