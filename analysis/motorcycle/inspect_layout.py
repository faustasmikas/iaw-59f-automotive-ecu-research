"""Read-only local file check. No serial traffic, extraction, padding or conversion."""

import argparse
import hashlib
from pathlib import Path


def inspect(data):
    n = len(data)
    report = [
        f"Bytes {n} (0x{n:X}), {n / 1024:g} KiB",
        "SHA-256 " + hashlib.sha256(data).hexdigest(),
    ]
    # Test BOTH positions regardless of length. Use corroborating data from distant regions.
    for shift in (0, 0x4000):
        desc = f"Application at 0x{shift:05X}"
        if not data.startswith(bytes.fromhex("FA 01 04 80"), shift):
            report.append(desc + " / expected vector absent")
            continue
        hw = 0x43FB8 + shift
        marker = 0x44016 + shift
        family = []
        if data.startswith(b"IAW59FHW", hw):
            family.append("59F hardware field")
        if data.startswith(b"IAW5AMHW", hw):
            family.append("5AM hardware field")
        if data.startswith(b"5AM X0000", marker):
            family.append("5AM marker")
        gap = data[shift + 0x4000 : shift + 0x14000]
        if len(gap) != 65536:
            label = "truncated"
        elif gap == bytes(65536):
            label = "all 00"
        elif gap == b"\xff" * 65536:
            label = "all FF"
        else:
            label = "mixed"
        report.append(desc + " / 64 KiB interval " + label)
        if not family:
            report.append("Vector alone is inconclusive")
            continue
        report.append("Landmarks / " + ", ".join(family))
        if n != 0x4C000 + shift:
            report.append("Nonstandard length for these landmarks. Layout unresolved.")
        elif label in ("all 00", "all FF"):
            report.append(f"Candidate {n // 1024} KiB layout. File positions only.")
        else:
            report.append("Interval differs from the studied layouts. Layout unresolved.")
    if n == 0x40000:
        if data.startswith(b"59M @0107", 0x38012):
            report.append("59M marker at 0x38012")
        if data.startswith(b"IAW59FHW", 0x3FFC0):
            report.append("59F hardware field at 0x3FFC0")
    report.append("Size and markers do not verify ECU identity, coverage or write compatibility.")
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("file", type=Path)
    print(*inspect(cli.parse_args().file.read_bytes()), sep="\n")
