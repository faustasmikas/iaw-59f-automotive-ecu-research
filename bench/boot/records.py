"""Read-only record audit for Fiat 59F.M3 HW303 1808-0MZ. Python 3.9+.

No hardware or network access. The first 168 bytes and the final state
record are outside the ordinary 25-record checks. See eeprom.md for scope.
"""
import argparse
import csv
import hashlib
from pathlib import Path
import struct
import sys
from typing import NamedTuple

FLASH = 0x50000
BOOT = 0x52000
ARRAY = 0x800
REFERENCE = "ad68c91d457697eb28afed0b93ad3a13a827a35f4dae95cc48202dbfd5857aa6"
# Calls to 39F3E in order of their destination in the 1808-0MZ image.
CALLS = (
    0x194CA, 0x19C52, 0x19D32, 0x19D96, 0x1BC36, 0x1FF8C,
    0x264EE, 0x26532, 0x28594, 0x28962, 0x2B79E, 0x2BFCA,
    0x2C860, 0x2C98E, 0x2C942, 0x2C9B8, 0x2C9F2, 0x2DA2E,
    0x300C8, 0x31B3A, 0x337C4, 0x36848, 0x376DA, 0x386B0, 0x3EAD0,
)
# Payload bytes only. Each is followed immediately by one little-endian word.
LENGTHS = (336, 130, 296, 6, 22, 2, 2, 34, 4, 4, 6, 6, 2, 34,
           100, 16, 2, 78, 4, 6, 34, 4, 96, 2, 4)
RAM_BASE = 0xE226


class Record(NamedTuple):
    start: int
    end: int  # exclusive, including check word
    call: int


def layout():
    offset = 0xA8
    for call, length in zip(CALLS, LENGTHS):
        yield Record(offset, offset + length + 2, call)
        offset += length + 2


def words(data):
    return struct.unpack(f"<{len(data) // 2}H", data)


def read(path):
    with Path(path).open("rb") as stream:
        return parse(stream.read(BOOT + 1))


def parse(data):
    if len(data) == ARRAY:
        return data, None
    if len(data) != BOOT:
        raise ValueError("Expected a 335872-byte boot export or a 2048-byte candidate")
    return data[FLASH:FLASH + ARRAY], data[:FLASH]


def reference(flash):
    return flash is not None and hashlib.sha256(flash).hexdigest() == REFERENCE


def status(block):
    if not block or len(block) % 2:
        raise ValueError("Expected a non-empty word-aligned record")
    if block == b"\xff" * len(block):
        return "all FF"
    return "pass" if sum(words(block)) & 0xFFFF == 0x55AA else "mismatch"


def audit(array):
    if len(array) != ARRAY:
        raise ValueError("Expected a 2048-byte candidate")
    return [(r, status(array[r.start:r.end])) for r in layout()]


def grids(array, flash):
    """Only decode grids with the matching calibration axes and valid records."""
    if not reference(flash):
        raise ValueError("Grid axes require a boot file with the exact reference flash")
    if any(result != "pass" for _, result in audit(array)):
        raise ValueError("Grid export withheld because the record checks failed")
    for name, start, axis, rows, columns, signed in (
        ("coolant_factor", 0x0E8, 0x480D8, 9, 0x480C8, False),
        ("rpm_factor", 0x178, 0x480B8, 8, 0x480C8, False),
        ("signed_grid", 0x1FA, 0x4A23C, 8, 0x4A24C, True),
    ):
        row_values = words(flash[axis:axis+2*rows])
        col_values = words(flash[columns:columns+16])
        for y, row in enumerate(row_values):
            for x, pressure in enumerate(col_values):
                pos = start + y*16 + x*2
                val = int.from_bytes(array[pos:pos+2], "little", signed=signed)
                yield (name, f"{pos:03X}", row-40 if rows == 9 else row,
                       "degC" if rows == 9 else "rpm", pressure, val,
                       "" if signed else f"{(val-40000)/400:.4f}")


def report(array, flash):
    results = audit(array)
    passed = sum(s == "pass" for _, s in results)
    print("59F.M3 HW303 1808-0MZ | offline record audit")
    if flash is None:
        print("Bare 2 KiB input. Layout assumed. ECU and software unverified.")
    elif reference(flash):
        print("320 KiB prefix matches the project flash.")
    else:
        print("WARNING - flash differs or is incomplete. Layout unverified.")
    print("EEPROM interval  ST10 call   Result")
    for r, state in results:
        print(f"{r.start:03X}-{r.end-1:03X}          {r.call:05X}       {state}")
    print(f"{passed}/{len(results)} ordinary record checks passed (0A8-5A7).")
    print("Separate state record 5A8-5B5, observed word sum "
          f"{sum(words(array[0x5A8:0x5B6])) & 65535:04X} (unscored).")
    print("No check of 000-0A7, 5B6-7FF, identity, physical coverage or write safety.")
    return 0 if passed == len(results) and (flash is None or reference(flash)) else 2


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--grids", action="store_true", help="print 200 cells as CSV")
    opts = parser.parse_args(args)
    try:
        array, flash = read(opts.input)
        if opts.grids:
            rows = list(grids(array, flash))
            writer = csv.writer(sys.stdout, lineterminator="\n")
            writer.writerow(("table", "offset_hex", "row", "row_unit", "MAP_raw",
                             "value", "stored_deviation_from_40000_pct"))
            writer.writerows(rows)
            return 0
        return report(array, flash)
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
