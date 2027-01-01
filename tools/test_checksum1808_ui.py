"""Headless offline download and rejection tests. No ECU or serial access."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
from playwright.sync_api import sync_playwright

DIR = Path(__file__).resolve().parents[1]/'calibration/Checksum1808'
sys.path.insert(0,str(DIR))
import checksum

def exercise():
    stock=checksum.read_bin(checksum.ORIGINAL)
    edit=bytearray(stock)
    edit[0x4840e]+=1
    bad=edit.copy()
    bad[0x47f86:0x47f8a]=b'\xff'*4
    bad[0x47fb0:0x47fb4]=b'\0'*4
    wrong=edit.copy()
    wrong[23]^=1
    cancel=edit.copy()
    cancel[0x48410]-=1
    issues=[]
    with tempfile.TemporaryDirectory() as d,sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'),headless=True)
        page=browser.new_page(accept_downloads=True,offline=True)
        page.on('pageerror',lambda e:issues.append(str(e)))
        # Use a secure localhost origin with an in-memory response, no network requests.
        url='http://127.0.0.1/Corrector.html'
        page.route(url,lambda route:route.fulfill(body=(DIR/'Corrector.html').read_bytes(),content_type='text/html'))
        page.goto(url)
        def select(b,expected):
            page.locator('#file').set_input_files(dict(name='test.bin',mimeType='application/octet-stream',buffer=bytes(b)))
            page.wait_for_function('t=>document.querySelector("#state").textContent===t',arg=expected,timeout=4000)
        def download(button):
            with page.expect_download() as info:
                page.locator('#'+button).click()
            file=Path(d)/info.value.suggested_filename
            info.value.save_as(file)
            return file.read_bytes()
        select(stock,'Matches original checksum')
        assert page.locator('#save').is_hidden()
        for data in (edit,bad):
            select(data,'Correction needed')
            assert page.locator('#save').is_disabled()
            assert 'Main spark advance' in page.locator('#edits').inner_text()
            page.locator('#confirm').check()
            out=download('save')
            pyout,report=checksum.calculate(bytes(data),stock)
            assert out==pyout
            actual=json.loads(download('report'))
            for field in ('input_sha256','output_sha256','checksum','inverse','copies','corrected_offsets','delta'):
                assert report[field]==actual[field],field
            select(out,'Checksum already consistent')
            assert page.locator('#save').is_hidden()
        select(cancel,'Checksum already consistent')
        assert '2 bytes' in page.locator('#count').inner_text()
        select(edit,'Correction needed')
        page.locator('#confirm').check()
        for b in (wrong,stock[:304*1024],stock[:0x48000]+bytes(32768)):
            select(b,'File rejected')
            assert not page.locator('#review').is_visible()
            assert page.locator('#save').is_disabled()
        select(edit,'Correction needed')
        for w in (360,1280):
            page.set_viewport_size(dict(width=w,height=810))
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert not issues,issues
        browser.close()
        print('Offline browser checks passed. Both saved BINs and JSON checksum fields match Python.')

if __name__=='__main__':
    exercise()
