# FGTech Galletto 4 · spare 59F.M3 HW303

**[Second spare comparison](spare2/README.md)** adds two identical exports and two complete passive recordings. The [offline checksum corrector](../calibration/Checksum1808/README.md) implements the range sum below for this exact 320 KiB layout.

**[Later transfer evidence](1808-0MZ-kline.md)** confirms that a third matching export can be reproduced from 256 KiB of KKL-captured response data and 64 KiB of FF padding. The initial comparison below covers the first two files.

**The two supplied flash exports match at every byte.** The owner identified both as reads of the personal spare with FGTech Galletto 4. Each is **327,680 bytes** (320 KiB). The file offset range is `0x00000–0x4FFFF`. The archive retains one exact copy with a descriptive `.bin` name.

[Original bytes](../firmware/59F/320KiB/IAW59F_M3_HW303_1808-0MZ_55181132.bin) · [Research package](../downloads/IAW59F_M3_HW303_1808-0MZ_research.zip) · [Definition and evidence](../calibration/HW303_1808/README.md) · [Open the spare calibration](../calibration/HW303_1808/Explorer.html)

| File supplied | Bytes | SHA-256 |
|---|---:|---|
| `flash spare ecu` | 327,680 | `ad68c91d457697eb28afed0b93ad3a13a827a35f4dae95cc48202dbfd5857aa6` |
| `flash spare ecu second read` | 327,680 | `ad68c91d457697eb28afed0b93ad3a13a827a35f4dae95cc48202dbfd5857aa6` |

A direct comparison of the two inputs found zero differences. The tool profile, software revision, read mode, wiring, whether the case was opened and any power cycles between reads are unrecorded. Export equality establishes reproducibility of the supplied bytes. Only a transfer record or tool documentation could distinguish physically read ranges from tool-supplied data. The files provide no evidence that 59F Lab or an ordinary KKL can perform the same operation.

## Identity

| File offset | Bytes or text | [Bench identification](1808-0MZ.md) |
|---|---|---|
| `47F8D` | `0D 07 8F 19 91` | ISO code matches |
| `47F96` | `18080MZ` | Software 1808-0MZ |
| `47FA4` | `55181132` | Fiat drawing number |
| `47FB8` | `IAW59FHW303` | 59F HW303 |
| `47FC8` | `59FM3` | M3 |

The boot-area version string includes `5AF`. The vehicle-specific identity fields agree with the 59F.M3 diagnostic record. An isolated family string cannot identify this file. Matching the diagnostic fields does not establish that the donor and spare are the same physical unit or that either has factory-original software.

## How the file is laid out

Offsets are inclusive. This is the exported file layout. The third column is for comparing against the older 304 KiB files.

| FGTech file | Length | Aligned 304 KiB file | Evidence |
|---|---:|---|---|
| `00000–03FFF` | 16,384 | absent | Populated vector and code area. Starts `FA 00 00 02`. Byte sum modulo 65536 is `7752`. |
| `04000–07FFF` | 16,384 | `00000–03FFF` | Identical to the M1 HW304 1808-06B reference in this span |
| `08000–17FFF` | 65,536 | `04000–13FFF` | Entirely FF in this export and zero in the compact M1 and M3 files |
| `18000–47F77` | 196,472 | `14000–43F77` | Application and padding. Entire span matches M1 1808-06B. 156,732 bytes differ from M3 1812-0MZ in this alignment. |
| `47F78–47FFF` | 136 | `43F78–43FFF` | Identity and mirrored integrity fields |
| `48000–4FFFF` | 32,768 | `44000–4BFFF` | Calibration, tables, support data and padding. Individual table shifts vary. |

The window outside the 64 KiB FF run totals **256 KiB**. The filled interval is consistent with the earlier ST10 address layout hypothesis. File size alone cannot prove 320 KiB of physically populated memory. Keep the full FGTech file. Stripping the first 16 KiB would lose code and still leave a different filler pattern and calibration layout. No separate EEPROM export has been identified.

## Checksum result

The [earlier range hypothesis](../calibration/HW303_checksum/README.md) predicts an unsigned byte sum modulo 65,536. Using the full spare file gives

```text
sum(00000–07FFF) = 5226
sum(18000–4FFFF) = 1FEE
combined         = 7214
one's complement = 8DEB

47F86  72 14 8D EB   big-endian
47FB0  14 72 EB 8D   little-endian
```

Both copies and both complements agree with the independently calculated sum. The FF run contributes zero modulo 65,536 because its length is exactly 65,536. Summing the entire file yields the same number. These bytes cannot distinguish whether the firmware skips the gap. A plus/minus pair of byte changes can cancel, so the hash and full comparison remain essential.

The portion remaining after removing the prefix **in arithmetic only** contributes `FAC2`. The missing contribution `7752` also equals stored minus visible sum for the compact M1 1808-06B and M2 1812-0F5 files. The compact M3 1812-0MZ remainder is `9477`. Do not copy a prefix or infer a universal correction from that coincidence. No independently corrected edited file or write verification was supplied.

## Reproduce the comparison

Keep both original exports in private backup storage. From the repository root run

```sh
python3 -B calibration/HW303_1808/verify.py "flash spare ecu" "flash spare ecu second read"
```

Without paths, [verify.py](../calibration/HW303_1808/verify.py) checks the single archived copy against the recorded digest. This cannot recreate a second acquisition. [Tests and packaging](../docs/verification.md#hw303-spare-flash) also check negative cases and the calibration labels.

The public copy preserves the export bytes. The review checked the five identity fields, printable identifiers and structured layout against the other images. The long digit and letter sequences in the tail also occur in existing references. No vehicle-specific VIN or personal record was identified. No private diagnostic log or ECU EEPROM is included.

**Remaining backup work.** Obtain two separate non-erasing ECU EEPROM reads if supported. The [95160 reference](../docs/memory.md#io-terminal-on-hw303) suggests a 2,048-byte main array if fitted. Keep any headers intact, compare both reads privately and review for sensitive data before any publication. Preserve separate backups for the donor. An ECU write, recovery or a complete clone has not been demonstrated.
