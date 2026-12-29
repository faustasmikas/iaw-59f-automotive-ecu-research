# Decoder interface findings and the powered KKL test

**The DE9 layout suggests that the FT232RL can exchange serial data through the comparator while the PIC shares those signals.** The drawing gives the PIC additional control over the circuit. A stock KKL could reproduce some serial behavior without reproducing the custom board's other functions. A working direct PC-to-ECU flash session has yet to be demonstrated.

## Evidence from the DE9 version

I compared the labelled layout with connected copper shapes in the supplied `59F_DECODER` board files. The copper artwork and the populated screw-terminal board photo in the other archive are different designs. The following findings apply to the DE9 artwork only.

| Source | SHA-256 |
|---|---|
| Copper2.GBR | `a6d8844e3d46ebad13777281f45d8ca6d7f8fd8950c952d58892dabb2b4f1cff` |
| PCB Layout.pdf | `341797e6834efcc69ed992b9d8964f0fd0358ce14205199b6713377898199bc8` |

For the copper check, group overlapping pads, flashed discs and swept conductors on the copper layer. Exclude the four isolated drawing-frame strokes. The outline of a part is insufficient to join two copper islands. The second column below additionally assumes fitted links and resistors where labelled on the assembly drawing. The component markings, pin numbering and function need independent confirmation on a real board.

| Copper observation | Interpretation with components fitted |
|---|---|
| FT232RL TXD at pin 1 reaches two distinct link holes on the same copper. | One link branches toward the PIC RX input through a resistor. Another reaches the LM339 input network. The latter path need not traverse the PIC UART. |
| FT232RL RXD at pin 5 reaches a resistor pad. The opposite pad goes to a link hole. | The link reaches a comparator output. The same output has a resistive path toward the PIC TX pin. An adapter-generated reply could therefore reach the PC. |
| The K terminal runs to a link footprint near the LM339. The comparator output and sensing network are on the other side. | This is consistent with a shared transmit and receive line. The drawing cannot establish signal levels or the switching threshold on a real unit. |
| FT232RL DTR, RTS and CBUS0–4 have isolated pads on this copper layer. The two relay driver input paths lead toward PIC port B through labelled resistors. | Direct FTDI control of the two relays has no visible support on this drawing. The PIC also has a transistor path toward the transmit network. |

The supplied PIC program accesses port B and has two UART divider settings. The clock marking on the other board would give roughly 10,417 and 39,063 baud if the same clock is used. Neither value establishes a wire rate here. Nothing in these traces establishes when a relay switches, whether the PIC must respond before a read, or whether the same behavior applies to the other board. Changing the FTDI identity cannot add circuitry.

## What Lab 0.8.1 can resolve

The 0.7 test read back settings with USB alone. The 0.8 [powered cable test](README.md#powered-kkl-echo-test) exercises the actual transmit and receive functions of the user's KKL without the ECU. The test uses three fixed rates observed in the PC software. It makes no claim that the ECU selects any particular one for memory access.

| Requested baud | One nominal bit | Five cycles of alternating data |
|---:|---:|---:|
| 10,400 | 96.15 µs | 961.54 µs |
| 38,400 | 26.04 µs | 260.42 µs |
| 62,000 | 16.13 µs | 161.29 µs |

The [0.8 bench trial](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/blob/main/bench/1808-0MZ-lab08.md) returned all 72 bytes with external power. All three scope files showed the same pattern at about 7.21 samples per bit and the same timebase setting. Lab 0.8.1 can send any one of these three fixed bursts in isolation. Save each result before changing rates.

A scope measurement at the OBD socket is the independent check. A transmitter and receiver using the same clock may echo correctly even with an inaccurate rate. A local echo can also occur before the external pin. The diagnostic ID result already established normal operation at the standard setting with this ECU attached.

* **Exact echo and corresponding scope waveform** support using this unloaded cable at the measured rate. An ECU and wiring can change the load and edge timing.
* **Exact echo with no pin 7 transitions** calls for checking the probe, reference ground, supply, cable circuit and pin selection. The echo alone is inconclusive.
* **Stopped or distorted at higher rates** calls for checking line voltage and rise time at the attempted rate. It does not show that the ECU refused any operation. Later rates were skipped.

## Decision for the 1808-0MZ spare

The next requirement for a sealed read remains a documented non-erasing HW303 transfer, including interface requirements and how returned ranges are identified. The [receiver](Decoder.md) is offline. The earlier ordinary read request was refused three times. No EEPROM data came from those trials.

Bootstrap is a separate fallback. I/O Terminal lists an ST10F168 and a 95160 for HW303. The supplied ST10Flasher manual discusses F168 flash dumping in bootstrap mode. Neither source confirms this particular board's access point, signal routing or read availability. Before modifying even a spare, verify the exact PCB revision, CPU, documented access method, compatible read tool and non-erasing procedure. Lab 0.8.1 has no bootstrap client. A successful embedded flash dump would still leave the separate EEPROM unresolved. See the [backup plan](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/blob/main/docs/memory.md).
