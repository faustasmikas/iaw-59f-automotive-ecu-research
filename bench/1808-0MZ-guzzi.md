# Guzzi tools on the Punto 59F.M3 HW303

**The Fiat 1808-0MZ answered both diagnostic programs. All four flash Reader runs reached the program's “Login Ok” message. No submitted file contains a flash or EEPROM backup.** A [follow-up on the Windows Reader](#why-reader-028-deleted-the-bin) reproduced the reported error. The program had no matching flash reader for IAW59F.

> [!WARNING]
> Both Writer logs name a Ducati ST4s IAW59M BIN while identifying a Fiat 59F. Keep Writer closed with this image. A selected file and an ECU identification are the only relevant stages recorded for Writer. There is no logged erase, programming or verification. Selecting the 5AM PF1C diagnostic profile does not make motorcycle firmware or actuator commands compatible with the Fiat.

The operator used the same project ECU identified as Fiat **55181132**, **IAW59FHW303**, **18080MZ**, **59FM3**. The earlier [Lab 0.4 test](1808-0MZ-lab04.md) provides the independent ID and eight-code comparison. The analysis used the supplied logs, reports, CSV files and Reader error screenshot. No application from the archives was launched. Isolated PC-side decisions were tested offline as described below.

## Where the memory tools got to

| Utility | Logs | Last recorded stage | What remains unknown |
|---|---:|---|---|
| IAW5xReader 0.28 | 4 | All four show the Fiat ID, “Diagnostic 2 started”, “Baudrate switched”, then “Login Ok” | The program log stops there. The dialog and local checks below explain the missing BIN. ECU memory read support remains untested. |
| IAW5AMEEPROMTool 0.04 | 4 | All four end at the date field of the correct Fiat ID | No EEPROM transfer or dump appears. |
| IAW5xWriter 0.24 | 2 | Both record the selected motorcycle file and end at the Fiat ID date | No later activity is documented. These logs alone cannot prove the ECU is unchanged. |

All ten logs contain “Init Ok” and the correct identification fields. Both fast and slow initialization reached identification in the Reader and Writer logs. Two logs have an additional fast initialization entry before success, one each for Reader and the EEPROM tool. The memory ZIP contains ten text logs and three executables. Neither archive contains an output image. These utility logs report milestones, unlike the byte-by-byte diagnostic traces. **There is no recorded negative ECU response explaining the end of a memory attempt.** The logs alone cannot distinguish software behavior from a later communication failure.

The three Windows executables match the earlier examined builds byte for byte. Writer excluded the 311,296-byte 1812 installer reference and the EEPROM tool's local save path used 2,048 bytes. These observations establish neither 1808 memory size. The Reader finding below does not establish why the EEPROM tool stopped. See [memory evidence](../docs/memory.md).

## Why Reader 0.28 deleted the BIN

**The Windows Reader has no matching flash routine for the reported hardware family.** The operator saw a BIN listed as 0 KB, the dialog “Download was not successfull” (spelling as displayed), removal of the file and application exit. The screenshot confirms the dialog and disconnected status. The file lifecycle comes from the operator's observation. All four Reader logs, three using fast initialization and one using slow initialization, report the correct hardware and end at “Login Ok”. None contains a family-detected message.

The supplied Windows x86 IAW5xReader 0.28 executable has SHA-256 `c46a632275fdee821abf38465546241d96f37d04544297070a070bbe7bc796d9`. Its file handling and profile selection explain the observations together.

1. Reader creates or truncates the selected output before the ECU session. Failure to create it has a separate message. **Choose a fresh filename for any read attempt.** Pointing this build at an existing backup risks losing it even if the operation fails.
2. Reader compares the first six hardware characters with three motorcycle families. A fresh process starts with no family selected. `IAW59FHW303` leaves that selection unset.
3. The application can still report “Login Ok”. At the subsequent selection step there is no download routine to call for the unset family. The local success flag stays false. The program skips the image save, displays the reported error, then closes the file and requests deletion. The application can exit normally once its worker finishes.
4. An empty file alone does not establish what crossed the cable. This build saves the image after a successful operation. The family check is the evidence for why it skipped the download in this case.

### Offline cross-check

An isolated x86 replay used the six-character prefix from the verified Lab ID record and fresh program state for each case. The test exercised the original PC-side comparison, routine selection and failure branches in separate sections. It supplied a completed worker state for the exit check. String storage, logging and operating-system calls were simulated. Tests stopped before any family-specific download or file deletion. No connection to the ECU, programming operation or actual disk deletion took place.

| Test input | Result |
|---|---|
| Project ID, IAW59FHW303 | No family selected. Matched the exact dialog string, file close and delete decisions, and the normal exit path. |
| Unrecognized control prefix | Same failure path as the Fiat. |
| IAW59M, IAW5AM and IAW5SM controls | Each selected a family-specific routine. No transfer or compatibility was tested. |

The dialog is generic. An attempted transfer that failed could also cause it. The exact build, hardware ID, absent detection markers and isolated tests together point to the missing Reader profile. This is a PC-side explanation, with no live execution trace of the Windows process. It leaves the Fiat's memory protocol and coverage open. Repeating initialization, modifying the cable, selecting a motorcycle file or drilling the ECU would not add the missing application support.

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

