# SV link simulation and the decisions it made (2026-12-01)

*Names: SV9 and SV6 in this document are the modes now called **SVW** and **SVN** (renamed 2026-12-03; the air format is the same). The tools keep the old names in their options.*

Before on-air testing, the SV formats were chosen and tuned in a link simulator. This records what was simulated, the
results, and every decision taken from them. The air format itself is in `docs/sv-air-format.md`.

## The simulator

`tools/sv/sim/svsim.c` (runs on the PC; `make -C tools/sv` builds it from the firmware's own SV, FEC and SILK
sources, so it codes exactly as the radio does; usage in the comment at the top of the file):

- Transmitter: 4FSK with root-raised-cosine shaping (roll-off 0.2) on the frequency, as DMR and the HR-C6000; outer
  deviation 0.405 x symbol rate (DMR's ratio): 3.9 kHz for 9600 Bd, 1.9 kHz for 4800 Bd.
- Channel: white noise at a given carrier-to-noise ratio; optionally Rayleigh fading (Jakes model) with Doppler 2 Hz
  (walking at 440 MHz), 20 Hz (car, 50 km/h), 40 Hz (highway, 100 km/h).
- Receiver: channel filter (16 kHz wide for 9600 Bd, 10 kHz for 4800 Bd), FM discriminator, matched RRC filter,
  ideal timing, 4-level decisions; a byte is flagged unsure when a symbol is within 0.35 level units of a threshold;
  a frame is lost when more than 3 of its 24 sync symbols are wrong (the correlator misses it).
- Then the radio's own code: Reed-Solomon (`gl_rs.c`), the group layouts, and SILK (`sv_codec.c`) for audio.
- Received power: C/N + noise in the filter bandwidth, with a 7 dB receiver noise figure.

Limits: the HR-C6000's real filters, timing recovery and demodulator are not public, so absolute sensitivities are
estimates. The comparisons between designs on the same model are what the decisions rest on. On-air measurements
will replace the absolute numbers.

## 1. Reed-Solomon decoding strategy (SV9, static channel)

| Strategy | 1 % SILK loss at | Wrong frames played |
|---|---|---|
| Erasures always (unsure bytes as erasures, up to 6) | C/N 12 dB | up to 0.4 % |
| Erasures, then errors-only if that fails | C/N 9.4 dB | up to 0.4 % |
| Reliability-ranked erasures (6, 4, 2, 0 least reliable bytes) | C/N 10 dB | up to 98 % (unusable) |
| Tighter unsure margin (0.2) | C/N 10 dB | up to 8.7 % |
| **Erasures only up to 4, then errors-only (chosen)** | **C/N 9.4 dB** | **0 %** |

**Decision: erasures when at most 4 bytes are flagged (two check symbols stay spare to catch mistakes), otherwise or
on failure errors-only.** About 2.5 dB more sensitive than before, with no wrong frames on a static channel.
In the firmware (`sv_voice.c` rxPoll) and the reference SDR receiver.

## 2. Formats under fading

Received power (dBm) at which SILK frame loss falls to 1 % / 3 % / 10 % (lower is better):

| Layout | Static | Walk (2 Hz) | Car (20 Hz) | Highway (40 Hz) |
|---|---|---|---|---|
| SV9: 9600 Bd, RS + group parity | -115.3 / -116.0 / -116.2 | -97.3 / -102.1 / -108.2 | -102.0 / -104.5 / -108.8 | -103.4 / -104.8 / -108.2 |
| SV9 with codewords interleaved over the group | -115.4 / -116.0 / -116.2 | -93.8 / -101.4 / -106.9 | -97.7 / -102.0 / -105.4 | -99.0 / -102.9 / -106.1 |
| **SV6a: 4800 Bd, RS, 6 x 14-byte SILK (5.6 kbit/s)** | -117.4 / -118.0 / -118.5 | -99.9 / -103.1 / -109.0 | -100.7 / -103.3 / -106.4 | -102.1 / -103.6 / -107.4 |
| SV6c: 4800 Bd, RS(30,26), 6 x 16-byte (6.4 kbit/s) | -116.7 / -117.2 / -118.0 | -99.9 / -103.0 / -108.8 | -97.9 / -100.9 / -104.2 | -99.4 / -102.4 / -104.7 |
| SV6p: 4800 Bd, RS + parity, 6 x 11-byte (4.4 kbit/s) | -118.3 / -119.0 / -119.2 | -103.0 / -106.0 / -111.2 | -104.4 / -107.2 / -110.1 | -107.1 / -108.4 / -111.0 |

Audio quality at each rate, clean channel (log-spectral distance from the original, lower is closer; speech
frames only): SV9 8.8 kbit/s 7.3 dB, SV6c 6.4 kbit/s 7.9 dB, SV6a 5.6 kbit/s 8.2 dB, SV6p 4.4 kbit/s 10.3 dB.
For reference, DMR's AMBE+2 at 2450 bit/s: 15.6 dB.

Decisions:
- **SV9 keeps its layout; no interleaving.** Spreading codewords over the group made fading 2-5 dB worse: a lost frame
  then breaks every codeword instead of one, which group parity rebuilds anyway.
- **SV6 = the SV6a layout.** Audio close to SV9's; 2 dB more sensitive than SV9 on a static channel and when walking;
  about 1.3 dB less in a car. SV6p is the most robust but SILK at 4.4 kbit/s is a clear audio step down: kept in mind
  as a possible future robust mode, not shipped.

## 3. Wrong frames in fading, and the SV9 parity cross-check

In fading, miscorrections still passed at 0.05-0.2 % of frames (about one garbled 20 ms burst every few seconds on a
weak mobile signal). With real speech (valid parity), SV9 at -107 / -104 dBm in car and highway fading:

| | Wrong frames played (33 s of speech) | SILK frames lost |
|---|---|---|
| Without the cross-check | 1 per run | 6.85 % / 2.62 % (car) |
| **With the cross-check** | **0** | 6.90 % / 2.74 % |

**Decision: SV9 checks that a fully received group's payloads XOR to zero; if not, the frames that needed
corrections are treated as missing.** SV6 (no parity) tested an alternative, accepting errors-only decodes with at most
2 corrections: no fewer wrong frames, more loss; rejected. SV6's rare wrong frames occur only above about 7 % loss.

## 4. Modem settings

From the link's measurements on two GD-77s (2026-11-29/30), not the simulator: at 9600 Bd, deviation 55 % with the
receive gain 0x38 gave fewer byte errors and -49.9 dBc adjacent-channel power, against 90 % (SV9's first setting) at
-42.1 dBc. **SV9 now uses 9600 Bd wide, 55 %, gain 0x38 (occupied bandwidth 9.75 kHz); SV6 uses the link's calibrated
4800 Bd narrow profile, 100 % (7.8 kHz).**

## 5. Encoder complexity

SILK complexity 0-5 at both rates (PC time scaled to the radio's measured 1.19 M cycles at complexity 1):

| Complexity | Est. radio time per 20 ms frame | Spectral distance, 8.8 kbit/s |
|---|---|---|
| 0 | 9.4 ms | 6.67 dB |
| **1** | **10.1 ms** | **6.62 dB** |
| 2 | 21.8 ms | 6.61 dB |
| 3 | 23.4 ms | 6.55 dB |
| 4-5 | 29.2 ms | 6.57 dB |

**Decision: stay at complexity 1.** Complexity 2 and up cannot run in real time on the MK22 and measure no better.

## 6. Microphone chain

Speech at -24 / -12 / 0 / +6 dB through SILK, without and with the new chain (pre-gain, DC block, speech-gated AGC
+-12 dB, soft limiter):

| Input | Output speech level, off -> on | Spectral distance (level-free), off -> on |
|---|---|---|
| -24 dB | -56.9 -> -44.8 dBFS | 7.09 -> 6.76 dB |
| -12 dB | -44.0 -> -32.6 dBFS | 6.60 -> 6.67 dB |
| 0 dB | -31.5 -> -29.2 dBFS | 6.62 -> 6.65 dB |
| +6 dB | -25.5 -> -28.4 dBFS | 6.63 -> 6.67 dB |

The spread between quiet and loud talkers falls from 31 dB to 16 dB; quiet talkers sound slightly better; nothing
clips. **Decision: on, in the radio's transmit path.** The "SV mic" setting becomes the chain's digital pre-gain, so
it now works while SV runs (OpenGD77's write to the C6000 is dropped while SV owns the radio).

## 7. Delay

Estimated mouth-to-ear for SV9: a group needs 60 ms of speech, then about 10 ms to encode, about 120 ms in the transmit
queue, 60 ms on the air before the receiver has the whole group, and 120 ms of playback buffer: about 370 ms. The SV6
first version waited for a second group before keying (an extra 120 ms queued for the whole over); fixed: SV6 starts
after its header and first group. Further trimming (the transmit queue's slack, the 120 ms playback buffer inherited
from OpenGD77's DMR path) waits for on-air measurements.

## 8. The spec, checked by an independent receiver

`tools/sv/svrx.py` is an SDR receiver written from `docs/sv-air-format.md` alone (own Reed-Solomon, own demodulator).
Writing it found one gap in the spec (which byte is the highest-degree Reed-Solomon coefficient), now stated, with an
example codeword. Its Reed-Solomon encoder matches the firmware's byte for byte. On simulated transmissions:

- SV9 at C/N 25 dB with a 1.2 kHz frequency offset: 399/399 SILK frames identical to those sent; station, code and end
  frame recovered.
- SV6 at C/N 25 dB, -0.7 kHz offset: 396/396 identical.
- SV9 resampled to 240 kHz 8-bit (RTL-SDR style) and joined 3 s late: identified the station from the slow data, 0.77 %
  frames lost (the partial first group).
- SV9 at C/N 13 dB: decoded with no SILK frames lost.

## Re-running

    make -C tools/sv
    SVSIM_DEC=4 tools/sv/sim/svsim sweep sv9 car 1       # one version 1 curve (CSV on stdout)
    SVSIM_WIN=4 SVSIM_CLIP=8 tools/sv/sim/svsim sweep c9 car 1   # the same for version 2, chosen receiver
    tools/sv/sim/run.sh                                 # every curve of section 4's table, then the table itself
    SVSIM_DEC=4 tools/sv/sim/svsim listen sv9 car 21 speech_8k.wav out.wav   # hear a condition (8 kHz mono WAV)
    tools/sv/sim/svsim iq sv9 static 25 speech_8k.wav capture.cf32 &&
        python3 tools/sv/svrx.py capture.cf32 --fs 76800 --mode sv9          # spec check: version 1 frames

Rerunning gives the same numbers: the noise and fading come from a fixed seed (the last argument of `sweep`). The
speech sample used is from the Open Speech Repository (American English, `osr_us_000_0010_8k.wav`), not included.

A listening set was made the same way (8 s each: original, SV9 and SV6 clean, both at about 3 % and 10 % loss in car
fading); it is not included, because it also held a DMR AMBE+2 sample for comparison.

## 4. Version 2: convolutional code over the group (2026-12-02)

Before release, the frame protection was revisited. The chip gives a soft value for every symbol (6-bit levels,
cleaned by the radio's level fit), but RS(30,24) used only hard bytes and a 1-bit "unsure" flag, and each codeword
lived in one 15 ms frame. Candidates (simulator modes `c*`; `tools/sv/sim/run.sh` reruns them): one convolutional code block per group
(K = 7, rate 1/2, polynomials 171/133, punctured to fit), bits interleaved over the group's frames, CRC per SILK frame,
soft-decision Viterbi.

Received power (dBm) at 1 % SILK frame loss (lower is better):

| Layout | Static | Walk | Car | Highway | Wrong frames played |
|---|---|---|---|---|---|
| SV9 version 1 (RS + parity) | -115.3 | -97.3 | -102.0 | -103.4 | up to 0.2 % |
| SV9 v2, per-frame noise estimate | -115.6 | -98.1 | -100.6 | -100.5 | 0 |
| SV9 v2, local noise estimate (chosen receiver) | -118.0 | -100.0 | -105.2 | -106.1 | 0.07 % |
| SV9 v2 as built (sv_fec.c, tags, int8 soft values) | -117.6 | -100.3 | -104.6 | -105.4 | 0 |
| SV9 v2, 8-frame group (120 ms more delay) | -118.0 | -101.4 | -107.7 | -107.3 | 0 |
| SV9 v2, SILK 7.2 kbit/s | -118.8 | -104.2 | -107.1 | -108.1 | 0 |
| SV6 version 1 (RS, 5.6 kbit/s) | -117.4 | -99.9 | -100.7 | -102.1 | up to 0.4 % |
| SV6 v2 5.6 kbit/s, CRC-8 | -119.2 | -100.2 | -101.9 | -104.4 | 0.9 % |
| **SV6 v2 5.6 kbit/s, CRC-16 (chosen after listening)** | -119.0 | -98.0 | -101.4 | -101.5 | 0 |
| SV6 v2 5.2 kbit/s, CRC-16 | -119.3 | -99.2 | -101.3 | -104.2 | 0.07 % |
| SV6 v2 4.8 kbit/s, CRC-16 | -120.0 | -101.0 | -104.5 | -104.9 | 0 |
| SV6 v2 4.8 kbit/s as built | -119.5 | -100.0 | -103.2 | -105.1 | 0.07 % |

Findings and decisions:
- **The receiver's noise estimate matters most.** With one noise figure per frame, fast fading made v2 *worse* than v1:
  a fade shorter than a frame makes the discriminator click onto wrong levels with full confidence. Estimating the
  noise per symbol over +-4 symbols and limiting each bit's weight gained 4-5 dB in highway fading. Receiver-side
  only; not part of the format.
- **Keeping the soft values of frames whose sync failed** (the chip's record clock still runs: "flywheel") helped
  little here, because sync loss is rare at the levels where groups fail. Left to a later receiver.
- **SV9: 4-frame groups, SILK 8.8 kbit/s.** 2-3 dB better than version 1 everywhere, same audio, same delay. The
  8-frame group would add 1-2.5 dB in fading at the cost of 120 ms delay and 1 KB of RAM.
- **CRC-16 on every SILK frame.** CRC-8 let 0.7-0.9 % wrong frames through.
- **SV6: SILK 5.6 kbit/s, as in version 1.** 4.8 kbit/s was better than version 1 in every simulated condition, but
  on the air (2026-12-02) it sounded robotic, like an LPC synthesiser, at times, while the radios' counters showed no
  lost frames: the codec rate itself. At 5.6 kbit/s (code rate 0.88) SV6 is about as robust as version 1: better
  static (+1.6 dB) and in a car (+0.7), worse walking (-1.9) and highway (-0.6). Audio first.
- **Decoder speed (on air, 2026-12-02):** the first build's Viterbi took up to 64 ms per group with SILK; frames
  queued for it overflowed (6 % dropped, all recovered by the code, but the margin gone). Rewritten in butterfly form
  (one branch metric per butterfly, no 64-bit shifts, incremental positions): bit-identical, 2.9x faster on a PC;
  the receive ring grew from 4 to 6 frames.
- **Frame tags** (extended Hamming (8,4)) replace version 1's per-frame header byte, so a late receiver finds group
  boundaries; about 0.5 % of tags read wrong at -100 dBm in highway fading without sequence context, which the radio
  adds (it prefers the next position when the timing fits).
