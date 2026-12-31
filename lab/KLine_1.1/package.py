"""Build the standalone K-Line companion from an explicit file list."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
STEM = "59F_Lab_KLine_1.1"
DOCS = ["README.md", "TAP.md", "START-HERE.txt", "Go-LICENSE.txt", "package.py", "test_ui.py"]
SOURCE = ["go.mod", "desk.html", "main.go", "model.go", "record.go", "serial_linux.go",
          "serial_windows.go", "listener_test.go", "virtual_linux_test.go", "review.go", "review_test.go"]
PROGRAMS = {"windows": "59F-KLine-Windows-x64.exe", "linux": "59F-KLine-linux-amd64"}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def build(path):
    data = {n: (ROOT / n).read_bytes() for n in DOCS + ["source/" + n for n in SOURCE]}
    with tempfile.TemporaryDirectory() as work:
        for target, name in PROGRAMS.items():
            dest = Path(work) / name
            subprocess.run(["go", "build", "-trimpath", "-buildvcs=false", "-ldflags=-s -w",
                            "-o", str(dest), "."], cwd=ROOT / "source",
                           env=dict(os.environ, GOOS=target, GOARCH="amd64", CGO_ENABLED="0"), check=True)
            data[name] = dest.read_bytes()
    data["SHA256SUMS.txt"] = "".join(f"{digest(data[n])}  {n}\n" for n in sorted(data)).encode()
    with zipfile.ZipFile(path, "w") as archive:
        for name, raw in sorted(data.items()):
            entry = zipfile.ZipInfo(STEM + "/" + name, (2026, 12, 31, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (0o100755 if name in PROGRAMS.values() else 0o100644) << 16
            archive.writestr(entry, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    print(digest(path.read_bytes()), path.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(STEM + ".zip"))
    build(parser.parse_args().out)
