# Punto 188 loom identification

**This is an unpowered tracing guide.** The 59F.M3 HW303 1808-0MZ has two 38-way connectors. The supplied sketch and [Punto pinout PDF](Punto_59F_pinout_reference.pdf) disagree on orientation and on several assignments. The [first physical ID test](../bench/1808-0MZ.md) records one working combination. It did not establish the minimum wiring or the current rating of any return. Avoid applying power, grounding a spare cavity or connecting an ECU output to a logic pin on the basis of these tables.

[Print the loom check](Punto_59F_loom_check.pdf) · [Download the 76-cavity CSV](continuity.csv) · [Review the older HW023 VSS logic](../calibration/HW023_VSS/VSS.md)

## Checking CAN without adding a transceiver

The static printouts and original project sketch predate these measurements. Use the updated explorer or CSV comments for the scoped pin assignments.

[Paired Hantek measurements](../bench/can/README.md) show **B20 CANH** (0.02 V recessive, 4.13 V dominant) and **B29 CANL** (4.92 V recessive, 0.78 V dominant) on the measured unit, matching a 50 kbit/s CAN attempt. This resembles ISO 11898-3. Keep the TJA1050 and any 120 Ω bridge disconnected from these pins. [59F Lab receive circuit](../lab/0.10/CAN.md) · [Capture guide](../analysis/can/README.md)

**Without an LM393** the [isolated B29 option](../bench/can/B29.md) uses a 22 kΩ / 33 kΩ divider and a dedicated S3 sketch that disables the internal pull-up. Check the actual tap levels before connecting GPIO4. The operator [logged two CAN IDs alongside KKL](../bench/can/lab010/README.md) using the B29 divider on this isolated ECU. Keep bidirectional logic converters off the pair. For later transmission evaluate an ISO 11898-3 transceiver with 3.3 V logic once the physical layer is confirmed.

### SN65HVD230 or TJA1055T/3

**For future ACK and transmit on this bench, skip the SN65HVD230.** The ESP32-S3 can use 3.3 V logic with either choice, and 50 kbit/s alone cannot distinguish the two physical layers. The [59F.M3 HW303 1808-0MZ scope data](../bench/can/README.md) give the more useful comparison.

