# How much of the HW303 binary is defined?

[Download the offline viewer](Viewer.html) · [Original gap review](Review.md) · [Review by offset](review.csv) · [Coverage by class](coverage.csv) · [All ranges](ranges.csv) · [Switch candidates](switches.csv) · [Instruction annotations](sites.csv)

**7.90% of the entire 304 KiB file has an XDF definition. The figure rises to 90.36% within the main calibration study window.** These figures measure storage coverage. The project still has many unverified function names and units. There is no defensible percentage for fully understood engine behaviour.

**319 bytes remain unclassified** across 76 ranges. The [first inventory](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/tree/d87d713cbf21dc7ebb47059b368ed92c5b077176/analysis/binary) left 3,462 bytes in 84 gaps. The [review](Review.md) ties 2,920 of those bytes to code or records and identifies 223 more by tentative patterns. The BIN and XDF are unchanged.

The viewer embeds the exact [M3 reference](../../calibration/HW303_1812/Reference/IAW59F_M3_HW303_1812-0MZ_71736339.bin), **IAW 59F.M3 HW303 1812-0MZ**, Fiat 71736339. It came from an installer. Its factory status is unknown. The project car has **1808-0MZ**, Fiat 55181132. A verified full read of that ECU is still missing. Offsets here are zero-based, inclusive file positions in the 311,296-byte export. EEPROM and any bytes outside this file are excluded. Other dump lengths require a separate layout check.

## Reading the viewer

Save the HTML and open it locally or use the [interactive menu](../../interactive/README.md). It works offline and never connects to an ECU. The overview runs left to right, then top to bottom. Select a region, type a hexadecimal offset or search by function. The exact byte view helps with small items that disappear at overview scale. The overlay for annotated code shows instruction sites already included in the program estimate.

