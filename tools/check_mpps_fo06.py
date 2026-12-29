"""Recheck the private MPPS v21 sample against the public 59F project.

Read only the named data, application metadata and USB manifest entries, without
extracting or running anything. Python 3.10+ and the standard library suffice.
"""
import argparse
import csv
from collections import Counter
from hashlib import sha256
from io import StringIO
from math import log2
from pathlib import Path
import re
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
# racitup/openmpps README at d80cf65692a1f0f478bb65778139a0051936b7a5.
OPENMPPS_SHA = "392a0686503013954d8b379056863c29a056e9a17c9c839c5553d7460e9b2c08"
AMT_SHA = "85d78b7f9f518b1f2aad9a310d98a8abeefb21b01a512b36b429f0c01bf1dcb6"
FIAT = ("IAW 59F", "IAW 49F", "IAW 4EF", "IAW 5NF")
TARGET = "MPPS/Drives/FO06.Drv"
OTHER = "MPPS/Drives/F006.Drv"
FO_DIGEST = "3f849178398fb9ce8873ad7d1828f4e746ba1693c2c420f8f7a7efa1c12657e2"
ZERO_DIGEST = "cff50d6ed6bc39c293488ec616226e29c1120902662d1dbdc4bab75032db4fbd"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def inspect_package(archive, sample):
    with ZipFile(archive) as z:
        names = z.namelist()
        require(len(names) == len(set(names)), "Duplicate archive paths")

        def read(name):
            info = z.getinfo(name)
            require(info.file_size <= 4 * 1024**2, "Unexpected member size")
            return z.read(info)

        parts = [n for n in names if re.fullmatch(r"MPPS/Drives/[^/]+\.Drv", n)]
        require(len(parts) == 202, "Unexpected Drives catalog")
        require([n for n in parts if read(n) == sample] == [TARGET], "Expected one FO06 match")
        other = read(OTHER)
        require(len(other) == 37428 and sha256(other).hexdigest() == ZERO_DIGEST, "F006 mismatch")
        require(all(not read(n).startswith(b"MZ") for n in parts), "Unexpected MZ in Drives")
        checks = [n for n in names if re.fullmatch(r"MPPS/Check/Check\d+\.dll", n)]
        require(len(checks) == 61 and all(read(n).startswith(b"MZ") for n in checks),
                "Check directory differs")
        main = read("MPPS/Mpps.exe")
        boot = read("MPPS/MultiBoot.exe")
        database = read("MPPS/Database/DataBase.Ini")
        for app, version in [(main, "21.0.1.3"), (boot, "3.5.6.3")]:
            field = f"FileVersion\0\0{version}\0".encode("utf-16le")
            require(field in app, "Version string differs")
        require("Comments\0Marelli Managment\0".encode("utf-16le") in boot, "Comment differs")
        for raw in (main, boot, database):
            for token in ("fo06", "f006", "59f", "55181132", "18080mz"):
                require(all(token.encode(enc) not in raw.lower() for enc in ("ascii", "utf-16le")),
                        "Recheck plain filename or target reference")
        for inf, usb_id in [("AmtFlash.inf", b"VID_1C43&PID_0500"),
                            ("FTDI/ftdibus.inf", b"VID_0403&PID_6001")]:
            require(usb_id in read("MPPS/Device Driver/" + inf).upper(), "USB INF differs")
    print("MPPS 21.0.1.3 sample: exact FO06 match among 202 Drives files. F006 is distinct.")
    print("Separate Multi Boot 3.5.6.3, 61 Check DLLs and AMT/FTDI USB manifests verified.")
    return {Path(n).stem for n in parts}, other


def read_snapshot(path, expected):
    data = path.read_bytes()
    require(sha256(data).hexdigest() == expected, "Source revision differs. Review before comparing.")
    return data.decode("utf-8-sig")


