# 59F Lab 0.11 · Diagnostics for the 1808 spare

> **Experimental, AI-assisted bench software.** Physical testing of this release is outstanding. An output command can drive the wrong pin or continue after a communication failure. A reset can permanently erase learned data. The operator is responsible for safe testing and any loss or damage.

## First live capture

1. Close other diagnostic software. Use the existing FT232RL KKL, 10,400 baud, and one isolated Fiat 55181132, IAW 59F.M3 HW303, software `18080MZ`. Leave engine and vehicle loads disconnected. Select the KKL port and confirm the wiring.
2. In **Live data**, select **Fiat → A6 · Status & speed**, **Fast** and **30 sweeps**. Leave **Grouped reads** checked. A6 has the strongest evidence. Select a tile for its plot and measured average refresh rate. Save the CSV and private JSON before the next capture.
3. For RPM, pressure, intake and coolant temperature, throttle, spark, target idle, idle control and battery voltage, choose **A2 · Idle & sensors**. For a single signal, expand **Choose signals**, clear the selection and pick one. Fewer requests improve the rate. A new run replaces the previous data.
4. A refused group stops the run. Turn off **Grouped reads** for individual requests. A refusal of an individual field with code 12 or 22 skips that field for the rest of the run. A bad checksum, unexpected length or timeout stops capture. No missing value is replaced by a zero.

Standard mode spaces sweep starts by at least one second. Fast mode removes that delay. Both retain a 60 ms pause between exchanges. The time limit is ten minutes, with a maximum of 16,000 requested values per run. Long sets may time out before the selected sweep count. Stop early to keep completed samples. **CAN + OBD** also offers fast RPM alone or fast RPM, coolant and speed, alongside its older presets.

The trend reports (samples − 1) divided by elapsed time for one field. CSV data include UTC time, monotonic microseconds, mode, request, field ID, value, units, interpretation and raw field bytes. Fields in the same reply share a receipt timestamp. The ECU may have updated them at different instants. PC receipt time includes serial buffering. Readings with substituted or disconnected inputs can be constant. Trace JSON includes ECU identification. Keep all logs private, especially distance readings.

## What the screenshots show

The six video stills include an ID page showing Fiat 55193434, **IAW5AFHW607**, ISO `0D 07 BC 83 A8`. The shared scanner profile covers multiple Marelli families. The project spare identifies as **IAW59FHW303**, ISO `0D 07 8F 19 91`. The video also shows duplicate fields and unavailable labels. The three other screenshots list 17 output tests and two learning resets. No screenshot establishes the actual ECU request, unit scaling or electrical output.

The spare previously answered **64 individual service 21 measurement IDs** plus group A6. All 64 can be selected in this release. Several pack statuses or contain values that have no established physical scale. The table below separates the evidence from the display hypotheses. File offsets are hexadecimal in the 320 KiB FGTech spare export. The 304 KiB reference uses different offsets.

