# ECU2 four-file comparison · IAW 59F.M3 HW303 · 1808-0MZ

**Preserve ECU2 scans 1 and 2 as the baseline for this spare.** They match at every byte. Scan 3 still has the expected flash but a substantially different extension. The owner confirmed that scan 4 was a fresh read of the second spare. It reproduces [ECU1's incomplete scan 4](README.md#readback-after-the-reported-rewrite) exactly, including the extension. Keep scans 3 and 4 for diagnosis only.

The owner described a baseline read followed by a trial write of the first ECU's flash on a different physical ECU. Scan numbers follow the filenames. The unnumbered file is scan 1. The files alone cannot identify the precise write input, selected memory ranges, intervening operations or programmer status. The previous [Galletto logs](galletto-logs.md) have not been attributed to this new sequence.

## What changed

Each file is 335,872 bytes (328 KiB). The [comparison CSV](ecu2-comparison.csv) counts unequal byte positions in all six ECU2 pairs and eight comparisons against the earlier spare. The flash column includes the usual 64 KiB FF gap. The extension consists of a proposed 2 KiB EEPROM interval and 6 KiB of possible padding.

| ECU2 scan | Flash differences from scan 1 | Differences in first 2 KiB of extension | Non-FF bytes in that 2 KiB | Final 6 KiB |
|---|---:|---:|---:|---|
| 1 | 0 | 0 | 1,369 | All FF |
| 2 | 0 | 0 | 1,369 | All FF |
| 3 | 0 | 1,254 | 148 | All FF |
| 4 | 242,815 | 1,267 | 148 | All FF |

**Scans 1 and 2.** Their embedded 61-byte diagnostic record matches the earlier [second-spare K-Line capture A](../spare2/README.md#kkl-evidence) in full. Compared with ECU1's three matching original files, all 488 differences are in the proposed EEPROM interval. The two spares share their hardware and software identifiers, Fiat number 55181132, flash and calibration. Keep their individual backups separate.

**Scan 3.** Its complete 320 KiB flash prefix matches scans 1 and 2, the five earlier exports and both independent reconstructions from the second spare's K-Line recordings. All three ECU2 files have the reference sum and inverse `7214 / 8DEB` in both stored copies. The flash already matched before the test, so the apparent match cannot distinguish a successful write from no change.

The first 58 diagnostic ID bytes match both original spares. All three programming-date bytes now match ECU1's original, so the entire 61-byte record agrees with ECU1. The rest of the extension still differs from ECU1's original at **1,286 positions**. All bytes beyond the first 160 in scan 3's extension are FF. The ID match does not establish that the full extension was copied or that the EEPROM was physically erased.

**Scan 4.** Only the first 16 KiB of expected flash content remain. The next 304 KiB of the export are FF, including the ordinary 64 KiB gap and 240 KiB where program and calibration bytes were expected. Both checksum pairs are blank. The extension differs from scan 3 at 17 positions. Every byte of scan 4 matches the earlier ECU1 scan 4, including those 17 positions.

The [EEPROM record audit](eeprom.md) independently checks 25 consecutive blocks. They all pass in scans 1 and 2. Scans 3 and 4 contain only FF throughout those 1,280 bytes.

## What the repeat means

The same incomplete result occurred on two reported physical units. A shared cause deserves investigation before assuming two unrelated hardware failures. The same programming operation could have left both devices in a similar state, or the tool could have supplied the same data for missing ranges. File equality alone cannot separate those possibilities or establish that a transfer stopped at the 16 KiB boundary.

Avoid further writes and engine operation pending verification. Preserve the existing programmer logs and file properties for the ECU2 session. If a separate supported read-only method is available, compare the flash and EEPROM independently to ECU2 scans 1 and 2. No further cross-write is needed to test the shared flash.

## File inventory and offline checks

| Uploaded file | SHA-256 |
|---|---|
| `eeprom ecu2 scan` | `f539ca4d12c63d0cd0ba7dc372fc1d55140fc9160bd998c274ee3aa7c4a0b532` |
| `eeprom ecu2 scan 2` | `f539ca4d12c63d0cd0ba7dc372fc1d55140fc9160bd998c274ee3aa7c4a0b532` |
| `eeprom ecu2 scan 3` | `be0eaa875f130bece1514562cff5b8c1ff8df001d36c96d87d36f822a5a6b722` |
| `eeprom ecu2 scan 4` | `1fb5b445b8ab4c904784d91d08312d19a3dbf32dfa30720f657403193961036a` |

The [shared flash](../../firmware/59F/320KiB/IAW59F_M3_HW303_1808-0MZ_55181132.bin) is already archived. The full files remain private because the extensions contain unit-specific data. These results come from uploaded files. No ECU operations were performed during analysis.

Use the [read-only checker](check.py) with Python 3.9 or later. These examples assume the repository root and the original files are in the working directory. Supply full paths instead if the inputs are elsewhere.

```text
python3 bench/boot/check.py "eeprom ecu2 scan" "eeprom ecu2 scan 2"
python3 bench/boot/check.py "eeprom ecu2 scan" "eeprom ecu2 scan 3"
python3 bench/boot/check.py "eeprom ecu2 scan" "eeprom ecu2 scan 4"
```

Expected comparison exit codes are 0, 2 and 2. The checker rejects scans 3 and 4 as first inputs. This is a precaution based on the observed export patterns. Passing the file checks does not prove physical EEPROM coverage.
