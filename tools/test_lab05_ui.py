"""Linux/amd64 KKL tests for Lab 0.5. Use a PTY only, never a serial adapter."""
import argparse
import copy
import fcntl
import hashlib
import json
import os
from pathlib import Path
import pty
import select
import shutil
import subprocess
import sys
import tempfile
import termios
import threading
import time
import tty

from playwright.sync_api import sync_playwright
from test_lab04_ui import build_test_copy, run as test_diagnostics
from check_lab04_bench import identity
from check_lab05_bench import check_private, check_run

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lab/0.5"))
import check_capture

HEX = bytes.fromhex
ID = (b"55181132   IAW59FHW303\x0018080MZ    \0\00059FM3 "
      + HEX("0D078F1991") + b" " * 11 + HEX("240229"))
HEADER = (b"\x55" * 13 + HEX("0D078F1991AA55CC33") + b"18080MZ   "
          + HEX("AA55CC33") + b"55181132   " + b"\x99" * 9 + b"IAW59FHW303"
          + b"\x55" * 5 + b"59FM3 " + b"\xff\xff")
CAL = hashlib.shake_256(b"59F Lab test data only").digest(29216)
assert len(ID) == 61 and len(HEADER) == 80
HEAD_BLOCKS = [(0x47F80, 32), (0x47FA0, 32), (0x47FC0, 16)]
CAL_BLOCKS = [(a, 32) for a in range(0x48000, 0x4F220, 32)]


class Peer:
    def __init__(self, saved=None):
        self.master, self.slave = pty.openpty()
        tty.setraw(self.slave)
        self.stop = threading.Event()
        self.errors = []
        self.requests = []
        self.mode = ""
        self.saved = saved
        self.thread = threading.Thread(target=self.respond, daemon=True)
        self.thread.start()

    def close(self):
        self.stop.set()
        self.thread.join(timeout=3)
        os.close(self.master)
        os.close(self.slave)

    def send(self, tx):
        assert tx[0] == 0x80 + len(tx) - 4 and tx[1:3] == HEX("10 F1")
        assert sum(tx[:-1]) % 256 == tx[-1]
        request = tx[3:-1]
        number = len(self.requests)
        if self.mode == "bench":
            # Only the three recorded TX/RX pairs. A fourth request must fail.
            if number >= 3 or tx != HEX(self.saved[2 * number][3:]):
                raise AssertionError("Unexpected request during bench replay")
            self.requests.append(request)
            os.write(self.master, HEX(self.saved[2 * number + 1][3:]))
            return
        if number == 0:
            assert request == HEX("81")
            body = HEX("C1 EF 8F")
        elif number == 1:
            assert request == HEX("21 80")
            body = HEX("61 80") + (ID if self.mode != "other" else ID.replace(b"18080", b"18120"))
        else:
            assert len(request) == 5 and request[0] == 0x23
            addr, size = int.from_bytes(request[1:4], "big"), request[4]
            assert ((addr, size) in HEAD_BLOCKS or
                    (0x48000 <= addr < 0x4F220 and addr % 32 == 0 and size == 32))
            if self.mode == "echo":
                self.requests.append((addr, size))
                os.write(self.master, tx)
                return
            if self.mode == "reject":
                body = HEX("7F 23 11")
            else:
                data, pos = (HEADER, addr - 0x47F80) if addr < 0x48000 else (CAL, addr - 0x48000)
                body = b"\x63" + data[pos:pos + size]
                if self.mode == "changed" and number == 5:
                    # Change a byte outside the ID fields to test whole-block comparison.
                    body = body[:1] + bytes([body[1] ^ 1]) + body[2:]
            request = (addr, size)
        self.requests.append(request)
        if self.mode == "reject" and self.saved and number < 2:
            # Only these two diagnostic exchanges are from the physical ECU.
            # Everything after them is synthetic, including the refusal.
            assert tx == HEX(self.saved[2 * number][3:])
            os.write(self.master, HEX(self.saved[2 * number + 1][3:]))
            return
        msg = bytes([0x80 + len(body), 0xF1, 0x10]) + body
        wait = b""
        if self.mode == "complete" and number in (25, 1000):
            wait = HEX("83 F1 10 7F 23 78")
            wait += bytes([sum(wait) % 256])
        reply = tx + wait + msg + bytes([sum(msg) % 256])
        # Return the echo in fragments. Include some replies split mid-frame.
        os.write(self.master, reply[:4])
        if number % 40 == 0:
            time.sleep(.002)
        os.write(self.master, reply[4:])

    def respond(self):
        try:
            stream = b""
            while not self.stop.is_set():
                if select.select([self.master], [], [], .1)[0]:
                    stream += os.read(self.master, 256)
                    while stream and len(stream) >= (stream[0] & 63) + 4:
                        n = (stream[0] & 63) + 4
                        self.send(stream[:n])
                        stream = stream[n:]
        except Exception as exc:
            self.errors.append(repr(exc))


