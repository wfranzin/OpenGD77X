# 06 Network Link

Two radios, each plugged into a computer, form a **transparent Ethernet bridge** on 70 cm. Whatever one computer
sends on the radio's network adapter comes out of the other's: ping, web pages, file copies, SSH, and so on.

```
 computer A  ==USB==  radio A  ))) 70 cm )))  radio B  ==USB==  computer B
 192.168.77.7         192.168.77.6            192.168.77.10      192.168.77.11
```

(Example addresses: each radio picks its own block of four. Nothing has to be typed in.)

## How it works, briefly

- **Modulation:** 4FSK through the HR-C6000 (the radio's DMR chip, run as a plain modem) at **4800, 8000 or 9600
  baud**, on a 25 kHz channel.
- **Error correction:** Reed-Solomon RS(30,24), with erasures.
- **Retransmission:** a polled ARQ, where the access point gives the turns and the station answers in its own.
- **Compression:** LZ compression of the data.
- **Rate:** the rate ("MCS") adapts to the signal.
- **Wireless Mode,** named as in Wi-Fi: **Ad-Hoc** (the default) needs no setting: the first radio up becomes the
  **access point** and runs the link, the other joins as its **station**. Or fix the roles: **Access Point** on one
  radio, **Station** on the other. (Point to point only: one access point, one station.)
- **Identification:** your callsign is in every control frame, and a text record with it goes out every 10 minutes,
  both in the link's own format ([docs/glink-air-format.md](../glink-air-format.md)). If your rules ask for an ID
  that any packet receiver can read, switch on **Station ID** under **Wireless Link**: an AX.25 UI frame on AFSK
  1200 with your callsign and the mode name, at the start and then every 9.5 minutes while the link transmits. It's
  off by default.
- **No encryption:** the link adds none and filters nothing.

## Set-up

1. Set your **callsign** on both radios (web page, under **Device Settings**).
2. Set the **Network Mode** to **Ethernet Bridge** on both radios (web page, **Network Settings**, Save: it applies at once), or
   choose **Network Startup** in each radio's menu. A new radio is in Captive Portal mode, which stays off the air.
3. Check the defaults under **Network**, then **Wireless Link**, on both radios. They must match:

   | Setting | Default |
   |---|---|
   | Wireless Mode | Ad-Hoc |
   | Network Name (SSID) | `glink` |
   | Country | Canada |
   | Frequency | 430.750 MHz (fixed) |
   | Max Rate | MCS 8 |
   | Output Power | 50 mW |
   | Listen Before Talk | On |

   - **Country:** sets which frequencies the page offers and the firmware allows.
   - **Frequency:** RAC's 430.025–431.500 digital segment. US operators: set the country to United States and pick
     433.000–435.000 (the page offers 433.500).
4. Plug each radio into its own computer. The link starts by itself when USB comes up, and each radio gives its
   computer an address. The radio's **Network Started** status page shows the radio's own address.
5. From computer A, open the far radio's address (radio B's, e.g. `http://192.168.77.10`; Data Status links it) or
   ping computer B. The first reply takes a few seconds while the link starts. The far radio's pages are read-only
   from here; change its settings from its own computer.

**Demonstration with one computer:** plug radio A into the computer, and on radio B (no computer) choose
**Network Startup** in the menu and press Green. Radio B goes on the air, and its page opens from the computer at its
address (shown on its Network Startup screen).

The radio's screen and **Data Status** on the web page show:

- both ends;
- signal strength;
- the current rate;
- the traffic.

Engineering details (sync, FEC, counters) are under **Diagnostics**, which starts collapsed.

## What to expect

These are our measurements between two GD-77s on the bench at 50 mW; details in
[../results/RESULTS.md](../results/RESULTS.md).

| Traffic | Throughput |
|---|---|
| Web pages, text (compressible) | about 30–39 kbit/s |
| Random data (incompressible) | about 7–8.5 kbit/s |
| Ping | about 0.7 s round trip |

It's a slow link by today's standards, but it's real IP over a $50 handheld: enough for chat, email, small web
pages, APRS-like tracking or telemetry, and remote control.

## Limits

- **70 cm only.** On 2 m the radios can't deviate enough for these modes.
- **Point-to-point only: a hardware limit.** The radio's processor has 128 KB of RAM. Each end of a link needs about
  24 KB for it (a 128-frame resend window each way, the compressor and the burst being sent), which is what keeps
  the link near 35 kbit/s across the long gaps between turns. That RAM is already shared with SV voice, and less
  than 5 KB is free besides. An access point serving several stations would need a set per station. A cut-down
  multipoint mode (small windows, no compression) is possible on paper, but each station would get a fraction of an
  already slow link.
- **No voice while linked.** While the link runs, SV voice pauses on that radio. Set **Wireless Mode** to **Off** to
  use USB just for the web page.
