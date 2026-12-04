#!/usr/bin/env python3
# SPDX-License-Identifier: MIT - Copyright (c) 2026 OpenGD77X contributors
"""OpenGD77X RF calibration with an RTL-SDR: our own modes only (glink 4800 / 8000 / 9600, and SVN / SVW on the same
symbol clocks). Writes rfcal.json to the radio (firmware source/hamnet/rf_cal.c reads it). The factory calibration is
never read or written. Deleting the file from the radio returns it to the built-in reference.

  sudo rfcal.py survey  [--tty /dev/ttyACM0] [--gain 15.7]       measure only (built-in reference), nothing written
  sudo rfcal.py write   [...]                                      measure, write rfcal.json, then check it on the air
  sudo rfcal.py check   [...]                                      measure with the radio's current file
  sudo rfcal.py carrier [...]                                      measure the carrier error, add it to the radio's file
  sudo rfcal.py quick   [--gain 12.5]                             ~1 minute: deviation at the 4 segment ends, carrier from
                                                                   the SDR clock timed by the last 'carrier' run, 6-burst check

sudo is only for the serial port and the SDR: with tools/linux/99-opengd77x.rules and the dialout group, run it as
yourself. First time with a new SDR: run 'carrier' once (it times the SDR's clock against NTP, ~12+ minutes, saved
to <--out>/sdr-clock.json); 'quick' reuses that timing. Needs rtl_tcp and rtl_test (package rtl-sdr) and numpy.

What it measures, per symbol clock and frequency: the outer 4FSK symbol deviation (RRC-matched, symbol-timed,
4-level clusters), symbol-level linearity (inner / outer, ideal 1/3), carrier offset relative to the SDR, 99 % occupied
bandwidth and adjacent-channel power. Frequencies: coarse 1 MHz steps over 430-450 MHz (never 435-438, the satellite
sub-band: the firmware refuses it too), then midpoints wherever interpolation misses the measurement by more than the
tolerance, so the table holds as many points as the radio needs and no more.

Air use: 50 mW (the radio's link power setting), bursts of ~0.6 s, listen-before-talk on the SDR before each burst,
station ID at the start, every 5 minutes and at the end. The link is off for the run; the radio restarts at the end.
The radio must be the only OpenGD77X on USB (the API is reached at --ip).
"""
import argparse, base64, json, os, re, select, socket, struct, subprocess, sys, termios, threading, time, tty, urllib.request
import numpy as np

RATES = {0: 4800, 3: 8000, 4: 9600}                  # symbol clock index -> Bd (labClockRate)
PROFILES = {0: (100, 0), 3: (100, 1), 4: (55, 1)}    # clk -> (operating deviation %, wide): gl_link.c glProfiles, SV
BUILTIN_REF = 60.0                                   # labTask.c LAB_MOD_REF
FS, OFF, DEC = 1_024_000, 250_000, 16                # SDR rate, tuning offset, decimation to 64 kS/s
FS2 = FS // DEC
SEGMENTS = [(430_025, 434_975), (438_025, 449_975)]  # kHz; the firmware's lab retune range (op 7)
SLOT_SYMBOLS = 144


# ---------------------------------------------------------------- radio: lab serial + HTTP API
def find_radio_ip():
    """the radio's web address, from this computer's address on the radio's USB network (Linux names it enx0077...,
    after the radio's MAC prefix): 192.168.77.1 in Captive Portal mode; in Ethernet Bridge mode the radio is the first
    address of the block of four this computer's address is in (computer .7 -> radio .6)"""
    try:
        out = subprocess.run(["ip", "-4", "-o", "addr"], capture_output=True, text=True).stdout
    except OSError:
        out = ""
    cands = []
    for line in out.splitlines():
        m = re.search(r"^\d+: (enx0077\S*)\s+inet (\d+\.\d+\.\d+)\.(\d+)/", line)
        if m:
            net, h = m.group(2), int(m.group(3))
            cands += [f"{net}.1", f"{net}.{(h - 2) // 4 * 4 + 2}"]
    for ip in cands:
        try:
            urllib.request.urlopen(f"http://{ip}/api/link", timeout=2).read()
            return ip
        except Exception:
            pass
    sys.exit("radio not found on a USB network (enx0077...): is it plugged in? Or give --ip (shown on the radio's "
             "Network Started status page)")


class Radio:
    def __init__(self, ttyp, ip, auth):
        self.fd = os.open(ttyp, os.O_RDWR | os.O_NOCTTY)
        tty.setraw(self.fd)
        termios.tcflush(self.fd, termios.TCIOFLUSH)
        self.ip = ip
        self.auth = "Basic " + base64.b64encode(auth.encode()).decode()

    def _rd(self, n, t=0.5):
        b, end = b"", time.time() + t
        while len(b) < n and time.time() < end:
            r, _, _ = select.select([self.fd], [], [], 0.02)
            if r:
                b += os.read(self.fd, n - len(b))
        return b

    def cmd(self, c, n=1):
        termios.tcflush(self.fd, termios.TCIFLUSH)
        os.write(self.fd, bytes(c))
        return self._rd(n)

    def op(self, op, a=0, b=0, c=0):
        # one register operation at a time: the radio drops a new one while the last is still waiting for the lab
        # task (it only answers "Y"), so leave it time to run
        if self.cmd([ord('Y'), op, a, b, c]) != b"Y":
            raise RuntimeError(f"radio did not answer lab op {op}")
        time.sleep(0.15)

    def modem(self, clk, dev, wide):
        if self.cmd([ord('X'), 6, clk, dev, wide, 0, 0, 0, 0, 0, 4]) != b"X":
            raise RuntimeError("radio did not answer the modem command")

    def show(self, pct, l1, l2=""):
        """the radio's calibration screen: progress and two lines of 19 characters"""
        f = lambda t: t.encode("ascii", "replace")[:19].ljust(19)
        try:
            self.cmd([ord('Z'), max(0, min(100, int(pct)))] + list(f(l1)) + list(f(l2)))
        except Exception:
            pass

    def tune(self, khz):
        self.op(7, (khz >> 16) & 255, (khz >> 8) & 255, khz & 255)

    def burst(self, frames):
        self.op(19, frames)

    def http(self, path, method="GET", body=None, hdr=None):
        rq = urllib.request.Request(f"http://{self.ip}{path}", data=body, method=method)
        rq.add_header("Authorization", self.auth)
        for k, v in (hdr or {}).items():
            rq.add_header(k, v)
        with urllib.request.urlopen(rq, timeout=10) as r:
            return r.read()

    def status(self):
        return json.loads(self.http("/api/link"))

    def upload(self, name, data):
        for off in range(0, len(data), 512):
            r = json.loads(self.http(f"/api/files?o={off}&t={len(data)}&n={name}", "PUT", data[off:off + 512],
                                     {"X-Hamnet": "1", "Content-Type": "application/octet-stream"}))
            if not r.get("ok"):
                raise RuntimeError(f"upload failed: {r}")

    def reboot(self):
        try:
            self.http("/api/reboot", "POST", b"", {"X-Hamnet": "1"})
        except Exception:
            pass


