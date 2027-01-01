# Second spare · IAW 59F.M3 HW303 · 1808-0MZ

**Zero differing bytes.** Both exports of the second spare are identical to one another and to the first spare's 320 KiB image. Each of the two new passive KKL recordings independently reproduces all 256 KiB of transferred data. The FGTech layout adds 64 KiB of FF padding. There is no separate EEPROM read here.

[Download the BIN, sanitized recordings and verifier](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/raw/refs/heads/main/downloads/59F_HW303_1808_Spare2.zip) · [Shared original BIN](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/blob/main/firmware/59F/320KiB/IAW59F_M3_HW303_1808-0MZ_55181132.bin) · [First spare](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/blob/main/bench/1808-0MZ-fgtech.md)

## Identity and coverage

The owner identified the second physical unit. Its two label photos show `IAW 59F.M3`, `HW303`, `1808-0MZ`, Fiat `55181132` and Marelli `61600.376.06`. The files agree on family, hardware, software, Fiat part number and ISO `0D 07 8F 19 91`. The label serial number, barcodes and original photos are private. The programmer version, power cycles and pairing of each export with a specific recording were not independently established. The comparison does not rely on the PC date.

| Check | Result |
|---|---|
| Archive and files | ZIP CRCs pass. Two separate 327,680-byte entries, `spare ecu nr2` and `spare ecu nr2 second read` |
| Read A versus read B | 0 different bytes out of 327,680 |
| Either versus shared first spare | 0 different bytes in code, ID, both checksum copies, the entire final 32 KiB and the FF interval |
| SHA-256 of each 320 KiB file | `ad68c91d457697eb28afed0b93ad3a13a827a35f4dae95cc48202dbfd5857aa6` |
| Calculated sum and inverse | `7214` and `8DEB`, matching `72 14 8D EB` at `47F86` and `14 72 EB 8D` at `47FB0` |
| SHA-256 of either 256 KiB payload | `c0972a703d3b736fb884102db6802b3a4849bd78d68522047688be97bcd0169a` |

The firmware inventory counts five identical exports across the two reported spares, including three previous exports. The two new KKL captures bring the total to three matching passive recordings. These tests establish repeatability for this layout. They do not prove factory provenance, unique-unit identity, EEPROM equivalence, the contents of the donor or acceptance of any edited calibration.

## KKL evidence

The owner supplied two 59F Lab K-Line 1.1 sessions at 10,400 baud. The capture labels A and B follow recording order. No individual dump-to-session assignment is needed because every reconstruction equals both dumps.

| Recording | Original bytes | Model indicator | Warning chunks before first data | Valid data replies | First to last data chunk |
|---|---:|---|---:|---:|---:|
| [A](A/stream.raw) · [timing](A/timing.csv) | 377,732 | Full 1808-0MZ ID | 5 | 5,472 | 1,598.664000 s |
| [B](B/stream.raw) · [timing](B/timing.csv) | 377,457 | Generic ID only | 3 | 5,472 | 1,598.664463 s |

B lacked a full identification exchange in the listener summary. Both captures had a complete transfer. The 275-byte length difference precedes the first flash-bearing response. All 377,331 bytes from that response to the end of the original stream are identical. The listener flags occurred before the data-bearing frames. The original hashes agree with the private listener summaries.

Each public `stream.raw` contains **only the original data-bearing reply frames** in wire order. Both are 322,336 bytes with SHA-256 `ec5e6be960d899fb785e2fc003fc24224226ddc0df7eb307b4d2804d7d0f93a9`. Transport checksums, lengths and group ordering were checked. Each of 16 groups contains 341 records with 48 payload bytes and one with 16. The decoder inserts 65,536 FF bytes at file offsets `08000–17FFF` between the first `8000` bytes of payload and the remainder. No reference bytes are copied into a missing data block.

The public files exclude requests, setup, authentication traffic, personal paths, absolute timestamps and unit-specific metadata. They are unsuitable for reproducing a login or inferring session startup. Each CSV retains the first and last PC receive-chunk time for every data frame, in microseconds relative to the first frame. Offsets refer to its sanitized stream. USB buffering limits timing accuracy. The two CSVs are different even though the data frames match.

## Recheck offline

Extract the ZIP and run `python verify_captures.py` with Python 3.9 or newer. This parses both published files, checks every frame and its timing index, and compares each complete reconstruction with the BIN. You can also load either `stream.raw` in 59F Lab K-Line 1.1's offline review. No ID handshake is included in the sanitized file.

To include the original captures and two dump entries locally, run `python verify_captures.py --private "path/to/second spare ecu"`. The optional `--export new-folder` regenerates only the approved response records and relative timing from the two pinned streams. The private archive is excluded from GitHub.
