"""Replay the Lab 0.8 connection test and header report viewer on a virtual port."""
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


def test_receiver(page, shots):
    import hashlib

    def get_bytes(button):
        with page.expect_download() as downloaded:
            page.click(button)
        return downloaded.value.path().read_bytes()

    def upload(data):
        return {"name": "sample.rx", "mimeType": "application/octet-stream", "buffer": data}

    page.click("#rxDemo")
    page.wait_for_selector('#rxSummary:has-text("Synthetic self-test")')
    assert page.locator("#rxMap span:not(.gap)").count() == 15
    assert page.is_hidden("#rxFirst") and page.is_hidden("#rxRest")
    report = json.loads(get_bytes("#rxSave"))
    assert report["FrameCount"] == 4245 and len(report["Checks"]) == 4
    if shots:
        page.screenshot(path=shots / "receiver.png", full_page=True)
    page.set_viewport_size({"width": 390, "height": 850})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.set_viewport_size({"width": 1240, "height": 900})
    fixtures = sorted((ROOT / "firmware/59F/304KiB").glob("*_HW303_*.bin"))
    assert len(fixtures) == 4
    for f in fixtures:
        raw = f.read_bytes()
        page.set_input_files("#rxFile", str(f))
        page.wait_for_selector('#rxSummary:has-text("Local file replay")')
        assert "Known installer" in page.inner_text("#rxIdentity")
        record = json.loads(get_bytes("#rxSave"))
        assert record["LayoutSHA256"] == hashlib.sha256(raw).hexdigest()
        assert record["PayloadSHA256"] == hashlib.sha256(raw[:16384] + raw[81920:]).hexdigest()
        assert not record["TargetFields"] and page.is_hidden("#rxRest")
    # Independent byte fixture, never an ECU image. Includes non-ASCII bytes.
    data = bytearray(bytes(range(256)) * 960)
    header = 0x43F80 - 65536
    for pos, part in [(13, bytes.fromhex("0d 07 8f 19 91")), (18, bytes.fromhex("aa 55 cc 33")),
                      (22, b"18080MZ   "), (32, bytes.fromhex("aa 55 cc 33")),
                      (36, b"55181132   "), (56, b"IAW59FHW303"), (72, b"59FM3 ")]:
        data[header + pos:header + pos + len(part)] = part
    raw = bytearray()
    for i in range(15):
        for j in range(283):
            pos = i * 16384 + j * 58
            frame = b"TESTREPLY!" + data[pos:pos + (28 if j == 282 else 58)]
            raw.extend(frame + bytes([sum(frame) % 256]))
    assert len(raw) == 292455
    page.click("#rxAdvanced summary")
    page.set_input_files("#rxRecords", upload(bytes(raw)))
    page.wait_for_selector('#rxSummary:has-text("Unverified data records")')
    assert page.is_hidden("#rxFirst")
    page.set_input_files("#rxRecords", [upload(bytes(raw)), upload(bytes(raw))])
    page.wait_for_selector("#rxRest:visible")
    assert get_bytes("#rxFirst") == data[:16384]
    assert get_bytes("#rxRest") == data[16384:]
    raw[-1] ^= 1
    page.set_input_files("#rxRecords", upload(bytes(raw)))
    page.wait_for_selector('#rxSummary:has-text("Section 15, record 283")')
    assert all(page.is_hidden(x) for x in ("#rxFirst", "#rxRest", "#rxSave"))
    print("Decoder simulation, 4 references, two input spans, final checksum and mobile layout passed.")