def must_fail(check, *args):
    try:
        check(*args)
    except ValueError:
        return
    raise AssertionError("Corrupt export passed the independent checker")


def exercise(page, peer, artifacts, reports=None, checker=check_capture):
    def save(name, filename):
        with page.expect_download() as downloaded:
            page.click("#" + name)
        data = downloaded.value.path().read_bytes()
        if artifacts:
            (artifacts / filename).write_bytes(data)
        return data

    def shot(name):
        if artifacts:
            page.screenshot(path=artifacts / (name + ".png"), full_page=True)

    def begin(mode, action="checkFlash"):
        peer.mode = mode
        peer.requests.clear()
        fcntl.ioctl(peer.slave, termios.TIOCNXCL)
        page.check("#ok")
        page.click("#" + action)
        page.wait_for_selector("#flashStop:visible")

    def finish(timeout=7000):
        page.wait_for_selector("#saveFlash:visible:enabled", timeout=timeout)
        assert not peer.errors, peer.errors
        assert not page.is_checked("#ok")
        assert page.is_disabled("#readFlash")

    page.set_default_timeout(7000)
    page.select_option("#port", "/dev/ttyUSB42")
    page.click("[data-tab=flash]")
    if page.locator("#experiment").count():
        page.click("#experiment > summary")
    assert page.is_disabled("#checkFlash") and page.is_disabled("#readFlash")
    page.check("#ok")
    assert page.is_enabled("#checkFlash") and page.is_disabled("#readFlash")
    shot("initial")
    if reports:
        for capture in reports:
            first, block, _ = capture["Events"]
            peer.saved = first["ID"]["Trace"] + block["Trace"]
            begin("bench")
            finish()
            assert len(peer.requests) == 3 and not peer.errors
            assert "ECU code 11" in page.inner_text("#flashMsg")
            assert page.locator("#flashProgress").evaluate("el => el.value") == 0
            assert page.is_hidden("#saveFlashBin") and page.is_hidden("#saveFlashHex")
            assert page.is_hidden("#flashDigest")
            check_run(json.loads(save("saveFlash", "replay.json")), first["ID"])
            page.check("#ok")
            assert page.is_disabled("#readFlash")
        print("Replayed three physical refusals on a virtual port. JSON only, no image or calibration step.")
        return
    begin("other")
    finish()
    assert len(peer.requests) == 2 and "before reading memory" in page.inner_text("#flashMsg")
    for mode, expected, count in (("reject", "ECU code 11", 3), ("echo", "echo only", 3),
                                  ("changed", "changed between", 6)):
        begin(mode)
        finish()
        assert len(peer.requests) == count, peer.requests
        assert expected in page.inner_text("#flashMsg"), page.inner_text("#flashMsg")
        assert page.is_hidden("#saveFlashBin") and page.is_hidden("#saveFlashHex")
        result = json.loads(save("saveFlash", mode + ".json"))
        assert result["Status"] == "error" and "HeaderSHA256" not in result
        if mode == "reject":
            assert result["Events"][-1]["Code"] == "11"
            assert result["Events"][-2]["Trace"][0].endswith("23 04 7F 80 20 CC")
            assert checker.inspect(result) == ("refused", None, None, "11")
            if peer.saved:
                assert result["Events"][0]["ID"]["Trace"] == peer.saved
            shot("rejected")
            page.set_viewport_size({"width": 390, "height": 840})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            shot("mobile")
            page.set_viewport_size({"width": 1240, "height": 900})
        else:
            must_fail(checker.inspect, result)
    print("Wrong ECU, negative response, echo only, changed bytes and no image on failure passed.", flush=True)
    for mode in ("cancel", "complete"):
        begin("header")
        finish()
        assert peer.requests[2:] == HEAD_BLOCKS * 2
        assert page.is_visible("#saveFlashHex") and page.is_hidden("#saveFlashBin")
        result = json.loads(save("saveFlash", "header.json"))
        assert result["HeaderSHA256"] == hashlib.sha256(HEADER).hexdigest()
        assert result["Status"] == "complete" and len(result["Events"]) == 8
        header_hex = save("saveFlashHex", "header.hex")
        assert checker.inspect(result) == ("matched", HEADER, b"", None)
        checker.verify_hex(header_hex.decode(), HEADER, b"")
        assert header_hex.startswith(b":020000040004F6")
        shot("header")
        begin(mode, "readFlash")
        page.wait_for_selector('#flashTitle:has-text("Calibration A")')
        if mode == "cancel":
            page.click("#flashStop")
            finish()
            time.sleep(.3)
            count = len(peer.requests)
            time.sleep(.3)
            assert count < 30 and len(peer.requests) == count
            assert page.is_hidden("#saveFlashBin") and page.is_hidden("#saveFlashHex")
            assert json.loads(save("saveFlash", "stopped.json"))["Status"] == "stopped"
            page.select_option("#flashPick", "1")
            assert save("saveFlashHex", "header.hex") == header_hex
            print("Stopping retained the trace and the previous header. Starting two full virtual passes.", flush=True)
    page.wait_for_selector('#flashTitle:has-text("Calibration B")', timeout=150000)
    shot("progress")
    finish(150000)
    assert peer.requests[2:] == HEAD_BLOCKS + CAL_BLOCKS + CAL_BLOCKS[::-1] + HEAD_BLOCKS
    assert page.is_visible("#saveFlashHex") and page.is_visible("#saveFlashBin")
    result = json.loads(save("saveFlash", "calibration.json"))
    assert result["Status"] == "complete" and len(result["Events"]) == 1834
    assert result["CalibrationSHA256"] == hashlib.sha256(CAL).hexdigest()
    assert result["Events"][-1]["Received"] == 58592
    assert save("saveFlashBin", "calibration.bin") == CAL
    cal_hex = save("saveFlashHex", "calibration.hex")
    assert checker.inspect(result) == ("matched", HEADER, CAL, None)
    checker.verify_hex(cal_hex.decode(), HEADER, CAL)
    must_fail(checker.verify_hex, header_hex.decode(), HEADER, CAL)
    must_fail(checker.verify_hex, cal_hex.decode(), HEADER, CAL[::-1])
    for damage in ("count", "order", "digest", "checksum", "terminal"):
        bad = copy.deepcopy(result)
        entries = bad["Events"]
        if damage == "count":
            entries.pop(42)
        elif damage == "order":
            entries[300], entries[301] = entries[301], entries[300]
        elif damage == "digest":
            bad["CalibrationSHA256"] = "0" * 64
        elif damage == "checksum":
            entries[72]["Trace"][1] += " FF"
        else:
            entries.pop()
        must_fail(checker.inspect, bad)
    page.check("#ok")
    assert page.is_disabled("#readFlash")
    shot("complete")
    page.click("[data-tab=hx]")
    for name, data in [("hx1", cal_hex), ("hx2", header_hex)]:
        page.set_input_files("#" + name, {"name": name + ".hex", "mimeType": "text/plain", "buffer": data})
    page.wait_for_selector('#hxd:has-text("Coverage differs")')
    assert "29,216 bytes" in page.inner_text("#hxd")
    assert "80 bytes" in page.inner_text("#hxd")
    assert len(peer.requests) == 1834