| Interface | Recessive CANH / CANL | Implication |
|---|---|---|
| Measured isolated ECU, test 3 | B20 0.02 V / B29 4.92 V | About −4.90 V differential, changing to +3.35 V during dominant bits |
| [TI SN65HVD230](https://www.ti.com/lit/ds/symlink/sn65hvd230.pdf), ISO 11898-2 | Both biased near the same voltage, about 2–3 V on a conventional high-speed network | 3.3 V supply. Its slope setting changes edge speed only. Keep a high-speed module and its possible 120 Ω bridge off this pair. |
| [NXP TJA1055T/3](https://www.nxp.com/docs/en/data-sheet/TJA1055.pdf), fault-tolerant CAN | Near 0 V / 5 V with appropriate RTH and RTL bias | A better candidate if the donor uses ISO 11898-3. Requires 5 V VCC, BAT, correct mode and bias wiring and a 3.3 V pull-up for open-drain RXD. Check the /3 suffix. |

TI sections 8.3 and 11.3.1.2 explain why a receiver might still detect the measured voltage swings. The SN65HVD230 also has a listen-only standby mode. Receiving a frame would not validate its driver, bus loading or ability to acknowledge on this network. NXP table 8 gives the separate line levels and receiver thresholds. Neither chip has been tested here. A measurement on the isolated ECU does not identify its installed transceiver or establish the full vehicle network topology. Lab 0.10 and B29 RX remain receive-only.

### rusEFI Proteus and the Punto Mk2

**Custom telemetry looks feasible. The built-in FIAT dashboard setting sends a different message.** This comparison uses published Proteus v0.7 hardware, rusEFI source and the 59F.M3 HW303 **1812-0MZ** installer image. The isolated ECU has now been scoped. The complete donor network and Proteus board remain untested. The split idle levels argue against directly connecting a high-speed Proteus CAN port.

| Check | Finding |
|---|---|
| CAN ports | The [v0.7 parts list](https://github.com/mck1117/proteus/blob/383558bf7ca1c53ad8bbd8fdc9dd3a4187013c46/export/v0.7/proteus-bom-jlc.csv#L44) lists two TJA1051T-3 high-speed CAN transceivers. The [board configuration](https://github.com/rusefi/rusefi/blob/1f51fc9d7c7187862316e9e76c3a6c9ccda6b43b/firmware/config/boards/proteus/board_configuration.cpp#L136-L139) assigns two channels. |
| Electrical compatibility | Confirm the actual board revision and donor voltages first. The [schematic](https://github.com/mck1117/proteus/blob/383558bf7ca1c53ad8bbd8fdc9dd3a4187013c46/psu.kicad_sch#L1981-L1985) shows a 120 Ω resistor R1004 and [another, R33](https://github.com/mck1117/proteus/blob/383558bf7ca1c53ad8bbd8fdc9dd3a4187013c46/psu.kicad_sch#L3748-L3752), on the respective CAN pairs. Check whether each is fitted before adding a node. Listen-only mode does not remove a resistor. A fault-tolerant ISO 11898-3 network would need a compatible interface or gateway. |
| Rate and monitoring | The [STM32 driver](https://github.com/rusefi/rusefi/blob/1f51fc9d7c7187862316e9e76c3a6c9ccda6b43b/firmware/hw_layer/ports/stm32/stm32_can.cpp#L329-L349) includes 50 kbit/s. This matches the first candidate from 1812. The [CAN driver](https://github.com/rusefi/rusefi/blob/1f51fc9d7c7187862316e9e76c3a6c9ccda6b43b/firmware/hw_layer/drivers/can/can_hw.cpp#L289-L304) implements listen-only mode. Check the installed firmware and configuration. |
| Dashboard | The [rusEFI FIAT preset](https://github.com/rusefi/rusefi/blob/1f51fc9d7c7187862316e9e76c3a6c9ccda6b43b/firmware/controllers/can/can_dash.cpp#L180-L189) uses [ID 0x561](https://github.com/rusefi/rusefi/blob/1f51fc9d7c7187862316e9e76c3a6c9ccda6b43b/firmware/controllers/can/can_dash.cpp#L27), eight bytes every 50 ms. The [1812 trace](../analysis/can/Evidence.md#engine-output-0x0dd) points to ID 0x0DD, seven bytes and roughly 50 ms. Both divide RPM by 32. The ID, length and coolant encoding differ. |
| Custom signals | rusEFI exposes [CAN reception](https://github.com/rusefi/rusefi/blob/1f51fc9d7c7187862316e9e76c3a6c9ccda6b43b/firmware/controllers/lua/lua_hooks.cpp#L483-L525) and [variable-length transmission](https://github.com/rusefi/rusefi/blob/1f51fc9d7c7187862316e9e76c3a6c9ccda6b43b/firmware/controllers/lua/lua_hooks.cpp#L180-L241) to Lua. The provisional [DBC](../analysis/can/IAW59F_M3_HW303_1812.dbc) can help check a log. The 59F receives speed and fuel level, so the original senders would still need to supply them. |

Use the [two-channel scope check](../analysis/can/README.md#first-capture-with-the-hantek-1008c) before attaching Proteus. On a working donor network, compare a passive recording with independent RPM and temperature readings. The three provisional records establish neither full body computer compatibility nor which messages the cluster requires. Avoid duplicate senders on the same ID. A 126p with standalone gauges can omit the Punto network if all required engine inputs and outputs are handled separately.

## Fiat 2000 voltage and signal chart

[Open the offline explorer](Fiat2000/Explorer.html) · [Printable guide](Fiat2000/Pinout.pdf) · [Source images and findings](Fiat2000/README.md) · [Pin comparison](Fiat2000/pins.csv) · [Test conditions](Fiat2000/checks.csv)

The new chart includes typical values for different operating conditions, signals, scope settings and a separate drawing for each viewing direction. Its header identifies **Fiat, 2000** without the model or ECU type. It lists 42 pins and the case. The measurements belong to this reference. The physical 1808 test established diagnostic communication only.

It supports **A13 MAP, A14 intake temperature and A22 as a 5 V output**. The earlier speed labels are doubtful. The main open question is which wire returns from the intake plug. Trace both A20 and A29 without bridging them. The case is shown at 0 V, B34 as a shield and B10 is absent. The working bench connection did not establish how much current either pin can carry.

## Annotated 59F and 5AF bench photograph

[Open the full-size image](IAW_59F_5AF_bench_pins.png)

![ECU connector view with red pin 4, yellow pin 17, blue pin 16 and black pin 34 on the left socket](IAW_59F_5AF_bench_pins.png)

The photograph labels **B4 red** as battery +12 V, **B17 yellow** as switched +12 V, **B16 blue** as K-Line and **B34 black** as ground. These are overlay colours. The visible label and Code 39 barcode both read **46820323**, the Fiat part number in the HW023 comparison file. The image was supplied in [entry M14](../analysis/motorcycle/intake.csv) and preserved unchanged. It shows the body connector on the left, with pin 1 at the upper right in this view.

On the [tested HW303 1808-0MZ](../bench/1808-0MZ.md), Fiat **55181132**, B10, B34 and the metal case were grounded together. The I/O Terminal drawing includes B10 and B34, while this photograph only marks B34. Neither a single ground path nor a successful programming operation on HW303 follows from this photograph. The B34 screen designation in the Punto PDF remains relevant.

## Reading the connector

Here **A** refers to the engine harness and **B** to the body harness by the convention used in the project notes. Match the physical connector keys, latch and moulded numbers before adopting these letters. Looking into the mating face and looking from the wire side reverses the order. The PDF draws 1 at the left of the top row. The original sketch draws 1 at the right. The four row ranges are 1–10, 11–19, 20–28 and 29–38. A row range alone cannot establish orientation.

The [Fiat 2000 terminal and wire views](Fiat2000/README.md#orientation-and-bench-evidence) put B1 at the lower right and lower left respectively. Neither is oriented like the older bench photograph. Check the connector keys and corner numbers for each plug separately.

The CSV transcribes the PDF separately from the project sketch and provides blank columns for evidence. An unlisted cavity may be occupied on a different loom. The PDF's colour descriptions refer to its pictured loom only. The related Doblò eLearn drawings linked in the printed sheet provide candidates for tracing. The Punto donor is the reference that needs verification.

## Punto 59F and motorcycle 59M

[Print the three-page comparison](59F_vs_59M.pdf) · [Compare all 76 cavities in a spreadsheet](59F_vs_59M.csv)

The supplied German sheet is titled *Pinout IAW 59M (IAW 5AM teilweise)*. It covers the motorcycle 59M, applies only partly to the 5AM and warns that models vary. The comparison uses the project letters A and B to match connector **roles**. Grey and black are labels from the motorcycle picture. Its table lists the engine first, while its drawing puts the body connector on the left. The Punto PDF lists 46 cavities and the motorcycle image names 30. Only the motorcycle sheet explicitly marks the other positions as `n.c.`.

| View as printed | Row 1, left to right | Row 2 | Row 3 | Row 4 | Independent comparison |
|---|---|---|---|---|---|
| 59M grey frame, B role | 10 to 1 | 19 to 11 | 28 to 20 | 38 to 29 | [I/O Terminal 59F/5AF/4AF, page 6 upper figure](https://ioterminal.com/docs/docs/iot_ecuwiring.pdf#page=6) shows the same order on the wired socket. The other socket has no numbers. |
| 59M black engine, A role | 29 to 38 | 20 to 28 | 11 to 19 | 1 to 10 | [Doblò M10A](https://4cardata.info/elearn/223/2/2004203/5000766/2001101/223005139) shows this order on the engine connector. |
| Punto PDF, both drawings | 1 to 10 | 11 to 19 | 20 to 28 | 29 to 38 | This sheet omits the viewing direction. Matching a row requires checking both the key and the moulded corner numbers. |

The motorcycle sockets differ by a half turn in the drawing. Copying the B orientation onto A swaps the top and bottom rows as well as left and right. The related [Doblò M10B illustration](https://4cardata.info/elearn/223/2/2004203/5000766/2001101/223005145) repeats 1 and 29 at opposite corners. Do not use that illustration to locate a pin. No drawing here establishes the physical viewing direction of a loose Punto plug by itself.

### What to check on the Punto 188

The physical car ECU is a **59F.M3 HW303 1808-0MZ**, Fiat 55181132. Its [bench ID test](../bench/1808-0MZ.md#bench-conditions) confirms diagnostic communication with B4 and B17 powered, B16 on K-Line, and B10, B34 and the metal case grounded together. The 59M marks B10 and B34 unused. Keep the Punto test record separate from the motorcycle labels. Neither the test nor the screen designation on B34 establishes a safe return for engine loads.

The comparison uses the [Doblò 223 1.2 8V E5030 schematic](https://4cardata.info/elearn/223/2/2004203/5000766/2001101/223002815) and its [functional description](https://4cardata.info/elearn/223/2/2004203/5000766/2001101/223002814) to identify leads to trace. These are related Fiat circuits. The exact Punto harness still needs continuity checks with the power, ECU and affected devices disconnected.

| Potential mistake | Evidence and consequence for the swap |
|---|---|
| Send a speed pulse to A22 or B24 | The 59M says *SpeedSensor* at both positions. The Punto PDF puts that label at A13, A14 and A22 and omits B24. The Doblò drawing routes those three A wires to the intake sensor and the separate K84 speed sensor to the body computer. Check the intake plug first. A22 may be a supply. |
| Ground A32 because the 59M says *Poti (−)* | The Doblò throttle sensor K56 has signal A3, reference ground A20 and **5 V supply A32**. The drawing also connects A20 and A32 to the cam sensor K47 with signal A24. Its prose is inconsistent about A32 at the cam sensor. Check the actual splices and keep A32 off ground. |
| Choose CAN polarity from the 59M | The picture shows B20 (+) and B29 (−). The unverified Punto sketch suggests B20 low and B29 high. Both wires are red/white on the Punto PDF. Doblò E5030 shows B20 to M01 C37 and B29 to M01 C36. Only the donor wiring can establish those endpoints for this car. Verify the pair and polarity independently. |
| Assume a separate B7 immobilizer lead | *WFS* means *Wegfahrsperre*. B7 has no entry in the Punto PDF or the related E5030 diagram. The picture gives no basis for replacing the Punto body computer with a single wire. B16 is the observed diagnostics path to OBD pin 7. |
| Use the motorcycle fan, starter or side-stand pins | The Punto PDF puts fan relay control at B8/B18. It associates B1 and B11 with lambda circuits and B28/B38 with A/C pressure. The 59M calls them starter relay, fan, start button and side stand respectively. Check the fitted equipment. |
| Wire B6 as a pump-only circuit | In Doblò E5030 the R9 main relay also powers injectors, coils, oxygen sensors, purge and the speed sensor. Identify the Punto relay and its switched branches before simplifying the harness. |

**Most informative first check.** Trace the disconnected four-way intake sensor from its moulded terminal numbers to plug A. This single check can resolve three conflicting speed labels and a possible shared return. Use the [K43 terminal list](https://4cardata.info/elearn/223/2/2004203/5000766/2001101/223004912) as a hypothesis.

| K43 terminal in the related Fiat drawing | ECU cavity to check | Proposed function |
|---|---|---|
| 1 | A29 and A20 separately | Doblò suggests A29 shared with coolant K45/1. Fiat 2000 lists MAP ground at A20. Check the actual return and any splices. |
| 2 | A14 | Intake air temperature |
| 3 | A22 | Sensor supply |
| 4 | A13 | Manifold absolute pressure |

Even a full match at K43 would only identify the intake wires. Establish the gearbox sender route separately. The [HW023 analysis](../calibration/HW023_VSS/VSS.md) traces a CAN speed source. The [HW303 1812 reference](../calibration/HW303_1812/Findings.md#low-throttle-vehicle-speed-and-fuel-level) identifies a speed selection path. Neither establishes the speed source on the physical HW303 1808 ECU.

## Trace in this order

1. Record the full ECU label, engine, donor year, ABS equipment and number of oxygen sensor plugs. Photograph both faces and the harness grounds. Keep vehicle identifiers private.
2. Isolate the battery, unplug the ECU and disconnect modules, relays and sensors on the conductors under test. Never use resistance mode on a live circuit. Measure the shorted probe resistance first. Avoid spreading terminals.
3. Identify the original heavy power returns and engine earth straps separately from low-current signal returns and shields. Trace the battery and ignition circuits through their original fuses, switches and relays. A continuity beep to the case alone cannot prove a current-carrying return.
4. Work from known component terminals toward the numbered ECU cavities. Record colour, terminal, resistance, splices and continuity to other branches. A shared return can lead to more than one component. Check each conflict below against the actual vehicle diagram.
5. Identify the diagnostic wire at the unplugged diagnostic connector and trace the CAN pair separately. Do not infer bus polarity from matching wire colours. A verified physical wire still needs a compatible software function.
6. Only after resolving the supply, return, protection and diagnostic wiring from the exact donor diagram should a qualified bench setup be energized. Follow the verified equipment and vehicle instructions. Keep fuel, injectors, coils and other high-energy loads isolated for identification.

## Which feed does the programmer switch?

On the **59F.M3 HW303 1808-0MZ**, the four functions are battery positive (B4), ignition (B17), K-Line (B16) and ground. The [project test](../bench/1808-0MZ.md) used two ground cavities plus the case. Both positive feeds were powered together. With B4 and B17 joined, opening their common supply removes both feeds. An ignition-only change cannot be observed with that connection.

| Evidence | What it shows | What remains unknown |
|---|---|---|
| Supplied 59F Decoder, DE9 version, `PCB Layout.pdf` and `GBR/Copper2.GBR` | Tracing the labelled connector pads gives two distinct copper paths. **+15 (ignition) reaches RL1** and **B+ (battery) reaches RL2**. | The board layout alone cannot tell us whether either or both relays operate during a particular read or write. |
| Supplied IAW Decoder v5.5, `board.png` and `interfaccia 59f collegamenti doppia immagine.bmp` | The photo shows two relays and four output terminals. Comparing the drawing with the numbered vendor view places red at B4, green at B17, yellow at B16 and black at B34. | The screw-terminal board differs from the DE9 board. The colour comparison is specific to this drawing. The relay designators and return ratings have no independent confirmation on this version. |
| [I/O Terminal downloads](https://ioterminal.com/?page_id=148), *I/OT ECU Wiring Diagrams V20*, PDF page 6, upper figure | The 59F/5AF/4AF figure groups **4 and 17** under +12 V, **10 and 34** under GND and **16** under K-Line. It shows external connections only. | Grouping the feeds under one voltage does not specify their switching or prove they must be linked. The diagram does not specify case grounding. |
| Same downloads page, *BEMODEADP1 schematic v1* | This adapter has a **single switched +12 V output** for ECU power. The interface supply is upstream of the relay. The diagram shows separate paths for ground and K-Line. | V20 calls for this adapter on pages 46, 48, 49 and 50 for other ECU families. Page 6 gives no such instruction for 59F. The exact module used with HW303 remains unconfirmed. |

The [DE9 copper follow-up](../lab/0.8/Interface.md) covers the FTDI transmit and receive branches and the limits of interpreting unpopulated artwork. The [powered cable test](../lab/0.8/README.md#powered-kkl-echo-test) uses the **OBD socket only** with the vehicle and ECU disconnected.

**Bench decision.** No working programmer is available for comparison. The drawings establish separate power paths on the DE9 board. They leave the need for switching during a read unresolved. Keep the existing harness and follow the [59F Lab read plan](../docs/memory.md#first-priority-for-59f-lab). No scope capture or relay purchase is needed for the current work. Do not interrupt a transfer or change wiring under power.

See [HW303 memory support](../docs/memory.md#io-terminal-on-hw303) for the manufacturer's claims and the limits of the KKL test.

## Disagreements that matter

| Cavities | What to establish |
|---|---|
| B4 and B17 | Both were powered in the working test. The Punto PDF lists B4 as battery via fuse 18 and B17 as ignition via fuse 16, both 7.5 A on that drawing. Verify them independently and retain the correct protection. |
| B10, B34 and case | All were grounded simultaneously during the test. B10 is undocumented in the Punto PDF. B34 is a lambda screen. Neither pin is established as a power return. Locate the original ground eyelet and return before using a new harness. |
| B16 | The operator used B16 for K-Line and obtained valid ECU responses. The Punto PDF says multifunction module. Confirm the vehicle route to diagnostic connector pin 7. On a standard OBD socket 4 and 5 are grounds and 16 is supply. Those socket numbers do not identify ECU pins. |
| B20 and B29 | B20 rises (CANH) and B29 falls (CANL) on the scoped ECU. Both are red/white on the PDF. Verify endpoints, polarity and bus topology before connecting anything. |
| A13, A14, A22, A20, A29 | The Punto PDF labels three wires VSS. The Fiat 2000 chart and Doblò diagram support A13 MAP, A14 IAT and A22 reference. They differ over A20 and A29 for the return. Check the intake plug directly. |
| A9, A17, A18, A19 | The Fiat 2000 stepper entries bracket A9/A18 and A17/A19. The earlier comparison suggested A9/A19 and A17/A18. Establish actual winding pairs on the disconnected motor. |
| A20, A24, A32 | The sketch omits the cam signal. Trace the cam and throttle connectors. Related wiring suggests cam return, signal and supply respectively. Check shared connections. |
| A23 | Fiat 2000 supports oil pressure at 0 V key-on and 11–14 V running. The older PDF says level. Trace the switch itself. |
| B1, B21, B31 | Second lambda connections are present on the PDF. Verify the actual loom before classifying a cavity as unused. |
| B6, B8, B18 | Identify the controlled relay coils and every load on their switched contacts. Fiat 2000 labels B6 engine control, B8 single fan without A/C or low speed with A/C, B18 high speed. Check the donor equipment. |

## How the groups fit together

* **Position and speed.** A25/A35 correspond to the crank pair in both sources and A34 to its screen. Sensor type and polarity still need confirmation. Trace a fitted gearbox sender to the body computer and ECU separately. On the HW023 comparison file, the running program receives speed over CAN even though a pulse routine exists.
* **Air and temperature.** A3 is associated with throttle and A5 with coolant. Check reference and sensor return splices separately. Do not tie sensor returns to body ground merely because they measure near zero volts.
* **Actuators.** The PDF assigns A28, A36, A37 and A27 to injectors 1 through 4. A10/A38 go to coils, A9/A17/A18/A19 to idle control and A26 to purge. Trace relay supply, driver and shield separately. An ECU driver pin can carry destructive transients.
* **Swap boundaries.** Stand-alone gauges remove the need for the original display connections. Engine temperature, fan control, diagnostics, VSS and start authorization can still depend on ECU inputs and other modules. Retain the matching authorization components until the actual donor arrangement is documented. The absence of A/C or power steering does not establish a safe fixed input voltage.

Read [the KKL guide](../docs/memory.md) for what a successful connection can establish. The bench electronics diagrams elsewhere in this project describe separate adapter hardware and do not resolve any of these pin conflicts.
