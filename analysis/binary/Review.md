# What remained unclassified in the 59F.M3 HW303 file?

[Offline viewer](Viewer.html#prior) · [Every original gap and its evidence](review.csv) · [Whole-file accounting](README.md) · [Rebuild checks](review.py)

**319 bytes in 76 ranges still lack a supported classification.** The original “completely unclassified” label covered 3,462 bytes that were left over after accounting for the XDF, estimated program, known records, inferred patterns and possible fill. A byte can leave that category as soon as its place in a structure becomes clear. Its exact engine function may still be unknown.

These are inclusive, hexadecimal file offsets in the **311,296-byte 1812-0MZ installer reference**, Fiat 71736339. Its modification history is unknown. The **1808-0MZ bench ECU**, Fiat 55181132, supplied diagnostic responses only. This study obtained no flash or EEPROM bytes from it. Neither the BIN nor the XDF changed.

## Reconciliation

| Location of original gaps | Gaps | Original bytes | Code or record link | Inferred layout | Unclassified |
|---|---:|---:|---:|---:|---:|
| Before the 64 KiB zero window | 10 | 1,280 | 1,163 | 49 | 68 |
| Startup area | 4 | 80 | 8 | 36 | 36 |
| Header before 44026 | 8 | 92 | 12 | 0 | 80 |
| Main study window, 44026–4AA68 | 53 | 199 | 46 | 48 | 105 |
| After the main window | 9 | 1,811 | 1,691 | 90 | 30 |
| **Total** | **84** | **3,462** | **2,920** | **223** | **319** |

- **Linked** requires a code reference, a bounded lookup, a copy, or an independently matching record structure. It can cover a whole record even when the code uses only some fields. It makes no claim that all branches execute on the car.
- **Inferred** means the data fits a pattern, while the field boundary or actual use is uncertain. Add these 223 bytes to the 319 if you want to examine all **542 bytes without a firm link** in this review.
- **Unclassified** covers remaining bytes, including short zero runs and possible alignment. The 319 bytes are **0.10247%** of this file. The 105 in the main window are **0.38599%** of that window. Neither percentage measures how much of the ECU's behaviour is understood.

The [original inventory](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/blob/d87d713cbf21dc7ebb47059b368ed92c5b077176/analysis/binary/ranges.csv) had 84 gaps. The builder checks their exact ordered boundaries and subdivides them into 311 rows. The [review CSV](review.csv) includes both the original and new bounds, evidence type, instruction sites, related offsets and individual positions that vary across the four 1812 images. The 311 rows still cover exactly 3,462 bytes.

**One correction outside those gaps** affects [4BFEC–4BFEF](Viewer.html#4BFEC). A four-iteration comparison at 2A4EC reads page 13 hex, offset 3FEC. That maps to 4BFEC in the export. These four zeros had been counted as possible fill. The loop compares them with data at 14200. The static reference is enough to withdraw the fill label. It does not show whether the loop ran on the donor. No zero run here establishes usable space.

## Which unresolved bytes vary?

The four 1812 images agree at 3,441 of the original 3,462 positions. Of the 21 differences, three are in a header field read at 2D664 and 14 are in diagnostic masks. **Four byte positions remain unresolved.** Select **Original gaps → Differing and unclassified** in the viewer. The buttons next to the results move one position at a time.

| Offset | M2 | M3 | M5 | M7 | Evidence |
|---|---|---|---|---|---|
| [43F80](Viewer.html#43F80) | 02 | 01 | 26 | 26 | Header byte directly before the four-byte read. The loop starts at 43F81. |
| [49516](Viewer.html#49516) | 00 | 01 | 01 | 01 | Follows the eight extra monitor rows. No confirmed branch. |
| [4A3B0–4A3B1](Viewer.html#4A3B0) | 00 00 | 00 00 | 5C 01 | 5C 01 | Interpreted as a little-endian word, 0 or 348. The M3 comparison reads the neighbouring words. |

The corresponding HW023 interval contains a fuel switch comparison at 3D3B0. The similar layout makes 4A3B0 worth checking, but the HW303 code traced below does not read it. Its function stays open. Likewise, 4A793 and 4A79B contain 01 with no demonstrated switch operation.

The largest remaining range is [43FCE–44005](Viewer.html#43FCE), 56 bytes between identification fields. The largest inside the main window is [4863E–48655](Viewer.html#4863E). As little-endian words, it contains four zeros, four 1000s and four zeros. HW023 repeats that arrangement at 3A436 with the opposite byte order. No HW303 lookup was established. Of the 105 unclassified bytes in the window, 85 are zero.

## What the linked records show

### CAN output

The [second transmit record](Viewer.html#4AE0A) prepares seven bytes for standard ID `0x0DD`. Its third byte normally holds coolant temperature plus 40. Its seventh byte normally holds RPM shifted right by five, giving 32 RPM steps. Both updates have exceptions. The [CAN study](../can/README.md) follows the conditions and relates the ID to the HW023 record. Timing and actual 1808 traffic still need measurement.

### Road speed and fuel level

The largest discovery is a block of records beginning at [4ADC4](Viewer.html#4ADC4), with a separate [index at 4B116](Viewer.html#4B116). The five 58-byte records end just before 4AEE6. Ten 56-byte records follow, then fifteen 10-byte index entries. Each record ends with its zero-based position. The corresponding index uses a one-based slot number twice and agrees on ID, type and declared length. The two arrays and index occupy 1,000 bytes. Four were already recorded as reads at 4AE06–4AE09, leaving **996 newly classified bytes**.

The code advances by 58 at 2B0A6 and by 56 at 2B4E0. The index loops at 2B0DC and 2B12A split after slot 5 and stop after slot 15. Five entries use FFFF and empty field lists. For each of the ten populated entries the field widths sum to the declared byte count. These checks cover reserved entries without assuming they carry traffic.

The receive routine copies the object number into a record at 36D3E. The code at 36756–36770 computes the file position as `4AD96 + 56 × slot` and starts reading field pairs 18 bytes into that row. The pairs contain a RAM destination and byte width. The copy at 36786 swaps a two-byte field into little-endian RAM. The copy at 367B6 handles a single byte. This connects two records to the previously traced [HW303 input calculations](../../calibration/HW303_1812/Findings.md).

| Receive record | Evidence in M3 1812-0MZ |
|---|---|
| [Slot 8, ID 00E5](Viewer.html#4AF56), 4 bytes | Bytes 1–2 form a big-endian word placed at DB7C. The nonzero selector at 4A799 takes the branch at 30C6C to 30E4A. The program divides by 10 and stores the integer quotient at DC70. OBD PID 0D reads DC70 at 1E69A for speed in km/h. |
| [Slot 9, ID 00F0](Viewer.html#4AF8E), 8 bytes | Byte 5 goes to DB96. Its low bit goes to DB81 at 2B75E–2B764 and is checked at 339F2. Byte 6 goes to DB82. With the selected input path and DD7F clear, 33BAA multiplies that byte by 10. The next comparisons use 4A3B2 and 4A3AE. |

Byte numbering in this table starts at one. The M3 fuel-level midpoint is 180 and the half-width is 20. The branch at 33BC6 skips setting the flag when the scaled input is at most 200. The branch at 33BDC skips clearing it when the input is above 160. For the raw sixth byte, **0–16 clears DD7E, 17–20 holds its previous value, and 21–255 sets it** on that path. These are internal counts. The valid sender range, tank capacity and litres are unknown.

The 1,000-byte block is identical in M2, M3, M5 and M7. The selector at [4A799](Viewer.html#4A799) is 1 in M2 and M3 and 0 in M5 and M7. The latter two take a different input branch. A matching record cannot establish the active input on its own. The IDs and field use also agree with the separate HW023 [speed](../../calibration/HW023_VSS/VSS.md) and [fuel-level](../../calibration/notes/HW023_fuel_level.md) studies. There is no physical CAN capture, pin confirmation or evidence of automatic fallback on the 1808 car.

### Diagnostic groups

The [eight four-byte descriptors](Viewer.html#0073A) contain group ID, member count and a two-byte address. They reference 65 member positions containing 42 distinct IDs at 4AB58–4AB98. The handler lookup at 1C7B2 uses [the same list](Viewer.html#0057E) as the individual measurement path. It checks each member against the [bit mask](Viewer.html#48696) at 1C7DA. The 1812 M3 mask agrees with all [75 bench outcomes](../../bench/1808-0MZ-pf1c.csv). Group inclusion can differ across variants, for example M2 has clear bits for A5 and A7.

| Group | First member | Listed | Selected by M3 | Data bytes from individual 1808 widths |
|---|---|---:|---:|---:|
| A0 | [4AB58](Viewer.html#4AB58) | 10 | 9 | 18 |
| A1 | [4AB62](Viewer.html#4AB62) | 10 | 10 | 18 |
| A2 | [4AB6C](Viewer.html#4AB6C) | 9 | 9 | 18 |
| A3 | [4AB75](Viewer.html#4AB75) | 11 | 11 | 22 |
| A4 | [4AB80](Viewer.html#4AB80) | 7 | 7 | 12 |
| A5 | [4AB87](Viewer.html#4AB87) | 4 | 4 | 4 |
| **A6** | [4AB8B](Viewer.html#4AB8B) | **10** | **8** | **11, also observed** |
| A7 | [4AB95](Viewer.html#4AB95) | 4 | 4 | 4 |

Only A6 has a captured group reply in this evidence. Its list is `30 53 57 58 59 5A 5B 5C 62 63`. The last two have clear mask bits. The remaining widths are `2 2 1 2 1 1 1 1`. Concatenating the eight individual data fields from the same stationary run reproduced the [physical 1808](../../bench/1808-0MZ-guzzi.md) replies in one Lab exchange and 71 IAWDiag exchanges. Another 15 GuzziDiag replies had the right length but lacked all eight separate measurements in the same trace. Constant and repeated values limit the evidence for field order. No unit conversions were inferred from that match.

### Jump tables, RAM copies and possible learning rows

- The 31 indirect jumps use a checked upper bound, a doubled index and a page-one word load. All 284 destinations land on decoded instruction boundaries. The previous inventory already counted 33 words. The remaining 251 add **502 bytes**. At [0081E](Viewer.html#0081E) the inclusive bound of 21 hex at 1E3CC adds the last Mode 01 entry. Its target 1E7EE reads the selector at 48669. A dispatch entry alone does not establish a successful diagnostic reply.
- A further **200 bytes** supply RAM copies. The helper at 409E8 copies whole words. Checking lengths reveals bytes beyond previously catalogued table cells at 00BB4, 00C36 and 00D3C. The addresses at [00906](Viewer.html#00906) form 50 pairs covering E65A–E6BD.
- Inside the main window, **42 mask bytes** and **four indexed bytes** account for the 46 newly linked bytes. Another 48 fit four extra six-word rows around [44076](Viewer.html#44076). The four 8 × 8 class grids at 4402A only select rows 1 and 2. Rows 0, 3, 4 and 5 stay inferred and outside the XDF.

## Reproduce the checks

Use the [verification commands](../../docs/verification.md#hw303-byte-coverage). The optional replay accepts the original private diagnostic files and prints counts only. Without those files, the public checks reproduce the structures, byte totals, reported widths, synthetic RAM copies and 512 fuel-level arithmetic cases. These checks run offline and do not execute the ECU firmware or establish physical bus activity.
