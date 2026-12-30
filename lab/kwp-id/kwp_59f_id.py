#!/usr/bin/env python3
"""59F KWP ID 1.0. Two fixed diagnostic frames. Replay never opens a port."""

import argparse
import json
import re
import sys
import tempfile
import time
from pathlib import Path


START = bytes.fromhex("81 10 F1 81 03")
ID = bytes.fromhex("82 10 F1 21 80 24")
EXPECTED = {"Part": "55181132", "Hardware": "IAW59FHW303", "Software": "18080MZ",
            "Family": "59FM3", "ISO": "0D 07 8F 19 91"}
LIMIT = 290
TIMEOUT = 0.950
WAITING = {"silence", "zero_only", "echo_only", "partial_echo", "partial_frame"}
NOTES = {
    "silence": "No bytes arrived. There was no visible KKL echo.",
    "zero_only": "Only zero bytes arrived. They cannot acknowledge Start.",
    "echo_only": "Only the KKL echo arrived. No ECU frame followed.",
    "partial_echo": "Only a prefix of the transmitted bytes arrived.",
    "partial_frame": "The received bytes do not form a complete reply.",
    "negative": "A complete ECU negative response was received. Stopped.",
    "different_id": "Valid reply, but the ID differs from the project ECU.",
    "project_id": "The five public ID fields match the project ECU.",
}


def hx(data):
    return data.hex(" ").upper()


def identity(record):
    def field(start, end):
        raw = record[start:end]
        if all(32 <= b <= 126 for b in raw):
            return raw.decode("ascii").strip()
        return ""

    return {"Part": field(0, 11), "Hardware": field(11, 22), "Software": field(23, 34),
            "Family": field(36, 42), "ISO": hx(record[42:47])}


def inspect(tx, raw):
    """Validate a single Lab-style exchange, retaining the original bytes."""
    if tx not in (START, ID):
        raise ValueError("Expected the fixed Start or ID request")
    rx = raw.lstrip(b"\x00") if tx == START else raw
    echo = rx.startswith(tx)
    reply = rx[len(tx):] if echo else rx
    info = {"TX": hx(tx), "RX": hx(raw), "LeadingZeros": len(raw) - len(rx),
            "Echo": echo, "Reply": hx(reply)}

    def result(status, **extra):
        return dict(info, Status=status, **extra)

    if len(raw) > LIMIT:
        return result("overflow")
    if not raw:
        return result("silence")
    if not rx:
        return result("zero_only")
    if not reply:
        return result("echo_only")
    if not echo and tx.startswith(reply):
        return result("partial_echo")
    if len(reply) < 3:
        return result("partial_frame")
    if (reply[0] & 0xC0) != 0x80 or reply[1:3] != b"\xF1\x10":
        return result("wrong_header")
    size, pos = reply[0] & 63, 3
    if not size:
        if len(reply) < 4:
            return result("partial_frame")
        size, pos = reply[3], 4
        if not size:
            return result("empty_frame")
    total = pos + size + 1
    if len(reply) < total:
        return result("partial_frame", ExpectedBytes=total)
    if len(reply) > total:
        return result("trailing_bytes")
    if (sum(reply[:-1]) & 255) != reply[-1]:
        return result("bad_checksum")
    payload = reply[pos:-1]
    if payload[0] == 0x7F and len(payload) == 3 and payload[1] == tx[3]:
        return result("negative", NRC=hx(payload[2:]))
    if tx == START and len(payload) == 3 and payload[0] == 0xC1:
        return result("start_ok", Keywords=hx(payload[1:]))
    if tx == ID and len(payload) == 63 and payload[:2] == b"\x61\x80":
        fields = identity(payload[2:])
        if not all(fields.values()):
            return result("invalid_id_fields")
        return result("project_id" if fields == EXPECTED else "different_id", ID=fields)
    return result("unexpected_payload")


def elapsed_ms(since):
    return round((time.monotonic() - since) * 1000, 2)


def exchange(port, report, tx, origin):
    """Do not shorten the response window on a local echo or a USB fragment."""
    if tx not in (START, ID):
        raise ValueError("Only Start and ID are supported")
    if tx == START and report["Exchanges"]:
        raise ValueError("Start was already attempted")
    if tx == ID and (len(report["Exchanges"]) != 1 or report["Exchanges"][0]["Status"] != "start_ok"):
        raise ValueError("ID requires one valid start")
    event = {"OffsetMs": elapsed_ms(origin), "TX": hx(tx), "Chunks": [], "RX": "",
             "Status": "write_incomplete"}
    report["Exchanges"].append(event)
    if port.write(tx) != len(tx):
        raise OSError("Short serial write")
    began = time.monotonic()
    deadline = began + TIMEOUT
    raw = bytearray()
    event["Status"] = "receiving"
    try:
        while time.monotonic() < deadline:
            part = port.read(min(port.in_waiting or 1, LIMIT + 1 - len(raw)))
            if not part:
                continue
            raw.extend(part)
            event["Chunks"].append({"EndMs": elapsed_ms(began), "Bytes": len(part)})
            status = inspect(tx, bytes(raw))["Status"]
            if status in WAITING:
                continue
            # Check the inter-request gap for late bytes. The final ID
            # has a shorter guard because there is no further request.
            if status in {"start_ok", "project_id", "different_id"}:
                event["FrameCompleteMs"] = event["Chunks"][-1]["EndMs"]
                time.sleep(0.060 if tx == START else 0.020)
                pending = min(port.in_waiting, LIMIT + 1 - len(raw))
                if pending:
                    extra = port.read(pending)
                    raw.extend(extra)
                    event["Chunks"].append({"EndMs": elapsed_ms(began), "Bytes": len(extra)})
            break
    finally:
        event["RX"] = hx(raw)
        event["ElapsedMs"] = elapsed_ms(began)
    event.update(inspect(tx, bytes(raw)))
    return event


