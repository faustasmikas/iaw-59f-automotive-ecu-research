# Reproduce the extraction

Use Python 3.10+ and GNU binutils for m68k with CPU32 support. The reference run used GNU objdump 2.44. The parser depends on GNU disassembly syntax. Work inside a separate copy of this source directory. Use the original uncompressed 262144-byte binary named `rom`. The loader checks the exact SHA-256. No access to an ECU is needed.

For the optional XDF audit, put the original attachments and the uncompressed contents of the reports archive together in a flat subdirectory named `inputs`. The script only reads XDF XML and hashes files. Omitting that directory skips the audit and manifest.

```sh
m68k-linux-gnu-objdump -b binary -m m68k:cpu32 -D --no-show-raw-insn rom > asm
python3 export.py
python3 check.py
```

The generated files go into a new HW023 subdirectory. The written report and source folder are separate from generated output. The code never writes to the original input. Use `python3 utils.py` for the normalized instruction listing or `python3 trace.py` for the local call scan. The source is specific to this software version. Manual register traces, source assignments, default locations, labels and provisional record extents are encoded in maps.py and export.py. check.py independently reads exported XML and CSV files and rechecks them against the bytes. It cannot certify the manual interpretation or discover unresolved targets.
