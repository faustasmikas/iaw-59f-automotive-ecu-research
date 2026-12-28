"""Rebuild both 59F Lab 0.6 binaries and the source archive on Linux amd64."""
from check_lab05_flash import verify
from pack_lab04 import ROOT, pack
from pack_lab05 import MEMBERS as BASE

MEMBERS = BASE + (
    "source/connection.go", "source/connection.js", "source/console.go",
    "source/connection_test.go", "source/header_review.go", "source/header_review_test.go",
)

if __name__ == "__main__":
    verify()
    pack(lab=ROOT / "lab/0.6", release="59F_Lab_0.6", members=MEMBERS)
