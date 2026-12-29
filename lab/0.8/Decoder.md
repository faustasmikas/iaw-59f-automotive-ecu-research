# What Decoder v5.5 puts in a 304 KiB flash file

**The PC assembles 240 KiB of payload and inserts 64 KiB of zeros in the examined path.** This explains the layout of four HW303 reference files. It does not establish which physical addresses were read, whether the entire chip was covered or how a stock KKL could start this transfer.

The target is Fiat 55181132, IAW 59F.M3 HW303, 1808-0MZ. The [three physical tests](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/blob/main/bench/1808-0MZ-lab05.md) used the ordinary diagnostic session and got zero memory bytes. Lab 0.8 tests the Decoder receiver offline. It has no new ECU request, power switching or ECU EEPROM operation.

## Evidence and scope

The supplied `59F_DECODER.rar` and `IAW_decoder_v5.5.rar` each contain the same 6,357,523-byte v5.5 installer. Its SHA-256 is `293e23f016dc1bc8fc176f38d55900ec9c0c02713cff87fc9c88a841fcd2211c`. Treat these as one software source. The larger archive contains other releases. The following observations cover only the 304 KiB path studied in the v5.5 Windows application.

The review followed the PC application's file construction and FTDI calls. An isolated x86 emulator then exercised selected receive calculations with synthetic input and substitutes for Visual Basic runtime functions. It stopped before hardware I/O and file saving. This tests the local decisions under injected state. No complete installation, physical transfer or adapter emulation was involved.

| PC step | Evidence and limits |
|---|---|
| Size selection | A hardware-number comparison above 99 selects the 304 KB label in the examined branch. A label alone cannot establish compatibility. |
| File preparation | The PC builds 65,536 zero bytes locally. The receive path inserts them after the first section. |
| Regular record | The PC takes 58 bytes beginning at the eleventh byte. The low byte of the sum of the first 68 bytes is compared with byte 69. An isolated good record advanced. Changing the checksum caused rejection. |
| Section end | After 282 regular records, the cursor reaches the short-record path. It takes 28 bytes beginning at the eleventh byte. The counter ends after 15 sections. |
| Short-record check | In isolation a changed final checksum still advanced the short-record branch, including the decision to save the last section. Other checks outside the tested fragment remain possible. Lab requires the same checksum rule on every short record. This stricter rule needs physical validation. |

## File coverage

Each section contains `282 × 58 + 28 = 16,384` payload bytes. The table uses **inclusive file offsets**. These offsets are unsuitable as physical read addresses without a verified mapping.

| File positions | Length | Source in this model |
|---|---:|---|
| `0x00000–0x03FFF` | 16 KiB | Section 1 |
| `0x04000–0x13FFF` | 64 KiB | Local zeros, excluded from payload digests |
| `0x14000–0x4BFFF` | 224 KiB | Sections 2 through 15 |

The 311,296-byte output includes 245,760 payload bytes. File size alone cannot prove that the ECU returned 304 KiB. No ECU EEPROM bytes have been identified in this layout. A file hash checks identity only. It cannot certify a valid programming checksum or a restorable backup.

## Use the receiver without a cable

1. Open **Flash read → Run receiver test**. The built-in test uses generated data. It requires a byte-for-byte match and rejection of a corrupted regular record, a corrupted last record and truncated input.
2. **Replay BIN or ORI** accepts a local 311,296-byte HW303 file with the expected two layout markers, identity fields and zero gap. Lab removes the gap in memory, creates artificial records, receives those records, restores the gap for comparison and compares the entire result with the input. The original file stays unchanged.
3. Save the JSON report for the payload, projected file and section SHA-256 values. A replay confirms internal consistency only. The four [1812 HW303 files](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/tree/main/firmware/59F/304KiB) passed. The M3 reference identifies 71736339 and 18120MZ. It is a different software revision from the project ECU.

### Development input

**Import separated data records** expects one or two files of 292,455 bytes each. A file contains 15 ordered groups. Each group consists of 282 records of 69 bytes followed by one of 39 bytes. Every record has ten opaque bytes, its payload and one additive checksum byte. That gives 4,245 records. Exclude commands, extra echoes and control traffic. A raw USB or K-Line log is unsuitable. The synthetic prefixes in a replay are Lab test labels.

The parser accepts fragmented reads. It stops on short input, extra bytes, a bad checksum, an incompatible layout or mismatching payloads. One input yields a report only. With two matching payloads and the expected part, software, hardware, M3 and ISO fields, Lab can export the two unpadded spans separately. It never offers a padded flash file through this receiver. The prefix fields remain unresolved. Neither the order nor the origin of the records can be proven, and two matching files can be copies of the same acquisition. Keep all outputs for research only.

## PC interface and next test

One FTDI D2XX branch requests **62,000 baud**. A cleanup path requests 10,400. These are PC-side settings. The PIC on the custom board can separate PC timing from K-Line timing. The earlier conditional PIC baud estimates depended on the oscillator and do not establish the ECU wire speed. The reviewed PC paths do not establish direct FTDI modem-line or bit-bang control of the relays.

The [hardware study](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/blob/main/wiring/README.md) traces ignition to RL1 and battery to RL2 on the DE9 board. The other board has four screw terminals and two relays. The layouts do not establish the switching sequence, whether this particular operation uses either relay, or whether the PIC participates in starting the read. Keep the case sealed and the harness unchanged.

Use the [USB-only driver check](README.md#usb-only-driver-check) to see whether the current KKL virtual COM driver accepts the two settings. A pass cannot validate D2XX equivalence, physical bit rate, the PIC's role or a memory transfer. The remaining requirement for a live Lab reader is a confirmed, non-erasing HW303 read operation with a known interface and an explanation of how replies identify their ranges. An EEPROM backup needs separate evidence.

The [DE9 interface follow-up](Interface.md) traces the paths through the passive components and describes the separate 0.8 echo check with the ECU unplugged.
