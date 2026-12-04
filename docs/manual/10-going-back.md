# 10 Going Back

OpenGD77X lives only in the radio's program flash. The bootloader and the factory calibration are never touched,
so going back is an ordinary firmware flash.

## Before you go: the encrypted storage

OpenGD77X encrypts everything it keeps on the radio's memory chips with a key only it can use. Another firmware
sees those areas as random data, so:

1. **If the radio held anything private, run Secure Erase first:** **Menu**, then **Radio Settings**, then **Memory &
   Reset**, then **Secure Erase**. The radio restarts with nothing on it but the demo channels.
2. **Right after flashing the other firmware, write your saved codeplug** with that firmware's CPS (see
   [02 Backup](02-backup.md)). Until then its channels, zones and contacts are garbage.
3. OpenGD77 users: load the voice prompts and the DMR ID database again if you use them.

The factory calibration, the radio's device info (model, serial number, band limits) and the start-up PIN setting
are kept unencrypted, so the other firmware starts with the right calibration and never asks for an unknown PIN.

## To OpenGD77

Follow OpenGD77's own instructions: their firmware loader or CPS, and their release. OpenGD77's normal procedure
merges the DMR vocoder from Radioddity's official firmware file on your own computer, so you need that file too.
Then write your codeplug back with the OpenGD77 CPS.

Use the **plain** OpenGD77 loader for this, not `tools/flash.sh`: the wrapper deliberately blocks the vocoder merge.

## To stock Radioddity / Baofeng firmware

Flash the official firmware with the manufacturer's firmware updater, the usual way. Then write your saved codeplug
with the manufacturer's CPS.

OpenGD77X's first start wiped the radio's EEPROM settings and the codeplug in its external flash, and what it saved
since is encrypted. The stock firmware shows nonsense channels until you write your codeplug.

## Removing only OpenGD77X's own data, while staying on OpenGD77X

| What | How |
|---|---|
| RF calibration | Web page: **File Storage**, then delete `rfcal.json` |
| Mic calibration | Radio: **Menu**, then **Radio Settings**, then **SV Settings**, then **Erase Mic Cal** |
| Channels, settings, files; the calibration files stay | Radio: **Menu**, then **Radio Settings**, then **Memory & Reset**, then **Factory Reset** |
| Everything, the calibration files too | Radio: **Menu**, then **Radio Settings**, then **Memory & Reset**, then **Secure Erase**. The factory calibration stays |
