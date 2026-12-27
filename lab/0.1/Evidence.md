# How much of the KKL claim is supported?

## USB recognition

Both MProg templates in the uploaded 59F_DECODER archive specify USB ID `0403:1967` and product description `mr-59f-marelli-tuning`. The INF file targets that USB ID. The RL template also specifies CBUS settings and leaves TXD and RXD inversion disabled. The BL and RL profiles target different chip families. The FT232RL stores configuration internally. The FT232BL uses an external serial EEPROM for customization, which may be absent from a low-cost adapter.

I found the exact product description in the v5.5 Windows application at virtual address 0x40F608. References at 0x590E2A and 0x5AB2EC occur in the interface selection paths. All three direct FT_OpenEx calls, at 0x59101E, 0x5A0D22 and 0x5AB4E4, pass flag 2, the D2XX open-by-description option. These are preferred virtual addresses in the unpacked application. This is strong evidence for the USB recognition part of the forum claim. Driver binding, enumeration and opening a handle are separate steps. Changing the USB ID may make an existing COM port disappear.

The v5.5 application makes direct FT_SetBreakOn and FT_SetBreakOff calls. The earlier analysis found no direct use of FT_SetBitMode, FT_SetDtr or FT_SetRts on the inspected paths. The original PCB contains a PIC16F876, comparator and relay circuitry. The traces and UART setup do not establish which of these functions are indispensable for a particular HW303 operation. MProg changes USB adapter configuration. It cannot add the missing circuitry. No template, kernel driver or registry modification is needed by 59F Lab.

The MHH Auto URL returned HTTP 403. I could not confirm what that thread actually says about hardware above 100. The two main Decoder setup files in the uploaded RARs are identical. A different program build or a particular cable design could behave differently.

## Bench connection discrepancy

The [linked Piasini guide](https://www.scribd.com/document/1001749069/Instruction-iaw-59f-5af-800) lists pins 10 and 34 as grounds, pins 4 and 17 as power supplies and pin 16 as K-Line on its connector 1. The subsequent pages describe a bootstrap procedure that requires access to the controller internals. This document does not establish a sealed-case KKL read. It also does not specify that both supplies should be switched together.

The supplied Punto pinout PDF distinguishes B4 battery feed from B17 ignition feed. It labels B34 as a lambda screen and omits B10. The Decoder bitmap highlights four positions on the passenger-compartment connector. The front-view drawing and a vehicle wiring diagram can have different functions and viewing directions. Neither establishes the complete current return path on your physical HW303. A shield or sensor return is unsuitable as an assumed supply ground. Verify connector orientation, molded numbering, supply and return paths against the exact donor wiring before power. This report does not authorize or recommend drilling.

## What the Fiat firmware adds

All four 304 KiB 1812 images have the same diagnostic code in the following areas. These are **file offsets**. The 1808 M3 donor remains unverified.

- At 0x004F4 the diagnostic table entry contains service 0x21 and pointer 0x02067A, corresponding to file offset 0x1C67A. The handler includes a tester-address comparison with F1 and a positive response byte of 61. The branch at 0x1C89E–0x1C8A2 checks local identifier 80 and selects the 61-byte copy at 0x1C95E. The identifier mask at 0x486A6 includes this low bit.
- At 0x1C05C the application initializes a 61-byte record at RAM E278. Candidate fields are the 11-byte part number at position 0, the 10-byte software string at position 23 and the 6-byte family string at position 36. They correspond to 0x43FA4, 0x43F96 and 0x43FC8. A live frame is needed to validate the record linkage and layout.
- The one-shot trial uses 10,400 baud, 8N1, a nominal 25 ms low and 25 ms high initialization, target 10 and tester F1, followed by StartCommunication. After a valid acknowledgement it tries ReadDataByLocalIdentifier 21 80. The nominal timing, target address and session availability are assumptions. No session change or alternate request is sent on failure. The earlier 5AM example used 1A 80.
- The received message length, checksum and positive service are checked before displaying a record. The example uses a synthetic record with the M3 reference strings to exercise the parser. It is not a recorded hardware exchange.

## Physical memory support remains open

The earlier v5.5 review found a flash save path that may insert 65,536 zeros locally. The installer image contains zeros from 0x04000 through 0x13FFF. Its file size of 311,296 bytes does not specify the number or addresses of bytes that can be transferred from the ECU. The EEPROM programming panel and a local file called eeprom.dll do not demonstrate a separate EEPROM backup.

For an actual implementation, the missing evidence is a supported external programming protocol or documented programmer API for 59F.M3 HW303, including the permitted read regions, file layout, integrity rules, erase and write geometry, acknowledgements and recovery procedure. ECU EEPROM needs separate evidence of read and write support. A successful ID, an FTDI EEPROM configuration file or an image for a Ducati 5AM cannot supply those details.