# ---------------------------------------------------------------- SDR: rtl_tcp, one stream for the whole run
class Sdr:
    def __init__(self, gain, ppm, port=12347):
        self.p = subprocess.Popen(["rtl_tcp", "-a", "127.0.0.1", "-p", str(port), "-s", str(FS), "-f", "430000000",
                                   "-g", str(gain), "-P", str(ppm)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(50):
            try:
                self.s = socket.create_connection(("127.0.0.1", port), timeout=1)
                break
            except OSError:
                time.sleep(0.1)
        else:
            raise RuntimeError("rtl_tcp did not start (SDR plugged in? another program using it?)")
        self.s.settimeout(None)
        hdr = self._recvn(12)
        if hdr[:4] != b"RTL0":
            raise RuntimeError("not an rtl_tcp stream")
        self.buf, self.lock, self.run = bytearray(), threading.Lock(), True
        self.n, self.T, self.N = 0, [], []          # samples delivered, and when (for the clock measurement)
        self.t0 = time.monotonic()
        threading.Thread(target=self._reader, daemon=True).start()

    def _recvn(self, n):
        b = b""
        while len(b) < n:
            b += self.s.recv(n - len(b))
        return b

    def _reader(self):
        while self.run:
            try:
                d = self.s.recv(65536)
            except OSError:
                break                                   # the server stopped (the end of the run)
            if not d:
                break
            self.n += len(d) // 2
            self.T.append(time.monotonic() - self.t0)
            self.N.append(self.n)
            with self.lock:
                self.buf += d
                if len(self.buf) > 40 * FS:              # never more than ~20 s held
                    del self.buf[:len(self.buf) - 20 * FS]

    def clock(self, window=5.0, skip=10.0):
        """the dongle's crystal error, ppm (+ = fast), and its standard error, from its sample count against the
        system clock (CLOCK_MONOTONIC: NTP-disciplined frequency). Samples arrive in USB bursts, so the arrival time
        jitters by tens of ms; the earliest arrival in each window (smallest lag behind the stream) is the one set by
        the USB clock, not by scheduling, and those points are fitted."""
        T, N = np.array(self.T), np.array(self.N, float)
        if len(T) < 100 or T[-1] - skip < 4 * window:
            return None, None
        lag = T - N / FS
        pts = []
        for w0 in np.arange(skip, T[-1] - window, window):
            k = np.flatnonzero((T >= w0) & (T < w0 + window))
            if len(k):
                i = k[np.argmin(lag[k])]
                pts.append((T[i], N[i]))
        P = np.array(pts)
        A = np.vstack([P[:, 0], np.ones(len(P))]).T
        (rate, c), *_ = np.linalg.lstsq(A, P[:, 1], rcond=None)
        res = P[:, 1] - A @ np.array([rate, c])
        se = np.sqrt(np.sum(res ** 2) / max(len(P) - 2, 1) / np.sum((P[:, 0] - P[:, 0].mean()) ** 2))
        return (rate / FS - 1) * 1e6, se / FS * 1e6

    def tune(self, hz):
        self.s.sendall(struct.pack(">BI", 1, int(hz)))
        time.sleep(0.25)
        self.flush()

    def flush(self):
        with self.lock:
            self.buf.clear()

    def take(self, seconds):
        need = int(seconds * FS) * 2
        end = time.time() + seconds + 3
        while time.time() < end:
            with self.lock:
                if len(self.buf) >= need:
                    raw = bytes(self.buf[:need])
                    del self.buf[:need]
                    break
            time.sleep(0.02)
        else:
            raise RuntimeError("SDR stream stalled")
        a = np.frombuffer(raw, np.uint8).astype(np.float32)
        clip = float(np.mean((a <= 1) | (a >= 254)))
        x = (a[0::2] - 127.4) / 128 + 1j * (a[1::2] - 127.4) / 128
        return x.astype(np.complex64), clip

    def close(self):
        self.run = False
        try:
            self.s.close()
        finally:
            self.p.terminate()
            try:
                self.p.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.p.kill()       # it can sit in a blocking USB call and miss SIGTERM; it must not keep the dongle


def sdr_identity():
    """what measured: the dongle, its tuner, and the rtl-sdr software"""
    info = {}
    try:
        p = subprocess.run(["rtl_test", "-t"], capture_output=True, text=True, timeout=10)
        out = p.stderr + p.stdout
        for line in out.splitlines():
            if line.strip().startswith("0:"):
                info["device"] = line.split(":", 1)[1].strip()
            if line.startswith("Found ") and "tuner" in line:
                info["tuner"] = line[6:].strip()
    except Exception:
        pass
    try:
        info["software"] = "rtl-sdr " + subprocess.run(["dpkg-query", "-W", "-f=${Version}", "rtl-sdr"],
                                                     capture_output=True, text=True).stdout.strip()
    except Exception:
        pass
    return info


# ---------------------------------------------------------------- signal analysis
def fftfilt(x, h):
    n = 1 << int(np.ceil(np.log2(len(x) + len(h))))
    y = np.fft.ifft(np.fft.fft(x, n) * np.fft.fft(h, n))[:len(x) + len(h) - 1]
    d = (len(h) - 1) // 2
    return y[d:d + len(x)]


def lowpass(cut, fs, taps=255):
    t = np.arange(taps) - (taps - 1) / 2
    h = np.sinc(2 * cut / fs * t) * np.hamming(taps)
    return h / h.sum()


def rrc(sps, alpha=0.2, span=24):
    t = (np.arange(int(span * sps) | 1) - (int(span * sps) | 1) // 2) / sps
    h = np.empty_like(t)
    for i, tt in enumerate(t):
        if abs(tt) < 1e-9:
            h[i] = 1 - alpha + 4 * alpha / np.pi
        elif abs(abs(tt) - 1 / (4 * alpha)) < 1e-9:
            h[i] = alpha / np.sqrt(2) * ((1 + 2 / np.pi) * np.sin(np.pi / (4 * alpha)) + (1 - 2 / np.pi) * np.cos(np.pi / (4 * alpha)))
        else:
            h[i] = (np.sin(np.pi * tt * (1 - alpha)) + 4 * alpha * tt * np.cos(np.pi * tt * (1 + alpha))) / (np.pi * tt * (1 - (4 * alpha * tt) ** 2))
    return h / h.sum()


def kmeans4(v):
    c = np.quantile(v, [0.125, 0.375, 0.625, 0.875])
    for _ in range(30):
        lab = np.argmin(np.abs(v[:, None] - c[None, :]), axis=1)
        nc = np.array([v[lab == k].mean() if np.any(lab == k) else c[k] for k in range(4)])
        if np.allclose(nc, c):
            break
        c = nc
    sd = np.array([v[lab == k].std() if np.sum(lab == k) > 2 else np.nan for k in range(4)])
    return np.sort(c), sd


H_LP = lowpass(16_000, FS)


def analyse(x, rate):
    """one capture -> dict, or None when no burst is in it"""
    n = np.arange(len(x))
    xb = x * np.exp(-2j * np.pi * OFF / FS * n).astype(np.complex64)
    y = fftfilt(xb, H_LP)[::DEC]
    p = np.abs(y) ** 2
    k = int(0.002 * FS2)
    env = np.convolve(p, np.ones(k) / k, mode="same")
    floor = np.percentile(env, 10)
    on = env > floor * 10 ** 1.5
    best, i = (0, 0), 0
    while i < len(on):                                   # the longest run above the floor
        if on[i]:
            j = i
            while j < len(on) and on[j]:
                j += 1
            if j - i > best[1] - best[0]:
                best = (i, j)
            i = j
        else:
            i += 1
    a, b = best
    if (b - a) < 0.25 * FS2:
        return None
    snr = 10 * np.log10(np.mean(p[a:b]) / floor)
    a2, b2 = a + int(0.05 * FS2), b - int(0.015 * FS2)  # past the lead-in and the preamble, before the ramp-down
    seg = y[a2:b2]
    f = np.angle(seg[1:] * np.conj(seg[:-1])) * FS2 / (2 * np.pi)
    sps = FS2 / rate
    fm = fftfilt(f.astype(np.complex64), rrc(sps)).real
    fm = fm[int(12 * sps):-int(12 * sps)]
    samples = []
    chunk = int(300 * sps)                               # timing per 300 symbols (the two clocks drift)
    for c0 in range(0, len(fm) - chunk // 2, chunk):
        part = fm[c0:c0 + chunk]
        nsym = int((len(part) - 2) / sps)
        if nsym < 50:
            continue
        bestv, bests = -1, None
        for ph in np.arange(0, 1, 1 / 32):
            t = (np.arange(nsym) + ph) * sps
            s = np.interp(t, np.arange(len(part)), part)
            v = np.var(s)
            if v > bestv:
                bestv, bests = v, s
        samples.append(bests)
    s = np.concatenate(samples)
    c, sd = kmeans4(s)
    outer, inner = (c[3] - c[0]) / 2, (c[2] - c[1]) / 2
    # spectrum of the burst (99 % occupied bandwidth, 25 kHz adjacent channels) at the full rate
    xa = xb[(a2 * DEC):(b2 * DEC)]
    nf = 8192
    w = np.hanning(nf)
    S = np.zeros(nf)
    m = 0
    for s0 in range(0, len(xa) - nf, nf // 2):
        S += np.abs(np.fft.fftshift(np.fft.fft(xa[s0:s0 + nf] * w))) ** 2
        m += 1
    fr = np.fft.fftshift(np.fft.fftfreq(nf, 1 / FS))
    ch = np.abs(fr) < 12_500
    tot = S[ch].sum()
    cs = np.cumsum(S[ch]) / tot
    obw = fr[ch][np.searchsorted(cs, 0.995)] - fr[ch][np.searchsorted(cs, 0.005)]
    up = S[(fr > 12_500) & (fr < 37_500)].sum() / tot
    dn = S[(fr < -12_500) & (fr > -37_500)].sum() / tot
    return dict(outer=float(outer), inner=float(inner), lin=float(inner / outer), offset=float(np.mean(c)),
                spread=float(np.nanmean(sd) / (2 * inner / 3 if inner > 0 else 1)), obw=float(obw),
                acp_up=float(10 * np.log10(up)), acp_dn=float(10 * np.log10(dn)), snr=float(snr),
                dur=float((b - a) / FS2), nsym=int(len(s)))


def channel_power(x):
    """power within +-8 kHz of the channel, for listen-before-talk"""
    n = np.arange(len(x))
    xb = x * np.exp(-2j * np.pi * OFF / FS * n).astype(np.complex64)
    y = fftfilt(xb, lowpass(8_000, FS))[::DEC]
    return float(np.mean(np.abs(y) ** 2))


# ---------------------------------------------------------------- the run
class Run:
    def __init__(self, a, radio, sdr):
        self.a, self.r, self.sdr = a, radio, sdr
        self.lastId = 0.0
        self.idle = []                                   # channel power with nobody on it (listen-before-talk)
        self.base_offset = None
        self.cur_clk = None
        self.log = []
        self.done, self.total, self.phase = 0, 1, ""

    def progress(self, m=None):
        if m is not None:
            self.done += 1
            l1 = f"{m['rate']}Bd {m['outer']:.0f}Hz"
            t = self.a.tgt.get(m['clk']) if hasattr(self.a, "tgt") else None
            if t:
                l1 += f" {(m['outer'] / t - 1) * 100:+.1f}%"
        else:
            l1 = ""
        self.r.show(100 * self.done / max(self.total, 1), l1, self.phase)

    def ident(self, force=False):
        if force or time.time() - self.lastId > 300:
            self.r.op(17)
            time.sleep(2.5)                              # the ID goes out before the next burst
            self.lastId = time.time()

    def clear_channel(self):
        for attempt in range(4):
            x, _ = self.sdr.take(0.08)
            pw = channel_power(x)
            if len(self.idle) < 5 or pw < np.median(self.idle) * 10:
                if len(self.idle) < 50:
                    self.idle.append(pw)
                return True
            print("    channel busy, waiting", flush=True)
            time.sleep(2)
            self.sdr.flush()
        return False

    def measure(self, khz, clk, dev=None, tries=3):
        dev0, wide = PROFILES[clk]
        dev = dev0 if dev is None else dev
        if self.cur_clk != (clk, dev):
            self.r.modem(clk, dev, wide)
            self.cur_clk = (clk, dev)
            time.sleep(0.3)
        rate = RATES[clk]
        frames = max(8, int(round(0.6 / (SLOT_SYMBOLS / rate))))
        for t in range(tries):
            self.ident()
            if not self.clear_channel():
                return None
            self.sdr.flush()
            self.r.burst(min(frames, 250))
            x, clip = self.sdr.take(frames * SLOT_SYMBOLS / rate + 0.6)
            m = analyse(x, rate)
            if m is None:
                print(f"    {khz / 1000:.4f} {rate}: no burst seen, again", flush=True)
                time.sleep(0.5)
                continue
            m.update(khz=khz, clk=clk, rate=rate, dev=dev, clip=clip)
            self.progress(m)
            if self.base_offset is None:
                self.base_offset = (m["offset"], khz)
            exp = self.base_offset[0] * khz / self.base_offset[1]
            if abs(m["offset"] - exp) > 2500:
                raise RuntimeError(f"burst {m['offset']:+.0f} Hz from where it should be at {khz} kHz: the radio is "
                                   "not on the frequency the tool asked for; stopping")
            if clip > 0.001:
                print(f"    SDR clipping {clip * 100:.2f} %: use a lower --gain", flush=True)
            self.log.append(m)
            return m
        return None

    def tune(self, khz):
        global OFF
        OFF = exact_offset(khz * 1000)                   # the SDR's own tuning error is zero there
        self.r.tune(khz)
        self.sdr.tune(khz * 1000 - OFF)
        time.sleep(0.1)


R820T_IF, R820T_GRID = 3_570_000, 28_125     # librtlsdr r82xx: LO = centre + IF; exact when (LO x 8) - N x 57.6 MHz is
                                              # whole 225 kHz steps, i.e. LO on a 28.125 kHz grid (70 cm, 28.8 MHz xtal)


def exact_offset(hz, want=250_000):
    """the tuning offset nearest want that puts the R820T's synthesizer on its exact grid. Its sigma-delta fraction is
    built from 57.6 MHz / 2^n steps after a truncation to whole kHz; off the grid the LO is off by up to ~+-150 Hz,
    measured 2026-12-02: one 447.000 MHz carrier read 404-599 Hz across 12 tunings, 593.7-596.0 Hz across 7 exact ones."""
    k = round((hz - want + R820T_IF) / R820T_GRID)
    return int(hz - (k * R820T_GRID - R820T_IF))


def coarse_plan(step):
    pts = []
    for lo, hi in SEGMENTS:
        f = lo
        while f < hi:
            pts.append(f)
            f = (f // step + 1) * step                   # whole MHz (with the default step)
        pts.append(hi)
    return sorted(set(pts))


def raster(khz):
    return int(round(khz / 25.0)) * 25                  # whole kHz on the 12.5 kHz raster: 25 kHz steps


def interp(pts, f):
    fs = sorted(pts)
    xs = np.array(fs, float)
    ys = np.array([pts[k] for k in fs], float)
    return float(np.interp(f, xs, ys))


def same_segment(f1, f2):
    return any(lo <= f1 <= hi and lo <= f2 <= hi for lo, hi in SEGMENTS)


def targets(a):
    t = {}
    for clk, rate in RATES.items():
        dev = PROFILES[clk][0]
        t[clk] = a.h * 1944.0 * rate / 4800 * dev / 100      # Hz, outer symbol, at the operating deviation
    for kv in (a.target or "").split(","):
        if kv:
            r, hz = kv.split("=")
            t[[c for c, rr in RATES.items() if rr == int(r)][0]] = float(hz)
    return t


def simplify(pts, tol):
    """fewest points whose interpolation stays within tol (relative) of every measured point; segment ends always kept"""
    fs = sorted(pts)
    keep = set()
    for lo, hi in SEGMENTS:
        inseg = [f for f in fs if lo <= f <= hi]
        if inseg:
            keep |= {inseg[0], inseg[-1]}
    while True:
        worst, wf = 0.0, None
        for f in fs:
            if f in keep:
                continue
            seg = [k for k in keep if same_segment(k, f)]
            e = abs(interp({k: pts[k] for k in seg}, f) / pts[f] - 1)
            if e > worst:
                worst, wf = e, f
        if wf is None or worst <= tol:
            return sorted(keep)
        keep.add(wf)


def reference_for(clk, dev, outer, target):
    """the calibration reference that puts the outer deviation on target: the measurement was made with the built-in
    reference's (truncated) register value, so Hz per register count = outer / reg"""
    reg = int(BUILTIN_REF * dev * RATES[clk] / 480000)
    want = target * reg / outer                          # register value for the target
    return want * 480000 / (dev * RATES[clk])


CARRIER_PLAN = [430025, 432500, 434975, 438025, 441000, 444000, 447000, 449975]
LO_STEP_HZ = 444_500_000     # the dongle's LO jumps ~82 Hz near here (2026-12-02 step test): use one side only


def clock_cache(out, ppm=None, se=None, minutes=None):
    """the last timed SDR clock (sdr-clock.json in the runs folder): written by carrier runs, read by quick ones"""
    p = os.path.join(out, "sdr-clock.json")
    if ppm is not None:
        json.dump({"ppm": ppm, "se": se, "minutes": minutes, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                   "tuned": "below the LO step (432 MHz region)"}, open(p, "w"))
        return None
    try:
        return json.load(open(p))
    except Exception:
        return None


def quick_carrier(a, m4800, stamp):
    """the carrier from the quick run's 4800 Bd bursts (calibration bypassed: the raw radio), with the cached clock"""
    ck = clock_cache(a.out)
    if not ck:
        print("carrier: no timed SDR clock yet (run 'carrier' once): carrier left as it was")
        return None
    pts = []
    for f, m in sorted(m4800.items()):
        lo = f * 1000 - exact_offset(f * 1000) + R820T_IF
        if lo < LO_STEP_HZ:
            pts.append((f, m["offset"] + f * 1000 * ck["ppm"] * 1e-6))
    if not pts:
        return None
    ppbs = [err / (f * 1000) * 1e9 for f, err in pts]
    ppb = float(np.median(ppbs))
    print(f"carrier: {ppb:+.0f} ppb ({ppb * 0.44:+.0f} Hz at 440 MHz) from {len(pts)} points, SDR clock {ck['ppm']:+.4f} ppm "
          f"timed {ck['utc']}", flush=True)
    return {"ppb": int(round(ppb)), "measured": stamp, "madeUtc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "mode": "quick", "reference": "SDR sample clock timed against NTP earlier (sdr-clock.json), TCXO",
            "sdrClockPpm": ck["ppm"], "sdrClockSePpm": ck.get("se"), "sdrClockUtc": ck["utc"],
            "sdrTuning": "R820T exact synthesizer grid, LO below the 444.5 MHz step",
            "points": [[f, round(e, 1)] for f, e in pts]}


def chrony_state():
    try:
        out = subprocess.run(["chronyc", "tracking"], capture_output=True, text=True, timeout=5).stdout
        return {l.split(":", 1)[0].strip(): l.split(":", 1)[1].strip() for l in out.splitlines() if ":" in l
                and l.split(":", 1)[0].strip() in ("Reference ID", "Stratum", "System time", "RMS offset", "Skew")}
    except Exception:
        return {}


def carrier_run(a, r, run, sdr, unit, uid, stamp, report):
    """the carrier: SDR clock first (receive only), then bursts at CARRIER_PLAN, forward and back"""
    try:
        doc = json.loads(r.http("/f/rfcal.json"))
    except Exception:
        raise RuntimeError("no rfcal.json on the radio: run 'write' first (the carrier goes into the same file)")
    if doc.get("uid") != uid:
        raise RuntimeError("the radio's rfcal.json is not this radio's")
    r.op(16, 0)                                          # measure on uncorrected tuning (the file is off meanwhile)
    clk = 0                                              # 4800 Bd: the narrowest burst, the steadiest estimate
    r.modem(clk, PROFILES[clk][0], PROFILES[clk][1])
    run.cur_clk = (clk, PROFILES[clk][0])
    # 1. the SDR's clock, receive only
    t_end = time.time() + a.clock_min * 60
    while True:
        e, se = sdr.clock()
        left = t_end - time.time()
        line = f"SDR {e:+.3f}ppm" if e is not None else "SDR clock..."
        r.show(max(0, 100 - 100 * left / (a.clock_min * 60)) * 0.5, line, f"Clock {max(left, 0) / 60:.1f} min" + (f" +-{se:.3f}" if se else ""))
        if left <= 0 and se is not None and se < a.clock_se:
            break
        if left < -a.clock_min * 60:
            raise RuntimeError(f"the SDR clock does not settle (+-{se} ppm): USB or system load?")
        time.sleep(5)
    print(f"SDR clock: {e:+.4f} ppm +- {se:.4f} after {sdr.T[-1] / 60:.1f} min", flush=True)
    e_quiet, se_quiet = e, se                            # listen-only: the burst analysis later delays the reader
    # self-test of the tuner grid: the same burst from two exact tunings must agree
    run.tune(CARRIER_PLAN[0])
    global OFF
    a1 = run.measure(CARRIER_PLAN[0], clk)
    OFF2 = OFF + R820T_GRID
    OFF = OFF2
    sdr.tune(CARRIER_PLAN[0] * 1000 - OFF)
    a2 = run.measure(CARRIER_PLAN[0], clk)
    if a1 and a2 and abs(a1["offset"] - a2["offset"]) > 5:
        raise RuntimeError(f"the SDR's tuner is not on the expected grid ({a1['offset']:+.1f} vs {a2['offset']:+.1f} Hz): "
                           "not an R820T with a 28.8 MHz crystal? carrier calibration needs it")
    print(f"tuner grid check: {a1['offset']:+.1f} / {a2['offset']:+.1f} Hz", flush=True)
    # 2. warm-up and the carrier, forward then back (a drift shows as a difference between the two)
    run.tune(CARRIER_PLAN[0])
    for _ in range(4):
        run.measure(CARRIER_PLAN[0], clk)
    raw = []
    order = CARRIER_PLAN + CARRIER_PLAN[::-1]
    for i, f in enumerate(order):
        run.phase = f"Carrier {i + 1}/{len(order)}"
        run.tune(f)
        m = run.measure(f, clk)
        if m:
            raw.append((f, m["offset"], sdr.T[-1]))
            r.show(50 + 40 * (i + 1) / len(order), f"{f / 1000:.3f} {m['offset']:+.0f}Hz", run.phase)
    e_all, se_all = sdr.clock()                          # over the whole run (for the record)
    e, se = e_quiet, max(se_quiet, 0.05)
    clock_cache(a.out, round(e, 4), round(se, 4), round(a.clock_min, 1))                 # the fit's own error is optimistic: 15-min halves agreed to ~0.06 ppm
    print(f"SDR clock: {e:+.4f} +- {se:.4f} ppm (listen-only); over the whole run {e_all:+.4f}", flush=True)
    pts = [(f, off + f * 1000 * e * 1e-6) for f, off, _ in raw]   # true error: measured + f x SDR error
    ppbs = np.array([err / (f * 1000) * 1e9 for f, err in pts])
    ppb = float(np.median(ppbs))
    resid = [err - f * 1000 * ppb * 1e-9 for f, err in pts]
    half = len(pts) // 2
    drift = float(np.mean(ppbs[half:]) - np.mean(ppbs[:half]))
    unc_hz = float(np.hypot(se * 440, np.std(resid)))
    print(f"carrier error: {ppb:+.0f} ppb ({ppb * 0.44:+.0f} Hz at 440 MHz); scatter {np.std(resid):.0f} Hz, "
          f"drift during the run {drift:+.0f} ppb, SDR clock +-{se * 440:.0f} Hz at 440 MHz")
    for (f, err), rr in zip(pts, resid):
        print(f"  {f / 1000:8.3f}  {err:+6.0f} Hz  (fit {rr:+4.0f})")
    doc["carrier"] = {"ppb": int(round(ppb)), "measured": stamp, "madeUtc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                      "reference": "SDR sample clock timed against the NTP-disciplined system clock (CLOCK_MONOTONIC)",
                      "sdrClockPpm": round(e, 4), "sdrClockSePpm": round(se, 4), "clockMinutes": round(a.clock_min, 1),
                      "sdrTuning": "R820T exact synthesizer grid (28.125 kHz at 70 cm)",
                      "ntp": chrony_state(), "uncertaintyHzAt440": round(unc_hz, 1), "driftPpb": round(drift, 1),
                      "points": [[f, round(err, 1)] for f, err in pts]}
    data = json.dumps(doc, separators=(",", ":")).encode()
    r.upload("rfcal.json", data)
    r.op(16, 1)
    st2 = r.status()["sys"]["rfcal"]
    print(f"written: radio says calibration {st2['state']}, carrier {st2.get('ppb')} ppb")
    if st2.get("ppb") != int(round(ppb)):
        raise RuntimeError("the radio did not take the carrier correction")
    # 3. check with the correction on
    chk = []
    for i, f in enumerate(CARRIER_PLAN):
        run.phase = f"Check {i + 1}/{len(CARRIER_PLAN)}"
        run.tune(f)
        m = run.measure(f, clk)
        if m:
            err = m["offset"] + f * 1000 * e * 1e-6
            chk.append(err)
            r.show(90 + 10 * (i + 1) / len(CARRIER_PLAN), f"{f / 1000:.3f} {err:+.0f}Hz", run.phase)
            print(f"  check {f / 1000:8.3f}: {err:+5.0f} Hz", flush=True)
    worst = max(abs(x) for x in chk) if chk else None
    print(f"carrier with the correction: {np.mean(chk):+.0f} Hz mean, worst {worst:.0f} Hz "
          f"(synthesizer step 62.5 Hz: +-31 Hz; SDR clock +-{se * 440:.0f} Hz)")
    r.show(100, f"Worst {worst:.0f}Hz", "Carrier done")
    report["carrier"] = doc["carrier"]
    report["carrierCheck"] = chk


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["survey", "write", "check", "carrier", "quick"],
                    help="quick: ~1 minute alignment (57 s measured): deviation at the 4 segment ends (straight lines between), the carrier "
                    "from those bursts with the last timed SDR clock (sdr-clock.json in --out), a 6-burst check")
    ap.add_argument("--clock-min", type=float, default=12, help="carrier: minutes of SDR clock measurement (at least)")
    ap.add_argument("--clock-se", type=float, default=0.03, help="carrier: stop timing the SDR clock once its "
                    "uncertainty is below this, ppm")
    ap.add_argument("--tty", default="/dev/ttyACM0", help="the radio's serial port (default /dev/ttyACM0)")
    ap.add_argument("--ip", help="the radio's web address, for reading and writing rfcal.json (default: found on the "
                    "radio's USB network)")
    ap.add_argument("--auth", default="admin:admin", help="the radio's admin sign-in, user:password (default admin:admin)")
    ap.add_argument("--gain", type=float, default=15.7, help="SDR gain, dB (keep clipping at 0)")
    ap.add_argument("--ppm", type=int, default=0, help="SDR frequency correction (only affects the offset figures)")
    ap.add_argument("--step", type=int, default=1000, help="coarse step, kHz")
    ap.add_argument("--tol", type=float, default=0.01, help="interpolation tolerance, relative (default 1 %%)")
    ap.add_argument("--h", type=float, default=1.0, help="target scale: 1.0 = DMR's deviation (1944 Hz outer at 4800 Bd), "
                    "scaled with the symbol rate and the profile's deviation %%")
    ap.add_argument("--target", help="explicit outer deviation targets at the operating points, Hz: 4800=1944,9600=2138")
    ap.add_argument("--freqs", help="comma-separated kHz list instead of the band plan")
    ap.add_argument("--sdr-name", help="what the SDR is, for the file's record (e.g. 'RTL-SDR Blog v2, 1 ppm TCXO')")
    ap.add_argument("--out", default=".", help="where to keep the run's report and the backup of an old file")
    ap.add_argument("--from", dest="src", help="write: use the measurements of an earlier survey/write report "
                    "(same radio) instead of sweeping again; the on-air check still runs")
    a = ap.parse_args()

    r = Radio(a.tty, a.ip or find_radio_ip(), a.auth)
    st = r.status()
    sysd = st.get("sys", {})
    if "rfcal" not in sysd:
        sys.exit("this firmware has no RF calibration support (no sys.rfcal in /api/link)")
    unit = sysd["rfcal"]["unit"]
    uid = sysd["rfcal"].get("uid", "")
    if len(uid) != 32:
        sys.exit("this firmware does not report the chip ID (sys.rfcal.uid): update it first")
    stamp = time.strftime("%Y%m%d-%H%M%S")
    print(f"radio {unit}, firmware {st.get('fw')}, calibration now: {sysd['rfcal']['state']}")
    if sysd["rfcal"]["state"] != "built-in":
        try:
            old = r.http("/f/rfcal.json")
            bp = os.path.join(a.out, f"rfcal-{unit}-{stamp}-previous.json")
            open(bp, "wb").write(old)
            print(f"previous file kept in {bp}")
        except Exception as e:
            print(f"(could not read the previous file: {e})")

    sdr_info = sdr_identity()
    sdr = Sdr(a.gain, a.ppm)
    run = Run(a, r, sdr)
    tgt = targets(a)
    a.tgt = tgt
    report = {"unit": unit, "uid": uid, "fw": st.get("fw"), "action": a.action, "start": stamp, "gain": a.gain, "targets": {RATES[c]: v for c, v in tgt.items()}}
    try:
        r.op(16, 0 if a.action != "check" else 1)    # measure on the built-in reference (or the file, for check)
        r.op(18)                                     # the link's logic stops; the modem stays on for us
        run.phase = "Starting"
        run.progress()
        time.sleep(1.5)
        bs = r.status()["br"]["state"]
        if bs == 5:
            raise RuntimeError("the radio is in Captive Portal mode (off the air): choose Ethernet Bridge on its web "
                               "page (Network Settings) and Apply, then run this again")
        if bs != 3:
            raise RuntimeError("the link is not running on this radio (USB network up, Wireless Mode not Off?)")
        clk0 = 0
        r.modem(clk0, PROFILES[clk0][0], PROFILES[clk0][1])
        run.cur_clk = (clk0, PROFILES[clk0][0])
        time.sleep(1.0)
        r.op(5, 4)                                   # lead-in: 4 idle slots
        first = int(a.freqs.split(",")[0]) if a.freqs else SEGMENTS[0][0]
        run.tune(first)
        run.ident(force=True)

        plan = [int(f) for f in a.freqs.split(",")] if a.freqs else coarse_plan(a.step)
        run.total = 9 + 3 * len(plan) + (12 if not a.freqs else 0) + (24 if a.action == "write" else 0)
        if a.action == "quick":
            plan = [lo for lo, hi in SEGMENTS for lo in (lo, hi)]   # both ends of each segment
            plan = sorted(set(raster(f) for f in plan))
            run.total = 3 * len(plan) + 6
        src = json.load(open(a.src)) if a.src else None
        if src is not None and (src.get("unit") != unit or src.get("uid", uid) != uid):
            raise RuntimeError(f"{a.src} was measured on {src.get('unit')}, not this radio ({unit})")
        # measurement repeatability: the same point three times per clock
        run.phase = "Repeatability"
        noise = {}
        for clk in (RATES if (src is None and a.action not in ("carrier", "quick")) else []):
            v = [run.measure(first, clk)["outer"] for _ in range(3)]
            noise[clk] = float(np.std(v) / np.mean(v))
            print(f"  repeatability {RATES[clk]} Bd: {np.mean(v):.0f} Hz +- {noise[clk] * 100:.2f} %", flush=True)
        if a.action == "carrier":
            plan, noise = [], {c: 0.0 for c in RATES}
            run.total = 1
        elif a.action == "quick":
            noise = {c: 0.002 for c in RATES}             # the survey's measured repeatability: 0.02-0.17 %
        elif src is not None:
            noise = {c: src["repeatability"][str(RATES[c])] for c in RATES}
            plan = []
            run.total = 24
        report["repeatability"] = {RATES[c]: v for c, v in noise.items()}

        meas = {clk: {} for clk in RATES}              # clk -> {kHz: outer Hz}
        allm = {clk: {} for clk in RATES}

        def visit(f):
            run.tune(f)
            line, off = [], None
            for clk in RATES:
                m = run.measure(f, clk)
                if m is None:
                    line.append(f"{RATES[clk]}: skipped")
                    continue
                meas[clk][f] = m["outer"]
                allm[clk][f] = m
                off = m["offset"]
                line.append(f"{RATES[clk]} {m['outer']:6.0f} Hz lin {m['lin']:.3f} obw {m['obw'] / 1000:4.1f}k "
                            f"acp {max(m['acp_up'], m['acp_dn']):5.1f}")
            print(f"  {f / 1000:8.4f}  " + " | ".join(line) + (f" | off {off:+5.0f} Hz" if off is not None else ""), flush=True)

        print("coarse sweep:")
        for i, f in enumerate(plan):
            run.phase = f"Sweep {i + 1}/{len(plan)}"
            visit(f)
        if src is not None:
            for clk in RATES:
                for f, m in src["measured"][str(RATES[clk])].items():
                    meas[clk][int(f)] = m["outer"]
                    allm[clk][int(f)] = m
            print(f"measurements from {a.src}: {sum(len(v) for v in meas.values())} points")
        elif not a.freqs and a.action not in ("carrier", "quick"):
            print("refining:")
            run.phase = "Refining"
            for _ in range(4):                       # midpoints where the straight line misses
                added = False
                for clk in RATES:
                    tol = max(a.tol, 3 * noise[clk])
                    fs = sorted(meas[clk])
                    for f1, f2 in zip(fs, fs[1:]):
                        if not same_segment(f1, f2) or (f2 - f1) < 250:
                            continue
                        mid = raster((f1 + f2) / 2)
                        if mid in meas[clk]:
                            continue
                        run.tune(mid)
                        m = run.measure(mid, clk)
                        if m is None:
                            continue
                        meas[clk][mid] = m["outer"]
                        allm[clk][mid] = m
                        err = abs(interp({f1: meas[clk][f1], f2: meas[clk][f2]}, mid) / m["outer"] - 1)
                        if err > tol:
                            added = True
                            print(f"  {mid / 1000:8.4f}  {RATES[clk]}: {m['outer']:.0f} Hz, line missed by {err * 100:.1f} %", flush=True)
                if not added:
                    break
        if a.action != "carrier":
            report["measured"] = {RATES[c]: {str(f): allm[c][f] for f in sorted(allm[c])} for c in RATES}

        if a.action == "carrier":
            carrier_run(a, r, run, sdr, unit, uid, stamp, report)
        elif a.action in ("write", "quick"):
            mod = {}
            for clk in RATES:
                dev = PROFILES[clk][0]
                refs = {f: reference_for(clk, dev, o, tgt[clk]) for f, o in meas[clk].items()}
                keep = simplify(refs, max(a.tol, 3 * noise[clk]) / 2)
                mod[str(RATES[clk])] = [[f, round(refs[f], 3)] for f in keep]
                print(f"  {RATES[clk]} Bd: {len(meas[clk])} measured, {len(keep)} kept, reference {min(refs.values()):.2f}"
                      f"-{max(refs.values()):.2f} (built-in {BUILTIN_REF:.0f})")
            meas_from = src["start"] if src is not None else stamp
            span = {str(RATES[c]): [min(meas[c]), max(meas[c])] for c in RATES}
            doc = {"format": "ogx-rfcal-1",
                   # identity: the radio only uses a file whose uid is its own chip ID
                   "uid": uid, "unit": unit, "model": unit.split("-")[0], "fw": st.get("fw"),
                   "made": time.strftime("%Y-%m-%d"), "measured": meas_from,
                   "madeUtc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                   "tool": "rfcal.py 1",
                   "sdr": dict(sdr_info, gain=a.gain, ppm=a.ppm, rate=FS, **({"name": a.sdr_name} if a.sdr_name else {})),
                   "conditions": {"power": st.get("cfg", {}).get("power"), "batV": sysd.get("batV10", 0) / 10,
                                  "tempC": sysd.get("tempC10", 0) / 10},
                   "method": {"quantity": "outer 4FSK symbol deviation, RRC (a 0.2) matched, symbol-timed, 4-level "
                                          "clusters", "target": "DMR 1944 Hz x (Bd / 4800) x profile deviation %"
                                          if not a.target else "explicit", "h": a.h, "tolerance": a.tol,
                              "repeatability": {str(RATES[c]): round(v, 5) for c, v in noise.items()},
                              "rangeKhz": span, "excluded": "435000-438000 (satellite sub-band)"},
                   "target": {str(RATES[c]): round(v, 1) for c, v in tgt.items()},
                   "profiles": {str(RATES[c]): {"dev": PROFILES[c][0], "wide": PROFILES[c][1]} for c in RATES},
                   "mod": mod}
            try:
                prev = json.loads(r.http("/f/rfcal.json"))
                if prev.get("uid") == uid and "carrier" in prev:
                    doc["carrier"] = prev["carrier"]       # the carrier calibration stays
            except Exception:
                pass
            if a.action == "quick":
                doc["method"]["mode"] = "quick: segment ends only, no repeatability or refining pass"
                c = quick_carrier(a, allm[0], stamp)
                if c:
                    doc["carrier"] = c
            data = json.dumps(doc, separators=(",", ":")).encode()
            run.phase = "Writing file"
            run.progress()
            r.upload("rfcal.json", data)
            report["file"] = doc
            r.op(16, 1)
            st2 = r.status()["sys"]["rfcal"]
            print(f"written: {len(data)} bytes, radio says calibration {st2['state']} ({st2['pts']} points)")
            if st2["state"] != "file":
                raise RuntimeError("the radio did not take the file")
            # check on the air: between the kept points, where an error would show
            print("check with the file:")
            run.phase = "Checking file"
            chk = []
            for clk in RATES:
                fs = sorted(meas[clk])
                probe = sorted(set([fs[0], fs[-1]] + [raster((x + y) / 2) for x, y in zip(fs[::3], fs[1::3]) if same_segment(x, y)]))[:8]
                if a.action == "quick":
                    probe = [raster((lo + hi) / 2) for lo, hi in SEGMENTS]   # mid-segment: where a straight line errs most
                for f in probe:
                    run.tune(f)
                    m = run.measure(f, clk)
                    if m:
                        e = m["outer"] / tgt[clk] - 1
                        chk.append(e)
                        print(f"  {f / 1000:8.4f} {RATES[clk]}: {m['outer']:6.0f} Hz (target {tgt[clk]:.0f}, {e * 100:+.1f} %) "
                              f"obw {m['obw'] / 1000:.1f}k acp {max(m['acp_up'], m['acp_dn']):.1f}", flush=True)
            if chk:
                print(f"worst error with the file: {max(abs(e) for e in chk) * 100:.1f} %")
                run.done = run.total
                r.show(100, f"Worst {max(abs(e) for e in chk) * 100:.1f}%", "Calibrated")
            report["check"] = chk
        elif a.action == "check":
            for clk in RATES:
                errs = [allm[clk][f]["outer"] / tgt[clk] - 1 for f in allm[clk]]
                if errs:
                    print(f"  {RATES[clk]} Bd: error {min(errs) * 100:+.1f} .. {max(errs) * 100:+.1f} %")
        if a.action != "write":
            run.done = run.total
            r.show(100, "", "Done")
        run.ident(force=True)
    finally:
        rp = os.path.join(a.out, f"rfcal-{unit}-{stamp}-{a.action}.json")
        report["log"] = run.log
        with open(rp, "w") as fh:
            json.dump(report, fh, indent=1, default=float)
        print(f"report: {rp}")
        sdr.close()
        r.reboot()                                   # the link starts again from scratch
        print("radio restarting")


if __name__ == "__main__":
    main()
