# Results

*Names: SV9 and SV6 in this document are the modes now called **SVW** and **SVN** (renamed 2026-12-03; the air format is the same). The tools keep the old names in their options.*

These are measurements from the three radios OpenGD77X was developed on, so you know what to expect and can check
your own. The raw data is in [raw/](raw/), with the radios' chip IDs removed.

| Name here | Radio |
|---|---|
| GD-77 A | Radioddity GD-77, unit 1 |
| GD-77 B | Radioddity GD-77, unit 2 |
| DM-1801 | Baofeng DM-1801 |

## Test set-up

- **SDR:** RTL-SDR Blog v2 (R820T, 1 ppm TCXO) through `rtl_tcp` at 1.024 MS/s, on a Linux PC with an
  NTP-disciplined clock.
- **Radios:** 50 mW link power, bursts of about 0.6 s.
- **Tool:** `tools/rfcal.py quick` on 2026-12-02, about 57 s per radio.
- **Deviation:** the outer 4FSK symbol deviation, measured after an RRC (α 0.2) matched filter, symbol-timed, from
  the 4-level clusters.
- **Target:** DMR's ±1944 Hz × (baud ÷ 4800) × the profile's deviation %. That gives 1944 Hz at 4800 baud, 3240 Hz
  at 8000 baud and 2138 Hz at 9600 baud.

## Deviation before calibration (the factory DMR table, measured in our modes)

Outer deviation in Hz. Each cell is error vs target / occupied bandwidth (99 %).

**4800 baud** (target 1944 Hz)

| MHz | GD-77 A | GD-77 B | DM-1801 |
|---|---|---|---|
| 430.025 | 1929 (−0.8 %) / 7.9 kHz | 1977 (+1.7 %) / 8.0 kHz | 1712 (−11.9 %) / 7.1 kHz |
| 434.975 | 1951 (+0.4 %) / 8.0 kHz | 2000 (+2.9 %) / 8.1 kHz | 1731 (−11.0 %) / 7.2 kHz |
| 438.025 | 1966 (+1.1 %) / 8.0 kHz | 2015 (+3.7 %) / 8.1 kHz | 1744 (−10.3 %) / 7.2 kHz |
| 449.975 | 2020 (+3.9 %) / 8.1 kHz | 2070 (+6.5 %) / 8.2 kHz | 1792 (−7.8 %) / 7.4 kHz |

**8000 baud** (target 3240 Hz)

| MHz | GD-77 A | GD-77 B | DM-1801 |
|---|---|---|---|
| 430.025 | 3213 (−0.8 %) | 3282 (+1.3 %) | 2827 (−12.7 %) |
| 449.975 | 3352 (+3.5 %) | 3451 (+6.5 %) | 2970 (−8.3 %) |

**9600 baud** (target 2138 Hz)

| MHz | GD-77 A | GD-77 B | DM-1801 |
|---|---|---|---|
| 430.025 | 2110 (−1.3 %) | 2162 (+1.1 %) | 1858 (−13.1 %) |
| 449.975 | 2208 (+3.3 %) | 2263 (+5.8 %) | 1946 (−9.0 %) |

What the tables show:

- **The radios differ.** Deviation rises 4–5 % from 430 to 450 MHz on every radio. The two GD-77s sit about 2.5 %
  apart. The DM-1801 is about 12 % below the GD-77s.
- **Per-unit calibration is needed.** A per-model correction would leave GD-77 B 2–3 % off, and get the DM-1801
  wrong by its own amount.

## After calibration

The tool checks with 6 bursts in the middle of each segment (432.500 and 444.000 MHz), where straight-line
interpolation errs most.

| | GD-77 A | GD-77 B | DM-1801 |
|---|---|---|---|
| Worst deviation error | 0.9 % | 0.7 % | 0.6 % |
| Occupied bandwidth (4800 / 8000 / 9600 baud) | 7.9 / 12.9–13.0 / 9.8–10.0 kHz | 7.9 / 12.9–13.0 / 9.9 kHz | 7.9–8.0 / 13.0 / 9.9–10.0 kHz |
| Carrier correction | −270 ppb (−119 Hz at 440 MHz) | −548 ppb (−241 Hz) | −567 ppb (−249 Hz) |

The DM-1801's occupied bandwidth was 1 kHz narrower than the GD-77s' before calibration. After calibration the three
radios match.

## Adjacent-channel power

