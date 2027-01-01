# 59F Lab 0.7 diagnostic flash read evidence

> [!WARNING]
> This experimental AI-assisted tool has been tested with a virtual serial peer. The project has no confirmed physical flash read for 59F.M3 HW303 1808-0MZ. Use an isolated spare on a verified harness. Keep original files private and unchanged. Neither export can restore an ECU.

The [Decoder receiver](Decoder.md) is a separate offline experiment. This page describes the retained diagnostic requests only.

## Physical result and scope

The [three 0.5 header trials](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/blob/main/bench/1808-0MZ-lab05.md) reached the tested 1808-0MZ and returned the same checksummed negative response, `7F 23 11`. Each trial received zero bytes of the proposed header. Lab 0.6 and 0.7 can check the saved reports offline. The optional KKL connection test uses only start and identification. The diagnostic request remains unchanged. Skip further attempts with the same setup.

## Original experiment

The first question is whether the unmodified ECU will return a short, recognizable memory block through its normal K-Line diagnostic session. Lab uses a fixed KWP2000 ReadMemoryByAddress request. The [public KWP field definitions](https://github.com/secdev/scapy/blob/v2.6.1/scapy/contrib/automotive/kwp.py#L527-L549) show a three-byte address, a one-byte size and a positive response with a data record. They describe the message format only.

**A refusal is a realistic outcome.** None of the five 304 KiB references has a direct entry for service `23` in the main diagnostic table at file offset `0x004E8`. That table has 20 entries of six bytes each, with the sentinel at `0x00560`. It includes service `21`. Examining this table cannot establish every service on the physical 1808. The earlier Guzzi Reader error occurred during selection of a download routine on the PC. It does not answer this question.

Lab keeps the existing 10,400 baud, 8N1, physical K-Line session. It sends a start request and reads a fresh ID using `21 80`. It checks the first 47 record bytes, including spaces, two version fields and the ISO code. It requires Fiat 55181132, IAW59FHW303, 18080MZ, 59FM3 and ISO 0D 07 8F 19 91. A saved log cannot authorize a read. The trial performs no programming-session change, credential exchange, dynamic identifier definition, erase, write, reset or EEPROM operation. The user cannot supply addresses or serial commands.

## Why this address?

The 1812 M2, M3, M5 and M7 HW303 images and the 1808-06B M1 HW304 control all contain the same four source offsets and page selection in their identification setup. The M1 uses different RAM destinations. The table gives file offsets in these five installer references. The CPU column is inferred for those files. Applying it to the project 1808-0MZ is a hypothesis.

| Source instruction in file | Field | Page and offset | Candidate CPU address | 304 KiB file offset | Bytes compared in the diagnostic record |
|---|---|---|---|---|---|
| `0x1C136` | ISO | `11 + 3F8D` | `0x047F8D` | `0x43F8D` | 42–46 |
| `0x1C0B0` | Software | `11 + 3F96` | `0x047F96` | `0x43F96` | 23–32 |
| `0x1C074` | Fiat part | `11 + 3FA4` | `0x047FA4` | `0x43FA4` | 0–10 |
| Header field | Hardware | | `0x047FB8` | `0x43FB8` | 11–21 |
| `0x1C0FC` | Family | `11 + 3FC8` | `0x047FC8` | `0x43FC8` | 36–41 |

A data page is 16 KiB in this model. For example, `0x11 × 0x4000 + 0x3F96 = 0x047F96`. The string occurs at file offset `0x43F96`. The check uses ten software bytes because the reference code writes the eleventh diagnostic character separately. The hardware string is an additional layout check. The marker `AA 55 CC 33` must precede both the software and part strings. The 1812 M3 image has the same ISO code as the donor but contains **18120MZ / 71736339**. It fails the target check.

The startup page setup at file offset `0x1405C` selects pages `0x12` and `0x13`. The offset difference of `0x4000` also agrees with the recorded application handler pointers and the earlier [ST10 layout study](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/blob/main/lab/0.3/ST10_compatibility.md). The processor marking and the actual address convention for the 1808 diagnostic service remain unverified.

## Two separate actions

1. **Check flash header** starts a fresh session. The first memory request is for 32 bytes at `0x047F80`. A valid reply must already agree on ISO, marker and software. Only then can Lab request 32 bytes at `0x047FA0` and 16 bytes at `0x047FC0`. It checks each available field before continuing. All three are read a second time. Both 80-byte results must be identical.
2. **Read calibration** requires that successful check on the same port within ten minutes. The next physical action consumes the check. Lab reopens the port, repeats identification and requires the same 61-byte ID and the same 80-byte header. It requests 913 blocks of 32 bytes in ascending order, then reads them in descending order and compares them by address. It rechecks the header at the end. Total data received across both passes is 58,592 bytes. Only 29,296 addresses are represented.

The candidate calibration range `0x048000–0x04F21F` projects to file offsets `0x44000–0x4B21F`. It includes all 1,441 catalogue entries from the 1812 M3 study, covering 24,594 distinct bytes within a 29,216-byte range. The first catalogue item starts at `0x44026`. The last ends at `0x4B21F`. The BIN begins at the proposed CPU address `0x048000`. The original 1812 XDF uses whole-file offsets and **must not be applied directly**.

An important control is the M1 HW304 1808-06B. Its header layout agrees, yet only 190 of the 1,441 byte ranges at the 1812 M3 positions are identical to the M3 reference. For the other 1812 HW303 images the corresponding counts are M2 1,381 and M5 and M7 1,315 each. Identical bytes alone cannot identify a function. A successful header test cannot validate the donor's map positions. Run [the reference check](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/blob/main/tools/check_lab05_flash.py) from a full checkout to reproduce the observations.

## Failure and export rules

* Lab checks the optional exact echo, source and destination, frame length, additive checksum, reply service and exact byte count. One read request is outstanding at a time. The positive response contains no address echo. The two directions, header checks and a quiet interval help detect stale responses. Aliased addresses or convincing repeated substitutes can still pass.
* A response-pending indication (`78`) allows a bounded wait for the same reply, up to three pending frames and five seconds from send. There is no retransmission. Other negative responses stop the trial. A timeout, extra data, malformed reply, changed ID, changed byte, blank window, single repeating block, cancellation or incomplete stream prevents image release.
* The private JSON contains the frames actually observed. An interrupted read can include a partial transcript. Protect it like a memory dump. The browser only offers a HEX or BIN after completion. The app does not open, truncate or remove an existing backup.
* Intel HEX contains the 80-byte header and, if acquired, the calibration window. The 48 bytes between them and all unrequested areas stay absent. The raw BIN contains just the calibration window. SHA-256 distinguishes files and byte ranges. It says nothing about ECU programming checksums.
* A successful run demonstrates repeatable replies within one session. Separately acquired reads and an independently supported tool are needed to establish coverage and mapping. No full program, boot region, EEPROM or recovery image is produced.
