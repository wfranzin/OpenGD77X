# 02 Backup

There are three things worth keeping, at different times.

## 1. Before flashing: your codeplug

Read your radio with the CPS you normally use (Radioddity's or OpenGD77's) and save the codeplug file. OpenGD77X's
first start replaces your channels, so this file is how you get them back later.

The factory calibration doesn't need a backup for OpenGD77X's sake, because nothing in OpenGD77X writes it. If you
already use OpenGD77, its CPS can also back up the whole radio, calibration included. It's worth doing once anyway.

## 2. Right after flashing: the whole radio

Once OpenGD77X is running, back up the radio's complete memory: the external flash (1 MB, including the factory
calibration) and the EEPROM (64 KB). Do it once per radio and keep the files with the radio's serial number.

**From the web page** (any computer with a browser):

1. Plug the radio into USB. On a new radio the page opens by itself; otherwise open **http://192.168.77.1** (see
   [04-first-use.md](04-first-use.md)).
2. Sign in as `admin` / `admin`.
3. Go to **System**, then **Backup Restore**, then **Download Backup**.

**From the command line** (Linux):

```
python3 tools/radio_backup.py /dev/ttyACM0 my-gd77-$(date +%Y%m%d)
```

This writes `my-gd77-<date>_flash.bin` and `my-gd77-<date>_eeprom.bin` and prints their SHA-256. It only reads,
never writes. It takes a few minutes. The radio's serial port is usually `/dev/ttyACM0` (check `ls /dev/ttyACM*`).
Without the udev rules in `tools/linux/`, run it with `sudo`.

**A backup is not encrypted.** The radio's storage is (see [the encryption design](../encryption-design.md)), but
the radio decrypts what it sends, so the file holds your channels, SV voice keys and logins in the clear. Keep it
somewhere safe. The radio's own storage key is never in a backup: restoring re-encrypts everything with the key of
the radio it goes to. With High Security's Secure Start on, a backup only works once the radio has been unlocked.

## 3. After calibrating: the calibration files

RF calibration and Mic Cal each leave a small file on the radio, `rfcal.json` and `miccal.json`. Download both from
**System**, then **File Storage**. Each one belongs to one radio: it carries that radio's chip ID, and any other
radio ignores it.

## Restoring

| What | How |
|---|---|
| Calibration files after a Secure Erase, a duress wipe or a Secure Start reflash | **File Storage**, then upload `rfcal.json` and `miccal.json`. They take effect at once (a Factory Reset or a reflash keeps them) |
| Whole radio (channels, settings, files) | **Backup Restore**, then **Restore**, using a backup from the same model. The radio restarts. It never overwrites the calibration or the radio's own settings |
| Your old codeplug | Only with the firmware it came from: see [10-going-back.md](10-going-back.md) |
