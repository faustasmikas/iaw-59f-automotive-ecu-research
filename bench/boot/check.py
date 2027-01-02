"""Read-only comparison for the archived 59F.M3 HW303 1808-0MZ boot layout.

Use a known pre-write read first. The optional second input is another
328 KiB read or a separate 2 KiB array. Exit 2 means the files differ.
Exit 1 includes an unsuitable first file. No memory writes or ECU access.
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
SECOND_BOOT = "f539ca4d12c63d0cd0ba7dc372fc1d55140fc9160bd998c274ee3aa7c4a0b532"
INCOMPLETE = "1fb5b445b8ab4c904784d91d08312d19a3dbf32dfa30720f657403193961036a"
FILE_LABELS = {
    FIRST_BOOT: "ECU1 original scans 1-3",
    SECOND_BOOT: "ECU2 scans 1-2",
    INCOMPLETE: "Incomplete scan 4 file supplied under both ECU labels",
}
RANGES = ((0, 0x4000), (0x4000, 0x8000), (0x18000, 0x48000), (0x48000, FLASH))
PAIRS = ((0x47F86, '>HH'), (0x47FB0, '<HH'))


def load(path, sizes):
    with path.open('rb') as stream:
        data = stream.read(TOTAL + 1)
    if len(data) not in sizes:
        raise ValueError(f"Expected byte length in {sizes}")
    return data


def flash_warnings(data):
    """Flag missing ranges in either input, excluding the expected FF gap."""
    if len(data) != TOTAL:
        raise ValueError("Expected 335872 bytes")
    issues = []
    for start, end in RANGES:
        if data.count(b'\xff', start, end) == end - start:
            issues.append(f"{start:05X}-{end-1:05X} contains only FF")
    for offset, _ in PAIRS:
        if data[offset:offset+4] == b'\xff' * 4:
            issues.append(f"checksum pair at {offset:05X} is all FF")
    return issues


def inspect(data):
    issues = flash_warnings(data)
    if issues:
        raise ValueError("Incomplete flash for this layout. " + ". ".join(issues))
    flash, tail = data[:FLASH], data[FLASH:]
    if sha256(flash).hexdigest() != REFERENCE:
        raise ValueError("First 320 KiB differ from the 1808 spare. Layout unverified.")
    value = (sum(flash[:0x8000]) + sum(flash[0x18000:])) & 65535
    for offset, fmt in PAIRS:
        if struct.unpack_from(fmt, flash, offset) != (value, value ^ 65535):
            raise ValueError(f"Unexpected checksum pair at {offset:05X}")
    record = tail[0x50:0x50+61]
    fields = (flash[0x47FA4:0x47FAC].ljust(11), flash[0x47FB8:0x47FC3],
              flash[0x47F96:0x47F9D].ljust(11), flash[0x47FC8:0x47FCD].ljust(6),
              flash[0x47F8D:0x47F92])
    matched = (record[:11], record[11:22], record[23:34], record[36:42], record[42:47]) == fields
    return {
        "Exact 328 KiB file match": FILE_LABELS.get(sha256(data).hexdigest(), "No known baseline"),
        "Flash checksum and inverse": f"{value:04X} / {value ^ 65535:04X}",
        "ID fields match flash": matched,
        "Non-FF bytes in first 2 KiB of extension": sum(x != 255 for x in tail[:CANDIDATE]),
        "Non-FF bytes in final 6 KiB": sum(x != 255 for x in tail[CANDIDATE:]),
        "Trailing FF bytes in extension": len(tail) - len(tail.rstrip(b'\xff')),
    }


def sparse_extension(data):
    """Observed file pattern, not a physical EEPROM size or erase diagnosis."""
    return len(data) == TOTAL and data[FLASH+160:].count(255) == TOTAL-FLASH-160


def check_reference(data):
    report = inspect(data)
    if sparse_extension(data):
        raise ValueError("Flash matches, but the extension contains only FF after its first "
                         "160 bytes. Use this file only as a comparison input, not a backup reference.")
    if not report["ID fields match flash"]:
        raise ValueError("Extension ID differs from flash. Choose a matching reference.")
    return report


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
    print("First input only")
    for label, value in check_reference(data).items():
        print(f"{label} = {value}")
    changed = False
    if args.other:
        other = load(args.other, (TOTAL, CANDIDATE))
        counts = compare(data, other)
        changed = any(counts.values())
        print(f"Second input ({len(other)} bytes) compared with the first")
        for label, count in counts.items():
            print(f"{label} differing bytes = {count}")
        print(f"Total differing bytes = {sum(counts.values())}")
        if len(other) == TOTAL:
            match = FILE_LABELS.get(sha256(other).hexdigest())
            if match:
                print(f"Second input exact 328 KiB file match = {match}")
            issues = flash_warnings(other)
            if issues:
                print("STOP. Second input has incomplete flash for this layout. Do not write it.")
                for issue in issues:
                    print(issue)
            elif counts["Flash export"]:
                print("Second flash differs. First input checksum results do not apply.")
            if sparse_extension(other):
                print("WARNING. Second extension contains only FF after its first 160 bytes. "
                      "Keep it separate from backup references.")
    print("File comparison only. Physical EEPROM coverage and writes remain unverified.")
    return 2 if changed else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError) as exc:
        sys.exit(f"Stopped. {exc}")
