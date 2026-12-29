# VE starting table for a 1,242 cc FIRE on Speeduino

> [!WARNING]
> This AI-assisted estimate has no running-engine validation. A wrong scale, fuel pressure, injector calibration or axis order can damage the engine. Keep a backup and inspect the table offline before connecting an ECU. The estimate covers air filling only. It supplies no cranking, warm-up, acceleration, AFR target or ignition tune.

The source is the [59F.M3 HW303 1812-0MZ reference](../firmware/59F/304KiB/IAW59F_M3_HW303_1812-0MZ_71736339.bin), Fiat **71736339**, of uncertain modification history. The project ECU is **1808-0MZ, 55181132**. No calibration has been read from that ECU. The engine is the 44 kW Punto 1.2 8V with an aftermarket filter and a different exhaust manifold. Those changes can alter filling.

| File | How to use it |
|---|---|
| [24 × 12 estimate](59F_1812_VE.csv) | Original 24 RPM rows and 12 absolute MAP columns. Values are VE percentages at the conditions below. |
| [Interactive viewer](59F_HW303_VE.html) | Download and open locally. Inspect cells, change temperatures, see relative filling, estimate effective fuel duration or adjust the mass scale with an independent airflow measurement. |
| [Detailed calculation](59F_1812_VE_detail.csv) | All 288 source points including internal counts, relative filling, estimated air and illustrative fuel quantities. |
| [Speeduino VE1 table](Speeduino_59F_VE1_16x16.table) | Separate TunerStudio XML candidate with 16 RPM columns, 16 absolute MAP rows and integer percent cells. Its import is untested in TunerStudio. |
| [Speeduino visual check](Speeduino_59F_VE1_16x16.csv) | Same numbers with high MAP at the top. Compare these with the editor after importing. |

## Using the Speeduino version

The user's exact firmware and tune were unavailable. This projection targets the published [Speeduino 202501.7 definition](https://github.com/speeduino/speeduino/blob/202501.7/reference/speeduino.ini#L490-L492). Its VE1 table uses integer percent values, 100 RPM units and [2 kPa units with MAP load](https://github.com/speeduino/speeduino/blob/202501.7/reference/speeduino.ini#L5583). The 59F's 650, 750 and 850 RPM bins and odd kPa bins cannot all be represented.