def browser_check(tmp, reports, shots, version='0.8'):
    def uploaded(obj, i):
        return {"name": f"header-{i}.json", "mimeType": "application/json",
                "buffer": json.dumps(obj).encode()}

    def screenshot(page, name):
        if shots:
            page.screenshot(path=shots / (name + ".png"), full_page=True)

    app = build_test_copy(tmp, version)
    traces = [r["Events"][0]["ID"]["Trace"] for r in reports]
    peer = IDPeer([traces[0][:2], *(t[2:] for t in traces)])
    import select
    import termios
    usb_main, usb_port = os.openpty()
    original = termios.tcgetattr(usb_port)
    proc = subprocess.Popen([app], env=dict(os.environ, LAB_TEST_PTY=os.ttyname(peer.slave),
                            LAB_TEST_DRIVER_PTY=os.ttyname(usb_port)),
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
            test_receiver(page, shots)
            assert not peer.requests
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
            assert page.is_disabled("#usbTest")
            page.check("#usbOnly")
            assert page.is_disabled("#ok") and page.is_disabled("#connection")
            page.click("#usbTest")
            page.wait_for_selector("#usbSave:visible")
            assert "PASS" in page.inner_text("#usbResult"), page.inner_text("#usbResult")
            assert termios.tcgetattr(usb_port) == original
            assert not select.select([usb_main], [], [], 0.1)[0] and not peer.requests
            with page.expect_download() as downloaded:
                page.click("#usbSave")
            rate = json.loads(downloaded.value.path().read_bytes())
            assert rate["Status"] == "PASS" and [v["Reported"] for v in rate["Steps"]] == [10400, 62000]
            assert not page.is_checked("#usbOnly") and page.is_disabled("#usbTest")
            screenshot(page, "rates")
            print("Both driver settings read back on a PTY. Original settings restored. No bytes transmitted.")
            assert page.is_disabled("#echoRun")
            # Our original slave fd stays open for inspecting termios. A real
            # last close would release the previous test's Linux TIOCEXCL.
            import fcntl
            fcntl.ioctl(usb_port, termios.TIOCNXCL)
            page.check("#echoOnly")
            assert page.is_disabled("#ok") and page.is_disabled("#usbOnly")
            page.click("#echoRun")
            pattern = b"\x55"*16 + bytes.fromhex("33 CC 55 AA 33 CC 55 AA")
            for baud in (10400, 38400, 62000):
                buf = b""
                while len(buf)<len(pattern):
                    assert select.select([usb_main], [], [], 2)[0], page.inner_text("#echoResult")
                    buf += os.read(usb_main, 100)
                assert buf==pattern
                import fcntl, struct
                config = fcntl.ioctl(usb_port, 0x802c542a, bytes(44))
                assert struct.unpack_from("II", config, 36) == (baud, baud)
                os.write(usb_main, buf[:7])
                os.write(usb_main, buf[7:])
            page.wait_for_selector("#echoSave:visible")
            assert "PASS" in page.inner_text("#echoResult")
            assert not page.is_checked("#echoOnly") and page.is_disabled("#echoRun")
            assert termios.tcgetattr(usb_port) == original and not peer.requests
            assert not select.select([usb_main], [], [], 0.1)[0]
            page.fill("#time10400","-2")
            assert page.is_disabled("#echoSave")
            page.fill("#time10400","961.54")
            page.fill("#time62000","161.29")
            assert "62,000" in page.inner_text("#echoGrid")
            with page.expect_download() as downloaded:
                page.click("#echoSave")
            r=json.loads(downloaded.value.path().read_bytes())
            assert r["Status"]=="PASS" and r["Closed"] and r["Restored"]
            assert all(x["Sent"]==x["Received"]==x["MatchedPrefix"]==24 for x in r["Steps"])
            assert [x["EstimatedBaud"] for x in r["ManualScope"]]==[10400,62000]
            assert "Port" not in r and "Trace" not in r
            if shots:
                page.locator("#echoPanel").screenshot(path=shots/"echo.png")
            page.set_viewport_size({"width":380,"height":760})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.set_viewport_size({"width":1240,"height":900})
            # Our original slave fd stays open for inspecting termios. A real
            # last close would release the previous test's Linux TIOCEXCL.
            import fcntl
            fcntl.ioctl(usb_port, termios.TIOCNXCL)
            page.check("#echoOnly")
            page.click("#echoRun")
            page.wait_for_selector("#echoSave:visible")
            assert "STOPPED" in page.inner_text("#echoResult")
            assert os.read(usb_main,100)==pattern and not select.select([usb_main],[],[],0.1)[0]
            assert termios.tcgetattr(usb_port)==original and not peer.requests
            assert page.is_disabled("#time38400") and page.input_value("#time10400")==""
            print("Powered echo on a virtual port passed. Rates, exact bytes, scope fields, no-echo stop and restore checked.")
            if version == "0.8.1":
                for baud in (38400, 62000, 10400):
                    fcntl.ioctl(usb_port,termios.TIOCNXCL)
                    page.check("#echoOnly")
                    page.select_option("#echoMode",str(baud))
                    assert page.is_disabled("#echoRun") and page.is_hidden("#echoSave")
                    page.check("#echoOnly")
                    page.click("#echoRun")
                    buf = b""
                    while len(buf)<len(pattern):
                        assert select.select([usb_main], [], [], 2)[0]
                        buf += os.read(usb_main,100)
                    assert buf == pattern
                    cfg = fcntl.ioctl(usb_port,0x802c542a,bytes(44))
                    assert struct.unpack_from("II",cfg,36) == (baud,baud)
                    os.write(usb_main,buf)
                    page.wait_for_selector("#echoSave:visible")
                    assert not select.select([usb_main],[],[],0.1)[0]
                    assert termios.tcgetattr(usb_port) == original and not peer.requests
                    assert page.inner_text("#echoGrid").count("Skipped")==2
                    assert page.is_enabled(f"#time{baud}")
                    with page.expect_download() as downloaded:
                        page.click("#echoSave")
                    assert downloaded.value.suggested_filename == f"59F-cable-echo-{baud}.json"
                    r=json.loads(downloaded.value.path().read_bytes())
                    assert r["Status"]=="PASS" and r["Mode"]==str(baud)
                    assert [s["Requested"] for s in r["Steps"]]==[baud]
                    assert r["ManualScope"]==[] and r["Restored"] and r["Closed"]
                    if shots and baud==62000:
                        page.locator("#echoPanel").screenshot(path=shots/"only62000.png")
                print("Three isolated one-burst settings, measured PTY rates, output names and fresh confirmations passed.")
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
            assert r["Tool"] == "59F Lab "+version and r["MatchingIDs"] == 3 and r["Status"] == "PASS"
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
        os.close(usb_main)
        os.close(usb_port)
        peer.close()
    assert not peer.errors
    print("Three refusals verified offline. Corrupt report rejected. Four virtual connection exchanges passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version",choices=("0.8","0.8.1"),default="0.8")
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
        browser_check(Path(folder), records, args.artifacts, args.version)
    if args.full:
        spec = importlib.util.spec_from_file_location("checker08", ROOT / "lab" / args.version / "check_capture.py")
        checker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(checker)
        with tempfile.TemporaryDirectory() as folder:
            test_flash(Path(folder), None, version=args.version, checker=checker)
        with tempfile.TemporaryDirectory() as folder:
            test_diagnostics(Path(folder), args.version)
