# 03 Flashing

Tested on Linux (Ubuntu). The loader is plain Python with pyusb, so it should also run on Windows and macOS, but we
haven't tried; see the notes at the end.

## One-time setup (Linux)

```
sudo apt install python3-usb python3-urllib3 python3-numpy rtl-sdr   # rtl-sdr and numpy only for RF calibration
sudo cp tools/linux/99-opengd77x.rules /etc/udev/rules.d/           # optional: flash and calibrate without sudo
sudo udevadm control --reload && sudo udevadm trigger
sudo usermod -aG dialout $USER                                       # serial port access; log out and back in
```

Check the images first:

```
cd firmware && sha256sum -c SHA256SUMS && cd ..
```

## Put the radio in DFU (firmware-update) mode

Switch the radio off. Hold the button combination below, and switch it on while still holding. The screen stays
**blank** and the radio looks dead; that's DFU mode. Then plug in the USB programming cable.

| Radio | Buttons to hold while switching on |
|---|---|
| GD-77 | The two buttons below the PTT (SK1 and SK2) |
| DM-1801 | The same as the GD-77 |

Check that **exactly one** radio is in DFU mode:

```
lsusb | grep 15a2:0073
```

You should see one line. A second radio in DFU mode confuses the loader, and so does a radio left in its post-flash
state: unplug everything else.

## Flash

```
sudo tools/flash.sh GD-77   firmware/OpenGD77X-1.0-GD-77.bin
sudo tools/flash.sh DM-1801 firmware/OpenGD77X-1.0-DM-1801.bin
```

It takes about one minute and ends with `Firmware update complete`. The wrapper refuses to flash if:

- the image isn't for the model you named;
- there isn't exactly one radio in DFU mode;
- the loader didn't take its "FM only" path.

**Use `tools/flash.sh`, not the loader on its own.** The OpenGD77 loader remembers any official firmware file
you've used before. Given one, it merges the official DMR vocoder **over** OpenGD77X's code, and the result won't
run. The wrapper runs the loader with nothing remembered and checks the result.

## The first start

Switch the radio off and on. It shows **Initializing Flash**, **Initializing EEPROM**, **Loading Defaults** and
**Restarting Radio**, each with "Do Not Power Off" and a progress bar, and the red LED, for about 10 seconds, while it:

- makes a new random storage key (everything it saves from now on is encrypted with it);
- erases the old channels and settings;
- writes the Demo Zone;
- keeps the factory calibration and any calibration files (not after a Secure Start radio is reflashed: see below).

It then starts on channel 1: **SVW 445.900 L**. The power-on tone plays as it starts.

That's it. Next: [04-first-use.md](04-first-use.md). Flashing the same image again skips the setup. A different
image, including a newer OpenGD77X, runs setup again. On a radio with High Security's Secure Start on, flashing any
image destroys the storage key first: a forgotten unlock code costs the data, never the radio. The calibration
files are encrypted like everything else, so they go too: upload your saved copies afterwards ([02 Backup](02-backup.md)).

## Windows and macOS (untested)

- The bundled loader needs Python 3, `pyusb`, `urllib3` and a libusb backend.
- On Windows, the DFU device (`15a2:0073`) needs the WinUSB driver, which you can install with Zadig.
- Run the loader the way `tools/flash.sh` does, so it starts with an empty home folder and doesn't merge an official
  firmware:

  ```
  mkdir %TEMP%\empty-loader-home
  set USERPROFILE=%TEMP%\empty-loader-home
  python tools\loader\gd-77_firmware_loader.py -m GD-77 -f firmware\OpenGD77X-1.0-GD-77.bin
  ```

  On Windows, Python finds the home folder through `USERPROFILE`; on macOS, use `HOME=$(mktemp -d)` as on Linux.
  The output must say **"Flashing FM Only firmware"**. If it mentions an `.sgl` or a codec, stop and remove
  `.gd77firmwareloader.ini` from your home folder.
- **Don't use the CPS's firmware updater.** It may merge the vocoder too.
