# Hantek 1008C | 59F.M3 HW303 bench CAN

**B20 behaves as CANH and B29 as CANL on this ECU.** The cleanest recording contains a CRC-valid 11-bit Classical CAN attempt at approximately **50 kbit/s**. The ACK slot stays recessive. This is the first physical match for the [1812 prediction](../../analysis/can/Evidence.md#engine-output-0x0dd) of ID `0x0DD` with seven bytes.

The operator reported measuring directly at pins 20 and 29 with no added resistors. CH1 is B29, CH2 is B20. Both exports within each test are simultaneous. The three tests are separate acquisitions. The project ECU is IAW 59F.M3 HW303 1808-0MZ, Fiat 55181132. Attribution is based on the test context. The traces contain no ECU identification exchange.

![Test 3 paired voltages, start and ACK slot](pins.png)

**[Optional single-wire bench pickup](B29.md)** · B29 alone reproduced this attempt. [B29 RX 1.0](../../downloads/59F_B29_RX_1.0.zip) is a receive-only ESP32-S3 sketch for use with two resistors and 59F Lab 0.10. Verify the tap on the scope first. [Two later bench captures](lab010/README.md) confirm the B29 pickup worked with simultaneous KKL polling and also recorded 0x701. The release guide describes the earlier, offline-only stage.

## Pin assignment and electrical limits

| Pin | Test 3 recessive median | Dominant median | Observation |
|---|---:|---:|---|
| B20 / CH2 | 0.021 V | 4.132 V | Rises during a dominant zero, CANH |
| B29 / CH1 | 4.922 V | 0.780 V | Falls during a dominant zero, CANL |

The split idle levels are characteristic of [fault-tolerant CAN](https://www.nxp.com/docs/en/data-sheet/TJA1054.pdf). The unconnected harness may lack the bias present in a car, so the exact transceiver and vehicle network remain unconfirmed. Polarity follows the decoded dominant state, not the higher idle voltage. **Leave the high-speed TJA1050 and 120 Ω termination disconnected on this pair.** Use the [bench input instructions](../../lab/0.10/CAN.md) for a proposed receive-only alternative. No resistor can acknowledge a CAN transmission.

## Results

The voltage-only CSVs preserve the original values and zero-based sample indices. Times assume ten horizontal divisions per export, consistent with the earlier [KKL timing check](../1808-0MZ-lab081.md). The TXT headers omit explicit sample rate. A different record length in divisions would rescale the times.

| Pair | Header | Points per channel | Inferred samples/bit at 50 kbit/s | Result |
|---|---|---:|---:|---|
| [Test 3](test3.csv) | 500 µs/div | 2,000 | 8 | One complete attempt from sample 516. The next starts at 1,532 and is truncated. |
| [Test 1](test1.csv) | 2 ms/div | 2,000 | 2 | Seven complete copies from sample 150, 254 samples apart. Corroboration at lower resolution. |
| [Test 2](test2.csv) | 5 ms/div | 1,875 | 0.75 | Undersampled. The shape fits the repeated pattern. No independent frame decode. |

* **Test 3.** Pin 20 alone, pin 29 alone and their difference give the same identifier, DLC, data `00 14 00 00 00 00 00`, CRC-15/CAN match and absent ACK. At 400 kSa/s the shortest bit spans eight samples or 20 µs. The next start is 1,016 samples later, or 127 bit times (2.54 ms). ACK is bit 101 counting the start bit as zero and retaining stuff bits. It remains recessive from 2,020 to 2,040 µs after start.
* **Test 1.** The normal scope scanner deliberately skips traces below six samples per bit. A separate fixed-rate replay checks each aligned copy against the standard frame parser. Both sampling phases yield the same state on these bit plateaus. Low resolution can hide glitches. These repetitions do not give independent evidence of changing sensor values.
* **Test 2.** With sample times fixed by the headers, a single phase shift aligns all 1,844 points with absolute differential above 2 V to the repeating test 3 template. The other 31 points were excluded as near transitions. This consistency check cannot recover missing bits or verify a CRC independently.

The repeated payload and empty ACK slot are consistent with an isolated transmitter retrying. **2.54 ms measures the retry spacing in these files.** The normal message interval on a working network remains unknown. There is no evidence here of a successful exchange with a second node.

## Meaning of the bytes

For the **1812-0MZ installer reference**, zero-based byte 1 bit 2 is set, byte 2 is zero and byte 6 is zero. A temperature conversion of zero to −40 °C would be unreliable because the reference can substitute zero. The RPM bin is zero and may be stale. This single payload cannot calibrate either field. These traces give no independent confirmation of road speed `0x0E5`, fuel level `0x0F0`, BCM behavior or a flash or EEPROM transfer.

Run `python3 -B tools/check_lab010_can.py --cpp` from the repository root with Python 3.10+ and g++. It checks the original Python parser and compiles the sketch's own pulse decoder on the host. It tests a corrupted bit and an artificial ACK separately. Omit `--cpp` for the Python checks alone. Use `--plot` with matplotlib to regenerate the graph. The public CSVs exclude archive metadata and include only the paired voltages. No raw user archive or private IDs are included.
