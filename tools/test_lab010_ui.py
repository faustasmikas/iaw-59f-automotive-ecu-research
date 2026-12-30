"""Linux browser test with two virtual serial ports. Never opens a real port."""
import binascii
import csv
import fcntl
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
from test_lab04_ui import ROOT, respond

CAN, KKL = '/dev/ttyACM43', '/dev/ttyUSB42'


def build(tmp):
    source = tmp / 'source'
    shutil.copytree(ROOT / 'lab/0.10/source', source)
    ls = source / 'serial_linux.go'
    code = ls.read_text()
    for a, b in [
        ('func devices() []Device {', '''func devices() []Device {
        return []Device{{"/dev/ttyUSB42","Virtual KKL","0403:6001"},{"/dev/ttyACM43","Virtual logger","303A:1001"}}
        }
        func unused() []Device {'''),
        ('return openTTY(name)', 'return openTTY(os.Getenv("TEST_KKL"))'),
        ('return openTTYRate(name, 921600)', 'return openTTYRate(os.Getenv("TEST_S3"), 921600)'),
    ]:
        assert code.count(a) == 1
        code = code.replace(a, b)
    ls.write_text(code)
    app = tmp / 'virtual'
    subprocess.run(['go', 'build', '-buildvcs=false', '-o', app, '.'], cwd=source, check=True)
    return app


def send(fd, text):
    b = text.encode('ascii')
    line = b + ('*%04X\n' % binascii.crc_hqx(b, 0)).encode()
    os.write(fd, line[:7])
    os.write(fd, line[7:])


def frames(fd, stop, errors):
    seq = 0
    try:
        while not stop.is_set():
            if seq % 20 == 0:
                send(fd, f'L1,S,{seq},{seq*2540},AA012345,50,0,0,0,OK,PULSE')
            for _ in range(10):
                seq += 1
                if seq % 250 == 73:
                    os.write(fd, b'broken*0000\n')
                else:
                    send(fd, f'L1,A,{seq},{seq*2540},DD,S,7,00140000000000')
            time.sleep(.0254)
    except Exception as exc:
        errors.append(repr(exc))


def run(tmp, app):
    km, ks = pty.openpty()
    cm, cs = pty.openpty()
    tty.setraw(ks)
    tty.setraw(cs)
    logs, errors = [], []
    stop, quiet = threading.Event(), threading.Event()
    obd = threading.Thread(target=respond, args=(km, stop, logs, errors), daemon=True)
    can = threading.Thread(target=frames, args=(cm, quiet, errors), daemon=True)
    proc = subprocess.Popen([app], env=dict(os.environ, HOME=str(tmp), TEST_KKL=os.ttyname(ks),
                            TEST_S3=os.ttyname(cs)), stdout=subprocess.PIPE, text=True)
    try:
        url = next(s.strip() for s in proc.stdout if s.startswith('http://'))
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=shutil.which("chromium"), headless=True)
            page = browser.new_page(viewport={"width": 1220, "height": 1060})
            page.on('pageerror', lambda e: (errors.append(str(e)), print(str(e), flush=True)))
            page.set_default_timeout(10000)
            page.goto(url)
            page.click('[data-tab=capture]')
            page.select_option('#canPort', CAN)
            page.select_option('#canKKL', KKL)
            assert page.is_disabled('#canStart')
            page.check('#canOK')
            page.click('#canStart')
            page.wait_for_timeout(450)
            assert not select.select([km], [], [], 0)[0], 'KKL before heartbeat'
            can.start()
            obd.start()
            for _ in range(60):
                if int(page.inner_text('#obdCount')) >= 4:
                    break
                page.wait_for_timeout(120)
            else:
                raise AssertionError((page.inner_text('#capture'), errors, logs))
            assert '0x0DD' in page.inner_text('#canRows') and 'No ACK' in page.inner_text('#canRows')
            assert 'Engine speed' in page.inner_text('#obdRows')
            if os.environ.get('LAB_SCREEN'):
                page.screenshot(path=os.environ['LAB_SCREEN'], full_page=True)
            page.reload()
            page.wait_for_selector('#canStop:visible')
            assert page.is_disabled('[data-tab=live]')
            page.click('#canStop')
            page.wait_for_selector('#canStart:visible')
            assert not page.is_disabled('[data-tab=live]')
            file = Path(page.inner_text('#canLocation'))
            rows = list(csv.DictReader(file.open()))
            assert rows[-1]['kind'] == 'stop'
            data = [r for r in rows if r['source'] == 'CAN']
            samples = [r for r in rows if r['kind'] == 'sample']
            assert len(samples) >= 4 and len(data) > 250
            assert {r['pid_hex'] for r in samples} == {'05', '0C', '0D'}
            assert int(data[0]['elapsed_us']) < int(samples[0]['elapsed_us']) < int(data[-1]['elapsed_us'])
            assert all(r['data_hex'] == '00140000000000' and r['kind'] == 'no_ack' for r in data)
            assert any(r['seq_gap'] == '1' for r in rows)
            assert not select.select([cm], [], [], 0)[0], 'Logger port transmitted bytes'
            print('Concurrent capture, reload and stop:', len(data), 'attempts,', len(samples), 'OBD readings')
            # Keep the slave open while releasing TIOCEXCL for the second capture.
            fcntl.ioctl(cs, termios.TIOCNXCL)
            page.select_option('#canPort', CAN)
            page.select_option('#canKKL', '')
            page.check('#canOK')
            page.click('#canStart')
            page.locator("#canState", has_text="Recording").wait_for()
            quiet.set()
            page.locator("#canProblem", has_text="heartbeat").wait_for()
            other = Path(page.inner_text('#canLocation'))
            assert other != file
            records = list(csv.DictReader(other.open()))
            assert records[-1]['kind'] == 'interrupted' and not any(r['source'] == 'OBD' for r in records)
            print('CAN-only timeout preserved CSV and released controls')
            browser.close()
    finally:
        quiet.set()
        stop.set()
        proc.terminate()
        proc.wait(timeout=5)
        for t in (can, obd):
            if t.ident:
                t.join(timeout=1)
        for fd in (km, ks, cm, cs):
            os.close(fd)
    assert not errors, errors


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as d:
        path = Path(d)
        run(path, build(path))
