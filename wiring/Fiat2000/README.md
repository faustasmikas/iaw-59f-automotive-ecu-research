# Fiat 2000 pin voltages and signal directions

**Later bench measurement.** [The Hantek traces](../../bench/can/README.md) show B20 rising (CANH) and B29 falling (CANL) during a dominant bit. The historical chart omits polarity and rate. The interactive cautions now include the separate scope evidence.

[Offline explorer](Explorer.html) · [Print four A4 pages](Pinout.pdf) · [Pin comparison](pins.csv) · [All test conditions](checks.csv) · [Punto loom notes](../README.md)

**Use this sheet to identify circuits.** Its header gives Fiat and 2000. The model field is blank, and no engine code, ECU family, hardware or software version is visible. The Punto 188 1.2 8V project ECU is an IAW 59F.M3 HW303 1808-0MZ, Fiat 55181132. The only physical results in these files concern [that ECU's diagnostic connection](../../bench/1808-0MZ.md). The voltage table and waveforms come from the supplied reference.

Download the HTML and open it locally. Select a pin on either plug, switch between the two views, or use the drop-down. Each row opens the source screenshot. A waveform number opens the corresponding example. The explorer includes the six source images and needs no internet or ECU connection.

## What changes for the swap

The chart has **71 test rows for 26 A pins, 16 B pins and the case**. All 42 numbered pins appear among the 46 entries in the [Punto PDF](../Punto_59F_pinout_reference.pdf). Shared pin numbers alone cannot establish that the sheets cover the same variant. The chart omits **A24** (cam sensor) and **B1, B21, B31** (second oxygen sensor) from the earlier sheet. It gives no direct VSS pin.

| Circuit | What the Fiat 2000 chart says | Implication for the Punto |
|---|---|---|
| Air pressure | A13 input, 4.5 V ignition on, 1.3 V idle, 4.5 V on brief acceleration | This pattern fits manifold pressure. The earlier speed label is doubtful. One set of voltages cannot determine a voltage-to-kPa curve. |
| Intake air | A14 input, 2.7 V at 20 °C. A22 supplies 5 V to MAP. | The [related Doblò diagram](https://4cardata.info/elearn/223/2/2004203/5000766/2001101/223002815) also routes A13, A14 and A22 to the intake sensor. Keep speed pulses off all three. |
| Returns | A20 appears four times, as the MAP and throttle grounds and both shields. A29 appears with coolant at 0 V. | Doblò K43/1 suggests **A29** for intake return. The earlier Punto PDF labels A20 cam and A29 coolant screen. Trace both before assigning a return. A measured 0 V neither identifies a power ground nor establishes the shields are interchangeable. |
| Throttle and coolant | A3 input, 0.6 V closed and 4.7 V fully open. A32 supplies 5 V. A5 input, 3.5 V at 10 °C and 0.8 V at 80 °C. | The direction on A32 conflicts with the motorcycle drawing's negative label. Keep A32 clear of ground. The two coolant points are insufficient for a full thermistor curve. |
| Crank and knock | A25/A35 at 1.2 V AC at idle, A35 waveform reversed. A6/A15 show an AC knock example. | Consistent with a variable-reluctance crank sensor. Polarity relative to TDC, voltage convention and trigger thresholds are unresolved. Scope gains are display settings. |
| Oil pressure | A23 input, 0 V at key-on and 11–14 V running | Supports the pressure switch interpretation over the Punto PDF's oil level label. Check the actual switch. |
| Coil and injector order | A38 cylinders 1/4, A10 cylinders 2/3. Injectors 1–4 use A28, A36, A37, A27 in order. | Agrees with the [existing comparison](../59F_vs_59M.csv). The 3.2 ms example is an idle pulse duration for this reference. It does not define fueling on a different engine or ECU. |
| Idle stepper | A9 (A18), A17 (A19), A18 (A9), A19 (A17) at idle | The earlier comparison suggested checking A9/A19 and A17/A18. The chart does not explain the parentheses. Identify winding pairs on the disconnected motor and trace each lead to the isolated ECU plug. |
| Main relay | B6 output, briefly 0–1 V on key-on, then 11–14 V, back to 0–1 V when cranking | Fits a relay coil switched to ground. A brief low phase cannot identify the pump as the only load or tell us how a programmer switches the feeds. |
| Cooling fan | B8 alone without A/C. B8 low speed and B18 high speed in the two-relay example. Energized outputs show 0–1 V. | The no-A/C example is relevant to the swap. Check whether the installed fan uses a resistor and a second relay. Keep motor current out of ECU driver wiring. |
| Oxygen sensor | B22 input 0–1 V fluctuating at hot idle, B32 return, B34 shield. B11 heater output at 94% in the hot idle example. | Duty polarity is unspecified. The chart does not establish how many oxygen sensors the HW303 program uses. |
| Other connections | B20/B29 CAN, B16 diagnostic link. B27/B28/B38 A/C pressure switch. | No CAN polarity, bus speed, vehicle speed source, switch logic or digital test values are given. [HW023 speed logic](../../calibration/HW023_VSS/VSS.md) cannot resolve the HW303 source. |

**Most useful check with the donor loom unpowered.** Isolate battery power. Disconnect the ECU, intake sensor and other components on the shared wires before using a meter in resistance mode. Record the moulded terminal numbers at the four-way intake plug. Trace all four wires to A13, A14, A22, A20 and A29, allowing for shared returns and shields. Record any splices in the [worksheet](../continuity.csv). Do not bridge A20 and A29. Confirm wire functions from the exact donor diagram before applying power.

## Orientation and bench evidence

| View in source | Left plug, first and last rows | Right plug, first and last rows |
|---|---|---|
| [Terminal side](source/1.png) | B, 38 → 29 and 10 → 1 | A, 1 → 10 and 29 → 38 |
| [Wire side](source/2.png) | A, 10 → 1 and 38 → 29 | B, 29 → 38 and 1 → 10 |

Each row reverses, and the two plugs exchange places. The chart has no latch detail. The [older 46820323 photo](../IAW_59F_5AF_bench_pins.png) places B1 at the upper right. Use the moulded numbers and the keys on the physical connector. In particular, never locate a supply by photo position alone.

* **B4** is still 11–14 V with ignition off. **B17** changes from 0 V off to 11–14 V on. This independently describes separate battery and ignition functions. The [1808-0MZ bench test](../../bench/1808-0MZ.md#bench-conditions) powered both together at 13.5 V and drew about 0.20 A. **ECU B16** went to **OBD pin 7**. OBD pin 16 is supply.
* **Case, B10 and B34** were grounded together during identification. The new sheet shows the case at 0 V and B34 as the oxygen sensor shield. B10 has no entry. These results leave the individual ground currents and minimum connection set unknown. No change to the tested harness follows from this chart.
* The table describes typical installed-circuit readings. A driver terminal can sit at battery voltage through an unenergized load. A coil or injector can generate a large transient. Verify probe ratings, attenuation, isolation and reference points before measuring. Never put an earth-referenced scope ground clip on either end of a driven winding. Do not feed a chart voltage into an ECU pin.

## Evidence and reproduction

The six images come from the supplied `1111.zip` with SHA-256 `08b164a1ff6adabdc2dc2842b8f07db463bad9b844d5f2240d29636f20caee90`. The PNG bytes are unchanged. The visible header gives no publisher. Original rights remain with their holders.

| Original screenshot suffix | Source and contents |
|---|---|
| 224832 | [1](source/1.png) · Fiat header and terminal side |
| 224846 | [2](source/2.png) · Wire side, A/C, battery, crank, case, engine relay and fan |
| 224902 | [3](source/3.png) · Fan, coolant, oil, purge, oxygen sensor and stepper |
| 224918 | [4](source/4.png) · Stepper, coils, ignition switch, injectors, air temperature, knock, MAP and CAN |
| 224933 | [5](source/5.png) · CAN, diagnostic link, throttle and waveforms 2, 59, 21, 65, 26, 33 |
| 224947 | [6](source/6.png) · Waveforms 35 and 38 |

[checks.csv](checks.csv) preserves chart order, including repeated grounds. Decimal commas become points. Wording is shortened. The ECU roles interpret the chart arrows and component labels. No legend is visible. A ground symbol alone does not distinguish a sensor return from a screen. Empty readings mean the source field is blank. “No test data” abbreviates the source statement about connected pins with no available data or random digital signals. Time and voltage per division are separate from physical values. The sketches are illustrative. No new oscilloscope measurements were made.

[pins.csv](pins.csv) covers every cavity plus the case. Its comparison columns preserve the [Punto and related Doblò evidence](../59F_vs_59M.csv) separately from the project interpretation. Source sheet numbers follow the filenames above. Coverage and circuit roles are checked in [the repository verifier](../../tools/verify.py).

Run from this directory. The HTML builder uses Python 3.9+ standard library. The PDF builder uses ReportLab and the Debian Open Sans fonts. The UI test uses Python Playwright and Chromium.

```sh
sha256sum -c SHA256SUMS.txt
python3 -B build.py
python3 -B build.py --check
python3 -B print_guide.py
python3 -B test_explorer.py
python3 -B ../../tools/pack_interactive.py
python3 -B ../../tools/verify.py
python3 -B ../../tools/pack_interactive.py --check
```
