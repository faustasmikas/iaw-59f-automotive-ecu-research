"""Rebuild or verify the source-only 59F KWP ID distribution."""
import argparse
import hashlib
import io
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "lab/kwp-id"
OUTPUT = ROOT / "downloads/59F_KWP_ID_1.0.zip"
MEMBERS = ("kwp_59f_id.py", "test_kwp_59f_id.py", "test_virtual_port.py", "README.md")


def package():
    files = {name: (SOURCE / name).read_bytes() for name in MEMBERS}
    files["SHA256SUMS.txt"] = "".join(
        f"{hashlib.sha256(data).hexdigest()}  {name}\n"
        for name, data in sorted(files.items())
    ).encode()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        for name, data in sorted(files.items()):
            entry = zipfile.ZipInfo(OUTPUT.stem + "/" + name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data)
    return buf.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    subprocess.run([sys.executable, "-B", "test_kwp_59f_id.py"], cwd=SOURCE, check=True)
    data = package()
    line = hashlib.sha256(data).hexdigest() + "  " + OUTPUT.name
    manifest = OUTPUT.with_name("SHA256SUMS.txt")
    lines = manifest.read_bytes().decode().splitlines()
    matches = [s for s in lines if s.endswith("  " + OUTPUT.name)]
    if not args.check:
        OUTPUT.write_bytes(data)
        updated = [s for s in lines if s not in matches] + [line]
        manifest.write_bytes(("\n".join(updated) + "\n").encode())
        matches = [s for s in manifest.read_bytes().decode().splitlines() if s.endswith("  " + OUTPUT.name)]
    if data != OUTPUT.read_bytes() or matches != [line]:
        raise SystemExit("Rebuild the KWP ID package and its download manifest")
    print(line)


if __name__ == "__main__":
    main()
