# What the motorcycle files tell us about the Fiat 59F

**The interpolation routines transfer much better than the maps.** All eight 5AM files contain the exact 60-byte breakpoint routine used by the Fiat HW303 1812 reference. All four 59M files share a 250-byte lookup block with the older Fiat HW023. No complete, varied Fiat grid in the comparison matched a motorcycle grid byte for byte.

[12 firmware references](../../firmware/Motorcycle/README.md) · [17 original entries](intake.csv) · [Bench photo](../../wiring/IAW_59F_5AF_bench_pins.png) · [Reproduce the comparison](compare.py)

The Fiat files are **M3 HW303 1812-0MZ**, part 71736339, and **M3 HW023 3804-ML4**, part 46820323. The owner’s **HW303 1808-0MZ**, part 55181132, has returned a [diagnostic identification](../../bench/1808-0MZ.md). The owner later supplied [five matching flash exports from two spares](../../bench/spare2/README.md). Their ECU EEPROM contents remain unknown. All addresses below are hex file offsets in the supplied files as received unless specified.

## 1. A measured link between 304 and 320 KiB files

[Motorcycle M08](../../firmware/Motorcycle/5AM/5AM_A05DU33_4e411f333e.bin) contains the text `A05DU33?`. An [older 304 KiB reference](../../firmware/5AM/ID_unconfirmed/5AM_ID_unconfirmed.bin) contains `A05DU31?`. Neither has a populated hardware field. Comparing compact offset *p* with M08 offset *p* + `0x4000` gives the following [byte counts](layout.csv). The first 16 KiB of M08 have no counterpart in the compact file.

| Compact file | M08 file | Equal / compared | Observation |
|---|---|---:|---|
| 00000–03FFF | 04000–07FFF | 16,384 / 16,384 | Same application vectors and following bytes |
| 04000–13FFF | 08000–17FFF | 0 / 65,536 | All 00 in the compact file and all FF in M08 |
| 14000–43F7F | 18000–47F7F | 196,480 / 196,480 | Exact match over the entire interval |
| 43F80–43FFF | 47F80–47FFF | 128 / 128 | Same identification area, including blanks |
| 44000–4BFFF | 48000–4FFFF | 32,766 / 32,768 | Differences at compact 4400C and 48586 |

**245,758 of 245,760 bytes match outside the fill interval.** The first difference is the final digit in the software text. The second changes from hex 13 to 15. Its function is unresolved. The matching content and the `5AM X0000` marker support a 5AM family identification for the older file. These were supplied independently and have different software text.

**Relevance to HW303.** The 1812 59F file starts with `FA 01 04 80`, as do the eight new 5AM files at 04000. The Fiat compact layout stores its main software, part, hardware and model fields at 43F96, 43FA4, 43FB8 and 43FC8. The three 5AMs with populated hardware fields have corresponding entries at 47F96, 47FA4, 47FB8 and 47FC8. In Fiat code, a call at 18CDA targets processor address 3960C, where the corresponding file offset is 3560C. The unsigned call at 3DD16 targets 39720, found at 35720. Both differences are 4000. The comparison program checks these call operands separately from the motorcycle data.

For a **future read** preserve the received bytes, start address, length and any unread intervals. Compare several landmarks at both candidate origins before applying file offsets. Do not copy the motorcycle prefix, invent the contents of uniform spans or shift an XDF wholesale. The alignment establishes a file convention for this pair. It cannot determine the missing 59F prefix, physical read coverage, checksum, memory access protocol or EEPROM contents.

### Galletto V54 file sizes

