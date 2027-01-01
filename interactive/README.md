# Interactive 59F tools

**[Download the sixteen offline tools in one ZIP](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/raw/refs/heads/main/interactive/59F-interactive.zip)** · [Repository home](../README.md)

Extract the ZIP and open **`index.html`**. Keep the `pages` folder next to it. If you already have the full repository, open [`interactive/index.html`](index.html) directly from your local copy. Both versions work offline without installing anything.

GitHub shows HTML source in its file viewer. To use just one tool, follow its link below, choose **Download raw file** and open the saved HTML in a browser.

| Tool | What to explore |
|---|---|
| **[CAN transmit messages](../analysis/can/Explorer.html)** | Compare the three 1812 transmit records with two isolated 1808 recordings. Switch between measured attempts and the scheduler models, inspect seven receive records or open a local Lab 0.10 CSV. [Evidence](../analysis/can/Transmit.md) |
| **[HW303 binary explorer](../analysis/binary/Viewer.html)** | Browse the 1812 M3 file by byte or function. Inspect [original gaps](../analysis/binary/Viewer.html#prior), [unclassified bytes](../analysis/binary/Viewer.html#unknown) or [unresolved differences](../analysis/binary/Viewer.html#openDiff). [What the percentages mean](../analysis/binary/README.md) · [Evidence](../analysis/binary/Review.md). |
| **[Fiat pinout explorer](../wiring/Fiat2000/Explorer.html)** | Select a pin, flip between terminal and wire views and see test conditions and original waveform examples. [Read the variant limits](../wiring/Fiat2000/README.md). |
| **[HW303 load calculator](../analysis/59F_HW303_Load.html)** | Change RPM, MAP and temperatures to see the calculated load, contributing cells and weights. |
| **[Injector flow and pulse width](../analysis/injectors/Explorer.html)** | Compare gain, pressure compensation and pulse limits on 1812. Inspect [FIC 365 offsets](../analysis/injectors/README.md) at 3.0 and 3.5 bar or check a local 59F or 5AF BIN for the lookup code. |
| **[Volumetric efficiency](../analysis/59F_HW303_VE.html)** | Explore the 24 × 12 estimate and download a separate provisional Speeduino 16 × 16 VE1 table. Read [assumptions](../analysis/VE.md) first. |
| **[Lambda and base ignition](../analysis/speeduino/59F_Speeduino_targets.html)** | Compare fuel divisor, estimated lambda, AFR and spark. Export Speeduino tables after checking the [assumptions](../analysis/speeduino/README.md). |
| **[1808 checksum corrector](../calibration/Checksum1808/Corrector.html)** | Verify a 320 KiB calibration edit against the 1808-0MZ reference, review changed XDF entries and save a separate corrected BIN. [Limitations](../calibration/Checksum1808/README.md) |
| **[HW303 1808 spare explorer](../calibration/HW303_1808/Explorer.html)** | Check the 320 KiB FGTech export, compare 1,403 entries with 1812 or open [injector gain](../calibration/HW303_1808/Explorer.html#4C5B2) and [coil dwell](../calibration/HW303_1808/Explorer.html#4D2FA). |
| [HW303 1812 calibration explorer](../calibration/HW303_1812/Explorer.html) | Search the 1,441 entries in the compact M3 1812 study and export tables. |
| [HW303 variant comparison](../analysis/HW303_comparison.html) | Compare M2, M3, M5 and M7 at the same map positions. |
| [HW303 304 KiB checksum comparison](../calibration/HW303_checksum/HW303_checksum.html) | Inspect two local files using the experimental read-only calculation. |
| [HW023 calibration explorer v2](../calibration/HW023_v2/Explorer.html) | Inspect 3804-ML4 maps, switch units and follow the load calculation. |
| [HW023 original atlas](../calibration/HW023/Explorer.html) | Trace the earlier extraction and its code references. |
| [HW023 vs HW303](../analysis/M3_HW023_vs_HW303.html) | Search for corresponding M3 tables and compare offsets, dimensions and cells. |
| [37 matching tables](../analysis/M3_HW303_table_matches.html) | Expand individual matches from the first comparison. |

The offline menu also jumps straight to spark, fuel, load and RPM thresholds in either explorer. Use the browser's **Back** button to return to the menu.

For the HW303 **main fuel map**, choose **Fuel** on the menu or **Fuel divisor** inside the explorer. Search for `46BA0` to find the same grid. The [low-load example](../docs/engine-control.md#main-fuel-map-at-low-load-and-high-rpm) explains the direction of change and when the ECU skips this lookup.

> [!WARNING]
> This AI-assisted research may contain errors. The **1808-0MZ spare** and **1812-0MZ installer** have different calibration offsets. Check the [project warning](../README.md) before relying on any result.

## 59F Lab

For **[K-Line listener](../lab/KLine_1.1/README.md)**, extract the [listener ZIP](../downloads/59F_Lab_KLine_1.1.zip) and launch the K-Line executable. Offline file review needs no connection. For listening use a verified [one-way tap](../lab/KLine_1.1/TAP.md). Keep active diagnostic apps off this KKL port.

For **[59F Lab 0.11 diagnostics](../lab/0.11/Diagnostics.md)** extract the [application ZIP](../downloads/59F_Lab_0.11.zip) and follow its [launch instructions](../lab/0.11/README.md). Select Live data for grouped recording. Read the precautions before using any service control.

The Lab screens use a local application server. For **[CAN + OBD](../lab/0.10/CAN.md)** extract [59F Lab 0.10](../downloads/59F_Lab_0.10.zip) and follow its [launch instructions](../lab/0.10/README.md#start-here). The TJA1050 is unsuitable for the measured split idle voltages.

For the earlier version, use the following links. Extract [59F Lab 0.9](../downloads/59F_Lab_0.9.zip) and follow the [launch instructions](../lab/0.9/README.md) for [Cable & ID](../lab/0.9/README.md#optional-connection-test), **[Session log](../lab/0.9/README.md#session-log-on-the-spare)**, **[Flash read](../lab/0.9/README.md#flash-receiver)**, Fault codes, Live data, Check readback and ST10 HEX. The flash receiver, reference replay, ID, refused header and AlfaOBD log viewers work without a cable. The [cable echo test](../lab/0.9/README.md#powered-kkl-echo-test) requires a powered adapter on an isolated breakout with the vehicle and ECU unplugged. The [driver check](../lab/0.9/README.md#usb-only-driver-check) uses only USB. The [physical 0.5 flash trial](../bench/1808-0MZ-lab05.md) returned service unsupported. No ECU memory data were obtained. [0.4](../downloads/59F_Lab_0.4.zip) retains the earlier diagnostics. See the [version guide](../lab/README.md) for all releases.

## Updating the offline ZIP

After changing a tool or the menu, run `python3 tools/pack_interactive.py` from the repository root. Use `python3 tools/pack_interactive.py --check` to compare every bundled page with its source. The build skips the two HTML templates and all Lab application screens.
