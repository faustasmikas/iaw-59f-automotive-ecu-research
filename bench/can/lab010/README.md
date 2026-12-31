# 59F Lab 0.10 | Simultaneous B29 and K-Line captures

**The S3 captured CAN while Lab polled the ECU on a separate KKL cable.** Two one-minute recordings show the same repeating groups of `0x701` and `0x0DD`. The all-channel run has 25,751 consecutive CAN records and 417 positive OBD samples. Neither run contains a reported CAN acknowledgement.

The operator confirmed the [two-resistor B29 pickup](../B29.md) and an isolated 59F with only the passive logger on CAN. Lab reports PULSE mode at 50 kbit/s. Both captures carry the same S3 boot tag in the private originals. The project ECU is IAW 59F.M3 HW303 1808-0MZ, Fiat 55181132. Attribution is by setup because Mode 01 does not identify this ECU. The CSVs do not establish the exact resistor values, pin voltages, sketch revision or vehicle compatibility.

[Focus extract](focus.csv) · [All-channel extract](all.csv) · [Plot](bursts.png) · [Offline checks](../../../tools/check_lab010_logs.py)

![Two bench runs with alternating CAN message attempts, aligned at the first full group of ID 0x701](bursts.png)

## Two messages and two timescales

| Standard ID | DLC | Data in every recorded attempt | A · Focus | B · All | Median interval within a group |
|---|---:|---|---:|---:|---:|
| `0x0DD` | 7 | `00 14 00 00 00 00 00` | 18,914 | 18,851 | 2.540 ms |
| `0x701` | 2 | `00 56` | 6,930 | 6,900 | 1.620 ms |

Counts above use the continuous portions. A further 17 buffered `0x701` attempts precede the gap in A. The 2.540 ms spacing agrees with the [independent Hantek measurement](../README.md). Only `0x0DD` was identified in those earlier short scope windows.

* Each full `0x701` group contained 30 attempts, across 231 groups in A and 230 in B. In B, all 229 complete intervening `0x0DD` groups contained 82 attempts. In A, 228 contained 82, one contained 80 and one contained 81. First and last partial `0x0DD` groups are excluded from those group-size counts.
* The median interval from the beginning of one `0x701` group to the beginning of the next was **260.055 ms** in A and **260.056 ms** in B. The S3 clock provides these intervals. USB delivery batches many attempts into one PC timestamp.
* Lack of ACK did not keep this ECU on a single ID. An ACK-capable network may change the pattern. These are isolated-bench repetitions, not normal vehicle update rates. No `0x0E5` or `0x0F0` sender was present in the recorded traffic. Both payloads stayed constant, so neither log establishes signal scaling or the meaning of `00 56`.

### Reference check

**[What the application schedules](../../../analysis/can/Transmit.md)** · [Compare the timelines](../../../analysis/can/Explorer.html). The third TX record, `0x0C7`, requires an event. The 1812 busy-object model predicts reinitialization after 130 ticks or 260.0416 ms. Both recorded median group intervals fall within 15 µs of this prediction. The unacknowledged repetitions cannot establish the normal vehicle schedule. No additional emission from the 1808 ECU is inferred from the reference alone.

