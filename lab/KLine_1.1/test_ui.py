"""Linux-only virtual K-Line test. Requires Go, Python Playwright and Chromium."""
import os
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile
from playwright.sync_api import sync_playwright, expect


def browser_test(proc, root):
    url = proc.stdout.readline().strip()
    assert url.startswith("http://127.0.0.1:"), url

    def send(action):
        proc.stdin.write(action + "\n")
        proc.stdin.flush()

    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(url)
        loc = page.locator
        expect(loc("#port")).to_be_enabled()
        if os.environ.get("KLINE_SESSION_ZIP"):
            with zipfile.ZipFile(os.environ["KLINE_SESSION_ZIP"]) as z:
                captures = {m.file_size: z.read(m) for m in z.infolist() if m.filename.endswith("/stream.raw")}
                reference = z.read("59F-Lab-logs/flash snff")
            def open_raw(data):
                loc("#raw").set_input_files({"name":"stream.raw", "mimeType":"application/octet-stream", "buffer":data})
                expect(loc("#review")).to_be_enabled()
            open_raw(captures[592])
            expect(loc("#report")).to_contain_text("4 matching spare IDs")
            expect(loc("#save")).to_be_hidden()
            open_raw(captures[377692])
            expect(loc("#report")).to_contain_text("5,472 valid flash records")
            with page.expect_download() as save:
                loc("#save").click()
            assert save.value.path().read_bytes() == reference
            open_raw(captures[377692][:340000])
            expect(loc("#report")).to_contain_text("Incomplete")
            expect(loc("#save")).to_be_hidden()
            expect(loc("#badge")).to_have_text("Idle")
        expect(loc("#start")).to_be_disabled()
        loc("#port").select_option("PTY")
        expect(loc("#start")).to_be_disabled()
        loc("#safe").check()
        loc("#start").click()
        expect(loc("#badge")).to_have_text("Listening")
        expect(loc("#mark")).to_be_disabled()
        send("noise")
        expect(loc("#message")).to_contain_text("No recognized")
        expect(loc("#ask .tag")).to_have_text("")
        send("query")
        expect(loc("#ask .tag")).to_have_text("21 80")
        expect(loc("#answer .tag")).to_have_text("")
        send("answer")
        expect(loc("#answer .tag")).to_have_text("Confirmed")
        for width in (390, 870, 1280):
            page.set_viewport_size({"width": width, "height": 900})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if os.environ.get("KLINE_TEST_SHOTS"):
                page.screenshot(path=str(Path(os.environ["KLINE_TEST_SHOTS"]) / f"model-{width}.png"), full_page=True)
        loc("#mark").click()
        expect(loc("#badge")).to_have_text("Recording read")
        page.close()
        send("rest")
        page = browser.new_page()
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(url)
        loc = page.locator
        expect(loc("#since")).to_have_text("6,144")
        expect(loc("#answer .tag")).to_have_text("Confirmed")
        loc("#stop").click()
        expect(loc("#badge")).to_have_text("Saved")
        expect(loc("#start")).to_be_disabled()
        browser.close()
    assert not errors, errors
    folder, = root.glob("59F-KLine-*")
    summary = json.loads((folder / "summary.json").read_text())
    raw = (folder / "stream.raw").read_bytes()
    assert raw[74:] == bytes([0, 17, 19, 255, 13, 10]) * 1024
    assert summary["Confirmed"] and summary["MarkOffset"] == 74
    assert not summary["Running"] and not summary["Error"] and summary["FileVerified"]
    assert hashlib.sha256(raw).hexdigest() == summary["SHA256"]
    events = [json.loads(row) for row in (folder / "timeline.jsonl").read_text().splitlines()]
    assert events[0]["kind"] == "start" and events[-1]["kind"] == "end"
    pos = stamp = 0
    for event in events[1:]:
        assert event["us"] >= stamp and event["offset"] == pos
        stamp = event["us"]
        pos += event.get("length", 0)
    assert pos == len(raw) == summary["Bytes"]
    assert [row["offset"] for row in events if row["kind"] == "read_marker"] == [74]


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "virtual-test"
        subprocess.run(["go", "test", "-c", "-o", str(exe), "."], check=True,
                       cwd=Path(__file__).resolve().parent / "source")
        process = subprocess.Popen([str(exe), "-test.run=^TestVirtualUI$", "-test.timeout=60s"],
                                   env=dict(os.environ, KLINE_TEST_UI=tmp),
                                   text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        try:
            browser_test(process, Path(tmp))
        finally:
            process.stdin.close()
            process.wait(10)
        assert not process.returncode, process.stdout.read()
    print("Virtual browser capture, marker, tab reopen and saved files passed.")
