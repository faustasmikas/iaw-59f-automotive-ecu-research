"""Recheck the private MPPS v21 sample against the public 59F project.

Read only the named data, application metadata and USB manifest entries, without
extracting or running anything. Python 3.10+ and the standard library suffice.
"""
import argparse
import csv
from collections import Counter
from hashlib import sha256
from math import log2
from pathlib import Path
import re
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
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


def windows(data):
    return (data[i:i+8] for i in range(len(data)-7))


def compare_references(sample):
    blocks = set(windows(sample))
    require(len(blocks) == 50546, "Unexpected repeated sequence")
    with (ROOT / "firmware/manifest.csv").open(encoding="utf-8-sig", newline="") as stream:
        images = list(csv.DictReader(stream))
    for image in images:
        b = (ROOT / "firmware" / image["bin_path"]).read_bytes()
        require(sha256(b).hexdigest() == image["sha256"], "Firmware manifest mismatch")
        require(blocks.isdisjoint(windows(b)), "Shared 8-byte sequence requires review")
    print(f"No exact 8-byte sequence shared with any of {len(images)} firmware references.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("drv", type=Path)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    require(args.drv.stat().st_size == 50553, "Wrong size for the standalone FO06 sample")
    sample = args.drv.read_bytes()
    require(sha256(sample).hexdigest() == FO_DIGEST, "Standalone digest differs")
    entropy = -sum(n/len(sample)*log2(n/len(sample)) for n in Counter(sample).values())
    print(f"FO06.Drv: {len(sample)} bytes, byte entropy {entropy:.4f} bits/byte")
    inspect_package(args.archive, sample)
    compare_references(sample)


if __name__ == "__main__":
    main()
