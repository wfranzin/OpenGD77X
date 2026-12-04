# Encryption: Storage, High Security, Voice and Data

Status, 2026-12-03:
- **Built:** storage encryption and High Security (section 3), SV voice encryption algorithm 1 (section 2), the
  Encryption Features setting (section 4).
- **Design only:** key derivation and authentication, link encryption, protected management and OTAR (sections 5-11).

## 1. Owner's requirements

- **On-device data is always encrypted** (AES-256, a random key made at the first start). "Nobody runs unencrypted
  anything these days."
- **High Security:** an optional start-up code (the radio looks dead until it is keyed) and a duress code that wipes
  the radio. 8 digits each.
- Voice encryption exists and is **always built in**. A setting (Encryption Features) shows or hides it in the UI; it
  is **on by default** for now and can be switched off.
- **Frames stay unchanged**: an encrypted transmission uses the same frames, sizes and timing as a clear one.
- Strong: if someone turns it on, it must really protect what it claims to.
- Amateur radio rarely needs encryption, and some countries forbid it, but the capability stays.

## 2. What exists today

SV voice (docs/sv-air-format.md section 7, `sv_aes.c`, `sv_keys.c`):
- AES-256 in counter mode over the SILK bytes only. Headers, slow data, callsign and end frames stay clear. The
  CRC-16 is over the ciphertext.
- A random 8-byte IV for each transmission, carried in the Crypto block (slow-data type 0x05) with the key ID and the
  epoch, so late joiners can decrypt.
- 8 key slots of 256 bits, one per channel. Keys are write-only on the web page, which shows only a 3-byte key check
  value. The hardware RNG (RNGA) supplies the IVs.
- Transmission is allowed only when the country is Canada. The radio never falls back to clear when the channel asks
  for a key it does not have.
- There's no integrity check: counter mode alone lets an attacker flip chosen bits of the audio undetected.

The network link has no encryption. It passes the user's own TLS, SSH or WireGuard untouched.

## 3. Storage encryption and High Security (built)

Code: `firmware/source/hamnet/secure_store.c` (header `secure_store.h` describes it in full), `sha256.c` (SHA-256,
HMAC, PBKDF2), the drivers `hardware/SPI_Flash.c` and `hardware/EEPROM.c`, the menu `user_interface/menuSecurity.c`.
PC test: `firmware/tests/secure_store/run.sh` runs the real drivers against a chip emulator (about 14,700 checks).

**Encryption below every user of the memories.** The SPI flash and EEPROM drivers encrypt and decrypt 16-byte
blocks with AES-256 in counter mode; the counter is "OGX", the memory, and the block address. Nothing above the
drivers knows: the codeplug, settings, file store, link settings and SV keys are all encrypted at rest.

- A block whose plaintext is all 0xFF is stored as erased flash (all 0xFF), and an erased block reads as all 0xFF,
  so erasing, blank checks and page programming work unchanged.
