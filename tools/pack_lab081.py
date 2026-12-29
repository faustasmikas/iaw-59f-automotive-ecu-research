"""Rebuild 59F Lab 0.8.1 with single-rate KKL echo capture on Linux amd64."""
from check_lab05_flash import verify
from pack_lab04 import ROOT, pack
from pack_lab08 import MEMBERS

if __name__ == "__main__":
    verify()
    pack(lab=ROOT / "lab/0.8.1", release="59F_Lab_0.8.1", members=MEMBERS)
