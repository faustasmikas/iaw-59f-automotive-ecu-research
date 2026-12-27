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
                check(path.startswith("59F_Lab_") and
                      p.name in {"59FLab-Windows-x64.exe", "59FLab-linux-amd64"}, p)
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


for directory in ("downloads", "firmware", "calibration/HW303_1812", "calibration/HW023_v2"):
    check_manifest(directory)
firmware = set()
inventory = read_csv("firmware/manifest.csv")
for row in inventory:
    raw = (ROOT / "firmware" / row["bin_path"]).read_bytes()
    check(int(row["bytes"]) == len(raw) and row["sha256"] == digest(raw), row["bin_path"])
    firmware.add(digest(raw))
check(len(inventory) == len(firmware) == 22, "firmware inventory")
COUNTS["firmware images"] = len(firmware)
check({p.relative_to(ROOT / "firmware").as_posix() for p in (ROOT / "firmware").rglob("*.bin")}
      == {r["bin_path"] for r in inventory}, "all BINs indexed")
for p in (ROOT / "downloads").glob("*.zip"):
    entries = check_zip(p.name, p.read_bytes())
    COUNTS["archives"] += 1
    if p.name in {"IAW_59F_BIN.zip", "IAW_Flash_BIN.zip"}:
        images = {sha for name, sha in entries.items() if name.endswith(".bin")}
        check(len(images) == (11 if p.name == "IAW_59F_BIN.zip" else 22), p)
check(COUNTS["archives"] == 11 and COUNTS["Lab binaries"] == 6, "download inventory")
for p in (ROOT / "calibration").rglob("*.xdf"):
    check(ET.parse(p).getroot().tag == "XDFFORMAT", p)
    COUNTS["XDFs"] += 1
check(COUNTS["XDFs"] == 10, "XDF inventory")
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
check(len(read_csv("analysis/59F_1812_load_grid.csv")) == 288, "load grid")
for key, value in COUNTS.items():
    print(f"{key}: {value}")
print("Offline file checks passed. No ECU operations performed.")
