"""Rebuild or check the offline CAN viewer's embedded, public evidence.

Run from the full checkout. --ui additionally runs optional Playwright / Chromium
checks on the saved file. --originals accepts two private Lab logs for local tests
only. No private input is written to the page.
"""
import argparse
import csv
from itertools import groupby, pairwise
import json
from pathlib import Path
import re
import shutil
from statistics import median

HERE = Path(__file__).resolve().parent
HTML = HERE / 'Explorer.html'
BENCH = HERE.parents[1] / 'bench/can/lab010'
TX = ['0x0DD', '0x701', '0x0C7']
EMBED = r'(<script type="application/json" id="evidence">)(.*?)(</script>)'


def capture(name):
    with (BENCH / (name + '.csv')).open(newline='') as f:
        rows = [r for r in csv.DictReader(f) if r['source']=='CAN']
    frames = [r for r in rows if int(r['s3_rel_us'])>=0]
    assert all(int(b['seq']) == int(a['seq'])+1 for a,b in pairwise(frames))
    assert all(r['kind']=='no_ack' for r in frames)
    times = [int(next(g)['s3_rel_us']) for k,g in groupby(frames, key=lambda x:x['id_hex']) if k=='0x701']
    cycle = median(b-a for a,b in pairwise(times))
    plot, matches = [[],[],[]], {}
    allowed = {'0x0DD':'00140000000000', '0x701':'0056'}
    for r in frames:
        k = r['id_hex']
        assert r['data_hex'] == allowed[k] and len(allowed[k]) == 2*int(r['dlc'])
        t = int(r['s3_rel_us']) - times[0]
        if 0 <= t <= 520000:
            plot[TX.index(k)].append(t/1000)
        m = matches.setdefault(k, dict(count=0, noack=0, first=allowed[k]))
        m['count'] += 1
        m['noack'] += 1
    return dict(n=len(frames), excluded=len(rows)-len(frames), noack=len(frames), ack=0, twai=0,
                other=0, matches=matches, plot=plot, aligned=True, cycle=cycle)


def evidence():
    with (HERE / 'messages.csv').open(newline='', encoding='ascii') as f:
        messages = {r['id_hex']:r for r in csv.DictReader(f)}
    return dict(messages=messages, runs={name:capture(name) for name in ('all','focus')})


def ui(data, originals, screen):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
        page = browser.new_page(viewport={'width':1270, 'height':920}, offline=True)
        errors, requests = [], []
        page.on('pageerror', lambda e:errors.append(str(e)))
        page.on('request', lambda r:requests.append(r.url))
        page.set_content(HTML.read_text(encoding="utf-8"))
        assert '25,751' in page.inner_text('#quality')
        assert '0–31' in page.inner_text('#fields')
        assert '260.056' in page.inner_text('#legend')
        if screen:
            page.screenshot(path=str(screen), full_page=True)
        options = page.locator('#options button')
        assert options.count() == 3 and page.locator('#incoming tr').count() == 7
        options.nth(1).click()
        assert 'CAN state 1' in page.inner_text('#fields') and page.inner_text('#bytes .byte:last-child b')=='56'
        options.nth(2).click()
        assert 'No match' in page.inner_text('#observation')
        assert page.locator('#bytes .byte').count() == 7
        page.select_option('#mode', 'normal')
        assert '1,954.313' in page.inner_text('#legend') and '41 marks' in page.get_attribute('#chart','aria-label')
        page.select_option('#mode', 'busy')
        assert '260.042' in page.inner_text('#legend')
        page.select_option('#source','focus')
        page.select_option('#mode','recorded')
        assert '17 outside' in page.inner_text('#quality') and '260.055' in page.inner_text('#legend')
        # Comparing two independent implementations detects wall-clock use, lost
        # records, a different alignment and inclusion of the buffered start.
        for mode, path in [('focus', BENCH/'focus.csv'), ('all', BENCH/'all.csv'),
                           *zip(('focus','all'), originals or [])]:
            page.set_input_files('#file', {'name':'log.csv', 'mimeType':'text/csv', 'buffer':path.read_bytes()})
            page.locator('#choose:enabled').wait_for()
            assert page.inner_text('#err') == ''
            assert page.evaluate('getRun()') == data['runs'][mode]
        def upload(rows):
            page.set_input_files('#file', {'name':'test.csv','mimeType':'text/csv','buffer':rows.encode()})
            page.locator('#choose:enabled').wait_for()
        head='source,kind,esp_us,seq,can_id_hex,format,dlc,data_hex,detail\r\n'
        upload(head+'CAN,ack,10,1,0x0DD,S,7,0014820001025D,"two,\nlines"\r\n'
               'CAN,twai,80,2,0x0DD,X,7,00000000000000,\r\n'
               'CAN,twai,99,3,0x0DD,SR,7,,\r\n'
               'CAN,ack,102,4,0x0C7,S,7,0123456789ABCD,\r\n'
               'CAN,ack,113,5,0x0DD,S,2,0000,\r\n'
               'CAN,ack,126,6,0x0F3,S,0,,\r\n')
        assert '3 without' in page.inner_text('#quality')
        assert 'Opaque' in page.inner_text('#observation') and 'AB' not in page.inner_text('#bytes')
        options.first.click()
        for value in ('90 °C','258 raw','2976–3007'):
            assert value in page.inner_text('#fields')
        for bad in ['bad header\n', head+'CAN,ack,1,1,0x0DD,S,7,01,\n',head+'CAN,ack,1,1,0x0DD,S,7,GG,"abc']:
            upload(bad)
            assert 'File skipped' in page.inner_text('#err') and '258 raw' in page.inner_text('#fields')
        page.select_option('#source','all')
        page.click('summary')
        for width in (360, 390, 768, 840, 990, 1270):
            page.set_viewport_size(dict(width=width,height=890))
            for i in range(3):
                options.nth(i).click()
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert not requests and not errors, (requests,errors)
        browser.close()
        print('Viewer checks passed. Both runs, timing views, file import, malformed data, widths 360–1270, offline.')


def main():
    if not __debug__:
        raise SystemExit('Run without -O so validation is enabled.')
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--check', action='store_true',help='check existing data without rewriting')
    ap.add_argument('--ui',action='store_true')
    ap.add_argument('--originals',type=Path,nargs=2,metavar=('FOCUS','ALL'))
    ap.add_argument('--screen',type=Path,help='save the built-in bench view for visual checks')
    args=ap.parse_args()
    if (args.originals or args.screen) and not args.ui:
        ap.error('--originals and --screen require --ui')
    data=evidence()
    original=HTML.read_text(encoding='utf-8')
    payload=json.dumps(data, separators=(',',':'), ensure_ascii=True).replace('<',r'\u003c')
    result,n=re.subn(EMBED, lambda m:m[1]+payload+m[3], original)
    assert n==1
    if args.check:
        assert result==original, 'Run python3 -B analysis/can/explorer.py to refresh the embedded data'
    elif result!=original:
        HTML.write_text(result, encoding='utf-8', newline='\n')
    print('Explorer matches ten firmware records and two public lab extracts.')
    if args.ui:
        ui(data, args.originals, args.screen)


if __name__ == '__main__':
    main()
