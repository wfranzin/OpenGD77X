# GLINK Air Format (version 1.0)

*This specification is licensed under [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
(CC BY 4.0): anyone may implement it, in any equipment, commercial or not, with credit to this document.*

GLINK is OpenGD77X's IP data link: two radios on 70 cm form a wireless Ethernet bridge between their computers. This
document describes what a third party needs to **identify** a GLINK transmission (the callsign is in every control
frame) and to **decode** its frames. The compressor is defined by its reference source code, which is MIT licensed.

Status: version 1.0 (`GL_VERSION`), 2026-12-03. Reference implementation:

| Part | Source |
|---|---|
| Modem frames (4FSK symbols, sync, payload bits) | `firmware/source/lab/labFrame.c`, `firmware/include/lab/labFrame.h` |
| Reed-Solomon code | `firmware/source/glink/gl_rs.c` |
| Link protocol (control, data and sack frames, rates, ARQ) | `firmware/source/glink/gl_link.c`, `firmware/include/glink/gl_link.h` |
| Byte stream and records | `firmware/source/glink/gl_dir.c`, `firmware/include/glink/gl_dir.h` |
| Compressor (LZ77 + range coder) | `firmware/source/glink/gl_lzr.c`, `firmware/include/glink/gl_lzr.h` |
| AFSK station ID text | `firmware/source/hamnet/gl_port.c` |

The PC tests in `firmware/tests` (`rsTest`, `lzrTest`, `simTest`, `labFrameTest`) exercise every layer.

## Summary

| Item | Value |
|---|---|
| Band, channel | 70 cm, 25 kHz channel, simplex. Default 430.750 MHz (Canada's 430.025-431.500 MHz digital segment) |
| Modulation | 4FSK, the HR-C6000's DMR-style modulator. Three rate profiles: 4800, 8000 and 9600 symbols/s |
| Frame | 144 symbols: 120 payload symbols (240 bits = 30 bytes) and a 24-symbol sync in the middle |
| Error correction | Reed-Solomon over GF(256), RS(30,24), RS(30,26) or RS(30,28) per data frame; control frames always RS(30,24) |
| Access | Point to point. The access point (base) runs a superframe: its burst, then the station's (remote's) burst |
| Retransmission | Selective-repeat ARQ, 8-bit sequence numbers, up to 127 frames in flight |
| Payload | Ethernet frames (IPv4 and ARP; IPv6 and multicast are dropped by the radio), compressed or stored |
| Identification | The sender's callsign in every control frame (bytes 10-15), a text record every 10 minutes; optional AFSK 1200 AX.25 UI frame |
| Encryption | None. User data passes as the user's computer sent it |

## 1. Physical layer

### 1.1 Symbols

4FSK with the DMR mapping of dibits to deviation:

| Dibit (bits) | 01 | 00 | 10 | 11 |
|---|---|---|---|---|
| Symbol | +3 | +1 | -1 | -3 |

| Profile | Symbol rate | Bit rate (raw) | Receive filter | Deviation | Slot time (144 symbols) |
|---|---|---|---|---|---|
| 0 | 4800 /s | 9600 bit/s | narrow | 100 % of the reference | 30 ms |
| 1 | 8000 /s | 16000 bit/s | wide | 100 % | 18 ms |
| 2 | 9600 /s | 19200 bit/s | wide | 55 % (receive gain raised to match) | 15 ms |

The reference for profile 0 is DMR's outer deviation, 1944 Hz; the faster profiles scale it with the symbol rate.

The deviation is the radio's calibrated reference (see `docs/manual/07-rf-calibration.md`), trimmed by a closed loop on
the level the far end reports (control byte 23). A receiver should not depend on exact deviation: fit the four levels
from the sync, which has only outer symbols.

### 1.2 The frame (one slot)

144 symbols in air order:

| Symbols | Contents |
|---|---|
| 0-65 | Payload symbols 0-65 |
| 66-89 | Sync, 24 symbols: the dibits of the bytes `DD 7F 5F 55 7F F7`, most significant dibit first (outer symbols only: +3 and -3) |
| 90-143 | Payload symbols 66-119 |

Payload bit p (0-239) is in payload symbol p / 2: the first bit of each symbol is the dibit's high bit. The 30 bytes
of a frame go out most significant bit first: bit p is bit 7 - (p mod 8) of byte p / 8.

### 1.3 Bursts

A transmission (burst) is:

1. the keyed lead-in: 4 slots of **preamble frames** (a data frame whose 30 bytes are `0xA7 XOR (i x 0x3D)` for
   i = 0..29, mod 256, sent with no Reed-Solomon), so the far receiver locks before the first real frame;
2. one **control frame**;
3. optionally one **sack frame**;
4. zero or more **data frames** (at most 120).

Between frames with nothing to send the modulator idles on +3 -3 +3 -3.

## 2. Frames

Every frame is 30 bytes, protected by a shortened Reed-Solomon code over GF(256): field polynomial 0x11D, first
consecutive root alpha^0, data bytes first, then the check bytes. The receiver does not know a data frame's code
strength in advance: it tries 6, then 4, then 2 check bytes. Control and sack frames always use 6 (RS(30,24)).

### 2.1 Header byte (byte 0, every frame)

| Bits | Meaning |
|---|---|
| 7-6 | Type: 0 data, 1 control, 2 sack |
| 5 | E: the last frame of this burst |
| 4 | Always 0 (a frame with it set is ignored) |
| 3-0 | Address: 1 in point-to-point links (both ends) |

### 2.2 Control frame (type 1), RS(30,24)

| Byte | Contents |
|---|---|
| 0 | Header |
| 1 | Superframe number (the base's count) |
| 2 | Ack: the next data sequence number the sender expects (everything before it was received) |
| 3 | Quality: the share of the peer's announced data frames received, 0-255 |
| 4 | Grant: the address that sends next (base: 1; remote: 0) |
| 5 | Session: a number 1-127 picked at each link start |
| 6 | The profile both ends use from the next superframe (section 1.1) |
| 7 | Bits 1-3: the code strength the sender advises for the peer's data frames (2, 4 or 6 check bytes). Bit 0: a station ID (section 4.2) comes before the sender's next burst. Bits 4-7: the sender's highest allowed MCS + 1 |
| 8 | Bit 0: compressor reset requested (section 3.3). Bits 1-7: the peer's session number, echoed |
| 9 | The number of data frames that follow in this burst |
| **10-15** | **The sender's callsign, ASCII, padded with spaces** |
| 16-22 | Selective acks: bit i (most significant bit of byte 16 first) = data frame ack + 1 + i received (56 bits) |
| 23 | The level at which the sender receives the peer, x 8 (chip counts; 0 = none) |
| 24-29 | Reed-Solomon check bytes |

**To identify a GLINK transmission:** find the sync, decode the frame after a burst's preamble, check it with
RS(30,24), confirm bits 7-6 of byte 0 are 01, and read bytes 10-15.

A link takes data from the peer only once the peer echoes its current session number (byte 8), so a restarted end
never takes stale frames. A changed peer session resets the link state (ARQ windows and compressors).

### 2.3 Sack frame (type 2), RS(30,24)

Sent after the control frame only when the sender holds frames beyond the control frame's 56 selective-ack bits.

| Byte | Contents |
|---|---|
| 0 | Header |
| 1 | Ack (as control byte 2) |
| 2-10 | Selective acks for frames ack + 57 to ack + 126 (70 bits, most significant first) |
| 24-29 | Check bytes |

### 2.4 Data frame (type 0)

| Byte | Contents |
|---|---|
| 0 | Header |
| 1 | Sequence number (8 bits) |
| 2 | Record pointer: the offset in this frame's payload where the first record starting in it begins; 0xFF: none starts here |
| 3 to 29 - c | Payload: the next 21, 23 or 25 bytes of the sender's byte stream |
| 30 - c to 29 | c = 6, 4 or 2 Reed-Solomon check bytes |

The MCS index is profile x 3 + strength (strength 0, 1, 2 = 6, 4, 2 check bytes), so MCS 0 is 4800 symbols/s at
RS(30,24) and MCS 8 is 9600 symbols/s at RS(30,28). Each end sends its highest allowed MCS (control byte 7); the link
runs at the lower of the two.

## 3. The byte stream

Each direction carries one continuous byte stream across its data frames, in sequence order (the ARQ delivers it
in order). The stream is a sequence of records.

### 3.1 Record

| Field | Size | Contents |
|---|---|---|
| Length L | 1 byte if L < 128, else 2 bytes: `0x80 | (L >> 8)`, `L & 0xFF` | Bytes that follow the length: type + CRC + body = 2 + body length |
| Type | 1 | See below |
| CRC | 1 | CRC-8 (polynomial 0x31, initial value 0xFF, no reflection, no final XOR) of the **uncompressed** packet or of the body, as listed |
| Body | L - 2 | |

A length of 0 means the rest of the frame is padding. After any damage the receiver finds the next record start from
the next frame's record pointer.

### 3.2 Record types

| Type | Name | Body | CRC covers |
|---|---|---|---|
| 1 | STORED | An Ethernet frame, uncompressed (it still enters the compressor's history) | the frame |
| 2 | RESET | Empty: both compressors restart with an empty history and fresh models | - |
| 3 | TEXT | ASCII text: the sender's callsign (6 bytes, space padded), sent every 10 minutes | - (0) |
| 4 | LZR | 2 bytes original length (big endian), then the compressed Ethernet frame (section 3.3) | the uncompressed frame |
| 5 | RAW | A priority Ethernet frame, uncompressed and outside the compressor's history: it may overtake queued records | the frame |
| 6 | INFO | Station information for the peer's status page (at most 48 bytes, implementation defined) | the body |

Types 0 (an earlier LZ format) and anything above 6 are not sent; a receiver skips them by their length.

### 3.3 Compression

LZ77 with an adaptive binary range coder (LZMA-style bit models): literals, matches of length 3 to 130 at distance 1
to 1024, and repeat matches. The history and the models carry over from packet to packet, so the receiver must see
every packet in order; each packet's coding is flushed, so it decodes as soon as it arrives. The exact bit models and
coder are defined by `gl_lzr.c` (MIT): implement it from that source. A receiver whose decompressed packet fails its
CRC asks for a reset (control byte 8, bit 0) and drops records until a RESET record arrives.

## 4. Identification

### 4.1 In the link's own format

- **Every control frame** carries the sender's callsign in bytes 10-15, and every burst starts with a control frame.
  So every transmission identifies its sender.
- A **TEXT record** with the callsign goes into the stream every 10 minutes.

### 4.2 Optional AFSK station ID

For rules that ask for an ID any packet receiver can decode, the radio can also send (Wireless Link, **Station ID**;
off by default) an **AX.25 UI frame on AFSK 1200** (Bell 202 tones, FM), from the callsign to the destination `ID`,
with the text:

```
<callsign> station ID. Mode GLINK v1.0: IP data link, 4FSK 4800-9600 baud, 25 kHz channel, RS FEC, LZ compression, no link encryption. Op: <callsign>
```

It goes out at the link's start and then every 9.5 minutes while the link transmits, inside the sender's own turn
(about 2.5 s with the radio's switch to FM and back). A remote announces it in control byte 7 bit 0 first, so the
base waits for it instead of counting a missed superframe.

## 5. Timing and access (informative)

- The base sends a superframe every 400 ms while idle (every 4 s after 30 s with no peer heard): its burst, then the
  remote's.
- Profile changes are announced in control byte 6 and take effect after the superframe; both ends fall back to
  profile 0 after 8 s without hearing the peer.
- Unacknowledged data frames are resent after 2.5 s or once the peer's control frame shows them missing.
- In Ad-Hoc mode each radio listens for a random 1.5-5 s at start-up; one that hears nobody becomes the base. A base
  that hears another base steps down; a remote whose base is gone for 15 s takes over.

## 6. Version history

| Version | Date | Change |
|---|---|---|
| 1.0 | 2026-12-03 | First published version |
