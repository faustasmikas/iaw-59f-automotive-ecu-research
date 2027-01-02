# What the two 59F.M3 HW303 spares retain in EEPROM

**The first 2,048 bytes after the flash are strongly supported as an EEPROM image.** They include learned fuel corrections, diagnostic identification and fault-related records. The two units have identical 320 KiB flash and different retained data. Keep each ECU’s original backup separate.

[Record boundaries and results](eeprom-records.csv) · [Read-only Python checker](records.py) · [Grid plotter](plot_adaptation.py) · [Firmware tests](test_records.py)

This study covers Fiat 55181132, software 1808-0MZ, the [exact 320 KiB flash](../../firmware/59F/320KiB/IAW59F_M3_HW303_1808-0MZ_55181132.bin) and eight private 328 KiB Galletto boot exports. The 1812 image has a different layout. All results are offline file comparisons or static code analysis. There was no ECU connection, write or independent chip read during this study.

## Which files to keep

| Spare and reads | Flash agrees with reference | Ordinary checks passed | What the file contains |
|---|---|---:|---|
| [ECU1, 1–3](README.md) | Yes | 25/25 each | Three byte-identical baselines |
| [ECU2, 1–2](ecu2.md) | Yes | 25/25 each | Two byte-identical baselines |
| ECU2, 3 | Yes | 0/25 | All 25 blocks are entirely FF. The 61-byte ID matches ECU1. |
| ECU1 and ECU2, 4 | No | 0/25 each | Both files are identical, with incomplete flash and all 25 blocks entirely FF. |

**Keep ECU1 reads 1–3 and ECU2 reads 1–2. Do not write the later files back.** ECU2 scan 3 cannot verify a complete transfer from ECU1. In its first 160 extension bytes, it differs from ECU1 at 10 positions and from ECU2 at 42. Every remaining extension byte is FF. The shared boundary at 160 bytes is aligned to a 16-byte transfer, but the firmware’s internal read loop does not establish how the Galletto software acquired those bytes. The files cannot distinguish missing read data from erased or partially written memory. No evidence here establishes the current state of either unit.

## Why 2 KiB is the best estimate

Offsets in the tables are hexadecimal and relative to the start of the proposed array. Add **0x50000** for the location in a 328 KiB boot file. Code and calibration locations are offsets in the 320 KiB 1808 flash. Names such as E2CE refer to RAM.

