# IAW 59F automotive ECU research

> [!WARNING]
> **AI-generated software and research — use at your own risk.**
> A large language model (LLM) generated the software developed for this project and much of the analysis behind its conclusions. The code, wiring information and calibration definitions may contain errors that could damage your ECU, engine or vehicle.
>
> Before connecting hardware or making changes, independently verify the wiring and compatibility with your exact ECU and software version. Keep verified backups of the original data. **You are solely responsible for any damage or data loss resulting from your use of this project.**

Fiat Punto Mk2 1.2 FIRE 8V, 44 kW · Magneti Marelli IAW 59F.M3 · Fiat 126p conversion

[IAW 59F housing guide in English](bench/boot/IAW_59F_Drilling_and_Opening_EN.pdf) · Four pages with translated photo labels. The original does not specify a hardware revision.

**[EEPROM records and learned fuel factors](bench/boot/eeprom.md)** · [25 record checks](bench/boot/eeprom-records.csv) · [Offline checker](bench/boot/records.py). All 25 checks pass in both spares’ original backups. The same records are entirely FF in ECU2 scan 3 and both scan 4 files.

**[ECU2 boot reads](bench/boot/ecu2.md)** · [Comparison CSV](bench/boot/ecu2-comparison.csv). Keep ECU2 scans 1 and 2. Scan 3 has matching flash but a different extension. A fresh ECU2 scan 4 reproduced ECU1’s incomplete file byte for byte.

