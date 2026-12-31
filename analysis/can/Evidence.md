# What the flash reveals about CAN

[The full transmit study](Transmit.md) checks all 15 hardware slots, the three active TX records, seven RX records and the scheduler against both 1808 CSVs. The [offline viewer](Explorer.html) compares recorded attempts with free and busy transmit objects.

**Bench update.** [The Hantek measurements](../../bench/can/README.md) support 50 kbit/s and a seven-byte 0x0DD attempt on the project bench. B20 rises and B29 falls on a dominant bit. The ACK slot stays recessive. Signal scaling, a specific transceiver part, normal scheduling and traffic from other modules still require independent confirmation. The results below describe the 1812 file. The project still needs independent [flash and EEPROM backups](../../docs/memory.md).

The [M3 HW303 1812-0MZ reference](../../firmware/59F/304KiB/IAW59F_M3_HW303_1812-0MZ_71736339.bin) is the 311,296-byte installer image, SHA-256 `7b8161b0187d2e5478d73c1e828f3677dce9b3cd03c3bd4e0851fe7d98b1f983`. Its modification history is unknown. All program and table positions here are hexadecimal file offsets in that representation. RAM and peripheral registers use CPU addresses. Payload byte indexes start at zero.

## Rate estimate

1. Startup at `1419E` calls `2B04C`. The call at `2B05C` enters `36972`. The routine writes `41` to `EF00`, computes a bit timing word, stores it at `EF04` at `36A3A–36A3E`, and later writes `0A` to `EF00`. These match CAN initialization, bit timing and operation in the C167-compatible register map.
2. The loop at `36992–36A30` tries BRP codes 0–63. It requires 25,000 to be divisible by 100 × (BRP + 1). It divides 250 by BRP + 1 for the number of time quanta, flooring the target sample position at 700 per thousand. It checks segment bounds and keeps a smaller sample-position error. The two successive improvements are `7F49` then **`2558`**. This last value is the result of a calculation.
3. Decoding `2558` gives a prescaler divisor of 25, synchronization jump width of 2, segment 1 of 6, segment 2 of 3 and one synchronization quantum. The sample point is 7/10. Neither control write sets CPS bit 4. With a 25 MHz clock and the documented 2:1 input prescaler, the prediction is **25,000,000 / (2 × 25 × 10) = 50,000 bit/s**, or **20 µs per bit**. A full 25 MHz input without that prescaler would give 100,000 bit/s. That is a comparison case for checking the assumptions.
4. An independent serial calculation at `3B152–3B166` loads `0x000BEBC2` (781,250), divides by the configured rate and subtracts one before writing `S0BG`. The asynchronous divide-by-32 formula with S0BRS clear implies 25 MHz. The timer estimate below is also consistent with this clock.

