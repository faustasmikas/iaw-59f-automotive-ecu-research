"""Offline repository consistency checks. Python 3.9+ standard library."""
from collections import Counter
import csv
import hashlib
import io
from pathlib import Path, PurePosixPath
import re
from urllib.parse import unquote
import xml.etree.ElementTree as ET
import zipfile

import pack_spare2

ROOT = Path(__file__).resolve().parents[1]
COUNTS = Counter()


def check(ok, label):
    if not ok:
        raise SystemExit(f"Check failed: {label}")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_csv(path):
    with (ROOT / path).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def check_manifest(folder):
    base = ROOT / folder
    for line in (base / "SHA256SUMS.txt").read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        expected, file = line.split(maxsplit=1)
        p = (base / file.lstrip("*")).resolve()
        check(base in p.parents, file)
        check(digest(p.read_bytes()) == expected, p)
        COUNTS["manifest hashes"] += 1


def check_zip(path, data, depth=0):
    check(depth < 3, path)
    members = {}
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        check(archive.testzip() is None, path)
        for info in archive.infolist():
            if info.is_dir():
                continue
            p = PurePosixPath(info.filename)
            check(not p.is_absolute() and ".." not in p.parts, p)
            check(info.filename not in members, p)
            raw = archive.read(info)
            members[info.filename] = digest(raw)
            if raw[:4] == b"PK\x03\x04":
                check(p.name == "Inputs.zip", p)
                check_zip(str(p), raw, depth + 1)
            if raw[:2] == b"MZ" or raw[:4] == b"\x7fELF" or p.suffix.lower() == ".exe":
                binaries = ({"59F-KLine-Windows-x64.exe", "59F-KLine-linux-amd64"}
                            if path in {"59F_Lab_KLine_1.0.zip","59F_Lab_KLine_1.1.zip"} else
                            {"59FLab-Windows-x64.exe", "59FLab-linux-amd64"})
                check(path.startswith("59F_Lab_") and p.name in binaries, p)
                COUNTS["Lab binaries"] += 1
            check(p.suffix.lower() not in {
                ".dll", ".ddl", ".msi", ".sys", ".inf", ".ept", ".cab",
                ".rar", ".tgz", ".hex", ".com", ".bat", ".pyc"
            }, p)
            if p.suffix.lower() == ".bin":
                check(members[info.filename] in firmware, p)
            if p.name == "SHA256SUMS.txt" and path.startswith("59F_Lab_"):
                for entry in raw.decode("utf-8-sig").splitlines():
                    if not entry.strip():
                        continue
                    sha, name = entry.split(maxsplit=1)
                    check(digest(archive.read(str(p.parent / name.lstrip("*")))) == sha, name)
            COUNTS["archive entries"] += 1
    return members


def check_lab(path, entries, version):
    """Match the packaged source, guide and notices against the release directory."""
    root = ROOT / "lab" / version
    source = {p.relative_to(root).as_posix(): digest(p.read_bytes())
              for p in root.rglob("*") if p.is_file() and p.suffix in
              {".md", ".go", ".mod", ".html", ".js", ".txt", ".py", ".ino", ".h"}}
    stem = "59F-KLine" if version.startswith("KLine_") else "59FLab"
    programs = {stem + "-Windows-x64.exe": b"MZ", stem + "-linux-amd64": b"\x7fELF"}
    prefix = f"59F_Lab_{version}/"
    expected = set(source) | set(programs)
    check(set(entries) == {prefix + f for f in expected | {"SHA256SUMS.txt"}}, path)
    for name, sha in source.items():
        check(entries[prefix + name] == sha, name)
    with zipfile.ZipFile(path) as archive:
        manifest = archive.read(prefix + "SHA256SUMS.txt").decode().splitlines()
        check(manifest == [entries[prefix + name] + "  " + name for name in sorted(expected)],
              f"Lab {version} manifest coverage")
        for name, sig in programs.items():
            check(archive.read(prefix + name).startswith(sig), name)
    COUNTS[f"Lab {version} source and documentation matches"] = len(source)