- **Kept plain:** the calibration sectors (OpenGD77's working copy at 0x0F000 and the factory original), the area
  from 0xE0000 up (where the key records live), the EEPROM device info (0x80-0xDF: model, serial, band limits) and
  the boot screen / start-up PIN block (0x7510-0x751F). None of it is user data; keeping it plain lets the radio,
  and any other firmware flashed later, start correctly whatever happened to the key.
- **The key:** 256 random bits from the MK22's hardware RNG (RNGA), mixed through SHA-256 with timing and the chip ID.
  A new key at **every first start** (after a flash of a different image, a Factory Reset or a Secure Erase), after
  which the storage is wiped.
- **The key record:** two copies with sequence numbers (sectors 0xFE000 and 0xFF000); a new one is written and
  checked before the old one is erased. It holds the key XORed with HMAC(KEK, "wrap") and a check value
  HMAC(KEK, "check"). Raw memory access (USB CPS reads, the web memory API) shows these sectors as erased and refuses
  writes to them, so a backup never carries the key.

**Key-encryption key (KEK):**

| Mode | KEK | Start-up |
|---|---|---|
| Normal (High Security off) | HMAC(chip unique ID, "OGXdevice:" + salt) | by itself |
| **Secure Start** on | PBKDF2-HMAC-SHA256(8-digit code, salt + chip ID), iterations measured to take about 1 s | dark until `*` code `#` |

- **Normal mode** protects against the memory chips being read alone (desoldered, or by other firmware without the
  chip ID). It does not protect a radio that is in someone else's hands and running: the radio starts by itself.
- **Secure Start:** the radio shows nothing (no screen, backlight, LEDs, sound or USB) and transmits nothing until
  `*`, the unlock code and `#` are keyed; a wrong code does nothing visible. After five wrong codes the keypad is
  ignored for 10 to 60 s. The power switch works as normal. With the unlock code keyed the radio starts as usual.
  In this mode USB reads of the program flash and RAM are refused as well.
- **Duress code** (optional, needs Secure Start): keyed instead of the unlock code, the radio erases both key
  records, runs the first start in the dark (the storage wiped, a new key, the defaults) and comes up as a freshly
  set-up radio, calibration files gone too (unreadable without the old key). Nothing on screen tells an onlooker what
  happened. Its verifier is HMAC(KEK(duress code), "duress").
- **Reflashing a Secure Start radio** destroys the key without asking for the code (the record holds the firmware
  image's hash): a forgotten code costs the data, never the radio, and a reflash never reveals anything. The first
  start keeps rfcal.json and miccal.json only by reading them with the old key, so they are lost here as well. A radio in
  normal mode keeps its key across a reflash of the same image only; a new image runs the first start.
- **Strength, honestly:** an 8-digit code is 10^8 possibilities. Each guess on the radio costs about a second, so
  guessing on the radio is hopeless. Someone who copies both memory chips **and** reads the MCU's chip ID (which needs
  their own firmware on the radio) can try codes on a GPU in minutes to hours. Secure Start is protection against
  casual and opportunistic access to a lost or seized radio, not against a laboratory.

**The menu:** Menu > Radio Settings > **High Security**: Secure Start (On / Off), Unlock Code (Set), Duress Code (Set / Off;
Left or Right clears it), Storage (AES-256 / Plain, information only). Codes are entered twice, shown only as boxes.

**Memory & Reset and the key:** Factory Reset restarts into the first start (new key, storage wiped, calibration files
kept). Secure Erase erases every sector but the factory calibration, the key records and calibration files
included, then runs the first start: a crypto-erase on top of the erase.

**Costs:** about 3 KB of program flash; one AES block per 16 bytes of storage I/O (unnoticeable next to the bit-banged
SPI flash); the KDF needs about 1.3 KB of the main task's stack for its one second.

## 4. The Encryption Features setting

- **Always built in** (the `CRYPTO` build switch was removed: the code is small and one build is simpler to test).
- **The setting:** "Encryption Features" (Device Settings, `cryptoOn` in the link settings, `/api/link` field `cr`).
  **On by default.** Off hides the Voice Encryption page and menu entry, the radio's SV Key line and the CPS key
  field; a channel that still names a key keeps its field so the key can be cleared. `/api/keys` then refuses
  changes, and keyed channels refuse PTT with "Encryption Off", never sending in clear. It never changes the frame
  format.
- **Receivers always recognise encrypted transmissions** from the encrypted bit in each group and the flag in the
  link's control frame. Without the key they show the callsign and "Encrypted" and keep the speaker muted.
  Identification always stays readable.

## 5. Building blocks for voice and data (design)

- **AES-256 only, encryption direction only:** counter mode and CMAC both need just the forward cipher, which
  `sv_aes.c` already has (FIPS-197 checked).
- **Key separation:** never use the stored key directly. Derive per-purpose keys with AES-CMAC as a pseudorandom
  function (NIST SP 800-108, counter mode):
  `K_enc = PRF(K, "SV-enc" || ...)`, `K_mac = PRF(K, "SV-mac" || ...)`, and separately for the link
  (`"GL-enc"`, `"GL-mac"`, with the sender's IV). A key used for voice and for data can then
  never produce related keystreams.
- **Integrity:** encrypt, then MAC (AES-CMAC over the ciphertext and its position). No GCM: GHASH would be new code,
  and GCM fails badly when a nonce repeats.
- **Randomness:** the hardware RNG only. If it doesn't answer, **refuse to encrypt** ("RNG Fault"). The existing
  fallback (chip ID + tick count) is fine for link session numbers but not for keys or IVs.
- **Keys at rest:** write-only on the web page: never shown, only key ID, name and check value. They are encrypted
  in storage (section 3), erased by Erase Network, Factory Reset and Secure Erase, but **a whole-radio backup carries
  them decrypted** (the backup reads through the storage encryption): the Backup page says to keep the file safe.
- **Cost:** about 3–5 k cycles per AES block. Voice needs about 4 blocks per 20 ms; the link at 10 kbit/s needs about
  160 blocks a second each way. Both are well under 1% of the CPU. RAM: about 0.5 KB of derived keys and counters per
  mode. Flash: about 2 KB on top of the AES that's already there.

## 6. SV voice: strong without changing a frame (design)

Voice frames stay exactly as now. Algorithm 1 (counter mode) is unchanged, so today's encrypted transmissions remain
decodable.

1. **Algorithm 2 = algorithm 1 + derived keys + authentication.** The Crypto block's algorithm byte says which.
   Counter mode uses `K_enc`; the keystream input stays IV || G || q || j.
2. **Auth block (new slow-data type 0x06),** in the slow-data slots that already exist. Receivers ignore unknown block
   types, so old receivers just skip it.
   - **Contents:** a 12-byte truncated CMAC under `K_mac` over the ciphertext of the 8 groups before it, together with
     the absolute group number and the IV. Also the 16-bit number of the first group it covers.
   - **Slot plan:** the Station block keeps every even slot, so identification timing doesn't change. Odd slots
     alternate between Crypto and Auth. Each group is covered once, about every 480 ms in SVW.
   - **Receiver behaviour:** a receiver with the key plays audio at once, since buffering would add delay, and
     verifies each Auth block as it arrives. A failure shows "Not Verified", mutes after two failures in a row, and
     counts in /api/diag. That's a fair trade for live speech: a forged burst of under half a second is heard but
     flagged, and the attacker can't keep it up.
3. **Replay protection:** the IV is fresh for every transmission and covered by the MAC. A receiver keeps the last
   16 IVs per key and mutes a transmission that reuses one: a recording can't be replayed as new.
4. **Late entry:** unchanged. The Crypto block gives the epoch; authentication starts with the next Auth block.

## 7. The network link: strong without changing a frame (design)

The link's frames (30 bytes, RS(30,24), control frame with the callsign at bytes 10–15) stay as they are. Encryption
works on the **IP packet inside the stream**: after LZ compression, before the stream is cut into frames. The
ciphertext is the same length as the plaintext, so the packet's 8-byte tag is the only growth. The tag sits inside
the stream, not in the frame layout.

1. **No negotiation (owner, 2026-12-03).** A listener holding the key must be able to join at any moment, as on
   SV voice, so nothing may depend on values exchanged only at link start. Each sender works on its own:
   - It picks a random 8-byte IV for its direction when the link starts, and a new one before its packet counter
     could wrap.
   - It sends a **Crypto record** in the clear: algorithm, key ID, IV, and the current packet number. It goes out at
     link start, then every 5 s while it sends.
   - The keys are `K_enc = PRF(K, "GL-enc" || IV)` and `K_mac = PRF(K, "GL-mac" || IV)`, so a listener with the key
     derives them from the next Crypto record it hears.
   - **Wrong or missing key:** the receiving radio shows "Key Mismatch" from the key ID and the first tag that fails.
     The sender keeps sending encrypted: there's no fall-back to clear.
2. **Per packet:** counter mode under `K_enc`. The counter is (packet number, block). The packet number is
   implicit, because the link delivers packets in order. A listener that joins late takes it from the Crypto record
   and counts on from there. An 8-byte CMAC under `K_mac` covers the packet number and
   the ciphertext. A packet whose tag fails is dropped and counted. Retransmissions resend identical bytes, so no
   keystream is reused for different data.
3. **Replay protection:** packet numbers only go up under an IV, and each link start brings a new IV. A replayed old
   packet fails its tag, or carries a number already used.
4. **What stays clear:** control frames, the callsign, the station ID text record, rates and signal reports. Only
   user packets are hidden.
5. **Cost on air:** 8 bytes per IP packet, about 1–2% for typical packets. Compression still works, because
   compression happens before encryption. That's the one real advantage over TLS on this link.
6. **Forward secrecy: none, by choice.** Anyone who later learns a key can decrypt recordings of earlier traffic.
   Forward secrecy needs an exchange of keys between the two radios (for example X25519), and a third station holding
   the key couldn't follow a conversation already in progress. That conflicts with how amateur radio is used, so
   it's not planned.

## 8. Rules and identification

- Identification is never encrypted in either mode. The callsign and mode stay readable by anyone holding the
  published specs.
- Country gate: encrypted transmission only where the country allows it (Canada today, keys published:
  `svKeyTxAllowed()` in `sv_keys.c`). Elsewhere the radio receives and decrypts but never transmits encrypted.
- Publishing in Canada: the *Radiocommunication Regulations* s. 47(b) allow "a code or cipher that is not secret";
  RAC's Public Encryption Keys registry (rac.ca/public-encryption-keys), worked out with ISED, is the accepted place,
  and a key is registered before it is used. The web page's Voice Encryption section walks through it.
- Strong encryption with a **published** key gives privacy from casual listeners only. Real confidentiality needs a
  private key, which most amateur rules forbid. The UI says so where keys are entered.

## 9. What travels in the clear, and protected management

When encryption is on, it's strong. "Going all the way" here means **integrity on everything, confidentiality on the
content**. The management fields stay readable, for two reasons:
- **Identification:** every amateur licence requires the callsign to be readable, and it sits in the management
  fields.
- **The published spec:** anyone holding it must be able to tell who is transmitting, in what mode, and with which
  key ID.

### What's in the clear and what's encrypted

| Part | SV voice | Network link | With encryption on |
|---|---|---|---|
| Preamble, sync, tags, group numbers | clear | clear (frame headers) | clear, authenticated |
| Callsign, mode, codec, access code, flags (emergency, encrypted) | clear (Station block: header, slow data, end) | clear (every control frame, the ID text record) | clear, authenticated |
| Algorithm, key ID, IV, epoch or packet number | clear (Crypto block) | clear (Crypto record) | clear, authenticated |
| Link control: session, rate (MCS), acknowledgements, levels | - | clear (control frames) | clear, authenticated |
| CRCs | clear, over the ciphertext | clear (RS parity) | clear |
| OTAR management: target, sequence, command | - | - | clear, authenticated |
| **Content:** speech (SILK), IP packets, keys sent by OTAR | **encrypted** | **encrypted** | encrypted and authenticated |

**What a listener without the key still learns:** who talks, when, for how long, on which key ID and access code,
whether it's an emergency, and how much data moves. That's traffic analysis. The identification rules require it,
and it's the price of operating legally.

### Protected management: authenticated, never encrypted

- **Encrypting management would cross the line:** it would hide the callsign, which is illegal under every amateur
  licence. It would also break joining mid-transmission and the public decodability that justifies the mode.
  **Authenticating management stays on the safe side:** a check value hides nothing. As far as we can tell that's
  allowed everywhere; check local rules before relying on it.
- **What it stops:** an attacker forging another station's callsign, key ID or epoch, or link control, to
  impersonate someone or desynchronise listeners. It can't stop jamming: nothing on radio can. So the goal is that no
  forgery achieves more than jamming would, and that every forgery is detected.

**SV voice (frames unchanged):** each Auth block's CMAC covers more than the speech ciphertext. It also covers every
Station and Crypto block in its span, and the transmission's IV and key ID from the header. A
receiver with the key acts on management fields as now, but:
- **Callsign and audio:** it shows the callsign as verified, and plays the audio as authenticated, only once an Auth
  block confirms them. Otherwise it shows "Not Verified".
- **End frame:** an end frame without a confirmed transmission behind it closes the receiver only provisionally. If
  groups keep arriving under the same IV, the receiver continues. Forging an end frame is then worth less than
  jamming.
- **Key ID or epoch:** a Crypto block that disagrees with the verified one is ignored once a transmission is
  verified.

**The network link (frames unchanged):**
- **Control frames:** each sender puts a **control digest record** in its stream every few seconds: a CMAC over
  every control frame it sent since the previous one. It travels in the stream's existing record space, so the
  control frames themselves stay as they are.
- **Rare, lasting decisions:** session change, reset request, role change and capability changes wait until the
  digest that covers them verifies, which is a few seconds at most. A failure is counted, shown as "Control Not
  Verified", and the change is dropped.
- **Per-turn fields:** acknowledgements, rate and levels are acted on at once, since waiting would stall the link.
  A forged acknowledgement can only lose a packet, which the IP layer above retransmits. That's no worse than
  jamming, and the next digest exposes it.
- **When it applies:** only while link encryption is on. Clear links keep today's behaviour.

## 10. Over-the-air rekeying (OTAR) (design)

Changing keys without touching the radios. OTAR is part of the encryption features: hidden while they're off.

### Key hierarchy

| Key | Purpose | Gets into the radio |
|---|---|---|
| **Unit key** (UKEK) | Protects messages to this one radio | Over USB, in person, once (admin, from the radio's USB side only) |
| **Group key** (GKEK), optional | Rekeys a group with one transmission | By OTAR, under each radio's unit key |
| **Signing key** (KMF key) | The radio accepts management only from this key-management station | Over USB, with the unit key |
| **Traffic keys** (TEK) | Voice and data, as today: 8 slots, 16-bit key IDs | By OTAR, or typed in as now |

Each radio holds a **current** and a **next** key in a slot. Transmissions name their key ID, so a changeover drops
no one.

### Transport (frames unchanged)

- **SV:** a key message is an ordinary SV transmission. Codec number 15 in the Station block means "key
  management": its groups carry message bytes in place of SILK, with the same groups, error correction and CRCs.
  Receivers play only the codecs they know, so older radios ignore it. Identification is as on every transmission.
- **The network link:** a key message is a stream record of its own.
- **The sender:** a key-management station (KMF), meaning a PC with a radio as its modem: `svmodem.py` with a
  `kmf` command, the same setup as the repeater.

### Message

| Field | In the clear | Notes |
|---|---|---|
| Version, command | yes | rekey, activate, delete key, zeroize, and the acknowledgement |
| Target | yes | a unit ID (the radio's chip ID) or a group ID |
| Sequence number | yes | per KMF, only goes up: replays are refused |
| Slot, key ID, activation group or time, expiry | yes | |
| Key | **encrypted** | AES-256-CTR under a key derived from the UKEK/GKEK, with a synthetic IV (the CMAC of the message, as in SIV) |
| Tag | - | 16-byte CMAC by the signing key over everything, the header included |

- **Encryption direction only:** this construction (deterministic authenticated encryption) needs only forward AES,
  so the radio still has no AES decryption code.
- **The answer:** an acknowledgement transmission carrying the sequence number, a status, and the new key's check
  value. It's authenticated under the unit key and reveals nothing about the key.
- **Zeroize:** wipes every key, also authenticated. It's for a lost radio. A radio that has been zeroized refuses
  encrypted traffic until it is rekeyed.
- **Retries:** the KMF repeats a message until it is acknowledged, or for a set time. A radio that missed a rekey
  asks for it with a short request after its next PTT, if one is pending.

### Amateur use: signed clear-key delivery

Where the rules require keys to be published, OTAR sends the published key **in the clear, signed**:
- The key field isn't encrypted.
- The radio still accepts it only from its own KMF's signing key.
- Nothing is hidden, so it's legal wherever the key is. In Canada each delivered key must still be in RAC's registry
  before it is used: RAC's FAQ says keys generated on the fly (session keys) would each need registering first.

This is the mode a club would use. Encrypted delivery (the UKEK and GKEK) follows the same country rule as encrypted
voice.

### Cost

| Resource | Cost |
|---|---|
| Flash | About 3-4 KB, on top of the CMAC and derivation work |
| RAM | Under 0.5 KB |
| SPI flash | The extra slots, the unit and signing keys, and the sequence counter, in the key sector (with room to spare) |
| Airtime | A key message is about 100 bytes: a few SV groups, about 0.2 s |

## 11. Order of work

1. **Done for the release candidate:** storage encryption and High Security (section 3); the Encryption Features
   setting, on by default (section 4). The `CRYPTO` build switch existed briefly and was removed (a5f02a2).
2. **After the release:**
   - key derivation, and the RNG refusal
   - SV algorithm 2 with Auth blocks, spec section 7 updated
   - link encryption: the Crypto record, the per-packet tags, and its section in the link spec still to be written
   - protected management: Auth blocks that also cover the Station and Crypto blocks, and the link's control digest
     records
3. **Then OTAR:** signed clear-key delivery first (useful to clubs), then encrypted delivery and group keys, with the
   KMF in `svmodem.py`.

PC tests: the FIPS-197 and SP 800-38B CMAC vectors, the RFC 5297 (SIV) vectors adapted to CTR + CMAC, plus round trips through `svenc --verify` and `simTest` with keys,
including wrong-key, tampered, replayed and late-entry cases.
