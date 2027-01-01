"""Independent, offline checker for a 59F Lab 0.5, 0.6, 0.7, 0.8, 0.8.1, 0.9 or 0.10 flash report.

Run with a JSON report, plus optional matching HEX and calibration BIN files.
The checker can also recognize an explicit negative memory reply. It does
not open a serial port, reconstruct any missing bytes or create files.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HEX = bytes.fromhex
EXPECTED_ID = (b"55181132   IAW59FHW303\x00" + b"18080MZ    \x00\x00" +
               b"59FM3 " + HEX("0D 07 8F 19 91"))
HEAD = [(0x47F80, 32), (0x47FA0, 32), (0x47FC0, 16)]
CAL = [(a, 32) for a in range(0x48000, 0x4F220, 32)]


def require(cond, label):
    if not cond:
        raise ValueError(label)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def exchange(pair, command):
    require(len(pair) == 2, "expected one request and one reply")
    require(pair[0].startswith("TX  ") and pair[1].startswith("RX  "), "invalid trace directions")
    tx, rx = [HEX(item[4:]) for item in pair]
    request = bytes([0x80 + len(command), 0x10, 0xF1]) + command
    require(tx == request + bytes([sum(request) % 256]), "request mismatch")
    if command == b"\x81":
        rx = rx.lstrip(b"\0")
    rx = rx.removeprefix(tx)
    if command[0] == 0x23:
        for _ in range(3):
            for prefix in [HEX("83 F1 10 7F 23 78"), HEX("80 F1 10 03 7F 23 78")]:
                packet = prefix + bytes([sum(prefix) % 256])
                if rx.startswith(packet):
                    rx = rx[len(packet):]
                    break
            else:
                break
    require(len(rx) >= 5 and rx[0] & 0xC0 == 0x80 and rx[1:3] == b"\xf1\x10",
            "expected one addressed ECU reply")
    n, start = rx[0] & 63, 3
    if n == 0:
        n, start = rx[3], 4
    require(n > 0 and len(rx) == n + start + 1 and sum(rx[:-1]) % 256 == rx[-1],
            "reply length or checksum")
    return rx[start:-1]


def id_record(event):
    require(event["Kind"] == "id" and not event["ID"]["Error"], "no successful ECU identification")
    tr = event["ID"]["Trace"]
    require(len(tr) == 4, "unexpected ID trace")
    start = exchange(tr[:2], HEX("81"))
    require(len(start) == 3 and start[0] == 0xC1, "initialization failed")
    reply = exchange(tr[2:], HEX("21 80"))
    require(len(reply) == 63 and reply[:2] == HEX("61 80") and reply[2:49] == EXPECTED_ID,
            "different ECU identification")
    return reply[2:]


def verify_header(b, ident):
    require(len(b) == 80 and b[18:22] == b[32:36] == HEX("AA55CC33"), "header markers")
    for start, offset, length in [(13, 42, 5), (22, 23, 10), (36, 0, 11), (56, 11, 11), (72, 36, 6)]:
        require(b[start:start + length] == ident[offset:offset + length], "header fields differ from live ID")


def inspect(report):
    """Return a status, the two matched ranges and any explicit refusal."""
    require(report["Tool"] in ("59F Lab 0.5", "59F Lab 0.6", "59F Lab 0.7", "59F Lab 0.8", "59F Lab 0.8.1", "59F Lab 0.9", "59F Lab 0.10") and report["Scope"] in ("header", "calibration"), "wrong report")
    events = report["Events"]
    require(2 <= len(events) <= 1834, "no complete or refused exchange")
    ident = id_record(events[0])
    cal = report["Scope"] == "calibration"
    plan = [("Header A", HEAD)]
    if cal:
        plan += [("Calibration A", CAL), ("Calibration B", CAL[::-1])]
    plan += [("Header B", HEAD)]
    expected = [(stage, a, n) for stage, group in plan for a, n in group]
    total = sum(s[2] for s in expected)
    blocks = events[1:-1]
    require(len(blocks) <= len(expected), "extra exchanges")
    count, seen = 0, {}
    final = events[-1]
    for i, ev in enumerate(blocks):
        stage, address, size = expected[i]
        require(ev["Kind"] == "block" and ev["Stage"] == stage and ev["Total"] == total and
                ev["Address"] == f"0x{address:06X}" and ev["Requested"] == size, "unexpected block plan")
        req = b"\x23" + address.to_bytes(3, "big") + bytes([size])
        reply = exchange(ev["Trace"], req)
        if len(reply) == 3 and reply.startswith(HEX("7F 23")):
            code = f"{reply[2]:02X}"
            require(code != "78", "pending without final reply")
            require(i == len(blocks) - 1 and report["Status"] == "error" and final["Kind"] == "error"
                    and final["Code"] == code and final["Address"] == ev["Address"] and
                    count == ev["Received"] == final["Received"] and "HeaderSHA256" not in report and
                    "CalibrationSHA256" not in report, "inconsistent refusal")
            return "refused", None, None, code
        require(reply[0] == 0x63 and len(reply) == size + 1, "unexpected read reply")
        part = reply[1:]
        if stage.endswith(" A"):
            require(address not in seen, "overlap")
            seen[address] = part
        else:
            require(seen[address] == part, f"pass mismatch at 0x{address:06X}")
        count += size
        require(ev["Received"] == count, "incorrect running count")
        if address == 0x47FC0:
            verify_header(b"".join(seen[a] for a, _ in HEAD), ident)
    require(len(blocks) == len(expected) and report["Status"] == "complete" and final["Kind"] == "complete"
            and count == total == final["Received"] == final["Total"], "incomplete, stopped or unsuccessful read")
    header = b"".join(seen[a] for a, _ in HEAD)
    data = b"".join(seen[a] for a, _ in CAL) if cal else b""
    if cal:
        require(len(data) == 29216 and len({seen[a] for a, _ in CAL}) > 1 and
                not set(data) <= {0, 255}, "empty or repeating data")
    require(sha(header) == report["HeaderSHA256"] and
            (sha(data) if cal else "") == report["CalibrationSHA256"], "digest mismatch")
    return "matched", header, data, None


def verify_hex(text, header, data):
    """Accept only the record types and coverage emitted by this version."""
    lines = text.splitlines()
    require(lines[0] == ":020000040004F6" and lines[-1] == ":00000001FF", "unexpected HEX start or end")
    represented = {}
    for line in lines[1:-1]:
        require(line.startswith(":"), "missing HEX record prefix")
        b = HEX(line[1:])
        require(len(b) == 21 and b[0] == 16 and b[3] == 0 and sum(b) % 256 == 0, "HEX data record")
        a = 0x40000 + int.from_bytes(b[1:3], "big")
        for i, value in enumerate(b[4:-1]):
            require(a + i not in represented, "duplicate HEX address")
            represented[a + i] = value
    expected = dict(enumerate(header, 0x47F80))
    expected.update(enumerate(data, 0x48000))
    require(represented == expected, "HEX coverage or contents differ from the trace")


def load(path):
    with path.open("rb") as f:
        b = f.read(3_000_001)
    require(0 < len(b) <= 3_000_000, "file size outside the supported range")
    return b


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--hex", type=Path, help="Compare the original partial Intel HEX")
    parser.add_argument("--bin", type=Path, help="Compare the calibration-only BIN")
    args = parser.parse_args()
    state, header, data, code = inspect(json.loads(load(args.report)))
    if state == "refused":
        require(not args.hex and not args.bin, "a refusal cannot validate files")
        print(f"Recorded negative reply to service 23, code {code}. No image verified.")
        return 2
    if args.hex:
        verify_hex(load(args.hex).decode("ascii"), header, data)
    if args.bin:
        require(data and load(args.bin) == data, "expected matching calibration-only BIN")
    print(f"Two consistent passes. {len(header)} header bytes and {len(data)} calibration bytes.")
    print("Any supplied files match the trace. Source, mapping and recoverability remain unverified.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, OSError, RecursionError):
        sys.exit("Cannot verify these files. Check the original report for errors or an incomplete read.")
