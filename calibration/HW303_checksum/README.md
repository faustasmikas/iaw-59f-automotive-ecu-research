# IAW 59F HW303 calibration checksum comparison

For the two **320 KiB 1808-0MZ** spares, use the separate [offline checksum corrector](../Checksum1808/README.md). The 304 KiB comparison below cannot repair those exports.

**Later 320 KiB result.** The [FGTech spare read](../../bench/1808-0MZ-fgtech.md#checksum-result) matches the proposed range sum `7214` with both mirrored fields and both complements. The prefix contributes `7752`. Use the [1808 read-only verifier](../HW303_1808/verify.py) or [1808 explorer](../HW303_1808/Explorer.html) on the intact image. The original tools below remain 304 KiB only.

**Experimental, read-only.** The current evidence supports a relative calculation for an edit of one known-good file. It does not establish a universal absolute checksum or prove that a particular file can be flashed. The 1812 examples came from installers. The initial study predated the 1808 spare read. No independently corrected 59F edit is available.

## Use

Open [HW303_checksum.html](HW303_checksum.html) in a browser. Choose one unmodified 304 KiB BIN to inspect the two checksum copies and their complements. For a prediction, choose a second BIN made by editing that exact original. The files are processed on your computer. The page makes no network requests and writes no files.

The Python 3.8+ alternative uses only the standard library. Run either command from this folder.

```text
python hw303_checksum.py original.bin
python hw303_checksum.py original.bin edited.bin
```

The Python command prints JSON. A successful command means that the calculation ran. Read the field consistency and comparison results separately. An unsupported input or incompatible comparison returns exit status 2.

## Evidence and assumptions

A related IAW 59F.M1 HW304 image and three mixed-ID working files contain a routine that adds unsigned bytes to a 16-bit accumulator. The routine processes 64-byte chunks, skips an intervening region and compares the accumulated word with a stored value. The relevant comparison is absent from the four packaged 1812 HW303 images. They share the same program region, so the four files do not provide four independent implementations of the algorithm. The working files also share code.

The inferred memory ranges are 0x00000–0x07FFF and 0x18000–0x4FFFF. The 304 KiB file layout is consistent with the first file byte mapping to ECU address 0x04000. That leaves the first 16 KiB outside the file. The visible sum uses file offsets 0x00000–0x03FFF and 0x14000–0x4BFFF inclusive, with the low 16 bits retained. The excluded gap is zero-filled in all four 1812 examples.

The value at file offset 0x43FB0 is read little-endian. Its one's complement follows at 0x43FB2. The same value and complement appear in big-endian order at 0x43F86 and 0x43F88. A value and its complement always have the same combined byte sum. These pairs can agree even if the calibration has changed since they were written.

| Installer reference | Visible sum | Stored word | Stored minus visible | Using the M3 remainder |
|---|---:|---:|---:|---:|
| M2 1812-0F5 | 6FA3 | E6F5 | 7752 | 041A |
| M3 1812-0MZ | 8641 | 1AB8 | 9477 | 1AB8 |
| M5 1812-0YZ | 61C5 | F63E | 9479 | F63C |
| M7 1812-0YZ | 61C7 | F63E | 9477 | F63E |

All values are hexadecimal modulo 65536. The M3 row is a self-comparison. M7 agrees with the M3 assumption. M5 and M7 differ only by a model digit at 0x43FCC that changes the byte sum by two. They have identical stored words and identical calibration data. The M2 difference remains unexplained. No universal remainder is justified. A remainder could include omitted bytes, changes made after checksum calculation or another difference in the original algorithm.

## Relative calculation

The two-file mode checks length, hardware and model family, the original's mirrored fields, the expected empty gap and identical bytes before 0x44000 except the two field pairs. It expects two copies of the same image. All changes in the tail contribute, including any non-map data there. The tool does not classify an edit as safe.

```text
change    = sum(edited[0x44000:]) - sum(original[0x44000:])
candidate = (original_stored_word + change) modulo 65536
```

This cancels any **unchanged** contribution from data outside the file. It assumes the original checksum was correct and the same additive rule applies. A one-byte increase of 1 in an M3 map takes the estimate from 0x1AB8 to 0x1AB9. This is a simulated arithmetic test. Different edits can have the same sum.

The supplied motorcycle utility uses a separate 16-bit byte sum for a 320 KiB programming transfer. Its input length, range and purpose differ. The tool here does not implement that protocol, modify a BIN or communicate with an ECU.

## Validation

Both implementations reproduced the field and sum values for all four installer references. Tests included a single-byte increase, an incompatible comparison, a corrupt original field and incorrect length. The Python implementation also passed decrement, cancelling edits and wraparound checks. The browser controls were tested at desktop and mobile widths.

The most useful next evidence would be one untouched HW303 read plus a second copy with one documented calibration edit and the checksum independently calculated by a known-compatible tool. That would test the relative formula for the actual firmware without a trial flash. A second edit affecting a different map would give a stronger check. A physical ECU was not tested.
