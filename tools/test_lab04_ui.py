"""Optional Linux/amd64 integration test. Only a temporary pseudoterminal is opened."""
import csv
import fcntl
import io
import json
import os
from pathlib import Path
import pty
import select
import shutil
import subprocess
import tempfile
import termios
import threading
import time
import tty

from playwright.sync_api import sync_playwright

from check_lab04_bench import OBS, verify_private

ROOT = Path(__file__).resolve().parents[1]
HEX = bytes.fromhex


def build_test_copy(tmp, version="0.4"):
    # The release contains neither this port alias nor the test responder.
    src = tmp / "source"
    shutil.copytree(ROOT / "lab" / version / "source", src)
    file = src / "serial_linux.go"
    code = file.read_text()
    start, end = "func devices() []Device {", "return openTTY(name)"
    if code.count(start) != 1 or code.count(end) != 1:
        raise RuntimeError("Review the Linux test port substitution before running")
    code = code.replace(start, start + '\nreturn []Device{{"/dev/ttyUSB42","Virtual KKL","0403:6001"}}\n}\n'
                        'func unusedDevices() []Device {')
    file.write_text(code.replace(end, 'return openTTY(os.Getenv("LAB_TEST_PTY"))'))
    if version in ("0.7", "0.8", "0.8.1"):
        driver = src / "driver_linux.go"
        text = driver.read_text()
        assert text.count("return openUSBSettings(name)") == 1
        text = text.replace('import (', 'import (\n    "os"', 1)
        driver.write_text(text.replace("return openUSBSettings(name)",
                                       'return openUSBSettings(os.Getenv("LAB_TEST_DRIVER_PTY"))'))
    app = tmp / "virtual-app"
    subprocess.run(["go", "build", "-buildvcs=false", "-o", app, "."], cwd=src, check=True)
    return app


def respond(master, stop, sent, errors):
    # Synthetic replies, including a deliberately different programming date.
    signals = {
        0: "BE3EB811", 3: "0200", 4: "62", 5: "58", 6: "82", 7: "7C",
        11: "32", 12: "1F40", 13: "00", 14: "87", 15: "3F", 17: "0E",
        20: "6700", 21: "B900",
    }
    record = (b"55181132   IAW59FHW303\x0018080MZ    \x00\x0059FM3 "
              + HEX("0D078F1991") + b" " * 11 + HEX("240229"))
    stream = b""
    step = 0
    live_run = 0
    try:
        while not stop.is_set():
            if not select.select([master], [], [], 0.1)[0]:
                continue
            stream += os.read(master, 256)
            while stream and len(stream) >= (stream[0] & 63) + 4:
                n = (stream[0] & 63) + 4
                tx, stream = stream[:n], stream[n:]
                assert sum(tx[:-1]) % 256 == tx[-1]
                sent.append(tx)
                if tx[:-1] == HEX("C133F181"):
                    live_run += 1
                    body = HEX("C1E98F")
                elif tx[:-1] == HEX("8110F181"):
                    body = HEX("C1EF8F")
                elif tx[:-1] == HEX("8210F12180"):
                    body = HEX("6180") + record
                elif tx[:-1] == HEX("8410F11800FF00"):
                    # Only code/status triplets from the public bench notes.
                    body = HEX("5808 0302B1 0300B2 D60078 0120E1 0505E4 0230F4 0110E1 0115E1")
                else:
                    assert tx[:4] == HEX("C233F101") and tx[4] in signals
                    pid = tx[4]
                    if live_run == 2 and pid:
                        entry = OBS[pid]
                        body = HEX("7F0122") if entry is None else bytes([0x41, pid]) + HEX(entry[0])
                    else:
                        if pid == 12:
                            step += 1
                            signals[pid] = f"{5552 + 212 * step:04X}"
                        body = bytes([0x41, pid]) + HEX(signals[pid])
                frame = bytes([0x80 + len(body), 0xF1, 0x10]) + body
                reply = tx + frame + bytes([sum(frame) % 256])
                for i in range(0, len(reply), 4):
                    os.write(master, reply[i:i + 4])
                    time.sleep(0.001)
    except Exception as exc:
        errors.append(repr(exc))


