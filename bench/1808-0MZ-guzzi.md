# Guzzi tools on the Punto 59F.M3 HW303

**The Fiat 1808-0MZ answered both diagnostic programs. All four flash Reader runs reached the program's “Login Ok” message. No submitted file contains a flash or EEPROM backup.** The data establishes more than a working serial port, but does not establish a working memory transfer.

> [!WARNING]
> Both Writer logs name a Ducati ST4s IAW59M BIN while identifying a Fiat 59F. Keep Writer closed with this image. A selected file and an ECU identification are the only relevant stages recorded for Writer. There is no logged erase, programming or verification. Selecting the 5AM PF1C diagnostic profile does not make motorcycle firmware or actuator commands compatible with the Fiat.

The operator used the same project ECU identified as Fiat **55181132**, **IAW59FHW303**, **18080MZ**, **59FM3**. The earlier [Lab 0.4 test](1808-0MZ-lab04.md) provides the independent ID and eight-code comparison. The present analysis used the supplied logs, reports and CSV files offline. No programs from the archives were run.

## Where the memory tools got to

| Utility | Logs | Last recorded stage | What remains unknown |
|---|---:|---|---|
| IAW5xReader 0.28 | 4 | All four show the Fiat ID, “Diagnostic 2 started”, “Baudrate switched”, then “Login Ok” | No block address, byte count, data, completion or specific failure follows. A program status line cannot establish which memory is accessible. |
| IAW5AMEEPROMTool 0.04 | 4 | All four end at the date field of the correct Fiat ID | No EEPROM transfer or dump appears. |
| IAW5xWriter 0.24 | 2 | Both record the selected motorcycle file and end at the Fiat ID date | No later activity is documented. These logs alone cannot prove the ECU is unchanged. |

All ten logs contain “Init Ok” and the correct identification fields. Both fast and slow initialization reached identification in the Reader and Writer logs. Two logs have an additional fast initialization entry before success, one each for Reader and the EEPROM tool. The memory ZIP contains ten text logs and three executables. Neither archive contains an output image. These utility logs report milestones, unlike the byte-by-byte diagnostic traces. **There is no recorded negative ECU response explaining the end of a memory attempt.** A missing log entry cannot distinguish a program-side stop, an operator cancellation, a later protocol error or unlogged activity.

The three Windows executables match the earlier examined builds byte for byte. Prior host checks found explicit 59M, 5AM and 5SM family comparisons without a 59F match. The Writer also excluded the 311,296-byte 1812 installer reference and the EEPROM tool's local save path used 2,048 bytes. These are reasons to suspect a profile or format mismatch. They do not prove why the runs ended, establish either 1808 memory size or justify substituting a different image. See [memory evidence](../docs/memory.md). No cable setting change, opening the ECU or drilling follows from these results.

## What worked over diagnostics

The IAWDiag 0.52 report names **5AM PF1C**. GuzziDiag 0.61 reports **Norge 850 / IAW 5AM PF1C**. Two archive members in the second program's folder are reports. Its earlier report has no corresponding byte trace. Four CSVs were supplied across both products. Three have only a header and one contains seven measurement rows. The three byte logs contain substantially more evidence.

| Trace | Request/reply pairs | Local measurement requests | Positive | Refused |
|---|---:|---:|---:|---:|
| IAWDiag 0.52 | 435 | 422 | 413 | 9 |
| GuzziDiag 0.61, longer trace | 122 | 89 | 86 | 3 |
| GuzziDiag 0.61, shorter trace | 45 | 38 | 38 | 0 |
| **Total** | **602** | **549** | **537** | **12** |

All 602 pairs passed frame length and additive checksum checks in both directions. Addressed replies reversed the request addresses. The diagnostic logs contain length-only headers for the 549 local measurement exchanges. The apps also used addressed frames, including a reply with an explicit length. There were three additional negative responses to control requests.

* **Identity.** Each diagnostic trace has a successful `1A 80` → `5A 80` exchange. The 61 bytes after the prefix exactly match the ID record returned to Lab by `21 80` → `61 80`. This resolves the earlier uncertainty about the different service numbers on this hardware. It does not imply that either reply is interchangeable inside a given program.
* **Measurement support.** The apps requested 75 distinct service 21 local identifiers. The ECU returned data for 65. It declined `36 62 63 64 65 66 69 6A 6D 7A` (hex) with `7F 21 12`. Two were tried in both programs. The [sanitized table](1808-0MZ-pf1c.csv) gives counts and data lengths without private readings.
* **Transfer from the 1812 reference.** For all 75 queried identifiers, the result agreed with the corresponding bit at file offset `0x48696 + (identifier >> 3)` in the 1812 M3 image, bit `identifier & 7`. All 64 enabled identifiers in the 30–7F range were seen, plus A6. This is strong evidence for shared diagnostic coverage. It does not establish identical firmware, calibration offsets, units or memory layout.