| Fiat ID | Interpretation | Evidence and limits |
|---|---|---|
| 30, 53 | Engine rpm and road speed in km/h | 21634 and 21C32 load DC6E and DC74. The OBD encoders use the same words at 22678 and 2269A. |
| 31, 60, 67 | Intake, atmospheric and calculated pressure candidates | DBB2, DBB0 and DBBC. Provisional mbar. Local 31 and OBD MAP use different variables. Compare to a reference gauge. |
| 32, 33 | Intake air and coolant °C | DBA2 and DBA8 are shared with OBD. Subtract 40. The spare returned 40 and 50 °C even with circuit faults. |
| 34, 3A–3C | Throttle angle, desired idle, stepper candidate, battery | Throttle ×0.1° has one stationary match. Idle 1270 and 1220 rpm and 13.3 and 13.4 V matched earlier displays. Stepper scale unconfirmed. |
| 35, 37, 38, 39 | Spark paths, air rate and injection candidate | 35 and 37 dereference D1F6 and D202 through the pointer table at 4EA86. D202 is copied from the indexed spark array D21C at 1C95C. The motorcycle profile's injection label for 37 conflicts with this. 39 returns D316, written from the saturated duration result at 1F63E–1F658. The time base remains unverified. 38 reads DBDE. Neither a kg/h conversion nor the calibration load scale is established. |
| 3D–44 | Four advance correction and four knock candidates | The correction array starts at DE08, used at 1C7DE. A second set starts at DE44. Channel order and scaling require physical checks. |
| 45, 46 | Front and rear narrowband signals in mV | DBE2 and DBE4 also feed OBD 14/15. At 236DE the firmware divides by five before encoding 5 mV steps. No wideband AFR measurement follows from these fields. |
| 47, 48 | OBD-equivalent integrator offset | D96C and D9C0 feed OBD associated trims at 22756 and 22794. Both use 30000 and 50000 as endpoints. The continuous equivalent is (unsigned value − 40000) / 100 percent, before byte rounding or saturation. This differs from a displayed lambda ratio. |
| 49–52, 54–5C | Status, monitor, purge, coil and latch candidates | State bits remain raw. Charge fields can be forced to zero outside the running state. The 32000 latch value matches the video numerically. Its unit is provisional. 57 returned 02 on the stationary spare. |
| 5D–5F, 61, 68, 6B–70, 74–79 | Additional values and statuses | Only the responding IDs are offered. 70 returns the fan state byte D300. Raw or provisional labels avoid guessing state enumerations. |
| 71–73 | ECU distance, counter, distance at programming candidate | 71 is a three-byte big-endian value matching the earlier scanner odometer. 72 matched a count of one. 73 was zero and its scale is open. |

The OBD tab within Live data offers the earlier 13 signals plus MIL and code count, oxygen sensor positions, OBD standard and distance with the MIL on. The first three extra PIDs appear in the spare's first mask. A second mask must advertise PID 21 before Lab requests it. This **Mode 01 PID 21** is separate from **Fiat service 21**. Sensor validity checks can produce a refusal on one profile alongside a fallback value on the other.

## Grouped reads and rate estimates

The descriptor list at 0473A points to 4EB36–4EB76. The firmware checks individual members against the bit mask at 4C676 before appending them. This omits 36 in A0 and 62/63 in A6. The individual response widths and big-endian order come from captured measurements. Lab validates the full group width and emits only chosen fields, once per sweep.

| Group | Included local IDs in wire order | Bytes |
|---|---|---:|
| A0 | 30 31 32 33 34 35 37 39 38 | 18 |
| A1 | 30 31 32 33 34 35 39 49 4A 3C | 18 |
| A2 | 30 31 32 33 34 35 3A 3B 3C | 18 |
| A3 | 30 31 35 3D 3E 3F 40 41 42 43 44 | 22 |
| A4 | 30 31 33 49 4A 47 48 | 12 |
| A5 | 4D 4E 50 51 | 4 |
| A6 | 30 53 57 58 59 5A 5B 5C | 11 |
| A7 | 76 77 78 79 | 4 |

In the earlier Lab records trace, the eight separate A6 measurements took **1,041 ms** including eight 60 ms gaps. The single A6 exchange took **104 ms**, or **164 ms** including one gap. That implies about **0.96 versus 6.1 Hz per field** for repeated reads under similar conditions. Only one A6 request was timed in that session. Real sustained speed and the other seven groups are unverified. Synthetic timing is unsuitable for estimating real speed.

## Fault clearing, outputs and adjustments

Use **only the isolated spare**, ignition on, engine stopped, on fused current-limited power. Do not connect a running vehicle. Disconnect injectors, ignition coils, fuel supply, fan motors, compressor, heaters and other loads. Monitor only with appropriate protected test equipment and dummy loads. Keep a physical power cut-off within reach. Do not rely on software to stop an electrical output.

