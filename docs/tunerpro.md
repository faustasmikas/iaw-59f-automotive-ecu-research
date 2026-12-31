# Reading a BIN with an XDF

A **BIN** is a sequence of bytes. An **XDF** describes offsets, widths, signedness, byte order, axes, display formulas and labels for a particular file layout. TunerPro uses the definition to interpret and edit a working copy. A definition cannot identify an unknown ECU, perform a physical read or guarantee a correct programming checksum.

## Choose a matching pair

| Reference | Correct BIN | First XDF to try |
|---|---|---|
| 59F.M3 HW303 1812-0MZ, 311,296 bytes | [71736339](../firmware/59F/304KiB/IAW59F_M3_HW303_1812-0MZ_71736339.bin) | [Research 0.9, raw with linked axes](../calibration/HW303_1812/IAW59F_M3_HW303_1812-0MZ.xdf) |
| 59F.M3 HW023 3804-ML4, 262,144 bytes | [46820323](../firmware/Earlier_uploads/IAW59F_M3_HW023_3804-ML4_46820323.bin) | [v2.1, scaled labels](../calibration/HW023_VSS/HW023_3804ML4_units_v2_1.xdf) |
| 59F.M3 HW303 1808-0MZ, 327,680 bytes | [55181132 spare](../firmware/59F/320KiB/IAW59F_M3_HW303_1808-0MZ_55181132.bin) | [320 KiB FGTech raw with linked axes](../calibration/HW303_1808/IAW59F_M3_HW303_1808-0MZ.xdf) · [guide](../calibration/HW303_1808/README.md) |

Check the full SHA-256 against the [firmware inventory](../firmware/manifest.csv). One 256 KiB installer file has a similar name to the HW023 study target and a conflicting embedded hardware field. The link above selects the exact earlier upload.

**Check the export layout before opening a map.** The HW303 1812 definition uses the 311,296-byte file. The [FGTech spare read](../bench/1808-0MZ-fgtech.md) uses 327,680 bytes with a 16 KiB prefix and different filler. Several calibration sections move by different amounts. Keep both files intact and use their own definitions.

## First inspection

1. Extract the package. Keep an untouched copy of the exact reference image. Work on a second copy with an unambiguous name.
2. In TunerPro choose **XDF → Select XDF**, then **File → Open Bin**. Choose the category view. Titles include hexadecimal file offsets.
3. For HW303, open group 07 and search for `4840E` on 1808 or `4440C` on 1812. The raw main spark table has 24 rows and 12 columns. Speed runs from 650 to 6,600 RPM and load from 1,000 to 9,000. The first cell is 120, the minimum is −70 and the final cell is 340. Expect 6,500 at `4E27E` on 1808 or `4A2A0` on 1812.
4. For HW023, search for `38888` and `3E3EC`. Compare the displayed table to the [v2 explorer](../calibration/HW023_v2/Explorer.html) using the same display units. The [v2.1 notes](../calibration/HW023_VSS/VSS.md) correct 12 labels or descriptions. v2.1 keeps the existing offsets and scaling.
5. If any identity, dimension, sign, axis or data check fails, close the file without saving and resolve the mismatch. To inspect without TunerPro, open the matching HTML explorer locally. Its data comes from the reference used to build it.

## Interpreting entries

**Coordinates.** X runs across columns, Y down rows, Z is the stored cell. For the main 12-column word tables, the offset of a cell is `start + 2 × (12 × row + column)`, counting from zero. At `4440C`, row 3, column 0 is `44454`. An early forum address therefore skipped three rows. See the [address audit](../calibration/HW303_1812/Evidence/Forum_addresses.csv).

**Byte order.** The main spark grid uses signed 16-bit cells. For the first HW303 word, the bytes `78 00` mean 120 in little-endian order. The corresponding HW023 study uses big-endian words. The file start, header, gaps and alignment must match the selected definition. Never shift every map by a single guessed offset.

**Scaling.** A raw view preserves integer counts, including negative values for signed fields. A scaled definition applies a formula for display. Some units are supported by code, others by comparison. Check the [1812 evidence](../calibration/HW303_1812/Evidence/Unit_evidence.csv) or [3804 conversions](../calibration/HW023_v2/Evidence/Conversions.csv). Editor minimum and maximum values can simply represent the data type.

**Shared axes.** Linked definitions refer to the current breakpoint data. Editing one array can affect many maps. The 1812 speed list at `4A622` has 26 linked objects. Fixed definitions keep their captured labels even if the underlying bytes change. Use [the axis list](../calibration/HW303_1812/Axes.csv) before interpreting a change.

## Other definitions

* HW303 [scaled](../calibration/HW303_1812/Alternatives/IAW59F_M3_HW303_1812-0MZ_scaled.xdf) and [fixed-label](../calibration/HW303_1812/Alternatives/IAW59F_M3_HW303_1812-0MZ_fixed.xdf) variants describe the same 1,441 objects. The [catalog](../calibration/HW303_1812/Parameters.csv) records evidence and references for each entry.
* HW023 [linked raw](../calibration/HW023_VSS/HW023_3804ML4_linked_v2_1.xdf) and [grouped raw](../calibration/HW023_VSS/HW023_3804ML4_grouped_v2_1.xdf) complement the units definition. See the [v2 catalog](../calibration/HW023_v2/Parameters.csv) for the underlying data and the [first extraction](../calibration/HW023/Report.md) for the original audit.

Use **Save Bin As** for an offline experiment and compare the result against the unchanged source. Check the exact byte ranges that changed. Keep any experiment away from a physical ECU until identification, file coverage, integrity and recovery have been established. See the [memory guide](memory.md).
