# Fiat IAW 59F.M3 HW303 · ST10 and KKL compatibility

**Project target** · Punto Mk2 1.2 8V 44 kW, marked 1808-0MZ. The available M3 reference is an installer image marked 1812-0MZ. Neither the processor marking nor a successful live connection has been observed on the donor.

## Main finding

The uploaded ST10Flasher 2.4B package is the strongest candidate for internal flash work if the processor is an ST10F269, the board supports the required bootstrap connection and the memory is readable. There is direct evidence for K-Line handling in the program. A vehicle KKL interface is plausible as the electrical link. It cannot by itself put a controller running its ordinary diagnostic firmware into the CPU's bootstrap state.

| Approach | What is established | Consequence for the 59F |
|---|---|---|
| [5am_util](https://codeberg.org/DoI/5am_util) | The developer reports using KKL 409.1 on Ducati IAW5AM controllers. The linked README matched the earlier upload byte for byte. | The target diagnostic session and programming behavior matter. There is no 59F HW303 profile or general external EEPROM backup in the supplied project. |
| ST10Flasher 2.4B in FLASHERst10.zip | The DLL contains the ST10F269 name, K-Line handling and embedded flash operations. The manual describes bootstrap mode, Intel HEX output, programming and comparison. | Promising for the MCU's own flash only. A successful KKL diagnostic connection would not establish bootstrap availability, memory access, or compatibility with this adapter. |
| [multiflasher-python](https://github.com/lains/multiflasher-python/blob/8f27adf73c93fc351f4ce77b4e80cdd225a2a416/README_st10.md) | The author tested an ST10F276. The [command-line program](https://github.com/lains/multiflasher-python/blob/8f27adf73c93fc351f4ce77b4e80cdd225a2a416/st10_flasher.py) expects an F276E and uses an F276 flash block catalog even for dump and verify. | A different part has a different block map. The Python program cannot be assumed compatible with an F269 or a KKL interface. |
| [IAW5AF_EEPROM](https://github.com/trainer400/IAW5AF_EEPROM/tree/fa4033551140d37313d1f8940c1fc55170c74cd2) | The project uses an FT2232H with a separate K-Line interface, an ST10F269 build and board-specific SPI access to a 2 KiB EEPROM. It contains separate reader and writer source files. | **The described reader is invasive.** It first programs a different application into ECU flash. That can overwrite factory code before the first EEPROM backup exists. Matching the CPU alone does not establish EEPROM type, size, wiring or firmware compatibility. |

No reviewed project demonstrates all four requested operations on a sealed 59F.M3 HW303 1808-0MZ over a stock KKL cable. This finding leaves open the possibility of a separate manufacturer programming mode. The [FG Technology list](https://www.fgtechnology.eu/vehicles/) names an OBD K-Line mode for 59F hardware over 100 on a different Punto engine. It does not specify which memories are available over that mode or establish that a generic KKL can use it.

## What was in the two uploads

Both ZIPs passed archive CRC checks. I inspected the extracted files without running either installer or executing any target code. These checks do not certify the origin or safety of the binaries.

**FLASHERst10.zip** contains an InstallShield package. The setup identifies ST10-Flasher 2.4. The bundled 32-bit Windows DLL reports 2.4B dated 21 June 2004. The accompanying [manual](ST10Flasher_Manual.pdf) is older, version 2.0 from November 2000.

- Page 1 lists K-Line autodetection and COM1–COM4. The DLL has independent evidence of K-Line handling. The COM port range is from the older manual and may differ in 2.4B.
- Page 2 describes bootstrap as a prerequisite. Pages 4 and 5 describe embedded flash comparison and dumping to Intel HEX. The manual does not establish an external SPI EEPROM service.
- The GUI imports MSVBVM50.DLL. The installer lists MSVBVM60.DLL. The DLL imports older Microsoft runtime libraries including MFC42, MSVCIRT and MSVCP60. A 32-bit application can run on 64-bit Windows with the right runtimes. This particular build has not been tested on Windows. The 64-bit Lab executable cannot load a 32-bit DLL in-process.
- The DLL exports functions for K-Line detection, file handling, dumping, verification and programming. No public developer header or documented function signatures were present in the cabinet. A list of names alone is insufficient for a reliable integration.
- The two companion files named by the Python README are in this installer. Finding them does not resolve the Python project's different processor target.

**stsw-st10004.zip** is only 1,280 bytes. It contains one 3,224-byte text file named application.hex with 45 valid data records and an EOF record. These represent 1,313 unique bytes over three inclusive address ranges, 0x00000–0x001FF, 0x01000–0x01286 and 0x01288–0x01321. [ST describes the download](https://www.st.com/en/embedded-software/stsw-st10004.html) in connection with ST10F27x embedded flash programming. This copy contains no host flasher or ECU backup. **Do not program this example into a Fiat ECU.**

## Why the file length matters

The [ST10F269 datasheet, page 17, Table 2](https://www.st.com/resource/en/datasheet/st10f269.pdf#page=17) describes **256 KiB** in seven blocks. The first 32 KiB can be mapped to either of two locations. The remaining 224 KiB covers 0x18000–0x4FFFF. The two alternatives represent the same low bank. The [ST10F276E datasheet, page 1](https://www.st.com/resource/en/datasheet/st10f276e.pdf) specifies **832 KiB**. A family name alone cannot determine flash size.

All four 1812 HW303 reference files have the same 64 KiB zero interval from file offset 0x04000 through 0x13FFF. Decoder contains code capable of adding zeros locally. The earlier 5am_util code uses FF padding in a 320 KiB file. A useful offline comparison is

| Representation | File size | Filler interval | Bytes outside interval |
|---|---:|---|---:|
| Ducati 5am_util output model | 320 KiB | 0x08000–0x17FFF | 256 KiB |
| 59F Decoder references | 304 KiB | 0x04000–0x13FFF | 240 KiB |

The interval boundaries align under a 16 KiB shift. For an F269, that suggests the Decoder representation may omit 16 KiB of physical flash. The missing region's contents, exact placement on the donor and actual transfer history are unverified. A useful calibration file can still be inadequate for complete recovery. Keep original addressed HEX files intact. Do not infer bytes for any gap.

## What to verify on the spare

Keep the KKL configuration unchanged. First confirm the ECU identity using ordinary diagnostics with the verified donor wiring. The ID log alone cannot prove bootstrap access. Before any potential flash changes, establish that the exact MCU, tool mode, memory coverage, ECU checksum handling and recovery procedure are documented for that unit. Use independent original reads for comparison. An external EEPROM backup requires its own confirmed method. If retaining a sealed case is essential, this ST10Flasher evidence alone is insufficient grounds to proceed.

## File fingerprints

| File | SHA-256 |
|---|---|
| FLASHERst10.zip | `082cd24548176c83454f0905ef34e01f6ffd498601fd479b7013696ee56a5d35` |
| stsw-st10004.zip | `f9d39e2ccc2d7592a3fd5ccca87dc5aab31a33ec59a5f1d7aae28ec34ef1d313` |
| ST10Flasher.exe | `1cb6694e40f3eaa3b4f3b4c783a2871bd9df1b55762d25883c98188451c685cb` |
| st10flasher.dll | `de37f72bdb4b6a5def5a8fac40c5646f28f5d3e6988373e842550b4232a2af50` |
| application.hex | `a0b509355093c3fe6ed275e43d3bd18e1d342005b64dacc4572ac8aa2c97fc99` |