The reference for CAN control is the [C167CR manual, chapter 18](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf#page=357), in particular the [timing registers](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf#page=361) and [arbitration and message configuration](https://www.keil.com/dd/docs/datashts/infineon/c167cr_um.pdf#page=371). The [ST10F269 datasheet, section 15](https://www.st.com/resource/en/datasheet/st10f269.pdf#page=97) describes the ST10F167-style CAN block at EF00. See also [the serial formula](https://www.st.com/resource/en/datasheet/st10f269.pdf#page=92) and [GPT1 prescalers](https://www.st.com/resource/en/datasheet/st10f269.pdf#page=51). This is compatible-family evidence. Exact silicon and clock selection in the sealed 1808 ECU have not been independently established.

## Standard identifiers and direction

The two index loops at `2B0DC` and `2B12A` call the same hardware object setup at `36B48`. Each [ten-byte entry](../binary/Viewer.html#4B116) contains two slot numbers, a little-endian 32-bit identifier, direction, extended flag, length and a trailing byte. On the standard path, `36BAA` shifts the ID left by five and rearranges the bytes for the upper arbitration register. The low configuration byte at `EFn6` is assembled as `(DLC << 4) | (DIR << 3) | (XTD << 2)`. All ten populated entries have XTD clear.

| Slot | Record | Index | ID | DIR | DLC | Configuration byte |
|---:|---|---|---|---:|---:|---|
| 1 | [4ADC4](../binary/Viewer.html#4ADC4) | 4B116 | 0x0C7 | 1 | 7 | 0x78 |
| 2 | [4ADFE](../binary/Viewer.html#4ADFE) | 4B120 | 0x0DD | 1 | 7 | 0x78 |
| 3 | [4AE38](../binary/Viewer.html#4AE38) | 4B12A | 0x701 | 1 | 2 | 0x28 |
| 6 | [4AEE6](../binary/Viewer.html#4AEE6) | 4B148 | 0x0C6 | 0 | 7 | 0x70 |
| 7 | [4AF1E](../binary/Viewer.html#4AF1E) | 4B152 | 0x0CF | 0 | 6 | 0x60 |
| 8 | [4AF56](../binary/Viewer.html#4AF56) | 4B15C | 0x0E5 | 0 | 4 | 0x40 |
| 9 | [4AF8E](../binary/Viewer.html#4AF8E) | 4B166 | 0x0F0 | 0 | 8 | 0x80 |
| 10 | [4AFC6](../binary/Viewer.html#4AFC6) | 4B170 | 0x0F2 | 0 | 1 | 0x10 |
| 11 | [4AFFE](../binary/Viewer.html#4AFFE) | 4B17A | 0x0F3 | 0 | 0 | 0x00 |
| 12 | [4B036](../binary/Viewer.html#4B036) | 4B184 | 0x700 | 0 | 4 | 0x40 |

This study covers selected telemetry. Several other objects are outside the DBC. Presence in the index alone does not establish that a node sends a frame regularly. The application also tests configuration and operating state. For instance `4A799` is 1 in M2 and M3 and 0 in M5 and M7, despite matching records.

## Engine output 0x0DD

The transmit path at `2B206–2B2B0` calls a record-specific function, walks RAM pointer and width pairs and hands a buffer to `36AE4`. Its loop copies the data to the CAN object from `EFn7`. The [second record](../binary/Viewer.html#4AE0A) selects `2B59C`. The DB68 word occupies **two** bytes, so the final byte belongs at index 6.

| Byte | RAM | Code and meaning |
|---|---|---|
| 0 | DB8E | At `2B59C–2B5BC` the code tests DD78 for zero and clears five other contributions. The result of that test goes to bit 7. |
| 1 | DB8F | `2B5C0–2B5CC` sets DB62 when DBED is nonzero. `2B612–2B626` shifts it into bit 2. That bit cannot identify the exact state. |
| 2 | DB65 | At `2B62A–2B63C`, DBED state 4 forces zero. Otherwise the low byte of DBA4 is copied. PID 05 uses DBA4 at `1E5FC`. A decoded −40 °C is ambiguous. |
| 3 | DB66 | Cleared at `2B640`. No physical meaning assigned. |
| 4–5 | DB68 | [Pulse-derived index](Transmit.md#what-the-payloads-mean) returned by `1BB66`, copied high byte first. Units unverified. |
| 6 | DB6A | `2B64C–2B65C` skips this update when D3A2 equals 6. Otherwise it shifts DC6A right by five and copies the low byte. PID 0C takes DC6A at `1E678`. 3,000 RPM becomes 93, showing the bin 2,976–3,007 RPM. The byte wraps above 8,191 RPM. |

The [diagnostic conversions](../../calibration/HW303_1812/Evidence/Diagnostic_units.csv) independently supply the temperature offset and engine-speed units. The DBC holds unconditional linear conversions. It cannot determine whether a sensor reading is substituted or the last RPM field has been retained.

**Period estimate.** At `3B440` the code sets up timer T4 using `E795` and T4CON zero before starting the timer. Vector `00090` reaches `3BF26`. The service at `3BF96` adds `E795` to T4, equivalent to 6,251 timer counts per interrupt. At 25 MHz divided by eight that is about 2 ms. `2BC2E` adds two to D00C:D00E and `2BCAC` checks `4A799` before calling `2B2CC`. The scheduler compares elapsed counts with a deadline. After success it adds the record interval to the current count at `2B358–2B370`. The interval at `4AE06` is 49, so the first eligible check is normally 25 ticks later, about **50 ms**. This excludes startup, other gates, busy objects, error recovery and arbitration delays. A period is deliberately absent from the DBC until measured.

**Cross-check on HW023 3804-ML4.** In the [Motorola file](../../firmware/Earlier_uploads/IAW59F_M3_HW023_3804-ML4_46820323.bin) the records are big-endian with 80-byte spacing and eight transmit positions. ID 0x0DD appears at `3C1E2` with length 7 and function `11EBA`. A5 is set to `40022` at `04064`. At `11F5A` state 4 clears A5+5106, otherwise the low byte at A5+5145 is copied there. At `11F7A` state 6 skips the RPM update, otherwise the word at A5+521A is shifted right five and its low byte goes to A5+510A. The resulting addresses 45128 and 4512C match the record's third and seventh bytes. This independent implementation supports the interpretation. Identical behavior on 1808 is still an open question.

## Two received messages

The [receive study](../binary/Review.md#road-speed-and-fuel-level) describes byte order, calculations and thresholds.

* **0x0E5.** `2B734–2B744` copies the top bit of DB94 to DB7E. At `30ED4` this can lead to a conditional fault path. The fourth byte goes to DB7F. When the branch permits it, `30E78–30EA2` subtracts the earlier byte in DD26, adds 256 on wrap and accumulates the difference. Distance per count remains unverified. A synthetic `01 F7` in the first two bytes gives 50.3 km/h before integer truncation to 50.
* **0x0F0.** The fifth byte's low bit goes to DB81. The sixth goes to DB82. On the selected M3 path, when the update is allowed, 0–16 clears DD7E, 17–20 retains it and 21–255 sets it. These thresholds do not establish tank percentages.

## Offline validation

From the [repository](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research) root, run the standard-library checks. For the last line, install `cantools` in a separate Python environment. Version 41.4.3 was used for this study.

```sh
python3 -B analysis/can/check.py
python3 -B analysis/can/check_tx.py
python3 -B analysis/can/explorer.py --check
python3 -B analysis/can/test_scope.py -v
python3 -B tools/pack_can.py --check
python3 -B analysis/can/check.py --cantools
```

The [reference check](check.py) binds offsets to SHA-256-identified files and translates the timing loop. The independent DBC test covers 65,536 road-speed words, 256 examples each for engine status, node status and level plus the logged `00 56` payload. The [scheduler check](check_tx.py) compares a separate busy-buffer model with saved recordings. The [scope tests](test_scope.py) use fixed bit streams, altered bits, different voltage models and the [four K-Line negative controls](../../bench/1808-0MZ-lab081.md). See [TI on CAN acknowledgements](https://www.ti.com/lit/an/sloa101b/sloa101b.pdf#page=3) and [the Hantek timebase study](../../bench/1808-0MZ-lab081.md#timebase-and-checks). These checks run offline.