def check_bench_identity():
    """Compare only public identification fields. No session log or serial port."""
    root = ROOT / "firmware"
    iso = bytes.fromhex("0D 07 8F 19 91")
    # First 42 record bytes in the bench report, including versions and padding.
    fields = b"55181132   IAW59FHW303\x00" + b"18080MZ    \x00\x0059FM3 "
    check(len(fields) == 42, "1808 public ID length")
    m3 = (root / "59F/304KiB/IAW59F_M3_HW303_1812-0MZ_71736339.bin").read_bytes()
    check(m3[0x43F8D:0x43F92] == iso and m3[0x43F96:0x43F9D] == b"18120MZ"
          and m3[0x43FA4:0x43FAC] == b"71736339", "1812 ISO match with different software")
    # 1812 diagnostic service entries and the candidate Mode 01 support mask.
    check(m3[0x4FA:0x500] == bytes.fromhex("18 00 9A 0B 02 00")
          and m3[0x52A:0x530] == bytes.fromhex("01 00 16 23 02 00")
          and m3[0x48662:0x48666] == bytes.fromhex("BE 3E B8 11"),
          "1812 diagnostic reference offsets")
    for name in ("Tuning2", "v55", "New500_update"):
        image = (root / "Mixed_ID" / f"mrtrasf_{name}_mixed.bin").read_bytes()
        block = image[0x43FD0:0x43FD0 + 47]
        check(image[0x43F96:0x43F9D] == b"18120YZ", name + " primary software")
        check(block[42:] == bytes.fromhex("0D 07 9B 01 85") != iso, name + " secondary ISO")
        if name == "New500_update":
            check(block[:11] == fields[:11] and block[23:34] == fields[23:34]
                  and block[11:22] != fields[11:22], name + " secondary hardware conflict")
        else:
            check(block[:44] == fields + iso[:2], name + " partial secondary ID match")
    spare = (root / "59F/320KiB/IAW59F_M3_HW303_1808-0MZ_55181132.bin").read_bytes()
    check(len(spare) == 0x50000 and spare[0x47F8D:0x47F92] == iso
          and spare[0x47F96:0x47F9D] == b"18080MZ" and spare[0x47FA4:0x47FAC] == b"55181132"
          and spare[0x47FB8:0x47FC3] == b"IAW59FHW303" and spare[0x47FC8:0x47FCD] == b"59FM3"
          and spare[0x8000:0x18000] == b"\xff"*0x10000, "FGTech spare identity and layout")
    check((sum(spare[:0x8000])+sum(spare[0x18000:])) & 65535 == 0x7214
          and spare[0x47F86:0x47F8A] == bytes.fromhex("72 14 8D EB")
          and spare[0x47FB0:0x47FB4] == bytes.fromhex("14 72 EB 8D"), "FGTech range sum")
    COUNTS["bench identity comparisons"] = 5


for directory in ("downloads", "firmware", "calibration/HW303_1812", "calibration/HW023_v2"):
    check_manifest(directory)
firmware = set()
inventory = read_csv("firmware/manifest.csv")
for row in inventory:
    raw = (ROOT / "firmware" / row["bin_path"]).read_bytes()
    check(int(row["bytes"]) == len(raw) and row["sha256"] == digest(raw), row["bin_path"])
    firmware.add(digest(raw))
check(len(inventory) == len(firmware) == 35, "firmware inventory")
check_bench_identity()
COUNTS["firmware images"] = len(firmware)
check({p.relative_to(ROOT / "firmware").as_posix() for p in (ROOT / "firmware").rglob("*.bin")}
      == {r["bin_path"] for r in inventory}, "all BINs indexed")
check((pack_spare2.LAB / "Corrector.html").read_bytes() == pack_spare2.page(), "1808 checksum page")
check(next(row["source_count"] for row in inventory if row["sha256"] == pack_spare2.ORIGINAL) == "11",
      "five 320 KiB exports plus six identical flash prefixes across two ECU sets")