def compare_driver_names(path, parts):
    """Match published driver labels only. No DLLs are loaded or inferred to be equivalent."""
    text = read_snapshot(path, OPENMPPS_SHA)
    table = text.split("### MPPS V18 DLLs", 1)[1].split("## License", 1)[0]
    v18 = {}
    for line in table.splitlines():
        if not line.startswith("| "):
            continue
        name, models, link, make = (v.strip() for v in line.strip("|").split("|"))
        if name == "Driver Name":
            continue
        require(name not in v18, "Ambiguous driver ID")
        v18[name] = (models, link, make)
    require(v18["F006"] == (", ".join("Marelli " + m for m in FIAT), "KLine", "Fiat"),
            "Unexpected Fiat catalog row")
    require(v18["FO06"] == ("Siemens SID 206", "CAN", "Ford"), "Unexpected Ford catalog row")
    require(len(v18) == 179 and set(v18) - parts == {"A025", "B005"}, "V18 overlap differs")
    for code in ("F006", "FO06"):
        print("OpenMPPS V18", code, *v18[code])
    print(f"{len(parts.intersection(v18))} of {len(v18)} V18 labels recur among {len(parts)} V21 files.")
    print("These names cannot verify V21 operations or hardware support.")


def check_vehicle_list(path):
    rows = csv.DictReader(StringIO(read_snapshot(path, AMT_SHA)))
    group = [r for r in rows if r["Make"] == "Fiat" and r["EcuMake"] == "Marelli"
             and r["EcuType"] in FIAT]
    require(Counter(r["EcuType"] for r in group) == dict(zip(FIAT, (4, 2, 2, 3))),
            "Vehicle counts differ")
    require(any((r["Model"], r["Engine"], r["EcuType"]) == ("Punto", "1.2 8V", "IAW 59F")
                for r in group), "Punto row missing")
    require(all((r["Connection"], r["Read"], r["Write"], r["Auto Checksum"]) ==
                ("K-Line", "No", "No", "Checksum Button") for r in group), "Recheck operations")
    print("Saved AMT list: all 11 Fiat rows for these four families list Read No, Write No, Checksum Button.")


def windows(data):
    return (data[i:i+8] for i in range(len(data)-7))


def compare_references(sample, name):
    blocks = set(windows(sample))
    require(len(blocks) == len(sample) - 7, "Unexpected repeated sequence")
    with (ROOT / "firmware/manifest.csv").open(encoding="utf-8-sig", newline="") as stream:
        images = list(csv.DictReader(stream))
    for image in images:
        b = (ROOT / "firmware" / image["bin_path"]).read_bytes()
        require(sha256(b).hexdigest() == image["sha256"], "Firmware manifest mismatch")
        require(blocks.isdisjoint(windows(b)), "Shared 8-byte sequence requires review")
    print(f"{name}: no exact 8-byte sequence shared with any of {len(images)} firmware references.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("drv", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--openmpps-readme", type=Path, help="Pinned V18 driver table in README.md")
    parser.add_argument("--vehicle-list", type=Path, help="Previously saved AMT Carlist.Csv snapshot")
    args = parser.parse_args()
    require(args.drv.stat().st_size == 50553, "Wrong size for the standalone FO06 sample")
    sample = args.drv.read_bytes()
    require(sha256(sample).hexdigest() == FO_DIGEST, "Standalone digest differs")
    entropy = -sum(n/len(sample)*log2(n/len(sample)) for n in Counter(sample).values())
    print(f"FO06.Drv: {len(sample)} bytes, byte entropy {entropy:.4f} bits/byte")
    parts, f006 = inspect_package(args.archive, sample)
    if args.openmpps_readme:
        compare_driver_names(args.openmpps_readme, parts)
    if args.vehicle_list:
        check_vehicle_list(args.vehicle_list)
    for name, raw in [("F006", f006), ("FO06", sample)]:
        compare_references(raw, name)


if __name__ == "__main__":
    main()
