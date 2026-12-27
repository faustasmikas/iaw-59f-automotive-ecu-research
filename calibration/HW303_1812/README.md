# Fiat IAW 59F.M3 HW303 · 1812-0MZ

**TunerPro research definition 0.9** for the 304 KiB installer reference with part number **71736339**. Start with [Explorer.html](Explorer.html) to inspect the data immediately, or load the [main XDF](IAW59F_M3_HW303_1812-0MZ.xdf) and the [matching BIN](Reference/IAW59F_M3_HW303_1812-0MZ_71736339.bin) together in TunerPro.

**Your donor is marked 1808-0MZ.** No matching 1808 M3 read was available. The enclosed reference is an unmodified copy of the 1812 file recovered from the installer collection. Its factory status is unknown. A matching ECU family or a shared suffix alone cannot establish compatibility.

## Open in TunerPro

1. Extract the package. Keep the reference BIN unchanged and use a separate working copy for experiments.
2. Choose **XDF → Select XDF** and select the main file. Choose **File → Open Bin** and select the matching 311,296-byte BIN.
3. In the parameter tree select the category view. Each title ends in the hexadecimal file offset. Open group **07 Base ignition and blending** and find **[4440C]**.
4. Check for 24 rows and 12 columns, with RPM from 650 to 6600 down the left and calculated load from 1000 to 9000 across the top. In the main XDF the first cell is **120**, the minimum is **−70**, and the final cell is **340**. Group **01** should show **6500** at **[4A2A0]**. Stop if these checks fail.

### Choose one definition

| File | Values | Axis behavior |
|---|---|---|
| [Main XDF](IAW59F_M3_HW303_1812-0MZ.xdf) | Stored integers with signed fields decoded | 278 links to breakpoint tables |
| [Scaled XDF](Alternatives/IAW59F_M3_HW303_1812-0MZ_scaled.xdf) | 203 conversions, with evidence of varying strength | 278 links to breakpoint tables |
| [Fixed-label XDF](Alternatives/IAW59F_M3_HW303_1812-0MZ_fixed.xdf) | Stored integers | M3 labels captured at build time. Use this fallback if linked labels do not render correctly. Labels stay fixed after axis edits. |

All three describe the same 1,441 objects in 52 groups. These comprise 1,125 single values, 249 maps, curves and indexed records, and 67 breakpoint lists. X is the column, Y is the row, and Z is the stored cell. The XDF displays the full representable data range. It gives no safe tuning limits. A byte equal to 1 can be a selector, a count, a mask or a condition. Its effect depends on its readers.

**Shared axes affect multiple tables.** The 24-point speed list at 4A622 has 26 linked objects. The [axis index](Axes.csv) lists every linked object and separate uses. The [findings](Findings.md) explain the last-row behavior, the different load and pressure axes and the two limiter thresholds.

## Inspect offline

Open [Explorer.html](Explorer.html) locally in a modern browser. All calibration values for the comparisons are embedded. Search by offset, name or diagnostic code. Click a cell to see its byte location. Use **Selected units** for proposed conversions, **Compare M3 with** for another variant and **Export CSV** for the displayed object. A difference is M3 minus the chosen reference. Confirm the axis values before comparing the same row or column number.

The file check reads a selection locally and compares its size and SHA-256 digest. The viewer always displays the included references. The check never substitutes a new file into the tables. If local browser restrictions prevent hashing, use the verification script below. TunerPro itself does not enforce this file check.

## Identify a future read

The expected file base is zero and length is **0x4C000**. The principal ASCII fields are at 43F96 (`18120MZ`), 43FA4 (`71736339`), 43FB8 (`IAW59FHW303`) and 43FC8 (`59FM3`). The secondary text at 44006 has a different format. Do not select a definition from that string alone.

```text
M3 SHA-256
7b8161b0187d2e5478d73c1e828f3677dce9b3cd03c3bd4e0851fe7d98b1f983
```

With Python 3.9 or newer, run these from the extracted directory. The scripts use the standard library.

```text
python verify.py Reference/IAW59F_M3_HW303_1812-0MZ_71736339.bin
python verify.py "path/to/your/read.bin"
```

The checker recognizes the four 1812 reference hashes. A different file, including a deliberate edit, stops the check with exit code 2. That means identity is unresolved. Preserve two independent reads and compare their hashes before doing any porting. Keep the original file length, header and padding intact.

## Files and limits

- [Parameters.csv](Parameters.csv) lists storage types, equations, descriptions, units, evidence, instruction sites and HW023 matches. Treat offset columns as hexadecimal text when importing a CSV. Some strings resemble scientific notation.
- [Findings.md](Findings.md) explains the program paths and limitations. [Forum_addresses.csv](Evidence/Forum_addresses.csv) checks all 22 proposed offsets. [Different_objects.csv](Evidence/Different_objects.csv) narrows the comparison to changed objects and axis coordinates.
- [Validation.txt](Validation.txt) records the release checks. [SHA256SUMS.txt](SHA256SUMS.txt) covers the package contents except itself. The hashes identify files and do not compute an ECU checksum.
- [make_xdf.py](make_xdf.py) regenerates all three XDFs from Parameters.csv. It overwrites the generated XDFs in its directory. Run it in a copy. [Research](Research/README.md) provides the analysis code for reproducing the evidence independently of the distributed XDFs.

The files were checked by reading their XML and comparing decoded cells against the reference binaries. The explorer was exercised in headless Chromium. Native TunerPro display, ECU behavior, flash checksum correction and operation on the 1808 donor remain untested. No calibration change, flash tool, write routine or checksum plug-in is included.
