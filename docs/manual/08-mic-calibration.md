# 08 Mic Calibration (the self-test)

Every radio's speaker and mic sound a little different: different parts, different cases, different assembly. The
self-test measures **this** radio with nothing but the radio itself: it plays a tone sweep on its own speaker and
records it with its own mic.

## Running it

1. Select an **SV channel** (the test belongs to SV voice; for example SVW 445.900 L).
2. **Unplug USB.** A running USB link stops SV voice and interrupts the test.
3. Set the **volume knob to half.** Full volume overloads the mic side.
4. **Menu**, then **Radio Settings**, then **SV Settings**, then **Mic Cal**, then press **Green** and confirm.
5. You have 10 seconds to put the radio **upright in a closed box lined with a towel**, or held against your chest:
   anywhere quiet, where the room doesn't add echoes.
6. It takes about 20–30 seconds: a level search, a silence measurement, and two sweeps of 25 tones from 200 Hz to
   3.2 kHz. The screen shows the progress. If someone transmits on the channel, it shows **"Channel Busy /
   Waiting"** and starts once the channel is quiet.
7. At the end, the screen shows **"Mic Cal Saved"**, or the reason it couldn't use the result:

   | Result | Meaning |
   |---|---|
   | Clipping | Too loud: turn the volume down |
   | Compressed | Too loud for the mic side: turn the volume down |
   | Too Quiet | Turn the volume up, and check nothing covers the speaker or mic |
   | Interrupted | USB came up or the channel changed during the test |
   | Channel Busy | The channel never went quiet |

Every run is saved, including failed ones, so you can look at what happened. Only a run with the result **OK**
changes the audio.

## What it changes

On **SV voice only.** Analog FM audio is never touched.

| Path | Filter | Source |
|---|---|---|
| SV receive (speaker) | 300 Hz high-pass | Always (unless SV EQ is off for receive) |
| SV receive (speaker) | Cut at 3.2 kHz by half of this speaker's measured peak there (−2.7 to −5.5 dB on our radios) | This radio's self-test; until it has one, its **model's** average: GD-77 −5.2 dB, DM-1801 −2.7 dB |
| SV transmit (mic) | 250 Hz high-pass | Every radio, always |
| SV transmit (mic) | Clip counter: counts transmitted frames that reach the mic's measured ceiling | This radio's self-test |

- **Why the high-passes:** below about 300 Hz these small speakers produce almost nothing (−35 to −41 dB), so the
  bass only wastes power and codec bits.
- **What the test can't separate:** it measures the speaker and the mic **together**. A planned step will compare
  each radio with a reference curve for its model, to correct the mic itself. That needs more radios measured first.

## Turning it off

**SV EQ** chooses which side is equalized: **RX + TX** (the default), **RX Only**, **TX Only** or **Off**. Set it on
the radio (**Menu**, then **Radio Settings**, then **SV Settings**, then **SV EQ**) or on the web page (**Radio Settings**,
**SV Voice EQ**). Off gives the plain codec sound, for comparing.

## Where to see it

- **On the radio:** **Menu**, then **Radio Settings**, then **SV Settings** shows SV EQ, Mic Cal, Mic Test (the last result),
  Rx EQ (**Unit**: this radio's own test; **Model**: its model's average), Tx EQ and Mic Clips. Mic Low and Mic High
  stay at 0 dB until the planned per-model mic correction exists. **Erase Mic Cal** removes the file, and the radio
  goes back to its model's receive EQ.
- **On the web page:** **System**, then **Calibration**, then **Audio**. It charts the measured response, the room
  noise and the response with the SV receive EQ applied.

The file is `miccal.json`. It belongs to one radio, survives reflashing and Factory Reset, and is lost with Secure Erase, a duress code, or reflashing with Secure Start
on. Back it up
with `rfcal.json` ([02-backup.md](02-backup.md)).

## Our three radios

The two GD-77s agree with each other to 1.3 dB on average between 400 Hz and 3.2 kHz. The DM-1801 is flatter in
the middle but more limited at the bottom. The GD-77 mic reaches full scale, while the DM-1801's levels off about
6.5 dB below it. Full tables are in [../results/RESULTS.md](../results/RESULTS.md).
