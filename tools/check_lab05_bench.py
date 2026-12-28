"""Recheck the 0.5 bench result offline. Only the memory exchange is public."""
import argparse
import json
from pathlib import Path
import sys

from check_lab04_bench import exchange, identity, require

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lab/0.5"))
import check_capture

# The only two common lines needed to reproduce the memory-service result.
MEMORY_PAIR = ["TX  85 10 F1 23 04 7F 80 20 CC",
               "RX  85 10 F1 23 04 7F 80 20 CC 83 F1 10 7F 23 11 37"]
REQUEST = bytes.fromhex("23 04 7F 80 20")
NEGATIVE = bytes.fromhex("7F 23 11")


def check_pair(pair):
    # Independent parsers, one specifically requiring the observed cable echo.
    require(exchange(pair, REQUEST) == NEGATIVE, "invalid negative response")
    require(check_capture.exchange(pair, REQUEST) == NEGATIVE, "Lab checker disagreed")
    require(pair == MEMORY_PAIR, "different diagnostic bytes")


def check_run(report, original):
    require(report["Tool"] == "59F Lab 0.5" and report["Scope"] == "header"
            and report["Status"] == "error", "wrong trial")
    require(check_capture.inspect(report) == ("refused", None, None, "11"), "unconfirmed refusal")
    events = report["Events"]
    require([e["Kind"] for e in events] == ["id", "block", "error"], "unexpected sequence")
    first, block, stop = events
    require(first["ID"]["Trace"] == original["Trace"] and identity(first["ID"]) == identity(original),
            "ID exchange differs from the original capture")
    require(block["Stage"] == stop["Stage"] == "Header A"
            and block["Address"] == stop["Address"] == "0x047F80"
            and block["Requested"] == stop["Requested"] == 32
            and stop["Code"] == "11" and all(e["Received"] == 0 and e["Total"] == 160 for e in events),
            "wrong stop point or count")
    check_pair(block["Trace"])


def check_private(id_file, paths):
    require(len(paths) == 3 and len({p.resolve() for p in paths}) == 3, "expected the three project reports")
    orig = json.loads(check_capture.load(id_file))
    captures = [json.loads(check_capture.load(path)) for path in paths]
    for capture in captures:
        check_run(capture, orig)
    print("All nine exchanges checked. The three reports have identical request and response bytes.")
    print("Matched the prior Lab ID. Each run ended on the first memory request with zero data bytes.")
    return captures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id", type=Path, help="Private Lab 0.4 ID JSON")
    parser.add_argument("reports", nargs="*", type=Path, help="Three private 0.5 header JSON files")
    args = parser.parse_args()
    check_pair(MEMORY_PAIR)
    print("Recorded memory exchange verified. Exact echo, reply 7F 23 11 and valid checksums.")
    if args.reports or args.id:
        if not args.id or len(args.reports) != 3:
            parser.error("Use --id ID.json followed by the three 0.5 reports")
        check_private(args.id, args.reports)
