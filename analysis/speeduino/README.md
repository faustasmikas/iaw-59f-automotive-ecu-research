# Lambda targets and base ignition for the 1.2 FIRE 8V

> [!WARNING]
> These AI-assisted estimates have only been checked offline. Some high-load cells give λ 1.000 and some light-load cells exceed 40° of advance. The original ECU can modify both values. Loading these tables without independent checks can damage the engine. Keep a backup. You assume responsibility for testing and any resulting damage or data loss.

This study uses the **IAW 59F.M3 HW303 1812-0MZ** [304 KiB reference](../../firmware/59F/304KiB/IAW59F_M3_HW303_1812-0MZ_71736339.bin), Fiat **71736339**, of unknown modification history. The physical **1808-0MZ, 55181132** has a different software ID. Its flash remains unread. No TunerStudio import or running-engine test has been performed.

## Choose one mixture file and the ignition file

Open the [offline viewer](59F_Speeduino_targets.html) locally. Click a cell to inspect the two lookups, change the stoichiometric AFR to match your project and export a table. Changing the setting recalculates the AFR file and the displayed rounding effect. The underlying lambda estimates and ignition values stay the same.

| TunerStudio destination | Import candidate | Visual check |
|---|---|---|
| Lambda Target Table | [Lambda .table](Speeduino_59F_lambda_estimate.table) | [Estimated lambda CSV](Speeduino_59F_lambda_estimate.csv) |
| AFR Target Table, alternative for 14.7 stoichiometric AFR | [AFR .table](Speeduino_59F_AFR_stoich_14_7.table) | [AFR CSV](Speeduino_59F_AFR_stoich_14_7.csv) |
| Primary Spark Table | [Ignition .table](Speeduino_59F_ignition_base.table) | [Signed degrees CSV](Speeduino_59F_ignition_base.csv) |

