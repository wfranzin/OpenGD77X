#!/usr/bin/env python3
# SPDX-License-Identifier: MIT - Copyright (c) 2026 OpenGD77X contributors
"""Read-only backup of a radio's whole memory over its USB serial port: the external SPI flash (1 MB, factory
calibration included) and the EEPROM (64 KB), as two raw image files.

  python3 tools/radio_backup.py /dev/ttyACM0 my-gd77-20261202
      -> my-gd77-20261202_flash.bin, my-gd77-20261202_eeprom.bin, and their SHA-256 on the screen

The radio must run OpenGD77X or OpenGD77 (it uses their CPS read command; stock firmware does not answer it). It only
reads: nothing on the radio changes. It takes a few minutes. The serial port is usually /dev/ttyACM0 (ls /dev/ttyACM*);
without the udev rules in tools/linux/, run it with sudo.

These raw images are the safety copy to keep with the radio. To restore a radio's channels, settings and files, use
the web page's Backup Restore (its own backup file); the calibration files are restored from File Storage.
"""
import argparse, os, sys, termios, time, struct, hashlib

ACCESS = {"flash": (1, 0x100000), "eeprom": (2, 0x10000)}
CHUNK = 32

def open_port(path):
    fd = os.open(path, os.O_RDWR | os.O_NOCTTY)
    a = termios.tcgetattr(fd)
    a[0] = 0; a[1] = 0; a[3] = 0
    a[6][termios.VMIN] = 0; a[6][termios.VTIME] = 2
    termios.tcsetattr(fd, termios.TCSANOW, a)
    termios.tcflush(fd, termios.TCIOFLUSH)
    return fd

def read_chunk(fd, area, addr, n):
    for attempt in range(5):
        os.write(fd, b'R' + bytes([area]) + struct.pack('>IH', addr, n))
        buf = b''; t = time.time()
        while len(buf) < 3 + n and time.time() - t < 1.0:
            buf += os.read(fd, 64)
        if len(buf) >= 3 + n and buf[0:1] == b'R' and struct.unpack('>H', buf[1:3])[0] == n:
            return buf[3:3 + n]
        termios.tcflush(fd, termios.TCIOFLUSH)
        time.sleep(0.05)
    raise IOError(f"read failed at {addr:#x}")

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("port", help="the radio's serial port, e.g. /dev/ttyACM0")
    ap.add_argument("prefix", help="output file name prefix: <prefix>_flash.bin and <prefix>_eeprom.bin")
    a = ap.parse_args()
    for name in ACCESS:
        if os.path.exists(f"{a.prefix}_{name}.bin"):
            sys.exit(f"{a.prefix}_{name}.bin exists: choose another prefix (a backup is never overwritten)")
    try:
        fd = open_port(a.port)
    except OSError as e:
        sys.exit(f"cannot open {a.port}: {e.strerror} (is the radio plugged in and on? permission: sudo or tools/linux/)")
    prefix = a.prefix
    for name, (area, size) in ACCESS.items():
        data = bytearray(); t0 = time.time()
        for addr in range(0, size, CHUNK):
            data += read_chunk(fd, area, addr, CHUNK)
            if addr % 0x10000 == 0:
                print(f"  {name}: {addr // 1024} / {size // 1024} KB", flush=True)
        path = f"{prefix}_{name}.bin"
        with open(path, "wb") as f:
            f.write(data)
        print(f"{name}: {len(data)} bytes in {time.time() - t0:.0f}s  sha256 {hashlib.sha256(data).hexdigest()}  -> {path}", flush=True)
    os.close(fd)

if __name__ == "__main__":
    main()
