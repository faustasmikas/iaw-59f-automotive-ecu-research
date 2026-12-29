"""Offline cross-checks for the twelve motorcycle references. Standard library only."""

import argparse
import csv
import hashlib
import io
import re
import struct
from itertools import pairwise
from pathlib import Path

from inspect_layout import inspect

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FW = ROOT / "firmware"
CAL = ROOT / "calibration"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def hx(x):
    return f"{x:05X}"


def single(b, pattern):
    require(b.count(pattern) == 1, "Expected one match for " + pattern[:12].hex())
    return b.index(pattern)


def axis(b, pos, size, order):
    values = struct.unpack_from(f"{order}{size}H", b, pos)
    require(all(y > x for x, y in pairwise(values)), "Nonascending axis " + hx(pos))
    return f"{values[0]}..{values[-1]}"


def call(pos):
    return bytes((0xDA, pos >> 16, pos & 255, (pos >> 8) & 255))


def read_bikes():
    images = {}
    intake = {row["entry"]: row for row in rows(HERE / "intake.csv")}
    require(len(intake) == 17, "Unexpected source count")
    for row in rows(FW / "Motorcycle/inventory.csv"):
        ident = row["entry"]
        b = (FW / row["path"]).read_bytes()
        require(
            hashlib.sha256(b).hexdigest() == row["sha256"] == intake[ident]["sha256"]
            and row["source_member"] == intake[ident]["source_member"]
            and intake[ident]["repository_path"] == "firmware/" + row["path"],
            ident,
        )
        old = row["family"] == "59M"
        size, marker, at, sw = (
            (0x40000, b"59M @0107", 0x38012, 0x3FF9E)
            if old
            else (0x50000, b"5AM X0000", 0x48016, 0x47F96)
        )
        require(len(b) == size == int(row["bytes"]) and b.startswith(marker, at), ident)
        for key, offset, length in [
            ("hardware_text", 34, 16),
            ("model_text", 50, 6),
            ("software_text", 0, 10),
        ]:
            field = b[sw + offset : sw + offset + length].strip(b" \0").decode("ascii")
            require(row[key] == field, ident + " " + key)
        if row["part_text"]:
            require(b[sw + 14 : sw + 26].strip().decode() == row["part_text"], ident + " part")
        images[ident] = b
    require(len(images) == 12 and len(set(images.values())) == 12, "Motorcycle inventory")
    photo = (ROOT / "wiring/IAW_59F_5AF_bench_pins.png").read_bytes()
    require(hashlib.sha256(photo).hexdigest() == intake["M14"]["sha256"], "Photo hash")
    return images


def check_59m(ident, bike, fiat):
    # The 250-byte block was previously checked against the ST4s file by the HW023 project.
    pattern = fiat[0xB984 : 0xB984 + 250]
    helper = single(bike[:0x30000], pattern)
    require(bike[0x36FE6 : 0x36FE6 + 250] == pattern, ident + " second helper copy")
    require(
        bike[:0x4000] == fiat[:0x4000] and bike[0x30000:0x38000] == fiat[0x30000:0x38000],
        ident + " fixed regions",
    )
    axes = []
    for count in (20, 32):
        head = bytes.fromhex("3f3c") + struct.pack(">H", count - 1) + bytes.fromhex("3f2f00064879")
        tail = bytes.fromhex("4eb9") + struct.pack(">I", helper) + b"\x3b\x40"
        hits = list(re.finditer(re.escape(head) + rb".{4}" + re.escape(tail), bike, re.DOTALL))
        require(len(hits) == 1, ident + " axis call")
        pos = hits[0].start()
        (end,) = struct.unpack_from(">I", bike, pos + 10)
        (state,) = struct.unpack_from(">H", bike, pos + 22)
        axes.append((pos + 14, end - count * 2, state))
    (sx, x, rx), (sy, y, ry) = axes
    require(ry == rx + 2, ident + " adjacent coordinates")
    # Immediate 40-byte stride. The first call loads the grid helper into A3.
    prefix = (
        bytes.fromhex("3f3c002845ed") + struct.pack(">H", rx) + bytes.fromhex("3f2a00023f122f3c")
    )
    unsigned = re.search(
        re.escape(prefix)
        + rb"(.{4})"
        + re.escape(b"\x26\x7c" + struct.pack(">I", helper + 94) + b"\x4e\x93"),
        bike,
        re.DOTALL,
    )
    # The second input can also arrive indirectly via (A3). Do not assign units here.
    sp = bytes.fromhex("3f3c00283f2d") + struct.pack(">H", ry)
    signed = re.search(
        re.escape(sp)
        + rb"(?:\x3f\x2d..|\x3f\x13)\x48\x79(.{4})\x4e\xb9"
        + re.escape(struct.pack(">I", helper + 172)),
        bike,
        re.DOTALL,
    )
    require(signed and unsigned, ident + " grid sites")
    return [
        ident,
        hx(helper),
        hx(sx),
        hx(x),
        axis(bike, x, 20, ">"),
        hx(sy),
        hx(y),
        axis(bike, y, 32, ">"),
        hx(unsigned.start()),
        hx(int.from_bytes(unsigned[1], "big")),
        hx(signed.start()),
        hx(int.from_bytes(signed[1], "big")),
        40,
    ]


