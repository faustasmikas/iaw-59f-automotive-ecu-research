"""Create the dual-port Lab distribution after the offline bench checks."""
import subprocess
import sys
from pack_lab04 import ROOT, pack
from pack_lab09 import MEMBERS as BASE

LAB = ROOT / "lab/0.10"
MEMBERS = BASE + (
    "CAN.md", "Can59S3/Can59S3.ino", "Can59S3/BenchFrame.h",
    "source/can.go", "source/can_test.go", "source/capture.go", "source/capture.js",
)

if __name__ == "__main__":
    subprocess.run([sys.executable, "-B", ROOT / "tools/check_lab010_can.py", "--cpp"], check=True)
    pack(lab=LAB, release="59F_Lab_0.10", members=MEMBERS)
