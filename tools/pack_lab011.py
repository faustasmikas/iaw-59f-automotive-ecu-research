"""Build the diagnostics release for Windows amd64 and Linux amd64."""
import subprocess
import sys
from pack_lab04 import ROOT, pack
from pack_lab010 import MEMBERS as BASE

LAB = ROOT / "lab/0.11"
MEMBERS = BASE + ("Diagnostics.md", "source/fiat.go", "source/service.go",
                  "source/service.js", "source/service_test.go")

if __name__ == "__main__":
    subprocess.run([sys.executable, "-B", ROOT / "tools/check_lab011.py"], check=True)
    pack(lab=LAB, release="59F_Lab_0.11", members=MEMBERS)
