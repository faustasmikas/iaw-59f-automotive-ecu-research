"""Rebuild or verify the standalone pinout explorer, using Python 3.9+."""
import argparse
import base64
import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name):
    with (HERE / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def page():
    images = []
    for line in (HERE / "SHA256SUMS.txt").read_text().splitlines():
        sha, filename = line.split()
        data = (HERE / filename).read_bytes()
        if filename != f"source/{len(images)+1}.png" or hashlib.sha256(data).hexdigest() != sha:
            raise ValueError(f"Check the source drawing {filename}")
        images.append("data:image/png;base64," + base64.b64encode(data).decode())
    data = {"images": images, "pins": read("pins.csv"), "checks": read("checks.csv")}
    script_data = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    return (HERE / "explorer.in").read_text(encoding="utf-8").replace("@@DATA@@", script_data).encode("utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    target = HERE / "Explorer.html"
    expected = page()
    if args.check:
        if expected != target.read_bytes():
            raise SystemExit("Rebuild Explorer.html with build.py")
    else:
        target.write_bytes(expected)
    print(f"{target.name} verified with six source images and two CSV tables.")
