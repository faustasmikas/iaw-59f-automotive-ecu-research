# Which CAN frames should the 59F send?

**Expect engine status on `0x0DD`, node status on `0x701` and a conditional seven-byte message on `0x0C7`.** The first two appeared on the isolated 1808 bench. There is no periodic deadline for the third. Its absence in both captures is consistent with the 1812 program.

[Open the offline explorer](Explorer.html) · [Message inventory](messages.csv) · [Passive DBC](IAW59F_M3_HW303_1812.dbc) · [Recorded attempts](../../bench/can/lab010/README.md) · [Reproduce the analysis](check_tx.py)

| 11-bit ID | Bytes | When the 1812 application requests transmission | Observed 1808 data |
|---|---:|---|---|
| `0x0DD` | 7 | Every **50.008 ms** in the free-buffer model | `00 14 00 00 00 00 00` |
| `0x701` | 2 | Pending at CAN initialization, then **1,954.313 ms** without intervening events. A separate event can request an earlier update. | `00 56` |
| `0x0C7` | 7 | Only when software marks this record pending | Unseen in both runs |

The file is the [59F.M3 HW303 1812-0MZ reference](../../firmware/59F/304KiB/IAW59F_M3_HW303_1812-0MZ_71736339.bin), Fiat 71736339, 304 KiB. The project unit identifies as **1808-0MZ**, Fiat 55181132. Its flash remains unread. The 1812 timings above assume the [25 MHz clock model](Evidence.md#rate-estimate), regular scheduler service, no competing gates and free transmit objects. They describe requests to the CAN controller. Neither log measures the usual on-car periods.

## Why the two logs repeat every 260 ms

Only the ECU and an input-only B29 pickup were on CAN. KKL uses a separate wire. No other node acknowledged a frame. There are two effects at different timescales.

**1. The CAN controller retries individual frames.** At 50 kbit/s one bit takes 20 µs. A reconstruction of the logged IDs and data gives the following lengths, including stuff bits from start of frame through CRC.

| Attempt | Stuffed bits through CRC | Extra bits in the error-passive model | Total | Measured median in each run |
|---|---:|---:|---:|---:|
| `0x701  00 56` | 54 | 27 | 81 | 1.620 ms |
| `0x0DD  00 14 00 00 00 00 00` | 100 | 27 | 127 | 2.540 ms |

The 27 bit times allow one CRC delimiter, one recessive ACK slot, a six-bit passive error flag, eight delimiter bits, three intermission bits and eight suspension bits. This explains the measured spacing. The CSV records attempts and the ACK observation, without raw bits or an error-counter readout. It cannot independently establish the controller's error state. The [scope tests](test_scope.py) use reconstructed bit strings for this comparison.

**2. The application can reinitialize CAN when the transmit object stays busy.** The 1812 program checks a transmit request before reusing a slot. If a request stays pending, the engine update due near 100 ms cannot enter its object. The fifth busy check initiates recovery. The table follows [the offline translation](check_tx.py) from a CAN initialization at tick zero.

| Tick | Approximate time | Predicted action with persistent pending requests |
|---:|---:|---|
| 1 | 2 ms | Queue `0x701` because initialization set its pending flag. |
| 25 | 50 ms | Queue `0x0DD`. Object 2 takes priority over object 3 on retry. |
| 50–54 | 100–108 ms | The next `0x0DD` encounters a busy transmit object five times. |
| 55 | 110 ms | Start the 150-count recovery wait. |
| 130 | 260 ms | Reinitialize CAN and set status variables. |
| 131 | 262 ms | Queue `0x701` again, **130 ticks after the previous request**. |

At 2.00032 ms per tick that gives **260.0416 ms** per cycle. The first accepted `0x701` attempt in each group gives these results on the S3 clock.

| Run | Complete intervals | Median | Median minus model |
|---|---:|---:|---:|
| Focused KKL | 230 | 260.055 ms | +13.4 µs |
| All supported KKL channels | 229 | 260.056 ms | +14.4 µs |

The 459 intervals exclude the startup gap in the first CSV. The model also explains the order of the groups. The [controller manual, chapter 18, pp. 18-18 to 18-20](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf#page=374) describes the TXRQ encoding and preference for the lowest pending object number after an error. This behavior is consistent with 30 attempts at `0x701` followed by usually 82 at `0x0DD`. The model does not predict every single edge or discarded burst. USB delivery times and S3 pulse-decoder timestamps are unsuitable for identifying the exact instant of the CPU call.

**The timing supports CAN recovery.** It does not show that the entire ECU restarted or that a 260 ms heartbeat exists. An acknowledged capture with the original network operating normally would distinguish the ordinary schedule from the bench retries. Repeating the same isolated recording adds little.

## What the payloads mean

Byte numbers start at zero. Names below describe the observed computations. Physical labels still need measurements on a changing input.

### 0x0DD · engine status

| Bytes | Interpretation from the 1812 builder at `2B59C` | Reading `00 14 00 00 00 00 00` |
|---|---|---|
| 0 | Bit 7 is set when internal byte DD78 is zero. The other contributions are cleared in the builder. | 0 |
| 1 | Combines DB61 shifted left 3, a DBED nonzero flag at bit 2, DB63 at bit 1 and DB64 at bit 0. | `14` has bits 4 and 2 set. The low two bits of the DB61 field read 2. The coolant status flag is set. |
| 2 | Normally the coolant byte, with 40 subtracted to obtain °C. State 4 forces zero. | **Ambiguous.** The ECU also refused PID 05. Do not report −40 °C as measured coolant. |
| 3 | Cleared in this builder. | 0 |
| 4–5 | Big-endian word from DB68. A pulse-derived index uses an accumulator and elapsed time. Physical units unknown. | Raw 0 |
| 6 | Low byte of RPM shifted right five. Multiply by 32 to get the bottom of a 32 RPM bin. State 6 can retain the previous byte. | Bin 0–31 RPM. KKL independently reported 0 RPM. |

For example, 3,000 RPM produces `5D` for the range 2,976–3,007 when updated. The [diagnostic cross-check](Evidence.md#engine-output-0x0dd) links the RPM and temperature sources to PIDs 0C and 05. A zero sample cannot validate either scale.

**Pulse index evidence.** The call at `2B644` stores the result of `1BB66` in DB68. This routine snapshots and clears D340:D342. Accumulation paths include `1B29E`, `1B362`, `1B5CA` and `1B914`. The latter two read a per-channel buffer based at D370. The calculation uses elapsed counts or an initial interval, a reference coefficient of 750 at `4863C` and the constant `3323` hex. The [HW023 reference](../../firmware/Earlier_uploads/IAW59F_M3_HW023_3804-ML4_46820323.bin) independently calls `21FBA` at `11F70` with corresponding operations at `21FBE–22004`. A rate-like value is plausible. There is no validated conversion to injection milliseconds, fuel flow or L/100 km.

### 0x701 · node status

The first byte comes from DB6B, cleared at initialization. The second is packed at `2B6A4–2B6C8`. The observed `56` is binary `0101 0110`.

| Bits in byte 1 | Source | Observed | Interpretation |
|---|---|---:|---|
| 7–6 | DB6C | 1 | The busy-buffer recovery path sets 1. Other code also writes this variable. |
| 5 | No contribution identified | 0 | Leave unassigned. |
| 4 | DB6D | 1 | A scan of up to 16 entries found an internal status result of 2. No specific fault can be identified. |
| 3 | DB6E | 0 | Initialized to 0. |
| 2 | DB6F | 1 | Initialized to 1. |
| 1–0 | DB70 | 2 | Recovery sets 2. The builder also sets 2 after packing. |

The high field, bit 2 and the low field are consistent with the reinitialization path. Bit 4 depends on a separate check. This fits `00 56` without assigning an OEM message name or assuming a specific reason for every bit. The recording did not establish the very first payload at key-on.

### 0x0C7 · event record

The first row has **both** a real ID and an event-only schedule. The seven one-byte sources start at DB54. Initialization clears its pending byte. Two buffer preparation paths set it, and successful queueing clears it. An elapsed timer by itself cannot select this record. No actual `0x0C7` bytes appeared in either recording. Its external trigger and application meaning remain unassigned.

## Which messages go the other way?

The seven populated **receive** entries are `0x0C6` (7), `0x0CF` (6), `0x0E5` (4), `0x0F0` (8), `0x0F2` (1), `0x0F3` (0) and `0x700` (4). In particular, [road speed](../binary/Review.md#road-speed-and-fuel-level) arrives on `0x0E5` and raw fuel level on `0x0F0`. The isolated engine ECU has no scheduled transmit row for either. A branch in the `0x700` receive callback can mark `0x701` pending earlier. The `0x0F3` receive row has zero length and its callback immediately returns. A receive entry establishes neither the sender nor its presence on every car.

## How to verify the flash interpretation

Offsets here refer to the 304 KiB file. RAM labels such as DB50 use the CPU's address space. The [CSV](messages.csv) indexes every populated row and its corresponding hardware object.

* **Direction.** At `4B116` there are 15 ten-byte entries. TX slots 1–3 contain `0x0C7`, `0x0DD` and `0x701`. RX slots 6–12 hold the inputs above. IDs `FFFF` in slots 4, 5 and 13–15 are placeholders. The application walks 58-byte TX records at `4ADC4` and 56-byte RX records at `4AEE6`. The TX loop ends at the first `FFFF` ID. A schedule word of `FFFFFFFF` is a separate field.
* **Timing.** The scheduler at `2B2CC` tests the low 31 bits of the word at TX record +8. It accepts a due deadline unless the masked interval is `7FFFFFFF`. Otherwise it requires bit 31 and a pending byte. The words are `FFFFFFFF` for `0x0C7`, `00000031` for `0x0DD` and `800007A1` for `0x701`. The last two give 49 and 1,953 counts. Two counts per tick give 25 and 977 ticks. Initialization staggers the initial deadlines by the row index and sets DB50 for `0x701`. The normal queue path at `2B358–2B374` updates the deadline and clears the pending byte.
* **Busy path.** `36D74` checks the object's TXRQ pair against the reset encoding. `2B1C0–2B1F4` counts consecutive busy checks. `2B3B4` advances a failed deadline by one count. `2B378–2B3B0` waits 150 counts before calling `2B04C` and writing DB6C and DB70. The `0x701` status packer then sees the new values. The controller's individual retries continue during the wait.
* **Cross-checks.** All four archived HW303 1812 images share the application code and these object tables. The scheduler call is gated by `4A799`, which is 1 on M2 and M3 and 0 on M5 and M7. The older big-endian HW023 3804-ML4 rows at `3C192`, `3C1E2` and `3C232` agree on the three IDs, lengths and timing words. Its code independently implements the masked deadline and pending test at `12402–12428`, threshold of five at `12310`, wait of 150 at `1247C` and state writes at `12494`. These checks do not substitute for the missing 1808 flash.

From the repository root, run `python3 -B analysis/can/check_tx.py`. It checks firmware hashes, table structure, instruction bytes, time calculations, the event-only case and the 459 measured intervals. It models selected branches without emulating the full CPU. The busy-object calculation assumes no competing faults, timer wrap, external events or long scheduler stalls during the modeled interval. [Full test commands](../../docs/verification.md#hw303-can-interpretation)