1. Choose **Fault codes → Clear fault memory**, **Actuators**, or **Adjustments**. Select one operation. **Check ECU first** reads the actual ID, diagnostic session, faults, voltage, state, road speed and RPM. Save the report before making changes.
2. Lab requires the target ID, matching FTDI port, zero RPM, zero speed, state 02 and reported 11.5–14.5 V. These are conservative Lab limits. A disconnected sensor can still report zero. The operator must independently verify isolation.
3. Review the effect, tick the disconnected-load confirmation and type the phrase shown. The confirmation expires after 90 seconds. Lab repeats the check and stops if the ID or code list changed. No imported report can authorize an action.
4. Save the private report. A positive diagnostic reply establishes acceptance only. A timeout can leave the outcome unknown. Avoid repeating a command automatically.

**Clear DTCs** sends one clear-all request and reads faults again. It can remove stored evidence, freeze frames and readiness information. Active faults may return immediately. The earlier GuzziDiag trace on the spare contains `14 FF 00` and `54 FF 00`, a zero-count response and then P0120. The firmware at 20EB8 checks the FF00 group. Code near 20C66 optionally appends P1300 with status E0 outside the record count. Lab accepts this exact extra record and rejects other mismatched lengths.

**Output tests** send a single temporary command, wait about 2.2 seconds after acknowledgement, then request release of that same output. **End test early** requests earlier release. The PC may lose communication or close before release. Cut power immediately if an unexpected output activates, the release fails, or an output remains active. Release acknowledgement cannot verify the pin state. No automatic test sequence is provided.

**Adjustments** can erase learned data. The broad reset calls the phonic-wheel path too. The narrower reset may leave P1300 or a flashing MIL until a proper relearn. Consult the correct Fiat service procedure before either action. Relearning requires a suitable engine setup. The app never starts the engine or performs the relearn.

### Static evidence for service actions

The spare service table at 044E8 points to the control handler at 21126. Its support masks, 21 descriptors at 4EB78 and selector jump table at 04872 identify the following paths. **All output names are firmware-based interpretations. None has been confirmed at the pins.** The diagnostic fault table at 4EC4A and driver status table at 4EAE2 help identify paired outputs. The scanner's display order differs from firmware order.

| Output | Local control ID | Firmware path and basis |
|---|---|---|
| A/C relay | 01 | 2382C, output bit 9 on port word 0D. The status path at 1B0D4 leads to P1531. |
| Coils 1–2 | 02, 03 | 2384A, 238A0. Two timed channels use the coil path at 2FD40. |
| Idle stepper | 04 | 238F6. Alternating D3A2 request with additional engine-state checks. A bare ECU can refuse or leave it inactive. |
| Pump relay | 05 | 23982, bit 5 of EA. Driver status D195 maps to P0230. |
| Tachometer | 06 | 239A0. Overrides DB6E, normally derived from RPM at 3197A. Output may use the network. |
| Injectors 1–4 | 08–0B | 239FC, 23A5C, 23ABA, 23B1A. Four indexed fuel channels. Physical cylinder order unverified. |
| Fan low and high | 0C, 0D | 23B7A, 23B98. Port bits 6 and 7, D19A and D196, P0480 and P0481. |
| Front and rear heaters | 0E, 0F | 23BB6, 23C16. Two PWM paths at 24F58 and driver faults P0135 and P0141. |
| Purge valve | 10 | 23C76. Output 36 hex also appears in the P0443 path at 1B0B6. |
| MIL | 11 | 23D14. D193 and bit 7 of 0D link to P0650. |
| Coolant light | 14 | 23D44. Overrides DB68, a status bit assembled at 31950. Lamp identity inferred. |

The learning IDs 7D and 7E have separate control descriptors. 7D goes through 23802 and 3FE10 to 26524, which handles the E5F6 block associated with P1300. 7E goes through the pointer at 4EA98 to 187A0, which calls 26524 and other routines. The earlier log confirms a positive 7E response. The full list of affected values, persistence and physical effects remain unverified. No action targets flash programming or raw EEPROM.

### Verification

The source includes scripted serial tests for all profiles, gates and commands. The repository adds a Chromium test using Linux pseudo-terminals and a firmware checker. The programme has been cross-compiled for Windows. These checks do not substitute for testing on the physical ECU.
