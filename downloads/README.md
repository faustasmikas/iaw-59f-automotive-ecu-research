# Download index

[IAW 59F drilling and opening guide](../bench/boot/IAW_59F_Drilling_and_Opening_EN.pdf) · English PDF, four pages. See the [source and hardware limitations](../bench/boot/README.md#english-translation-of-the-housing-guide).

**[EEPROM record checker](../bench/boot/records.py)** · [Results and instructions](../bench/boot/eeprom.md) · [Optional comparison chart script](../bench/boot/plot_adaptation.py). Python, read-only, 59F.M3 HW303 1808-0MZ. Checks 25 blocks and exports three grids from matching boot files.

**[Checksum corrector 1.0](59F_Checksum_1808_1.0.zip)** · [Guide](../calibration/Checksum1808/README.md). Standalone offline HTML, Python CLI, original BIN and tests. Only for 320 KiB calibration edits of the verified 1808-0MZ. Hardware acceptance remains untested.

**[Second spare flash and KKL recordings](59F_HW303_1808_Spare2.zip)** · [Evidence](../bench/spare2/README.md). Both reads match the archived 55181132 image. Includes one exact BIN, two sanitized response streams, frame timings and a verifier.

**[59F Lab 0.11](59F_Lab_0.11.zip)** · [Diagnostics and safe setup](../lab/0.11/Diagnostics.md). Start with a read-only A6 recording. Use only the isolated spare with all vehicle loads disconnected for the new service controls. Output tests and learning resets remain experimental.

**[59F Lab K-Line listener 1.1](59F_Lab_KLine_1.1.zip)** · [Open a saved stream](../lab/KLine_1.1/README.md) · [Bench evidence](../bench/1808-0MZ-kline.md). Fixed the Galletto model indicator and added local review of existing captures. Exports only an exact spare file match. Windows x64, Linux amd64, source and tests.

**[59F Lab K-Line listener 1.0](59F_Lab_KLine_1.0.zip)** · [Run the listener](../lab/KLine_1.0/README.md) · [Hardware precautions](../lab/KLine_1.0/TAP.md). Windows x64, Linux amd64, source and tests. Log the Galletto model check before marking the long read. Use a one-way tap and keep recordings private.

**[Download the 1808-0MZ spare flash package](IAW59F_M3_HW303_1808-0MZ_research.zip)**. Includes the 320 KiB FGTech export for Fiat 55181132, matching research XDF, offline calibration explorer, comparison CSV and read-only file checker. [Evidence](../bench/1808-0MZ-fgtech.md) · [Instructions](../calibration/HW303_1808/README.md). No EEPROM or write procedure.

[Download B29 RX 1.0 for ESP32-S3](59F_B29_RX_1.0.zip) · [Wiring and limitations](../bench/can/B29.md). Optional divider input for [Lab 0.10](59F_Lab_0.10.zip) on the measured bench. Scope first. Receive only. [Later physical recordings and validation](../bench/can/lab010/README.md).

[Download 59F CAN study 1.2](59F_CAN_1.2.zip) and open `Explorer.html`. Compare the [three 1812 transmit messages](../analysis/can/Transmit.md) with two 1808 bench runs or import a 59F Lab 0.10 CSV locally. Includes the [DBC](../analysis/can/IAW59F_M3_HW303_1812.dbc), [ten populated records](../analysis/can/messages.csv), offline Hantek TXT checker, examples, [voltage captures](../bench/can/README.md), tests and guides. [Earlier 1.1](59F_CAN_1.1.zip) covers the initial Hantek study. [Original 1.0](59F_CAN_1.0.zip) predates the physical capture.

[Download the HW303 binary explorer](../analysis/binary/Viewer.html) and open it locally. [Coverage](../analysis/binary/coverage.csv) · [Ranges](../analysis/binary/ranges.csv) · [Original gaps by offset](../analysis/binary/review.csv) · [Gap review](../analysis/binary/Review.md) · [Switch candidates](../analysis/binary/switches.csv) · [Instruction annotations](../analysis/binary/sites.csv) · [Read the evidence](../analysis/binary/README.md). The viewer shows the included 1812-0MZ reference.

The [Fiat pinout explorer](../wiring/Fiat2000/Explorer.html) shows both connector views, pin directions and the original diagrams. [Print the four-page guide](../wiring/Fiat2000/Pinout.pdf) or download the [76 pins and case](../wiring/Fiat2000/pins.csv) and [71 test conditions](../wiring/Fiat2000/checks.csv). Check [the variant limits](../wiring/Fiat2000/README.md) before using any voltages.

The [59F and 59M pinout comparison](../wiring/59F_vs_59M.pdf) includes numbered diagrams and both 38-way connectors. The [comparison CSV](../wiring/59F_vs_59M.csv) keeps the source assignments separate. Use the [loom worksheet](../wiring/continuity.csv) for actual continuity results.

The [59F base fuel chart](../analysis/59F_1812_fuel_divisor.png), [raw divisor grid and throttle curves](../analysis/59F_1812_fuel_divisor.csv) and [firmware trace](../analysis/46BA0.md) cover the M3 1812 reference.

The [Speeduino VE1 file and original 24 × 12 grid](../analysis/VE.md) are available separately. The [offline interactive bundle](../interactive/README.md) includes the VE viewer and embedded table downloads.

Choose a ZIP below and use GitHub's download button. Extract each package in a separate directory. [SHA-256 list](SHA256SUMS.txt) covers each original ZIP byte for byte.

| Package | Contents |
|---|---|
| [59F KWP ID 1.0](59F_KWP_ID_1.0.zip) · [guide](../lab/kwp-id/README.md) · [bench evidence](../bench/1808-0MZ-kwp-start.md) | Python diagnostic ID only, offline log replay and tests. The script has passed virtual serial tests. Physical Windows use remains unverified. |
| [FIRE 1.2 Speeduino VE](Speeduino_59F_VE.zip) · [method](../analysis/VE.md) | 24 × 12 estimate, detailed data, offline viewer and separate 16 × 16 VE1 table with comparison CSV. No validated tune or ignition map |
| [FIRE 1.2 Speeduino lambda and spark](Speeduino_59F_targets.zip) · [method](../analysis/speeduino/README.md) | 1812 estimates on the VE1 axes. Choose either lambda or AFR and a separate spark table. Includes the 24 × 12 projections, cell audit and offline viewer. |
| [59F Lab 0.11](59F_Lab_0.11.zip) · [guide](../lab/0.11/Diagnostics.md) | Windows x64, Linux amd64, source and tests. Grouped Fiat live data, faster logging, fault clearing and bench service controls for 18080MZ. |
| [59F Lab 0.10](59F_Lab_0.10.zip) · [wiring](../lab/0.10/CAN.md) | Windows x64, Linux amd64, ESP32-S3 sketch, sources and tests. USB CAN + simultaneous KKL live logging. Check the physical layer first. |
| [59F Lab 0.9](59F_Lab_0.9.zip) · [spare ECU results](../bench/1808-0MZ-lab09.md) | Windows x64, Linux amd64, source and tests. Diagnostics work. Both header tests returned zero bytes. Skip repeats. Offline trace review only for programming and transfer services. |
| [59F Lab 0.8.1](59F_Lab_0.8.1.zip) · [test guide](../lab/0.8.1/README.md#powered-kkl-echo-test) · [bench results](../bench/1808-0MZ-lab08.md) | Windows x64, Linux amd64, source and tests. Single-rate KKL echo and separate JSON exports. Disconnect the ECU and vehicle completely. |
| [59F Lab 0.8](59F_Lab_0.8.zip) · [test guide](../lab/0.8/README.md#powered-kkl-echo-test) · [interface study](../lab/0.8/Interface.md) | Windows x64, Linux amd64, source and tests. Powered adapter echo at three rates. Physically disconnect the ECU and vehicle before this test. |
| [59F Lab 0.7](59F_Lab_0.7.zip) · [instructions](../lab/0.7/README.md) · [Decoder findings](../lab/0.7/Decoder.md) | Windows x64 and Linux amd64, source and tests. Offline Decoder receiver and USB-only serial driver test. No confirmed physical flash or ECU EEPROM read |
| [59F Lab 0.6](59F_Lab_0.6.zip) · [instructions](../lab/0.6/README.md) | Windows x64 and Linux amd64, source and tests. Optional three-ID connection check in the browser or console. Offline verification of refused header requests. The physical flash service remains unsupported in the tested session |
| [59F Lab 0.5](59F_Lab_0.5.zip) · [instructions](../lab/0.5/README.md) | Windows x64 and Linux amd64, source, tests and offline checker. Experimental KKL flash header and calibration reads for Fiat 55181132. [Physical result](../bench/1808-0MZ-lab05.md) was service unsupported in all three attempts. No full backup or ECU writes |
| [59F Lab 0.4](59F_Lab_0.4.zip) · [instructions](../lab/0.4/README.md) | Windows x64 and Linux amd64, source and tests, extended ID, AlfaOBD import, experimental fault scan and live data with CSV export, BIN and HEX comparison |
| [59F Lab 0.3](59F_Lab_0.3.zip) | Windows and Linux, sources, tests, KKL identification trial, local BIN and HEX comparison, ST10 reference documentation |
| [59F Lab 0.2](59F_Lab_0.2.zip) | Windows and Linux, sources, tests, identification and offline file comparison |
| [59F Lab 0.1](59F_Lab_0.1.zip) | Windows and Linux, sources, tests and a simulated memory exercise |
| [59F-only firmware](IAW_59F_BIN.zip) | Eleven 59F references, including the earlier uploaded HW023 image |
| [Original firmware collection](IAW_Flash_BIN.zip) | 22 reference files, including the 59F subset. See the [current manifest](../firmware/manifest.csv) |
| [Motorcycle supplement](IAW_motorcycle_references.zip) | 12 additional 59M and 5AM flash references with hashes and inventory. [Analysis](../analysis/motorcycle/README.md) · [59F bench photo](../wiring/IAW_59F_5AF_bench_pins.png) |
| [HW303 1812 study](IAW59F_M3_HW303_1812-0MZ_research.zip) | M3 1812 BIN, main and alternative XDFs, explorer, evidence, reference inputs and rebuild tools |
| [1808 checksum corrector](59F_Checksum_1808_1.0.zip) | 320 KiB 1808-0MZ only. Check both pairs and save a separate corrected file offline |
| [Spare 2 BIN and data replies](59F_HW303_1808_Spare2.zip) | 59F.M3 HW303. Two identical flash exports represented once, two sanitized captures and timings |
| [HW303 304 KiB checksum comparison](HW303_checksum.zip) | Experimental local comparison only. No checksum correction or ECU writing |
| [HW023 v2.1](HW023_VSS_v2_1.zip) | Three revised XDFs, speed signal report and isolated tests. Use alongside v2 |
| [HW023 v2](HW023_3804ML4_v2.zip) | Main evidence package, browser explorer, grouped, linked and scaled definitions |
| [HW023 first analysis](HW023_analysis.zip) | Earlier extraction, initial XDF, input audit and research scripts |
| [Bench59](Bench59.zip) | Disconnected test setup, logger scripts, Pico example and synthetic data |

Use the [matching 3804-ML4 reference](../firmware/Earlier_uploads/IAW59F_M3_HW023_3804-ML4_46820323.bin) for the HW023 studies. Supplemental [fuel level and overrun reports](../calibration/notes), [comparison tools](../analysis) and [wiring references](../wiring) are in the repository. The large GitHub source download includes both archives and their browseable data.
