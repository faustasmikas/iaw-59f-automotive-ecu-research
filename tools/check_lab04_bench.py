"""Offline cross-check of the first stationary 59F Lab 0.4 test.

With no arguments, check public observations and 1812 file offsets. Supply ID,
faults and live JSON (in that order) to verify the original private run too.
This is a fixed regression case. A different, healthy ECU can give other data.
"""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
HEX = bytes.fromhex
MASK = 0xBE3EB811
# Order from the MultiECUScan screenshot, paired with Lab status bytes.
CODES = [("P0302", "B1"), ("P0300", "B2"), ("U1600", "78"), ("P0120", "E1"),
         ("P0505", "E4"), ("P0230", "F4"), ("P0110", "E1"), ("P0115", "E1")]
# PID order, observed data after 41 PID, decoded value and unit. None = NRC 22.
OBS = {
    0x0C: ("0000", 0, "rpm"), 0x11: None, 0x0B: ("0C", 12, "kPa"),
    0x04: ("00", 0, "%"), 0x05: None, 0x0F: None, 0x0E: ("80", 0, "°"),
    0x0D: ("00", 0, "km/h"), 0x03: ("0100", 1, "status"),
    0x14: ("0080", 0, "V"), 0x15: ("0080", 0, "V"),
    0x06: ("80", 0, "%"), 0x07: ("80", 0, "%"),
}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def check_reference():
    """Pin the evidence to the M3 installer image. No assumption of equal 1808 code."""
    data = (ROOT / 'firmware/59F/304KiB/IAW59F_M3_HW303_1812-0MZ_71736339.bin').read_bytes()

    def exact(where, expected):
        require(data[where:where + len(expected)] == expected, f"1812 offset {where:05X}")

    supported = {pid for pid in range(1, 33) if MASK & (1 << (32 - pid))}
    require(set(OBS) <= supported and 0x10 not in supported, "advertised channels")
    exact(0x48662, MASK.to_bytes(4, "big"))
    # Table entries are little-endian near offsets in CPU segment 02.
    checks = [(0x05, 0x1E5E6, 0xDBED), (0x0F, 0x1E6CE, 0xDBEB),
              (0x11, 0x1E6F0, 0xDBE9), (0x0B, 0x1E640, 0xDBEA)]
    for pid, handler, state in checks:
        exact(0x7DC + 2 * pid, (handler - 0x1C000).to_bytes(2, "little"))
        exact(handler, HEX("F0 8C C2 FD") + state.to_bytes(2, "little") +
              HEX("F0 E9 DA 02 FC 36 F0 C8 49 80 EA 30 52 28"))
    exact(0x1F6FC, HEX("F01D 4920 2D09 C4EC6A00 F0CC E6FD2200 DA026442 E118 DB00 E108 DB00"))
    exact(0x2ECD4, HEX("F2F85297 F6F89EDB"))
    exact(0x49752, HEX("5000"))
    exact(0x7DC + 2 * 4, HEX("D4 25"))
    exact(0x1E5D4, HEX("F3 FC 4F D1"))
    exact(0x1799E, HEX("F2 FD DA DB"))
    exact(0x179B8, HEX("F2 F9 0A 94"))
    exact(0x4940A, HEX("B0 06"))
    exact(0x17A14, HEX("F7 FC 4F D1"))
    exact(0x1C712, HEX("E6 F9 7E 05"))
    exact(0x1C658, HEX("F4 4D 96 86"))
    for local, word, handler in [(0x30, 0xDC6A, 0x1D634), (0x31, 0xDBAE, 0x1D662),
                                 (0x32, 0xDB9E, 0x1D690), (0x33, 0xDBA4, 0x1D6BE),
                                 (0x34, 0xDBD0, 0x1D6EC), (0x38, 0xDBDA, 0x1D7A4)]:
        exact(0x57E + 6 * (local - 0x30), bytes([local, 0]) +
              (handler - 0x1C000).to_bytes(2, "little") + HEX("0200"))
        require(data[0x48696 + local // 8] & (1 << (local % 8)), "1812 local mask")
        exact(handler, HEX("F2FD") + word.to_bytes(2, "little") + HEX("7C8D"))
        exact(handler + 24, HEX("F2FC") + word.to_bytes(2, "little") + HEX("66FC FF00"))


def exchange(trace, command, functional=False):
    """Independently verify one short-format KKL request, exact echo and response."""
    require(len(trace) == 2, "trace pair")
    tx, rx = trace
    require(tx.startswith("TX ") and rx.startswith("RX "), "trace directions")
    sent, received = HEX(tx[3:]), HEX(rx[3:])
    prefix = bytes([0xC0 + len(command), 0x33] if functional else [0x80 + len(command), 0x10])
    require(sent[:-1] == prefix + b"\xF1" + command, "request address or command")
    require(sum(sent[:-1]) % 256 == sent[-1], "request checksum")
    require(received.startswith(sent), "complete cable echo")
    reply = received[len(sent):]
    require(len(reply) >= 5 and reply[1:3] == HEX("F1 10"), "reply addresses")
    require(reply[0] & 0xC0 == 0x80 and (reply[0] & 63) == len(reply) - 4, "reply length")
    require(sum(reply[:-1]) % 256 == reply[-1], "reply checksum")
    return reply[3:-1]


def identity(record):
    trace = record["Trace"]
    require(exchange(trace[:2], HEX("81")) == HEX("C1 EF 8F"), "physical start")
    p = exchange(trace[2:], HEX("21 80"))
    require(len(p) == 63 and p[:2] == HEX("61 80"), "ID size")
    require(p[2:44] == b"55181132   IAW59FHW303\x0018080MZ    \x00\x0059FM3 ", "M3 ID")
    require(p[44:49] == HEX("0D 07 8F 19 91"), "ISO code")
    return p[2:]


def verify_private(id_file, scan, live):
    require(identity(id_file) == identity(scan["ID"]), "different ID records")
    body = exchange(scan["Trace"], HEX("18 00 FF 00"))
    require(body[:2] == HEX("58 08") and len(body) == 2 + 3 * body[1], "DTC count")
    codes = []
    for i in range(2, len(body), 3):
        hi, lo, status = body[i:i + 3]
        number = (hi & 63) * 256 + lo
        codes.append(("PCBU"[hi >> 6] + f"{number:04X}", f"{status:02X}"))
    require(codes == CODES, "DTC or status mismatch")
    require([(r["Code"], r["Status"]) for r in scan["Faults"]] ==
            [(code, "0x" + status) for code, status in codes], "Lab DTC summary")
    events = live["Events"]
    require(live["Status"] == "Complete" and len(events) == 106, "complete capture")
    require(events[0]["Kind"] == "start" and
            exchange(events[0]["Trace"], HEX("81"), True) == HEX("C1 E9 8F"), "functional start")
    require(events[1]["Kind"] == "mask" and
            exchange(events[1]["Trace"], HEX("01 00"), True) ==
            HEX("41 00") + MASK.to_bytes(4, "big"), "live mask")
    index = 2
    for sweep in range(1, 11):
        for pid, reading in OBS.items():
            if reading is None and sweep > 1:
                continue
            e = events[index]
            index += 1
            require((e["Round"], e["PID"]) == (sweep, f"{pid:02X}"), "request order")
            payload = exchange(e["Trace"], bytes([1, pid]), True)
            if reading is None:
                require(payload == HEX("7F 01 22") and e["Value"] is None and
                        e["Kind"] == "unavailable", "negative reply")
            else:
                data, value, unit = reading
                require(payload == bytes([0x41, pid]) + HEX(data), "PID reply")
                require((e["Value"], e["Unit"], e["Kind"]) == (value, unit, "sample"),
                        "unexpected decoded reading")
    require(index == len(events) - 1 and events[index]["Kind"] == "done", "end of run")


if __name__ == "__main__":
    check_reference()
    print("1812 reference offsets and observed support mask checked.")
    if len(sys.argv) == 4:
        verify_private(*(json.loads(Path(arg).read_bytes()) for arg in sys.argv[1:]))
        print("Private stationary run matched. 110 exchanges, 8 codes, 100 readings, 3 refusals.")
    elif len(sys.argv) != 1:
        sys.exit("Supply the original ID, faults and live JSON files in that order.")
