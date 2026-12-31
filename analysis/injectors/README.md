# Larger injectors on the IAW 59F.M3 HW303

[Open the offline calculator](Explorer.html) · [Download the offset comparison](FIC365-offsets-ms-59F-1812-axes.csv) · [See the pulse gain in the 1812 explorer](../../calibration/HW303_1812/Explorer.html#485D2) · [Read the evidence](Trace.md) · [Review the FIC 365 data](fic365.json)

**The 59F computes an electrical pulse for a requested fuel quantity.** I found no single injector size entry in cc/min or g/min on the traced paths. In the 1812 reference, two gains set the slope of the pulse response. A signed pressure correction and a battery voltage correction add time on opposite sides of the short-pulse checks.

**For a first offline comparison**, the most convenient adjustment is the 16-word **Pulse gain by battery voltage** curve. In TunerPro, open [the 1812 XDF](../../calibration/HW303_1812/IAW59F_M3_HW303_1812-0MZ.xdf) and choose group **14 Injector pulse and phase**. All 16 raw words at `0x485D2` are 1,000. The firmware divides by 1,000 after multiplying. Scaling every point together changes the slope without rescaling the two additions. This is a proposed use of a verified multiplier. The factory's injector characterization procedure is unknown.

> This page uses the 304 KiB [M3 HW303 1812-0MZ reference](../../firmware/59F/304KiB/IAW59F_M3_HW303_1812-0MZ_71736339.bin), Fiat 71736339, of unknown modification history. The bench ECU identifies as **M3 HW303 1808-0MZ, Fiat 55181132**. Two matching [320 KiB spare exports](../../bench/1808-0MZ-fgtech.md) now confirm the [1808 pulse offsets](../../calibration/HW303_1808/README.md#injector-sizing). The gain on that file is at `0x4C5B2`. Do not write the example values or load the 1812 file into the 1808 ECU. No physical injector or running-engine test was performed.

## How much shorter should the pulse be?

For linear operation with both flow rates measured on the same basis at the same pressure differential, the effective time factor is `old flow / new flow`. If the total electrical time and the effective offset of each injector are known at that operating point, an idealized estimate is

```text
new electrical time ≈ new offset + (old electrical time − old offset) × old flow / new flow
```

This equation does not cover short-pulse nonlinearity. Applying the flow ratio to the whole electrical pulse would also scale the old offset.

The original specification was **109.4 g/min per injector in n-heptane at 3 bar differential**. Using an assumed density of 0.684 g/cc gives about **159.94 cc/min of test fluid**. FIC describes a different fluid and test method. These are size estimates, with more uncertainty than the integer values suggest.

| Flow used for the replacement | Ideal time factor | Change in effective time | Nearest raw value starting at 1,000 |
|---|---:|---:|---:|
| FIC 365 nameplate, 365 cc/min | 0.4382 | −56.18% | 438 |
| FIC 365 reference sheets, 370 cc/min | 0.4323 | −56.77% | 432 |

Use the set's measured linear flow in preference to the size printed on a box. A direct comparison of both sets on the same bench, fluid, differential pressure, voltage and driver would be stronger. [FIC describes testing with 16B at 90 °F at 3 bar](https://fuelinjectorclinic.com/pages/data-match-technology). Dividing 109.4 by 365 mixes mass and volume. Converting the n-heptane rating to volume still leaves differences in the fluids, temperature, static versus dynamic test method and the individual injectors.

For ratings at different pressures, compare `Qrated × √(ΔPoperating / ΔPrated)` for each injector. With the same installed differential before and after the swap, the common operating term cancels under this approximation. If the regulator was also changed, calculate both operating differentials separately. The calculator assumes an unchanged regulator.

## Fixed regulator and MAP

A regulator referenced to atmosphere keeps rail **gauge** pressure approximately constant. Each injector discharges into the intake manifold. The driving pressure depends on MAP.

```text
Injector ΔP = rail gauge pressure + atmospheric pressure − absolute manifold pressure
```

Use the same units throughout. For a rail reading already expressed as absolute pressure, subtract MAP directly. The original 3 bar test rating does not tell us the installed gauge pressure.

At **100 kPa atmospheric pressure and 14 V**, both regulator choices below are examples. Flow uses the FIC sheet reference of 370 cc/min at 3 bar and the square-root approximation. Offset uses the supplied psi table with linear interpolation.

| Rail gauge | MAP absolute | Injector ΔP | Approx. FIC flow | FIC offset | 1812 pressure input if settled |
|---:|---:|---:|---:|---:|---:|
| 3.0 bar | 100 kPa | 3.0 bar | 370.0 cc/min | 0.538 ms | 0 |
| 3.0 bar | 30 kPa | 3.7 bar | 410.9 cc/min | 0.578 ms | 700 |
| 3.5 bar | 100 kPa | 3.5 bar | 399.6 cc/min | 0.566 ms | 0 |
| 3.5 bar | 30 kPa | 4.2 bar | 437.8 cc/min | 0.608 ms | 700 |

**How close is the square-root estimate?** FIC's published flow curves give 395 and 400 cc/min at 350 kPa differential, compared with 399.6 calculated above. At 370 kPa the Haltech and MaxxECU curves interpolate to 407 and 410 cc/min. At 420 kPa both give 435 cc/min. The two sheets also differ slightly in short-pulse correction. At 0.9 ms effective width, their linearisation entries are about 0.026 and 0.030 ms. These are examples of why a set-specific report matters at idle.

In the [calculator](Explorer.html), select **30 kPa MAP** and compare the two rail columns in section 04. **Download full offset grid** exports 24 rows, one for each of the 12 pressure differences on the 1812 axis at both gauge pressures. The 16 voltage columns are complete FIC offsets in milliseconds, including interpolated values, independent of the current selection. The CSV also reports the square-root estimate and both FIC flow curves. It is a comparison grid, unsuitable for pasting into either 59F correction curve.

The **1812 firmware** uses a pressure reference minus a selected or blended MAP. The [measured MAP path](Trace.md#pressure-input) supports 0.1 kPa per count. The axis ends at 700, representing 70 kPa of difference. With a 100 kPa reference, 30 and 20 kPa MAP select the same last curve values. The physical injector differential continues to increase. The ECU can also substitute a pressure signal or use a stored reference.

This is consistent with compensating a fixed regulator through calibrated curves. The trace did not identify a rail sensor or any separate 3.0 / 3.5 bar rail setting. In particular, `0x4979E` contains 3,500 but is compared with **engine speed**. The pressure gain is non-monotonic, so a simple inverse square root cannot explain the whole calibration.

## What to inspect in the flash

All offsets in this table are 1812 file positions. All gains and additions are raw words in the supplied XDF.

| File offset | Purpose | Effect on an injector change |
|---|---|---|
| [`0x485D2`](../../calibration/HW303_1812/Explorer.html#485D2) | 16 voltage gain values, all 1,000 | First isolated slope experiment. Scale once by the matched flow ratio. The XDF displays raw values. |
| [`0x483EE`](../../calibration/HW303_1812/Explorer.html#483EE) | 12 pressure gain values, 464–511 | Shapes the slope with pressure. Fit only the remaining pressure dependence if the voltage gain already accounts for size. |
| [`0x48426`](../../calibration/HW303_1812/Explorer.html#48426) | 12 signed additions, −87 to +387 counts | Applied before limits. Characterize together with the voltage addition. |
| [`0x48406`](../../calibration/HW303_1812/Explorer.html#48406) | 16 nonnegative voltage additions | Added only to a nonzero pulse after limits. The FIC offset is a whole time correction and cannot be copied here directly. |
| `0x483C8` and `0x483CC` | Two 600-count floors | Check the shortest controllable pulse, especially when warm and at high vacuum. |
| `0x483CA` and `0x483CE` | 300 and 400 counts | Other branches can suppress a pulse below a threshold. Check transitions and restart separately. |
| `0x483D0` | 1,100 per 1,000 | Specific mode only. Leave unchanged for the size comparison. |

The pressure axis is `0x483D6` and the voltage axis is `0x4A6A2`. Keep the breakpoints unchanged. Applying the same ratio to **both** gains would square it. With 0.432 that would leave about 19% of the original slope.

Keep the [mixture divisor at `0x46BA0`](../46BA0.md), load calculation at `0x497E2` and injector phase at `0x48452` separate. Some fuel paths bypass the mixture grid. The constant 146 at `0x475FC` participates in an earlier denominator and has no verified injector-flow unit. The 750 at `0x4863C` belongs to [pulse reporting on CAN](../can/Transmit.md), outside the traced output calculation.

## Why a gain change alone can leave a rich idle

At 14 V the 1812 reference adds **143 counts** after the normal floor. At pressure input 0 the signed correction is **+110 counts**. The following replay fixes the other gains at unity. The input is the pulse function's request in counts. It cannot be selected by typing an RPM or a measured time.

| Pressure input | Request | Reference with gain 1,000 | Gain 438 | Gain 432 |
|---:|---:|---:|---:|---:|
| 0 | 2,000 | 4,261 | 2,008 | 1,984 |
| 0 | 500 | 1,255 | 743 | 743 |
| 0 | 190 | 743 | 743 | 743 |
| 700 | 2,000 | 4,144 | 1,846 | 1,822 |
| 700 | 500 | 1,078 | 743 | 743 |

For pressure input 700 and gain 432, requests from 1 through **779** all give the same 743-count output on this branch. The first request above the floor is 780, compared with 337 on the reference. Reducing the multiplier further has no effect on a pulse already at the floor. A larger injector can then deliver too much fuel. Some other states can still turn injection off.

The [timer model](../VE.md#injector-data-and-an-independent-check) suggests 2 µs/count. If that holds, the 743-count example gives about 1.486 ms electrical time. At 30 kPa MAP and 14 V, subtracting FIC's offsets would leave about 0.908 ms or 0.878 ms effective time for the two regulator examples. These values fall in the region where the FIC sheets include short-pulse corrections. Actual delivered fuel and the shortest repeatable pulse must be measured.

**Do not turn the FIC minimum of 0.625 ms into a 59F floor of 313 counts.** FIC describes an effective width. The 59F limit acts after a signed correction and before another addition. The injectors' driver, opening, closing and short-pulse behavior matter.

## How to compare the FIC delays

At 3 bar differential, the five user-supplied values agree to 0.001 ms with both FIC 365-specific data sheets. Counts in the middle column are conditional time equivalents only.

| Supply | FIC whole offset | At 2 µs/count | 1812 voltage addition alone |
|---:|---:|---:|---:|
| 8 V | 1.715 ms | 857.5 | 930 |
| 10 V | 1.108 ms | 554 | 446 |
| 12 V | 0.770 ms | 385 | 310 |
| 14 V | 0.538 ms | 269 | 143 |
| 16 V | 0.408 ms | 204 | 114 |

Above the floor, at 14 V and pressure input 0 the reference additions sum to `110 + 143 = 253` counts, about 0.506 ms. Treating the FIC 269-count equivalent as a replacement for 143 would make the sum **379** counts. Even subtracting 110 to force agreement at one point cannot calibrate the rest of the curve. The signed addition falls to **−87** at pressure input 700. We have no proof these two original corrections represent only injector dead time.

There is also a mathematical limit. From 43.5 to 55 psi, FIC's offset rises by **0.145 ms at 8 V** and **0.045 ms at 14 V**. A pair of independent additive curves would have the same pressure change at every voltage. A good fit requires a measured operating range and an error check, especially at cranking voltage. The calculator shows actual table values and labels interpolation. It does not generate a tune.

## What would turn the estimate into a calibration?

1. Obtain and preserve [verified backups](../../docs/memory.md) for the actual ECU. Compare two independent flash reads before assigning offsets. The calculator's **Check a local BIN** section follows code references and displays candidate addresses without writing data. Reject ambiguous matches and inspect the caller in the actual file.
2. Establish gauge pressure on the actual rail and the regulator reference. Log atmospheric pressure, MAP and battery voltage at the same time. Check injector impedance and driver compatibility, then obtain the set's measured slope, voltage offsets and short-pulse delivery data with the appropriate driver.
3. Compare the original and new injectors under equal conditions. In the linear range, fit delivered mass per pulse versus commanded electrical time. Use the ratio of slopes to set one global adjustment. Check residual changes with voltage and pressure before fitting either addition. Separately measure the shortest repeatable pulse and actual output timing. A larger injector can be unsuitable for the engine's minimum fuel demand.
4. Verify cold start, warm idle, steady low load, throttle transitions and return from fuel cut. Use electrical pulse measurements, fuel pressure, trims and a calibrated wideband. Feedback can conceal a wrong slope. Stop if pressure falls or the mixture, duty or combustion becomes unstable. Validate higher load only under controlled conditions.

## Data sources

* The owner supplied the original injector rating and the five-voltage, 13-pressure FIC 365 offset matrix. All 65 cells match the [FIC 365 data on the universal page](https://fuelinjectorclinic.com/pages/universal-injector-tuning-data?injector=365cc). The static heading in the page source mentions 445 cc. The selected `365cc` data object and the five corresponding points in the dedicated FIC sheets resolve that discrepancy.
* [FIC Haltech 0365](https://fuelinjectorclinic.com/pages/haltech-0365), sheet `Haltech FIC 365`, cells `N11:N13`, `B11:I16`, `P13:Q17` and `C25:R26`. [FIC MaxxECU 0365](https://fuelinjectorclinic.com/pages/maxxecu-0365), sheet `MaxxECU FIC 365`, cells `P11:P13`, `B11:K16`, `R13:S17` and `C25:R26`. Both use 370 cc/min, 300 kPa and a 0.625 ms minimum effective pulse. The vendor describes these as representative sets. No individual data sheet was supplied for the injectors in this project.
* [Calculator inputs](fic365.json) use integer microseconds. The additional points from 300 to 500 kPa come from Haltech at 6 V and MaxxECU at 9, 11, 13 and 15 V, rounded to the nearest µs. The calculator treats FIC's 43.5 psi column as 3 bar and uses 14.50377 psi/bar elsewhere. It interpolates linearly in pressure, then voltage. Above 500 kPa, odd-voltage points blend to the five-voltage grid at the next column, 75 psi. Below 8 V outside the supplemental pressure range it displays no result. No ECU-specific small-pulse curve was imported.

## Reproducing the checks

Open [Explorer.html](Explorer.html) directly in a modern browser. It contains the reference curves and the FIC data. No ECU, server or internet connection is required. The local file stays in the browser. The pulse calculation always uses 1812 reference data, even after a BIN check.

Run from the repository root with Python 3.10 or later and assertions enabled.

```sh
python3 -B analysis/injectors/check.py
python3 -B analysis/injectors/check.py --ui
python3 -B tools/pack_interactive.py --check
```

The second command also requires Python Playwright and Chromium. [The regression checks](check.py) compare 1,400 pressure selections, 1,095 lookup sets and 7,680 pulse examples, plus individual cut and threshold cases. Browser tests cover the FIC grid, 384 exported offsets, regulator examples, 1,225 more pulse calculations, the local scanner and eight viewport widths. [The replay](pulse.py) executes selected ST10 instructions and models arithmetic helpers on restricted operands. It supplies RAM and control state. A passing test establishes neither the state selected by a running engine nor an injector's physical output. See [the trace](Trace.md) for test boundaries.