## Which displayed values are useful?

Local identifiers below are hexadecimal. OBD Mode 01 and Fiat service 21 use separate numbering and conversion rules. These observations refer to an engine stopped on the bench. They cannot establish accuracy across the operating range.

| Local identifier | ECU data | What the comparison supports |
|---|---|---|
| 32 | 00 50 | Intake air 40 °C under the reference conversion of 80 − 40. 16 replies. |
| 33 | 00 5A | Coolant 50 °C under the reference conversion of 90 − 40. 88 replies. |
| 34 | 00 01 | Throttle displayed as 0.10°. 86 replies. One static value cannot calibrate the full range. |
| 37 | 00 00 | Polled with injection period selected in IAWDiag. The report shows 0.000 ms. Scaling remains untested. |
| 38 | 00 00 | One positive IAWDiag reply, displayed as Unknown 38. The [1812 rate hypothesis](1808-0MZ-lab04.md#what-the-1812-reference-adds) now has a confirmed 1808 response. Zero at rest cannot prove kg/h or identify MultiECUScan's actual request. |
| 3A | 04 F6, 04 C4 | 1270 and 1220 agree with the respective calculated idle targets. They differ from actual engine speed, which was zero. |
| 3C | 00 85, 00 86 | 133 and 134 track the displayed 13.30 and 13.40 V. |
| 60, 67 | 02 58, 04 0C | 600 and 1036 match two earlier pressure fields numerically. They are separate from the OBD MAP result. Their exact meanings require a controlled comparison. |

The earlier Lab Mode 01 run received conditions-not-correct responses for throttle and both temperatures. The manufacturer-specific replies above explain how another application can display numbers. All three corresponding circuit faults appeared in the diagnostic captures. The numbers can be substituted, limited or stale. They do not show that the sensors were working.

**The motorcycle interpretation has real errors.** For example, raw `9C 40` on 47 and 48 is 40000 unsigned. Reading it as signed and dividing by ten gives the reported −2553.60%. That is not a credible fuel correction. Some “Unknown” entries with displayed 18 or 4608 correspond to negative replies containing `12` hex. Those numbers equal `0x12` and `0x1200`. Treat them as missing. Motorcycle status fields such as side stand, clutch, kill switch and “Start possible” cannot establish the Fiat's operating or authorization state.

## Faults and controls

IAWDiag and the longer GuzziDiag session initially returned the **same eight codes and status bytes** as Lab. The longer GuzziDiag log then records an acknowledged fault clear, a zero-count response, and P0120 alone on the next query. This is a new observation, separate from the earlier AlfaOBD clear. The same GuzziDiag session has four service 30 control requests. One received a positive response and three were declined. The log does not identify a physical effect. Avoid resets and actuator tests with the substitute profile.

The final GuzziDiag fault response announced three records and contained **P0120, P0110 and P0115** followed by the extra bytes `13 00 E0`. These resemble P1300 with status E0, outside the count. The independent report lists only the first three. Code at `0x1CC60–0x1CCA8` of the 1812 reference has a path that appends the same bytes. This gives a physical example of the exceptional format mentioned in the [0.4 manual](../lab/0.4/README.md).

Replaying the four distinct payloads through the unchanged 0.4 parser accepted the eight-, zero- and one-record replies and rejected the last one with a length/count error. That error can occur on a checksum-valid message. Keep the saved scan JSON if it happens. A future decoder should show the three counted records, flag the exact trailer separately and continue rejecting other unexplained lengths. The trailer alone does not establish an active fourth fault.

## Next evidence

For the memory investigation, the most useful missing evidence is the final Reader dialog and any output filename and size already present in the chosen save folder. A file being absent from these ZIPs does not prove it was absent on the PC. There is no need to run Writer for this check.

For diagnostic development, the most useful comparison is a powered-down reconnection of verified sensors, followed by separate read-only captures with each application on the same setup. Preserve faults before clearing anything. Compare a moving throttle and temperatures near ambient. To test the kg/h interpretation, collect a MultiECUScan communication trace for that field and multiple nonzero steady-state observations when available.

The [offline checker](../tools/check_guzzi_bench.py) and [verification guide](../docs/verification.md) describe reproducibility. Only the derived results and request counts are published. Raw logs, paths, unneeded device-specific values, session data, application settings and third-party binaries remain excluded.
