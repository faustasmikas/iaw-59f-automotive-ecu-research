# Punto 188 loom identification

**This is an unpowered tracing guide.** The 59F.M3 HW303 1808-0MZ has two 38-way connectors. The supplied sketch and [Punto pinout PDF](Punto_59F_pinout_reference.pdf) disagree on orientation and on several assignments. The [first physical ID test](../bench/1808-0MZ.md) records one working combination. It did not establish the minimum wiring or the current rating of any return. Avoid applying power, grounding a spare cavity or connecting an ECU output to a logic pin on the basis of these tables.

[Print the loom check](Punto_59F_loom_check.pdf) · [Download the 76-cavity CSV](continuity.csv) · [Review the older HW023 VSS logic](../calibration/HW023_VSS/VSS.md)

## Reading the connector

Here **A** refers to the engine harness and **B** to the body harness by the convention used in the project notes. Match the physical connector keys, latch and moulded numbers before adopting these letters. Looking into the mating face and looking from the wire side reverses the order. The PDF draws 1 at the left of the top row. The original sketch draws 1 at the right. The four row ranges are 1–10, 11–19, 20–28 and 29–38. A row range alone cannot establish orientation.

The CSV transcribes the PDF separately from the project sketch and provides blank columns for evidence. An unlisted cavity may be occupied on a different loom. The PDF's colour descriptions refer to its pictured loom only. The related Doblò eLearn drawings linked in the printed sheet provide candidates for tracing. The Punto donor is the reference that needs verification.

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
| B20 and B29 | Candidate CAN pair. Both are red/white on the PDF. Verify endpoints, polarity and bus topology before connecting anything. |
| A13, A14, A22, A29 | The PDF labels three wires VSS. The alternative intake-sensor hypothesis is A13 MAP, A14 IAT, A22 reference and A29 return. The related four-pin sensor drawing gives component pins 4, 2, 3 and 1 respectively. Check the intake plug directly. |
| A20, A24, A32 | The sketch omits the cam signal. Trace the cam and throttle connectors. Related wiring suggests cam return, signal and supply respectively. Check shared connections. |
| A23 | The documents disagree on oil level versus pressure. Trace the switch itself. |
| B1, B21, B31 | Second lambda connections are present on the PDF. Verify the actual loom before classifying a cavity as unused. |
| B6, B8, B18 | Identify the controlled relay coils and every load on their switched contacts. The pump and main relay may have been conflated. The fan speed order is unconfirmed. |

## How the groups fit together

* **Position and speed.** A25/A35 correspond to the crank pair in both sources and A34 to its screen. Sensor type and polarity still need confirmation. Trace a fitted gearbox sender to the body computer and ECU separately. On the HW023 comparison file, the running program receives speed over CAN even though a pulse routine exists.
* **Air and temperature.** A3 is associated with throttle and A5 with coolant. Check reference and sensor return splices separately. Do not tie sensor returns to body ground merely because they measure near zero volts.
* **Actuators.** The PDF assigns A28, A36, A37 and A27 to injectors 1 through 4. A10/A38 go to coils, A9/A17/A18/A19 to idle control and A26 to purge. Trace relay supply, driver and shield separately. An ECU driver pin can carry destructive transients.
* **Swap boundaries.** Stand-alone gauges remove the need for the original display connections. Engine temperature, fan control, diagnostics, VSS and start authorization can still depend on ECU inputs and other modules. Retain the matching authorization components until the actual donor arrangement is documented. The absence of A/C or power steering does not establish a safe fixed input voltage.

Read [the KKL guide](../docs/memory.md) for what a successful connection can establish. The bench electronics diagrams elsewhere in this project describe separate adapter hardware and do not resolve any of these pin conflicts.
