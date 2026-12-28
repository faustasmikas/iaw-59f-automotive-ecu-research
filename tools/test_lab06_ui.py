"""Replay the Lab 0.6 connection test and header report viewer on a virtual port."""
import argparse
import copy
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from playwright.sync_api import sync_playwright

from check_lab05_bench import MEMORY_PAIR, check_private
from test_lab04_ui import build_test_copy, run as test_diagnostics
from test_lab05_ui import ID, Peer, run as test_flash

ROOT = Path(__file__).resolve().parents[1]


def fixture():
    def pair(tx, payload):
        def checksum(b):
            return b + bytes([sum(b) % 256])
        request = checksum(bytes([128 + len(tx), 16, 241]) + tx)
        reply = checksum(bytes([128 + len(payload), 241, 16]) + payload)
        return ["TX  " + request.hex(" ").upper(), "RX  " + (request + reply).hex(" ").upper()]

    trace = pair(b"\x81", b"\xc1\xef\x8f") + pair(b"\x21\x80", b"\x61\x80" + ID)
    event = {"Stage": "Header A", "Address": "0x047F80", "Requested": 32, "Total": 160, "Received": 0}
    return {"Tool": "59F Lab 0.5", "Scope": "header", "Status": "error", "Port": "COM3", "Events": [
        {"Kind": "id", "ID": {"Port": "COM3", "Trace": trace}, "Total": 160, "Received": 0},
        dict(event, Kind="block", Trace=MEMORY_PAIR),
        dict(event, Kind="error", Code="11")
    ]}


class IDPeer(Peer):
    def send(self, tx):
        i = len(self.requests)
        if i >= 4 or tx != bytes.fromhex(self.saved[i][0][3:]):
            raise AssertionError("Unexpected connection test request")
        self.requests.append(tx)
        rx = bytes.fromhex(self.saved[i][1][3:])
        os.write(self.master, rx[:3])
        os.write(self.master, rx[3:])


def browser_check(tmp, reports, shots):
    def uploaded(obj, i):
        return {"name": f"header-{i}.json", "mimeType": "application/json",
                "buffer": json.dumps(obj).encode()}

    def screenshot(page, name):
        if shots:
            page.screenshot(path=shots / (name + ".png"), full_page=True)

    app = build_test_copy(tmp, "0.6")
    traces = [r["Events"][0]["ID"]["Trace"] for r in reports]
    peer = IDPeer([traces[0][:2], *(t[2:] for t in traces)])
    proc = subprocess.Popen([app], env=dict(os.environ, LAB_TEST_PTY=os.ttyname(peer.slave)),
                            text=True, stdout=subprocess.PIPE)
    try:
        url = next(x.strip() for x in proc.stdout if x.startswith("http:"))
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=shutil.which("chromium"), headless=True)
            page = browser.new_page(accept_downloads=True, viewport={"width": 1240, "height": 900})
            page.on("pageerror", lambda exc: peer.errors.append(str(exc)))
            page.set_default_timeout(7000)
            page.goto(url)
            page.wait_for_selector("#refresh:enabled")
            page.click("[data-tab=flash]")
            assert page.is_hidden("#setup") and page.is_hidden("#checkFlash") and page.is_disabled("#readFlash")
            page.set_input_files("#headerLogs", [uploaded(r, i) for i, r in enumerate(reports)])
            page.wait_for_selector('#headerSummary:has-text("3 of 3")')
            assert page.locator("#headerResults .cell").count() == 3
            assert page.inner_text("#headerResults").count("7F 23 11") == 3
            assert page.is_hidden("#saveFlashHex") and page.is_hidden("#saveFlashBin")
            assert not peer.requests
            screenshot(page, "offline")
            bad = copy.deepcopy(reports[0])
            bad["Events"][1]["Trace"][1] += " 00"
            page.set_input_files("#headerLogs", uploaded(bad, 4))
            page.wait_for_selector('#headerSummary:has-text("0 of 1")')
            assert page.locator("#headerResults .cell").count() == 1
            assert page.is_disabled("#readFlash") and not peer.requests
            page.click("[data-tab=cable]")
            assert page.is_disabled("#connection")
            page.select_option("#port", "/dev/ttyUSB42")
            assert page.is_disabled("#connection")
            page.check("#ok")
            assert page.is_enabled("#connection") and not peer.requests
            page.click("#connection")
            page.wait_for_selector("#saveConnection:enabled")
            assert not page.is_checked("#ok")
            assert "3 / 3 IDs" in page.inner_text("#connectionMsg")
            assert page.locator("#connectionSteps .cell").count() == 4
            assert page.is_disabled("#save")
            with page.expect_download() as downloaded:
                page.click("#saveConnection")
            raw = downloaded.value.path().read_bytes()
            r = json.loads(raw)
            assert r["Tool"] == "59F Lab 0.6" and r["MatchingIDs"] == 3 and r["Status"] == "PASS"
            assert all(x["Echo"] and x["ChecksumValid"] for x in r["Exchanges"])
            assert [x["ReplyBytes"] for x in r["Exchanges"]] == [7, 67, 67, 67]
            assert all(w not in raw for w in [b"Trace", b"ProgrammingDate", b"SerialNumber", b"Time"])
            assert len(peer.requests) == 4 and not peer.errors
            screenshot(page, "connection")
            page.set_viewport_size({"width": 390, "height": 850})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            screenshot(page, "mobile")
            browser.close()
    finally:
        proc.terminate()
        proc.wait(timeout=5)
        peer.close()
    assert not peer.errors
    print("Three refusals verified offline. Corrupt report rejected. Four virtual connection exchanges passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="Also test flash, diagnostics and comparison")
    parser.add_argument("--id", type=Path)
    parser.add_argument("--reports", type=Path, nargs=3)
    parser.add_argument("--artifacts", type=Path, help="Screenshots with synthetic data only")
    args = parser.parse_args()
    if bool(args.id) != bool(args.reports) or (args.artifacts and args.id):
        parser.error("Use --id with three --reports and without --artifacts")
    if args.artifacts:
        args.artifacts.mkdir(parents=True, exist_ok=True)
    records = check_private(args.id, args.reports) if args.id else [fixture() for _ in range(3)]
    with tempfile.TemporaryDirectory() as folder:
        browser_check(Path(folder), records, args.artifacts)
    if args.full:
        spec = importlib.util.spec_from_file_location("checker06", ROOT / "lab/0.6/check_capture.py")
        checker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(checker)
        with tempfile.TemporaryDirectory() as folder:
            test_flash(Path(folder), None, version="0.6", checker=checker)
        with tempfile.TemporaryDirectory() as folder:
            test_diagnostics(Path(folder), "0.6")
