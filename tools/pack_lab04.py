"""Rebuild 59F Lab 0.4 on Linux amd64. Requires Go 1.22+ and Python 3.10+."""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "lab/0.4"
DOWNLOADS = ROOT / "downloads"
RELEASE = "59F_Lab_0.4"
PLATFORMS = {"linux": "59FLab-linux-amd64", "windows": "59FLab-Windows-x64.exe"}
FILES = (
    "README.md", "Go-LICENSE.txt", "5am_util-LICENSE.txt",
    "source/desk.html", "source/diagnostics.js", "source/go.mod",
    "source/diagnostics.go", "source/diagnostics_test.go", "source/main.go",
    "source/protocol.go", "source/protocol_test.go", "source/review.go",
    "source/serial_linux.go", "source/serial_linux_test.go", "source/serial_windows.go",
)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def go(system, *args, lab=LAB):
    env = dict(os.environ, GOOS=system, GOARCH="amd64", CGO_ENABLED="0", GOFLAGS="", GOWORK="off")
    subprocess.run(["go", *args], cwd=lab / "source", env=env, check=True)


def pack(lab=LAB, release=RELEASE, members=FILES):
    package = DOWNLOADS / (release + ".zip")
    files = {path: (lab / path).read_bytes() for path in members}
    go("linux", "test", "-buildvcs=false", "-count=1", "-timeout", "45s", "./...", lab=lab)
    with tempfile.TemporaryDirectory() as tmp:
        for system, name in PLATFORMS.items():
            go(system, "vet", "-buildvcs=false", "./...", lab=lab)
            output = Path(tmp) / name
            go(system, "build", "-buildvcs=false", "-trimpath", "-ldflags=-s -w", "-o", output, ".", lab=lab)
            files[name] = output.read_bytes()
    files["SHA256SUMS.txt"] = "".join(
        f"{sha(files[name])}  {name}\n" for name in sorted(files)
    ).encode()
    with tempfile.TemporaryDirectory(dir=DOWNLOADS) as tmp:
        archive = Path(tmp) / package.name
        with zipfile.ZipFile(archive, "w") as out:
            for name in sorted(files):
                info = zipfile.ZipInfo(f"{release}/{name}", date_time=(2026, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = (0o100755 if name in PLATFORMS.values() else 0o100644) << 16
                out.writestr(info, files[name], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        digest = sha(archive.read_bytes())
        manifest = DOWNLOADS / "SHA256SUMS.txt"
        entries = [line for line in manifest.read_text().splitlines() if not line.endswith("  " + package.name)]
        entries.append(f"{digest}  {package.name}")
        entries.sort(key=lambda line: line.split(maxsplit=1)[1])
        archive.replace(package)
        manifest.write_text("\n".join(entries) + "\n")
        print(digest, package.name, package.stat().st_size, "bytes")


if __name__ == "__main__":
    pack()
