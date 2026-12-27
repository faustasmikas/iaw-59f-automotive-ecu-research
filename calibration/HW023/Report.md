# IAW 59F.M3 HW023 · 3804-ML4

## What the binary establishes

Start at **0x38888** for spark timing, **0x3C92A** for the pressure-dependent load calculation and **0x3D3FC** for the RPM state machine. The strongest correction to the supplied definitions is at **0x38AD0**. The first byte is a branch control. The four breakpoints before it are an internal load axis, and the signed surface begins two bytes later at **0x38AD2**.

I found one firmware image. The other attachments are previous interpretations and archive contents. I used the original bytes and the local code paths for evidence. The linked conversation was not used. All findings are for the unmodified HW023 image. The HW303/1808-0MZ layout remains unknown.

| Inventory | Result |
|---|---:|
| Distinct lookup data blocks | 241 |
| Single-row curves | 159 |
| Multi-row blocks, including discrete rows and RAM defaults | 82 |
| Total views including three uses of one shared output | 243 |
| Distinct blocks with an annotated output or control path | 52 |
| Remaining blocks with no assigned output function | 189 |
| Breakpoint arrays, including one rebased into RAM | 68 |
| Additional logical selectors or bins | 4 |
| Specific fixed address and width combinations | 1,186 |
| Individual fixed access sites | 1,826 |
| Tables and named constants in the research XDF | 234 and 83 |

**This is a static inventory, with incomplete functional identification.** Code can read a fixed operand as a threshold, a pointer, a field in a record or a value also used by a lookup. The count of fixed operands is not a count of tunable settings. The seven RAM initializers are excluded from the XDF. No firmware was edited, checksummed, flashed or tested on an ECU. No HIL work was done.

## Reading the files

