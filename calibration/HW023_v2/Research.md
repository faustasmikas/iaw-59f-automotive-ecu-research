# Fiat Punto 1.2 8V · IAW 59F.M3 HW023 · 3804-ML4

**The main Fiat spark and fuel tables both use calculated load × RPM.** The ECU first uses selected manifold pressure, RPM, intake air temperature, coolant temperature and a pressure reference to produce load. It also has throttle-based tables, including a way to estimate pressure. In the supplied Ducati ST4s file, throttle and RPM drive both main tables directly.

This release applies to the **262,144-byte Fiat image** beginning its calibration identification with `S3804ML4` at `0x38002`. No HW303 / 1808-0MZ image was available. All addresses below refer to the untrimmed HW023 file with a zero base unless a different ECU is named. `R` denotes a RAM address. Numeric values are decimal unless stated otherwise.

## Start here

1. Open [Explorer.html](Explorer.html) locally in a browser. It contains the stock values and works offline. Under **Ignition** or **Fuel**, expand **Calculate the load column from MAP and RPM**. Set a pressure, speed, intake temperature, coolant temperature and reference. The result links to the two bracketing cells in both maps.
2. Select a grid cell to see the corresponding value in the other map. **Units** shows supported conversions. **Raw** shows stored counts. **Export CSV** saves the current table. The pressure pair works the same way. On `3C876`, select the sensor whose ADC axis you want to inspect.
3. In TunerPro, open the original Fiat binary and **one** definition below. Choose **Category** in the parameter tree to see functional groups. Search by an address such as `38888`. Each title ends in the file offset.

| File | Choose it for | Scope |
|---|---|---|
| [Units XDF](HW023_3804ML4_units.xdf) | Reading timing, temperature, pressure, voltage and other supported scales | 1,387 entries, 47 groups. 191 converted values or tables and 95 converted axis instances. Stock labels are fixed. |
| [Grouped raw XDF](HW023_3804ML4_grouped.xdf) | Checking ROM counts and signed values | Same 1,387 entries with fixed stock axis labels. Conversions appear in the descriptions where available. |
| [Linked raw XDF](HW023_3804ML4_linked.xdf) | Following shared breakpoint arrays | Adds 68 arrays in five groups. 291 axis links. Discrete and nonphysical labels remain fixed. |

The two fixed-label files keep the original axis labels even if the underlying breakpoints change. In the linked file, an axis can serve many maps. The files cover **254 tables, curves and indexed records** plus **1,133 scalar operands**. Each has a short description of the observed use. These include filters, selectors, diagnostic comparisons and fixed configuration data. Inclusion does not establish that a value is safe to change. The new catalog retains the 317 earlier Fiat definitions and adds 1,070 before counting the breakpoint arrays.

**Import checks** — `3D3FC` should show 6500 from bytes `19 64`. `38888` should have 12 columns and 24 rows. Its raw signed range is −70 to 510, displayed as −7.0° to 51.0° in the units file. At 14 V, `3A1FE` should show 143 counts or 0.286 ms. If these differ, check the exact file, address base and byte order before relying on the display.

## Which signal selects which cell

X is the column, Y is the row. Each step to the right in these word tables advances two bytes. A step down in a 12-column table advances 24 bytes.

| Fiat start | Shape, X × Y | X source | Y source | Meaning |
|---|---|---|---|---|
| `38888` | 12 × 24 | Calculated load `3DF1E` | RPM `3DF46` | Main signed spark advance, direct and blended paths |
| `3E3EC` | 12 × 24 | Calculated load `3DF1E` | Saved RPM coordinate from `3DF46` | Main fuel divisor, raw 810–1000 |
| `38AD2` | 4 × 24 | Calculated load `38AC8` | RPM `3DF46` | Alternative signed timing surface. Stock gate `38AD0` is zero. |
| `3A24A` | 12 × 16 | Calculated load `3DF1E` | RPM `3DF76` | Injection phase, 85–280 crank degrees. Exact physical zero and pulse edge unresolved. |
| `3C92A` | 12 × 24 | Selected MAP `3DFE6` | RPM `3DF46` | Pressure-derived load multiplier, divided by 10000 |
| `3CB6A` | 12 × 24 | Selected MAP `3DFE6` | RPM `3DF46` | Intake temperature sensitivity in the load model |
| `3CDCA` | 12 × 16 | Selected MAP `3DFE6` | Coolant `3E056` | Coolant multiplier in the same model |
| `3D176` | 16 × 8 | TPS `3DEFE` | Idle actuator `3E0A4` | Correction added to the throttle input of the pressure model |
| `3CF76` | 16 × 16 | Corrected throttle `3C90A` | RPM `3DF76` | Modelled pressure used by substitution and tracking paths |
| `3C696` | 8 × 16 | Selected MAP `3DFFE` | RPM `3DF76` | Replacement throttle counts on a fault branch |

