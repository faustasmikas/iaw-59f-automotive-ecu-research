# IAW 59F.M3 HW303 | Physical memory access review

The project ECU is labelled **1808-0MZ**. The M3 image available for study is **1812-0MZ** from a Decoder installer. No read from the project ECU was available. Identification, flash backup, flash programming, EEPROM backup and EEPROM programming each need separate evidence.

## What the public listings establish

| Source | Supported claim | Missing evidence |
|---|---|---|
| [FG Technology vehicle list](https://www.fgtechnology.eu/vehicles/) · [public data](https://www.fgtechnology.eu/vehicles/veicoli.php) | The Fiat Punto 1999–2005 IAW 59F row explicitly lists “OBD K-Line ST10 (HW > 100)”. | That row gives 1.0/1.1L E3, 40 kW. It does not resolve the 1.2 44 kW M3 1808-0MZ, the V54 software version, a generic KKL interface, or which memories OBD can transfer. Several modes share one row. |
| [AMT MPPS vehicle list](https://amtcartech.com/mpps-carlist/) · [public CSV](https://update.amtcartech.com/MPPS/Carlist.Csv) | The Punto 1.2 8V IAW 59F row says K-Line, Read No, Write No, Checksum Button. | A checksum function does not imply a memory transfer function. This row concerns MPPS only. |
| [MultiECUScan coverage](https://www.multiecuscan.net/SupportedVehiclesList.aspx) | Punto '99 and '03 1.2 8V list KL diagnostics for Marelli IAW 4AF/4EF/59F/5AF EOBD injection. | The listed diagnostic adjustments do not establish an arbitrary binary read or restore. |
| [GuzziDiag tools](https://www.von-der-salierburg.de/download/GuzziDiag/) | IAW5xReader 0.28 and Writer 0.24 list 5AM and 59M. The EEPROM tool lists 5AM. | No verified 59F profile. The 5AM EEPROM length cannot be assumed on 59F. |

The supplied Piasini document describes a bootstrap procedure. Its bench drawing alone does not document a sealed-case KKL transfer. An FTDI EEPROM template configures the USB adapter. It cannot provide a missing ECU programming protocol.

## Firmware evidence

The four 1812 files for M2, M3, M5 and M7 have identical bytes in the application diagnostic table. In these **304 KiB file offsets**, the table starts at 0x004E8, consists of 20 six-byte entries and ends with FF 00 00 00 00 00 at 0x00560. The data at 0x00566 points back to it. The 1808-06B M1 HW304 control has the same service numbers and some different handler pointers. It is a different controller. The recorded service IDs in order are

```
10 2C 21 18 17 14 12 30 31 32 33 01 02 03 04 05 06 07 08 09
```

There is an entry for ReadDataByLocalIdentifier. No direct entries are present here for ReadMemoryByAddress (23), WriteMemoryByAddress (3D), RequestDownload (34), RequestUpload (35), TransferData (36) or RequestTransferExit (37). This is a static observation about one application table. It cannot rule out a separate programming session, another firmware component or a manufacturer-specific interface. No memory commands were tried.

The 1812 handler for the ID trial has a 61-byte copy path. The earlier record candidate placed the part number at position 0, software at 23 and family at 36. Decoder v5.5 searches for IAW, then uses relative offsets 8, 12 and 25 for the three hardware digits, software and variant. This independently supports the relative spacing. Version 0.2 reports the hardware field only if the eleven bytes at record position 11 match an IAW hardware string. A live response is still needed. The experiment uses one 10,400 baud K-Line fast initialization followed by a fixed identification request after a valid acknowledgement. It stops on failure.

The 1812 M3 image has 311,296 bytes. File offsets 0x04000 through 0x13FFF contain 65,536 zeros. The rest totals 245,760 bytes. Neither length proves how many bytes came from ECU memory. All five 304 KiB installer images carry software at 0x43F96, part number at 0x43FA4, hardware at 0x43FB8 and variant at 0x43FC8. The M3 installer file is also the initial virtual flash in 59F Lab 0.1.

## Decoder v5.5 file handling

These addresses are virtual addresses in the unpacked Windows program. They are separate from ECU file offsets.

- The ID parser searches for IAW at 0x579672. At 0x579EC3 it adds 8 to the string position, takes three characters and stores their numeric value at 0x579F2A. At 0x58E4BB the progress display tests that value against 99. The greater branch displays the 304KB label. A label selection does not prove a read.
- The flash path offers an .ORI save. At 0x575D2A one path appends a 65,536-character block created on the PC. This is consistent with the zero interval and still needs a hardware capture to verify its use.
- **New finding.** After closing the local file named eeprom.dll, the routine at 0x5921A0 calls a second save dialog at 0x592307. That dialog specifies .dat at 0x55D57D and calls the common byte writer at 0x55D67F. The .ORI dialog calls the same writer at 0x570C24. Both obtain their output from the assembled string used at 0x55A8DA. I could not verify a user interface event that invokes this .dat path or establish that a dedicated ECU EEPROM read populates its buffer. Do not treat either extension as proof of memory type.

## What would enable a programmer

The useful next source is a supported protocol description or programmer API specifically covering IAW 59F.M3 HW303 1808-0MZ. It must distinguish an actual read from a database image, full flash from calibration-only, and ECU EEPROM from the USB chip. For programming it must specify the image representation, supported erase and write operations, acknowledgement and integrity checks, readback and recovery. A hardware ID log helps identify the right target. It cannot supply any of these missing operations.

The installer images, a prior simulated download, a stock file from another version and a valid file hash cannot substitute for the original ECU's backup.
