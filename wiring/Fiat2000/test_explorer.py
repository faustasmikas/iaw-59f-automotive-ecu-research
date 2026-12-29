"""Offline smoke test. Requires Playwright and Chromium."""
import csv
from collections import Counter
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
with (root / "checks.csv").open(encoding="utf-8") as f:
    count = Counter(r["Pin"] for r in csv.DictReader(f))

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which('chromium'))
    p = browser.new_page()
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.set_default_timeout(3000)
    p.set_content((root / "Explorer.html").read_text(encoding="utf-8"))
    assert p.locator(".pin").count() == 76
    assert p.locator(".pin.known").count() == 42
    for side, corners in [
        ("terminal", ["B38", "B29", "B10", "B1", "A1", "A10", "A29", "A38"]),
        ("wire", ["A10", "A1", "A38", "A29", "B29", "B38", "B1", "B10"])
    ]:
        p.locator("#" + side).click()
        pins = p.locator(".pin").evaluate_all("bs=>bs.map(b=>b.dataset.pin)")
        assert [pins[i] for i in [0, 9, 28, 37, 38, 47, 66, 75]] == corners
        if side == "terminal":
            front = pins
        else:
            assert pins == [k for start in [38, 0] for a,b in [(0,10),(10,19),(19,28),(28,38)]
                            for k in reversed(front[start+a:start+b])]
        assert p.locator('.pin[aria-pressed=true]').get_attribute("data-pin") == "A13"
        assert p.locator(".pin").evaluate_all("""bs => bs.map(b => {
            b.click()
            return [document.querySelector('.tag').textContent, document.querySelectorAll('tbody tr').length]
        })""") == [[key, count[key]] for key in pins]
        p.locator('#jump').select_option('A13')
    p.locator('#case').click()
    assert p.locator('.tag').inner_text() == 'Case'
    for i in range(1,7):
        p.locator(f'#sheets [data-sheet="{i}"]').click()
        p.wait_for_function('document.querySelector("dialog[open] img")?.naturalWidth > 500')
        p.keyboard.press('Escape')
    p.locator('#jump').select_option('A28')
    p.get_by_role('button', name='#35').click()
    assert '6 of 6' in p.locator('#sheetTitle').inner_text()
    p.locator('#close').click()
    for width in [320,390,768,805,1280]:
        p.set_viewport_size(dict(width=width,height=915))
        for key in ['A20','A13','A25','B6','B10','B20','A19','B18']:
            p.locator('#jump').select_option(key)
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth"),(key,width)
    assert not errors, errors
    browser.close()
    print("Both connector views, pin selections, images and five viewport sizes passed.")
