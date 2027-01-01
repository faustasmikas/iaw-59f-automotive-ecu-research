# How the 59F uses the calibration

**For the actual [320 KiB spare read](../bench/1808-0MZ-fgtech.md)** use the [1808 map and pulse offsets](../calibration/HW303_1808/README.md). Examples labelled 1812 below retain their original file addresses.

The two Fiat studies follow the same broad signal path. Their files use different processors, byte order and offsets. All addresses below are hexadecimal **file offsets** for the listed input. RAM names in the state section describe runtime variables. Each table shape is **rows × columns**.

## From the sensors to a cell

1. **Pressure selection.** The ECU has both measured and selected manifold pressure. The selected signal may be filtered or substituted. A separate path estimates pressure from speed and corrected throttle. A MAP reading in a log can therefore differ from the value used by a lookup.
2. **Air calculation.** RPM and selected pressure choose a pressure multiplier and an intake temperature term. Coolant correction and a pressure reference influence the result. In the 1812 file, a multiplier of 13,000 represents a factor of 1.3000 at that stage.
3. **Load lookup.** The computed value selects among 1,000, 1,500, 2,000, 2,500, 3,000, 3,500, 4,000, 5,000, 6,000, 7,000, 8,000 and 9,000. The unit of these internal counts is unresolved. A throttle opening, MAP in kPa, OBD PID 04 percentage or MultiECUScan kg/h value cannot be used directly as this column number. The [stationary 1808 test](../bench/1808-0MZ-lab04.md) distinguishes the measurements.
4. **Spark.** The main grid contains signed numbers. The program can blend or correct the result before the coil event. The reported timing output supports 0.1° per count. Using that scale for an intermediate map remains provisional. A separate four-column branch has a separate load axis. Calling it a wide-open-throttle map would require more evidence.
5. **Fuel.** The main grid contributes to a divisor. Other terms and branches affect the eventual command. Neither milliseconds nor target air–fuel ratio can be read directly from one cell. Injection phase and injector duration are separate quantities.

| Data | HW023 3804-ML4 | HW303 1812-0MZ | Grid |
|---|---|---|---|
| Main spark | `38888` | `4440C` | 24 × 12 |
| Alternate spark | `38AD2` | `44656` | 24 × 4 |
| Fuel divisor | `3E3EC` | `46BA0` | 24 × 12 |
| Pressure multiplier | `3C92A` | `497E2` | 24 × 12 |
| Intake air sensitivity | `3CB6A` | `49A22` | 24 × 12 |
| Coolant multiplier | `3CDCA` | `49C82` | 16 × 12 |
| Calculated load axis | `3DF1E` | `4A5FA` | 12 points |
| Engine speed axis | `3DF46` | `4A622` | 24 points |
| Pressure axis | `3DFE6` | `4A6C2` | 12 points |

The [1812 lookup traces](../calibration/HW303_1812/Findings.md) and [3804 calculations](../calibration/HW023_v2/Research.md) give the supporting instructions. In the comparison Ducati ST4s file, TPS and RPM drive the main tables directly. Transferring those labels to the Fiat would be misleading.

## Volumetric efficiency for a standalone ECU

The [VE study](../analysis/VE.md) derives a provisional MAP-based 24 × 12 grid from the 1812 air calculation and gives a separate Speeduino projection. It uses 40 °C intake air to remove the 59F additive temperature term, with 90 °C coolant. The [interactive viewer](../analysis/59F_HW303_VE.html) can also display relative filling without choosing an absolute mass scale. There is no confirmed conversion to physical VE from the multiplier or fuel divisor alone.

The [Speeduino lambda and spark study](../analysis/speeduino/README.md) replays the load calculation before sampling the divisor at `0x46BA0` and signed ignition table at `0x4440C`. The [cell audit](../analysis/speeduino/Speeduino_59F_cell_audit.csv) separates counts from the provisional conversions. For example, 3,000 RPM and 100 kPa at the study temperatures give 9,276 load counts. Both lookups use the last column at 9,000. The resulting divisor is 913 and the base spark value is 157 counts. These describe one operating branch of the 1812 reference.

