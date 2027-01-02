# Bench studies

**[ECU2 scans 1–4](boot/ecu2.md)** · [All pairwise differences](boot/ecu2-comparison.csv). Scans 1 and 2 match in full. Scan 3 has an unusually sparse extension. Scan 4 matches the incomplete ECU1 file exactly.

**[ECU1 boot-mode reads](boot/README.md)** · [Galletto error logs](boot/galletto-logs.md) · [Offline checker](boot/check.py). Three pre-write reads match in full. The owner confirmed that [scan 4](boot/README.md#readback-after-the-reported-rewrite) failed or stopped. The FF regions cannot establish an erase. See [how to identify the refused request](boot/README.md#what-code-10-tells-us) from the existing 59F Lab trace.

**[Galletto observed by KKL at 10,400 baud](1808-0MZ-kline.md)**. The third export matches both earlier reads. [Listener 1.1](../lab/KLine_1.1/README.md) reconstructs the known 320 KiB file from the saved trace offline. Standalone KKL initiation remains unverified.

**[FGTech Galletto 4 spare ECU flash](1808-0MZ-fgtech.md)**. The two 320 KiB exports match. [1808 definition and viewer](../calibration/HW303_1808/README.md). Neither of these two exports includes the later boot extension.

[Lab 0.10 simultaneous B29 and KKL recordings](can/lab010/README.md) show 0x701 and 0x0DD alternating on the isolated 59F. Includes the two sanitized CSVs, an interval plot and the startup gap analysis.

[Paired CAN captures](can/README.md) support 50 kbit/s and B20 CANH, B29 CANL. The ECU repeats 0x0DD with no ACK. See [Lab 0.10](../lab/0.10/CAN.md) for the separate USB logger.

The [first HW303 1808-0MZ identification test](1808-0MZ.md) covers a physical ECU and KKL cable. It records power, reported connections, a validated 59F Lab ID reply, fault codes and the limits of the test.

The [Lab 0.8.1 Hantek 1008C captures](1808-0MZ-lab081.md) verify both faster rates at OBD pin 7. The powered cable transmitted four complete 24-byte patterns with the ECU disconnected.

The [Lab 0.8 cable and scope results](1808-0MZ-lab08.md) compare USB alone with a powered KKL, decode all three CH1 recordings and describe the two follow-up measurements in Lab 0.8.1.

The [Lab 0.7 bench results](1808-0MZ-lab07.md) cover the connected and unplugged KKL tests, ID comparison, USB rate settings and independent reconstruction of the simulated receiver data. The [Lab 0.5 header trials](1808-0MZ-lab05.md) document the earlier refusal.

The [Lab 0.4 follow-up](1808-0MZ-lab04.md) covers the eight-code MultiECUScan comparison, all thirteen attempted live channels, three refusals, load units and the sensor reconnection test.

The [GuzziDiag and IAWDiag comparison](1808-0MZ-guzzi.md) covers three byte traces, ten memory-utility logs and a [75-identifier response table](1808-0MZ-pf1c.csv). It documents a valid fault reply that the 0.4 parser rejects.

[Bench59](Bench59/README.md) is a signal-source and logging prototype for a disconnected dummy-load bench. The example uses a Pico and Python. The sample CSVs contain generated data. They are unsuitable for calibration or pin verification. No working Fiat crank or cam waveform has been established here.

Use the [loom worksheet](../wiring/README.md) first. Automotive inputs and inductive output stages need appropriate conditioning, isolation, loading and transient protection before any microcontroller or instrument is connected. Keep fuel and live ignition loads off the measurement bench.

The [PCB fit review](board-notes/59F_board_fit.pdf) and [socket study](board-notes/59F_socket_study.pdf) are historical mechanical notes about a separate adapter. They do not establish ECU access or a tested interface. No third-party PCB firmware, drivers, programming utility or decompiled application is included.
