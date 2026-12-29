"""Optional Chromium test for the offline lambda and spark tool. Requires Playwright."""
import csv
import io
import shutil
from xml.etree import ElementTree as ET

from playwright.sync_api import sync_playwright
from targets import OUT, STOICH10


def run():
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"), headless=True)
        page = browser.new_page(accept_downloads=True, viewport={'width':1380,'height':950})
        page.set_default_timeout(5000)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_content((OUT/'59F_Speeduino_targets.html').read_text(encoding="utf-8"))

        def download(button, compare=True):
            with page.expect_download() as save:
                page.click('#'+button)
            file = save.value
            content = file.path().read_bytes()
            if compare:
                assert content == (OUT/file.suggested_filename).read_bytes(), file.suggested_filename
            return content

        assert page.locator('#grid button').count() == 256
        assert page.inner_text('#lambdaValue') == '0.913'
        assert page.inner_text('#sparkValue') == '15.7°'
        assert page.inner_text('#target') == f'{0.913*STOICH10/10:.1f}'
        assert page.inner_text('#ign') == '16° BTDC'
        assert '9,000' in page.inner_text('#warn')
        mixture = download('saveLambda')
        download('saveFuel')
        spark = download('saveSpark')
        for mode in ('lambda','afr','spark'):
            page.click('#'+mode)
            download('export')
        page.click('#r15c0')
        assert page.inner_text('#sparkValue') == '-4.2°'
        assert 'after TDC' in page.inner_text('#warn')
        assert 'No enrichment' in page.inner_text('#warn')
        page.keyboard.press('ArrowRight')
        assert page.inner_text('#point') == '800 RPM · 100 kPa'
        page.click('#r15c15')
        assert 'limiter' in page.inner_text('#warn')
        page.click('#load')
        grid = list(csv.reader(io.StringIO(download('export',False).decode())))
        assert grid[1][9] == '9276' and grid[1][0] == '100' and len(grid)==17
        page.click('#r15c8')
        page.click('#afr')
        page.fill('#st','14.1')
        assert page.inner_text('#target') == '12.9'
        table = ET.fromstring(download('saveFuel',False)).find('{*}table')
        values = table.find('{*}zValues').text.split()
        assert len(values)==256 and values[15*16+8]=='12.9' and values[2*16+8]=='14.1'
        assert download('saveSpark') == spark
        assert download('saveLambda') == mixture
        for invalid in ('','8.0','14.15','25.6'):
            page.fill('#st',invalid)
            assert page.is_disabled('#saveFuel') and page.is_disabled('#export')
            assert page.is_enabled('#saveSpark') and page.inner_text('#target')=='—'
        page.fill('#st','14.7')
        page.set_viewport_size({'width':375, 'height':760})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert page.is_enabled('#saveFuel') and page.is_enabled('#export')
        assert not errors, errors
        browser.close()
    print('Chromium checks passed for all views, both XML files, CSV exports, alternate AFR, input bounds and mobile layout.')


if __name__ == '__main__':
    run()
