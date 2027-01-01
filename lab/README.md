# 59F Lab releases

**[K-Line listener 1.1](../downloads/59F_Lab_KLine_1.1.zip)** · [Operation and source](KLine_1.1/README.md) · [Verified capture](../bench/1808-0MZ-kline.md). Recognizes both complete 59F ID replies, including Galletto's. Checks saved streams locally and can reproduce the known spare export. No active read or write.

**[K-Line listener 1.0](../downloads/59F_Lab_KLine_1.0.zip)** · [Operation and source](KLine_1.0/README.md) · [One-way bench tap](KLine_1.0/TAP.md). The separate listener opens the KKL read-only and records the model check and subsequent traffic without transmitting. Keep the active diagnostic releases below closed on this cable.

Each archive includes Windows x64 and Linux amd64 programs, source, release documentation, licence notices and a file manifest. The folders below provide a browsable source copy. Use the original ZIP when checking its bundled binary hashes.

**Lab 0.10 add-on** · [B29 RX 1.0 sketch](../downloads/59F_B29_RX_1.0.zip) and [bench wiring](../bench/can/B29.md). Optional single-wire capture on this measured ECU, using a divider and the same desktop app. No CAN output.

| Version | Download | Source and notes | Purpose |
|---|---|---|---|
| 0.11 | [ZIP](../downloads/59F_Lab_0.11.zip) | [Diagnostics](0.11/Diagnostics.md) · [Launch](0.11/README.md) · [Source and tests](0.11/source) | Grouped logging with measured rates, DTC clearing, 17 experimental actuator tests and two learning resets. Use only on the isolated 1808 spare. |
| 0.10 | [ZIP](../downloads/59F_Lab_0.10.zip) | [CAN + OBD](0.10/CAN.md) · [Sketch](0.10/Can59S3) · [Source and tests](0.10/source) | One CSV from an S3 and optional KKL. [Paired scope results](../bench/can/README.md). [Two physical USB + KKL runs](../bench/can/lab010/README.md) with the B29 divider. |
| 0.9 | [ZIP](../downloads/59F_Lab_0.9.zip) | [Session log](0.9/README.md#session-log-on-the-spare) · [Source and tests](0.9/source) | [Physical results](../bench/1808-0MZ-lab09.md). Session accepted, header refused twice. Diagnostics and local trace viewer |
| 0.8.1 | [ZIP](../downloads/59F_Lab_0.8.1.zip) | [Instructions](0.8.1/README.md) · [Physical pin 7 results](../bench/1808-0MZ-lab081.md) · [Source and tests](0.8.1/source) | One fixed rate per isolated KKL echo test or the original sweep. Rate-specific JSON exports. No new ECU operations. |
| 0.8 | [ZIP](../downloads/59F_Lab_0.8.zip) | [Readme](0.8/README.md) · [Interface study](0.8/Interface.md) · [Source and tests](0.8/source) | Powered KKL cable echo and optional scope measurements with ECU disconnected. No new flash request or EEPROM transfer. |
| 0.7 | [ZIP](../downloads/59F_Lab_0.7.zip) | [Readme](0.7/README.md) · [Decoder study](0.7/Decoder.md) · [Source and tests](0.7/source) | Offline flash receiver, 304 KiB reference replay and USB-only driver check. The physical diagnostic experiment is unchanged |
| 0.6 | [ZIP](../downloads/59F_Lab_0.6.zip) | [Readme](0.6/README.md) · [Source and tests](0.6/source) | One executable per platform. Check three ID replies through Cable & ID or the optional console command. Review a refused header read offline. The memory experiment from 0.5 is unchanged |
| 0.5 | [ZIP](../downloads/59F_Lab_0.5.zip) | [Readme](0.5/README.md) · [Evidence](0.5/Flash_read.md) · [Source and tests](0.5/source) | [Three physical header checks](../bench/1808-0MZ-lab05.md) returned service unsupported. The two-pass calibration code was tested with synthetic data. Retains the 0.4 diagnostic tabs |
| 0.4 | [ZIP](../downloads/59F_Lab_0.4.zip) | [Readme](0.4/README.md) · [Source and tests](0.4/source) | Extended ID, AlfaOBD log import, experimental fault scan, OBD trends and CSV export, file checks |
| 0.3 | [ZIP](../downloads/59F_Lab_0.3.zip) | [Readme](0.3/README.md) · [Go and HTML](0.3/source) | Adds Intel HEX coverage and comparison to the ID trial and local file comparison |
| 0.2 | [ZIP](../downloads/59F_Lab_0.2.zip) | [Readme](0.2/README.md) · [Go and HTML](0.2/source) | Compares independent files and removes simulated memory operations |
| 0.1 | [ZIP](../downloads/59F_Lab_0.1.zip) | [Readme](0.1/README.md) · [Go and HTML](0.1/source) | First experiment with a virtual memory bank and sample reference. Label any output as simulated |

**Known 0.4–0.10 limitation.** A [later physical scan](../bench/1808-0MZ-guzzi.md#faults-and-controls) contained three counted faults followed by an extra P1300-like record. These versions reject this layout. Save the scan JSON for review if this happens. A count error is distinct from an empty fault list.

## Python diagnostic companion

The [59F KWP ID check](kwp-id/README.md) reproduces the opening Start and ID exchanges in Python. [Download the script and tests](../downloads/59F_KWP_ID_1.0.zip) or [review the apparent power-on response](../bench/1808-0MZ-kwp-start.md). Existing Lab releases are unchanged. Use the companion only to check the Python connection or replay a raw ID log.

## Scope

[Preview the Lab 0.11 Live data screen](../docs/Lab011-simulated-A2.png). The readings and update rate in this image come from a virtual ECU. Use the [A6 check](0.11/Diagnostics.md#first-live-capture) to measure throughput on a physical KKL cable.

All versions serve a local browser interface. Versions 0.1–0.3 only request identification on the cable. Version 0.4 adds two separate read-only experiments for one isolated bench ECU. It can ask for faults or poll a supported subset of 13 standard OBD parameters. A [later physical 1808 test](../bench/1808-0MZ-lab04.md) matched eight faults and logged ten channels. Three advertised PIDs were unavailable. The 0.4 ZIP and its manual retain the original release-time evidence.

Versions 0.5 through 0.11 can try a fixed memory read on an exact 1808-0MZ ID match. The [bench ECU](../bench/1808-0MZ-lab05.md) declined the service in three 0.5 reports and [two 0.9 reports](../bench/1808-0MZ-lab09.md). Skip repeats on this setup. The original 0.5 archive retains the earlier test instructions for reproducibility. From 0.11 the service controls can clear DTCs, drive outputs or erase learned data. Disconnect vehicle loads and read the [bench precautions](0.11/Diagnostics.md#fault-clearing-outputs-and-adjustments) first. These releases do not program flash, read ECU EEPROM or provide a complete flash backup. No ESP32 is needed. A KKL cable is needed for the live trial. File analysis works offline. Closing the terminal ends the local server. On Linux, grant execute permission to the Linux binary after extraction. On Windows, the builds are unsigned. Source builds are described in each version's readme.

[How to distinguish identity, flash and EEPROM](../docs/memory.md) · [ST10 evidence](0.3/ST10_compatibility.md) · [KKL and memory access evidence](0.3/Decoder_Evidence.md)

The [1808-0MZ bench report](../bench/1808-0MZ.md) records a physical KKL identification and offline recheck with 0.3. A filename produced by a simulator or selected by the user cannot establish that its contents came from a vehicle. No third-party flasher application is included.