def signed_copy(b, pos, bias=0):
    # Only normalize jumps to the same relative instruction inside the same function.
    buf = bytearray(b[pos : pos + 276])
    for off in (0x32, 0x46, 0x8E, 0xA0, 0xD4, 0xE2):
        require(buf[off - 2 : off] == b"\xea\x00", "Signed grid jump")
        (addr,) = struct.unpack_from("<H", buf, off)
        require(addr == (pos + bias + off + 4) & 65535, "Unexpected local target")
        struct.pack_into("<H", buf, off, off + 4)
    return bytes(buf)


def exit_target(b, branch):
    require(b[branch - 4 : branch + 1] == bytes.fromhex("66 f3 ff 00 2d"), "Row fraction test")
    dst = branch + 2 + 2 * struct.unpack_from("b", b, branch + 1)[0]
    require(b[dst : dst + 10] == bytes.fromhex("98 60 98 70 98 80 98 90 db 00"), "Epilogue")
    return hx(dst)


def check_5am(ident, b, fiat):
    loc = single(b, fiat[0x35532:0x3556E])
    signed = single(b, fiat[0x3560C : 0x3560C + 44])
    unsigned = single(b, fiat[0x35720 : 0x35720 + 44])
    require(signed_copy(b, signed) == signed_copy(fiat, 0x3560C, 0x4000), ident + " signed grid")
    changes = [i for i in range(210) if b[unsigned + i] != fiat[0x35720 + i]]
    require(changes in ([], [101]), ident + " unsigned grid")
    # Locate the 16-word error scale and verify the endpoint and both follow-on pointers.
    error = single(b, fiat[0x4832C:0x4834C])
    ptr = error - 0x44000 + 32
    immediate = b"\xe6\xfc" + struct.pack("<H", ptr)
    site = single(b, immediate + bytes.fromhex("f0 d7 e0 fe") + call(loc))
    require(
        b[site + 14 : site + 18] == immediate
        and b[site + 26 : site + 30] == b"\xe6\xfc" + struct.pack("<H", ptr + 32)
        and b[site + 20 : site + 24] == b[site + 32 : site + 36]
        and b[site + 20] == 0xDA
        and b[error + 32 : error + 96] == bytes(64),
        ident + " curves",
    )
    # N−1 at the locator, immediate store, then the same RAM pair in a signed grid with 40-byte rows.
    options = {20: [], 32: []}
    for size, uses in options.items():
        locator = b"\xe6\xfe" + struct.pack("<H", size - 1) + call(loc) + b"\xf6\xf4"
        for hit in re.finditer(re.escape(locator), b):
            idx = hit.start()
            base = b.rfind(b"\xe6\xfc", idx - 6, idx)
            if base < 0:
                continue
            start = 0x44000 + struct.unpack_from("<H", b, base + 2)[0] - 2 * size
            uses.append((idx + 4, start, b[idx + 10 : idx + 12]))
    grids = []
    for sx, x, rx in options[20]:
        for sy, y, ry in options[32]:
            pattern = (
                b"\xf2\xfd" + rx + b"\xf2\xfe" + ry + bytes.fromhex("e6 ff 28 00") + call(signed)
            )
            for hit in re.finditer(re.escape(pattern), b):
                start = hit.start() - 4
                if b[start : start + 2] == b"\xe6\xfc":
                    grid = 0x44000 + struct.unpack_from("<H", b, start + 2)[0]
                    grids.append((sx, x, sy, y, grid, start + 16))
    require(grids, ident + " signed grid call")
    sx, x, sy, y, _, _ = grids[0]
    require(all(g[:4] == grids[0][:4] for g in grids), ident + " ambiguous pair")
    calls = " ".join(hx(g[5]) + "@" + hx(g[4]) for g in grids)
    first = grids[0][-1]
    unsigned_calls = []
    for hit in re.finditer(re.escape(b[first - 12 : first] + call(unsigned)), b):
        p = hit.start()
        if b[p - 4 : p - 2] == b"\xe6\xfc":
            base = 0x44000 + struct.unpack_from("<H", b, p - 2)[0]
            unsigned_calls.append(hx(p + 12) + "@" + hx(base))
    require(unsigned_calls, ident + " unsigned grid call")
    return [
        ident,
        hx(loc),
        hx(signed),
        hx(unsigned),
        len(changes),
        exit_target(b, signed + 120),
        exit_target(b, unsigned + 100),
        hx(error),
        hx(site + 8),
        hx(sx),
        hx(x),
        axis(b, x, 20, "<"),
        hx(sy),
        hx(y),
        axis(b, y, 32, "<"),
        40,
        calls,
        " ".join(unsigned_calls),
    ]


