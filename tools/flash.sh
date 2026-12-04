#!/bin/sh
# SPDX-License-Identifier: MIT - Copyright (c) 2026 OpenGD77X contributors
# Flash OpenGD77X to a GD-77 or DM-1801 that is in firmware-update mode (DFU).
#
#   tools/flash.sh GD-77   firmware/OpenGD77X-<version>-GD-77.bin
#   tools/flash.sh DM-1801 firmware/OpenGD77X-<version>-DM-1801.bin
#
# Put the radio in DFU (firmware-update) mode first: radio off, hold its update button combination (docs/manual/03-flashing.md),
# switch on. The screen stays blank; that is normal. Exactly ONE radio may be in DFU mode while this runs.
#
# Why this wrapper and not the OpenGD77 loader on its own: OpenGD77X images have no AMBE (DMR) vocoder. The loader
# remembers an official firmware file (.sgl) from earlier use in ~/.gd77firmwareloader.ini and, when it finds one,
# merges the official vocoder over our image: the official bytes would land on top of OpenGD77X's own code. This
# wrapper runs the loader with an empty home folder (nothing remembered) and checks it took the "FM Only" path.
#
# Needs: python3 with pyusb and urllib3 (pip install -r tools/requirements.txt). Run as root (sudo) unless
# tools/linux/99-opengd77x.rules is installed.
set -e
MODEL="$1"
BIN="$2"
case "$MODEL" in
	GD-77|DM-1801) ;;
	*) echo "usage: $0 GD-77|DM-1801 <firmware .bin>"; exit 1 ;;
esac
[ -f "$BIN" ] || { echo "no firmware file: $BIN"; exit 1; }
BIN=$(readlink -f "$BIN")
HERE=$(dirname "$(readlink -f "$0")")
LOADER="$HERE/loader/gd-77_firmware_loader.py"

# the image must be for this model: another model's image uses the wrong flash layout and calibration
grep -q -a "$MODEL" "$BIN" || { echo "$BIN is not a $MODEL image"; exit 1; }
grep -q -a "OpenGD77X" "$BIN" || { echo "$BIN is not an OpenGD77X image"; exit 1; }

# exactly one radio in DFU mode (a second one, or a radio left in its post-flash state, confuses the loader)
if command -v lsusb >/dev/null 2>&1; then
	N=$(lsusb | grep -c '15a2:0073' || true)
	[ "$N" = "1" ] || { echo "found $N radios in DFU mode (15a2:0073): need exactly one"; exit 1; }
fi

EMPTY=$(mktemp -d)
trap 'rm -rf "$EMPTY"' EXIT
cd "$(dirname "$LOADER")"
echo "Flashing $MODEL with $(basename "$BIN") - do not unplug or switch off (about 1 minute)"
OUT=$(HOME="$EMPTY" timeout 300 python3 "$LOADER" -m "$MODEL" -f "$BIN" 2>&1) || { echo "$OUT" | tail -5; exit 1; }
echo "$OUT" | grep -q "Flashing FM Only firmware" || { echo "the loader did not take the FM-only path: stop and check"; echo "$OUT" | tail -5; exit 1; }
echo "$OUT" | tail -c 120
echo
echo "Done. Switch the radio off and on. The first start takes about 10 seconds ('Initializing Flash', 'Initializing EEPROM', 'Loading Defaults', 'Restarting Radio')."