The [HW303 CAN object index](../../../analysis/can/Evidence.md#standard-identifiers-and-direction) has matching standard transmit entries in all four archived 1812 HW303 images (M2, M3, M5 and M7). On these 304 KiB files, slot 2 at `0x4B120` holds `0x0DD` / DLC 7, and slot 3 at `0x4B12A` holds `0x701` / DLC 2. The corresponding records at `0x4ADFE` and `0x4AE38` agree. The older M3 HW023 3804-ML4 reference also contains `0x701` / 2 at `0x3C232`. This supports the ID, size and likely direction. These files are distinct from the project ECU's unread flash. A frame ID alone cannot establish a protocol role.

## Capture quality

| Check | A · Focus | B · All |
|---|---:|---:|
| All CAN attempts in CSV | 25,861 | 25,751 |
| Continuous sequence numbers | 3,902–29,745 | 90,438–116,188 |
| Continuous attempts | 25,844 | 25,751 |
| First-to-last continuous S3 time | 60.007465 s | 59.788151 s |
| Sequence numbers missing inside continuous portion | 0 | 0 |
| Invalid serial lines reported by Lab | 0 | 0 |
| Rejected pulse bursts between comparable heartbeats | 293 | 278 |

In A the PC received 72 heartbeats covering 35.5 seconds of S3 time at the same PC time, 5.864 ms after recording began. At 32.233 ms the PC logged sequences 17 and 3,902 together, although the S3 timestamps differ by **9.035058 seconds**. The single jump accounts for all **3,884** missing sequence numbers. This strongly suggests queued data at startup. The CSV cannot identify which buffer was responsible. Do not spread the gap over the live minute or infer nine seconds of ECU silence. B has no such discontinuity.

PULSE counts an attempt only after the sketch accepts a burst. Its reject counter rose from 48 to 341 between the first and last heartbeats after the gap in A and from 1,039 to 1,317 in B. These counts can include incomplete bursts. They do not measure USB errors or give an exact number of missed CAN frames. The S3 reports the ACK observation, and the CSV omits the original bitstream, so the CAN CRC and ACK cannot be checked independently for every attempt.

## KKL results

Lab recorded the same supported-PID mask `BE 3E B8 11` in both runs. The checker verifies the echo, addresses, length, additive checksum and response association for all 544 completed K-Line exchanges, including initialization, mask reads and four refusals. The samples agree with [earlier stationary diagnostics](../../1808-0MZ-lab04.md).

| Channel | PID | A · Positive samples | B · Positive samples | Value or status |
|---|---|---:|---:|---|
| Engine speed | 0C | 60 | 42 | 0 rpm |
| Vehicle speed | 0D | 59 | 42 | 0 km/h |
| Intake pressure | 0B | — | 42 | 12 kPa reported. No independent pressure check. |
| OBD load | 04 | — | 42 | 0%, distinct from Fiat air mass in kg/h |
| Spark advance | 0E | — | 42 | 0° |
| Fuel system 1 | 03 | — | 42 | 01, open loop / warm-up |
| Front oxygen | 14 | — | 42 | 0 V |
| Rear oxygen | 15 | — | 41 | 0 V |
| Short and long trims | 06, 07 | — | 41 each | 0% each |
| Coolant | 05 | 0 | 0 | `7F 01 22` in both |
| Throttle and intake temperature | 11, 0F | — | 0 each | `7F 01 22` in B |

A dash means the channel was outside the selected set. The ECU declined those three PIDs under the test conditions despite advertising them. No coolant value can be used to validate byte 2 of `0x0DD`. The last rear oxygen entry in B is a **local recording deadline** with no wire trace. It follows 41 successful PID 15 replies and provides no evidence of an ECU refusal or sensor fault.

## Reproduce

The CSV extracts preserve all rows with relative times. They omit the PC wall clock, COM port names, boot tag, private paths and free text. `pc_us` measures elapsed PC time. `s3_rel_us` is relative to the first continuous CAN record in each run, so earlier records have negative values. `seq` is the cumulative accepted-attempt count, also shown at heartbeats. `gap` counts missing sequence numbers before the row. `rejects` is the cumulative rejected-burst count. `tx_hex` and `rx_hex` are KKL packets after removing the verified echo. Sort by the appropriate numeric clock. The clocks have separate origins and cannot provide sub-millisecond cross-bus alignment.

Run `python3 -B tools/check_lab010_logs.py` from the repository root with Python 3.10+. Add `--plot` with matplotlib to regenerate the graph. Use `--originals FOCUS.csv ALL.csv` locally to verify the two original files against the public extracts. The checker is offline and specific to these captures.
