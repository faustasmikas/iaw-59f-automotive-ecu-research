"""Browser exercise with a private PTY pair. The temporary binary cannot open a hardware KKL."""
import os, pty, select, shutil, subprocess, tempfile, threading, time, tty, csv, json
import fcntl, termios
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
KKL = '/dev/ttyUSB42'

def build(tmp):
    source = tmp / 'source'
    shutil.copytree(ROOT / 'lab/0.11/source', source)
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


HEX = bytes.fromhex
def ecu(fd,stop,errors,requests):
    rec = (b"55181132   IAW59FHW303\x0018080MZ    \x00\x0059FM3 "
           + HEX("0D078F1991") + b" " * 11 + HEX("240229"))
    replies = {"81":"C1EF8F","2180":"6180"+rec.hex(),"1081":"5081","2130":"61300000",
               "213C":"613C0085","2157":"615702","2153":"61530000",
               "1800FF00":"58010120E1","14FF00":"54FF00","300C07":"700C07","300C00":"700C00",
               "307D04":"707D04","0100":"4100BE3EB811","010C":"410C0FA0"}
    stream=b''
    try:
        while not stop.is_set():
            if not select.select([fd],[],[],.1)[0]:
                continue
            stream+=os.read(fd,256)
            while stream:
                start=3 if stream[0]&128 else 1
                n=(stream[0]&63)+start+1
                if len(stream)<n:
                    break
                tx,stream=stream[:n],stream[n:]
                assert sum(tx[:-1])%256==tx[-1],tx
                m=tx[start:-1].hex().upper()
                requests.append(m)
                if m=='21A2':
                    v=requests.count(m)
                    body=HEX('61A2')+(1000+v).to_bytes(2,'big')+HEX('012C0050005A0001FF9C04F600810085')
                else:
                    body=HEX(replies[m])
                    if m=='14FF00':
                        replies['1800FF00']='5800'
                header=bytes([0x80+len(body),0xf1,0x10]) if start==3 else bytes([len(body)])
                b=header+body
                os.write(fd,tx)
                time.sleep(.006)
                os.write(fd,b+bytes([sum(b)%256]))
    except Exception as e:
        errors.append(repr(e))

def test(tmp,app):
    master,slave=pty.openpty()
    tty.setraw(slave)
    stop=threading.Event()
    errs,requests=[],[]
    worker=threading.Thread(target=ecu,args=(master,stop,errs,requests),daemon=True)
    worker.start()
    proc=subprocess.Popen([app],env=dict(os.environ,HOME=str(tmp),TEST_KKL=os.ttyname(slave),TEST_S3=''),
                          stdout=subprocess.PIPE,text=True)
    try:
        url=next(s.strip() for s in proc.stdout if s.startswith('http://'))
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=shutil.which("chromium"),headless=True)
            page=browser.new_page(viewport={"width":1240,"height":920})
            page.on("pageerror",lambda e: errs.append(str(e)))
            page.set_default_timeout(8500)
            try:
                page.goto(url)
                page.select_option('#port',KKL)
                page.click('[data-tab=live]')
                page.select_option('#sweeps','10')
                page.check('#ok')
                page.click('#startLive')
                page.wait_for_selector('#csv:enabled')
                assert page.inner_text('#sampleCount')=='90 readings'
                assert '40 °C' in page.inner_text('#pid32') and '-100 raw' in page.inner_text('#pid35')
                assert 'Hz' in page.inner_text('#plotStats')
                assert requests.count('21A2')==10
                print('Simulated A2',page.inner_text('#plotStats'))
                if os.environ.get('LAB_SCREEN'):
                    page.screenshot(path=os.environ['LAB_SCREEN'],full_page=True)
                with page.expect_download() as save:
                    page.click('#csv')
                data=list(csv.DictReader(save.value.path().open(encoding='utf-8-sig')))
                assert len(data)==90 and len({r['elapsed_us'] for r in data})==10
                assert data[-1]['raw_hex']=='00 85' and data[-1]['value']=='13.3'
                # The harness keeps the slave open after Lab closes it.
                fcntl.ioctl(slave,termios.TIOCNXCL)
                page.select_option('#liveSource','obd')
                page.select_option('#profile','0C')
                page.check('#ok')
                page.click('#startLive')
                page.wait_for_selector('#csv:enabled')
                assert requests.count('010C')==10 and '1000 rpm' in page.inner_text('#pid0C')
                for tab,root,choice,phrase,code in [
                      ('faults','#clearPanel','clear','CLEAR DTC','14FF00'),
                      ('actuators','#outputPanel','fan1','TEST OUTPUT','300C07'),
                      ('adjustments','#resetPanel','phonic','RESET LEARNING','307D04')]:
                    page.click('[data-tab='+tab+']')
                    r=page.locator(root)
                    r.locator('select').select_option(choice)
                    page.check('#ok')
                    fcntl.ioctl(slave,termios.TIOCNXCL)
                    r.locator('.prepare').click()
                    r.locator('.commitArea').wait_for()
                    assert code not in requests
                    assert r.locator('.commit').is_disabled()
                    r.locator('[type=checkbox]').check()
                    r.locator('[type=text]').fill('invalid')
                    assert r.locator('.commit').is_disabled()
                    r.locator('[type=text]').fill(phrase)
                    fcntl.ioctl(slave,termios.TIOCNXCL)
                    r.locator('.commit').click()
                    r.locator('.keep:enabled').wait_for()
                    assert requests.count(code)==1 and 'acknowledged' in r.inner_text()
                    with page.expect_download() as save:
                        r.locator('.keep').click()
                    reports=json.load(save.value.path().open())
                    assert reports[-1]['Acknowledged'] and not reports[-1].get('Ticket')
                    if tab=='faults':
                        assert len(reports[-1]['Before'])==1 and reports[-1]['After']==[]
                    if tab=='actuators':
                        assert requests[-1]=='300C00' and reports[-1]['ReleaseAcknowledged']
                page.set_viewport_size({"width":390,"height":844})
                for tab in ['actuators','adjustments','faults','live']:
                    page.click('[data-tab='+tab+']')
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),tab
                assert not errs,errs
                print('PASS · synthetic serial only · grouped live, CSV, OBD, fault clear, output start/release, reset, phone layout')
            except Exception:
                print(page.inner_text("#liveMsg"),errs,requests[-15:],page.inner_text("body")[-1300:],flush=True)
                raise
            finally:
                browser.close()
    finally:
        stop.set()
        worker.join(timeout=1)
        proc.terminate()
        proc.wait(timeout=5)
        os.close(master)
        os.close(slave)
if __name__=="__main__":
    with tempfile.TemporaryDirectory() as folder:
        tmp=Path(folder)
        test(tmp,build(tmp))
