"""Build the 59F Lab 0.7 Windows, Linux and source package on Linux amd64."""
from check_lab05_flash import verify
from pack_lab04 import ROOT, pack
from pack_lab06 import MEMBERS as BASE

MEMBERS = BASE + (
    "Decoder.md", "source/decoder.go", "source/decoder.js", "source/decoder_test.go",
    "source/driver.go", "source/driver_windows.go", "source/driver_linux.go", "source/driver_test.go",
)

if __name__ == "__main__":
    verify()
    pack(lab=ROOT / "lab/0.7", release="59F_Lab_0.7", members=MEMBERS)