1. Back up the current tune. In an **offline copy** of the matching TunerStudio project, open the primary **VE Table**. Check your firmware definition, load mode, units and grid size. Use the table editor's import function on the downloaded `.table` file. It contains one fuel table only. If the editor reports a mismatch, stop and compare with the CSV. Never load the file into a spark table.
2. Check both axes and the cells below. XML stores the lowest MAP row first. The comparison CSV shows the highest MAP row first. The 24 × 12 research grid has the other orientation.
3. This version assumes **MAP as fuel load** and **Multiply VE value by MAP ratio = Fixed**. Speeduino then applies MAP divided by 100 kPa. With multiplication off the pressure term would be missing. Baro uses MAP divided by barometric pressure, which gives a different result away from 100 kPa barometric pressure. Review existing settings before changing any fuel model.
4. The table leaves enrichment to the fuel strategy. For a table representing air filling, check **Incorporate AFR** (stoichiometric AFR divided by target AFR), **Include AFR** (measured AFR divided by target) and the target table. The intended setup uses **Incorporate AFR on, Include AFR off**, with appropriate fuel stoichiometry and verified targets. See the [fuel equation](https://github.com/speeduino/speeduino/blob/202501.7/speeduino/speeduino.ino#L1233-L1273). EGO feedback is a separate correction. A VE-only import changes none of these settings.
5. Check Required Fuel, injector flow at actual differential pressure, injection layout, injector dead time versus voltage, MAP and temperature calibration. Check [IAT density and barometric corrections](https://github.com/speeduino/speeduino/blob/202501.7/speeduino/corrections.cpp#L486-L506) against the reference used for Required Fuel. The 40 °C calculation point does not mean the sensor should be fixed at 40 °C. Leave temperature compensation to the standalone. Do not copy the 59F temperature curves on top of it.
6. Verify sync, base timing and fuel pressure before running. Start with warm idle and steady low load using a calibrated wideband. Stop on lean readings, misfire, falling pressure or unexpected duty. Confirm injector characterization and the overall fuel scale before adjusting individual cells. Verify higher loads under controlled conditions. There is no evidence for operation above 6,600 RPM, boost, or cranking on this map.

| RPM | MAP | Speeduino VE1 |
|---:|---:|---:|
| 700 | 24 kPa | 69% |
| 3,000 | 30 kPa | 69% |
| 3,000 | 100 kPa | 94% |
| 5,000 | 100 kPa | 82% |
| 6,600 | 100 kPa | 66% |

For each new axis pair the builder reruns the 1812 integer interpolation and load model, then rounds estimated VE to the nearest whole percent. No extrapolation or smoothing is applied. The axes are a design choice within the source range. The lowest Speeduino point is 700 RPM and 24 kPa. The highest is 6,600 RPM and 100 kPa. Check endpoint behavior in your own firmware, especially below 24 kPa on overrun.

The two grids overlap at 253 of the original 288 sampling locations. Using geometric bilinear interpolation on the rounded 16 × 16 values, the mean absolute deviation at those locations is **0.418 percentage points**, with a maximum of **3.927 points at 750 RPM and 95 kPa**. This measures the cost of changing grids. Physical VE error is unknown. The XML layout was compared to [a public Speeduino table example](https://github.com/TakumiPT/passat-b2-speeduino/blob/5d92d4a303cdaf58f5225efe8d5cf490abf74de8/last.table). All table values here were generated from the Fiat reference.

## What the binary supports

The [calibration study](../calibration/HW303_1812/Findings.md) traces the pressure multiplier at file offset `0x497E2`, the RPM axis at `0x4A622` and selected pressure axis at `0x4A6C2`. The table at `0x46BA0` is a fuel divisor. Applying that divisor as VE would mix load with the fuel strategy.

Use the 40 °C intake pivot, 90 °C coolant and 101 kPa ECU pressure reference. These are modeling choices. At that intake temperature the additive correction is zero. At that coolant temperature all 12 multipliers are 10,000 / 10,000. This isolates the warm pressure model. The earlier [20 °C example](../docs/engine-control.md#worked-example-at-3000-rpm) deliberately uses different conditions.

For each original breakpoint, let P be absolute MAP in 0.1 kPa units. The [instruction model](load-model/replay.py) and [calculation](load-model/ve.py) reproduce the following arithmetic at the chosen conditions.

```text
offset = floor(1010 × 100 / 1060) = 95
base   = floor(max(0, P − 95) × 8897 / 1000)
DBCA   = floor(base × multiplier_word / 10000)
DBC6   = floor(DBCA × 45 × 310 / 10000)
```

The last expression follows the reads at `0x2F586–0x2F592` and the scaling at `0x2F5B2–0x2F5CC`. **The instructions establish counts. The conversion to air mass below is inferred.**

### Why try 25 micrograms per scaled count?

A candidate interpretation is that the ECU uses a rounded reference air density and cylinder volume. With dry air at 101,325 Pa and R = 287.05 J/(kg·K), two calibrations fit this interpretation.

| Calibration | Temperature pivot | 40 × reference density | Observed factor | Next two words |
|---|---:|---:|---:|---|
| M3 HW303 1812-0MZ at 0x497A0 | 40 °C | 45.09 | 45 | 310 and 4 |
| M1 HW304 1808-06B at 0x4977E | 33 °C | 46.12 | 46 | 277 and 4 |

For the M3, 310 is close to the specified 310.5 cc per cylinder. The working hypothesis treats 10,000 DBCA counts as a reference charge and 45/40 = 1.125 kg/m³ as its density. One kg/m³ equals one mg/cc. Dividing DBC6 by 40 then gives mg per cylinder per four-stroke cycle. The choice of 40 is inferred from the numeric fit. Two rounded matches cannot establish the convention uniquely.

A testable consequence is the scale of the diagnostic rate. The modeled calculation at `0x2F5B2–0x2F622` computes a rate approximately equal to DBC6 × RPM × 60 × 4 / 10,000,000 before truncation and limiting. The air-mass hypothesis implies **0.125 kg/h per rate count**. This remains a prediction. A zero-speed reading cannot distinguish scales. The controller's [local identifier 38](../bench/1808-0MZ-lab04.md#what-the-1812-reference-adds) has no verified nonzero conversion here.

### From mass to VE

The tabulated quantity is **manifold-referenced VE** for a speed-density equation. The ideal cylinder charge uses absolute manifold pressure and intake temperature as a proxy for actual charge temperature. This definition keeps the MAP term separate. Ambient-referenced filling at part throttle would be a different quantity.

```text
estimated air mg = DBC6 × 0.025
ideal air mg     = MAP_Pa × 310.5 / (287.05 × (IAT_C + 273.15))
VE percent       = 100 × estimated air mg / ideal air mg
airflow kg/h     = estimated air mg × 4 × RPM × 30 / 1,000,000
```

At **3,000 RPM and 100 kPa** the stored word is 11,522. The computed values are 9,276 DBCA and 12,940 DBC6. The estimate is 323.5 mg per cylinder versus 345.42 mg ideal, giving **93.65% VE** and **116.46 kg/h**. At 20 °C the corresponding modeled VE is 90.69%. The difference shows the sensitivity to the temperature model. A 10% change to the assumed mass scale changes every VE value by 10% relative. The viewer's relative index divides DBC6/MAP by its value at 3,000 RPM and 100 kPa. The unknown constant cancels.

The 70.8 mm bore and 78.9 mm stroke imply about 1,242.49 cc across four cylinders. The calculation uses the supplied nominal 1,242 cc. The 9.8:1 compression ratio does not multiply swept volume. Residual gas, charge heating, cam timing and breathing can all affect actual filling.

### Injector setup in TunerStudio

Use **1,242 cc**, four cylinders and four injectors for the standard port-injected FIRE. Confirm the wiring and squirt layout for your build. In the Required Fuel calculator check the injector units. The supplied 109.4 is **g/min**, a mass rate. At an assumed n-heptane density of 0.684 g/cc the corresponding test volume is about **160 cc/min**. Do not enter 109.4 in a cc/min field. The 160 figure describes the test fluid at the test pressure. Use the actual injector specification or a measured flow on your operating fuel at the rail-to-manifold pressure difference. Dead time cannot be recovered from static flow.

A manifold-referenced regulator can maintain a constant pressure difference. A rail held at fixed gauge pressure sees a larger differential at idle than at atmospheric MAP. Check which system you have. If the pressure and fuel are known, the first-order same-fluid flow adjustment is proportional to the square root of the pressure difference ratio. Changing fuel also changes its mass per unit volume. A systematic fueling error across many cells warrants a check of these settings before reshaping VE.

With stable engine speed, coolant warm, no transients or fuel cut, and a working wideband, compare measured lambda to the configured target. For a steady point with no feedback correction or other changing multipliers, a first-order estimate is `VE_new = VE_old × measured_lambda / target_lambda`. For example, 70 at a target of 1.00 with a measured 1.03 gives 72.1. Account for any active trims and sensor delay. An exhaust leak or misfire can make the reading appear lean. Stop and diagnose these conditions before making a correction.

### Injector data and an independent check

The supplied **109.4 g/min per injector at 3 bar differential with n-heptane** is 1.8233 mg/ms of that test fluid. It does not specify gasoline flow, actual rail-to-manifold differential pressure or opening time. At an illustrative 14.6 mass AFR, the 3,000 RPM / 100 kPa example requires 22.16 mg fuel or about 12.15 ms of ideal total effective flow per cylinder cycle using that rate. This AFR is an arithmetic example only. It is not a high-load target, an electrical pulse width, or a Required Fuel setting.

The following consistency checks are conditional. They do not determine the absolute scale.

- The 1812 scheduler initializes E21A to 960 at `0x3F532`. On the branch at `0x3FD6E` the period product uses 960 shifted right by five (30) times FE40. Using the short-period conversion at `0x3FFFA` and the RPM numerator 15,000,000 at `0x3076C` gives approximately RPM × FE40 = 1,562,500. The scheduler at `0x32198–0x321F0` doubles the pulse argument, multiplies by 100, shifts right six and uses six degrees per period with FE40 + 1. Under these assumptions the implied pulse unit is approximately 2 µs. Other branches, timer quantization and hardware timing remain untested.
- At a hypothetical unity fuel divisor of 1,000, neutral pressure-change factor of 1,000, constant 146 (`0x475FC`) and nominal pressure gain 500/250, the intermediate pulse slope is 31,250 / (1,000 × 146) × 2 counts per DBC6. The numerator and pressure gain operations appear at `0x3DE88` and `0x1B012`. Using 2 µs, one equivalent event and AFR 14.6 would require an effective operating flow of **120 g/min** to agree with the 25 µg hypothesis. Using the stated 109.4 g/min as if it were the operating rate gives about **22.79 µg/count**, or **85.4%** at the same example point. This illustrates the uncertainty. The actual pressure curve varies, additive offsets and trims intervene, and the test fluid and operating fuel differ. Do not enter the inferred 120 into injector settings.

An independent measured air rate Q in kg/h gives a scale of `Q × 1,000,000 / (4 × 30 × RPM × DBC6)` mg/count. The viewer accepts one such point. Check several stable points against an external air meter before trusting the shape. A second route is measured fuel mass flow times actual wideband AFR under steady conditions. An ECU's inferred kg/h display alone is circular evidence for physical VE.

## Reproduce the results

Run `python3 -B analysis/load-model/ve.py --check` to reproduce both grids from the checked BIN. Omit `--check` to rebuild. Run `python3 -B analysis/load-model/test_ve.py` with Playwright and Chromium installed to cross-check the browser, including both Speeduino downloads. The tests verify calculations, XML structure, axis order and rounding. No ECU write, TunerStudio session or running-engine test was performed.
