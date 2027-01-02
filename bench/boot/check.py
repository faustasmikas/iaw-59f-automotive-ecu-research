"""Read-only comparison for the archived 59F.M3 HW303 1808-0MZ boot layout.

The optional second input is another 328 KiB read or a separate 2 KiB array.
Never prints the unit's identification record, mileage, or candidate bytes.
"""
import argparse
from hashlib import sha256
from pathlib import Path
import struct
import sys

FLASH = 0x50000
CANDIDATE = 0x800
TOTAL = 0x52000
REFERENCE = "ad68c91d457697eb28afed0b93ad3a13a827a35f4dae95cc48202dbfd5857aa6"
FIRST_BOOT = "c136fa574b9565c508a5b218c367b355587d6daef9433e5b9ebcadbfbf0a9a67"


def load(path, sizes):
    with path.open('rb') as stream:
        data = stream.read(TOTAL + 1)
    if len(data) not in sizes:
        raise ValueError(f"Expected byte length in {sizes}")
    return data


def inspect(data):
    if len(data) != TOTAL:
        raise ValueError("Expected 335872 bytes")
    flash, tail = data[:FLASH], data[FLASH:]
    if sha256(flash).hexdigest() != REFERENCE:
        raise ValueError("First 320 KiB differ from the 1808 spare. Layout unverified.")
    value = (sum(flash[:0x8000]) + sum(flash[0x18000:])) & 65535
    for offset, fmt in ((0x47F86, '>HH'), (0x47FB0, '<HH')):
        if struct.unpack_from(fmt, flash, offset) != (value, value ^ 65535):
            raise ValueError(f"Unexpected checksum pair at {offset:05X}")
    record = tail[0x50:0x50+61]
    fields = (flash[0x47FA4:0x47FAC].ljust(11), flash[0x47FB8:0x47FC3],
              flash[0x47F96:0x47F9D].ljust(11), flash[0x47FC8:0x47FCD].ljust(6),
              flash[0x47F8D:0x47F92])
    matched = (record[:11], record[11:22], record[23:34], record[36:42], record[42:47]) == fields
    return {
        "Original boot file matches first recording": sha256(data).hexdigest() == FIRST_BOOT,
        "Flash checksum and inverse": f"{value:04X} / {value ^ 65535:04X}",
        "ID fields match flash": matched,
        "Non-FF bytes in first 2 KiB of extension": sum(x != 255 for x in tail[:CANDIDATE]),
        "Non-FF bytes in final 6 KiB": sum(x != 255 for x in tail[CANDIDATE:]),
        "Trailing FF bytes in extension": len(tail) - len(tail.rstrip(b'\xff')),
    }


def compare(data, other):
    if len(data) != TOTAL or len(other) not in (TOTAL, CANDIDATE):
        raise ValueError("Comparison requires another boot file or 2048-byte read")
    if len(other) == CANDIDATE:
        return {"2 KiB candidate": sum(x != y for x, y in zip(data[FLASH:FLASH+CANDIDATE], other))}
    return {name: sum(x != y for x, y in zip(data[i:j], other[i:j]))
            for name, i, j in (("Flash export", 0, FLASH),
                               ("2 KiB candidate", FLASH, FLASH+CANDIDATE),
                               ("Final 6 KiB", FLASH+CANDIDATE, TOTAL))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("boot", type=Path)
    parser.add_argument("other", nargs="?", type=Path)
    args = parser.parse_args()
    data = load(args.boot, (TOTAL,))
    for label, value in inspect(data).items():
        print(f"{label} = {value}")
    if args.other:
        for label, count in compare(data, load(args.other, (TOTAL, CANDIDATE))).items():
            print(f"{label} differing bytes = {count}")
    print("File comparison only. Physical EEPROM coverage and writes remain unverified.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        sys.exit(f"Stopped. {exc}")
