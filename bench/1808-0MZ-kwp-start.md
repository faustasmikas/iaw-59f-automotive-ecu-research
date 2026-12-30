# HW303 bench investigation of the apparent power-on response

**No valid StartCommunication reply appeared in the Python transcript.** The new script continued on a single `00` three times. Its ID request received only the KKL echo each time. The observation does not establish a power-on window. Keep the existing harness and supply steady.

The ECU under study is the Fiat IAW 59F.M3 HW303, 1808-0MZ, Fiat 55181132. The two Python versions, console transcript and raw Lab exports were reviewed privately. The scripts were inspected as text. No physical commands were issued during this analysis.

## What actually arrived

The first successful-looking console run used simulated data. The following run failed to import pySerial before any transmission. Excluding both leaves 11 bench starts. The attempt numbers below follow their order in the transcript. No power-switch signal or elapsed time from power-on was recorded.

| Start observation | Old script | New script | Attempt numbers |
|---|---:|---:|---|
| Transmitted bytes repeated exactly, no reply | 1 | 4 | 2, 3, 4, 6, 7 |
| No bytes at all | 1 | 2 | 1, 9, 10 |
| One `00`, no matching echo | 0 | 3 | 5, 8, 11 |
| Valid ECU frame | 0 | 0 | None |

The old version printed only the inner three bytes in the Start TX column. Its code sends the same five-byte frame as the new version. In the new version, an empty after-echo field **with** the warning means silence. The same field **without** the warning means the sent bytes came back. A lone `00` with that warning has no matching echo.

Each of the four full bench runs printed another 14 rows. All 56 were echo only. Across all **67 logged rows**, 61 were echo only, three silent and three lone zeros. The old script also mistook a byte inside its own echoed request for the start of a negative response. Both versions make six extra keepalive calls per full run without logging their results. Those 24 calls are excluded from the counts. The transcript cannot tell us their outcomes.

The [isolated KKL measurements](1808-0MZ-lab081.md) already showed complete echoes with the ECU unplugged. A serial BREAK or a supply transition that pulls the line low could produce a zero. This transcript cannot distinguish the source of the byte. A low pulse does not contain a valid KWP acknowledgement.

## Why the Python requests fail the comparison

| Step | Both probe versions on the wire | Working 59F Lab TX | Working ECU reply after echo |
|---|---|---|---|
| StartCommunication | `83 33 F1 81 28` | `81 10 F1 81 03` | `83 F1 10 C1 EF 8F C3` |
| Read identification | `82 21 80 23` | `82 10 F1 21 80 24` | `BF F1 10 61 80 …` (67 bytes including checksum) |

1. **Address and length.** In this addressed format, the low six bits of the first byte count only the service payload. The Lab requests use target `10` and tester `F1`. The start payload is one byte. The probe counts both addresses in the length, declares three payload bytes and uses target `33`. The ID request omits both address bytes. The addition used to compute each checksum is correct for the bytes the script constructed. Changing only the target will leave both frames malformed.
2. **Response parsing.** In a normal addressed response, byte index 1 is the tester address. The service starts at index 3, or 4 with an explicit length. Look for an exact echo at the start, then check the return addresses, length, checksum and expected service. Never scan an arbitrary buffer for a negative-response marker.
3. **False success.** A Python byte string containing a single zero is nonempty. The newer baseline accepts it, sends the ID request and unconditionally returns success even after an ID timeout. The simulator uses the same erroneous framing routine on both sides. A passing simulation cannot validate the wire format.
4. **Receive timing.** The probe changes the receive deadline to 100 ms after each nonempty read, including the echo. A gap after an echo could end an exchange prematurely. There are no chunk times in the transcript to establish that this happened. The [Lab code](../lab/0.9/source/protocol.go) allows 950 ms for a diagnostic response and checks the frame as data arrives.

## Independent check against saved 59F Lab data

The [Python ID check](../lab/kwp-id/README.md) re-parsed the opening raw TX/RX pairs in four ID exports, three 0.5 header exports and five 0.9 session exports. One ID export is a duplicate. All 11 distinct files gave the same seven-byte start reply and 67-byte ID reply, identifying **55181132 / IAW59FHW303 / 18080MZ / 59FM3 / 0D 07 8F 19 91**. This count refers to files, not independent power cycles. The 61 bytes of identification data exclude the two service bytes and the framing.

In the five 0.9 logs the first request began 452–453 ms after the Lab routine started. The start exchange took 70–93 ms. Subtracting the recorded start duration from the difference in request offsets gives a gap of 61–63 ms before ID. The ID exchange took 306–328 ms. These are host observations. The [measurement session](1808-0MZ-lab09.md) still received a valid response about 10.62 seconds into the run. This demonstrates continued communication in an established session. None of the logs measures the delay from applying power to first contact.

## What would resolve the timing question

For an optional controlled check, leave the same ECU and KKL powered for several seconds before starting **one** ID-only run. A matching ID establishes that this unit can initiate diagnostics after the delay. An inconclusive Python result should be compared with the established Lab ID operation under the same steady supply. If Lab succeeds, focus on the Python serial path. If both fail, the evidence still needs an independent timing reference before attributing the result to an ECU power-on window.

**Memory coverage is unchanged.** Earlier [Lab header trials](1808-0MZ-lab09.md) received a valid `7F 23 11` negative payload in the tested diagnostic context. The new transcript does not reproduce or overturn that result. No flash or EEPROM bytes were verified. There is no reason here to drill the case, switch the feeds in sync with a command, change the adapter EEPROM or repeat the session sweep.
