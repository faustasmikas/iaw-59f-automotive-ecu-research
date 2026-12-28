"""Offline regression for the 1808-0MZ PF1C comparison. No serial or executable loading."""
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from itertools import groupby
from pathlib import Path
from zipfile import ZipFile

from check_lab04_bench import exchange, identity, require

ROOT = Path(__file__).resolve().parents[1]
TABLE = ROOT / "bench/1808-0MZ-pf1c.csv"
HEX = bytes.fromhex
COLUMNS = ["local_id_hex", "iawdiag_requests", "guzzidiag_requests", "reply",
           "data_bytes", "reference_1812_bit"]
LINE = re.compile(rb"5AM\s+\d+ms (Tx|Rx): 0x([0-9A-F]{2})")


def reference():
    data = (ROOT / 'firmware/59F/304KiB/IAW59F_M3_HW303_1812-0MZ_71736339.bin').read_bytes()
    # Optional appended word 1300, status E0, then the original count store.
    for offset, pattern in [(0x1CC72, "E6FD0013"), (0x1CC7A, "E7F21300"),
                            (0x1CC9A, "E7FEE000"), (0x1CCA8, "F069 B9C8")]:
        require(data[offset:offset + 4] == HEX(pattern), "1812 extra record path")
    mask = data[0x48696:0x48696 + 32]
    return {i for i in range(256) if mask[i // 8] & (1 << (i % 8))}


def check_public():
    supported = reference()
    with TABLE.open(encoding="ascii", newline="") as file:
        reader = csv.reader(file)
        require(next(reader) == COLUMNS, "unexpected channel columns")
        rows = list(reader)
    totals = Counter()
    seen = set()
    for local, iaw, guzzi, result, width, reference_bit in rows:
        number = int(local, 16)
        require(number not in seen, "duplicate local ID")
        seen.add(number)
        available = number in supported
        require(int(reference_bit) == int(available), "1812 bit mismatch")
        require(result == ("positive" if available else "NRC 12"), "response class")
        require(int(width) in ({1, 2, 3, 11} if available else {0}), "returned data length")
        require(min(int(iaw), int(guzzi)) >= 0 and int(iaw) + int(guzzi) > 0, "missing request")
        totals["IAW"] += int(iaw)
        totals["Guzzi"] += int(guzzi)
        totals[result] += int(iaw) + int(guzzi)
    require(totals == {"IAW": 422, "Guzzi": 127, "positive": 537, "NRC 12": 12}, "request counts")
    require(len(seen) == 75 and len(seen & supported) == 65, "identifier counts")
    require(supported.intersection(range(0x30, 0x80)) <= seen, "1812 local measurement coverage")
    return rows


def frame(raw):
    require(len(raw) >= 3 and sum(raw[:-1]) % 256 == raw[-1], "invalid frame checksum")
    require(raw[0] & 0xC0 in (0x00, 0x80), "unexpected header flags")
    header = 3 if raw[0] & 0x80 else 1
    length = raw[0] & 63
    require(len(raw) >= header + 2, "truncated frame")
    addresses = raw[1:header]
    if not length:
        length = raw[header]
        header += 1
    require(length and len(raw) == header + length + 1, "invalid frame length")
    return addresses, raw[header:-1]


def pairs(raw):
    # The apps log one byte per line, without the cable echoes seen in Lab.
    def parse(line):
        match = LINE.fullmatch(line)
        require(match, "unexpected diagnostic log line")
        return match[1], int(match[2], 16)

    stream = (parse(line) for line in raw.splitlines())
    pending = None
    for direction, group in groupby(stream, key=lambda x: x[0]):
        addresses, payload = frame(bytes(b for _, b in group))
        if direction == b"Tx":
            require(pending is None, "two consecutive requests")
            pending = addresses, payload
            continue
        require(pending is not None, "unpaired response")
        sent, request = pending
        require(sent == addresses[::-1], "reply address mismatch")
        if request[0] == 0x21:
            require(not sent and len(request) == 2, "expected length-only local request")
        else:
            require(sent == HEX("10 01" if request[0] == 0x83 else "10 F1"), "request address")
        if payload[0] == 0x7F:
            require(len(payload) == 3 and payload[1] == request[0], "negative response service")
        else:
            require(payload[0] == request[0] + 0x40, "positive response service")
        yield request, payload
        pending = None
    require(pending is None, "unanswered request")


def logs(archive):
    with ZipFile(archive) as z:
        for member in z.infolist():
            if member.filename.lower().endswith(".log"):
                require(member.file_size <= 1024 * 1024, "unexpected log size")
                yield Path(member.filename).name, z.read(member)


def diagnostic_rows(archive, scan):
    record = identity(scan["ID"])
    eight = exchange(scan["Trace"], HEX("18 00 FF 00"))
    supported = reference()
    sizes, results, counts = Counter(), defaultdict(set), defaultdict(Counter)
    measurements = defaultdict(Counter)
    fault_runs = {}
    for name, raw in logs(archive):
        app = name.split("_")[0]
        require(app in {"IAWDiag", "GuzziDiag"}, "unknown diagnostic application")
        run = list(pairs(raw))
        sizes[app, len(run)] += 1
        history = []
        fault_runs[app, len(run)] = history
        require(run[0] == (HEX("81"), HEX("C1 EF 8F")), "start reply")
        require(run[3] == (HEX("1A 80"), HEX("5A 80") + record), "ID mismatch with Lab")
        for a, b in run:
            if a[0] == 0x21:
                local = a[1]
                counts[local][app] += 1
                if b == HEX("7F 21 12"):
                    results[local].add(("NRC 12", 0))
                else:
                    require(b[:2] == bytes([0x61, local]) and len(b) > 2, "local reply")
                    results[local].add(("positive", len(b) - 2))
                    if local in (0x32, 0x33, 0x34, 0x38, 0x3A, 0x3C, 0x47):
                        measurements[local][int.from_bytes(b[2:], "big")] += 1
            elif a[0] == 0x18:
                require(a == HEX("18 00 FF 00"), "DTC query")
                history.append(b)
            elif a[0] in (0x14, 0x30):
                history.append((a[0], b[0]))
    require(sizes == {("IAWDiag", 435): 1, ("GuzziDiag", 122): 1, ("GuzziDiag", 45): 1},
            "session counts")
    require(fault_runs == {
        ("IAWDiag", 435): [eight],
        ("GuzziDiag", 122): [eight, (0x14, 0x54), HEX("58 00"), HEX("58 01 0120E1"),
                             (0x30, 0x70), *[(0x30, 0x7F)] * 3,
                             HEX("58 03 0120E1 0110E1 0115E1 1300E0")],
        ("GuzziDiag", 45): [],
    }, "fault and control sequence")
    require(measurements == {0x32: {80: 16}, 0x33: {90: 88}, 0x34: {1: 86}, 0x38: {0: 1},
                             0x3A: {1270: 1, 1220: 1}, 0x3C: {133: 69, 134: 18},
                             0x47: {40000: 2}}, "stationary measurements")
    rows = []
    for local, apps in sorted(counts.items()):
        require(len(results[local]) == 1, "inconsistent local reply")
        reply, length = next(iter(results[local]))
        rows.append([f"{local:02X}", str(apps["IAWDiag"]), str(apps["GuzziDiag"]), reply,
                     str(length), str(int(local in supported))])
    return rows


def check_reader_log(lines):
    """Check the observed 0.28 text milestones, independent of the offline UI replay."""
    milestones = (b"Init Ok", b"Hardware: IAW59FHW303", b"Diagnostic 2 started",
                  b"Baudrate switched", b"Login Ok")
    require(tuple(x for x in lines if x in milestones) == milestones and lines[-1] == milestones[-1],
            "reader session markers or order")
    require(not any(x.endswith(b" detected") for x in lines), "unexpected family detection")
    starts = [x for x in lines[:lines.index(b"Init Ok")] if x in (b"Fast init", b"Slow init")]
    require(starts, "missing Reader initialization type")
    return starts[-1]


def memory_summary(archive):
    # Retain only stage names and public ECU fields. Never print raw lines.
    stages = {"IAW5xReader": "Login Ok", "IAW5xWriter": "Date: 2003.03.21",
              "IAW5AMEEPROMTool": "Date: 2003.03.21"}
    counts = Counter()
    starts = Counter()
    for name, raw in logs(archive):
        tool = name.split("_")[0]
        require(tool in stages, "unrecognized utility")
        lines = [re.sub(rb"^\s*\d+ms ", b"", x).strip() for x in raw.splitlines() if x.strip()]
        require({b"Init Ok", b"Drawing: 55181132", b"Hardware: IAW59FHW303",
                 b"Omologation: 59FM3", b"Software: 18080MZ"}.issubset(lines), "identity")
        require(lines[-1] == stages[tool].encode(), "different final stage")
        if tool == "IAW5xReader":
            starts[check_reader_log(lines)] += 1
        if tool == "IAW5xWriter":
            require(any(x.startswith(b"File:") and b"IAW59M" in x for x in lines),
                    "selected file family")
        counts[tool] += 1
    require(starts == {b"Fast init": 3, b"Slow init": 1}, "Reader initialization totals")
    require(counts == {"IAW5xReader": 4, "IAW5xWriter": 2, "IAW5AMEEPROMTool": 4}, "utility counts")


if __name__ == "__main__":
    table = check_public()
    print("75 observed local IDs checked against the 1812 reference mask and summary counts.")
    if len(sys.argv) == 4:
        require(diagnostic_rows(sys.argv[1], json.loads(Path(sys.argv[3]).read_bytes())) == table,
                "diagnostic table mismatch")
        memory_summary(sys.argv[2])
        print("602 diagnostic pairs and ten utility log summaries matched the private session.")
    elif len(sys.argv) != 1:
        sys.exit("Optional inputs in order: diagnostics ZIP, utility ZIP, Lab 0.4 fault JSON")