* The initialization sequence at `413A8–413B0` calls the block reader, then the state-record and diagnostic handlers. The loop at `28AB6–28B10` starts with destination `D00A`, iterates block numbers 0 through 127 and stops at `D80A` exclusive. Its helper at `28DA2` shifts the index left four bits, uses read command 03 and a two-byte address, and receives 16 bytes via a temporary buffer at `E7F0`. That accounts for **128 × 16 = 2,048 bytes**. The transfer length says nothing about the EEPROM's physical write-page size.
* The comparison loop at `28B36` starts at `E226` and uses the same block reader. The verifier at `39F3E` relates this working area to the copy at `D00A` via bases `E224` and `D008`. For example, working address `E2CE` is 0xA8 bytes after `E226`. That mapping predicts the check locations in both original backups.
* The [vendor listing and 95160 specification](../../docs/memory.md#io-terminal-on-hw303) independently support this capacity. A larger chip could also expose this window. No chip marking or separate chip read is available.
* The last populated byte in both baselines is at `5B5`. The next 586 bytes and the final 6,144 bytes of the file are all FF. There is no visible transition at the proposed end. Preserve the entire 328 KiB export.

## Evidence map

| EEPROM interval | Interpretation | Evidence |
|---|---|---|
| 000–0A7 | Unit data and identification, outside this audit | The 61-byte ID at 050–08C matches each spare’s own full K-Line ID reply. |
| 0A8–1F9 | Fuel adaptation | 64 leading bytes, two factor tables and a check word. The first 64 bytes are accessed as an 8 × 8 byte grid. Their detailed meaning is open. |
| 1FA–27D | Signed adaptation grid | 64 signed words, a separate two-byte field and a check word. Units unverified. |
| 27E–3A7 | Diagnostic state | 42 six-byte entries, four further bytes, five eight-byte slots and a check word. |
| 3A8–49D | Twelve additional checked records | The lengths are known. Function labels remain open. |
| 49E–4AF | List of 16 event indices plus check word | The scan and lookup code refers to RAM E6C4. |
| 4B0–4B3 | Two-byte payload and check word | Indexed bit operations at E6D6. |
| 4B4–503 | Additional event data | Three eight-byte slots at 4E8–4FF. Other fields remain unresolved. |
| 504–5A7 | Seven additional checked records | The lengths are known. Function labels remain open. |
| 5A8–5B5 | Separate state record | The same exceptional sum occurs in both originals. See below. |
| 5B6–7FF | All FF in the original exports | No assigned function. |

Of the 488 bytes that differ between the two baselines, **440 are inside the 25 checked records**. The remaining 48 precede them. The 25 cover 1,280 bytes, or **62.5%** of the proposed 2 KiB. This percentage measures coverage of structural checks. Many individual fields still have unknown meanings.

### How the checks were established

The 25 calls to `39F3E` listed in the [CSV](eeprom-records.csv) supply an address and payload length. The firmware loads them into R12 and R13. The test extracts both immediate-length encodings directly from the reference flash and checks the resulting intervals against the offline checker. The call at `39F7A` reaches `39E3C`, which starts at 0x55AA, subtracts payload words and compares the remainder with the following word. For these even-length records the equivalent read-only test is

```text
sum of all little-endian 16-bit words including the final word, modulo 65536 = 0x55AA
```

All 25 contiguous intervals pass in each of the five pre-write files. There are two independent ECU states. The three later exports contain FF throughout these records. This test cannot detect cancelling changes or establish the correct ECU, software, freshness or completeness. The separate 320 KiB flash checksum does not cover this area.

**Final state record.** The additional call at `1ACC0` supplies RAM E7CE and a 12-byte payload. Both originals sum to `77CC` including the check word. At `1AD4E–1AD72` the code can set two markers to `33` before calculating a check. Another path at `1ACF0–1AD2E` can change those markers from `33` to `55`. The two observed `55` markers account arithmetically for the entire `2222` difference from `55AA`. The transition path also calls a check-word calculation at `1AD36` when its change flag is set. The simple difference alone cannot explain why the saved sum differs. Its cause is unresolved. The tool reports this separately and never repairs it.

## Learned fuel corrections

| Table | EEPROM bytes | Shape and axes | ECU1 baseline | ECU2 baseline |
|---|---|---|---|---|
| Coolant-dependent factor | 0E8–177 | 9 coolant rows × 8 selected MAP columns | All 40,000 | All 40,000 |
| RPM-dependent factor | 178–1F7 | 8 RPM rows × 8 selected MAP columns | 12 cells away from neutral, range 37,455–40,000 | 58 cells away from neutral, range 38,602–45,087 |
| Signed correction | 1FA–279 | 8 RPM rows × 8 selected MAP columns, different breakpoints | All zero | All −24 |

The first two tables use pressure counts **265, 320, 360, 420, 480, 600, 690, 750**. Their RPM rows are **750, 1500, 1700, 2080, 2450, 2700, 3000, 3550**. Coolant spans 0–80 °C in 10 °C steps. The signed grid uses pressure counts **200, 325, 400, 470, 600, 700, 850, 1020** and RPM **1500, 1980, 2200, 2350, 2500, 2700, 3900, 4200**.

**Example at 750 RPM and pressure count 320.** ECU1 stores 37,455 and ECU2 stores 45,087. The stored deviations from 40,000 are −6.36% and +12.72%. The calculation uses the active factor as a divisor. With this cell alone active, the intermediate ratios are approximately **1.068** and **0.887** respectively. Interpolation, enabling conditions, feedback and other terms affect the result. These numbers do not predict final injection duration or measured air/fuel ratio. The dumps alone cannot establish why the units learned different values.

* The [calibration crosswalk](../../calibration/HW303_1808/Crosswalk.csv) identifies the axes at `480B8`, `480C8`, `480D8`, `4A23C` and `4A24C`. The axis finder at `390A0` begins by stepping back one word from the supplied end pointer. The [diagnostic trace](../../lab/0.11/Diagnostics.md) identifies DC6E as RPM and DBA8 as coolant plus 40. DBB2 is the selected pressure candidate. Physical scaling remains provisional, so the CSV uses raw counts.
* At `19318–1938A`, the code supplies DBB2, DC6E and DBA8 to the axis finder and calls `392A6` with E39E or E30E and a 16-byte row stride. The 1808 file has the overall gate at `48026` set to 1 and the coolant gate at `48027` set to 0. The coolant path is therefore skipped here. The ROM template at `04AA4–04BB3` holds 136 neutral words of 40,000. The firmware also updates RAM in this area, including at `18BFC` and `18DA4`.
* At `193CC–193EC`, a nonzero input with a non-neutral factor takes the multiply/divide path through `3938A`. It scales the input by 40,000 divided by the active factor. The caller at `41B88` then considers a separate correction. The chart and CSV show the **stored** deviation, before division.
* At `19598–195C6`, a separate lookup uses the other axes, RAM E420 and signed interpolation at `39192`. Its result reaches D07C, used at `2B1C0`. No physical unit is assigned to −24.

## Fault history and identification

The code at `19D32–19D88` initializes 42 entries at E4A4, then five eight-byte slots at E5A4 with empty index `2A`. A separate loop at `2D57C` searches the 16 positions at E6C4. Code at `2E03A` walks three eight-byte slots at E70E. In both baselines, the occupied indices from the two sets of slots match the occupied set in the list. The data support retained diagnostic history. They cannot establish current fault status.

* The ordinary code tables at `4EC4A` and `4ECDC` are identical. The conversion code at `22CDC–22D82` can substitute special results. ECU1's ordinary index `24` maps to the encoded word `D600`, or **U1600**, also present in its earlier eight-fault diagnostic reply. Two other entries use the special range starting at `64`. Their exact DTCs cannot be assigned by indexing the ordinary table.
* ECU2’s five ordinary indices give candidate codes **P0500, P0130, P0120, P0170 and P1171** in slot order. The last two have conditional handling, and there is no matched ECU2 diagnostic snapshot. Treat this as a lookup result only.
* The complete 61-byte ID was verified in the 377,692-byte ECU1 and 377,732-byte ECU2 K-Line streams, with valid frame sums. The other ECU2 stream has a shorter identification reply covering the 11-byte part field. Scan 3 matches ECU1's entire ID, yet lacks the records above. The two scan 4 IDs differ from ECU1 in 13 bytes. No conclusion about a factory reset follows from this.

## Run locally

Use Python 3.9 or later. Run these commands from the repository root with your own paths. No serial port or additional hardware is needed.

```text
python bench/boot/records.py "eeprom ecu2 scan"
python bench/boot/records.py "eeprom ecu2 scan" --grids > ECU2-grids.csv
python -B bench/boot/test_records.py
```

The checker accepts a 328 KiB export or a 2 KiB array. A standalone array has no flash to identify the profile. Exit 0 means the 25 checks passed and any supplied flash matches. Exit 2 flags missing records, mismatches or an unknown flash. Exit 1 indicates an input or export error. The optional grid CSV requires a matching flash and all 25 ordinary checks. Use [check.py](check.py) for exact file comparisons and backup warnings.

The optional chart requires Matplotlib 3.5 or later. Use a new output filename. The first input is labelled ECU 1 and the second ECU 2.

```text
python bench/boot/plot_adaptation.py "ecu dump boot mode" "eeprom ecu2 scan" comparison.png
```

The public study omits the private boot files, full identification records and personal history. The tests use the shared flash and synthetic data. Keep original reads and any private exports separate from the public repository.
