"""Rebuild 59F Lab 0.5 on Linux amd64. Requires Go 1.22+ and Python 3.10+."""
from check_lab05_flash import verify
from pack_lab04 import FILES, ROOT, pack

MEMBERS = FILES + (
    "Flash_read.md", "check_capture.py", "source/flash.go", "source/flash.js",
    "source/flash_http.go", "source/flash_test.go",
)

if __name__ == "__main__":
    verify()
    pack(lab=ROOT / "lab/0.5", release="59F_Lab_0.5", members=MEMBERS)
