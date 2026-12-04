# SVW / SVN Air Format (version 2)

*This specification is licensed under [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
(CC BY 4.0): anyone may implement SVW and SVN, in any equipment, commercial or not, with credit to this document.*

SV ("SILK voice") is the digital voice family of OpenGD77X: **SVW** (wide) for 25 kHz channels and **SVN** (narrow)
for 12.5 kHz channels. They were called SV9 and SV6 until 2026-12-03 (after their symbol rates); the names changed,
the air format did not. Both use the same frames, slow data, identification and encryption; they differ in symbol rate and in how
the voice is packed. This document describes everything needed to transmit or
receive SVW with other equipment. It is published so that anyone can decode and identify an SVW transmission, and
build compatible radios, hotspots, repeaters and gateways.

Status: version 2, 2026-12-02. Reference implementation: `firmware/source/sv/sv_voice.c` (radio),
`firmware/source/sv/sv_fec.c` (frame tags, convolutional code, interleaving), `firmware/include/sv/sv_id.h` (blocks),
`firmware/source/sv/sv_aes.c` (encryption). Version 2 replaced version 1's per-frame Reed-Solomon code before any
release: 2 to 3 dB more sensitive in every simulated condition, same audio, same delay (`docs/sv-link-simulation.md`).
The independent SDR receiver written from this document (`tools/sv/svrx.py`) still decodes version 1 only and is
being brought to version 2.

## Summary

| Item | Value |
|---|---|
| Channel | SVW: 25 kHz. SVN: 12.5 kHz. Both 70 cm; simplex, or a split through a repeater |
| Modulation | 4FSK. SVW: 9600 symbols/s (19.2 kbit/s raw). SVN: 4800 symbols/s (9.6 kbit/s raw) |
| Occupied bandwidth (99 %) | SVW 9.75 kHz, SVN 7.8 kHz (measured on GD-77s at the reference radio's settings) |
| Voice codec | SILK (the speech layer of Opus, Xiph.org, BSD licence), narrowband 8 kHz, 20 ms frames, constant size: SVW 8800 bit/s (22 bytes), SVN 5600 bit/s (14 bytes); identified by a codec number in every Station block |
| Error protection | convolutional code (K = 7, rate 1/2, punctured), soft-decision decoding, interleaved over a group of 4 radio frames; CRC-16 on every SILK frame; SILK loss concealment |
| Station identification | callsign in a header at the start, in a slow-data channel (SVW every 240 ms, SVN every 480 ms), and in the end frame |
| Slow data | 4 bytes per group (SVW about 533 bit/s, SVN 267 bit/s): typed 16-byte blocks, room for destination, text and position |
| Access code | 0 (open) or 1-15, like a DMR colour code: receivers set to a code only open for it |
| Emergency | a flag in the station block |
| Encryption | optional AES-256 counter mode with a published key (where the rules allow it); identification stays in the clear |
| End of transmission | an explicit end frame: receivers close at once |

## 1. Physical layer

### Symbols
- 4FSK, 9600 symbols/s (SVW) or 4800 symbols/s (SVN). Dibit to symbol mapping (as DMR): `01` = +3, `00` = +1,
  `10` = -1, `11` = -3. Root-raised-cosine shaping (roll-off 0.2) as in DMR; the reference radio's deviation is set to
  the occupied bandwidths above.
- Bits are sent most significant bit first.

### Radio frame (144 symbols: 15 ms in SVW, 30 ms in SVN)
- Symbols 0-65: payload symbols 0-65.
- Symbols 66-89: 24-symbol sync word, outer symbols (+3/-3) only. Taken 2 bits per symbol, the sync's dibits are
  `DD 7F 5F 55 7F F7` (hex, 6 bytes). Its autocorrelation sidelobes are at most 3, and its correlation with every DMR
  sync word (and their inverses) within ±4 symbols is at most 10.
- Symbols 90-143: payload symbols 66-119.
- The 120 payload symbols carry 240 bits = 30 bytes: payload bit `p` is byte `p / 8`, bit `7 - (p % 8)`; payload symbol
  `s` carries payload bits `2s` (the high bit of the dibit) and `2s + 1`.

### Transmission
1. 3 preamble frames, so the receiver locks. A preamble frame's 30 bytes are `b[i] = 0xA7 XOR (i * 0x3D mod 256)`,
   i = 0..29 (not RS-coded). Receivers treat a frame within 8 bytes of this pattern as a preamble and drop it.
2. Header frames (section 3).
3. Voice groups of 4 radio frames (60 ms in SVW, 120 ms in SVN), back to back.
4. Two end frames (section 3).

The 240 payload bits of every frame except the preamble are: the **frame tag** in payload bits 124-131 (payload
symbols 62-65, next to the sync) and 232 **coded bits** in payload bits 0-123 and 132-239 (coded position q = 0-231 is
payload bit q for q < 124, else q + 8).

## 2. Frame tag and forward error correction

### Frame tag
Every frame says what it is in an 8-bit tag: a 4-bit value t coded with the extended Hamming (8,4) code (minimum
distance 4), sent as `t3 t2 t1 t0 p0 p1 p2 p3` (most significant first), with `p0 = t1^t2^t3`, `p1 = t0^t2^t3`,
`p2 = t0^t1^t3`, `p3 = t0^t1^t2` (t3 is the top bit of t).

| t | Codeword | Frame |
|---|---|---|
| 0-3 | `00` `1e` `2d` `33` | voice frame k = t of its group |
| 4-7 | `4b` `55` `66` `78` | reserved (voice frames 4-7 of a longer group in a future version) |
| 8 | `87` | header |
| 9 | `99` | end |
| 10-15 | `aa` `b4` `cc` `d2` `e1` `ff` | reserved |

The tag lets a receiver that joins mid-transmission find the start of a group. Receivers may decode it softly and
prefer the position that follows the previous frame in time.

### Code block
A group's 4 frames (or one control frame) carry one code block of N info bytes:

1. **Convolutional code**: constraint length 7, rate 1/2, generator polynomials 171 and 133 (octal). The encoder
   register holds the new info bit in bit 6 and the six previous bits below it; output bits `parity(reg & 0o171)`, then
   `parity(reg & 0o133)`. Info bits go in most significant bit first, followed by 6 zero tail bits: the mother code is
   M = 2 x (8N + 6) bits, numbered m = 0, 1, ... in output order.
2. **Puncturing**: of T = 232 x F coded bits (F = 4 frames for a group, 1 for a control frame), mother bit m is sent
   when `floor((m + 1) T / M) > floor(m T / M)`, so the sent bits are spread evenly; the sent bits are numbered
   i = 0 ... T - 1 in order.
3. **Interleaving**: sent bit i goes to frame `i mod F`, coded position `((i div F) x 97) mod 232`.

A frame that does not arrive is decoded as erased (no information on its bits): the other frames of a group usually
still decode. The reference receiver decodes with a soft-decision Viterbi decoder; it weighs each symbol by the noise
it measures over the 4 symbols either side (a fast fade spoils a few symbols, not a whole frame) and limits how much a
single bit can count. Those receiver choices gained 4 dB in highway fading in simulation; they are not part of the
format.

Test vector (SVW group, 78 info bytes `(i * 37 + 5) mod 256`, i = 0-77), the four frames' 30 payload bytes:

    46b8692263c05653f180be46069801400db8654308b4fec83763f552b5f1
    691c08fd6709de5c97b9a89ca74daf41eef74bac51c460bcc09082bdd5ee
    27af3bb9d74b03c0d6eb7fee0b016902d6c45cb2baa5ca39ad558660a38e
    3c0e31dc0b4703dfc10cc6af5673eb83385a4e1b72d9bc2fc498c8f1097c

Check values: CRC-8 (polynomial 0x07, initial value 0xFF, no reflection, no final XOR) of `00 01 02 03 04` is `da`;
CRC-16/CCITT-FALSE of the ASCII text `123456789` is `29b1`.

## 3. Frames

### Control frames
A control frame is one frame with tag 8 (header) or 9 (end) and a 17-byte code block:

| Byte | Content |
|---|---|
| 0 | air format version: 2 |
| 1-16 | one 16-byte block (section 5), with its own CRC |

Every future version keeps this layout (version byte, then a block), and keeps the Station block's layout, so any SV
receiver can identify any SV transmitter. A receiver accepts a control frame only when the block's CRC checks.

- **Header**: at the start of every transmission, one frame per block: the Station block, then the Crypto block
  (epoch 0) if the voice is encrypted.
- **End**: after the last voice group, the Station block, sent twice. A receiver that gets an end frame plays out
  what it has and closes. A second end frame, or one that arrives outside a transmission, is ignored.

Example: the header frame of the Station block below (`VE4VR`, SVW) is
`0494220ca335358b9081195306c230287715382a415954484916145ab880`.

### Groups
A group is 4 radio frames (tags 0-3, sent in that order: 60 ms in SVW, 120 ms in SVN) carrying one code block:

| Bytes | Content |
|---|---|
| 0 | group byte: bit 7 encrypted, bits 6-5 reserved (0), bits 4-0 group number g (counts up from 0 at the start of the transmission, wraps at 32) |
| 1-4 | slow data: block bytes `((g * 4) + j) mod 16`, j = 0-3 (section 5) |
| 5 | CRC-8 over bytes 0-4 |
| 6... | the SILK frames in order, each followed by its CRC-16/CCITT-FALSE (big-endian) over its bytes as sent (after encryption) |

| Mode | SILK frames per group | Bytes each | Code block | Code rate |
|---|---|---|---|---|
| SVW | 3 (60 ms of speech) | 22 | 78 bytes | 0.67 |
| SVN | 6 (120 ms of speech) | 14 | 102 bytes | 0.88 |

A SILK frame whose CRC fails is passed to the SILK decoder as lost (concealed). A transmitter that has no valid SILK
frame for a slot (its encoder failed) still sends the slot, with the CRC-16 inverted (every bit flipped), so receivers
conceal it instead of playing a damaged frame. A group whose CRC-8 fails can still
be played when the receiver knows the previous group: its group number is the next one and its encryption bit the same.

## 4. Voice codec

- Codec number 1 (Station block byte 13, bits 4-7). Future codecs take other numbers; a receiver plays only a codec
  it knows and shows the station either way.
- SILK as in the Opus reference implementation (libopus 1.x, `silk/` directory), narrowband: 8 kHz sampling, 16-bit
  mono, 20 ms frames (160 samples).
- Constant bit rate: SVW 8800 bit/s (every frame exactly 22 bytes), SVN 5600 bit/s (14 bytes).
- Encoder: complexity 1, in-band FEC (LBRR) off, DTX off, packet-loss setting 0. A receiver needs no encoder settings.
- Each 22-byte frame is one SILK packet; a lost frame is decoded as a lost packet (packet loss concealment).

## 5. Slow data

Bytes 1-4 of every group's code block belong to a slow-data channel, four bytes per group (SVW about 533 bit/s, SVN
267 bit/s).

### Blocks

| Bytes | Content |
|---|---|
| 0 | block type |
| 1-13 | payload (by type) |
| 14-15 | CRC-16/CCITT-FALSE over bytes 0-13, big-endian (polynomial 0x1021, initial value 0xFFFF, no reflection, no final XOR) |

Slow-data byte j of group g carries block byte `((g * 4) + j) mod 16`; the block slot number is `((g * 4) + j) / 16`
(0-7). A block takes four groups (240 ms in SVW, 480 ms in SVN) and needs no index: a receiver starts a new block when the slot number
changes, and accepts it once all 16 bytes are in and the CRC checks. Receivers ignore block types they do not know.

### Block types

| Type | Name | Status |
|---|---|---|
| 0x01 | Station | defined, sent by every transmitter |
| 0x02 | Destination | reserved: a callsign, or CQ (all stations) |
| 0x03 | Text | reserved: a short text message, sent in parts |
| 0x04 | Position | reserved: latitude, longitude, altitude, course, speed |
| 0x05 | Crypto | defined (section 7) |
| 0x00, 0x06-0x7F | | reserved for future versions of this document |
| 0x80-0xFF | | experimental: free to use, no meaning assigned |

Scheduling rule: a Station block in at least every other slot, so the station is identified at least every 480 ms
(SVW) or 960 ms (SVN).
Version 1 transmitters send the Station block in even slots and, when encrypted, the Crypto block in odd slots;
otherwise the Station block in every slot.

### Station block (type 0x01)

| Bytes | Content |
|---|---|
| 1-6 | callsign, base-40, 48-bit big-endian, up to 9 characters (must not be empty) |
| 7-9 | suffix, base-40, 24-bit big-endian, up to 4 characters; 0 = no suffix. Shown as CALL/SUFFIX, e.g. VE4VR/P |
| 10 | flags: bit 0 emergency, bit 1 encrypted; bits 2-7 reserved, sent as 0 |
| 11 | air format version: 2 |
| 12 | mode: 9 = SVW, 6 = SVN (the numbers from the modes' first names, SVW and SVN) |
| 13 | bits 0-3: access code (0 = none, 1-15); bits 4-7: codec (0 = no voice, 1 = SILK narrowband as in section 4, 2-15 reserved) |

Base-40 is the M17 address encoding. Character set, index 0-39: space, `A`-`Z`, `0`-`9`, `-`, `/`, `.`.
value = sum of index(c[i]) * 40^i, where c[0] is the first character; space is not used inside a callsign.
Example: `AB1CD` = `0x0000009FDD51`.

Example: the Station block for `VE4VR`, no suffix, no flags, SVW, access code 0, SILK:
`01 00 00 02 D5 5E 9E 00 00 00 00 02 09 10 55 CD`

## 6. Station identification, access code and emergency

### Identification
Every SV transmission carries the transmitting station's callsign three ways: in the header (receivers that hear the
start know the station at once), in the slow data at least every 480 ms (SVW) or 960 ms (SVN) for receivers that join
late, and in the end frames. Identification is never encrypted. There is no separate identification transmission.

### Access code
The access code (Station block byte 13) separates groups sharing a frequency, as a DMR colour code or a P25 NAC does.
- A transmitter sends the code of its channel (0 = none).
- A receiver whose channel has code 0 opens for every SVW transmission.
- A receiver whose channel has a code 1-15 opens only for transmissions whose Station block carries the same code. It
  knows the code from the header, or, joining late, from the first Station block in the slow data.

### Emergency
Flag bit 0 marks an emergency transmission. The reference radio sets it while the operator holds side key 1 when
pressing PTT; receivers show "EMERG" with the callsign and sound an alert.

### Busy channel
The reference radio has no busy-channel lockout: PTT transmits even while it receives an SV transmission, as on FM.
(Earlier builds refused with "Channel busy".)

## 7. Encryption

Encryption is optional. It is meant for places where amateur rules allow it with the key published (for example
Canada, where keys can be shared through RAC). The reference radio transmits encrypted only when its country setting
allows it, and never falls back to clear transmission when the channel asks for encryption and the key is missing.

- Algorithm: AES-256 in counter mode (FIPS-197 AES; Crypto block algorithm 1).
- Only the SILK frames are encrypted. Headers, slow data (callsign, access code, flags), end frames and the group
  bytes stay in the clear.
- Keys are 256 bits, identified by a 16-bit key ID: the number under which the key is published. The reference radio
  holds 8 keys and selects one per channel.
- Key check value: the first 3 bytes of AES-256(key, 16 zero bytes), published with a key so a typed key can be
  checked.

### Crypto block (type 0x05)

| Bytes | Content |
|---|---|
| 1 | algorithm: 1 = AES-256 counter mode |
| 2-3 | key ID, big-endian |
| 4-11 | IV: 8 random bytes, new for every transmission |
| 12-13 | epoch, big-endian: the absolute group number / 32 for the groups of this block's slot |

### Counter mode
Each transmission numbers its groups from 0 (the absolute group number G; the group byte carries `G mod 32`). SILK
frame q of group G (q = 0-2 in SVW, 0-5 in SVN) is encrypted by XOR with the keystream

    AES-256(key, IV || G (32 bits, big-endian) || q || 0x00 || 0x00 || j)

for j = 0, 1, ... (16 bytes each; as many bytes as the frame has: 22 in SVW, 14 in SVN). The CRC-16 of each SILK
frame is computed over the encrypted bytes, so receivers without the key still check them.

A receiver knows G from the header (epoch 0, the first group is G = 0), or, joining late, from the first Crypto block:
`G = epoch * 32 + g`, adding 32 each time the 5-bit group number wraps. Until it knows G and has the key, it keeps
the speaker closed (the encrypted bit is in every group).

Test vector: key bytes 0x00..0x1F, IV `01 02 03 04 05 06 07 08`, G = 1234, k = 2: keystream (22 bytes)
`6a5dee7407d11f14182ae277ce3c557540a8619c8449`.

## 8. SV over IP

SV transmissions travel over IP as their decoded code blocks (section 3), so hotspots, repeaters, reflectors and PC
or phone clients can link them without transcoding. The forward error correction belongs to the radio channel: a
gateway decodes what it receives and the transmitting radio encodes again. UDP, default port 17099.

| Bytes | Content |
|---|---|
| 0-3 | `SVIP` (0x53 0x56 0x49 0x50) |
| 4 | air format version: 2 |
| 5 | type: 1 = group, 2 = header, 3 = end, 4 = keepalive, 5 = connect, 6 = disconnect |
| 6-7 | stream ID, big-endian: random per transmission, the same in every packet of it |
| 8-9 | sequence number, big-endian, +1 per packet of the stream |
| 10 | mode: 9 = SVW, 6 = SVN |
| 11 | reserved, 0 |
| 12... | type 1: one group's code block exactly as on the air (section 3: 78 bytes in SVW, 102 in SVN). Types 2 and 3: the 17-byte control block (version byte and Station block) |

- One packet per group (60 ms in SVW, 120 ms in SVN). The CRCs travel with the data and are checked at the far end:
  a gateway forwards a group whose SILK frames failed their CRC-16 unchanged, and the receiving radio conceals them.
- A group whose CRC-8 failed is forwarded with the gateway's predicted group number and encrypted bit (section 3) and a
  recomputed CRC-8, its slow-data bytes set to 0; a gateway that has no prediction drops it.
- A missing packet is a missing group: receivers conceal its SILK frames. A transmitting gateway sends groups at the
  air rate from a jitter buffer of at least one group.
- Connect and keepalive packets carry, after byte 11, a Station block naming the client and, for connect, a 9-character
  base-40 module or room name in 6 bytes. Keepalives every 5 s; a peer silent for 30 s is dropped.
- Encryption is end to end: gateways pass encrypted groups without the key.
- A gateway between SVW and SVN must transcode (different SILK rates); version 2 defines no such gateway.

The radio implements sections 1-7; no IP implementation exists yet, so this section may still change before the first
one ships.

## 9. Reference implementation notes

- The channel's bandwidth setting chooses the mode: 25 kHz is SVW, 12.5 kHz is SVN.
- SV runs only inside the configured country's 70 cm band plan, with the same transmit and receive frequency. The format
  itself would work on 2 m (SVN fits 12.5 kHz channels), but on the GD-77 the 2 m digital modulation path never
  decoded: a deviation ceiling near 1.6 kHz was measured there. Other radios may do better.
- Deviation: SVN transmits at the radio's own factory DMR modulation level for the frequency (a 4800-symbol DMR-shaped
  signal, which the factory calibrated on both bands). A value far outside the band's usual range falls back to a
  typical one. SVW, which needs more deviation than DMR, uses levels measured for it on 70 cm.