These are separate **16 × 16** XML files for the [Speeduino 202501.7 table editors](https://github.com/speeduino/speeduino/blob/202501.7/reference/speeduino.ini#L4954-L4986). Your firmware version and fuel setting are unconfirmed. **Lambda and AFR share one storage area** in [page 5](https://github.com/speeduino/speeduino/blob/202501.7/reference/speeduino.ini#L637-L642). Import only one, in the editor with matching units. Entering 0.913 in an AFR field or 13.4 in a lambda field is a unit error.

1. Save your current tune and work in a disconnected copy. Check that the project uses MAP in absolute kPa for both fuel and ignition and that the table dimensions, units and [axis resolutions](https://github.com/speeduino/speeduino/blob/202501.7/reference/speeduino.ini#L5583-L5584) agree. Confirm the project stoichiometric AFR first. The example uses **14.7**. The viewer accepts 8.7 to 25.5 in 0.1 steps to keep all generated AFR cells within the editor range.
2. Use the table editor's import function. Confirm both axes against the CSV and the [companion VE1](../VE.md). The XML rows start at 24 kPa, the visual CSV starts at 100 kPa, and RPM increases left to right. The 6,600 RPM column preserves the edge for interpolation. It exceeds the 1812 thresholds of 6,500 and 6,530 RPM. No boost or 7,000 RPM values were estimated.
3. Compare the cells below. The ECU stores targets in 0.1 AFR steps, so imported lambda can differ by up to about 0.0034 at 14.7 stoichiometric AFR with nearest rounding. The [spark table](https://github.com/speeduino/speeduino/blob/202501.7/reference/speeduino.ini#L498-L501) uses whole degrees. The XML already uses signed display values. Do not add a storage offset. Negative timing means after TDC.
4. The companion VE1 approximates air filling. Its assumed setup uses **Multiply VE by MAP ratio = Fixed**, **Incorporate AFR on** and **Include AFR off**. This applies [stoichiometric AFR divided by target AFR](https://github.com/speeduino/speeduino/blob/202501.7/speeduino/speeduino.ino#L1233-L1273). Adding the same enrichment to VE would count it twice. Review any existing tune that already includes enrichment in VE. Importing the tables leaves these settings unchanged.
5. Confirm trigger phasing and offset with locked timing and a timing light before enabling variable advance. Check Required Fuel, fuel pressure, injector flow and dead time, sensor calibration and a calibrated wideband. Verify warm idle and steady light load first. Review high-load cells individually with knock monitoring and controlled load testing before relying on them. Stop on lean readings, unstable timing or knock. These files supply no cranking, idle control, overrun, temperature compensation, knock strategy or limiter settings.

### Checkpoints at 14.7 stoichiometric AFR

| RPM | kPa absolute | λ estimate | AFR | λ after rounding | Base °BTDC | Export °BTDC |
|---:|---:|---:|---:|---:|---:|---:|
| 700 | 100 | 1.000 | 14.7 | 1.000 | −4.2 | −4 |
| 3,000 | 30 | 1.000 | 14.7 | 1.000 | 38.7 | 39 |
| 3,000 | 100 | 0.913 | 13.4 | 0.912 | 15.7 | 16 |
| 5,600 | 100 | 0.880 | 12.9 | 0.878 | 30.0 | 30 |
| 6,600 | 100 | 0.810 | 11.9 | 0.810 | 34.0 | 34 |

### Where the smaller grid loses detail

At the 253 original pressure-model breakpoints inside the 16 × 16 domain, the mean absolute difference was 0.00109 lambda and 0.377° spark. Two locations deserve particular attention.

| RPM | kPa absolute | Direct 1812 projection | Interpolated 16 × 16 estimate | Difference |
|---:|---:|---:|---:|---:|
| 3,600 | 95 | λ 0.925 | λ 0.942 | 0.017 leaner |
| 1,400 | 30 | 21.1° BTDC | 24.0° BTDC | 2.9° more advance |

These are the largest differences among the checked points. The comparison uses geometric bilinear interpolation after rounding to whole degrees and 0.1 AFR at 14.7 stoichiometric AFR. Actual Speeduino fixed-point rounding may differ. The comparison measures conversion loss only. It cannot establish the mixture or timing the engine needs.

## How the flash values become MAP tables

The [cell audit](Speeduino_59F_cell_audit.csv) lists every Speeduino point with raw load, indices in 1/256-cell units, divisor, signed advance counts, conversions and edge flags. The [24 × 12 lambda](59F_1812_lambda_estimate_24x12.csv) and [24 × 12 spark](59F_1812_base_spark_deg_24x12.csv) grids use the original pressure model's 24 RPM rows and 12 MAP columns. Both grids are projections. The fuel and spark source tables themselves use calculated load.

* **Load.** At each requested RPM and MAP, replay the 1812 pressure calculation including the multiplier at `0x497E2` at 40 °C intake, 90 °C coolant and 101 kPa reference pressure. Index the resulting `DBCA` on the load axis at `0x4A5FA` and RPM at `0x4A622`. Four Speeduino cells exceed 9,000 counts and select the last column. At 3,000 RPM and 100 kPa, load is 9,276. The procedure requires neither the VE study's assumed mass scale nor injector flow.
* **Fuel.** The [lookup calls](../../calibration/HW303_1812/Evidence/Lookup_calls.csv) include `0x3DD16`, an unsigned interpolation of `0x46BA0` using `DFC4` and saved speed index `E086`. Assume steady speed for the saved index. The selected value contributes to the denominator through `E0B6` and `E174` at `0x3D924` and `0x3DE50–0x3DE94`. Holding air charge and all other terms fixed, relative fuel is approximately **1,000 / divisor**. Assuming 1,000 gives stoichiometric combustion, **λ ≈ divisor / 1,000**. There is no independent proof of this absolute normalization. This estimates the main map's contribution only. [Feedback states 2 and 8](../../docs/engine-control.md#when-a-change-may-have-no-effect) can substitute 1,000 and other trims can change fueling. Of 256 projected cells, 196 have divisor 1,000, including 44 of 96 at 80 kPa or higher. These cells require review, especially before applying load.
* **Spark.** The two calls at `0x18CDA` and `0x18D88` use `0x3560C` to interpolate signed 16-bit cells at `0x4440C` with `DFC4` and `DFC8`. The alternate table gate at `0x44654` is zero here. The selected rows of the corrections at `0x448F6` and `0x44A76` are zero at the reference temperatures. The [diagnostic advance scale](../../calibration/HW303_1812/Evidence/Unit_evidence.csv) for PID 0E supports 0.1° per count at the output. Applying that scale to the base map is an inference. Other modes, blending and knock correction can change final timing. The exporter rounds half degrees away from zero.

## Reproduce the files

From the [repository](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research), run Python 3.10 or later without optimization. The builder checks the BIN hash, code sites, all 288 source cells and 4,000 deterministic fractional coordinate pairs against a second interpolation implementation. It then calculates both output grids directly from the reference.

```sh
python3 -B analysis/load-model/targets.py --check
python3 -B analysis/load-model/test_targets.py
python3 -B tools/pack_targets.py --check
```

The optional second command requires Playwright and Chromium. It compares all three XML and three CSV downloads with the generated files, tests a second stoichiometric setting and checks a phone-sized layout. Remove `--check` from the first and last commands to regenerate the files and download package.
