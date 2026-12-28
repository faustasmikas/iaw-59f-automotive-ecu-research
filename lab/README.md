# 59F Lab releases

Each archive includes Windows x64 and Linux amd64 programs, source, release documentation, licence notices and a file manifest. The folders below provide a browsable source copy. Use the original ZIP when checking its bundled binary hashes.

| Version | Download | Source and notes | Purpose |
|---|---|---|---|
| 0.3 | [ZIP](../downloads/59F_Lab_0.3.zip) | [Readme](0.3/README.md) · [Go and HTML](0.3/source) | Preferred version. Adds Intel HEX coverage and comparison to the ID trial and local file comparison |
| 0.2 | [ZIP](../downloads/59F_Lab_0.2.zip) | [Readme](0.2/README.md) · [Go and HTML](0.2/source) | Compares independent files and removes simulated memory operations |
| 0.1 | [ZIP](../downloads/59F_Lab_0.1.zip) | [Readme](0.1/README.md) · [Go and HTML](0.1/source) | First experiment with a virtual memory bank and sample reference. Label any output as simulated |

## Scope

All three use a local browser interface served by the application. The only live ECU operation is an experimental identification request. No ESP32 is needed. A KKL cable is needed for the live trial. File analysis works offline. Closing the terminal ends the local server. On Linux, grant execute permission to the Linux binary after extraction. On Windows, the builds are unsigned. Source builds are described in each version's readme.

[How to distinguish identity, flash and EEPROM](../docs/memory.md) · [ST10 evidence](0.3/ST10_compatibility.md) · [KKL and memory access evidence](0.3/Decoder_Evidence.md)

The [1808-0MZ bench report](../bench/1808-0MZ.md) records a physical KKL identification and offline recheck with 0.3. A filename produced by a simulator or selected by the user cannot establish that its contents came from a vehicle. No third-party flasher application is included.