def exercise(page, slave, sent, version="0.4"):
    def save(name):
        with page.expect_download() as downloaded:
            page.click("#" + name)
        return downloaded.value.path().read_bytes()

    def start(name):
        # The fixture keeps one descriptor open across scans.
        fcntl.ioctl(slave, termios.TIOCNXCL)
        page.check("#ok")
        page.click("#" + name)

    page.set_default_timeout(6500)
    page.select_option("#port", "/dev/ttyUSB42")
    assert page.is_disabled("#identify")
    start("identify")
    page.wait_for_selector("#identity .cell")
    saved = save("save")
    assert json.loads(saved)["ProgrammingDate"] == "2024-02-29"
    page.set_input_files("#log", {"name": "id.json", "mimeType": "application/json", "buffer": saved})
    page.wait_for_selector("#log:enabled")
    assert "2024-02-29" in page.inner_text("#identity")
    page.click("[data-tab=faults]")
    example = b"Faults reported:\nFaults found.\nU1600\n\nFaults reported:\nFaults found.\nP0120\n"
    page.set_input_files("#alfa", {"name": "Info.log", "mimeType": "text/plain", "buffer": example})
    page.wait_for_selector('#codes:has-text("P0120")')
    page.select_option("#whichScan", "0")
    assert "U1600" in page.inner_text("#codes") and len(sent) == 2
    start("scan")
    page.wait_for_selector("#saveFault:enabled")
    scan = json.loads(save("saveFault"))
    assert page.locator("#codes .dtc").count() == 8
    page.click("[data-tab=live]")
    page.select_option("#sweeps", "10")
    start("startLive")
    page.wait_for_selector("#csv:enabled", timeout=25000)
    assert page.locator("#readings button").count() == 13 and page.is_visible("#plot")
    rows = list(csv.DictReader(io.StringIO(save("csv").decode("utf-8-sig"))))
    assert len(rows) == 130 and rows[-1]["sweep"] == "10"
    assert [r["value"] for r in rows if r["signal"] == "Vehicle speed"] == ["0"] * 10
    assert [r["value"] for r in rows if r["signal"] == "Coolant"] == ["48"] * 10
    assert json.loads(save("saveLive"))["Events"][-1]["Kind"] == "done"
    # Repeat the stationary bench pattern with three refusals, using synthetic ID data.
    start("startLive")
    page.wait_for_selector("#csv:enabled", timeout=25000)
    assert page.locator("#readings button").count() == 10
    assert page.inner_text("#readings").count("Unavailable") == 3
    rows = list(csv.DictReader(io.StringIO(save("csv").decode("utf-8-sig"))))
    assert len(rows) == 100
    assert {int(r["pid_hex"], 16) for r in rows} == {pid for pid, val in OBS.items() if val}
    verify_private(json.loads(saved), scan, json.loads(save("saveLive")))
    page.select_option("#sweeps", "60")
    start("startLive")
    page.wait_for_selector("#pid0C")
    page.click("#stopLive")
    page.wait_for_selector('#liveMsg:has-text("Stopped")')
    assert len(save("csv").splitlines()) >= 2
    time.sleep(0.3)
    count = len(sent)
    time.sleep(0.5)
    assert count == len(sent)
    page.click("[data-tab=checks]")
    fixture = ROOT / "firmware/Mixed_ID/mrtrasf_Tuning2_mixed.bin"
    page.set_input_files("#first", fixture)
    page.wait_for_selector('#a:has-text("Conflicting identification")')
    page.set_input_files("#second", fixture)
    page.wait_for_selector('#verdict:has-text("identical")')
    page.click("[data-tab=hx]")
    page.set_input_files("#hx1", {"name": "example.hex", "mimeType": "text/plain",
                                  "buffer": b":0400000001020304F2\n:00000001FF\n"})
    page.wait_for_selector("#hxout:enabled")
    assert json.loads(save("hxout"))["tool"] == "59F Lab " + version
    assert count == len(sent)


def run(tmp, version="0.4"):
    app = build_test_copy(tmp, version)
    master, slave = pty.openpty()
    tty.setraw(slave)
    stop, errors, sent = threading.Event(), [], []
    thread = threading.Thread(target=respond, args=(master, stop, sent, errors), daemon=True)
    thread.start()
    proc = subprocess.Popen([app], env=dict(os.environ, LAB_TEST_PTY=os.ttyname(slave)),
                            text=True, stdout=subprocess.PIPE)
    try:
        url = next(x.strip() for x in proc.stdout if x.startswith("http:"))
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=shutil.which("chromium"), headless=True)
            page = browser.new_page(accept_downloads=True)
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.goto(url)
            exercise(page, slave, sent, version)
            browser.close()
    finally:
        stop.set()
        proc.terminate()
        proc.wait(timeout=5)
        thread.join(timeout=2)
        os.close(master)
        os.close(slave)
    assert not errors, errors
    print("Synthetic browser and KKL test passed. ID, DTC, 130 + 100 CSV rows, 3 refusals, stop, BIN and HEX.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        run(Path(folder))