for p in (ROOT / "downloads").glob("*.zip"):
    entries = check_zip(p.name, p.read_bytes())
    if p.stem in pack_spare2.PACKAGES:
        expected = {key: digest(value) for key, value in pack_spare2.entries(p.stem).items()}
        check(entries == expected, p.name)
        COUNTS["1808 comparison and checksum packages"] += 1
    if p.name == "IAW59F_M3_HW303_1808-0MZ_research.zip":
        stem = "IAW59F_M3_HW303_1808-0MZ"
        folder = ROOT / "calibration/HW303_1808"
        files = [folder / n for n in ("README.md", "verify.py", "Explorer.html",
                                       "Crosswalk.csv", stem+".xdf")]
        files.append(ROOT / "firmware/59F/320KiB" / (stem+"_55181132.bin"))
        expected = {stem+"/"+f.name:digest(f.read_bytes()) for f in files}
        manifest = "".join(f"{digest(f.read_bytes())}  {f.name}\n" for f in sorted(files,key=lambda x:x.name))
        expected[stem+"/SHA256SUMS.txt"] = digest(manifest.encode())
        check(entries == expected, "1808 package files and manifest")
        COUNTS["1808 spare packages"] += 1
    COUNTS["archives"] += 1
    if p.name in {"59F_Lab_0.4.zip", "59F_Lab_0.5.zip", "59F_Lab_0.6.zip", "59F_Lab_0.7.zip", "59F_Lab_0.8.zip", "59F_Lab_0.8.1.zip", "59F_Lab_0.9.zip", "59F_Lab_0.10.zip", "59F_Lab_0.11.zip", "59F_Lab_KLine_1.0.zip", "59F_Lab_KLine_1.1.zip"}:
        check_lab(p, entries, p.stem.removeprefix("59F_Lab_"))
    if p.name == "59F_B29_RX_1.0.zip":
        from pack_b29 import package as b29_package
        check(p.read_bytes() == b29_package(), "B29 sketch matches Lab decoder and wiring guide")
        COUNTS["B29 bench packages"] += 1
    if p.name == "59F_CAN_1.2.zip":
        from pack_can import package as can_package
        check(p.read_bytes() == can_package(), "CAN study package matches DBC, guides, checker and examples")
        COUNTS["CAN study packages"] += 1
    if p.name == "59F_KWP_ID_1.0.zip":
        from pack_kwp_id import package
        check(p.read_bytes() == package(), "KWP ID package matches source, tests and guide")
        COUNTS["KWP ID packages"] += 1
    if p.name == "Speeduino_59F_VE.zip":
        for name in ("59F_1812_VE.csv", "59F_1812_VE_detail.csv", "59F_HW303_VE.html",
                     "Speeduino_59F_VE1_16x16.table", "Speeduino_59F_VE1_16x16.csv"):
            check(entries.get("Speeduino_59F_VE/"+name) == digest((ROOT/"analysis"/name).read_bytes()), name)
    if p.name == "Speeduino_59F_targets.zip":
        targets = ROOT / "analysis/speeduino"
        expected = [file for file in targets.iterdir() if file.suffix in (".csv",".table",".html")]
        check(len(expected) == 10, "target package inventory")
        for file in expected:
            check(entries.get(p.stem+"/"+file.name) == digest(file.read_bytes()), file.name)
    if p.name == "IAW_motorcycle_references.zip":
        extra = {r["bin_path"]: r["sha256"] for r in inventory
                 if r["bin_path"].startswith("Motorcycle/")}
        check(len(extra) == 12 and {k: v for k, v in entries.items() if k.endswith(".bin")}
              == extra, "motorcycle supplement")
        check(entries.get("Motorcycle/inventory.csv") ==
              digest((ROOT / "firmware/Motorcycle/inventory.csv").read_bytes()),
              "motorcycle inventory")
    if p.name in {"IAW_59F_BIN.zip", "IAW_Flash_BIN.zip"}:
        images = {sha for name, sha in entries.items() if name.endswith(".bin")}
        check(len(images) == (11 if p.name == "IAW_59F_BIN.zip" else 22), p)
check(COUNTS["archives"] == 33 and COUNTS["1808 spare packages"] == 1
      and COUNTS["1808 comparison and checksum packages"] == 2
      and COUNTS["B29 bench packages"] == 1 and COUNTS["Lab binaries"] == 28 and COUNTS["KWP ID packages"] == 1
      and COUNTS["Lab KLine_1.1 source and documentation matches"] > 0
      and COUNTS["Lab KLine_1.0 source and documentation matches"] > 0
      and COUNTS["CAN study packages"] == 1
      and all(COUNTS[f"Lab {v} source and documentation matches"] > 0 for v in ("0.4", "0.5", "0.6", "0.7", "0.8", "0.8.1", "0.9", "0.10", "0.11")),
      "download inventory")
