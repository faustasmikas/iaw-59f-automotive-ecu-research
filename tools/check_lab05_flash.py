"""Reproduce the 0.5 through 0.8.1 read plan against the five public 304 KiB references.
This is a static consistency check. It cannot establish physical read support.
"""
import csv
import hashlib
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
HEX = bytes.fromhex
SERVICES = HEX("10 2C 21 18 17 14 12 30 31 32 33 01 02 03 04 05 06 07 08 09")
FIELD_LOADS = [
    # Code offset, page-relative source, ID destination offset
    (0x1C074, 0x3FA4, 0), (0x1C0B0, 0x3F96, 23),
    (0x1C0FC, 0x3FC8, 36), (0x1C136, 0x3F8D, 42),
]


def check(value, label):
    if not value:
        raise ValueError(label)


def rows(path):
    with (ROOT / path).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def inspect(row):
    raw = (ROOT / "firmware" / row["bin_path"]).read_bytes()
    check(len(raw) == 0x4C000 and hashlib.sha256(raw).hexdigest() == row["sha256"], "reference file")
    check(raw[0x1405C:0x14064] == HEX("E6011200 E6021300"), "startup pages")
    entries = [struct.unpack_from("<HI", raw, 0x4E8 + i * 6) for i in range(21)]
    check([x[0] for x in entries[:-1]] == list(SERVICES) and entries[-1] == (255, 0), "service table")
    check(0x23 not in SERVICES and entries[2] == (0x21, 0x2067A), "service 21 dispatch")
    check(raw[0x1C95E:0x1C966] == HEX("E6FD3D00 D48C0400"), "61-byte diagnostic record")
    base = 0xE276 if row["model_field"] == "59FM1" else 0xE278
    for where, src, dest in FIELD_LOADS:
        # Page selector, EXTP and the byte fetch, followed by the RAM destination.
        prefix = HEX("E6F9") + struct.pack("<H", src) + HEX("E6F71100 0098 DC47 A929 E6FC")
        want = prefix + struct.pack("<H", base + dest)
        check(raw[where:where + len(want)] == want, f"source and target fields at {where:05X}")
        page = struct.unpack_from("<H", raw, where + 6)[0]
        address = (page << 14) + src
        check(address - 0x4000 == 0x40000 + src, "page to file projection")
    h = raw[0x43F80:0x43FD0]
    check(h[18:22] == h[32:36] == HEX("AA55CC33"), "header markers")
    for start, n, field in [(22, 10, "software_text"), (36, 11, "part_text"),
                            (56, 11, "hardware_field"), (72, 6, "model_field")]:
        check(h[start:start + n] == row[field].encode("ascii").ljust(n), field)
    check(h[22:32] != b"18080MZ   ", "unexpected target reference")
    return raw


def compare_coverage(images):
    """Count varying file offsets, once each, including bytes outside the proposed read."""
    reader = ROOT / "lab/0.5/source/flash.go"
    for version in ("0.6", "0.7", "0.8", "0.8.1"):
        check(reader.read_bytes() == (ROOT / f"lab/{version}/source/flash.go").read_bytes(),
              f"the diagnostic flash implementation differs in {version}")
    # File offsets under the proposed projection. Keep the 48-byte gap out of the header.
    header = range(0x43F80, 0x43FD0)
    calibration = range(0x44000, 0x4B220)
    covered = set(header) | set(calibration)
    ref = images["59FM3"]
    variants = [images[k] for k in ("59FM2", "59FM3", "59FM5", "59FM7")]
    varying = {i for i, values in enumerate(zip(*variants)) if len(set(values)) > 1}
    counts = (len(varying.intersection(header)), len(varying.intersection(calibration)),
              len(varying - covered))
    check(len(covered) == 29296 and counts == (23, 3244, 0), "1812 projected coverage")
    # The different-hardware control tests the assumption that omitted bytes are universal.
    control = images["59FM1"]
    outside = sum(a != b and i not in covered for i, (a, b) in enumerate(zip(ref, control)))
    check(outside == 157570, "M1 to M3 comparison outside the two read ranges")
    print(f"Lab 0.5 through 0.8.1 would represent {len(covered):,} unique file positions in this model.")
    print(f"1812 HW303 varying offsets (header, calibration, outside): {counts}")
    print(f"M1 HW304 control vs M3 HW303 differences outside the proposed read: {outside:,}")


def verify():
    selected = [r for r in rows("firmware/manifest.csv") if r["bin_path"].startswith("59F/304KiB/")]
    images = {r["model_field"]: inspect(r) for r in selected}
    check(len(selected) == 5 and set(images) == {"59FM1", "59FM2", "59FM3", "59FM5", "59FM7"}, "inputs")
    m3 = images["59FM3"]
    check(m3[0x43F8D:0x43F92] == HEX("0D078F1991"), "M3 ISO")
    catalog = rows("calibration/HW303_1812/Parameters.csv")
    occupied = set()
    same = {k: 0 for k in images}
    for obj in catalog:
        lo, hi = int(obj["offset"], 16), int(obj["last_byte"], 16) + 1
        check(0x44000 <= lo < hi <= 0x4B220 and hi - lo == int(obj["bytes"]), obj["offset"])
        check(hashlib.sha256(m3[lo:hi]).hexdigest() == obj["sha256"], obj["offset"])
        check(occupied.isdisjoint(range(lo, hi)), "overlapping catalog entries")
        occupied.update(range(lo, hi))
        for name, image in images.items():
            same[name] += image[lo:hi] == m3[lo:hi]
    check((len(catalog), min(occupied), max(occupied), len(occupied)) ==
          (1441, 0x44026, 0x4B21F, 24594), "catalog limits")
    check(same == {"59FM1": 190, "59FM2": 1381, "59FM3": 1441, "59FM5": 1315, "59FM7": 1315},
          "same-offset control comparison")
    check(0x4B220 - 0x44000 == 29216 == 913 * 32, "window size")
    print("Five layouts checked. All have the four header field sources and no direct 23 in this table.")
    print("1,441 catalog entries cover 24,594 bytes within the 29,216-byte candidate range.")
    print("Equal byte ranges at the 1812 M3 offsets, without assuming matching functions:", same)
    compare_coverage(images)


if __name__ == "__main__":
    verify()
