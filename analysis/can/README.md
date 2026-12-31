# 59F CAN study 1.2

**[Open the offline explorer](Explorer.html)** · [Three outputs and seven inputs](messages.csv) · [When each message is sent](Transmit.md) · [Passive DBC](IAW59F_M3_HW303_1812.dbc)

The 1812 M3 program has three populated transmit records. The [two Lab recordings](../../bench/can/lab010/README.md) show `0x0DD` and `0x701`. The absence of event-only `0x0C7` is consistent with the software. Reinitialization after a busy transmit object explains the 260 ms groups to within 15 µs of the median in each run. A normal acknowledged network remains untested.

**[The paired Hantek recordings](../../bench/can/README.md)** show B20 rising and B29 falling during dominant bits. They support 50 kbit/s and a CRC-valid `0x0DD` DLC 7 attempt with no ACK on the isolated 59F. The measured 2.54 ms retry spacing cannot establish a normal update period. See [59F Lab 0.10](../../lab/0.10/CAN.md) for logging CAN and K-Line together. The ZIP includes the measured voltage-only CSVs and graph under bench/.

> [!WARNING]
> AI-assisted research. Check the wiring independently. The split idle levels suggest fault-tolerant CAN. Keep the high-speed TJA1050 and 120 Ω termination disconnected from the measured pair. These files only interpret saved data. They cannot read flash or EEPROM. Do not generate traffic from the incomplete definitions.

The file studied is the **IAW 59F.M3 HW303 1812-0MZ**, Fiat 71736339, from an installer. The project ECU identifies as **1808-0MZ**, Fiat 55181132. A verified 1808 binary is still missing. The [firmware evidence](Evidence.md) includes an independent comparison with 59F.M3 HW023 3804-ML4.

## What to look for

Start with **50 kbit/s, Classical CAN, 11-bit identifiers**. Both recorded payloads remained constant, so their scaling still needs validation. Byte indexes in this guide start at zero. DLC is the payload length.

| ID | Direction at the 1812 ECU | DLC | Provisional interpretation |
|---|---|---:|---|
| `0x0C7` | Out | 7 | Event only. The DBC includes the record with no assigned signals. |
| `0x0DD` | Out | 7 | Byte 2 minus 40 gives coolant °C when available. Byte 6 times 32 gives the lower edge of the RPM bin when updated. Expect about 50 ms between normal transmissions. |
| `0x701` | Out | 2 | Status at startup, on an event or about 1.95 seconds after the last successful queue. Byte 1 includes a CAN state field. |
| `0x0E5` | In | 4 | Bytes 0–1 form a big-endian word in tenths of a km/h. Byte 2 bit 7 feeds a status check. Byte 3 is a rolling count. |
| `0x0F0` | In | 8 | Byte 5 is a raw fuel-level input. Byte 4 bit 0 feeds a status check. No validated conversion to litres or percent. |

Load [the DBC](IAW59F_M3_HW303_1812.dbc) in a CAN log viewer. It lists these five IDs and 19 fields. The [full inventory](messages.csv) also lists five additional inputs. Keep the original timestamps and raw data. An ID alone does not identify a sender. An 1808 scaling check requires the right length, changing values and agreement with independent readings.

**A bare ECU cannot supply the incoming road speed and fuel-level messages by itself.** Scope the original working network if available. In a one-ECU setup a silent monitor supplies no acknowledgement. You may see retries, an error flag, or no usable frame. An earlier unacknowledged message may prevent the expected one appearing. A repeated attempt is not evidence of the normal period.

## Explore a saved Lab recording

Extract the ZIP and open `Explorer.html`. The page includes the counts, first samples and two short timing windows from the sanitized [Lab 0.10 runs](../../bench/can/lab010/README.md). Select a transmit ID for the first matching payload. Use **Timing comparison** to switch between the measured S3 records and the application queue models. Read the timeline labels because each view has its own time window and origin.

**Open Lab CSV** accepts an original 59F Lab 0.10 log or the public extracts, up to 32 MiB. All processing is local. The page retains the longest contiguous sequence by CAN record count, splitting at a sequence jump or a backwards S3 timestamp. It counts only standard data frames with the listed DLC as matches. Unknown, extended, wrong-length and remote frames remain outside those counts. The page calculates a group interval only for two-ID, no-ACK runs with at least two transitions into `0x701`. This statistic is unsuitable for normal on-car periods. It displays no `0x0C7` payload.

## First capture with the Hantek 1008C

