# IAW 59F.M3 HW303 · Calibration findings

All offsets in this report are hexadecimal positions in the **1812-0MZ 304 KiB BIN**. Four-digit names such as DC6A identify RAM. Dimensions are **rows × columns**. Function names describe the current interpretation of the code. This report separates the evidence for storage, units and operating behavior.

## Start with the air and fuel path

The engine has both a pressure coordinate and a calculated load coordinate. The principal fuel and ignition tables share **calculated load × RPM**. The pressure-based multiplier at 497E2 helps produce that load. A separate throttle-based table can supply a modeled pressure value.

| File start | Role | Rows × columns | X across | Y down | Stored cells |
|---|---|---:|---|---|---|
| [4440C](Explorer.html#4440C) | Main spark | 24 × 12 | 4A5FA calculated load | 4A622 RPM | Signed 16-bit, −70 to 510 |
| [44656](Explorer.html#44656) | Alternate spark | 24 × 4 | 4464C calculated load | 4A622 RPM | Signed 16-bit, −70 to 340 |
| [46BA0](Explorer.html#46BA0) | Main fuel divisor | 24 × 12 | 4A5FA calculated load | 4A622 RPM | Unsigned 16-bit, 810 to 1000 |
| [497E2](Explorer.html#497E2) | Load multiplier | 24 × 12 | 4A6C2 selected pressure | 4A622 RPM | Unsigned 16-bit, 7600 to 14500 |
| [49A22](Explorer.html#49A22) | Intake temperature sensitivity | 24 × 12 | 4A6C2 selected pressure | 4A622 RPM | Unsigned 16-bit, 12 to 96 |
| [49C82](Explorer.html#49C82) | Coolant multiplier for load | 16 × 12 | 4A6C2 selected pressure | 4A732 coolant | Unsigned 16-bit, 10000 to 13700 |
| [49E2E](Explorer.html#49E2E) | Substitute pressure model | 16 × 16 | 497C2 corrected throttle | 4A652 RPM | Unsigned 16-bit, 132 to 1020 |
| [465FE](Explorer.html#465FE) | Normal idle speed | 1 × 16 | 4A732 coolant | Single curve | 750 to 1350 RPM |
| [4931C](Explorer.html#4931C) | Base coil dwell | 1 × 16 | 4A6A2 battery | Single curve | 1175 to 5250 counts |

The 12 calculated-load points are **1000, 1500, 2000, 2500, 3000, 3500, 4000, 5000, 6000, 7000, 8000, 9000**. There is no established conversion of this scale to kPa, throttle angle or percent. The 12 pressure points are **230, 300, 350, 400, 500, 550, 650, 750, 800, 850, 950, 1000**. The measured branch supports 0.1 kPa per count. Using the pressure labels on the main spark or fuel table would put every column on the wrong physical scale.

### How the pressure and load signals separate

1. **Pressure selection.** The pressure diagnostic uses DBAA. A branch at 2F834 copies DBAA to DBB0. The path at 3022A can copy DBB0 to DBAE. Other branches filter, blend or replace that value. At 2F3C8 the selected pressure DBAE feeds 3B8C2. Its locators supply DFD2 and DFD4. The substitute pressure lookup at 2F2EC uses corrected throttle and speed.
2. **Load calculation.** At 2F500 the unsigned lookup uses 497E2 with DFD2 and DFC8. A cell of 13000 contributes a factor of 1.3000 at that stage. The division by 10000 is visible at 2F50C–2F510. Intake temperature terms follow. The coolant lookup at 2E7A6 supplies a term used through DC2E and another division by 10000 at 2F56E–2F576. A 30000 ceiling follows.
3. **Building the coordinates.** The program stores calculated load in DBCA at 2F59E and passes it to 3B828 at 2F5AE. The 12-point and 8-point results go to DFC4 and DFC6. Engine speed DC6A feeds 3B850 via 3078E–30792. The 24-point result goes to DFC8. At 3D8EE–3D8F2 the fuel path copies this speed coordinate to E086.
4. **Fuel.** The unsigned grid lookup at 3DD16 takes 46BA0, the DFC4 load coordinate, E086 speed coordinate and a 24-byte row stride. Corrections can change its output before E08C and E0B6. The selector called at 3D924 returns a bounded term stored at E174. The calculation at 3DE50–3DE94 uses it to form a divisor. The table alone cannot give injector milliseconds or air–fuel ratio.
5. **Spark.** The two signed calls at 18CDA and 18D88 use 4440C. The check of 44654 at 18C9C takes the main-table path when zero. The four-column branch at 18CC0 has a separate load axis. There is insufficient evidence to call that branch full throttle. The reported timing output supports 0.1 degree per count. Intermediate corrections make the corresponding base-table scale provisional.

### Why some forum addresses miss the start

The main spark lookup uses a 24-byte stride. The suggested 44454 is 0x48 bytes beyond 4440C, exactly three rows in. The alternate table has an 8-byte stride. The suggested 4466E is 0x18 bytes beyond 44656. Each forum range therefore omits the first three speed rows. The transition grid starts at 467EA and the suggested 467F4 is row two. The [22-address cross-reference](Evidence/Forum_addresses.csv) also records cases where the location agrees but the dimensions or interpretation change.

## Speed limit and the 6600 RPM endpoint

| Offset | M3 value | Evidence |
|---|---:|---|
| [4A2A0](Explorer.html#4A2A0) | 6500 RPM | Primary threshold. From state 0, reaching it selects state 2. |
| [4A2A2](Explorer.html#4A2A2) | 6530 RPM | Secondary threshold. From state 2, reaching it selects state 4. |
| [4A2A4](Explorer.html#4A2A4) | 50 RPM | State 8 compares against primary minus margin. The reference clears this state below 6450 RPM. |
| [4A310](Explorer.html#4A310) | 6600 RPM | Separate overspeed diagnostic comparison. Gate 4A30E is zero in M3. |

The initialization reads are at 303B2–303C6. The limiter logic at 30918–309A8 uses DC87 as the state. The P0219 diagnostic path is at 31800–31810. The state comparisons alone do not describe the exact sequence of injection or ignition events.

**If the lookup is given 7000 RPM, it uses the final 6600 RPM row.** The upper branch at 35532 scans from the end of the breakpoint list. For inputs at or above the top point, R4 returns the last zero-based index shifted left eight bits. For axis 4A622, inputs 6600, 6601 and 7000 all returned 0x1700, row index 23 and zero fractional part. The grid routines at 35684 and 35784 take the zero-fraction exit to 35716. The load dimension can still interpolate across that row.

[Upper_endpoint.csv](Evidence/Upper_endpoint.csv) contains 796 checks of this branch for the four references and 66 unsigned axes. This was a small instruction replay of the upper exit only. The signed, RAM-rebased axis was excluded. It does not simulate the running engine, prove a safe rev limit or predict final spark and fueling. The speed axis is linked to 26 objects, so moving its last point would also change interpolation below that point.

## What the diagnostic code establishes

The 0x41 response at 1E3B4 and the PID-indexed table at 007DC connect RAM signals to the standard OBD service 01 encodings. The [six encoder paths](Evidence/Diagnostic_units.csv) give the file offsets. [Unit_evidence.csv](Evidence/Unit_evidence.csv) lists 100 observations for 82 objects. The path field distinguishes direct comparisons, saved samples, selected pressure, shared outputs, a speed interval and indirect timing evidence.

| PID | RAM | Observed encoding | Interpretation inside the ECU |
|---|---|---|---|
| 05 | DBA4 | Forward to byte writer | Coolant °C = count − 40 |
| 0B | DBAA | Divide by 10 before byte output | Manifold pressure in kPa = count / 10 |
| 0C | DC6A | Left-shift two bits in range, send high byte first | One count per RPM |
| 0D | DC70 | Forward to byte writer | One count per km/h |
| 0E | D2C0 | Add 640, divide by 5, bound byte | Reported advance in degrees = count / 10, subject to integer rounding |
| 0F | DB9E | Forward to byte writer | Intake °C = count − 40 |

For example, the standard speed PID encodes four counts per RPM. The ECU multiplies DC6A by four before transmission, so the internal value already represents RPM. The same reasoning supports the offsets on the temperature axes. The diagnostic pressure signal can differ from the selected value used by the maps.

Temperature conversion curve 4972E is shared. The XDF displays the IAT input 496CE. Coolant uses 4970E and a third path uses 496EE. The calls are at 2ECFE, 2EF06 and 2F0A4. These input axes remain separate objects. The 80 °C point of idle curve 465FE is 820 RPM here and 750 RPM in the older HW023 file. At 110 °C the M3 HW303 base target is 750 RPM. Vehicle conditions can change the commanded idle.

The dwell curve contains **1425 counts at the proposed 14 V point**. The HW023 timer conversion has not been proven on HW303. The scaled file deliberately keeps timer values in counts. Of the 203 non-identity equations in that file, 156 still rely on HW023 scale hypotheses. See the unit_basis column for each entry.

## Low throttle, vehicle speed and fuel level

**Low throttle.** The HW023 entry formerly described as a DFCO activation RPM map at 3E23A corresponds to [4A914](Explorer.html#4A914). The second surface is [4A8BA](Explorer.html#4A8BA). Both are 9 rows of coolant at 4A752 by 5 columns of state at 4A776. The state codes are 0 through 4. A mapping to physical gears is unconfirmed.

The code loads DFDE and DFE4 at 3CE72 and 3CE76. The calls at 3CF2A and 3CF3C write results to E036 and E038. At 3CF88 and 3CFA0 it **adds** those results to a running reference before comparing with DC6A. The first surface spans 750–1400 RPM. The second contains 6000 throughout. The request handling includes state 0x0200 at 3C7AC and separate delay words at 4A982 and 4A984. These are relative request thresholds. This evidence does not establish a single absolute DFCO switch or prove the behavior of every injector-cut path.

**Road speed.** The byte at [4A792](Explorer.html#4A792) has readers at 305E4, 19662 and 196D4. The source selector [4A799](Explorer.html#4A799) is 1 here. Its nonzero branch at 30C6C reaches 30E4A, reads DB7C, divides by 10 and stores DC70 at 30E5E. PID 0D identifies DC70 as vehicle speed in km/h. The alternate path uses 4A790 at 30C7C. This establishes the software selection and scale. Confirming the physical VSS pin, CAN source or wiring requires separate evidence on the donor.

**Fuel level.** The earlier 3E0C2 and 3D3DC entries correspond to 4A79C and 4A3AC. Both equal 1 here. They are read together in the paths around 28D0C and 339EC. Refer to the operand sites for each test. Changing 1 to 0 can select another branch. It cannot be assumed to turn off a whole subsystem.

## What the different images contributed

[Sources.csv](Evidence/Sources.csv) records the digests and header fields for all ten inputs. The first 0x43F80 bytes match in all four 59F HW303 1812 files, including the program slice 14000–43F7F. That slice hashes to `3f79d148299253b324718bb8705738549d4f1e080d7f26afd8b5adf3765fdfce`. The secondary M3 text at 44006 reads `S38080MZ 11191115AF S1812`. Its meaning is unresolved. The principal ID is 18120MZ.

| Compared with M3 1812-0MZ | File bytes different | Objects with changed cells | Changed cells | Identical axes |
|---|---:|---:|---:|---:|
| M2 HW303 1812-0F5 | 469 | 60 | 373 | 67/67 |
| M5 HW303 1812-0YZ | 2878 | 126 | 2171 | 64/67 |
| M7 HW303 1812-0YZ | 2878 | 126 | 2171 | 64/67 |

M5 and M7 differ only at the model digit at 43FCC. They contribute a single calibration variant. The four images therefore supply three distinct calibration bodies and one shared program. The M1 1808 file is HW304. The 5AF P3 HW303 control has different code and just three identical axis lists at the M3 offsets. Three mixed-ID files also differ in their program bytes while duplicating the M5 tail from 44026. These controls are excluded from the per-cell comparison.

Across the four references 172 objects have varying cells. Four more, 4596A, 45DE6, 4607A and 48818, have unchanged cells on changed axes. For M5 and M7 the differing breakpoints are 461C2, 46426 and 4A612. The main spark grid matches across all four. M5 and M7 differ from M3 in **63 of 288 fuel-divisor cells** and **275 of 288 load-multiplier cells**. Their secondary limiter threshold is 6500 RPM. See [all objects](Evidence/Variants.csv) or [the 176 differences](Evidence/Different_objects.csv).

### Transfer from the 256 KiB HW023 3804-ML4 reference

The [transfer ledger](Evidence/HW023_transfer.csv) accounts for all 1,455 earlier entries. HW023 words were unpacked big-endian by field width. The 1812 tables use little-endian storage. Blocks move by different amounts. A single address shift or a global two-byte swap would corrupt parts of the definition.

- 1,322 objects retained their values. 81 have matching structures and different values. Four needed changes to their storage definitions.
- Two earlier bytes became one channel vector at 4AD56. Another 46 older entries have no accepted one-to-one transfer. The XDF includes 34 native entries, including the combined vector.
- 45968 uses a 16-bit field. The old 3A1B8 scalar becomes a 16-point curve at 4839A. The pulse scheduling operand at 483D2 uses a word in this program.
- The [idle coefficient grid](Explorer.html#46882) starts at 46882 and uses five rows of four signed words. Nine calls to 3A774 supply mode indices 2, 1, 3, 4, 4, 4, 0, 3, 3. The row stepping at 3A7E0 uses eight bytes per mode. The old three-row definition missed both end rows.

### How to read the evidence

The storage checks and the role of a field answer different questions. **1,208 roles** carry over from HW023, **199** were reviewed against the HW303 program and **34** come from native observations. A direct read identifies an operand. It cannot establish every conditional use, a safe adjustment range or the meaning of an undocumented bit.

| Evidence | What it records |
|---|---|
| [Operand sites](Evidence/Operand_sites.csv) | 2,081 fixed operands and 160 indexed-base sites, including instruction bytes and destinations |
| [Lookup calls](Evidence/Lookup_calls.csv) | 93 locator calls and 256 interpolation calls, including indirect and RAM-backed cases |
| [Axis links](Evidence/Axis_links.csv) | 349 coordinate uses, including repeated calls, record selections, shared axes and alternate paths |
| [Learned defaults](Evidence/Learned_defaults.csv) | Seven RAM grids with file initializers and six interpolation sites. Live learned values can change. |
| [Diagnostic index](Evidence/Diagnostic_indices.csv) | 42 records, code-list locations, masks and alternate selections |
| [Fixed records](Evidence/Fixed_records.csv) | Channel and event records, including the six-byte event layout at 4B248 |
| [Outside XDF](Evidence/Outside_XDF.csv) | Every excluded byte range, nonzero counts, changes between variants and reasons for exclusion |

The C166-family instruction scan covers 62,566 candidate instruction positions in the chosen program spans. All 12,837 direct control-flow references tested resolve to candidate boundaries. This checks alignment without proving that every instruction executes. The inferred physical address is file position plus 4000. The startup data-page assignments let the scanned ordinary calibration operands resolve to file offsets by adding 40000 to the near addresses. Extended accesses are handled separately from the fixed-operand scan.

The locator at 35532 takes the one-past-end pointer and N−1. Sixty-six ascending lists reside in ROM. A signed list at 44E5A is rebased in RAM before lookup. Curve helpers 3556E and 355C8 and grid helpers 3560C and 35720 distinguish signed and unsigned 16-bit cells. Of 256 interpolation sites, 248 have immediate ROM bases covering 208 starting locations, two use selected pointers, and six operate on RAM data. Some banked or indexed objects share a call. Lookup count and table count therefore differ.

Of 1,218 distinct fixed operand addresses in the reviewed range, 1,205 fall inside defined objects. Remaining reads include diagnostic service masks, pointers and fixed program data. Within 44026–4AA68 the XDF covers 24,580 of 27,203 bytes. Of the 2,623 remaining bytes, 2,523 are zero in all four files. Of 3,233 varying bytes, 3,208 are represented and 25 remain outside. Three indexed records account for 14 more bytes beyond the main range. These counts describe the scan scope. They do not prove that every adjustable parameter has been found.

## Porting to the donor

Preserve two matching reads of the 1808-0MZ donor. Confirm the file layout and identification before any interpretation. Compare the program area, the locator and interpolation routines, their call operands, then each axis length, row stride and signedness. Check both shared load and RPM lists and follow the low-throttle comparisons separately. A value match alone is especially weak evidence for zero-filled tables and single-value flags. Keep the 1812 XDF separate until the 1808 evidence supports a dedicated definition.