**Three signals that are easy to confuse**

- `R4516C` supplies OBD PID 0B. The signal has 10 internal counts per kPa. `R45170` supplies the selected pressure coordinate. A fallback can change it.
- `R4518C` supplies the 12 load points **1000, 1500, 2000, 2500, 3000, 3500, 4000, 5000, 6000, 7000, 8000, 9000**. Its absolute physical unit is unresolved. A separate scaled version is stored in `R45188`.
- `R44701` supplies OBD PID 04. It depends on a rate derived from scaled load and speed, plus reference pressure. Using a logged PID 04 percentage as a direct column label would select the wrong cells.

### Worked example

Both rows use 3,000 RPM, 20°C intake, 90°C coolant and a 101 kPa reference. These are steady-input examples. The reference defaults to 101 kPa on one branch and can be restored or updated on others.

| Selected MAP | Load counts | Main column selection | Base spark cells | Fuel divisor cells | PID 04 byte |
|---|---:|---|---|---|---:|
| 50 kPa | 3,989 | 250/256 from 3,500 to 4,000 | 32.0° and 32.0° | 1000 and 1000 | 58 |
| 100 kPa | 9,596 | Clamped at 9,000 | 15.7° | 913 | 142 |

At 50 kPa, the corresponding spark words are `3899A` and `3899C`. The fuel words are `3E4FE` and `3E500`. The example shows stored base cells. Other branches, trims and timing corrections can change the final commands. The [288 input combinations](Evidence/Load_grid.csv) and [288 stored map pairs](Evidence/Map_pairs.csv) use different X axes.

### What the fuel number changes

The main lookup at `04AF8` feeds the working factor. When the main path is active and the other factors are fixed, **a larger divisor gives a shorter calculated pulse**. A smaller divisor gives a longer one, subject to integer rounding and limits. In an isolated calculation with scaled load held at 5,564 and pressure change at zero, final divisor counts of 1000 and 810 produced 1,190 and 1,470 intermediate counts respectively. This is before downstream processing.

There is no established conversion of the `3E3EC` cells to milliseconds, AFR or lambda. The 2 µs timing inference below applies to command intervals. The physical units of these two quantities must stay separate.

## What the motorcycle files established

The eight archives yielded six distinct XDFs with 669 definitions and one 256 KiB ST4s binary. The two MTS1000 archives were byte-identical. The ST4s file allowed code checks. For the other bikes only definitions were available. See the [23 comparisons](Evidence/Motorcycle_comparison.csv) and [file manifest](Evidence/Motorcycle_inputs.csv).

- **Shared implementation.** A 250-byte block of lookup routines matches exactly at Fiat `0B984` and ST4s `08854`. The binary comparison found no full, even-aligned matches in the ST4s range `38000–3FFFF` for the 179 nonconstant data blocks from the earlier Fiat catalog or its 68 physical breakpoint vectors. That result applies to this exact-match test only.
- **Throttle.** Both read ADC register `FFF2B6`. The ST4s code maps 20 ADC values through `3A18A → 3A1B2` before locating throttle on `39D70`. It uses 20 throttle columns and 32 RPM rows for `38028` fuel and `3C2EC` spark. The Fiat uses a gain, filters and a learned lower reference. Its PID 11 normalizes by a changing span. The Fiat XDF therefore keeps TPS in counts. A bike conversion of X/100 to throttle degrees has no demonstrated basis here.
- **Idle and dwell.** The ST4s definition calls `3C2A8` idle RPM and marks it as a nonfunctional backport. The binary indexes it by voltage and feeds the coil timer. The Monster 28640191B definition places idle at `39ED0`. That address in the supplied ST4s file is indexed by engine temperature and compared with speed. The Fiat counterparts were identified independently.
- **Phase.** ST4s `3B862` adjusts a feedback factor centred at 40000. The Monster phase location `3BDA4` leads to a scheduling routine in the ST4s binary. The Fiat phase location is `3A24A`.
- **Byte order and file size.** The 5AM XDFs declare 320 KiB and many little-endian fields. The MTS1000 definition has an internal 1098 title. Six starts in the Monster 96508702B XDF are outside its declared region. All of these are reasons to confirm candidate labels in code.

### Timing and voltage

The 5AM GuzziDiag definition gives X/500 ms for an injector trim at `4C002`. The Fiat scheduler gives independent support for the same scale on specific pulse and dwell terms. The duration conversion is **code-derived and has no scope or bench confirmation**.