## Worked example at 3,000 RPM

Open the [1812 load calculator](../analysis/59F_HW303_Load.html) locally. Set intake air to 20 °C, coolant to 90 °C and reference pressure to 101 kPa. The [precomputed grid](../analysis/59F_1812_load_grid.csv) gives these steady-input examples.

| Selected pressure | Computed load | Columns | Weights | Base spark cells, raw |
|---|---:|---|---|---|
| 55 kPa | 4,402 | 4,000 and 5,000 | 60.16% and 39.84% | 320 and 300 |
| 75 kPa | 6,463 | 6,000 and 7,000 | 53.91% and 46.09% | 270 and 230 |
| 80 kPa | 6,968 | 6,000 and 7,000 | 3.52% and 96.48% | 270 and 230 |

At 75 kPa the speed is exactly on a breakpoint. Only two load cells contribute. Between two speed breakpoints, the table can use four neighbouring cells. The model's estimated PID 04 for this example is 37.65%. Substituting 37.65% of the axis maximum would pick entirely different cells. The example predicts which cells are involved in this model, without measuring actual timing or exhaust mixture.

## Changing injector size

The [1812 pulse trace](../analysis/injectors/README.md) separates the mixture request from the gain and offsets used to drive the injector. A fixed rail gauge pressure gives a larger differential across the injector as MAP drops. The firmware indexes two curves with a reference-minus-manifold pressure signal. The voltage gain at `0x485D2` multiplies the request before the signed pressure addition, minimum pulse checks and voltage addition. No injector flow constant in cc/min has been established.

