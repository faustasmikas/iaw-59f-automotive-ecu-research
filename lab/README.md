# 59F Lab releases

Each archive includes Windows x64 and Linux amd64 programs, source, release documentation, licence notices and a file manifest. The folders below provide a browsable source copy. Use the original ZIP when checking its bundled binary hashes.

| Version | Download | Source and notes | Purpose |
|---|---|---|---|
| 0.4 | [ZIP](../downloads/59F_Lab_0.4.zip) | [Readme](0.4/README.md) · [Source and tests](0.4/source) | Extended ID, AlfaOBD log import, experimental fault scan, OBD trends and CSV export, file checks |
| 0.3 | [ZIP](../downloads/59F_Lab_0.3.zip) | [Readme](0.3/README.md) · [Go and HTML](0.3/source) | Adds Intel HEX coverage and comparison to the ID trial and local file comparison |
| 0.2 | [ZIP](../downloads/59F_Lab_0.2.zip) | [Readme](0.2/README.md) · [Go and HTML](0.2/source) | Compares independent files and removes simulated memory operations |
| 0.1 | [ZIP](../downloads/59F_Lab_0.1.zip) | [Readme](0.1/README.md) · [Go and HTML](0.1/source) | First experiment with a virtual memory bank and sample reference. Label any output as simulated |

**Known 0.4 limitation.** A [later physical scan](../bench/1808-0MZ-guzzi.md#faults-and-controls) contained three counted faults followed by an extra P1300-like record. Version 0.4 rejects this layout. Save the scan JSON for review if this happens. A count error is not an empty fault list.

## Scope

All versions serve a local browser interface. Versions 0.1–0.3 only request identification on the cable. Version 0.4 adds two separate read-only experiments for one isolated bench ECU. It can ask for faults or poll a supported subset of 13 standard OBD parameters. A [later physical 1808 test](../bench/1808-0MZ-lab04.md) matched eight faults and logged ten channels. Three advertised PIDs were unavailable. The 0.4 ZIP and its manual retain the original release-time evidence. No release clears codes or transfers ECU memory. No ESP32 is needed. A KKL cable is needed for the live trial. File analysis works offline. Closing the terminal ends the local server. On Linux, grant execute permission to the Linux binary after extraction. On Windows, the builds are unsigned. Source builds are described in each version's readme.

[How to distinguish identity, flash and EEPROM](../docs/memory.md) · [ST10 evidence](0.3/ST10_compatibility.md) · [KKL and memory access evidence](0.3/Decoder_Evidence.md)

The [1808-0MZ bench report](../bench/1808-0MZ.md) records a physical KKL identification and offline recheck with 0.3. A filename produced by a simulator or selected by the user cannot establish that its contents came from a vehicle. No third-party flasher application is included.