1. Check connector orientation and trace the pair on the unpowered, unplugged donor loom. **The measured bench pins are B20 CANH and B29 CANL.** Check independently on another unit. The [wiring references](../../wiring/README.md) disagree on polarity. Keep the working KKL on B16 for diagnostics only. It has no CAN interface.
2. Before powering a fused, current-limited bench, check the scope ground path, including USB and any earth connection. Use high-impedance probes. Both ground clips go to the same verified bench ground. **Never clip a ground lead to either CAN wire.** Use an appropriate differential probe if the ground path is uncertain. Keep coils, injectors and pump disconnected on the bench. Leave the existing vehicle termination alone.
3. If the pair is verified, use CH1 and CH2 for the two wires in the **same acquisition**. Record which channel was on which pin. Use DC coupling and a range that safely covers the measured voltages. Start with **500 µs/div** and an edge trigger on activity, with roughly 10–20% pre-trigger. Ten divisions give a 5 ms window, enough for a triggered frame. At 4,000 points this is 16 samples per bit at 50 kbit/s. Confirm the per-channel sample count and rate. A randomly timed 5 ms record can miss a 50 ms message.
4. Save the two voltage TXT channels, plus the timebase, probe settings and bench connections. A single channel can also be checked. Two separate power cycles cannot be subtracted. One trace can test the bit timing. To measure a period, use a longer timestamped capture that still resolves the bits or a compatible listen-only logger.

## Check saved files

Extract the ZIP, open a terminal in its folder and use Python 3.10 or later. No Python packages are needed for the scope checker. Replace `py` with `python3` on Linux.

```sh
py scope.py SYNTHETIC_CH1.txt SYNTHETIC_CH2.txt
py scope.py "CH1.txt" "CH2.txt"
py scope.py "CH1.txt"
```

The example is synthetic. It should report **0.800 ms, 50,000 bit/s, 0x0DD, DLC 7, ACK + EOF, 90 °C and 2,976 RPM**. A true value of 3,000 RPM would produce the same bin. Raw coolant zero can be a substitute. The RPM field can retain an earlier value.

The [checker](scope.py) reads the Hantek `#CHANNEL:CH1`, `#CLOCK=500uS`, `#SIZE=4000`, `#UNITS:V` format with one voltage per line. It uses ten divisions when the sample rate is absent. Use `--sample-rate 800000` only if 800,000 Sa/s per channel was recorded. Use `--threshold` in volts to override the midpoint on CH1 or CH1 minus CH2. Apply the same probe scaling on both channels.

It tries both polarities at 50 and 100 kbit/s, skipping rates below six samples per bit. It checks stuffing, standard data frame format and CRC-15/CAN. **NO ACK** only describes the sampled ACK slot after a matching CRC. An acknowledged result also requires the ACK delimiter and seven end-of-frame bits. Unknown messages contribute counts by rate and polarity only. A matching ID with a different DLC has no field interpretation. Exit codes are 0 for at least one matching ID and length, 1 for no match and 2 for input errors.

The checker is designed for clean short traces. It can miss noisy, truncated or poorly sampled frames. It does not interpret extended IDs, remote frames, CAN FD or error frames. Confirm repeatability before relying on any result. Keep vehicle captures private.

## Choosing the interface

The **ESP32-C3** already has a [Classical CAN controller called TWAI](https://docs.espressif.com/projects/esp-idf/en/v5.4.3/esp32c3/api-reference/peripherals/twai.html). It needs a compatible external transceiver and 3.3 V logic. Never connect either bus line directly to GPIO. Start with listen-only mode on a working network. For physical silence, use a transceiver with a suitable receive-only mode or a proven passive interface. Keep the driver disabled through reset.

| Observed on an awake, healthy pair | Physical layer to check |
|---|---|
| Both wires near 2.5 V when recessive, one rises and the other falls when dominant | Conventional high-speed CAN, ISO 11898-2. See [TI Figure 7](https://www.ti.com/lit/an/sloa101b/sloa101b.pdf#page=7). [TJA1051T/3](https://www.nxp.com/docs/en/data-sheet/TJA1051.pdf) is a 5 V transceiver with a separate logic supply. |
| CANH near 0 V and CANL near 5 V when recessive, CANH rises and CANL falls when dominant | Low-speed fault-tolerant CAN, ISO 11898-3. See [TJA1054 electrical characteristics](https://www.nxp.com/docs/en/data-sheet/TJA1054.pdf#page=12). Check logic levels, bias and termination specifically for this type. |

These are examples, not a component identification. A rate of 50 kbit/s is possible on both. Sleep, faults and missing bias can alter these voltages. Do not buy a generic high-speed module or add 120 Ω solely on the basis of the bit rate.

For comparison, record normal K-Line RPM and coolant alongside several CAN samples. Watch whether `0x0DD` follows a real temperature or RPM change. Use known-good sensor values. The same zero repeated with the engine stopped is weak evidence. Verify road speed and fuel level with the original sender network present. A full replacement for another module would also need its separate behavior, scheduling, validity and timeout rules.

## Reproduce the tests

Run `py test_scope.py -v` in the extracted folder. The four original K-Line negative controls run only in a repository checkout. The distribution includes separate simulated examples and paired bench voltages. See the [firmware notes](Evidence.md) for the DBC and timing checks.