- The microphone audio is levelled before SILK (pre-gain from the "SV mic" setting, automatic gain within +-12 dB that
  holds in speech pauses, a background reducer of at most 6 dB between words, soft limiter). Not part of the air
  format; any transmitter may do its own.
- The access code is the codeplug channel's colour-code field; the key slot is codeplug channel byte 42 (low nibble).
  Both count only when channel byte 37 is 0x53 ('S'), written by the radio the first time its SV code or key is set:
  a codeplug's old values there (DMR colour codes, leftovers) leave a channel open and clear.
- A transmission is limited to 3 minutes. The transmitter pads the last group with encoded silence.
- Without an end frame, a receiver ends the transmission when no frame has arrived for 400 ms.
- The receiver shows link quality: the share of SILK frames arriving intact, smoothed over about one second.
- SVN receivers start the speaker 60 ms early (silence), because a group's 120 ms of audio arrives at once.

## 10. Versions

- Development versions (never released): 23 bytes of SILK at 9200 bit/s without slow data; then an 8-byte ID block;
  then 16-byte blocks with a 6-bit group number. None is compatible with version 1.
- Version 1 (2026-12-01, never released): RS(30,24) per radio frame, SV9 XOR parity frame, a header byte and a
  slow-data byte in every frame. Ran only between the two reference radios.
- Version 2 (2026-12-02): this document. Frame tags, one convolutional code block per group, CRC-16 per SILK frame,
  codec number in the Station block. Not compatible with version 1.
