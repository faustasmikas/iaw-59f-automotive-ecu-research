# 59F Lab · 1808 checksum corrector 1.0

> **Experimental AI-assisted software.** Offline tests cover the arithmetic and output bytes. No independently corrected edited file, physical write, ECU acceptance or recovery test is available. Preserve verified originals. You are responsible for damage or data loss.

[Download the offline package](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/raw/refs/heads/main/downloads/59F_Checksum_1808_1.0.zip) · [Evidence from both spares](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/blob/main/bench/spare2/README.md) · [Matching research XDF](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/tree/main/calibration/HW303_1808)

## Correct a calibration edit

1. Preserve the two original reads in a separate location. Edit a copy using the matching **IAW 59F.M3 HW303 1808-0MZ, Fiat 55181132, FGTech 320 KiB** definition. Keep the entire 327,680-byte layout.
2. Extract the ZIP and open [Corrector.html](Corrector.html) in a current desktop browser. Choose or drop the edited file. The standalone page uses local file processing and the browser's SHA-256 support. No installation, original selection or connection to an ECU is needed.
3. Check the original and expected pairs. Review the changed ranges and raw hex bytes against your intended edits. The provisional XDF labels cover 1,403 non-overlapping entries and 24,078 bytes. **Outside the project XDF** means the change may affect unidentified data. The final 32 KiB also include support data and padding. Save the JSON report for the full listing.
4. If correction is required, confirm you reviewed the edits and kept a backup. Choose **Save corrected BIN**. The download has a separate `.corrected.bin` name. The tool changes only checksum positions. Reopen that copy and check that its SHA-256 equals the report's output hash and both pairs agree. Already consistent files need no new BIN.

Only changes within `0x48000–0x4FFFF` and the two checksum pairs are supported. The page reconstructs the reference for comparison from the selected program area, the two known original pairs and the embedded 32 KiB reference tail. Its SHA-256 must match the archived BIN. A different program, header, FF gap or software variant fails, even if the filename looks right. Uniform tails are rejected. The 304 KiB 1812 file, HW023 and EEPROM are outside scope. An allowed edit is not evidence that the affected data or tune are valid.

## Calculation

All offsets are inclusive and hexadecimal. The reference file has SHA-256 `ad68c91d457697eb28afed0b93ad3a13a827a35f4dae95cc48202dbfd5857aa6`. The project reference has five matching exports across two spares. Their equality gives one distinct calibration example.

| Property | Reference |
|---|---|
| Sum of unsigned bytes `00000–07FFF`, low 16 bits | `5226` |
| Sum of unsigned bytes `18000–4FFFF`, low 16 bits | `1FEE` |
| Combined sum, inverse | `7214`, `8DEB` |
| `47F86–47F89` big-endian word then inverse | `72 14 8D EB` |
| `47FB0–47FB3` little-endian word then inverse | `14 72 EB 8D` |

Each word and its one's complement always add to 510 when summed as four bytes. Before calculating, the tool sets each pair in memory to `0000` and `FFFF`. This prevents a broken mirror from contaminating the calculation. Independently, the tool adds the change in calibration byte totals to `7214` modulo 65,536. Both methods must agree before it writes both pairs to a new buffer. It then repeats the range sum, checks each word and complement and verifies every other byte is unchanged.

For an offline arithmetic example, a net byte-sum increase of one yields `7215` and `8DEA`. If two edits cancel, the original checksum remains valid. A 16-bit sum can miss corruption. Always compare file hashes and inspect changes separately. The FF interval also sums to zero modulo 65,536, so these identical files cannot prove the ECU's exact gap handling. The formula is inferred from related firmware and observed data. A matching result does not certify a programmer's write or any additional checks.

## Python alternative

Run Python 3.9 or newer in the extracted folder. The supplied original BIN is used for comparison. The first command only reports. The second creates a new file if correction is needed. The output path must be unused. Use `--original PATH` for a separate, byte-identical reference.

```sh
python checksum.py edited.bin
python checksum.py edited.bin --out edited.corrected.bin
python checksum.py edited.corrected.bin
python test_checksum.py
```

The CLI prints a JSON report. Exit 0 means no change was needed or the new file was written and reread. Exit 2 during inspection means correction is needed. Invalid data or file errors stop processing. No COM port or programming service is used.

The ZIP includes the standalone HTML with its source, Python code, tests, reference BIN and SHA-256 manifest. The [repository verification guide](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/blob/main/docs/verification.md) covers the template, reproducible build and headless browser checks.
