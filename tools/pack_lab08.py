"""Rebuild 59F Lab 0.8 with the isolated cable echo test on Linux amd64."""
from check_lab05_flash import verify
from pack_lab04 import ROOT, pack
from pack_lab07 import MEMBERS as BASE

MEMBERS = BASE + ("source/cable.go", "source/cable_test.go", "Interface.md")

if __name__ == "__main__":
    verify()
    pack(lab=ROOT / "lab/0.8", release="59F_Lab_0.8", members=MEMBERS)