These are the worst of the upper and lower 25 kHz neighbours, from the same bursts. Our SDR set-up limits them, so
treat them as comparisons between the radios rather than absolute values.

| | GD-77 A | GD-77 B | DM-1801 |
|---|---|---|---|
| 430–438 MHz | −47.7 to −54.1 dBc | −48.0 to −52.9 dBc | −37.3 to −38.3 dBc |
| 449.975 MHz | −42.1 to −47.2 dBc (SDR clipped) | −47.6 to −52.2 dBc | −30.8 to −31.1 dBc |

The DM-1801 measures 10–15 dB worse than the GD-77s in the same set-up. That may be the radio (transmitter noise)
or our measurement (the DM-1801 was measured at a higher SDR gain). It's an **open question**, and worth checking
with better equipment before using the DM-1801 at high power next to other stations.

## Carrier: how far to trust it

- **Measurement noise:** the four carrier readings in one run agree within about 2 Hz.
- **Radio drift:** the DM-1801's carrier moved about 45 Hz between two runs an hour apart (−670 vs −567 ppb).
  That's the radio warming up.
- **SDR step:** our dongle's readings step by about 82 Hz when its local oscillator crosses about 444.5 MHz. We
  proved the step belongs to the dongle, but not which side is right. The quick mode uses the lower side.
- **Overall:** about ±50–100 Hz at 440 MHz.

## Mic and speaker self-test

The self-test measures each radio's speaker and mic together. The values are dB relative to the middle of the band
(1–2.3 kHz).

| Hz | GD-77 A | GD-77 B | DM-1801 |
|---|---|---|---|
| 200 | −33.9 | −35.3 | −41.3 |
| 252 | −26.1 | −27.8 | −32.5 |
| 317 | −18.9 | −20.1 | −23.9 |
| 400 | −12.4 | −12.6 | −14.9 |
| 504 | −7.7 | −7.7 | −5.5 |
| 635 | −3.9 | −3.5 | +0.4 |
| 800 | −3.5 | −0.4 | +1.5 |
| 1008 | +0.2 | −1.4 | −0.5 |
| 1270 | −4.7 | −0.8 | +0.4 |
| 1600 | −2.2 | 0.0 | −1.1 |
| 2016 | +0.6 | +0.9 | 0.0 |
| 2540 | +4.5 | +4.0 | +1.6 |
| 3200 | +8.7 | +11.2 | +6.3 |

GD-77 A's column is its first run; its second run is in `raw/`.

- **Bass:** the small speakers give almost nothing below 300 Hz. That's why SV voice high-passes at 250 Hz on
  transmit and 300 Hz on receive.
- **Treble:** every radio peaks at the top: +6 to +11 dB at 3.2 kHz. SV receive cuts half of each radio's own peak
  (−2.7 to −5.5 dB).
- **Mic level:**
  - GD-77: the mic reaches digital full scale.
  - DM-1801: the mic levels off about 6.5 dB below full scale, whatever the volume.
- **Repeatability:**
  - DM-1801: ±0.6 dB at half volume over three runs.
  - GD-77 A: 1.8 dB average and 4.5 dB worst between two runs. The level search picks a level that's a little too
    hot on GD-77s; we'll fix that.
- **Unit-to-unit:** the two GD-77s agree to 1.3 dB on average between 400 Hz and 3.2 kHz. GD-77 A's dip near
  1.3 kHz is its own.

## Network link

Two GD-77s at 50 mW on the bench, 430.750 MHz, at the highest rate (9600 baud). These are earlier development
measurements, from 2026-11-30 and 2026-12-01.

| Traffic | Throughput |
|---|---|
| HTML page, 22–68 KB | 28–39 kbit/s |
| CSS | about 49 kbit/s |
| Random (incompressible) data | 7.4–8.5 kbit/s |
| Ping round trip | about 0.7 s |
| Soak test | 30 of 30 real-content transfers both ways, no errors or freezes |

## SV voice

- **SV9:** two GD-77s, push-to-talk, using the radios' own mic and speaker: clean, natural speech.
- **SV6:** at 4.8 kbit/s it sounded robotic, so the release uses 5.6 kbit/s.
- **Simulation:** the error-correction design was chosen in a link simulator before going on air. Version 2 of the
  air format gained 2–3 dB over version 1 in every simulated condition (`docs/sv-link-simulation.md` in the source).