def data_scan(fiat, release, bikes, order):
    """Match complete nontrivial objects in calibration regions, never partial sequences."""
    result = []
    counts = {}
    start, stop = (0x38000, 0x3FF80) if order == ">" else (0x48000, 0x50000)
    for row in rows(CAL / release / "Parameters.csv"):
        p, size = int(row["offset"], 16), int(row["bytes"])
        data = fiat[p : p + size]
        width = int(row["format"][1:]) // 8
        cells = [data[i : i + width] for i in range(0, len(data), width)]
        if len(cells) < 8 or len(set(cells)) < 5:
            continue
        require(hashlib.sha256(data).hexdigest() == row["sha256"], row["parameter"])
        group = row["kind"]
        counts[group] = counts.get(group, 0) + 1
        for key, b in bikes.items():
            if len(b) != (0x40000 if order == ">" else 0x50000):
                continue
            hits = []
            j = b.find(data, start, stop)
            while j >= 0:
                if j % width == 0:
                    hits.append(hx(j))
                j = b.find(data, j + 1, stop)
            if hits:
                result.append(
                    [release, hx(p), row["parameter"], group, len(cells), key, " ".join(hits)]
                )
    print(release, counts, "matches across files", len(result))
    return result


def compare_layout(compact, large):
    require(
        compact[0x44006:0x4400E] == b"A05DU31?" and large[0x48006:0x4800E] == b"A05DU33?",
        "Layout pair",
    )
    require(
        compact[0x4000:0x14000] == bytes(65536) and large[0x8000:0x18000] == b"\xff" * 65536,
        "Fill spans",
    )
    result = []
    for a, z in [
        (0, 0x4000),
        (0x4000, 0x14000),
        (0x14000, 0x43F80),
        (0x43F80, 0x44000),
        (0x44000, 0x4C000),
    ]:
        lo, hi = a + 0x4000, z + 0x4000
        delta = [j for j in range(a, z) if compact[j] != large[j + 0x4000]]
        if a != 0x4000:
            require(delta == ([0x4400C, 0x48586] if a == 0x44000 else []), "Layout differences")
        result.append(
            [
                hx(a),
                hx(z - 1),
                hx(lo),
                hx(hi - 1),
                z - a,
                z - a - len(delta),
                len(delta),
                "whole fill span" if len(delta) > 2 else " ".join(map(hx, delta)),
            ]
        )
    return result


