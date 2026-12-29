# How much of the HW303 binary is defined?

[Download the offline viewer](Viewer.html) · [Coverage by class](coverage.csv) · [All ranges](ranges.csv) · [Switch candidates](switches.csv) · [Instruction annotations](sites.csv)

**7.90% of the entire 304 KiB file has an XDF definition. The figure rises to 90.36% within the main calibration study window.** These figures measure storage coverage. The project still has many unverified function names and units. There is no defensible percentage for fully understood engine behaviour.

The viewer embeds the exact [M3 reference](../../calibration/HW303_1812/Reference/IAW59F_M3_HW303_1812-0MZ_71736339.bin), **IAW 59F.M3 HW303 1812-0MZ**, Fiat 71736339. It came from an installer. Its factory status is unknown. The project car has **1808-0MZ**, Fiat 55181132. A verified full read of that ECU is still missing. Offsets here are zero-based, inclusive file positions in the 311,296-byte export. EEPROM and any bytes outside this file are excluded. Other dump lengths require a separate layout check.

## Reading the viewer

Save the HTML and open it locally or use the [interactive menu](../../interactive/README.md). It works offline and never connects to an ECU. The overview runs left to right, then top to bottom. Select a region, type a hexadecimal offset or search by function. The exact byte view helps with small items that disappear at overview scale. The overlay for annotated code shows instruction sites already included in the program estimate.

- Start at [46BA0](Viewer.html#46BA0), the main fuel divisor. Select a cell to inspect its raw value, row, column and associated breakpoints. The X and Y buttons open the shared axes. The instruction link goes to the call at [3DD16](Viewer.html#3DD16). Purple corners identify annotated instructions.
- [4440C](Viewer.html#4440C) is the main spark map. [4A622](Viewer.html#4A622) is the 24-point RPM axis used by 26 objects. [4A2A0](Viewer.html#4A2A0) is the primary speed threshold. [43F96](Viewer.html#43F96) shows the software ID.
- **Coverage report** shows a disjoint count for every class in the selected window. Choose a class to open matching ranges. Selecting a link outside the calibration window restores the whole-file view. The window limits the summary and search. Hex pages can include adjacent bytes for context.
- **Switches** filters the branch candidates. The inspector reports the condition for taking a branch. **Annotated code** filters the program references. One instruction can have several annotations. The inspector also shows the byte from M2, M3, M5 and M7 at the same file offset.
- Use the arrow keys after selecting a hex byte. Pages advance by 256 bytes on desktop or 128 on narrow screens. Range buttons jump to adjacent classified spans. The 16-bit preview reads from the selected offset, even in the middle of a cell. Use the cell value for the XDF interpretation.

## Accounting for the whole file

Each byte appears once in [ranges.csv](ranges.csv). There are 2,465 spans. Counts use the exact bytes before rounding. Groups in the viewer can be filtered in several ways, so only the rows of the coverage report should be summed.

| Primary classification | Bytes | File share | Evidence limits |
|---|---:|---:|---|
| XDF storage | 24,594 | 7.901% | 1,441 non-overlapping objects |
| Additional records, vectors, text and patterns | 2,909 | 0.934% | Includes 1,248 bytes of inferred record patterns and 17 bytes read for unclear purposes |
| Estimated program region | 182,920 | 58.761% | Includes 29,404 bytes supported only by linear decoding |
| Common zero window | 65,536 | 21.053% | File offsets 04000–13FFF in the four 1812 exports |
| Other possible fill | 31,875 | 10.239% | Six residual zero runs selected by a length rule |
| Unclassified remainder | 3,462 | 1.112% | No assigned class beyond contextual notes |
| **Total** | **311,296** | **100%** | |

**The 1.11% remainder does not mean 98.89% of the ECU is understood.** The unknowns also include what many instructions do, the meaning of individual record fields, the purpose of long runs of zeros and which proposed labels hold under real operating conditions.

The main window is **44026–4AA68** as defined in the [original findings](../../calibration/HW303_1812/Findings.md). Of 27,203 bytes, the XDF covers 24,580. The 2,623 remaining bytes comprise 2,416 possible fill bytes, 199 unclassified bytes, seven bytes with fixed reads and a single extra switch candidate. Three XDF objects at 4AD56, 4B1AC and 4B21C account for 14 more bytes outside the window. The window is a research boundary, not a physical flash sector.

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

[sites.csv](sites.csv) contains **3,688 annotations at 3,292 distinct instructions**, covering **12,706 unique program bytes**, 4.08% of the file or 6.95% of the program estimate. These relate to fixed reads, indexed bases, lookups, axes, diagnostic conversions, test branches and selected landmarks. They overlap the program classes. A known operand or call site describes a specific instruction, not the enclosing function. Counting XDF storage and these annotated instruction bytes together gives 37,300 bytes (11.98% of the file).

### Other data and possible fill

The extra evidence covers 512 vector bytes, 496 bytes of [RAM defaults](../../calibration/HW303_1812/Evidence/Learned_defaults.csv), 434 fixed and diagnostic record bytes, 201 bytes of identification, checksum pairs and text, 17 bytes with fixed references, the unresolved 4866A byte and 1,248 bytes of inferred patterns. The patterns include 113 six-byte rows at 00200 and two lists of small IDs and potential code pointers at 004E8 and 0057E. Their destinations match instruction boundaries. Their detailed uses are unverified.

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
