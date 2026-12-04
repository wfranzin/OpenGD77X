# OpenGD77X: Tech Meetup Handout

**A $50 DMR handheld (Radioddity GD-77 / Baofeng DM-1801), reflashed into an FM radio, a digital voice radio, a
wireless network radio and a high-security radio.** Experimental amateur firmware, built on OpenGD77.

## Try it at the table

1. **SV digital voice.**
   - Pick up two radios on **SVW 445.900 L**, press PTT and talk.
   - It's SILK, the speech coder from Skype and Opus, at 8.8 kbit/s, with error correction and your callsign in every
     frame.
   - Listen for the courtesy tone when the other side lets go.
2. **The radio is a network adapter.**
   - Plug a radio into the laptop: the radio gives it an address and its page opens by itself, like hotel Wi-Fi
     (otherwise open **http://192.168.77.1**). Nothing to set on the laptop.
   - The radio serves its own web pages: channels, settings, backup, a file store, and calibration charts.
3. **The wireless bridge.**
   - Two radios, two laptops, one ping across 70 cm (Network Mode: Ethernet Bridge).
   - Or one laptop: on a second radio choose **Menu**, then **Network Startup**, Green. Its web page opens from the
     laptop, over the air.
   - Web pages cross the link at about 35 kbit/s, at 50 mW.
4. **High Security.**
   - Everything the radio stores is encrypted with a random AES-256 key made at its first start.
   - **Menu**, then **Radio Settings**, then **High Security**: turn on Secure Start and the radio looks dead at power-on
     until `*`, your 8-digit code and `#` are keyed. A duress code wipes it in the dark instead.
5. **Self-calibration.**
   - **Menu**, then **Radio Settings**, then **SV Settings**, then **Mic Cal**: the radio plays a tone sweep on its own
     speaker and listens with its own mic, then sets its own SV audio EQ.
   - On the laptop, `rfcal.py quick` and a $30 RTL-SDR align a radio's deviation to within 1 % in about one minute.

## Numbers from the three development radios

| | |
|---|---|
| Deviation before calibration | −12 % to +6.5 %, depending on the radio |
| Deviation after the 1-minute calibration | within 0.9 % |
| Carrier trimmed by | 120–250 Hz at 440 MHz |
| Bridge throughput | about 30–39 kbit/s on text, about 8 kbit/s on random data |
| Speaker response below 300 Hz | −35 to −41 dB, which is why SV filters it out |

## Take it home

The whole package is on the USB stick or share: firmware, tools, source and documentation.

- Start with **README.md**, then **docs/manual/01-before-you-start.md**.
- You need a GD-77 or DM-1801, its USB programming cable, and a Linux computer (others untested).
- Save your codeplug first: flashing replaces your channels.
- The firmware is non-commercial (OpenGD77's licence); OpenGD77X's own code is MIT, and the SV and GLINK specifications
  are open to anyone. You need your amateur licence to transmit, and your callsign set.

**Questions:** ask William VE4VR at the table.