- Start at [46BA0](Viewer.html#46BA0), the main fuel divisor. Select a cell to inspect its raw value, row, column and associated breakpoints. The X and Y buttons open the shared axes. The instruction link goes to the call at [3DD16](Viewer.html#3DD16). Purple corners identify annotated instructions.
- [4440C](Viewer.html#4440C) is the main spark map. [4A622](Viewer.html#4A622) is the 24-point RPM axis used by 26 objects. [4A2A0](Viewer.html#4A2A0) is the primary speed threshold. [43F96](Viewer.html#43F96) shows the software ID.
- **Coverage report** shows a disjoint count for every class in the selected window. Choose a class to open matching ranges. Selecting a link outside the calibration window restores the whole-file view. The window limits the summary and search. Hex pages can include adjacent bytes for context.
- **Original gaps** shows the earlier 3,462 bytes and the new evidence for each part. Select **Unclassified** for the remaining 319 bytes or **Differing and unclassified** for just four positions that vary between the references. The result arrows step between matches. Use **Calibration window** to restrict the counts and results to that area.
- Select [0081E](Viewer.html#0081E) to follow the last Mode 01 jump, [4AB8B](Viewer.html#4AB8B) for the diagnostic group A6, [4AF56](Viewer.html#4AF56) for road speed and [4AF8E](Viewer.html#4AF8E) for fuel level.
- **Switches** filters the branch candidates. The inspector reports the condition for taking a branch. **Annotated code** filters the program references. One instruction can have several annotations. The inspector also shows the byte from M2, M3, M5 and M7 at the same file offset.
- Use the arrow keys after selecting a hex byte. Pages advance by 256 bytes on desktop or 128 on narrow screens. Range buttons jump to adjacent classified spans. The 16-bit preview reads from the selected offset, even in the middle of a cell. Use the cell value for the XDF interpretation.

## Accounting for the whole file

Each byte appears once in [ranges.csv](ranges.csv). There are 2,693 spans. Counts use the exact bytes before rounding. Sum the class rows once. The historical review, cross-file differences and instruction lists overlap the main counts.

| Primary classification | Bytes | File share | Evidence limits |
|---|---:|---:|---|
| XDF storage | 24,594 | 7.901% | 1,441 non-overlapping objects |
| Additional records, vectors, text and patterns | 6,056 | 1.945% | Includes both referenced data and inferred layouts |
| Estimated program region | 182,920 | 58.761% | Includes 29,404 bytes supported only by linear decoding |
| Common zero window | 65,536 | 21.053% | File offsets 04000–13FFF in the four 1812 exports |
| Other possible fill | 31,871 | 10.238% | Six residual zero runs after excluding four referenced bytes |
| Unclassified remainder | 319 | 0.102% | 76 ranges with context but no supported classification |
| **Total** | **311,296** | **100%** | |

**Unclassified means the inventory cannot yet assign a structure or use to a byte.** Many classified bytes still have unknown functions. The program estimate includes code whose behaviour is unclear. A repeated zero can be a runtime input, and a matched table layout can still lack physical units.

The main window is **44026–4AA68** as defined in the [original findings](../../calibration/HW303_1812/Findings.md). Of 27,203 bytes, the XDF covers 24,580. The 2,623 remaining bytes comprise 2,416 possible fill bytes, 105 unclassified bytes and 102 bytes with other evidence. Those 102 bytes include 46 new linked bytes, 48 inferred bytes, seven previously identified fixed reads and one extra switch candidate. Three XDF objects at 4AD56, 4B1AC and 4B21C account for 14 more bytes outside the window. This research boundary has no established connection to physical flash sectors.

### Inside the XDF

| Storage type | Objects | Bytes | Share of file |
|---|---:|---:|---:|
| Grid maps | 66 | 15,282 | 4.909% |
| Curves | 150 | 4,290 | 1.378% |
| Breakpoint axes | 67 | 1,456 | 0.468% |
| Discrete and indexed records | 33 | 1,366 | 0.439% |
| Other scalar values | 997 | 2,072 | 0.666% |
| Switch candidates in the XDF | 128 | 128 | 0.041% |

The builder reads the [main XDF](../../calibration/HW303_1812/IAW59F_M3_HW303_1812-0MZ.xdf) directly. It counts the stored table cells and standalone definitions, verifies dimensions, field hashes and byte order against [Parameters.csv](../../calibration/HW303_1812/Parameters.csv), and rejects overlaps. Axes count once regardless of reuse. The three XDF editions describe the same storage. Discrete and indexed records include diagnostic lists and masks. No individual bit semantics are assumed from a byte value.

The role evidence is separate. Of the 24,594 bytes, **7,822** have labels tagged *Reviewed HW303*, **758** have *HW303 observation*, and **16,014** have *HW023 transfer*. A transferred label can still have a confirmed HW303 address and access site. The proposed engineering conversion and physical meaning need their own checks. See [the unit and lookup evidence](../../calibration/HW303_1812/Findings.md#how-to-read-the-evidence).

### Switches and unresolved conditions

The narrow detector requires an 8-bit direct load (F3 in the [operand ledger](../../calibration/HW303_1812/Evidence/Operand_sites.csv)) followed immediately by a zero or nonzero branch, with a value of 0 or 1 in all four HW303 1812 files. This finds **129 distinct bytes at 279 load sites**. It misses packed bits, tests later in a routine, explicit comparisons and other widths. A read followed by a branch does not prove that the whole function has two states. A branch taken on zero may enter or skip a function.

| Role evidence | Candidates | What the label means |
|---|---:|---|
| Reviewed HW303 role | 20 | The local branch purpose is supported by the HW303 study. Example [44654](Viewer.html#44654) selects the alternate spark path. The whole-vehicle effect remains untested. |
| Proposed role | 100 | Branch use appears in HW303. The functional name was transferred from HW023. |
| Unresolved role in XDF | 8 | 44220, 44221, 442E8, 49413, 4A398, 4A399, 4A3AA and 4A3BC have a branch or subsystem label, but the mode, physical input or output remains unclear. This is a conservative manual split of the HW303-specific labels. |
| Unresolved role outside XDF | 1 | [4866A](Viewer.html#4866A) reads 1 in M2 and 0 in M3, M5 and M7. Three loads at 1D3A6, 1D44E and 1D4F8 precede zero branches. Its exact diagnostic effect is unresolved. |

The file contains 144 unsigned byte scalars holding 0 or 1 in the M3 XDF. Sixteen do not satisfy the branch rule. For example, 44120 has a count interpretation. Two unassigned bytes holding 1 at 4A793 and 4A79B stay unclassified. The builder does not promote arbitrary ones to switches.

### What the program estimate measures

The [existing C16x model](../../calibration/HW303_1812/Research/c16.py) supplies the width and transfer rules. The inventory independently walks file ranges 14004–14005, 14046–141B1 and 1421C–40B35. It checks every modeled direct target against instruction boundaries. The 128 far-transfer entries at 00000–001FF count separately as vectors. No dedicated operating system boundary was established.

| Evidence within the program estimate | Bytes | Share of file |
|---|---:|---:|
| Static traversal from the vectors | 66,886 | 21.486% |
| Further paths seeded at direct call targets found by the linear pass | 86,630 | 27.829% |
| Linear decoding alone | 29,404 | 9.446% |

The first two groups total 153,516 bytes (49.32% of the file). Static paths can include unreachable branches. Indirect jumps and data mixed into program space can change this estimate. None of these groups proves what ran on a physical ECU.

[sites.csv](sites.csv) contains **4,208 annotations at 3,614 distinct instructions**, covering **13,860 unique program bytes**, 4.45% of the file or 7.58% of the program estimate. These relate to fixed reads, indexed bases, lookups, axes, diagnostic conversions, test branches, record selection and selected landmarks. They overlap the program classes. The instruction links identify local uses. Understanding the enclosing function requires more evidence. Counting XDF storage and these annotated instruction bytes together gives 38,454 bytes (12.35% of the file).

Use **CAN output** for the [coolant and RPM record](Viewer.html#4AE0A), **Speed input** and **Fuel level** for the two received messages. The [CAN study](../can/README.md) includes the provisional timing, an offline DBC and a checker for saved voltage traces.

### Other data and possible fill

The original 2,909 bytes include 512 vector bytes, 496 bytes of [RAM defaults](../../calibration/HW303_1812/Evidence/Learned_defaults.csv), 434 fixed and diagnostic record bytes, 201 bytes of identification, checksum pairs and text, 17 bytes with fixed references, the unresolved 4866A byte and 1,248 bytes first identified by pattern. The latter include 113 six-byte rows at 00200 and two ID lists at 004E8 and 0057E. The original classification of these lists is retained for comparison. The review found further support for 0057E in the individual and grouped diagnostic lookups.

The review adds 3,143 bytes from the old gaps and four bytes from the previous fill estimate. See the [reconciliation and field evidence](Review.md) for the breakdown. Jump-table targets are annotations. The three historical program traversal classes stay fixed for comparison.

The gap is consistent with the [304 KiB layout study](../../calibration/HW303_checksum/README.md). After reserving all higher-priority claims, the builder looks for remaining runs of at least 64 consecutive 00 or FF bytes identical across the four files. The threshold is an analysis choice. The six matches are all zeros. The four images share one program and M5 and M7 share a calibration. Agreement is not independent hardware verification. **No fill candidate establishes safe free space.** The zero prefix at 00A64 and the zero correction tables have separate RAM-copy evidence and remain classified as data.

## Reproduce the inventory

Run from the repository root with Python 3.10 or later. The data checks compare the complete XDF byte set with the complement of [Outside_XDF.csv](../../calibration/HW303_1812/Evidence/Outside_XDF.csv). The optional UI test uses Python Playwright and Chromium.

```sh
python3 -B analysis/binary/build.py --check
python3 -B analysis/binary/test_viewer.py
python3 -B analysis/binary/test_viewer.py --ui
```

To regenerate after changing the [template](viewer.in) or [builder](build.py), run the builder without `--check`, then run `python3 -B tools/pack_interactive.py` before the tests. The checks are tied to the exact reference digest and inventory. They exercise offline interpretation only.

```text
SHA-256  7b8161b0187d2e5478d73c1e828f3677dce9b3cd03c3bd4e0851fe7d98b1f983
```
