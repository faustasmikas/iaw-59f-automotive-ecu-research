"""Rebuild 59F Lab 0.9 and check its public measurement list."""
import re

from check_guzzi_bench import check_public
from check_lab05_flash import verify
from pack_lab04 import ROOT, pack
from pack_lab08 import MEMBERS as BASE

LAB = ROOT / "lab/0.9"
MEMBERS = BASE + ("source/session.go", "source/session_test.go", "source/session.js")


def check_records():
    expected = [(int(row[0], 16), int(row[4])) for row in check_public() if row[3] == 'positive']
    source = (LAB / 'source/session.go').read_text()
    table = source.split('var measurements =', 1)[1].split('type logStep', 1)[0]
    entries = [(int(key, 16), int(n)) for key, n in re.findall(r'\{0x([0-9A-F]{2}), (\d+)\}', table)]
    if entries != expected:
        raise ValueError('Measurement list differs from the checked 1808 positive records')


if __name__ == "__main__":
    verify()
    check_records()
    pack(lab=LAB, release="59F_Lab_0.9", members=MEMBERS)