for p in (ROOT / "calibration").rglob("*.xdf"):
    check(ET.parse(p).getroot().tag == "XDFFORMAT", p)
    COUNTS["XDFs"] += 1
check(COUNTS["XDFs"] == 11, "XDF inventory")
for p in ROOT.rglob("*.md"):
    if ".git" in p.parts:
        continue
    for dest in re.findall(r'\]\(([^)\s]+)\)', p.read_text(encoding="utf-8-sig")):
        if dest.startswith(("#", "https:", "http:", "mailto:")):
            continue
        target = (p.parent / unquote(dest.split("#")[0])).resolve()
        check(ROOT in target.parents and target.exists(), f"{p.name} -> {dest}")
        COUNTS["local Markdown links"] += 1
pins = read_csv("wiring/continuity.csv")
check([r["Cavity"] for r in pins] == [f"{p}{i}" for p in "AB" for i in range(1, 39)],
      "cavity list")
COUNTS["wiring rows"] = len(pins)
comparison = read_csv("wiring/59F_vs_59M.csv")
check([r["Cavity"] for r in comparison] == [r["Cavity"] for r in pins],
      "59F and 59M cavity order")
for pin, row in zip(pins, comparison):
    for field in ("PDF colour", "PDF description", "Project sketch (unverified)"):
        column = "Punto " + field.removeprefix("Project ")
        check(row[column] == pin[field], f"{pin['Cavity']} {field} in motorcycle comparison")
    role = "Black / engine" if pin["Cavity"].startswith("A") else "Grey / frame"
    check(row["59M photo connector"] == role, f"{pin['Cavity']} motorcycle connector")
    if row["59M photo label (translated)"] != "n.c.":
        COUNTS["59M labelled pins"] += 1
check(COUNTS["59M labelled pins"] == 30, "motorcycle pin count")
for pin, expected in (("B20", "CANH"), ("B29", "CANL")):
    row = next(r for r in comparison if r["Cavity"] == pin)
    check(expected in row["Punto loom check"], pin + " measured polarity")
check({r["Cavity"] for r in comparison
       if r["59F HW303 18080MZ diagnostic bench only"] != "No pin-specific result"}
      == {"B4", "B10", "B16", "B17", "B34"}, "Punto diagnostic bench pins")
# The Fiat 2000 chart covers a subset of the older Punto sheet and adds the case.
chart = read_csv("wiring/Fiat2000/checks.csv")
index = read_csv("wiring/Fiat2000/pins.csv")
check([r["Pin"] for r in index] == [r["Cavity"] for r in pins] + ["Case"], "Fiat chart pins")
expected = {r["Cavity"] for r in pins if r["PDF description"] != "Unlisted"}
observed = {r["Pin"] for r in chart}
check(observed == (expected - {"A24", "B1", "B21", "B31"}) | {"Case"}, "Fiat chart coverage")
check(Counter(r["Sheet"] for r in chart) == {"2": 14, "3": 24, "4": 26, "5": 7}, "chart rows")
check({r["Wave"] for r in chart if r["Wave"]} == {"2", "59", "21", "65", "26", "33", "35", "38"},
      "Fiat waveform references")
for row in index:
    entries = [r for r in chart if r["Pin"] == row["Pin"]]
    for target, key in [("Fiat 2000 circuit", "Circuit"), ("Source sheets", "Sheet"), ("ECU role", "ECU role")]:
        value = " / ".join(dict.fromkeys(r[key] for r in entries))
        check(row[target] == (value or ("Unlisted" if key == "Circuit" else "")), (row["Pin"], key))
for row, prior in zip(index, comparison):
    for dst, src in [("Punto PDF", "Punto PDF description"), ("Punto colour", "Punto PDF colour"),
                     ("Doblo comparison", "Doblo 1.2 E5030 comparison only"),
                     ("HW303 18080MZ ID test only", "59F HW303 18080MZ diagnostic bench only")]:
        check(row[dst] == prior[src], (row["Pin"], dst))
check_manifest("wiring/Fiat2000")
COUNTS["Fiat test rows"] = len(chart)
# The byte classes partition the 1812 file. Instruction sites overlay those ranges.
byte_ranges = read_csv("analysis/binary/ranges.csv")
end, xdf_bytes, main_bytes = 0, 0, 0
for row in byte_ranges:
    start = int(row["First"], 16)
    check(start == end and row["Description"], "HW303 byte map continuity and description")
    end = int(row["Last inclusive"], 16) + 1
    check(end - start == int(row["Bytes"]) > 0, "HW303 range length")
    if row["Group"] == "XDF":
        xdf_bytes += end - start
        main_bytes += max(0, min(end, 0x4AA69) - max(start, 0x44026))
