"""59F Lab 0.9 integration checks. Linux virtual KKL only, no physical ECU."""
import fcntl
import termios
import json
import os
from pathlib import Path
import select
import shutil
import subprocess
import tempfile

from playwright.sync_api import sync_playwright
from check_guzzi_bench import check_public
from test_lab04_ui import build_test_copy
from test_lab05_ui import ID, Peer

WIDTH = {int(row[0], 16): int(row[4]) for row in check_public() if row[3] == 'positive'}


def packet(body, compact=False):
    a = bytes([len(body)]) if compact else bytes([128+len(body), 241, 16])
    a += body
    return a + bytes([sum(a) % 256])


class DiagnosticPeer(Peer):
    def respond(self):
        buffer = b''
        try:
            while not self.stop.is_set():
                if select.select([self.master], [], [], .1)[0]:
                    buffer += os.read(self.master, 256)
                    while buffer:
                        compact = buffer[0] < 64
                        n = (buffer[0] & 63) + (2 if compact else 4)
                        if len(buffer) < n:
                            break
                        tx, buffer = buffer[:n], buffer[n:]
                        assert sum(tx[:-1]) % 256 == tx[-1]
                        body = tx[1:-1] if compact else tx[3:-1]
                        self.requests.append(body.hex())
                        if compact:
                            assert body[0] == 33 and len(body) == 2
                            answer = bytes([0x61, body[1]]) + bytes(WIDTH[body[1]])
                        else:
                            assert tx[1:3] == bytes([16, 241])
                            answer = {'81': b'\xC1\xEF\x8F', '2180': b'\x61\x80'+ID, '1081': b'\x50\x81',
                                      '1a80': b'\x5A\x80'+ID, '23047f8020': b'\x7F\x23\x11',
                                      '3e01': b'\x7F\x3E\x12', '3e': b'\x7E'}[body.hex()]
                        os.write(self.master, tx + packet(answer, compact))
        except Exception as exc:
            self.errors.append(repr(exc))


def run(tmp):
    app = build_test_copy(tmp, '0.9')
    peer = DiagnosticPeer()
    proc = subprocess.Popen([app], env=dict(os.environ, LAB_TEST_PTY=os.ttyname(peer.slave)),
                            text=True, stdout=subprocess.PIPE)
    try:
        url = next(x.strip() for x in proc.stdout if x.startswith('http:'))
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=shutil.which("chromium"), headless=True)
            page = browser.new_page(accept_downloads=True, viewport={'width': 1240, 'height': 900})
            page.on("pageerror", lambda exc: peer.errors.append(str(exc)))
            page.set_default_timeout(12000)
            page.goto(url)
            page.wait_for_selector('#refresh:enabled')
            page.click('[data-tab=session]')
            assert page.is_disabled('#sessionStart')
            page.select_option('#port', '/dev/ttyUSB42')
            for plan in ['header', 'records', 'present01', 'present']:
                assert page.is_disabled('#sessionStart')
                page.select_option('#sessionPlan', plan)
                peer.requests.clear()
                fcntl.ioctl(peer.slave, termios.TIOCNXCL)
                page.check('#ok')
                page.click('#sessionStart')
                page.wait_for_selector('#sessionSave:enabled')
                assert not page.is_checked('#ok') and page.is_disabled('#sessionStart')
                assert not peer.errors, peer.errors
                with page.expect_download() as save:
                    page.click('#sessionSave')
                log = Path(save.value.path()).read_bytes()
                report = json.loads(log)
                rows = report['Exchanges']
                assert len(rows) == len(peer.requests) and report['Plan'] == plan, report
                assert peer.requests[:3] == ['81','2180','1081'], report
                assert all(s['Sent'] and s['Echo'] and s['ChecksumOK'] for s in rows)
                assert rows[3]['Session']=='81 confirmed'
                if plan=='header':
                    assert peer.requests[3:]==['23047f8020']
                    assert rows[-1]['Payload']=='7F 23 11' and rows[-1]['NRC']=='11' and rows[-1]['DataBytes']==0
                    assert report['Status']=='stopped'
                    assert 'Same refusal' in page.inner_text('#sessionStatus')
                else:
                    assert report['Status']=='done',report
                    if plan=='records':
                        assert peer.requests[3]=='1a80'
                        assert [s for s in peer.requests[4:] if s!='3e']==[f'21{i:02x}' for i in WIDTH]
                        assert '3e' in peer.requests
                    elif plan=='present01':
                        assert peer.requests[3:]==['3e01','3e']
                    else:
                        assert peer.requests[3:]==['1a80','3e','3e']
                before=peer.requests.copy()
                page.set_input_files('#sessionFile',{'name':'capture.json','mimeType':'application/json','buffer':log})
                page.wait_for_function(f"document.querySelectorAll('#offlineSteps details').length=={len(rows)}")
                assert '· 0 unverified' in page.inner_text('#offlineStatus')
                assert before==peer.requests
                print(plan,len(rows),report['Status'])
            # Recognize the labels in an imported, synthetic, refusal-only trace.
            # Only service tags are supplied. No transfer contents or memory ranges.
            def test_frame(body, reverse=False):
                if reverse:
                    return packet(body).hex(' ')
                wire = bytes([128+len(body),16,241])+body
                return (wire+bytes([sum(wire)%256])).hex(' ')
            synthetic = []
            for entry in ['1085','1086','34','35','36','37']:
                body = bytes.fromhex(entry)
                synthetic.extend(['TX '+test_frame(body), 'RX '+test_frame(bytes([127,body[0],17]), True)])
            page.set_input_files('#sessionFile',{'name':'synthetic.txt','mimeType':'text/plain',
                                                 'buffer':'\n'.join(synthetic).encode()})
            page.wait_for_function("document.getElementById('offlineStatus').textContent.includes('6 exchanges')")
            labels=page.inner_text('#offlineSteps')
            assert 'session 85' in labels and 'session 86' in labels and 'Transfer exit' in labels, labels
            assert labels.count('NRC 11')==6 and before==peer.requests
            # Passive decoder only. Synthetic malformed lines must never open the port.
            page.set_input_files('#sessionFile',{'name':'bad.txt','mimeType':'text/plain','buffer':b'TX 00 01 00\nRX 00 01 FF'})
            page.wait_for_function("document.getElementById('offlineStatus').textContent.includes('1 unverified')")
            assert before==peer.requests and not peer.errors, peer.errors
            page.set_viewport_size({'width':390,'height':845})
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
            browser.close()
    finally:
        proc.terminate()
        proc.wait(timeout=5)
        peer.close()
        if peer.errors:
            raise AssertionError(peer.errors)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        run(Path(tmp))
