# Can 59F Lab use the FGTech installation to read a 59F?

**The files identify the likely Galletto profile. I found no documented way for 59F Lab to start a flash or ECU EEPROM read with a standard KKL.** This review covers the Fiat IAW 59F.M3 HW303, software `18080MZ` (1808-0MZ), part `55181132`.

## What matches the physical reads

The supplied `FGTech/auto.txt` lists three 59F entries. Each ID appears once. These numbers identify entries in the FGTech menu. The list gives no corresponding K-Line commands.

| Lines | ID | K-Line profile | Relevance to this ECU |
|---|---|---|---|
| 1054–1056 | 103 | ST10F168 / ST10F269, read/write, `320Kb` | Best match for the five 327,680-byte exports. The entry has no boot-mode label. |
| 1061–1065 | 106 | ST10, read/write, `328Kb`, boot-mode read | The [owner's boot dump](../bench/boot/README.md) has exactly 328 KiB. The extra 8 KiB include a 2 KiB EEPROM candidate. The listing gives no byte ranges. |
| 1069–1071 | 120 | Motorola with 29F200BB, read/write, `256Kb` | Different processor family. A 256 KiB payload on the HW303 does not imply a Motorola ECU. |

The owner supplied [five identical exports from two spares](../bench/spare2/README.md). The [passive recording](../bench/1808-0MZ-kline.md#coverage-of-the-long-recording) accounts for 262,144 received bytes plus 65,536 bytes of FF padding at file offsets `0x08000–0x17FFF`. The recordings do not establish which menu ID was selected. No additional capture is needed to verify that layout.

The three entries agree with the [earlier V54 screenshot](../analysis/motorcycle/README.md#galletto-v54-file-sizes). The supplied `galletto.iss` labels the installer **v53** on lines 2 and 9. The file version in `EOBD2.exe` is `3.0.0.0`. These labels cannot identify the exact release used for the bench sessions.

## What the software exposes

| Evidence | Finding |
|---|---|
| `fgtech_new_driver/fgtibus.inf`, lines 53 and 56 | The supplied Windows driver matches USB `0403:DAAD` on both architectures. The owner's KKL reports `0403:6001`. Replacing the working KKL driver or changing its USB identity would not supply a 59F read procedure. |
| `fgt2xx.dll`, `fgt2xx64.dll` and both `fgt2xx.lib` files | The same 79 `FT_` names appear in each. The [FTDI D2XX Programmer's Guide, version 1.4](https://www.ftdichip.cn/Support/Documents/ProgramGuides/D2XX_Programmer%27s_Guide%28FT_000071%29.pdf#page=41) describes `FT_Read` as a device byte read (§3.10). **`FT_ReadEE` and `FT_EE_Read` read the FTDI adapter's own EEPROM** (§§4.1 and 4.4). Neither returns the ECU's EEPROM. |
| `chk/Marelli59FST10.chk` and `Gcheck.dll` | The 222-byte file matches the [standalone upload](memory.md#fgtech-marelli59fst10chk) byte for byte. It sits among 151 `.chk` files. The DLL exports checksum functions. This supports a checksum-related role, but the file format and the specific DLL-to-file association remain unverified. |
| `multiROM.dll`, EOBD programs, help and setup material | The DLL exposes buffer and trace functions. No documented 59F read API, command line or J2534 provider was identified. Entry 106 refers to a PDF. No PDF was included in these ZIPs. |

## Archive checks

All four ZIPs passed member CRC checks. Counts exclude directories.

| Archive | Files | Uncompressed bytes |
|---|---:|---:|
| FGTech | 562 | 21,101,749 |
| User folder part 1 | 61 | 30,580,917 |
| User folder part 2 | 237 | 28,281,381 |
| User folder part 3 | 31 | 9,337,287 |
| Total | 891 | 89,301,334 |

The three parts contain 228 extensionless `demo*` files and 101 `user_*.bin` files. All 329 have distinct filenames and SHA-256 hashes. None matched any of the 35 archived firmware images. None contained the [spare export](../bench/1808-0MZ-fgtech.md) or its unpadded payload verbatim. The strings `IAW59FHW303`, `18080MZ`, `55181132` and `59FM3` occur in that payload and were absent in plain ASCII and UTF-16LE in the 329 files. These checks cannot identify the contents of proprietary containers or establish that the installation is complete.

The review used ZIP listings and contents, readable text, Windows version resources and public symbol tables. No FGTech code ran and no ECU session was opened. The software and user files remain private. The [read plan](memory.md#first-priority-for-59f-lab) still requires a supported way to start a fresh read and independent evidence for ECU EEPROM.