The supplied profile screenshot lists **103** under 4AF / 59F / 5AF ST10 with K-Line read/write `320Kb`, **106** under the same general ST10 group with K-Line read/write `328Kb` and an explicit boot-mode description, and **120** under the older Motorola group with `256Kb`. The [supplied FGTech catalog](../../docs/fgtech-installation.md) confirms all three labels. The [59F.M3 HW303 1808-0MZ capture](../../bench/1808-0MZ-kline.md#coverage-of-the-long-recording) accounts for 262,144 received bytes plus 65,536 bytes of FF padding in the 327,680-byte export. This is consistent with profile 103. The selected ID and any separate EEPROM support remain unverified.

| Exact file length | Interpretation to check |
|---|---|
| 262,144 bytes (0x40000) | 256 KiB. Consistent with the older HW023 / 59M examples. |
| 311,296 bytes (0x4C000) | 304 KiB. The [Decoder v5.5 receiving path](../../lab/0.7/Decoder.md) assembles 240 KiB of payload and 64 KiB of local zeros. |
| 327,680 bytes (0x50000) | 320 KiB or 327.68 decimal kB. A label rounded to 328 kB could describe this same file. |
| 335,872 bytes (0x52000) | 328 KiB literally. That would be 8,192 extra bytes relative to 320 KiB. Their identity is unknown. |

**File size depends on what the tool includes.** One possible explanation of the two Galletto labels is rounding. Other possibilities include different read scopes, a container or a listing error. Only the exact byte counts and contents from the two profiles can settle it. Do not assign hypothetical extra bytes to EEPROM.

The [ST10F269 data sheet, Table 2](https://www.st.com/resource/en/datasheet/st10f269.pdf#page=17) lists 256 KiB of flash. With the low bank at zero, 32 KiB at 00000–07FFF and 224 KiB at 18000–4FFFF span 320 KiB including a 64 KiB gap. This illustrates how file length can exceed physical flash size. It does not identify the processor in the tested ECU. The [5am_util file model](../../lab/0.3/ST10_compatibility.md#why-the-file-length-matters) also describes FF fill in a 320 KiB representation.

**Impact on the Fiat XDF.** For the same 1812 data placed exactly 4000 hex bytes later, the expected software field moves from 43F96 to 47F96, spark from 4440C to 4840C, fuel divisor from 46BA0 to 4ABA0, load multiplier from 497E2 to 4D7E2 and RPM axis from 4A622 to 4E622. These predictions apply only to an identical 1812 payload. The [actual 320 KiB 1808 spare](../../calibration/HW303_1808/README.md) has software at 47F96 but spark at 4840E, fuel divisor at 4ABA2, load multiplier at 4D7C0 and the RPM axis at 4E600. A single shift would misplace all four tables.

The [offline checker](inspect_layout.py) reads a local binary, reports its byte count and SHA-256, and checks for vectors, fill and distant identity markers. It leaves unfamiliar lengths unresolved. It never writes the input or contacts a device.

```sh
python3 analysis/motorcycle/inspect_layout.py path/to/dump.bin
```

## 2. Interpolation and the high-RPM edge

| Fiat 1812 routine | Result from the eight 5AM files |
|---|---|
| 35532, breakpoint lookup | All 60 bytes identical in every file |
| 3560C, signed grid | All 276 bytes match after accounting for six local jump destinations. Each points to the same instruction relative to the function start. |
| 35720, unsigned grid | Seven exact 210-byte matches. M03 differs by one branch displacement. Its target has the same 10-byte register restore and return sequence. |

The branch at 35684 in the Fiat signed helper and the one at 35784 in the unsigned helper both go to 35716 when the **row fraction is zero**. For M03 the two exits have separate copies of that return sequence. The [5AM evidence](5AM.csv) records both destinations. This independently supports the [Fiat upper-end study](../../calibration/HW303_1812/Findings.md). At 6,600 RPM and above, the referenced 24-point locator yields index 23, fraction 0. No extra RPM row is needed. The load coordinate still controls interpolation within that row.

**A useful boundary detail for decoding a trace.** The helpers fetch a neighbouring word in the column direction before applying the horizontal fraction. See 35630 and 35642–35644 for signed cells and 35744 and 3574A–3574C for unsigned cells. With both coordinates at their maximum, the neighbouring word is already outside the grid. A zero horizontal fraction gives that word zero weight. A read of it gives no reason to extend the table.

| Punto 1812 grid | Final cell at load 9,000 and RPM 6,600 | Word immediately after it |
|---|---|---|
| Spark 4440C | 4464A = 340 raw | 4464C = 6,000, first alternate spark load point |
| Fuel divisor 46BA0 | 46DDE = 810 raw | 46DE0 = 120, coolant correction threshold |

Both boundaries follow from a 24-byte stride and 24 rows. The [fuel divisor](../46BA0.md) is an intermediate value. This analysis does not give a measured lambda, injector time, final advance or safe engine speed.

## 3. A shared idle-control pattern

Fiat 1812 uses the following 16-word scale at **4832C**, followed by two zero-filled, 16-word signed curves at 4834C and 4836C. Its [catalogue](../../calibration/HW303_1812/Parameters.csv) traces these to the absolute RPM error and the lower and upper idle actuator thresholds. The equivalent HW023 axis at 38718 uses big-endian words.

```text
0  133  266  400  533  666  800  933  1066  1200  1333  1466  1600  1733  1866  2000
```

Seven 5AMs have that scale at 48294. M03 has it at 48506. Each has the same 64 zero bytes after the scale. In each image the code passes the one-past-end pointer and a last index of 15 to the same locator, then passes the same coordinate to two curve calls with bases 32 bytes apart. This makes the common layout much stronger evidence than a string of zeros. The motorcycle input and downstream actuator effect have not been independently measured. Zero curves alone do not prove a disabled feature.

## 4. Testing the old XDFs against new code

The **two XDF-labelled entries in this upload are unrelated**. M11 is a one-page PDF naming Ducati ST2 IAW16M. M13 parses as an XDF with the title *Ducati 916 OEM 1.6M*. Two 64 KiB images, M06 and M12, lack enough evidence of either requested family. Their names and hashes are retained in the [intake list](intake.csv).

Two **earlier** [XDF references](../../calibration/HW023_v2/Evidence/Motorcycle_inputs.csv) line up with four independently located addresses apiece. [Address cross-checks](xdf_checks.csv) record the source hashes and titles.

| New file | Earlier XDF | X, 20 points | Y, 32 points | Unsigned table labelled fuel | Signed table labelled ignition |
|---|---|---|---|---|---|
| M07, 59M | Monster S4 2002 V1.28 | 39DAE | 39DD6 | 38028 | 3C336 |
| M10, 5AM | MTS1000 HW103 V1.0 | 4CAF4 | 4CB5C | 4CDDC | 4835C |

The old XDFs label the pair TPS and RPM. The new code checks establish sizes, ascending values, call arguments and stride. They do not prove every axis unit or model name. Six entries in the old S4 XDF start outside a 256 KiB file. The MTS1000 XDF’s internal title says Ducati 1098. Neither is a validated full definition. For example, M08 places the corresponding axes four bytes earlier than M10 and a signed table at 4833C, 32 bytes earlier. A single offset correction fails even here.

The Fiat main spark and fuel tables have a **12-point calculated-load axis**, 24 RPM points and 24 bytes per row. The motorcycle call sites above use **40 bytes per row**. A common lookup algorithm does not establish a common sensor, cell scaling or calibration. No Fiat XDF labels were changed.

## 5. Evidence and limits

* [59M code sites](59M.csv) show the 250-byte HW023 lookup block at B984 reappearing at 08E18, 088B0 or 08DEA. A second copy appears at 36FE6 in the shared region. The caller distinguishes the application copy. All four files also match the Fiat over 00000–03FFF and 30000–37FFF. None of those matches identifies a compatible programming session.
* [5AM code sites](5AM.csv) list immediate signed and unsigned grid calls using the selected coordinate pair as `call@table` in file offsets. The pair is selected by following locator stores to matching grid argument loads. The list excludes indirect calls and other pairs. Repetition counts are not counts of independent ECU models.
* [Whole-object search](matches.csv) uses the two published Fiat parameter catalogues. It requires eight or more cells, at least five distinct values, full byte equality and native element alignment. The search covers 38000–3FF7F for 59M and 48000–4FFFF for 5AM. Of 196 qualifying HW023 objects, none matched the four new 59M files. The 194 qualifying 1812 objects produced 13 hits across eight files. Eight are the idle axis. The other five include short patterns that yield several conflicting labels at the same address. No complete qualifying grid matched. This method cannot rule out rescaled or retuned tables.

Run `python3 analysis/motorcycle/compare.py` from the repository root to verify the evidence. Use `--write` to recreate the four computed CSVs. The intake and prior XDF address lists preserve observations from the original uploads. All comparisons are offline. There was no flash or EEPROM operation on a vehicle.