| Fiat definition | 12 V | 14 V | Interpretation |
|---|---:|---:|---|
| `3A1FE` | 310 → 0.620 ms | 143 → 0.286 ms | Added only to an already nonzero injector command |
| `3B2EC` | 2150 → 4.30 ms | 1750 → 3.50 ms | Initial or fallback coil dwell before corrections |
| `3B312` | 1.065 | 1.015 | Dwell feedback multiplier |
| `3A3CA` | 1.000 | 1.000 | Pulse multiplier, unity across the stock curve |

All four refer to `3DFC6`. [Voltage_curves.csv](Evidence/Voltage_curves.csv) gives all 16 points. The `3B332` ceiling of 7000 is in dwell counts. The temperature curve at `3C876` is shared by IAT, coolant and a third input. Only one storage definition is needed.

## Speed thresholds and the 7,000 RPM question

| Offset | Stock value | Observed behavior |
|---|---:|---|
| `3D3FC` | 6500 RPM | From state 0, reaching this threshold enters state 2. |
| `3D3FE` | 6530 RPM | State 2 enters state 4 at or above this speed. This is also the upper endpoint of a divisor ramp. |
| `3D400` | 50 RPM | In state 8 the hold clears strictly below 6450 RPM. |
| `3A3FC` | 0 | Stock path bypasses the six unused excess-speed bands at `3A3F0`. |
| `3A3FE` | 1000 counts | With the speed flag active, intervention can be requested on elapsed count or when filtered RPM is strictly over 6530. Tick duration unresolved. |
| `3D46C` | 6600 RPM | P0219 diagnostic threshold. `3D46A` is zero in this file. |

The 24-point axis `3DF46` ends at **6600 RPM**. At 6500 RPM the packed coordinate is `16C0`, at 6530 it is `16D3`, and at both 6600 and 7000 it is `1700`. Raising a threshold would not extend this axis. The 16-point injection phase axis `3DF76` already ends at 6200. Changing a shared breakpoint affects every lookup that uses it. The two speed thresholds also form a divisor in the control code.

Other similar numbers have independent roles. The 6500 at `3B3F2` belongs to the P1531 relay path. The 7000 at `3D3C6` belongs to oxygen sampling, `383C0` to coil feedback and `3D4EE` to calculated load. The low-throttle pulse-zero branch also has its own gate at `3EE57`. Neither the grouped definitions nor the tests change any stock behavior.

## Other useful groups

- **27 and 30** — Fan temperature requests use 97°C and 101°C with 3°C hysteresis. They clear strictly below 94°C and 98°C on those paths. Normal idle `3D7C2` reaches 750 RPM at 80°C and above. Alternate `3D7A2` ends at 800 RPM. Ignition also reads their last cells.
- **34 and 10** — The speed ratio classifier uses five active defaults at `3D47A`, plus an unmatched state. Its CAN speed input, filters and learned references matter if the installation lacks the Punto speed source. [Ratio_references.csv](Evidence/Ratio_references.csv) shows overlapping acceptance bands. No Fiat 126p gear numbers are assigned.
- **19–22 and 45** — Upstream and downstream trim reporting, learned fuel corrections and the two-stage oxygen response test use different paths. The test can temporarily select divisor multipliers of 0.9 and 1.1 and a 2,000 RPM idle override. It restores the multiplier to unity on exit.
- **36–47** — Signal checks, output checks and diagnostic routing. The [48 diagnostic indices](Evidence/Diagnostic_indices.csv) support identification of code paths. The [Mode 01 index](Evidence/OBD_PIDs.csv) connects 19 handlers, including the two support masks, to diagnostic variables.

## Evidence and limits

[Methods and verification](Evidence/Methods.md) gives the arithmetic, trace locations, test commands and scope. [Functions.csv](Functions.csv) indexes groups. [Parameters.csv](Parameters.csv) contains all descriptions, formats, limits observed in the stock bytes and code references. [Axes.csv](Axes.csv) records the source coordinates, vectors and users.

The three XDFs pass structural, byte, sign, range, category, link and non-overlap checks. The browser viewer passed 2,910 render checks. Selected ROM arithmetic was executed in an isolated emulator. **Native TunerPro loading, a live ECU, electrical timing and HW303 compatibility remain untested.** The stock image passes its observed byte-sum comparison. No checksum correction or modified firmware is included.

The linked file describes 24,883 bytes of a 28,484-byte survey window. The [58 remaining spans](Evidence/Outside_XDF.csv) include records, pointers, padding and unresolved data. Seven [learned-table defaults](Evidence/Learned_defaults.csv) outside that window are documented separately. A fixed operand can be a selector, a bit mask or a limit, and extra indirect paths can escape a static scan. This is a research catalog, with no claim that every adjustable parameter has been found.