## Group A6

The [1812 diagnostic group review](../analysis/binary/Review.md#diagnostic-groups) identified ten member IDs at 4AB8B. Eight have set bits in the M3 mask. Their individual data fields total eleven bytes. In the 1808 stationary IAWDiag trace, concatenating the eight fields in that order matched all 71 group A6 replies. A separate 59F Lab records run gave the same result with its own individual readings. The two GuzziDiag traces supplied 15 more A6 replies of the correct length without all eight individual fields. These checks do not establish signal units or ordering under changing inputs.

## Which displayed values are useful?

Local identifiers below are hexadecimal. OBD Mode 01 and Fiat service 21 use separate numbering and conversion rules. These observations refer to an engine stopped on the bench. They cannot establish accuracy across the operating range.

| Local identifier | ECU data | What the comparison supports |
|---|---|---|
| 32 | 00 50 | Intake air 40 °C under the reference conversion of 80 − 40. 16 replies. |
| 33 | 00 5A | Coolant 50 °C under the reference conversion of 90 − 40. 88 replies. |
| 34 | 00 01 | Throttle displayed as 0.10°. 86 replies. One static value cannot calibrate the full range. |
| 37 | 00 00 | The motorcycle profile showed 0.000 ms with injection selected. The [1808 Fiat firmware](../lab/0.11/Diagnostics.md) links 37 to spark and 39 to a possible injection time. A zero reading cannot distinguish them. |
| 38 | 00 00 | One positive IAWDiag reply, displayed as Unknown 38. The [1812 rate hypothesis](1808-0MZ-lab04.md#what-the-1812-reference-adds) now has a confirmed 1808 response. Zero at rest cannot prove kg/h or identify MultiECUScan's actual request. |
| 3A | 04 F6, 04 C4 | 1270 and 1220 agree with the respective calculated idle targets. They differ from actual engine speed, which was zero. |
| 3C | 00 85, 00 86 | 133 and 134 track the displayed 13.30 and 13.40 V. |
| 60, 67 | 02 58, 04 0C | 600 and 1036 match two earlier pressure fields numerically. They are separate from the OBD MAP result. Their exact meanings require a controlled comparison. |

The earlier Lab Mode 01 run received conditions-not-correct responses for throttle and both temperatures. The manufacturer-specific replies above explain how another application can display numbers. All three corresponding circuit faults appeared in the diagnostic captures. The numbers can be substituted, limited or stale. They do not show that the sensors were working.

**The motorcycle interpretation has real errors.** For example, raw `9C 40` on 47 and 48 is 40000 unsigned. Reading it as signed and dividing by ten gives the reported −2553.60%. That is not a credible fuel correction. Some “Unknown” entries with displayed 18 or 4608 correspond to negative replies containing `12` hex. Those numbers equal `0x12` and `0x1200`. Treat them as missing. Motorcycle status fields such as side stand, clutch, kill switch and “Start possible” cannot establish the Fiat's operating or authorization state.

## Faults and controls

IAWDiag and the longer GuzziDiag session initially returned the **same eight codes and status bytes** as Lab. The longer GuzziDiag log then records an acknowledged fault clear, a zero-count response, and P0120 alone on the next query. This is a new observation, separate from the earlier AlfaOBD clear. The same GuzziDiag session has four service 30 control requests. One received a positive response and three were declined. The log does not identify a physical effect. Avoid resets and actuator tests with the substitute profile.

The final GuzziDiag fault response announced three records and contained **P0120, P0110 and P0115** followed by the extra bytes `13 00 E0`. These resemble P1300 with status E0, outside the count. The independent report lists only the first three. Code at `0x1CC60–0x1CCA8` of the 1812 reference has a path that appends the same bytes. This gives a physical example of the exceptional format mentioned in the [0.4 manual](../lab/0.4/README.md).

Replaying the four distinct payloads through the unchanged 0.4 parser accepted the eight-, zero- and one-record replies and rejected the last one with a length/count error. That error can occur on a checksum-valid message. Keep the saved scan JSON if it happens. [Lab 0.11](../lab/0.11/Diagnostics.md) shows the three counted records, flags this exact trailer separately and rejects other unexplained lengths. The trailer alone does not establish an active fourth fault.

## Next evidence

The reported dialog and file behavior resolve the question about this Reader build. For a real backup, seek evidence from a tool with explicit support for the Fiat 59F.M3 HW303 and documented coverage for each memory. Keep the 1812 reference separate. No further attempt with this motorcycle Writer is needed.

For diagnostic development, the most useful comparison is a powered-down reconnection of verified sensors, followed by separate read-only captures with each application on the same setup. Preserve faults before clearing anything. Compare a moving throttle and temperatures near ambient. To test the kg/h interpretation, collect a MultiECUScan communication trace for that field and multiple nonzero steady-state observations when available.

The [offline checker](../tools/check_guzzi_bench.py) and [verification guide](../docs/verification.md) describe reproducibility. Only the derived results and request counts are published. Raw logs, paths, unneeded device-specific values, session data, application settings and third-party binaries remain excluded.
