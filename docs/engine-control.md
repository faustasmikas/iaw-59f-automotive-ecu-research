# How the 59F uses the calibration

The two Fiat studies follow the same broad signal path. Their files use different processors, byte order and offsets. All addresses below are hexadecimal **file offsets** for the listed input. RAM names in the state section describe runtime variables. Each table shape is **rows × columns**.

## From the sensors to a cell

1. **Pressure selection.** The ECU has both measured and selected manifold pressure. The selected signal may be filtered or substituted. A separate path estimates pressure from speed and corrected throttle. A MAP reading in a log can therefore differ from the value used by a lookup.
2. **Air calculation.** RPM and selected pressure choose a pressure multiplier and an intake temperature term. Coolant correction and a pressure reference influence the result. In the 1812 file, a multiplier of 13,000 represents a factor of 1.3000 at that stage.
3. **Load lookup.** The computed value selects among 1,000, 1,500, 2,000, 2,500, 3,000, 3,500, 4,000, 5,000, 6,000, 7,000, 8,000 and 9,000. The unit of these internal counts is unresolved. A throttle opening, MAP in kPa or OBD PID 04 percentage cannot be used directly as this column number.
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

## Worked example at 3,000 RPM

Open the [1812 load calculator](../analysis/59F_HW303_Load.html) locally. Set intake air to 20 °C, coolant to 90 °C and reference pressure to 101 kPa. The [precomputed grid](../analysis/59F_1812_load_grid.csv) gives these steady-input examples.

| Selected pressure | Computed load | Columns | Weights | Base spark cells, raw |
|---|---:|---|---|---|
| 55 kPa | 4,402 | 4,000 and 5,000 | 60.16% and 39.84% | 320 and 300 |
| 75 kPa | 6,463 | 6,000 and 7,000 | 53.91% and 46.09% | 270 and 230 |
| 80 kPa | 6,968 | 6,000 and 7,000 | 3.52% and 96.48% | 270 and 230 |

At 75 kPa the speed is exactly on a breakpoint. Only two load cells contribute. Between two speed breakpoints, the table can use four neighbouring cells. The model's estimated PID 04 for this example is 37.65%. Substituting 37.65% of the axis maximum would pick entirely different cells. The example predicts which cells are involved in this model, without measuring actual timing or exhaust mixture.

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
* **Vehicle speed.** The [HW023 VSS study](../calibration/HW023_VSS/VSS.md) traces CAN ID `0x0E5` in the supplied image. It found no automatic fallback to the pulse routine. The source on HW303 1808 remains unknown.
* **Fuel level.** In [the HW023 trace](../calibration/notes/HW023_fuel_level.md) CAN ID `0x0F0` influences diagnostic recording. No direct fuel-level input to injection duration, timing or the limiter was found. A missing bus can affect several signals at once. See [the input cases](../calibration/notes/HW023_level_modes.csv).
* **Values equal to one.** A stored 1 may select a mode, serve as a count, identify a bit or enable a test. Read the individual comparison in the [HW023 inventory](../calibration/notes/HW023_stock_ones.csv). Treat an unknown zero case as unresolved.

## Comparing files

Use the [HW303 variant comparison](../analysis/HW303_comparison.html) and its [CSV](../analysis/HW303_map_comparison.csv) for the four 1812 files. For the architecture change see [HW023 vs HW303](../analysis/M3_HW023_vs_HW303.html), [comparison data](../analysis/M3_HW023_vs_HW303.csv), [earlier matches](../analysis/M3_HW303_table_matches.html) and [match list](../analysis/M3_HW303_table_matches.csv). The newer [1812 evidence tables](../calibration/HW303_1812/Evidence) take precedence over early similarity matches. Family, byte order, axes, dimensions and code references all matter. There is no single offset shift that safely converts the two XDFs.
