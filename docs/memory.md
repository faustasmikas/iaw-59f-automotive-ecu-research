# Identification, backup and programming

If you just received a spare ECU or a KKL cable, start with the [first connection checklist](first-connection.md).

**Physical result for 59F.M3 HW303 1808-0MZ.** The [three Lab 0.5 trials](../bench/1808-0MZ-lab05.md) and [two Lab 0.9 trials](../bench/1808-0MZ-lab09.md) received the same ECU response to the first memory request. The ordinary session returned service unsupported. The generic 409.1 KKL cable remains useful for diagnostics. The owner subsequently supplied [two matching FGTech Galletto 4 exports](../bench/1808-0MZ-fgtech.md) and [a third with the same-session KKL trace](../bench/1808-0MZ-kline.md). The [second spare](../bench/spare2/README.md) adds two identical exports and two complete passive recordings. All five exports are 320 KiB and the range sum matches both stored copies. The [checksum corrector](../calibration/Checksum1808/README.md) is an offline calculation. Edited ECU acceptance is unverified. The [three matching 328 KiB boot reads](../bench/boot/README.md) reproduce this flash and add a repeatable candidate for ECU EEPROM. The [fourth read after a rewrite](../bench/boot/README.md#readback-after-the-reported-rewrite) failed or stopped. Keep it separate and do not write it. The [Galletto records](../bench/boot/galletto-logs.md) show an error in the rewrite window. Later recovery attempts leave current contents unknown. The [Lab code 10 message](../bench/boot/README.md#what-code-10-tells-us) does not identify which request failed. The 1812 installer image cannot recover the contents of an individual ECU.

[ECU2 scans 1–4](../bench/boot/ecu2.md) establish a separate 328 KiB baseline for the second spare. Its first two files match each other. The flash matches ECU1, while 488 bytes differ in the proposed EEPROM interval. ECU2 scan 3 retains the original flash and has a sparse extension. Both scan 4 files are identical and incomplete.

The [1808 EEPROM study](../bench/boot/eeprom.md) traces a 128 × 16-byte serial read loop. Its 25 checked records cover 1,280 bytes. They all pass in the five original exports and are entirely FF in all three later files. The [offline checker](../bench/boot/records.py) can inspect these blocks and export learned grids.

## First priority for 59F Lab

Read both memories from the same **59F.M3 HW303 1808-0MZ** without first altering its contents. The project now has a reference flash file from the spare as well as a working KKL diagnostic connection. Lab still needs an independently supported read method. A [same-session FGTech export and KKL recording](../bench/1808-0MZ-kline.md) establish complete passive reception for the observed file layout.

| Memory | Evidence so far | Next step with the existing setup |
|---|---|---|
| Flash | [Five matching 320 KiB exports across two spares](../bench/spare2/README.md) and the matching flash prefixes from ECU1 and ECU2 scans 1–3. Lab received zero data bytes in five active diagnostic trials. | Preserve the originals and the FF interval. Compare future reads by range. Keep donor data separate. Skip identical KKL trials. |
| ECU EEPROM | The [boot extension](../bench/boot/README.md) matches across ECU1 reads 1–3 and, separately, ECU2 reads 1–2. Neither scan 4 can establish the current contents. A 2 KiB array fits the 95160 listing. The [Decoder file review](../lab/0.3/Decoder_Evidence.md#decoder-v55-file-handling) found a local save routine. No capture establishes that it received ECU EEPROM data. | Compare a separate, non-erasing EEPROM read from the same ECU with file offsets `50000–507FF`. The [5AF example](../lab/0.3/ST10_compatibility.md) changes ECU flash before reading and is unsuitable for a first backup. |

For each memory, keep two independently acquired files and [record their coverage and hashes](backup-record.csv). Identify padding, missing regions and any differences before calling a backup complete. Keep the case sealed and the bench wiring unchanged while the read methods remain unverified.

### Observing the FGTech session

The [request-side check](../bench/1808-0MZ-kline.md#galletto-requests-in-the-long-recording) found 5,488 Galletto transfer requests with replies, including 5,472 pairs carrying flash data. The successful read used a different operation from the earlier refused diagnostic memory request. The trace also shows access negotiation. Standalone KKL initiation remains unverified.

The [K-Line listener 1.1](../lab/KLine_1.1/README.md) recognizes both full ID replies, including the Galletto exchange that version 1.0 treated as generic. The [existing 10,400 baud recording](../bench/1808-0MZ-kline.md) reproduces the third 320 KiB export from 256 KiB of received payload and a 64 KiB FF gap. No further capture or rate sweep is needed. A one-wire recording cannot establish power switching or prove that a KKL could initiate a transfer. Keep the raw files private. No ECU EEPROM coverage was identified.

### Can 59F Lab initiate an authorized flash read?

**No supported method was found for an FT232RL KKL on 59F.M3 HW303, software `18080MZ`, Fiat 55181132.** The owner successfully read the spare with Galletto 4. The capture shows that Galletto negotiated access before the transfer. It does not establish how a separate application can authenticate in a new session. Another recording of the same operation would not supply that interface.

| Source reviewed | What it establishes | What remains unconfirmed |
|---|---|---|
| FG Technology [EOBD2 general manual](https://www.fgtechnology.eu/FGTech_EOBD2_User_Manual.pdf#page=2) and [2025 software guide](https://www.fgtechnology.eu/Nuovo_software_FGTech_EOBD2_IT.pdf#page=1) | The first covers installation, updates and licences. The second shows how the operator selects an ECU and protocol and uses the available read buttons. | Neither guide documents an API or command line for a third-party application to start an authenticated HW303 read. The guides do not establish which interfaces the owner's older Galletto 4 version supports. |
| [Owner’s FGTech installation and three user-folder archives](fgtech-installation.md) | Profile 103 matches the observed file size. The supplied FTDI EEPROM functions read the USB adapter’s configuration. | No documented interface for 59F Lab to initiate a flash or ECU EEPROM read was found. The exact menu choice during the five reads remains unknown. |
| Fiat [diagnosis specifications](https://www.technicalinformation.fiat.com/tech-info-web/web/pageLarge.do?id=351) | Eligible operators can request specifications for individual ECUs under a supply agreement. Fiat supplies most in ODX format. | The public description does not confirm HW303 coverage, flash readback, an authentication provider or KKL compatibility. |

For **standalone KKL operation**, Lab needs a documented read procedure supported over a serial KKL and an authorized way to complete any required authentication. A licensed API that handles authentication and returns the ECU's current flash through its own programmer could instead support **programmer-assisted operation**. That would still require the programmer.

For either option, confirm that reading requires no erase or prior write. Verify actual returned ranges against the [spare export](../bench/1808-0MZ-kline.md) with its padding accounted for separately. ECU EEPROM needs separate evidence. This review used documentation and existing results only. No new ECU session was run.

### FGTech Marelli59FST10.chk

**No usable reader interface was identified.** The owner identified FGTech as the source of `Marelli59FST10.chk` (222 bytes, SHA-256 `64deaaa869ec979a16cf8db1b2501f7874679cfd274aceeb3b58edc3304881b8`). The [installation review](fgtech-installation.md) found an identical copy in `FGTech/chk/`. The precise software version used on the bench is unknown. This was an offline format check for the 59F.M3 HW303 1808-0MZ project. The file was treated as data and remains outside the repository.

* Neither a conventional Windows executable header nor a readable interface definition was apparent. The file does not identify software `18080MZ` or part `55181132` in plain text.
* The complete 222-byte sequence occurs verbatim in none of the three original full-read K-Line streams and none of the 35 archived firmware images. This comparison cannot determine whether FGTech uses the file internally.
* The [K-Line 1.1 recognizer](../lab/KLine_1.1/source/model.go) and [offline flash reviewer](../lab/KLine_1.1/source/review.go) recognized zero diagnostic frames and zero flash records. As controls, each [sanitized spare 2 capture](../bench/spare2/README.md) yielded 5,472 flash records, 262,144 payload bytes and an exact reference match after layout padding.

FG Technology's *Car Driver List* (January 2019, page 12, Fiat Punto 1.2l 8V, IAW 59F ST10) lists `R/W` under Read/Write and `--` under CHK Write. Those are separate capabilities. The table does not describe this file format or establish support for automatic correction on the owner's installed version. The folder contents and checksum function names in `Gcheck.dll` support a checksum-related role. How the program uses this specific file remains unconfirmed. Neither a correction rule nor a procedure for initiating a live KKL read was established. No software or ECU changes followed from the file.

### Python flash interface review

**The supplied Python interface cannot initiate a physical read.** The owner supplied a single file for 59F.M3 HW303, software `18080MZ`, Fiat 55181132. Static analysis of that file (SHA-256 `a10a5fecd77bd744f96de8d8accc901ed9decd652d3ba51f6e1a08cdddca0967`) found three Python `typing.Protocol` classes. All 22 method bodies consist solely of an ellipsis. The file imports only standard Python type and data helpers. It includes timing defaults, service numbers and data structures, with no executable connection to a reader.

| Interface | Methods declared | Implemented | Missing capability |
|---|---:|---:|---|
| `KklPhyDriver` | 9 | 0 | Serial I/O and line control |
| `KLineCodec` | 4 | 0 | Encoding, reply validation and echo handling |
| `Iaw59fFlashWireApi` | 9 | 0 | Starting an authorized read and returning flash data |

The two read declarations at lines 105–106 have no code that returns bytes. The earlier declarations expect the caller to supply access and session functionality. Installing a serial library cannot supply the ECU-specific implementation.

The [five physical Lab attempts](../bench/1808-0MZ-lab09.md) returned `7F 23 11` in the tested diagnostic sessions. That result applies to those requests. Both [second-spare recordings](../bench/spare2/README.md) independently reproduce the image from 256 KiB of replies and 64 KiB of padding. Galletto initiated the reads. The recordings demonstrate passive reception and file construction. They cannot establish that this Python interface can start a new transfer.

A useful integration input would be a working HW303 read implementation or a documented, authorized programmer API or CLI that starts a live read, handles access and reports the returned ranges. Check whether it requires dedicated hardware. No additional passive capture or repeat of the refused request is needed to evaluate this file. No ECU was contacted during this review.

### ScriptedFlashReader compatibility

**The proposed sequence runner cannot start a live HW303 read.** Its only concrete transport opens a JSONL file. The serial port methods are declarations. The replay write method skips recorded transmit events without checking the proposed bytes. The reader consumes consecutive receive events, ignores the idle parameter and has no overall timeout. The caller must supply the entire sequence and a payload decoder. A callback can record test results, but this code has no implementation for authorizing a fresh session or verifying a complete image.

The [listener](../lab/KLine_1.1/source/record.go) stores bytes in `stream.raw`. Each receive entry in `timeline.jsonl` records a host read with `us`, `offset` and `length`. It can cover part of a message or several messages. Both sides of the wire reach the passive listener as incoming bytes. The proposed loader looks for `ts_ms`, `dir`, and inline `hex` or `data_hex` instead.

| Full read | Timeline rows including start and end | Bytes indexed | Bytes found by the proposed loader |
|---|---:|---:|---:|
| Spare 1 | 46,220 | 377,692 | 0 |
| Spare 2 A | 47,989 | 377,732 | 0 |
| Spare 2 B | 48,636 | 377,457 | 0 |

An offline check applied the loader's field lookups to all three original timeline files. Every row defaulted to an empty receive event at time zero. With these inputs the first read would consume the entire timeline and return empty bytes. This is a format mismatch. The [existing offline review](../lab/KLine_1.1/README.md) already verifies the recorded flash payload from the binary stream. No ECU was contacted or new recording requested.

### Explicit normal session in Lab 0.9

[Both 0.9 header runs on the spare](../bench/1808-0MZ-lab09.md) returned the same refusal as 0.5 after explicitly requesting normal session 81. The ECU acknowledged the session in all five 0.9 logs. The other three logs contain only diagnostics. The 65 measurement IDs and widths match the [previously successful records](../bench/1808-0MZ-pf1c.csv). No evidence maps those records to ECU EEPROM. Do not repeat these tests for memory access.

The [later Python transcript](../bench/1808-0MZ-kwp-start.md) contains 11 starts with malformed requests and no valid acknowledgement. It establishes no new memory session, denial or power-switch requirement. The [Python ID check](../lab/kwp-id/README.md) is for isolating that framing problem.

### Decoder v5.5 receiver in Lab 0.7

The [v5.5 receive and file study](../lab/0.7/Decoder.md) explains the 304 KiB representation. The PC inserts 64 KiB of zeros between the first 16 KiB and the remaining 224 KiB of payload. Treat these as file positions. The physical coverage remains unverified. Lab now checks each of the 4,245 modelled data records offline, including each section’s short last record. The four 1812 HW303 files passed replay. No incoming stream from a physical 1808 has been obtained.

The [USB-only check](../lab/0.7/README.md#usb-only-driver-check) asks the virtual COM driver to report 10,400 and 62,000 baud with the OBD plug disconnected. One branch of the PC program requests 62,000 via FTDI D2XX. The result cannot establish ECU speed, relay requirements or KKL compatibility. Keep the existing harness and case unchanged.

The [Lab 0.7 bench reports](../bench/1808-0MZ-lab07.md) confirm that the COM driver reported both requested rates and that the connected diagnostic test produced three matching IDs. The only timeout occurred with the ECU unplugged. The USB-only test did not measure physical K-Line timing. Neither memory was read in Lab 0.7.

### Powered cable test in Lab 0.8

With the ECU and vehicle unplugged, the [isolated KKL test](../lab/0.8/README.md#powered-kkl-echo-test) checks whether the adapter can return fixed data bursts at 10,400, 38,400 and 62,000 baud. Optional measurements at the OBD socket can distinguish a local echo from actual pin activity. The [DE9 copper review](../lab/0.8/Interface.md) suggests a shared serial path through comparator circuitry with PIC participation possible. A passing test does not identify a usable ECU memory protocol.

The [0.8 bench reports](../bench/1808-0MZ-lab08.md) show one absent echo without external power and three exact echoes with power. All three waveforms contain the same 24-byte pattern at about 7.21 samples per bit.

The [Lab 0.8.1 pin 7 captures](../bench/1808-0MZ-lab081.md) resolve the two higher rates. The operator recorded two runs at 38,400 and two at 62,000 baud with Hantek 1008C CH1 on OBD pin 7 relative to bench ground. The complete 24-byte pattern decoded at the requested rate in every recording. Lab also received four exact local echoes. The ECU was disconnected. Incoming traffic from an ECU at these rates and programmer-specific switching remain unverified.

### Next flash read on the spare

The owner has already provided three matching FGTech files. The following steps concern an independent **59F Lab** implementation. A further FGTech read is unnecessary for file comparison.

1. **Resolve the interface first.** The missing piece is a documented, non-erasing flash read for HW303 that 59F Lab can use. Check whether it works through a generic KKL COM port or a supported vendor API. A K-Line listing identifies the wire. The [I/O Terminal listing](#io-terminal-on-hw303) requires its own interface. No reviewed source confirms the equivalent operation for a stock KKL on `18080MZ`.
2. **Test a new method offline.** The listener now verifies the observed FGTech data records from a saved stream. Check the returned length, range and integrity independently for any new method. Replay the saved refusals and a truncated response. Lab must stop without exporting a BIN in both failure cases. Lab 0.6 and 0.7 handle the recorded refusal. Repeating that request on the spare adds no evidence.
3. **Prove one physical read.** On the matching spare, identify the ECU again. If the supported method permits partial reads, read a small documented block containing identifiable firmware data twice and compare it with the live ID. If it only offers a full read, preserve the complete original export. Stop if the tool requires an erase or a replacement application before it can read.
4. **Verify coverage separately.** Compare two independent full reads of the same ECU. Require an explanation of the returned flash regions, omissions and padding. Keep a calibration-only result labelled partial. Test EEPROM separately.

## Which operation do you need?

| Operation | What it produces | Current project support |
|---|---|---|
| K-Line identification | A response with identification fields and a session log | [Confirmed on one physical 1808-0MZ](../bench/1808-0MZ.md). Lab 0.3 also decoded the saved trace offline |
| Read fault codes or live data | Diagnostic responses and timed samples | [Lab 0.4 on one stationary 1808](../bench/1808-0MZ-lab04.md) read eight faults and ten live channels. These responses provide no flash or EEPROM coverage. |
| Read flash | Program and/or calibration bytes with defined coverage | Lab 0.5 and 0.9 received zero bytes in five trials. [FGTech separately produced three matching exports](../bench/1808-0MZ-kline.md). Lab still needs a supported read method. |
| Read ECU EEPROM | Persistent data specific to the target | [I/O Terminal lists 95160](#io-terminal-on-hw303) for HW303. No physical EEPROM read on this donor. |
| Check an existing file | Length, hash, byte differences and format warnings | Lab 0.2–0.9. Versions 0.3–0.9 include addressed Intel HEX |
| Write or restore | A verified transfer to a specified memory region | No version of 59F Lab performs this |
| Configure the FTDI EEPROM | Changes how the USB interface identifies or behaves | Unrelated to backing up ECU EEPROM. Keep normal cable settings for Lab |

## 1. Identify the unit

Read the ECU label and record hardware, variant, complete software marking and part number. Keep a separate record for each spare. Use the intact diagnostic connector or a verified bench harness. Resolve [the wiring conflicts](../wiring/README.md) before applying power. Confirm that the adapter has a real automotive K-Line transceiver. A bare USB UART connected to a 12 V diagnostic line risks damaging both devices.

Extract [59F Lab 0.4](../downloads/59F_Lab_0.4.zip), start the program and open the loopback address in its console. Close other diagnostic programs, select the correct port, check the wiring confirmation and choose **Read ECU ID once**. Save the session JSON locally even on failure. A normal diagnostic application with confirmed Punto coverage is useful for independent comparison.

The Lab trial requests 10,400 baud, 8N1 with fast initialization. After a valid start response it tries `21 80` and expects a `61 80` prefix and 61 record bytes. The [trial source](../lab/0.4/source/protocol.go) and [1812 diagnostic evidence](../lab/0.3/Decoder_Evidence.md) explain the assumptions. A port opening successfully or the adapter echoing bytes does not prove that the ECU answered. A timeout does not establish that the ECU needs drilling or bootstrap access.

Lab 0.6 adds an [optional connection check](../lab/0.6/README.md#optional-connection-test) for a known 1808-0MZ on a verified FTDI adapter. The browser and console execute the same code. A separate application adds no ECU capability. Use the [offline refusal viewer](../lab/0.6/README.md#review-existing-reports-first) for existing header reports. It verifies the recorded exchange without attempting another read.

### What Lab 0.5 established

The [reader](../lab/0.5/source/flash.go) uses the established physical session and a fixed KWP2000 request. The matching live ID permits a 32-byte request at proposed CPU address `0x047F80`. In each [reported run](../bench/1808-0MZ-lab05.md), the ECU replied `7F 23 11`. No address, calibration offset, map or recovery image has been verified by this trial. Keep the existing wiring and cable settings. Skip further identical attempts.

With simulated replies the two-stage workflow checks 80 header bytes and a candidate 29,216-byte calibration window. The [file and address analysis](../lab/0.5/Flash_read.md) explains the model. The successful export path has only been tested offline. A partial HEX preserves gaps. A calibration-only BIN starts at a different offset than the 304 KiB XDF. Neither export provides a restorable backup.

### What a successful Lab read would cover

Versions 0.5 through 0.8.1 contain byte-identical [diagnostic flash reader source](../lab/0.8.1/source/flash.go). Even a successful run would represent only **29,296 distinct bytes** in the combined HEX. The BIN contains just the 29,216 calibration bytes. The two passes check repeatability.

The [offline checker](../tools/check_lab05_flash.py) counted each file position once if at least one of the four 1812 HW303 installer files differed there. These are file positions under the proposed layout. No physical 1808 flash data was used.

| Region | Bytes represented by Lab | Positions varying among M2, M3, M5 and M7 |
|---|---:|---:|
| Header | 80 | 23 |
| Calibration | 29,216 | 3,244 |
| All other positions, including the 48-byte gap | 0 | 0 |

This explains why the experiment can capture the differences among those references while still missing program data. As a control, the **M1 HW304 1808-06B** and **M3 HW303 1812-0MZ** files differ at 157,570 positions outside the two regions. The control is a different ECU. Its difference count cannot predict the 1808-0MZ contents. Never fill gaps in a backup with an 1812 reference.

### What the comparison tools taught us

The six motorcycle utility builds examined in the project used `1A 80` with a `5A 80` positive response. In isolated PC-side tests their ID calls rejected a synthetic `61 80` response containing the same record. Both Writer 0.24 builds excluded the 311,296-byte 1812 file in the list and left its local file mode at zero. The EEPROM utility's 2,048-byte output size and default handling of unknown hardware cannot establish Fiat support. These are host observations. No motorcycle program or decompiled implementation is distributed here.

The [physical PF1C and memory utility tests](../bench/1808-0MZ-guzzi.md) now show that the project 1808 ECU returned the same 61-byte identity record to both ID services in their respective diagnostic sessions. The four Reader logs end at “Login Ok”. The four EEPROM and two Writer logs end at the identity date. The [Reader error follow-up](../bench/1808-0MZ-guzzi.md#why-reader-028-deleted-the-bin) reproduced the PC-side failure for the unrecognized IAW59F family. That build creates or truncates its destination up front and deletes it on failure. Never select an existing backup as the output. The reason for the EEPROM tool stopping remains unresolved. No submitted log demonstrates a transfer. Both Writer sessions selected a Ducati 59M file. Keep that image away from the Fiat ECU.

The [ST10 comparison](../lab/0.3/ST10_compatibility.md) describes separate MCU programming software. Bootstrap communication is a distinct mechanism. An ID trial does not implement that protocol. Enabling boot mode would not turn Lab into a memory reader. Similar ST10 family names do not establish an exact part, a matching adapter, a flash map or separate EEPROM access. No drilling location or proven invasive procedure is established for this unit.

## 2. Establish what a proposed programmer really reads

### Should the HW303 case be drilled?

**Keep the original and the spare sealed for now.** On the tested Punto 188 1.2 8V 44 kW, Fiat **55181132**, **59F.M3 HW303**, **1808-0MZ** (diagnostic ID `18080MZ`), the ECU [answered three times](../bench/1808-0MZ-lab05.md) with `7F 23 11`. This establishes that the ordinary session refused service `23`. It says nothing about whether a different supported programmer can read over the diagnostic connector. The ECU gave no indication that it evaluated the address.

[Lab 0.8.1](../lab/0.8.1/source/flash.go) still uses normal diagnostic identification and the same memory request. It has no ST10 bootstrap client. A hole would risk damaging the board or its seal without giving Lab any new capability. An ECU powered on a bench can still be communicating in its ordinary diagnostic session.

### I/O Terminal on HW303

The [I/O Terminal Marelli support list](https://ioterminal.com/?page_id=223) explicitly lists **Fiat IAW 59F HW303/HW306**, **K-Line**, **ST10F168 R/W** and **95160 R/W**. Its [Marelli v41 announcement](https://ioterminal.com/) dated 17 September 2014 describes full flash and EEPROM reading and writing for the added 59F/5AF families. The [external connector drawing](../wiring/README.md#which-feed-does-the-programmer-switch) matches the five numbered cavities used on the project bench. These are good reasons to pursue a sealed read first. The list omits the software suffix and says nothing about file format, padding or exact ranges returned on Fiat 55181132.

**Processor correction.** The vendor assigns ST10F269 to **59F HW603/HW607**. Treat the [older F269 comparison](../lab/0.3/ST10_compatibility.md) as conditional for HW303. [ST's F269 datasheet, page 6](https://www.st.com/resource/en/datasheet/st10f269.pdf#page=6) describes a change in flash control from the F168. Neither a support list nor the 304 KiB 1812-0MZ installer image establishes the silicon fitted to the physical 1808-0MZ.

**Hardware requirement.** The Marelli software requires I/O Terminal hardware and online activation. The vendor's separate [free ST10Flasher](https://ioterminal.com/?page_id=738) lists the ST10F168 but specifies I/O Terminal hardware and the BOOTPIN method. Its page documents MCU flash access and gives no 95160 EEPROM read procedure. Neither page documents a sealed read with a generic KKL cable.

**Implication for 59F Lab.** The three `7F 23 11` replies show that the ECU rejected the requested service in the tested session. They do not diagnose a missing power cycle. A relay could automate a key cycle or a full restart, but it supplies no memory transfer protocol. No I/O Terminal or Decoder transfer has been verified on the project ECU.

### What to check next with the existing KKL

**Keep the existing KKL and skip further isolated echo tests.** The [pin 7 measurements](../bench/1808-0MZ-lab081.md) confirm that this adapter can transmit short unloaded bursts at both faster rates. The [Decoder receiver study](../lab/0.7/Decoder.md#pc-interface-and-next-test) accounts for file assembly. It leaves the start of the transfer, interface roles and response addressing unresolved. The [vendor documentation review](#can-59f-lab-initiate-an-authorized-flash-read) explains what is still needed for an independent read.

| Candidate | Evidence for HW303 | Remaining decision |
|---|---|---|
| I/O Terminal Marelli | The [vendor entry](https://ioterminal.com/?page_id=223) lists both memories via K-Line with its own activated hardware. | Confirm actual reads of both memories on **55181132 / 18080MZ**, the required adapter and raw export before borrowing or buying. This is a separate route to a first backup. |
| ST10Flasher in the supplied `FLASHERst10.zip` | The 2.4B DLL contains the device name `ST10F168`. The older V2.0 manual names the F168 and K-Line on [page 1](../lab/0.3/ST10Flasher_Manual.pdf#page=1), requires bootstrap mode on [page 2](../lab/0.3/ST10Flasher_Manual.pdf#page=2) and documents dumping F168 embedded flash banks to HEX on [page 5](../lab/0.3/ST10Flasher_Manual.pdf#page=5). | This is a conditional flash-only fallback. The board's MCU, access route, supported interface and non-erasing read still need confirmation. The manual gives no external 95160 read procedure. The case stays sealed for now. |
| 95160 EEPROM | [ST's M95160 specification, page 6](https://www.st.com/resource/en/datasheet/m95160-w.pdf#page=6) describes 2,048 × 8 bits on SPI. | If fitted, a raw export of the main array should contain **2,048 bytes**. Ask which bytes are real EEPROM data and whether the file contains any header or extra fields. Size alone cannot validate a read. No physical chip marking was observed. |

**When checking files in Lab 0.8.1**, preserve address records from a HEX export and compare actual coverage between reads. The [ST10 HEX pane](../lab/0.8.1/source/desk.html) tests **F269** layout hypotheses. Its coverage labels cannot certify an F168 dump. For EEPROM, use **Check readback → EEPROM** to compare independent raw exports. A 304 KiB Decoder image includes local padding and provides no separate EEPROM evidence.

### Verify the Lithuanian option before spending money

I/O Terminal's [distributor list](https://ioterminal.com/?page_id=16) includes Galingas LT and EmulatorShop in Lithuania. The latter lists a [V11 main unit](https://emulatorshop.com/i-o-terminal-tool-full-set-latest-version) at €200, [Marelli + Marelli2 activation](https://emulatorshop.com/magnetti-marelli-ecu-tool) at €290 and a [first activation card](https://emulatorshop.com/io-terminal-sim-card-blank) at €15. This example totals **€505 including VAT**, before delivery or accessories. The [€40 relay adapter](https://emulatorshop.com/magnetti-marelli-bemodeadp1-for-io-terminal-hardware) is excluded because its use on this ECU is unconfirmed. Confirm current pricing with the seller. The seller marks the hardware and activation as non-refundable.

The following question can establish whether the equipment would serve the project before any purchase.

> Fiat Punto 188 1.2 8V 44 kW, Fiat 55181132, Marelli IAW 59F.M3 HW303, software 18080MZ. Can the owner read the actual flash from this ECU with the casing sealed, without an erase or prior write? Does the tool return an exportable raw file or addressed HEX, and which regions does it read, omit or pad? Can it read the 95160 separately? Which hardware, licence and power adapter are required? Is there a documented API for a custom PC application, or a supported FT232RL KKL option?

### Dimsport on the Punto 188

The [Dimsport Punto 188 application](https://www.dimsport.it/en/applications-list/unique/auto/fiat/punto-188/12l-8v-44kw59hp-iaw59f5af5nf-4/details/) has a more specific hardware match than the earlier tool comparisons. Page 1 of the [manufacturer's application sheet](https://www.dimsport.it/en/applications-list/unique/auto/fiat/punto-188/12l-8v-44kw59hp-iaw59f5af5nf-4/details/pdf/) explicitly lists **MARELLI 59F.M3 HW303** for the **1.2L 8V 44 kW** engine and gives **New Genius protocol `FLASH_0034`**. The sheet marks My Genius with a tick and New Trasdata BENCH with a cross. Page 2 describes New Genius serial communication through a diagnostic connector. The cross concerns that particular product and mode.

The same sheet lists several different products. Read the protocol and pedal rows separately.

| Dimsport product | What the manufacturer describes | Relevance to the 1808 backup |
|---|---|---|
| [Rapid FR / FRC2](https://www.dimsport.it/en/rapid/rapid-fr-2/) | Plug-in module that changes accelerator pedal response | No ECU memory read or write function. The pedal row is unrelated to `FLASH_0034`. |
| [New Genius](https://www.dimsport.it/en/race/new-genius/) | Serial ECU reading and programming through a diagnostic connector | The Punto sheet assigns `FLASH_0034` to this tool. The sheet does not specify which operations are available on software `18080MZ`. |
| [My Genius](https://www.dimsport.it/en/race/my-genius/) | Single-vehicle console for loading maps supplied by a tuner | A compatibility tick does not establish that the owner can export an editable dump. |

This is a catalogue match. The sheet groups multiple ECU revisions and does not specify the software suffix, individual part number, physical read versus database file, memory coverage, or raw file export. A tool capable of programming a map can still lack a way to retrieve the ECU's current contents. `FLASH_0034` is Dimsport's protocol label. It gives no KWP service number or implementation details for a generic KKL cable. No Dimsport tool was tested here.

Before spending money, [ask Dimsport](https://www.dimsport.it/en/contacts/) or a tool owner for confirmation using this question.

> On Fiat 55181132, Marelli 59F.M3 HW303, software 18080MZ, can New Genius FLASH_0034 read the actual contents of this ECU through the diagnostic connector with the case sealed and without first writing anything? Which software version, memory ranges and file size does it support? Can it export a raw BIN or addressed HEX for independent comparison, or does it supply an ID-based original file or a tool-specific container? Is EEPROM reading supported separately?

The [FG Technology list](https://www.fgtechnology.eu/vehicles/veicoli.php) includes both OBD K-Line and boot descriptions on a **40 kW** Punto 59F row. That row cannot confirm support on this 44 kW unit or a particular Galletto V54 release. The [AMT MPPS list](https://update.amtcartech.com/MPPS/Carlist.Csv) lists the Punto 1.2 8V IAW 59F with K-Line and a checksum button, with **No** in both the read and write columns.

The [OpenMPPS V18 and MPPS V21 comparison](mpps-fo06.md) identifies **F006** (two zeros) as the V18 Fiat Marelli IAW 59F K-Line entry. **FO06** (letter O) is for Ford SID 206 on CAN in that table. The supplied V21 ZIP contains both filenames. Its exact vehicle mapping is unverified. All 11 Fiat entries covering the four F006 families in the saved AMT list show Read No and Write No. The software alone and a stock KKL provide no demonstrated route to either memory through OpenMPPS.

Consider a bootstrap method on the spare only once the exact board and processor, compatible hardware and software, required physical access and non-erasing read procedure are documented. The [ST10Flasher review](../lab/0.3/ST10_compatibility.md) describes an embedded flash dump function. A successful KKL diagnostic connection does not establish that the board routes the bootstrap interface to that cable or that an external EEPROM is readable.

### Check the returned file

For the tool and exact software version, obtain the supported ECU entry and the manufacturer's instructions. Record whether it can **read**, **write**, **verify** and **recover** each memory separately. Ask whether the output is a physical read, a database substitute, a calibration region, a full memory image or an addressed export. Record all covered ranges, padding rules and checksum policy. An OBD listing for another engine or a checksum-only feature leaves these questions open.

* 256 KiB equals 262,144 bytes, the size of the HW023 study image.
* 304 KiB equals 311,296 bytes, the size of the four 1812 HW303 references. The interval `04000–13FFF` in these files is zero-filled. A missing physical region is a possibility. Preserve the file intact.
* 320 KiB equals 327,680 bytes. The [304 and 320 KiB comparison](../analysis/motorcycle/README.md) found a 16 KiB shift in a closely related **5AM** pair, with only two differing bytes outside a 64 KiB fill region in the aligned span. The [Galletto V54 profile labels](../analysis/motorcycle/README.md#galletto-v54-file-sizes) give 320 and 328 for different ST10 entries. The [spare 59F.M3 1808 export](../bench/1808-0MZ-fgtech.md) has exactly 320 KiB with FF fill at 08000–17FFF. Use its [dedicated XDF](../calibration/HW303_1808/README.md). Keep the original file and check [size and markers](../analysis/motorcycle/inspect_layout.py) before selecting any XDF.
* 328 KiB equals 335,872 bytes. The [ECU1](../bench/boot/README.md) and [ECU2](../bench/boot/ecu2.md) sets each have three files with a matching 320 KiB prefix and an additional 8 KiB. The ECU2 scan 3 extension is unusually sparse. Both scan 4 files lack most program and calibration data. Preserve the whole file privately. Only the matching 320 KiB prefix has been verified for use with this project's flash definitions.
* Intel HEX contains addresses. An absent address is distinct from an explicitly stored zero. Preserve the original HEX file and a coverage report before any conversion.

## 3. Capture two independent backups

1. Confirm the exact power and return paths, supply specifications, fusing and recovery procedure. Use a regulated supply suitable for the documented load and a stable PC connection. Keep the original ECU unchanged while validating the spare.
2. With the supported programmer's documented **read** function, select the verified ECU and region. Save the original output without conversion or editing. If an operation first replaces the running application, stop and establish recovery before considering it a backup method.
3. Start a second actual read of the same region to another file. Copying or renaming the first file is not independent. Repeat separately for any supported EEPROM operation.
4. In Lab 0.4–0.9 open **Check readback** and choose **Flash** or **EEPROM**. Load the two files as A and B. For addressed files use **ST10 HEX** and compare the reported coverage as well as common bytes. Treat mismatched lengths, missing ranges, unexpected blank areas or unexplained differences as unresolved. Some persistent fields can legitimately change. Identify those fields before drawing conclusions.
5. Record the tool version, mode, hardware and software ID, date, bytes or address ranges and SHA-256 values in a private copy of the [record template](backup-record.csv). Keep an untouched second copy offline. Two matching reads prove repeatability for the returned bytes, not complete coverage.

## 4. Prepare, write and verify using supported equipment

A verified memory layout and a working recovery method are prerequisites for this stage. Neither has been demonstrated here on 1808-0MZ.

* **Before transfer** — match the source to the same physical unit and memory. Compare any edited copy with its original and account for every changed byte. Establish the exact integrity requirements and who corrects them. The [HW303 checksum experiment](../calibration/HW303_checksum/README.md) estimates changes under an assumed layout. A matching SHA-256 or internally consistent pair of fields cannot establish ECU acceptance.
* **During transfer** — use the programmer's documented procedure and target region. Follow its supply and ignition prompts. Monitor the connection and record the log. On an error, follow that tool's documented recovery process. An improvised reset, repeated write or file from another variant can make recovery harder.
* **After transfer** — run the programmer's verification, then obtain a fresh independent readback if supported. Compare the intended output and readback with identical coverage. Account for explicitly documented checksum changes and any dynamic fields. Recheck ECU identification and faults under controlled conditions before returning the unit to service.

Do not use the 1812 installer reference to restore an 1808 donor. Do not write another controller's personal EEPROM data. Keep session logs, key data, unique vehicle identifiers and live backups outside this public repository.
