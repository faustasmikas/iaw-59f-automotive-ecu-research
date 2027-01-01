# Offline comparisons

Download the HTML page you want and open it locally. The pages contain their reference data. CSV companions can be filtered in a spreadsheet. Trace labels and measured quantities have different levels of support.

| Page | Data | Use |
|---|---|---|
| [CAN on HW303](can/README.md) | [DBC](can/IAW59F_M3_HW303_1812.dbc) · [Evidence](can/Evidence.md) · [Hantek checker](../downloads/59F_CAN_1.0.zip) | Compare saved voltage traces with the 1812 output for coolant and engine speed and the two inputs for speed and fuel level |
| [Binary explorer](binary/Viewer.html) | [Coverage](binary/README.md) · [Gap review](binary/Review.md) · [Ranges](binary/ranges.csv) | Inspect the 1812 M3 file by offset, compare definitions and trace the 84 original gaps to code, patterns and remaining unknowns |
| [Load calculator](59F_HW303_Load.html) | [288 points](59F_1812_load_grid.csv) | Estimate the steady-input 1812 load and the contributions of nearby spark and fuel cells |
| [Rev limiter on the 1808 spare](limiter/README.md) | [Instruction checks](limiter/check.py) | Compare current and filtered RPM, injector scheduling, timing correction and recovery |
| [Main fuel divisor](46BA0.md) | [Grid and curves](59F_1812_fuel_divisor.csv) · [chart](59F_1812_fuel_divisor.png) | Follow the 1812 throttle ceiling, feedback bypass and speed selection at `0x46BA0` |
| [Injector flow and pulse width](injectors/Explorer.html) | [FIC 365 study](injectors/README.md) · [Offsets CSV](injectors/FIC365-offsets-ms-59F-1812-axes.csv) · [Pulse replay](injectors/pulse.py) · [Tests](injectors/check.py) | Compare injector slopes, voltage offsets, two fixed regulator pressures and the 1812 pulse floor. Locate related tables in a local BIN. |
| [Volumetric efficiency](59F_HW303_VE.html) | [24 × 12 CSV](59F_1812_VE.csv) · [calculation](59F_1812_VE_detail.csv) | [VE guide and Speeduino 16 × 16 projection](VE.md). Absolute air-mass scale is inferred |
| [Lambda and base ignition](speeduino/59F_Speeduino_targets.html) | [Lambda](speeduino/Speeduino_59F_lambda_estimate.csv) · [spark](speeduino/Speeduino_59F_ignition_base.csv) · [audit](speeduino/Speeduino_59F_cell_audit.csv) | [Speeduino import guide](speeduino/README.md) and [package](../downloads/Speeduino_59F_targets.zip). Lambda normalization and spark units are inferred. |
| [59M and 5AM comparison](motorcycle/README.md) | [File layout](motorcycle/layout.csv) · [59M](motorcycle/59M.csv) · [5AM](motorcycle/5AM.csv) | Trace shared lookups, different map dimensions and 304/320 KiB layouts |
| [HW303 variants](HW303_comparison.html) | [CSV](HW303_map_comparison.csv) | Compare the four 1812 variants and individual data changes |
| [M3 HW023 and HW303](M3_HW023_vs_HW303.html) | [CSV](M3_HW023_vs_HW303.csv) | Compare layouts and candidate matching objects across architectures |
| [Table matches](M3_HW303_table_matches.html) | [CSV](M3_HW303_table_matches.csv) | Earlier matching pass, useful for following how the interpretation evolved |

The [engine guide](../docs/engine-control.md) explains the pressure and load distinction. Use the [current evidence](../calibration/HW303_1812/Evidence) when an early matching result conflicts with a traced lookup.

Run `python3 analysis/load-model/fuel_check.py` from the repository root to verify the 288 fuel grid points and reproduce the [5,600 RPM interpolation example](../docs/engine-control.md#main-fuel-map-at-low-load-and-high-rpm). It uses the existing 1812 instruction model with a temporary table in memory. It never writes a BIN or contacts an ECU.

## Reproduce the load page

From the repository root run `python3 analysis/load-model/make.py` to rebuild the HTML from the included reference. Run `python3 analysis/load-model/replay.py` with Node.js available to compare the JavaScript calculation with the selected 1812 instruction model. This covers 288 grid points and 3,000 deterministic additional cases. The scope is the modeled load and lookup coordinates. Transients, all alternative signal paths and actual ECU outputs were not measured.