The [offline calculator](../analysis/injectors/Explorer.html) compares 3.0 and 3.5 bar gauge examples using FIC 365 data. Its local BIN check identifies candidate offsets by following known instruction patterns. The [M3 1808 spare](../calibration/HW303_1808/Explorer.html#4C5B2) has its unity voltage gain at `0x4C5B2`.

## Main fuel map at low load and high RPM

In the HW303 **1812-0MZ** [explorer](../calibration/HW303_1812/Explorer.html#46BA0), click **Fuel divisor** or search for `46BA0` in **11 Fuel calculation**. The full title is **Main fuel divisor by calculated load and RPM**. The 1808 spare has the [same raw grid at `0x4ABA2`](../calibration/HW303_1808/Explorer.html#4ABA2). The complete running strategy still needs validation.

The first three columns are calculated load **1,000, 1,500 and 2,000**. All 72 cells in those columns contain **1,000** across the 24 RPM rows, including 5,000, 5,100, 5,300, 5,600, 5,900, 6,200 and 6,600 RPM. Their flat appearance can make this grid easy to overlook. The pressure multiplier at `497E2` affects the calculated load used for both spark and fuel. Changing it can move both lookups.

**When this grid controls the divisor**, a smaller divisor increases the calculated pulse term. With all other terms fixed and no limiting, the idealized change is `100 × (old divisor / new divisor − 1)` percent. The firmware treats 1,000 as a neutral factor. Interpreting raw values divided by 1,000 as a base lambda request is plausible. The absolute scale remains unverified.

The [divisor trace](../analysis/46BA0.md) and [chart](../analysis/59F_1812_fuel_divisor.png) show how throttle can impose a richer value. At 5,600 RPM and 5,000 calculated load, the cell reads 970. With the throttle ceiling enabled and fully blended, `0x47038` limits it to 880. Feedback states 2 and 8 can skip both and supply 1,000 on this reference. A separate speed intervention can change the result again near the limiter.

### Worked example at 5,600 RPM

In the [load calculator](../analysis/59F_HW303_Load.html), select **Fuel divisor** and use 30 kPa selected manifold pressure, 20 °C intake air, 90 °C coolant and 101 kPa reference pressure. The [model](../analysis/59F_1812_load_grid.csv) gives **1,745 load counts** at 5,600 RPM. The 1,500 column contributes 131/256 and the 2,000 column contributes 125/256. At this exact RPM only one row contributes.

| 1,500 cell | 2,000 cell | Replayed grid result | Idealized change in the inverse term |
|---:|---:|---:|---:|
| 1,000 | 1,000 | 1,000 | Baseline |
| 1,000 | 950 | 975 | +2.56% |
| 950 | 950 | 950 | +5.26% |

These are [offline interpolation tests](../analysis/load-model/fuel_check.py) using a temporary table. Actual fuel delivery was not measured. An edit at 2,000 also affects interpolation toward 2,500. An edit at 5,600 RPM can affect both neighboring RPM intervals.

### When a change may have no effect

- **Oxygen feedback and fixed values.** The 1812 upstream feedback routine writes the state byte `D961` at `26E64` and `26EAC`, among other sites. At `3DCCC–3DCF8`, state 2 with `4708E` nonzero (reference 1) supplies 1,000 directly to `E0B6`. State 8 supplies `476CE` (also 1,000 here). Both paths skip the grid. The feedback checks at `26DD6–26DFA` include a load ceiling of 20,000 throughout `45DB2` and speed bounds of 600 and 7,000 RPM at `45DD2/45DD4`. High RPM alone cannot establish open-loop operation. Other conditions apply.
- **Updates and corrections.** When `DFEF` is clear, the branch at `3DCFC–3DD00` reuses `E08C`. On an update, the [grid call](../calibration/HW303_1812/Evidence/Lookup_calls.csv) at `3DD16` uses load `DFC4`, saved speed coordinate `E086` and a 24-byte row stride. Corrections and a selector precede the denominator calculation at `3DE50–3DE94`. A separate trim term `D968` is checked at `3DEFC`.
- **Closed-throttle overrun.** If deceleration fuel cut (DFCO) is active and injector pulses have stopped, a richer divisor alone cannot restore injection. Low load with the throttle slightly open can behave differently.

For a real test, establish whether injection is active first. Log RPM, throttle, manifold pressure, injector pulse width, fuel-system status and trims if available. Compare with a wideband lambda measurement under stable conditions. A lean exhaust reading during fuel cut does not establish a lean mixture during combustion. Live state selection and the 1808 calibration remain unverified.

## Rev limiter on HW303 1808-0MZ

The [spare ECU limiter trace](../analysis/limiter/README.md) follows the 6,500 and 6,530 RPM thresholds, 50 RPM release margin and a separate filtered-speed and timer test that can suppress injector events. The timing branch changes an angle. No fuel-cut versus spark-cut selector has been verified. This is separate from deceleration fuel cut.

## Why names include State 32 or State 128

The software uses numeric codes for operating modes. Several routines store powers of two in one variable. The numbers are decimal in these names. An equality test against 32 (`0x20`) is different from testing whether bit 5 is set in an arbitrary mask. The same number can occur in unrelated routines.

| 1812 variable | Observed use | Concrete example |
|---|---|---|
| `DFFA` | Operating code assigned by the main transition logic | At file offset `1983C` a timing path reads this word and compares it with 128 |
| `D226` | Saved operating code | The path at `19DC0` compares the saved word with 32 |
| `D1D4` | Timing routine's own state | At `19974` this path stores 128. A different branch at `19876` stores 2 |
| `D9C9` | Separate rear oxygen feedback sequence | The path at `27E76` stores 32 after loading a timer from `4620E` |

For the optional spark correction, the 1812 M3 file has a nonzero enable at `45A55`. The branch also requires the saved state to equal 32, speed below 920 RPM, load below 5,000 and an inhibit clear. A signed speed change feeds the calculation. The limits are −30 and +30 raw. The conditions fit a low-speed correction, but they do not prove that every occurrence of 32 means idle.

In another path the operating code 128 precedes a throttle-change window with strict bounds of 1 and 15 raw counts, plus an RPM boundary of 1,600. Elsewhere the timing routine can set its own code to 128. Distinguish the code being **tested** from the code being **assigned**. Neither label is a value to enter in the editor.

## Limits, overrun and body signals

* **Speed limit.** The 1812 reference uses 6,500 and 6,530 RPM thresholds and a 50 RPM release margin at `4A2A0–4A2A4`. HW023 uses `3D3FC–3D400`. The tested unsigned 1812 lookup clamps at the last speed point, 6,600 RPM, while load interpolation can continue. Other corrections, diagnostics and limiting decisions still run. That observation does not establish a safe 7,000 RPM calibration.
* **Overrun.** The [HW023 DFCO analysis](../calibration/notes/HW023_DFCO.md) shows that the thresholds at `3E23A` and `3E306` are offsets applied to a changing reference. Coolant, speed-ratio class, throttle, delays and prior state matter. The [boundary examples](../calibration/notes/HW023_DFCO.csv) fix the reference at 750 RPM for comparison.
* **CAN output.** The [1812 M3 scheduler](../analysis/can/Transmit.md) has three populated outputs. `0x0DD` carries engine status about every 50 ms when the controller is available. `0x701` carries node status after initialization, on a software request and after a timer expires. `0x0C7` is event-only. [The two isolated 1808 captures](../bench/can/lab010/README.md) show the first two with no ACK. A busy-object recovery model explains the 260 ms groups.
* **Engine status.** In [the 1812 transmit record](../analysis/can/Evidence.md#engine-output-0x0dd), `0x0DD` includes the low byte of coolant temperature plus 40, a raw pulse-related index and engine speed in 32 RPM steps. Substitution or a skipped update can make the temperature or RPM misleading. [The bench capture](../bench/can/README.md) matches the ID and DLC with zeros in both fields. Verify the scaling against varying inputs before applying it to 1808.
* **Vehicle speed.** The [HW303 M3 1812 receive records](../analysis/binary/Review.md#road-speed-and-fuel-level) link ID `0x0E5` to DB7C and the speed result at DC70. M2 and M3 select this path. M5 and M7 carry the same records but select another branch. The [HW023 VSS study](../calibration/HW023_VSS/VSS.md) also traces CAN ID `0x0E5` and found no automatic fallback on that older file. The physical source on HW303 1808 remains unknown.
* **Fuel level.** The [HW303 M3 1812 record](../analysis/binary/Viewer.html#4AF8E) for ID `0x0F0` routes its sixth byte to DB82. On the selected path the ECU multiplies this byte by 10 and compares it with 160 and 200 internal counts. In [the HW023 trace](../calibration/notes/HW023_fuel_level.md) this ID influences diagnostic recording. That trace found no direct fuel-level input to injection duration, timing or the limiter. A missing bus can affect several signals at once. See [the HW023 input cases](../calibration/notes/HW023_level_modes.csv).
* **Values equal to one.** A stored 1 may select a mode, serve as a count, identify a bit or enable a test. Read the individual comparison in the [HW023 inventory](../calibration/notes/HW023_stock_ones.csv). Treat an unknown zero case as unresolved.

## Comparing files

Use the [HW303 variant comparison](../analysis/HW303_comparison.html) and its [CSV](../analysis/HW303_map_comparison.csv) for the four 1812 files. For the architecture change see [HW023 vs HW303](../analysis/M3_HW023_vs_HW303.html), [comparison data](../analysis/M3_HW023_vs_HW303.csv), [earlier matches](../analysis/M3_HW303_table_matches.html) and [match list](../analysis/M3_HW303_table_matches.csv). The newer [1812 evidence tables](../calibration/HW303_1812/Evidence) take precedence over early similarity matches. Family, byte order, axes, dimensions and code references all matter. There is no single offset shift that safely converts the two XDFs.