def identify(port, report):
    """Once per invocation, with the same nominal delays as Lab 0.9."""
    origin = time.monotonic()
    time.sleep(0.400)
    port.reset_input_buffer()
    port.break_condition = True
    low = time.monotonic()
    try:
        time.sleep(0.025)
    finally:
        port.break_condition = False
    high = time.monotonic()
    time.sleep(0.025)
    port.reset_input_buffer()
    report["BreakHeldMs"] = round((high - low) * 1000, 2)
    report["BreakReleaseToStartMs"] = elapsed_ms(high)
    first = exchange(port, report, START, origin)
    if first["Status"] != "start_ok":
        return first["Status"]
    return exchange(port, report, ID, origin)["Status"]


def trace_pairs(data):
    """Take only the opening exchanges. Ignore any pre-decoded verdicts."""
    if "Events" in data:
        data = data["Events"][0]["ID"]
    if "Exchanges" in data:
        for event in data["Exchanges"][:2]:
            yield bytes.fromhex(event["TX"]), bytes.fromhex(event["RX"])
        return
    lines = data["Trace"][:4]
    for i in range(0, len(lines), 2):
        tx, rx = lines[i].strip(), lines[i + 1].strip()
        if not tx.startswith("TX ") or not (rx == "RX" or rx.startswith("RX ")):
            raise ValueError("Missing TX/RX pair")
        yield bytes.fromhex(tx[2:]), bytes.fromhex(rx[2:])


def replay(data, report):
    pairs = trace_pairs(data)
    for expected in (START, ID):
        pair = next(pairs, None)
        if not pair:
            return "missing_exchange"
        tx, raw = pair
        if tx != expected:
            return "unexpected_request"
        if len(raw) > LIMIT + 1:
            return "overflow"
        event = inspect(tx, raw)
        report["Exchanges"].append(event)
        if event["Status"] != "start_ok":
            return event["Status"]


def live(name, report):
    import serial
    port = serial.Serial(port=None, baudrate=10400, bytesize=8, parity="N",
                         stopbits=1, timeout=0.010, write_timeout=1)
    port.dtr = port.rts = False
    port.port = name
    with port:
        return identify(port, report)


def show(report):
    for e in report["Exchanges"]:
        which = "Start" if e["TX"] == hx(START) else "ID"
        print(f"{which}  TX {e['TX']}  |  {e['Status']}")
        if which == "Start":
            print("  RX", e["RX"] or "(empty)")
        else:
            print("  RX", len(e["RX"].split()), "bytes")
        if "Echo" in e:
            print("  Echo", e["Echo"], "| leading zeros", e["LeadingZeros"],
                  "| remaining bytes", len(e["Reply"].split()))
        if "NRC" in e:
            print("  ECU negative response", e["NRC"])
        if "ID" in e:
            print(" ", " | ".join(e["ID"].values()))
    result = report["Result"]
    print("Result", result, NOTES.get(result, ""))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--replay", type=Path, help="offline Lab ID, header or session JSON")
    mode.add_argument("--port", help="isolated powered bench KKL only, e.g. COM3")
    args = parser.parse_args(argv)
    report = {"Tool": "59F KWP ID 1.0", "Exchanges": []}
    if args.replay:
        print("OFFLINE replay of saved bytes. No port opened.")
        try:
            with args.replay.open("rb") as f:
                content = f.read(4_194_305)
            if len(content) > 4_194_304:
                raise ValueError("Log too large")
            report["Result"] = replay(json.loads(content.decode("utf-8-sig")), report)
        except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError, RecursionError):
            print("Cannot read a supported raw TX/RX log.", file=sys.stderr)
            return 2
    else:
        if not re.fullmatch(r"(?i:COM[1-9][0-9]{0,3})|/dev/tty(?:USB|ACM)[0-9]+", args.port):
            parser.error("Use a local KKL port such as COM3 or /dev/ttyUSB0")
        print("Bench ID only. Leave power steady. No memory read or write.")
        report.update(Mode="serial", Baud=10400)
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=".",
                                             prefix="59F-kwp-id-", suffix=".json",
                                             delete=False) as out:
                try:
                    report["Result"] = live(args.port, report)
                except ImportError:
                    print("Install pySerial with python -m pip install pyserial==3.5", file=sys.stderr)
                    report["Result"] = "missing_pyserial"
                except (OSError, ValueError, AttributeError, KeyboardInterrupt) as exc:
                    print("Serial check stopped.", str(exc), file=sys.stderr)
                    report["Result"] = "interrupted" if isinstance(exc, KeyboardInterrupt) else "serial_error"
                json.dump(report, out, indent=2)
            print("Private log", Path(out.name).name)
        except OSError as exc:
            print("Log error.", str(exc), file=sys.stderr)
            return 2
    show(report)
    return 0 if report["Result"] == "project_id" else 1


if __name__ == "__main__":
    sys.exit(main())
