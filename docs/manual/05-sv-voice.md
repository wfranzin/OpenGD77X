# 05 SV Voice

SV ("SILK voice") is OpenGD77X's digital voice. Speech is coded with **SILK**, the speech layer of the Opus codec,
and sent as 4FSK with a convolutional code, interleaving and a CRC on every speech frame. Every transmission carries
the sender's callsign. The whole air format is published in [sv-air-format.md](../sv-air-format.md), so anyone can
build a receiver, hotspot, repeater or gateway for it.

| Mode | Channel | Symbol rate | Speech | Chosen by |
|---|---|---|---|---|
| **SVW** | 25 kHz | 9600 baud | SILK 8.8 kbit/s | A digital channel with 25 kHz bandwidth |
| **SVN** | 12.5 kHz | 4800 baud | SILK 5.6 kbit/s | A digital channel with 12.5 kHz bandwidth |

## Talking

1. Two radios on the same SV channel, for example **SVW 445.900 L** from the Demo Zone.
2. Press PTT and talk; release to listen. There's no talkgroup, colour code or contact to set up.
3. When the other station lets go, a **courtesy tone** plays.

## Rules the radio applies

- **70 cm only.** An SV channel on 2 m shows "SV: 70 cm only" and doesn't transmit. A channel with different receive
  and transmit frequencies (through a repeater) works when both are allowed for SV; otherwise it shows "SV: TX freq
  not allowed".
- **No busy-channel lockout.** PTT always transmits, as on FM, even while an SV signal is being received.
- **Busy lockout:** if the radio is receiving SV, PTT gives a busy tone instead of transmitting over the other
  station.
- **Timeout:** a tone warns before the transmit timer ends the transmission.

## Callsign

The callsign goes into every frame. Set it on the web page (the banner, or **System**, then **Device Settings**,
then **Station Callsign**). Until you set one, the radio sends **NOCALL**. The radio never refuses to transmit for
lack of a callsign, because an emergency is no time for that. Identification is your job.

## Channels and the VFO

- Make SV channels in the web page's **Voice Channels**, or with the OpenGD77 CPS. An SV channel is a channel of
  type **digital**.
- The **bandwidth** picks the mode: 25 kHz for SVW, 12.5 kHz for SVN.
- In the VFO, **SK2 + \*** switches between FM and SV, as it switched between FM and DMR in OpenGD77.

## Courtesy tones

Under **Sound Options**, then **CT**. The choices are the classic repeater-controller set:

- Bumble Bee
- **Yellow Jacket** (the default)
- Hornet, Wasp
- Piano Chord
- Comet, Shooting Star, Stardust
- Doorbell
- Descending, Ascending
- Beep, Boop, Honk
- Off

The power-on tone is Bumble Bee.

## Access codes

A channel's **colour code** field acts as an SV **access code**. With a code set, the speaker opens only for
transmissions carrying the same code. Leave it at 0 to hear everyone on the frequency.

## Emergency

Hold **SK1** while pressing PTT. The transmission carries the emergency flag, and receiving radios sound an alert.

## Encryption (Canada only)

- Canada's *Radiocommunication Regulations*, section 47(b), allow a code or cipher on amateur bands only if it isn't
  secret: the key must be published. OpenGD77X has 8 key slots, using AES-256-CTR. Set them on the web page under **Voice Encryption**, and pick a slot in the channel.
- The radio transmits encrypted **only when its country is set to Canada**, under **Wireless Link**, then
  **Country**.
- **Register each key with RAC before using it**, at [rac.ca/public-encryption-keys](https://www.rac.ca/public-encryption-keys/).
  ISED has indicated that RAC's registry meets the "published in the public domain" requirement. A key kept private,
  or posted somewhere obscure, does not. The Voice Encryption page makes a random key, copies it for RAC's form,
  and says what to enter in each field (the Key ID must be the same number on the radio: it goes out with every
  encrypted transmission). Radios without the key stay muted.
- US operators: FCC Part 97 forbids encrypted amateur communications. Leave the slots empty.

## Audio calibration

The SV audio gets a fixed 250 Hz high-pass on the mic. After a successful **Mic Cal**, received SV audio also gets a
300 Hz high-pass and a cut at 3.2 kHz, matched to the speaker of that particular radio. Analog FM audio is never
changed. See [08-mic-calibration.md](08-mic-calibration.md).