def check_punto(fiat):
    require(exit_target(fiat, 0x35684) == exit_target(fiat, 0x35784) == "35716", "Zero Y exit")
    require(
        fiat[0x35744:0x3574E] == bytes.fromhex("a8 21 f0 62 e0 05 08 12 a8 11")
        and fiat[0x35630:0x35632] == b"\xa8\x21"
        and fiat[0x35642:0x35646] == bytes.fromhex("08 12 a8 11"),
        "Adjacent X reads",
    )
    for pos, helper, base in ((0x18CDA, 0x3560C, 0x4440C), (0x3DD16, 0x35720, 0x46BA0)):
        require(
            fiat[pos : pos + 4] == call(helper + 0x4000)
            and b"\xe6\xfc" + struct.pack("<H", base - 0x40000) in fiat[pos - 24 : pos]
            and bytes.fromhex("e6 ff 18 00") in fiat[pos - 24 : pos],
            "Punto lookup " + hx(pos),
        )
    require(
        struct.unpack_from("<H", fiat, 0x4A610)[0] == 9000
        and struct.unpack_from("<H", fiat, 0x4A650)[0] == 6600,
        "Punto upper endpoints",
    )
    for base, a, b in [(0x4440C, 340, 6000), (0x46BA0, 810, 120)]:
        require(struct.unpack_from("<HH", fiat, base + 574) == (a, b), "Punto last column")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate the four evidence CSVs")
    args = parser.parse_args()
    bikes = read_bikes()
    old = (FW / "Earlier_uploads/IAW59F_M3_HW023_3804-ML4_46820323.bin").read_bytes()
    new = (FW / "59F/304KiB/IAW59F_M3_HW303_1812-0MZ_71736339.bin").read_bytes()
    compact = (FW / "5AM/ID_unconfirmed/5AM_ID_unconfirmed.bin").read_bytes()
    check_punto(new)
    for data in [new, compact, *bikes.values()]:
        expected = {0x40000: "59M marker", 0x4C000: "Candidate 304", 0x50000: "Candidate 320"}
        require(
            any(line.startswith(expected[len(data)]) for line in inspect(data)), "File landmarks"
        )
    # Negative controls are temporary byte arrays, never emitted as ECU files.
    for fake in (
        bytes(0x50000),
        bikes["M08"] + bytes(8192),
        new[:-1],
        new[:4] + bytes(len(new) - 4),
    ):
        require(not any(line.startswith("Candidate") for line in inspect(fake)), "False layout")
    require("59F hardware field at 0x3FFC0" in inspect(old), "HW023 marker")
    m = [
        [
            "entry",
            "lookup_block",
            "x_call",
            "x20",
            "x_range",
            "y_call",
            "y32",
            "y_range",
            "unsigned_setup",
            "unsigned_grid",
            "signed_setup",
            "signed_grid",
            "row_bytes",
        ]
    ]
    am = [
        [
            "entry",
            "locator",
            "signed_grid_helper",
            "unsigned_grid_helper",
            "unsigned_byte_differences",
            "signed_exit",
            "unsigned_exit",
            "shared_axis",
            "axis_locator_call",
            "x_call",
            "x20",
            "x_range",
            "y_call",
            "y32",
            "y_range",
            "row_bytes",
            "signed_call_at_base",
            "unsigned_call_at_base",
        ]
    ]
    for key, b in bikes.items():
        if len(b) == 0x40000:
            m.append(check_59m(key, b, old))
        else:
            am.append(check_5am(key, b, new))
    require(len(m) == 5 and len(am) == 9, "Expected four 59M and eight 5AM images")
    # Prior motorcycle XDF addresses transcribed separately from the new archive.
    sources = rows(CAL / "HW023_v2/Evidence/Motorcycle_inputs.csv")
    pairs = rows(HERE / "xdf_checks.csv")
    require(len(pairs) == 8, "Earlier XDF coverage")
    for item in pairs:
        require(
            any(
                src["member_sha256"] == item["prior_xdf_sha256"]
                and src["member"] == item["source_member"]
                for src in sources
            ),
            "XDF origin",
        )
        table = m if item["entry"] == "M07" else am
        result = next(r for r in table[1:] if r[0] == item["entry"])
        raw = result[table[0].index(item["motorcycle_evidence_field"])]
        require(
            item["xdf_offset"] in {s.split("@")[-1] for s in raw.split()},
            "Address mismatch: " + item["xdf_title"],
        )
    matches = [["fiat_release", "offset", "fiat_label", "kind", "cells", "entry", "bike_offsets"]]
    matches += data_scan(old, "HW023_v2", bikes, ">")
    matches += data_scan(new, "HW303_1812", bikes, "<")
    layout = [
        [
            "compact_start",
            "compact_last",
            "large_start",
            "large_last",
            "length",
            "equal_bytes",
            "different_bytes",
            "different_compact_offsets",
        ]
    ]
    layout += compare_layout(compact, bikes["M08"])
    for name, table in [
        ("59M.csv", m),
        ("5AM.csv", am),
        ("layout.csv", layout),
        ("matches.csv", matches),
    ]:
        stream = io.StringIO()
        csv.writer(stream, lineterminator="\n").writerows(table)
        data = stream.getvalue().encode()
        if args.write:
            (HERE / name).write_bytes(data)
        require((HERE / name).read_bytes() == data, "Stale " + name)
    print("Verified 12 image identities, photo, lookup sites, complete objects and file alignment.")


if __name__ == "__main__":
    main()