- Open **Explorer.html** in a browser with JavaScript enabled. It is self-contained. Search for a file offset, signal, RAM address or call PC. Select a cell to see its ROM address and bytes. Use the fixed operand views for threshold and switch evidence. Heatmap colours are local to the current table.
- **maps.csv** orders every view by first data byte. Dimensions below are **X columns × Y rows**. X advances fastest. The last element column gives the start address of the last cell. Addresses and PCs are hexadecimal, values are decimal unless marked. Import address fields as text to preserve leading zeroes and strings such as 3E026.
- **axes.csv** lists raw breakpoints, separate temperature conversions, coordinate RAM addresses and consumers. A RAM-only description deliberately stops at the last traced signal. Names describe inputs independently of output meaning. **cells.csv** lists every view cell and the corresponding bytes.
- **lookup_calls.csv** lists PC, helper, resolved bases, dispatch and nearby stack pushes. A nested call can interrupt the local push listing. **evidence.txt** contains normalized disassembly excerpts with original opcode bytes and omitted ranges marked. **diagnostics.csv** records the PID anchors.
- **fixed_operands.csv** gives unsigned and signed readings of the same bytes. An adjacent comparison is a local instruction pair, without a guarantee about reachability or all uses. **fixed_sites.csv** and **indirect_sites.csv** preserve instruction evidence. A PEA or LEA can point to an end, a structure or an indexed base.
- **other_blocks.csv** includes record sets, selectors and pointer tables with provisional extents marked. **unassigned.csv** lists gaps after counting all indexed structures, breakpoints, mapped data and fixed accesses in the working window. **forum_check.csv** tests the supplied locations. **xdf_audit.csv** compares one copy of each distinct XDF. **inputs.csv** records the input hashes, including extracted reference files.
- **HW023_3804ML4.xdf** uses raw values and static stock breakpoint labels. It contains one definition per non-default data block. For 0x3C876 the XDF shows the IAT input. The explorer exposes the other two views. Discrete bins use ordinal labels in the XDF. Exact intervals appear in the explorer and CSVs. The XDF has no checksum support or live axis links. XML and byte ranges were checked, but loading in TunerPro was not tested. A useful import check is 0x38888, 12 columns by 24 rows, signed minimum −70 and maximum 510. At 0x3D3FC the two bytes 19 64 must display as 6500.
- **validation.txt** and **source/** supply checks and reproducible extraction code. The original binary is not duplicated.

## Evidence and limits

The 262,144-byte image spans 0x00000–0x3FFFF. SHA-256 is `6a179092fa7844303f0c9ee012203fc7e147af6b4ffe667acb7f55e27a97af4b`. The string at 0x38002 begins `S3804ML4 11191125EF S3804`. The initial stack and entry vectors are 0x44FF0 and 0x00500. The main program sets A5 to 0x40022 at 0x04064. Startup and the separate region at 0x30000 use other bases. CPU32 table instructions support Motorola CPU32-family decoding. The exact silicon part is not established by this analysis.

The main fixed-reference survey considers PCs 0x04064–0x2A051, with the working data window 0x38000–0x3EF43. This window is a survey boundary, not a declaration of editability. Three later fixed operands are separately flagged. The 71 remaining gaps cover 1,745 bytes in that window. Some contain record padding, some still have indirect references. The linear disassembly can include embedded data. Pointer arithmetic, different base registers, additional indexed code, runtime table substitution, aliases, packed flags and constants embedded in instructions can evade this survey. The helper analysis also found defaults outside the window. A second set of CPU32 table instructions near 0x37030 was not equated to the main program's lookup sites.

| Helper | Observed call sites | Interpretation |
|---|---:|---|
| 0x0B984 | 87 | Unsigned ascending word breakpoint search |
| 0x0B9C6 | 145 | Unsigned word interpolation |
| 0x0B9D4 | 37 | Signed word interpolation |
| 0x0B9E2 | 55 | Unsigned word surface |
| 0x0BA30 | 22 | Signed word surface |

All 346 identified calls have an assigned data or axis source. There are 251 absolute JSR opcodes and 95 register calls resolved from prior address loads. Unresolved dynamic targets may exist. Status **trace** means a helper-based assignment, sometimes with a manually followed register or a shared coordinate. **bank** means an indexed bank split into members. **indexed** means a separate direct-index calculation, and **default** identifies ROM bytes used to initialize a RAM object. These statuses describe storage access, not functional certainty.

### Why some earlier definitions shift by a full axis

At 0x0B996 the search predecrements its pointer. The pointer is one word past the last breakpoint. With maximum index N, the array starts at P − 2 × (N + 1). The result is a clamped coordinate with the index in the high byte and the interpolation fraction in the low byte. Values above the last breakpoint select the end coordinate. The extra argument for the 2D routine is the **byte stride**, so 24 means 12 word columns. The signed and unsigned paths use different CPU32 TBL instructions.

At 0x07A22–0x07A34, P = 0x3DF76 and N = 23 give 0x3DF46. The pointer also happens to be the beginning of the next array. At 0x23526–0x23532, P = 0x38AD0 and N = 3 give 0x38AC8. At 0x23520 the same P is tested as a byte. A pointer supplied to the locator is insufficient evidence of an axis start. Some uploaded axis entries already use the correct start.

## Signal identification

The diagnostic response routine writes 0x41 and echoes the requested PID at 0x1E658–0x1E664. Signed word offsets from 0x1EA62 select the response handlers. Standard Mode 01 encodings, the conversions in those handlers and the signal producers provide independent checks on scale.

| Signal | Evidence | Meaning used here |
|---|---|---|
| RPM | PID 0C at 0x1E846, R4523C shifted left twice via 0x1F950 | 1 RPM per internal count. At 0x0EEC6–0x0EF00 the normal calculation divides 15,000,000 by a period with separate zero, timeout and limit cases. |
| Coolant and intake air | PIDs 05 and 0F, R45166 and R45160 | °C = raw − 40. R45168 is a coolant snapshot. 0x3C816 and 0x3C856 are ADC input axes, not °C. Both use the 0x3C876 output curve, also used with 0x3C836. |
| Manifold absolute pressure | PID 0B, R4516C through 0x1F916 | 0.1 kPa per count before PID quantization. At 0x10F44–0x10F7A the normal path averages two ADC readings, multiplies by 956/1000 and adds 121 with integer arithmetic. |
| Selected pressure | R45170 via 0x11234–0x11364 and 0x11E60–0x11E6E | The source can be substituted. Axes 0x3DFE6 and 0x3DFFE keep raw units. R4516E is a separate pressure reference. |
| Throttle | PID 11 at 0x1E8E4, R45192 | The PID normalizes by R45198 − R45196. Axis 0x3DEFE uses internal counts. |
| Vehicle speed | PID 0D at 0x1E86E, R45242 | km/h. |
| Timing | PID 0E at 0x1E896, R448BC | Adds 640, divides by 5 and clamps to a byte. With the standard half-degree PID offset this supports 0.1° per internal count before truncation. No blanket conversion is applied to other signed words. |
| Oxygen sensors | PIDs 14 and 15 at 0x1E934 and 0x1E978 | R451A2 and R451A4 are divided by 5 for 5 mV PID steps. |
| Calculated load | R4518C, 0x11064–0x1113E | Derived signal capped at 30000. Physical units unresolved. PID 04 uses a different path through R4519C and R44701. No percent, mass or kPa label is assumed. |

### RPM axes

One call at 0x0EF00 supplies a single RPM input to four searches at 0x07A1A. These coordinates are useful signatures for comparing software versions.

| ROM start | Coordinate RAM | Points | RPM range |
|---|---|---:|---:|
| 0x3DF46 | 0x4560E | 24 | 650–6600 |
| 0x3DF76 | 0x45610 | 16 | 700–6200 |
| 0x3DF96 | 0x45612 | 8 | 1500–4200 |
| 0x3DFA6 | 0x45614 | 16 | 500–6500 |

The load input instead enters 0x079E8. It creates R4560A from the 12 points at 0x3DF1E and R4560C from the eight points at 0x3DF36. One signed difference axis, 0x392FC, is copied to 0x44806 after subtracting its first point at 0x22D98–0x22DB6. Its input receives the same offset at 0x23112–0x2312A.

### Row selection

R45268 is a speed-ratio class. The stock path uses the vehicle speed source R4513E, also used for PID speed at 0x0F55E, and the engine period R45238 at 0x0F670–0x0F69C. R4528A is filtered. At 0x0FB1A–0x0FB86, a match uses a relative deviation threshold, confirmation and an index plus one. Zero is also possible. The defaults copied from 0x3D47A are 330, 600, 870, 1150, 1440, 0, 0. RAM can be updated. The six-row banks select min(R45268,5) at 0x24C44. This supports a ratio-based selector without assigning a particular gear to each row. The 0x3E09A coordinate also has a conditional input path.

Five discrete 5 × 6 grids use 0x14050. It counts thresholds strictly below the input, so an input equal to a breakpoint remains in the lower bin. X boundaries at 0x3C118 are 1600, 1950, 2200 and 3150 RPM. Y boundaries at 0x3C10E are 2400, 6000, 7600, 8000 and 8400 of R45188. These grids begin at 0x3A872, 0x3A940, 0x3B204, 0x3B240 and 0x3B27C. The sign of 0x3B204 is unresolved and the raw unsigned projection is shown.

## Spark timing

| Data | X × Y | Evidence |
|---|---|---|
| **0x38888** | 12 load × 24 RPM | Signed, −70 to 510 raw. Load 0x3DF1E and RPM 0x3DF46. Direct branch at 0x23566 and blended branch at 0x2361A. |
| **0x38AD2** | 4 load × 24 RPM | Signed, −70 to 340. 0x38AC8 contains 6000, 7000, 8000, 9000 on R4518C. RPM uses 0x3DF46. Gate byte 0x38AD0 is zero in this image. |
| 0x38BC2 | 12 selected pressure × 16 ECT | Signed term added to the output of one of two derived-speed curves at 0x236C2–0x236E2. |
| 0x38D72 | 12 load × 16 IAT | Signed correction branch at 0x23A70. |
| 0x38EF2 | 12 load × 16 ECT | Signed correction branch at 0x23B58. |
| 0x397EC and 0x39D4E | 12 load × 24 RPM each | Additional gated signed timing terms. 0x397EC is multiplied by a selector-dependent 32-bit factor from 0x397D4 and divided by 1000. Specific control event unresolved. |
| 0x39C86 | 10 RPM × 6 selector values | 0x243BA–0x243DC uses a 20-byte row stride, a ten-point RPM search and a discrete row shifted left eight bits. |

**Why the timing label has strong support.** The function at 0x23510 returns D4 at 0x23796. The caller at 0x23342 stores it at R447BE. Additional terms feed R44804 through 0x233AC–0x233DC. The path at 0x22EAC uses that signal and subsequent corrections, including limits around 0x22F8C–0x22FA6. Per-channel values including R447EA pass through the 0x2328E–0x2329E dispatch, the R448D2 path at 0x22526 and the update via 0x22594. R448C4 is initialized to point to R448BC at 0x22244–0x22248. PID 0E provides a separate scale check. This supports tenths of a degree for the direct signed timing domain. It does not make every associated multiplier or threshold an angle. The export preserves raw values.

**Branch selection matters.** R451AC and R44F48 are tested first. When the direct branch is reached, zero at 0x38AD0 selects 0x38888 and skips the alternative at 0x38AD2. A second path combines 0x38888 with other terms using a blend denominator of 5000 at 0x3A0D0. The selector flag R451AC depends on load and throttle. At 0x11198–0x111EE the RPM-dependent load threshold at 0x3CF4A is 10000 throughout. The release subtraction at 0x3C8F4 is 100. In the allowed states, load above threshold or R451AB can set the flag. 0x10714–0x10736 sets R451AB when throttle exceeds 0x3C7B6 at the current RPM. The lower reference 0x3C7E6 participates in a separate normalized signal. These paths make a single unconditional “part load” or “full load” label misleading.

## Load, pressure and injection

| Data | X × Y | What is established |
|---|---|---|
| **0x3C92A** | 12 selected pressure × 24 RPM | Unsigned 7600–14500. At 0x110A6–0x110B8 a running value is multiplied by this result and divided by 10000. |
| 0x3CB6A | 12 selected pressure × 24 RPM | Unsigned 12–96. The result is combined with the IAT curve 0x3CDAA through R451F0. |
| 0x3CDCA | 12 selected pressure × 16 ECT | Multiplier via R45202 at 0x10492 and 0x11104–0x11110. |
| 0x3CF76 | 16 R4522C × 16 RPM | The X source involves throttle table 0x3D176 and R451BC. The result contributes to substitute pressure R4517A. |
| 0x3C696 | 8 selected pressure × 16 RPM | Stride 16 bytes at 0x105D4. One branch writes its result into R45192, the throttle path. |
| **0x3A8AE** | 8 load × 8 RPM | 450–914 raw. The RPM axis really does end at 4000. The filtered output R44B3E is used by a blend at 0x1C078 with thresholds 140 and 240. Injector pulse width is unverified. |
| 0x3A24A | 12 load × 16 RPM | 85–280 raw, through 0x2093C and 0x211D2 to R44914. The following code adds or subtracts 360. This supports an angular scheduling quantity. It does not establish a duration or which edge is scheduled. |
| 0x3D7A2 and 0x3D7C2 | 16 ECT points each | 800–1360 and 750–1350. The speed-reference path through 0x0A24E and 0x0A25C feeds R45522. The mode distinction remains open. |

The load computation uses a pressure-dependent subtraction and gain, the 0x3C92A factor, a term involving 0x3CB6A and intake temperature relative to 0x3C8EC, and the 0x3CDCA multiplier. After clamping, R4518C feeds the load coordinate searches. At 0x11120–0x1115A, 45 × 310 from 0x3C8EE and 0x3C8F0 scales this value by 13950/10000 for R45188. The distinction matters for the discrete grids. Conversion of this intermediate value to air mass or percent has not been demonstrated.

The most striking four-block pattern consists of 0x3E900, 0x3EA00, 0x3EB00 and 0x3EC00. All four use X = 0x3DFFE (selected pressure) and Y = 0x3DF76 (RPM). The code pairs the **first with the third** at 0x05668/0x05678 and the **second with the fourth** at 0x057D2/0x057E2. It operates on their differences via R45794 and R45796. This is a useful comparison signature. There is no verified identity with the forum's four consecutive maps.

### Four-channel pulse and phase commands

**0x3E3EC is the most useful starting point for studying the fuel calculation in this image.** Its output goes through the denominator of a pulse calculation. Directly interpreting its cells as milliseconds would reverse the effect of this factor in the ordinary branch. A physical air/fuel ratio or lambda scale has not been verified.

1. At 0x0474C the code saves the 24-point RPM coordinate. At 0x04AE6–0x04AFE the unsigned **12 × 24** surface 0x3E3EC uses R4560A (calculated load) and R456DA (saved RPM). Its raw range is 810–1000. At 0x047EC–0x04812 the **12 × 16** surface 0x3E62E supplies a load and coolant multiplier below 80 °C on the enabled path. The alternative at 0x04812 supplies 1000. Other factors and bypasses apply before R4570A at 0x04BE2.
2. The routine at 0x05A6C receives that result. Its output, stored at R457C8 by 0x04784, depends on the RPM state. State 2 uses 0x3EE4A and 0x3EE4C (1100 and 1300) and the difference between the two RPM thresholds at 0x05B0A–0x05B30. State 4 reads the second endpoint. These are factors, not RPM values. Making the two RPM thresholds identical would also make the divisor at 0x05B28 zero.
3. At 0x04C0E–0x04C74, let F be the filtered 0x3EEF8 output after the right shift at 0x04C2C. In the normal positive range, the integer operations are equivalent to the following. They omit the helper's exceptional division and overflow handling.

```text
D = floor(146 × R457C8 × F / 1000)
R456FA = min(62500, floor(R45188 × 31250 / D))
```

The 146 comes from 0x3EE48. R45188 is the scaled load signal. This shows why multiplying a table by a percentage does not necessarily increase the pulse command by that percentage.

4. State handling produces R456FC. The RAM-map routine at 0x28BEC, the correction using R44F3A at 0x04CB6 and the conditional subtraction at 0x05A2C feed R457C0 and R456FE. The paired surfaces beginning at 0x3E900 participate in the conditional processing at 0x05570–0x059EC, producing R457C2. Some paths pass R456FE through. Others clear or limit the result.
5. The call at 0x047C2 passes R457C2 to wrapper 0x0B330, together with a mode. The wrapper supplies the channel from R453D3 and calls 0x210F4. The first argument becomes R448FC at 0x212EE in the normal branch. Independently, 0x3A24A supplies a phase operand. Phase is adjusted by 360, rate limited via 0x3A450 and used relative to 720 at 0x20772–0x20784.
6. 0x2074A builds a pressure difference R4498A. 0x2081E transforms the pulse using the curves below, a conditional 1100/1000 gain, another runtime gain and state-dependent bounds. The result reaches R44930 and a saturated diagnostic copy R4490A. At 0x213FA–0x21454 a channel pointer from 0x3E3D4 receives a value scaled by 200/160 and capped at 32767 in its +2 field. This establishes a separate output quantity from phase. Timer tick duration and physical pin assignment remain open.

| Data | Axis | Use in the command |
|---|---|---|
| 0x3A1E6 | 0x3A1CE, 12 pressure differences | R44940, effective factor 4 × value / 1000 for the stock range 464–511 |
| 0x3A21E | Same axis | Signed R4493C, −87 to 387, added before limiting |
| 0x3A3CA | 0x3DFC6, 16 points from R4519E | R4493E multiplier divided by 1000, stock 1000 throughout |
| 0x3A1FE | Same axis | R4493A, added at 0x2092E only to a nonzero result |

The source of R4519E includes ADC address 0xFFF2B8 and a filtered or fallback value. Neither a voltage scale nor an injector dead-time label is assigned solely from the shape of 0x3A1FE.

### Conditions that yield a zero command

There are several paths. At 0x20904–0x20926 the state word R45640 selects the command bounds. **State 1024** branches to 0x208AA, clears D4, and bypasses the nonzero addition. States 512, 2048, 4096 and 8192 instead use the 0x208B2 branch, which also examines a call argument and threshold 0x3A1C2. These are decimal state codes. This does not prove that every transition to those states represents driver-requested overrun.

The strongest evidence for a closed-throttle transition is the following chain.

- R451A8 is the throttle state at 0x106BE. State 1 has a low-throttle comparison at 0x10650, with a return comparison at 0x10688. 0x07608 uses this state and an additional test or timing condition to form R4566F.
- 0x076EE checks coolant and IAT against R45662 and R45664. Those thresholds come from 0x3E296 using a coolant snapshot, and 0x3E294 (40 raw, 0 °C). The enabled paths compare RPM to a runtime reference **plus** the 0x3E23A or 0x3E1E0 result. Both are 5 × 9 tables on a state coordinate and coolant. The values are offsets. At 0x07740 or 0x0775A the request R45673 becomes 1 or 2.
- 0x06FF8–0x0703C can enter state 512 and select the 120 or 50 timing argument from 0x3E2A8 or 0x3E2AA. The time unit is unresolved. The 0x07764 routine also uses 0x3E306 and 0x3E2AC as RPM offsets. It can issue request 3 at 0x0789A or 0x078A4. In the 0x0715C dispatcher this request selects state 1024 at 0x071D6. Other requests take other branches.
- A separate optional routine at 0x05C62 can set R457BD and thereby clear R457C2 at 0x047A0. The byte at **0x3EE57 is already zero**, so 0x05C6A skips that routine in this image. Its RPM comparisons and 0x3EE84 curve do not explain the independent state-1024 path.

This trace shows which logic can request a zero pulse. It does not establish a single global deceleration fuel-cut switch, or prove that a zero request results in a particular measured injector waveform in every mode. The RPM curves 0x3B41E and 0x3B440 are compared with R4518C at 0x17DD0–0x17E30. The same code checks coolant against 100 raw, or 60 °C, and checks the RPM flag. Those comparisons alone do not identify their final function.

## RPM state machine

| File offset | Original | Function and evidence |
|---|---:|---|
| 0x3D3FC | 6500 | Primary RPM comparison, R45250 |
| 0x3D3FE | 6530 | Secondary RPM comparison, R45252 |
| 0x3D400 | 50 | Release margin, R45254 |
| 0x3A3FC | 0 | Excess RPM bin width. Zero bypasses 0x3A3F0. |
| 0x3A3FE | 1000 | 32-bit timer argument at 0x21DCC. Tick duration unresolved. |

The thresholds load at 0x0E756–0x0E762. The state variable R4525A is updated at 0x0F050–0x0F0BE from R4523C. The table shows one execution at a time. Unlisted inputs leave the state unchanged.

| Current state | Condition | Next state |
|---:|---|---:|
| 0 | RPM ≥ 6500 | 2 |
| 2 | RPM ≥ 6530 | 4 |
| 2 | RPM < 6500 | 8 |
| 4 | RPM < 6530 | 2 |
| 8 | RPM ≥ 6500 | 2 |
| 8 | RPM < 6450 | 0 |

R45259 is set when RPM ≥ 6500 or the updated state is 8. At exactly 6450 the state-8 release comparison does not clear. The control code at 0x21D80–0x21E68 tests R45259. With stock divisor zero it uses **filtered** RPM R45240 above the secondary threshold or a timer result. The six words at 0x3A3F0 are 20, 30, 50, 80, 100, 100 and belong to the bypassed branch. R44946 and R44954 subsequently affect event scheduling at 0x21128–0x211BE. The threshold state and final actuator action are different pieces of evidence.

The tempting 7000 and 8000 words at 0x3D3C6 and 0x3D3C8 control averaging of R451A2. At 0x11754–0x117C8 the code enters above 8000, stores three samples and combines them with the current sample using a right shift by two. Below 7000 it returns to direct copying. These are upstream oxygen-signal filtering thresholds.

The 24-point timing RPM axis stops at 6600. The locator clamps above its final breakpoint. A different RPM threshold does not create calibrated high-speed cells. No 7000 RPM calibration is proposed or validated here.

## Review of the supplied sources

The 12 directly attached XDFs reduce to three distinct files by content. The reports ZIP supplies a fourth. The audit covers 432 definitions across those four, counting the same definition again if it appears in a different file. 178 match the size and shape of an identified block or axis, of which 11 disagree on signedness. Another 48 have size conflicts and 107 start inside a mapped block. A subrange can be intentional. The rest are fixed access comparisons or unresolved. A match does not validate names, units or equations.

- The redline XDF's 0x38AD0 four-word “OVERREV_RETARD” spans a control byte and part of another object. Its purported RPM points are load points.
- Its 0x39C86 entry exposes only the first of six rows. Its 0x3A024 “HIGH_RPM_STEP” covers twice the verified length. The actual signed 12-point curve is indexed by the pressure reference at 0x3E00E.
- Its three RPM state-machine words agree with the code. The exact character of the resulting intervention cannot be inferred just from the three values.
- The forum post's offsets are all outside this file. Even assuming 304 KiB means 0x4C000 bytes and subtracting the size difference of 0xC000 fails. 0x44454 would land inside axis 0x38438, 0x497E2 at a nine-point signed coolant curve 0x3D7E2 and 0x4A2A2 inside curve 0x3E296. The 0x465FE–0x46690 and 0x467F4–0x46860 ranges also imply 74 and 55 words respectively under the inclusive-last-word convention, inconsistent with the stated 16 and 60.

## Applying this work to HW303

Keep the source image hash, raw axis sequences, table hashes and relationships between signals and lookups. First establish the new image's size, CPU, endianness and file-to-memory layout. Search for several complete breakpoint sequences in both byte orders. Verify each candidate using the new program's own stride, signedness, source signal and result consumer. Good independent anchors are the four shared RPM grids, load versus selected pressure, the temperature conversions, the two timing branches and the adjacent RPM state thresholds. A matching curve or offset alone is insufficient. None of the HW023 addresses or definitions here is validated on HW303.
