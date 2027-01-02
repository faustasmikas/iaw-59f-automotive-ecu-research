# 59F.M3 HW303 boot-mode read · 1808-0MZ

**The 328 KiB file contains the entire known 320 KiB flash export followed by 8 KiB of additional data.** The extra block contains a diagnostic ID and operating history. The first 2 KiB are a strong ECU EEPROM candidate. The last 6 KiB contain only `FF`.

The owner supplied one boot-mode file named `ecu dump boot mode`. Hardware `IAW59FHW303`, family `59FM3`, software `18080MZ`, part `55181132`, ISO `0D 07 8F 19 91`. The ID and earlier diagnostic history point to spare 1. This file size agrees with the [328 KiB ST10 boot profile](../../docs/fgtech-installation.md). The file alone cannot establish the exact tool, selected menu number or physical chip markings.

## File layout

All offsets below are inclusive, relative to the uploaded file. They describe the file layout. Physical addresses and the number of bytes returned by the boot-mode transaction were not observed.

| Boot file interval | Bytes | Observation |
|---|---:|---|
| `00000–07FFF` | 32,768 | First flash range, identical to the earlier reads |
| `08000–17FFF` | 65,536 | All FF, same gap as the 320 KiB export |
| `18000–47FFF` | 196,608 | Remainder before the calibration region, including identity and checksum copies |
| `48000–4FFFF` | 32,768 | Entire final calibration region matches, including the [limiter thresholds](../../analysis/limiter/README.md) |
| `50000–507FF` | 2,048 | Candidate EEPROM interval with 1,433 non-FF bytes |
| `50800–51FFF` | 6,144 | Entirely FF. File padding and blank physical storage are indistinguishable here. |

## Flash verification

* Compared the first 327,680 bytes directly with all five prior exports, including [the first two](../1808-0MZ-fgtech.md), [the same-session read](../1808-0MZ-kline.md) and [both second-spare reads](../spare2/README.md). Each comparison returned zero differences. No byte swap, offset adjustment or checksum repair was needed.
* The known range sum is `7214`, inverse `8DEB`. Both stored pairs match at `47F86` and `47FB0`. These checks apply only to the 320 KiB prefix. They cannot validate the appended data.
* Omitting the 64 KiB FF gap reproduces the same 262,144-byte payload previously observed on K-Line. The boot file adds no new program or calibration bytes within the verified flash layout.
* Use the [existing 320 KiB BIN](../../firmware/59F/320KiB/IAW59F_M3_HW303_1808-0MZ_55181132.bin) with the [1808 XDF](../../calibration/HW303_1808/README.md) and [offline checksum tool](../../calibration/Checksum1808/README.md). Preserve the complete boot export separately. The existing corrector expects a 320 KiB file.

## What supports the EEPROM interpretation

The 61 bytes at `50050–5008C` match the complete [first spare diagnostic identification](../1808-0MZ.md), including its programming date. The same record appears in the first spare's Galletto ID reply. A second-spare reply agrees through the first 58 bytes and differs in the three date bytes. The entire record does not occur verbatim anywhere in the flash prefix.

A separate numeric field matches the nonzero odometer value reported by both AlfaOBD and MultiECUScan. The adjacent values are consistent with the previously reported programming count and distance at last programming. Those last two values are common and provide weaker evidence. No claim is made about factory originality or actual vehicle distance.

The [HW303 vendor listing and ST specification](../../docs/memory.md#io-terminal-on-hw303) support a 2,048-byte 95160 main array. The last non-FF byte here is at `505B5`. The uninterrupted run of 6,730 FF bytes starts **586 bytes before** the proposed 2 KiB boundary. There is no visible transition at `50800`. The chip capacity is a hypothesis for where to split, and the 8 KiB extension could also include tool-generated data. The original boot file is exactly recoverable by joining the flash prefix, the proposed 2 KiB interval and 6,144 FF bytes.

**Backup status.** One boot read establishes the contents of this file. A second independent read from the same ECU would test repeatability. A separately acquired 2,048-byte EEPROM read from the same ECU in the same state would be the strongest comparison for the proposed boundary. Neither an extracted copy of this file nor a read from another ECU provides that check. No restore was attempted.

## Reproduce the comparison

Run the [read-only checker](check.py) with Python 3.9 or later. It accepts a private boot file with the exact reference flash prefix. An optional second input can be another 328 KiB file or an independent 2 KiB read. It reports differences without printing vehicle-specific data. No ECU connection or dependencies are required.

```text
python3 bench/boot/check.py "ecu dump boot mode"
python3 bench/boot/check.py "ecu dump boot mode" "second read.bin"
python3 -B bench/boot/test_check.py
```

| Input or region | SHA-256 |
|---|---|
| Original boot export, 335,872 bytes | `c136fa574b9565c508a5b218c367b355587d6daef9433e5b9ebcadbfbf0a9a67` |
| Flash prefix, 327,680 bytes | `ad68c91d457697eb28afed0b93ad3a13a827a35f4dae95cc48202dbfd5857aa6` |
| Two flash ranges joined, 262,144 bytes | `c0972a703d3b736fb884102db6802b3a4849bd78d68522047688be97bcd0169a` |

The public copy consists of the already archived matching flash prefix. The original boot container and the whole 8 KiB extension stay private because they contain unit-specific data. Never use another ECU's appended bytes as a backup of this ECU.