def run(tmp, artifacts, saved=None, reports=None, version="0.5", checker=check_capture):
    app = build_test_copy(tmp, version)
    peer = Peer(saved)
    proc = subprocess.Popen([app], env=dict(os.environ, LAB_TEST_PTY=os.ttyname(peer.slave)),
                            text=True, stdout=subprocess.PIPE)
    try:
        url = next(x.strip() for x in proc.stdout if x.startswith("http:"))
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=shutil.which("chromium"), headless=True)
            page = browser.new_page(accept_downloads=True, viewport={"width": 1240, "height": 900})
            page.on("pageerror", lambda exc: peer.errors.append(str(exc)))
            page.goto(url)
            try:
                exercise(page, peer, artifacts, reports, checker)
            except Exception:
                print("Browser and peer errors", peer.errors, "last requests", peer.requests[-3:])
                if artifacts:
                    page.screenshot(path=artifacts / "error.png", full_page=True)
                raise
            finally:
                browser.close()
    finally:
        proc.terminate()
        proc.wait(timeout=5)
        peer.close()
    assert not peer.errors, peer.errors
    if not reports:
        print(f"Lab {version} passed. Real-time virtual serial test, 1,834 exchanges, downloads and HEX comparison.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", type=Path, help="Local output directory for synthetic test files")
    parser.add_argument("--diagnostics", action="store_true", help="Also test the earlier diagnostic tabs")
    parser.add_argument("--id", type=Path, help="Replay two private Lab ID exchanges before one synthetic refusal")
    parser.add_argument("--reports", type=Path, nargs=3, help="With --id, replay three private 0.5 reports instead of synthetic flash tests")
    args = parser.parse_args()
    saved = reports = None
    if args.reports and not args.id:
        parser.error("--reports requires the private --id file")
    if args.id:
        if args.artifacts:
            parser.error("Private ID replay and artifact output are mutually exclusive")
        if args.reports:
            reports = check_private(args.id, args.reports)
        else:
            record = json.loads(args.id.read_bytes())
            identity(record)
            saved = record["Trace"]
    if args.artifacts:
        args.artifacts.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        run(Path(folder), args.artifacts, saved, reports)
    if args.diagnostics:
        with tempfile.TemporaryDirectory() as folder:
            test_diagnostics(Path(folder), "0.5")
