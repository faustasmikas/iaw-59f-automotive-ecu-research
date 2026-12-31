# One-way K-Line tap for the 59F bench

**Do not tee a stock KKL directly onto the live wire if silence is essential.** The USB serial driver can change control lines during enumeration, open or close. A stock KKL can add a second pull-up even if the PC never writes a byte. A shared K pin carries both directions, so cutting the wire to OBD 7 also cuts reception.

The listener needs a high-impedance input on **ECU B16** and a receive signal on **KKL OBD 7**. Galletto remains connected to the ECU exactly as in the successful read. A verified commercial one-way K-Line monitor is also suitable. If the KKL has a documented listen-only modification, verify that it isolates the output driver **and** deals with its pull-up. A USB chip marking alone cannot tell you where to cut a trace.

## Optional external buffer for a stock KKL

This is an **untested engineering suggestion** for a short, regulated 12–14 V bench with a common ground. Verify it first. It keeps the KKL on a separate local signal node and requires no modification inside the cable. It provides direction control, not galvanic isolation. It has no automotive transient or reverse-polarity protection. Keep it off an installed vehicle. Use a current-limited, fused supply, no coils, injectors, pump or starter.

Use two 2N7000 N-channel MOSFETs, two 22 kΩ resistors and one 4.7 kΩ resistor. Ordinary ¼ W parts suffice. Add a 100 nF ceramic capacitor rated for at least 25 V between the buffer supply and ground. Check the actual transistor datasheet for G, D and S. Manufacturers and package variants differ.

```text
                      ORIGINAL BENCH
     Galletto K ────────────●───────────────── ECU B16
                            │
                           22 kΩ
                            │
                            ●────── gate Q1
                            │
                           22 kΩ
                            │
                           GND

                    LISTENER BRANCH ONLY
     local +12 V ── 4.7 kΩ ───●──── gate Q2
                               │
                           drain Q1           KKL OBD 7
                          source Q1               │
                               │              drain Q2
                              GND            source Q2
                                                  │
                                                 GND

     local fused +12 V ─────────────────────── KKL OBD 16
     bench ground ─────── both sources ────── KKL OBD 4 and 5
```

| Node | Wire together |
|---|---|
| Input | One end of the upper 22 kΩ resistor and the existing B16 / Galletto K junction |
| Q1 gate | Both 22 kΩ resistors meet here. Lower resistor returns to ground |
| Intermediate | Q1 drain, Q2 gate and the lower end of the 4.7 kΩ pull-up |
| Listener signal | Q2 drain and KKL OBD 7 only. **No jumper back to B16** |
| Return | Q1 source, Q2 source, lower 22 kΩ return, bench ground and KKL OBD 4/5 |
| Supply | Fused steady bench positive feeds KKL OBD 16 and the upper end of the 4.7 kΩ pull-up |

Do not confuse ECU connector B16 (signal) with OBD 16 (supply). Keep ECU power control with Galletto. Never bridge the programmer's switched outputs to the listener supply. Leave other KKL pins disconnected. Confirm power and polarity using your own adapter documentation.

**Check the KKL end before use.** This design assumes a conventional KKL with a resistive K pull-up and a low-side driver. The adapter's own pull-up supplies the high level on the separate output node. Verify this with a meter and a known load. Do not short pin 7 to ground to measure current. If the KKL output is actively driven high, lacks a defined high level or its circuit is unknown, stop and identify the interface before using this design.

At an idle 13.5 V, the input divider draws about 0.31 mA and the Q1 gate sees about 6.75 V. Q1 holds Q2's gate low, so the adapter sees an idle high. When B16 is near ground, Q1 releases Q2's gate, Q2 pulls the local KKL pin low and the two inversions preserve polarity. With an **example** 510 Ω pull-up at 13.5 V, the output sinks about 26 mA during a low. Check the actual pull-up and device limits. Keep leads short. This circuit adds a small input load and propagation delay. It still needs measurement.

## Check with the Hantek 1008C

1. **Test off the ECU first.** Leave Galletto and the ECU disconnected. On the input side, substitute a 1 kΩ resistor from the simulated B16 node to the regulated supply. Verify all returns share the same ground before attaching scope clips, particularly with PC-powered equipment.
2. Connect CH1 to simulated B16 and CH2 to KKL pin 7. Both scope grounds go only to bench ground. Use suitable input ranges. With the KKL powered, both signals should be high. Pull only the simulated B16 node low with a switch to ground, retaining the 1 kΩ pull-up. Both signals should go low. Release the switch and both should rise. Never do this switch test on an ECU or Galletto wire.
3. With the dummy input held high by the resistor, observe CH1 while attaching USB and starting and stopping the listener. It must remain high. Repeat with the input held low. Check for glitches on **CH1**. Confirm that there is no direct wire between the output node and the actual bus. Remove the dummy resistor and switch before fitting the tap.
4. With power off, fit the tap. During a short Galletto model check compare CH1 at B16 to CH2 at KKL 7. Check polarity, clean lows, idle level and edge delay. At 10,400 baud a bit lasts about 96 µs. A much higher rate leaves less margin. A scope capture with too few samples cannot establish timing quality.
5. If Galletto identification slows, fails, or the bus levels change appreciably compared to Galletto alone, stop. Remove the entire tap with power off. Do not start a long read until the short check is reliable.

These checks reduce uncertainty. Neither a static test nor software can certify that a particular adapter or assembled circuit is silent under every fault condition.