check((end, xdf_bytes, main_bytes) == (0x4C000, 24594, 24580), "HW303 XDF byte coverage")
check(len(read_csv("analysis/binary/switches.csv")) == 129, "HW303 switch candidates")
COUNTS["HW303 classified ranges"] = len(byte_ranges)
review = read_csv("analysis/binary/review.csv")
by_first = {r["First"]:r for r in byte_ranges}
classes, prior, positions = Counter(), {}, set()
for line in review:
    lo, hi = (int(line[k],16) for k in ("Original first","Original last inclusive"))
    start, stop = (int(line[k],16) for k in ("First","Last inclusive"))
    check(lo <= start <= stop <= hi and prior.get((lo,hi),lo) == start, "HW303 original gap continuity")
    prior[lo,hi] = stop+1
    classes[line["Evidence"]] += stop+1-start
    current = by_first[line["First"]]
    check(all(current[k] == line[k] for k in ("Last inclusive","Bytes","Class","Name","Description")),
          "HW303 review row differs from inventory")
    for offset in line["Positions varying across 1812 files"].split():
        check(start <= int(offset,16) <= stop, "HW303 cross-file difference outside row")
        positions.add(offset)
check(len(prior) == 84 and all(b+1==end for (a,b),end in prior.items()), "HW303 original gap coverage")
check(classes == {"Linked":2920,"Inferred":223,"Unclassified":319} and len(positions) == 21,
      "HW303 gap evidence totals")
COUNTS["HW303 original gaps"] = len(prior)
check(len(read_csv("analysis/59F_1812_load_grid.csv")) == 288, "load grid")
check(len(read_csv("analysis/59F_1812_VE_detail.csv")) == 288, "VE detail")
matrix = list(csv.reader((ROOT / "analysis/59F_1812_VE.csv").read_text().splitlines()))
check(len(matrix) == 25 and all(len(row) == 13 for row in matrix), "native VE axes")
speed = ROOT / "analysis/Speeduino_59F_VE1_16x16"
table = ET.parse(speed.with_suffix(".table")).find("{*}table")
axes = [list(map(int, table.find("{*}"+tag).text.split())) for tag in ("xAxis","yAxis")]
cells = [[float(v) for v in row.split()] for row in table.find("{*}zValues").text.strip().splitlines()]
visual = list(csv.reader(speed.with_suffix(".csv").read_text().splitlines()))
check(axes == [list(map(int,visual[0][1:])), [int(row[0]) for row in visual[:0:-1]]], "VE axis order")
check(len(cells) == 16 and all(len(row) == 16 for row in cells)
      and cells == [list(map(int,row[1:])) for row in visual[:0:-1]], "Speeduino VE cells")
COUNTS["VE grid cells"] = 288 + 256
for kind in ("lambda_estimate", "AFR_stoich_14_7", "ignition_base"):
    stem = ROOT / "analysis/speeduino" / ("Speeduino_59F_"+kind)
    table = ET.parse(stem.with_suffix(".table")).find("{*}table")
    y_name = "ignLoad" if kind == "ignition_base" else "fuelLoad"
    check(table.find("{*}yAxis").get("name") == y_name and table.find("{*}xAxis").get("name") == "rpm", kind)
    bins = [list(map(int, table.find("{*}"+tag).text.split())) for tag in ("xAxis","yAxis")]
    visual = list(csv.reader(stem.with_suffix(".csv").read_text().splitlines()))
    check(bins == axes == [list(map(int,visual[0][1:])), [int(row[0]) for row in visual[:0:-1]]], kind+" axes")
    cells = [row.split() for row in table.find("{*}zValues").text.strip().splitlines()]
    check(len(cells) == 16 and all(len(row) == 16 for row in cells)
          and cells == [row[1:] for row in visual[:0:-1]], kind+" cells")
    COUNTS["Speeduino mixture and ignition export cells"] += 256
for key, value in COUNTS.items():
    print(f"{key}: {value}")
print("Offline file checks passed. No ECU operations performed.")