**[ECU1 boot-mode readback warning](bench/boot/README.md#readback-after-the-reported-rewrite)** · [Galletto error timeline](bench/boot/galletto-logs.md) · [Offline comparison](bench/boot/check.py). Reads 1–3 match across all 328 KiB. **Do not write scan 4 or the [modified BIN that failed its flash check](bench/boot/README.md#additional-328-kib-file-integrity-check).** An error log falls between scans 3 and 4. The incomplete fourth read predates later recovery attempts. The [Lab code 10 message](bench/boot/README.md#what-code-10-tells-us) leaves flash and EEPROM contents unverified.

**[Second spare · BIN and both sanitized KKL recordings](downloads/59F_HW303_1808_Spare2.zip)** · [Comparison](bench/spare2/README.md). Both new reads match the first spare at all 327,680 bytes. Each KKL recording contains 256 KiB of data and reconstructs the same 320 KiB file with FF padding.

**[Download 1808 checksum corrector 1.0](downloads/59F_Checksum_1808_1.0.zip)** · [Instructions](calibration/Checksum1808/README.md). Open `Corrector.html` to check a calibration edit and save a separate file with both checksum pairs updated. For the verified 320 KiB HW303 1808-0MZ layout only. ECU acceptance of an edited BIN remains untested.

**[Download 59F Lab 0.11](downloads/59F_Lab_0.11.zip) · [Diagnostics and first capture](lab/0.11/Diagnostics.md) · [Source and tests](lab/0.11/source)**

The 1808 spare answered 64 individual Fiat measurement requests. Try the A6 group to log eight fields per exchange and measure the refresh rate. **Bench only.** Clearing faults and resetting adaptations can erase data. The 17 output tests can energize circuits. Their assignments have not been verified at the pins. Disconnect all vehicle loads and read the guide before enabling service actions.

**[59F Lab K-Line listener 1.1](downloads/59F_Lab_KLine_1.1.zip)** · [Open an existing recording](lab/KLine_1.1/README.md) · [Physical Galletto capture](bench/1808-0MZ-kline.md). At 10,400 baud the KKL recorded 256 KiB of payload. With 64 KiB of FF padding it reproduces the 320 KiB spare export exactly. The listener now recognizes Galletto's ID exchange. Galletto still controls the read.

**[Initial spare ECU flash · 1808-0MZ](bench/1808-0MZ-fgtech.md)** — two FGTech Galletto 4 exports match byte for byte. The 320 KiB file identifies as HW303, Fiat 55181132. Its range sum and both stored words are `0x7214`. [Download the BIN, matching XDF and offline explorer](downloads/IAW59F_M3_HW303_1808-0MZ_research.zip) · [1808 map guide](calibration/HW303_1808/README.md).

**[First priority for 59F Lab](docs/memory.md#first-priority-for-59f-lab)** remains read-only flash and EEPROM acquisition. The FGTech result gives us a flash reference for the spare. The spare's EEPROM candidate still needs independent verification. [Standalone KKL read status](docs/memory.md#can-59f-lab-initiate-an-authorized-flash-read) · [Python flash interface review](docs/memory.md#python-flash-interface-review) · [KKL evidence](docs/memory.md#what-to-check-next-with-the-existing-kkl) · [Read coverage](docs/memory.md#what-a-successful-lab-read-would-cover).

**[Download 59F Lab 0.10](downloads/59F_Lab_0.10.zip) · [CAN + OBD wiring and launch](lab/0.10/CAN.md) · [Paired scope plots](bench/can/README.md)**

**[Which messages should the ECU transmit?](analysis/can/Transmit.md)** The 1812 M3 firmware schedules engine status `0x0DD`, requests node status `0x701` at initialization and supports an event-only `0x0C7`. [Compare the two 1808 recordings with the firmware model](analysis/can/Explorer.html) or open a local 59F Lab CSV.

**[Two physical CAN + KKL recordings](bench/can/lab010/README.md)** show the ECU alternating between 0x701 and 0x0DD at approximately 50 kbit/s without an ACK. Lab captured 417 OBD readings during the all-channel run. Pin B20 rises and B29 falls during dominant bits. **Leave the high-speed TJA1050 and SN65HVD230 disconnected.** [Transceiver comparison](wiring/README.md#sn65hvd230-or-tja1055t3). The LM393 circuit remains untested.

[B29 RX 1.0 sketch](downloads/59F_B29_RX_1.0.zip) · [Optional two-resistor bench hookup](bench/can/B29.md). For the measured 59F only, scope the tap before connecting the S3. The operator confirmed the B29 divider worked on this isolated bench. The release guide predates the physical results.

**[59F Lab 0.9 physical result](bench/1808-0MZ-lab09.md)** — both spare ECU runs accepted normal session 81 and then refused the same header request as Lab 0.5. Five attempts, zero flash bytes. Lab has no ECU EEPROM read operation. Skip further repeats on this setup.

[Download Lab 0.9 for diagnostics](downloads/59F_Lab_0.9.zip) · [Instructions](lab/0.9/README.md) · [Verification](docs/verification.md#lab-09-session-log). The original ZIP retains the initial experiment instructions for reproducibility. Keep raw communication logs private.

**[Lab 0.8.1 pin 7 results](bench/1808-0MZ-lab081.md)** confirm transmission at 38,400 and 62,000 baud with the ECU disconnected. All 96 test bytes decoded from four Hantek 1008C traces and echoed correctly. The [earlier 0.8 captures](bench/1808-0MZ-lab08.md) were consistent with 10,400 baud. No further isolated cable checks are needed on this setup. Lab cannot yet read either memory.

**[Lab 0.7 bench results](bench/1808-0MZ-lab07.md)** show three matching IDs on the connected 1808-0MZ and an expected timeout with the ECU unplugged. The driver reported 10,400 and 62,000 baud. All 240 KiB of receiver test data were generated locally. Neither memory was accessed.

**[59F Lab 0.5 bench result](bench/1808-0MZ-lab05.md) — the 1808-0MZ rejected the first flash request in all three trials.** The ECU returned `7F 23 11` (service unsupported) after successful identification. No flash bytes were obtained. The operator confirmed that fault reading and live data still work. Keep the existing KKL setup and skip further 0.5 header attempts on this unit.

**59F Lab 0.4 identified the HW303 / 1808-0MZ, read eight faults and logged ten channels on the bench.** See the [physical test results](bench/1808-0MZ-lab04.md) for the three refused sensors and the difference between load percentage and kg/h. The [first physical test](bench/1808-0MZ.md) matches Fiat part **55181132** across the ECU label and diagnostic tools. No verified flash or EEPROM backup exists here for that ECU. Keep the **HW303 / 1812-0MZ** M3 installer image for offline study. The other 1808 reference is an M1 HW304 with a different software suffix.

## Start here

**[Interactive tools](interactive/)** · [Download all sixteen HTML pages](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/raw/refs/heads/main/interactive/59F-interactive.zip) and open `index.html` after extraction. The menu includes the CAN, binary and pinout explorers, HW303 injector, load and VE calculators, both calibration explorers, map comparisons, the 1808 corrector and the 304 KiB checksum comparison.

| Goal | Open first | What you get |
|---|---|---|
| Try a new ECU and KKL cable | [First connection checklist](docs/first-connection.md) · [ESP32 adapter options](docs/first-connection.md#esp32-as-a-kkl-replacement) | USB checks, C3 and S3 compatibility, and when to stop on the bench |
| Check CAN on an HW303 | [CAN guide](analysis/can/README.md) · [DBC](analysis/can/IAW59F_M3_HW303_1812.dbc) · [CAN study 1.2](downloads/59F_CAN_1.2.zip) · [rusEFI Proteus compatibility](wiring/README.md#rusefi-proteus-and-the-punto-mk2) | [Three outputs and seven inputs](analysis/can/messages.csv), timing model, Hantek checker and [the two bench logs](bench/can/lab010/README.md) |
| Inspect every flash byte | [HW303 binary viewer](analysis/binary/Viewer.html) · [Coverage report](analysis/binary/README.md) · [Gap review](analysis/binary/Review.md) · [Switch candidates](analysis/binary/switches.csv) | M3 1812 reference with 24,594 XDF bytes, 90.36% XDF coverage of the main study window and 319 unclassified bytes across the file |
| Inspect the actual 1808 spare | [320 KiB package](downloads/IAW59F_M3_HW303_1808-0MZ_research.zip) · [Explorer](calibration/HW303_1808/Explorer.html) · [1812 comparison](calibration/HW303_1808/Crosswalk.csv) | 1,403 entries, 265 axis links and offline verification of an FGTech export |
| Explore the 1812 reference | [HW303 research package](downloads/IAW59F_M3_HW303_1812-0MZ_research.zip) · [findings](calibration/HW303_1812/Findings.md) | 1,441 objects in 52 groups, interactive explorer, matching 1812 reference, three XDF choices and verification scripts |
| Understand spark and fuel | [How the ECU uses its maps](docs/engine-control.md) · [main fuel map](docs/engine-control.md#main-fuel-map-at-low-load-and-high-rpm) · [load calculator](analysis/59F_HW303_Load.html) | Worked examples, input signals, interpolation, limits and internal state numbers |
| Understand the stock rev limiter | [1808 limiter trace](analysis/limiter/README.md) · [Offline checks](analysis/limiter/check.py) | RPM thresholds, injector suppression, ignition timing and the limits of spark-only calibration |
| Trace fuel map `0x46BA0` | [How the 59F selects a divisor](analysis/46BA0.md) · [chart](analysis/59F_1812_fuel_divisor.png) · [raw CSV](analysis/59F_1812_fuel_divisor.csv) | Throttle enrichment, feedback substitutions and speed intervention in the M3 1812 reference |
| Compare injector sizes | [Pulse calculation and FIC 365 example](analysis/injectors/README.md) · [offline calculator and BIN check](analysis/injectors/Explorer.html) | See how MAP, rail pressure, voltage and short pulses affect the estimate. See the [1808 pulse offsets](calibration/HW303_1808/README.md#injector-sizing). |
| Estimate VE for Speeduino | [VE package](downloads/Speeduino_59F_VE.zip) · [guide](analysis/VE.md) · [interactive tables](analysis/59F_HW303_VE.html) · [24 × 12 CSV](analysis/59F_1812_VE.csv) | Inferred air filling for the 1812 M3 with a separate 16 × 16 Speeduino projection. No engine validation |
| Explore lambda and spark for Speeduino | [Table package](downloads/Speeduino_59F_targets.zip) · [guide](analysis/speeduino/README.md) · [interactive viewer](analysis/speeduino/59F_Speeduino_targets.html) | Estimated lambda, alternative AFR and signed base ignition on the VE1 axes. Offline 1812 study only. |
| Use TunerPro | [BIN and XDF guide](docs/tunerpro.md) | File pairings, byte order, signed values, axes and checks before editing a copy |
| Inspect the older ECU | [HW023 study](calibration/HW023_v2/Research.md) · [v2.1 corrections](calibration/HW023_VSS/VSS.md) | 3804-ML4 definitions, signal traces, comparisons and software tests |
| Trace the donor harness | [Wiring guide](wiring/README.md) · [76-cavity worksheet](wiring/continuity.csv) | Two source descriptions, wire colours, conflicts and space for actual continuity results |
| Check voltages and signal directions | [Pinout explorer](wiring/Fiat2000/Explorer.html) · [Print the pinout](wiring/Fiat2000/Pinout.pdf) · [Evidence and CSV files](wiring/Fiat2000/README.md) | Fiat 2000 reference with both connector views, 71 test rows and eight waveform examples. Exact ECU variant unspecified. |
| Compare the Punto 59F with the motorcycle 59M | [Bench pin photo](wiring/IAW_59F_5AF_bench_pins.png) · [Numbered diagrams and tables](wiring/59F_vs_59M.pdf) · [Pin comparison CSV](wiring/59F_vs_59M.csv) | Check viewing direction, intake sensor wiring, speed input, CAN and ground conflicts against the donor loom |
| Identify a unit and log diagnostic data | [59F Lab 0.11](downloads/59F_Lab_0.11.zip) · [live data guide](lab/0.11/Diagnostics.md) · [connection test](lab/0.11/README.md#optional-connection-test) | Extended ID, AlfaOBD log review, fault scan, grouped Fiat data, standard OBD and CSV export |
| Diagnose an apparent power-on-only reply | [Python ID check](downloads/59F_KWP_ID_1.0.zip) · [guide](lab/kwp-id/README.md) · [transcript analysis](bench/1808-0MZ-kwp-start.md) | The probe continued on a single zero. Compare valid 59F Lab frames, local echoes and line noise. ID only. |
| Review the 0.5 KKL flash trial | [59F Lab 0.5](downloads/59F_Lab_0.5.zip) · [bench result](bench/1808-0MZ-lab05.md) · [reader design](lab/0.5/Flash_read.md) | The three physical runs ended before the header. Only the virtual serial test reached the two-pass calibration read. |
| Decide whether to open the ECU | [HW303 sealed options](docs/memory.md#should-the-hw303-case-be-drilled) · [Battery and ignition switching](wiring/README.md#which-feed-does-the-programmer-switch) | I/O Terminal lists HW303 flash and EEPROM read/write over K-Line. The Decoder layout routes the two feeds to separate relays. The [FGTech exports](bench/1808-0MZ-fgtech.md) cover flash only. |
| Compare existing reads | [Backup and programming guide](docs/memory.md) · [MPPS F006 vs FO06 and 59F support](docs/mpps-fo06.md) | Offline flash, EEPROM and Intel HEX file comparison in Lab |
| Check reader output sizes | [304 vs 320 KiB and Galletto V54](analysis/motorcycle/README.md) · [Offline file checker](analysis/motorcycle/inspect_layout.py) | 59M and 5AM code matches, actual file offsets and limits of the Fiat comparison |
| Find an image | [Firmware index](firmware/README.md) · [manifest](firmware/manifest.csv) · [12 motorcycle references](firmware/Motorcycle/README.md) | 35 distinct binary images with origin, sizes, identity fields and hashes |
| Run a bench experiment | [Bench59](bench/Bench59/README.md) | Signal generation and logging prototype with synthetic examples |
| Check this repository | [Testing guide](docs/verification.md) · [download index](downloads/README.md) | Rebuild commands, test scope and package hashes |

Download the [whole repository](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/archive/refs/heads/main.zip) or choose a smaller package above. For an interactive page, save the HTML locally and open it in a browser. GitHub's file viewer shows the source. For the 1808 or 1812 study, extract the package and open `Explorer.html` in the extracted folder.

## What has been demonstrated

* **Offline** — the selected files can be compared, decoded and checked against the supplied definitions. The current [evidence index](docs/engine-control.md) distinguishes traced calculations, transferred names and uncertain units.
* **On the bench** — the [1808-0MZ test](bench/1808-0MZ.md) demonstrates K-Line identification using one wiring arrangement. Individual ground paths, the vehicle speed source, memory coverage, programming and recovery remain unverified.
* **Motorcycle tools on the Fiat** — [GuzziDiag and IAWDiag test](bench/1808-0MZ-guzzi.md). The PF1C profile returned data for 65 local identifiers. The [Windows flash Reader 0.28 check](bench/1808-0MZ-guzzi.md#why-reader-028-deleted-the-bin) reproduced the failed download. This build lacks a 59F profile. No backup was obtained.
* **59F Lab** — version 0.4 matched the MultiECUScan fault list and recorded 100 valid replies across ten sweeps at zero rpm. Throttle, coolant and intake air returned conditions-not-correct responses. Running-engine values still need validation. Version 0.1 includes a simulator. Versions 0.5 through 0.8.1 can send fixed read requests on the cable. The virtual serial test covered 1,834 exchanges for the calibration run. The [three physical reports](bench/1808-0MZ-lab05.md) confirm refusal in the ordinary session. No version writes ECU memory.

## Project history

The [Lab versions](lab/README.md) retain source, build instructions and notices. Release archives contain the Windows and Linux builds. Third-party ECU reader and writer programs, extracted application code, drivers and interface firmware are excluded. Historical notes cite the tools where relevant to provenance and compatibility. The [board studies](bench/board-notes) are mechanical reference material.

The investigation compares multiple firmware families. Read each report against its named input. A common model name, a familiar-looking map or a plausible checksum cannot establish interchangeability. Preserve original backups, identification logs and individual vehicle data privately outside Git. Existing notices and third-party rights remain with their respective holders.
