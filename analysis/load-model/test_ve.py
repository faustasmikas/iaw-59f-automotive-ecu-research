"""Optional Chromium verification of the self-contained VE page, exports and conversions."""
import csv
import io
import shutil
from playwright.sync_api import sync_playwright
from ve import OUT, IAT, ECT, REF, charge, data, R, K


def run():
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"), headless=True)
        page = browser.new_page(accept_downloads=True, viewport={'width':1366,'height':920})
        page.set_default_timeout(5000)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_content((OUT/'59F_HW303_VE.html').read_text(encoding="utf-8"))

        def download(button):
            with page.expect_download() as save:
                page.click('#'+button)
            return save.value.path().read_bytes()

        assert page.locator('#grid button').count() == 288
        assert page.locator('#speedTable td').count() == 256
        assert page.inner_text('#ve') == '93.7%'
        assert page.inner_text('#time') == '12.15 ms'
        page.click('#speed summary')
        for button, suffix in (('saveTable','.table'),('saveCSV','.csv')):
            assert download(button) == (OUT / ('Speeduino_59F_VE1_16x16'+suffix)).read_bytes()
        page.click('#speed summary')

        def export_grid():
            return list(csv.reader(io.StringIO(download('export').decode())))

        grid = export_grid()
        with (OUT/'59F_1812_VE.csv').open() as f:
            expected = list(csv.reader(f))
        assert grid[1:] == expected[1:] and grid[0][1:] == expected[0][1:]
        page.select_option('#view','index')
        ratio = export_grid()
        assert ratio[12][12] == '100.0'
        page.fill('#measured','58.23')
        page.click('#setAir')
        assert page.inner_text('#ve') == '46.8%' and export_grid()[1:] == ratio[1:]
        page.fill('#flow','120')
        assert page.inner_text('#time') == '5.54 ms'
        page.fill('#iat','20')
        assert page.inner_text('#ve') == '90.7%' and page.is_hidden('#resetAir')
        page.fill('#iat','111')
        assert page.is_disabled('#export')
        page.click('#reset')
        page.click('#r2c1')
        assert page.inner_text('#ve') == '69.9%'
        page.keyboard.press('ArrowRight')
        assert page.inner_text('#ve') == '70.1%'
        for width in [390,800,1280]:
            page.set_viewport_size({'width':width,'height':844})
            for state in [True,False]:
                page.eval_on_selector('#speed','(e,state)=>e.open=state',state)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        # Verify the projection independently with the existing JS interpolation.
        matrix = list(csv.reader((OUT/'Speeduino_59F_VE1_16x16.csv').open()))
        for line in matrix[1:]:
            p = int(line[0])*10
            rpms = [int(x) for x in matrix[0][1:]]
            loads = page.evaluate('([p,rpms,t,c,b])=>rpms.map(r=>model(r,p,t,c,b).load)',
                                  [p,rpms,IAT,ECT,REF])
            for rpm,load,value in zip(rpms,loads,line[1:]):
                assert load == charge(rpm,p)[0]
                scaled = int(load * data['coeff'][3] * data['coeff'][4] / 10000)
                assert int(value) == int(0.5 + K*scaled*R*(273.15+IAT)/(p*310.5))
        assert not errors,errors
        browser.close()
    print('Browser checks passed for 288 original cells, 256 projected cells, exports and controls.')


if __name__ == '__main__':
    run()
