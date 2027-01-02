# ECU1 · 59F.M3 HW303 boot-mode reads · 1808-0MZ

For the other spare, see [ECU2 scans 1–4](ecu2.md). Keep ECU2 scans 1 and 2 as its baseline. The newly reported ECU2 scan 4 matches this unit’s incomplete scan 4 across all 335,872 bytes.

> [!WARNING]
> **Keep reads 1–3. Do not write scan 4.** The [post-write read](#readback-after-the-reported-rewrite) failed or stopped. A full-size file from that operation cannot verify the write or establish that the ECU is erased.

**The first three 328 KiB files each contain the known 320 KiB flash export followed by 8 KiB of additional data.** The extra block contains a diagnostic ID and operating history. The first 2 KiB are a strong ECU EEPROM candidate. The last 6 KiB contain only `FF`.

The first file was named `ecu dump boot mode`. The two further pre-write scans reproduce it exactly. Hardware `IAW59FHW303`, family `59FM3`, software `18080MZ`, part `55181132`, ISO `0D 07 8F 19 91`. The ID and earlier diagnostic history point to spare 1. This file size agrees with the [328 KiB ST10 boot profile](../../docs/fgtech-installation.md). The file alone cannot establish the exact tool, selected menu number or physical chip markings.

The [EEPROM study](eeprom.md) traces a 2,048-byte read loop, 25 retained records, fuel adaptation grids and diagnostic history in the 1808 firmware. Run the [record checker](records.py) alongside the file comparison below.

## English translation of the housing guide

[Download the English PDF](IAW_59F_Drilling_and_Opening_EN.pdf). This is a translation of the supplied Italian guide *Come eseguire il foro sulla ECU IAW 59F*. It retains all four pages, five photographs, measurements and warnings. Equipment labels and barcodes are masked in this public copy.

The source identifies the IAW 59F family without specifying a hardware revision or software version. The dimensions and contact location have not been independently verified for the project’s 59F.M3 HW303 1808-0MZ. The translation is separate from the owner's boot-read evidence.

Public PDF SHA-256 `02cbeb151ca4cbe8dc87cf112c3eeef5340695e3d82fbd1d4bb10cfbc6a2b49c`.

## File layout of reads 1–3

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

**Backup status.** Three matching reads establish repeatability for this exported layout. A separately acquired 2,048-byte EEPROM read in the same ECU state would help confirm the proposed boundary. Data from a different ECU or after a rewrite cannot validate the original EEPROM byte for byte.

## Readback after the reported rewrite

The owner reported selecting the **complete 328 KiB original in boot mode**. The programmer reported that writing completed. The subsequent read failed or stopped. All four files are 335,872 bytes, including that interrupted export. The [Galletto log review](galletto-logs.md) matches scans 2–4 to within two seconds and places an error-marked record between scans 3 and 4. The owner subsequently attempted more writes or recovery. Scan 4 predates these attempts. The logs do not establish which ranges were written, verified or returned in scan 4.

**Reads 1, 2 and 3 match at every byte.** All three pairwise comparisons give zero differences in flash, the possible EEPROM interval and the rest of the extension. The fourth file differs from each of these at 244,118 positions. The firmware and calibration have no relocated copy elsewhere in the fourth file.

| File interval, inclusive | Bytes | Changed in scan 4 | Observation |
|---|---:|---:|---|
| `00000–03FFF` | 16,384 | 0 | Exact match |
| `04000–07FFF` | 16,384 | 16,378 | Entirely FF |
| `08000–17FFF` | 65,536 | 0 | Expected FF gap in all four files |
| `18000–47FFF` | 196,608 | 194,402 | Entirely FF, including flash identity and both checksum pairs |
| `48000–4FFFF` | 32,768 | 32,035 | Entire calibration region is FF |
| `50000–5009F` | 160 | 27 | Contains the same basic diagnostic ID fields and changed metadata |
| `500A0–507FF` | 1,888 | 1,276 | Entirely FF |
| `50800–51FFF` | 6,144 | 0 | Entirely FF in all four files |

**Flash.** All 242,815 changed flash bytes became FF. Removing the usual 64 KiB gap from the comparison leaves 240 KiB of the 256 KiB expected flash payload entirely FF. The first 16 KiB match. Both checksum pairs are now `FF FF FF FF`. A checksum adjustment cannot replace missing program bytes.

**Extension.** The 2 KiB candidate has 1,303 differing bytes. Only 148 non-FF bytes remain, all within the first 160 bytes. The first 47 bytes of the ID record still match, including hardware, software, part, model and ISO code. The date field changed, and the possible programming count increased by one. This is consistent with a programming attempt. A recognizable ID in the extension cannot establish that the main application was programmed successfully.

**Interpretation.** The interrupted operation invalidates scan 4 as a verification read. The tool may have filled unreturned regions with FF. The first 16 KiB match does not establish a physical stopping address, and the extension differences cannot establish how much EEPROM changed. Preserve scan 4 separately. Avoid further writes and engine operation pending verification.

## What code 10 tells us

The owner reported `COM3 · ECU declined the request (code 10)` in 59F Lab after the rewrite. The Lab version, screen and raw post-write exchange were unavailable. In [Lab 0.11](../../lab/0.11/source/diagnostics.go), the code is hexadecimal. KWP2000 `0x10` means **general reject**. The [ID parser](../../lab/0.11/source/protocol.go) and [Fiat session parser](../../lab/0.11/source/session.go) check the response length, checksum and service before reporting this refusal. That is evidence of a reply. The message alone identifies neither the request nor the ECU's reason for rejecting it.

The [0.11 interface](../../lab/0.11/source/diagnostics.js) shows a stage in the detailed ID result. The shorter wording also fits a Live data error. In [Fiat live data](../../lab/0.11/source/fiat.go), a refusal can occur **after a successful ID**. An offline test of the 0.11 code reproduced the same error at each stage with and without KKL echo. These examples are simulated payloads. None has been attributed to this ECU's post-write session.

| Last request payload | Negative reply payload | What this would establish in the Fiat live sequence |
|---|---|---|
| `81` | `7F 81 10` | Start communication refused before the ID request |
| `21 80` | `7F 21 10` | Communication started, ID refused |
| `10 81` | `7F 10 10` | Lab already accepted the target ID, then the diagnostic session request failed |
| `21 57` (example) | `7F 21 10` | The ID and session succeeded, then a live record was refused |

**Save the existing result first.** In [Lab 0.11](../../lab/0.11/source/desk.html), use **Save trace JSON** for Live data (`59F-live.json`) or **Save ID JSON** for Detailed ID record (`59F-ID.json`). A new capture replaces the old result. The private communication trace shows the TX and RX lines. Match the refused service to the preceding request. Both ID and live records use service `21`. A successful ID has `61 80` followed by 61 record bytes. Keep full traces private.

**Verification.** If the trace is unavailable or inconclusive, end the programmer session, return the isolated bench ECU to normal startup with the programmer disconnected and use **Read ECU ID once** with the KKL. Save the result even on failure. For memory verification, obtain a completed, supported read-only comparison against the same ECU's original. For this export layout compare `00000–4FFFF` against the known 320 KiB prefix first, then evaluate the 8 KiB extension separately. A positive diagnostic ID alone cannot verify either memory.

## Additional 328 KiB file integrity check

**Exclude the additional BIN from recovery.** The owner supplied a file labelled as EEPROM alongside a separate reference archive. The BIN is 335,872 bytes and has the combined boot export layout. Its identity fields agree with 59F.M3 HW303, software `18080MZ`, Fiat `55181132`. The owner confirmed this is a modified copy of a previous read. It provides no new observation of the ECU after the [later recovery attempts](galletto-logs.md).

| Comparison with each of reads 1–3 | Result |
|---|---|
| 320 KiB flash section | 850 bytes differ. Every changed byte reads `FF` in the additional file. |
| Final 32 KiB of calibration within that flash section | Identical |
| 8 KiB extension including the proposed 2 KiB EEPROM interval | Identical at all 8,192 positions |
| [Project flash checksum test](../../calibration/Checksum1808/README.md#calculation) | Failed. Both stored copies still agree with the original, but the file's range sum differs. |

This differs from [scan 4](#readback-after-the-reported-rewrite), which had 242,815 changed flash bytes and 1,303 changed extension bytes. There is no evidence this specific edit was written to the ECU. The file comparison cannot establish any change in immobilizer behaviour. Changing a checksum cannot restore the differing bytes.

The RAR contained a photograph, a 17-byte description and a 2,048-byte data file. All three member CRCs passed. The 2,048-byte file differs from the proposed EEPROM data in the three backups, scan 4 and the additional BIN. The archive supplies no verified match to this particular unit. The public record excludes the private images, archive contents and unit-specific data.

## Reproduce the comparison

Run the [read-only checker](check.py) with Python 3.9 or later. Give the trusted pre-write file first. The program returns 0 for an accepted single reference or equal comparison, 1 for invalid input, and 2 for a difference. It checks either boot file for missing flash ranges. It identifies both known complete baselines by full-file hash. The first file must have the archived flash, consistent identifying fields and some non-FF data beyond the first 160 bytes of the extension. The last condition flags the pattern seen in ECU2 scan 3. It cannot certify physical memory coverage. An optional second input can be another 328 KiB file or an independent 2 KiB read. It reports differences without printing vehicle-specific data. No ECU connection or dependencies are required.

```text
python3 bench/boot/check.py "ecu dump boot mode"
python3 bench/boot/check.py "ecu dump boot mode" "eeprom scan 2"
python3 bench/boot/check.py "ecu dump boot mode" "eeprom scan 3"
python3 bench/boot/check.py "ecu dump boot mode" "eeprom scan 4 after rewrte"
python3 -B bench/boot/test_check.py
```

| Input or region | SHA-256 |
|---|---|
| Each of reads 1–3, 335,872 bytes | `c136fa574b9565c508a5b218c367b355587d6daef9433e5b9ebcadbfbf0a9a67` |
| Incomplete read 4, 335,872 bytes | `1fb5b445b8ab4c904784d91d08312d19a3dbf32dfa30720f657403193961036a` |
| Modified copy, 335,872 bytes, failed flash check | `42da333b435225d9715d4a3755237457951e7f056d0cd7b49ae6174ccb875221` |
| Reads 1–3 flash prefix, 327,680 bytes | `ad68c91d457697eb28afed0b93ad3a13a827a35f4dae95cc48202dbfd5857aa6` |
| Reads 1–3 flash ranges joined, 262,144 bytes | `c0972a703d3b736fb884102db6802b3a4849bd78d68522047688be97bcd0169a` |

The public copy consists of the already archived matching flash prefix. All four boot files and their extensions stay private because they contain unit-specific data. Never use another ECU's appended bytes as a backup of this ECU.
