# 09 Building From Source

The complete source of this release is `source/OpenGD77X-1.0-src.tar.gz`. It's the same tree the images in
`firmware/` were built from, and it holds **no** AMBE/DMR vocoder code or data.

## Toolchain

OpenGD77 requires, and OpenGD77X keeps, the compiler that ships with **NXP MCUXpresso IDE 24.12**: GCC 13.2.1 with
NXP's **redlib** C library. A stock `arm-none-eabi-gcc` with newlib builds the code, but the image no longer fits:
newlib's floating-point maths add about 45 KB, and the image already fills about 97 % of the program flash.

1. Download MCUXpresso IDE 24.12 for Linux from NXP. It's free with an NXP account. The file is
   `mcuxpressoide-24.12.148.x86_64.deb.bin`.
2. Either install it, or unpack only the compiler, without installing:

   ```
   sh mcuxpressoide-24.12.148.x86_64.deb.bin --noexec --target mcux-installer   # a Makeself archive: unpacks the .deb
   dpkg-deb -x mcux-installer/*.deb ~/toolchains/mcux-24.12/deb
   ```

   The compiler is then under
   `~/toolchains/mcux-24.12/deb/usr/local/mcuxpressoide-24.12.148/ide/plugins/com.nxp.mcuxpresso.tools.linux_*/tools`.
   Link it where the Makefile looks by default, and you can leave out `MCUX=` below:

   ```
   ln -s ~/toolchains/mcux-24.12/deb/usr/local/mcuxpressoide-24.12.148/ide/plugins/com.nxp.mcuxpresso.tools.linux_*/tools ~/toolchains/mcux-24.12/tools
   ```
3. Also needed: `make` and `python3` (the build turns the web pages into a C header).

## Build

```
tar xzf source/OpenGD77X-1.0-src.tar.gz
cd OpenGD77X-1.0-src/firmware
make -f Makefile.gnu RADIO=GD77   GITVER=0bb86af -j8
make -f Makefile.gnu RADIO=DM1801 GITVER=0bb86af -j8
```

The images are `build-GD77/firmware.bin` and `build-DM1801/firmware.bin`. Flash them with `tools/flash.sh` as in
[03-flashing.md](03-flashing.md).

- **There is one configuration:** analog FM, the USB network, the wireless bridge and SV voice. The source has no
  build switches to choose; OpenGD77's code for other radios and options has been removed.
- **`GITVER`:** the version shown on the radio and the web page. Inside a git checkout it's taken from git; the
  tarball has no git, so pass it. `0bb86af` is the commit the release images were built from.
- **`MCUX=<folder>`:** where the compiler is, if not in `~/toolchains/mcux-24.12/tools`: the folder that holds
  `bin/arm-none-eabi-gcc`.
- **`make -f Makefile.gnu RADIO=GD77 clean`** removes a radio's build folder. A change to the Makefile rebuilds
  everything by itself.

## Checking your build against ours

Built with the same `GITVER`, your image should match the released one in all but a few bytes (at most 8): the
build date and time.

```
cmp -l build-GD77/firmware.bin ../../firmware/OpenGD77X-1.0-GD-77.bin | wc -l    # expect 8 or fewer
```

## Tests on the PC

No radio needed; the PC's own `gcc`:

```
make -C firmware/tests check     # the link's coder, compressor and protocol, the modem framing, the callsign check,
                                 # DHCP/DNS, SHA-256/PBKDF2, and the storage encryption against a chip emulator
make -C tools/sv                 # the SV link simulator and a SILK decoder, from the firmware's own SV and SILK code
```

[tools/README.md](../../tools/README.md) describes every tool in the source tree, and
[docs/architecture.md](../architecture.md) explains how the firmware fits together.

## Where things are

| Path | What |
|---|---|
| `firmware/source/sv/` | SV voice: framing, convolutional code (`sv_fec.c`), the voice task (`sv_voice.c`), the mic self-test (`sv_miccal.c`), AES (`sv_aes.c`) |
| `firmware/source/glink/` | The link: Reed-Solomon, LZ compression, ARQ and rate profiles |
| `firmware/source/hamnet/` | USB network (NCM), lwIP glue, the web server (`portal.c`), file store, first boot, RF calibration (`rf_cal.c`), storage encryption and High Security (`secure_store.c`, `sha256.c`) |
| `firmware/source/lab/` | The HR-C6000 4FSK modem layer |
| `firmware/third_party/opus-silk/`, `firmware/third_party/lwip/` | SILK and lwIP |
| `firmware/tests/` | PC tests |
| `web/` | The web pages, built into the image by `tools/gen_webapps.py` |
| `tools/` | Flashing, backup, calibration and developer tools |
| `docs/` | This manual, the architecture, the SV and GLINK air formats, the encryption design, the SV simulation results |
| `FORK.md` | Why and how OpenGD77X forked from OpenGD77 |
