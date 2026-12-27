# Offline comparisons

Download the HTML page you want and open it locally. The pages contain their reference data. CSV companions can be filtered in a spreadsheet. Trace labels and measured quantities have different levels of support.

| Page | Data | Use |
|---|---|---|
| [Load calculator](59F_HW303_Load.html) | [288 points](59F_1812_load_grid.csv) | Estimate the steady-input 1812 load and the contributions of nearby spark and fuel cells |
| [HW303 variants](HW303_comparison.html) | [CSV](HW303_map_comparison.csv) | Compare the four 1812 variants and individual data changes |
| [M3 HW023 and HW303](M3_HW023_vs_HW303.html) | [CSV](M3_HW023_vs_HW303.csv) | Compare layouts and candidate matching objects across architectures |
| [Table matches](M3_HW303_table_matches.html) | [CSV](M3_HW303_table_matches.csv) | Earlier matching pass, useful for following how the interpretation evolved |

The [engine guide](../docs/engine-control.md) explains the pressure and load distinction. Use the [current evidence](../calibration/HW303_1812/Evidence) when an early matching result conflicts with a traced lookup.

## Reproduce the load page

From the repository root run `python3 analysis/load-model/make.py` to rebuild the HTML from the included reference. Run `python3 analysis/load-model/replay.py` with Node.js available to compare the JavaScript calculation with the selected 1812 instruction model. This covers 288 grid points and 3,000 deterministic additional cases. The scope is the modeled load and lookup coordinates. Transients, all alternative signal paths and actual ECU outputs were not measured.
