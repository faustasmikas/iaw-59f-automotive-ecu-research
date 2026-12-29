"""Offline byte-accounting tests. Pass --ui to exercise Chromium via Playwright."""
import argparse
import base64
import csv
import json
from pathlib import Path
import shutil
import zipfile

from build import HERE, ROOT, N, C0, C1, sources, read, program


def check_data():
    html = (HERE / 'Viewer.html').read_text(encoding='utf-8')
    data = json.loads(html.split('<script id="payload" type="application/json">')[1].split('</script>')[0])
    d, variants = sources()
    assert base64.b64decode(data['data']) == d
    for model, tail in data['tails'].items():
        assert d[:data['split']] + base64.b64decode(tail) == variants[model]
    ranges = data['ranges']
    with (HERE/'ranges.csv').open(encoding='utf-8') as f:
        csv_rows = list(csv.DictReader(f))
    assert len(ranges) == len(csv_rows) and ranges[0]['a']==0 and ranges[-1]['b']==N
    labels = []
    xdf = set()
    gates = set()
    for r, line in zip(ranges,csv_rows):
        a,b = r['a'],r['b']
        assert len(labels)==a==int(line['First'],16) and b-1==int(line['Last inclusive'],16)
        assert r['note'] and r['title'] == line['Name'] and b>a
        labels.extend([r['k']]*(b-a))
        if 'obj' in r:
            xdf.update(range(a,b))
        if r.get('tests'):
            assert b==a+1 and all(buf[a] in (0,1) for buf in variants.values())
            gates.add(a)
            for i,branch in r['tests']:
                assert d[i]==0xF3 and int.from_bytes(d[i+2:i+4],'little')+0x40000==a
                assert d[i+4]==(0x2D if branch=='zero' else 0x3D) or d[i+4:i+6] in (
                    [bytes.fromhex('ea20')] if branch=='zero' else [bytes.fromhex('ea30')])
    assert len(gates)==129 and gates-xdf=={0x4866A} and 0x44120 not in gates
    assert len(xdf)==24594 and len(xdf & set(range(C0,C1)))==24580
    outside = {i for r in read('Evidence/Outside_XDF') for i in range(int(r['first'],16),int(r['last'],16)+1)}
    assert set(range(N))-outside==xdf
    assert labels[0xAA4]==labels[0xBB6]=='default' and labels[0xA64]=='data'
    assert labels[0x4A793]==labels[0x4A79B]=='unknown'
    assert labels[0x4440C]==labels[0x46BA0]=='map' and labels[0x4A622]=='axis'
    assert labels[0x45968]=='scalar' and labels[0x4A30E]=='gate'
    ops,_,tier = program(d)
    for i,n in ops.items():
        assert all(labels[j]==tier[i] for j in range(i,i+n))
    annotated=set()
    for i,n,_,dest in data['marks']:
        assert ops[i]==n and (dest is None or 0 <= dest < N)
        annotated.update(range(i,i+n))
    assert len(annotated)==12706 and not xdf.intersection(annotated)
    print(f'{len(labels):,} bytes partitioned, {len(xdf):,} XDF bytes, {len(annotated):,} annotated instruction bytes.')
    with zipfile.ZipFile(ROOT/'interactive/59F-interactive.zip') as archive:
        assert archive.read('pages/analysis/binary/Viewer.html') == html.encode('utf-8')
    print('Bundled viewer matches.')


def check_ui():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
        p = browser.new_page(viewport={'width':1280,'height':910})
        errors=[]
        p.on('pageerror',lambda e: errors.append(str(e)))
        p.on('request',lambda r: errors.append(r.url))
        p.set_default_timeout(5000)
        p.set_content((HERE/'Viewer.html').read_text(encoding='utf-8'))
        assert 'Main fuel divisor' in p.inner_text('#inspect')
        assert '7.90%' in p.inner_text('#stats')
        p.click('#inspect button:has-text("Y · 4A622")')
        assert '26 linked objects' in p.inner_text('#inspect')
        p.click('#back')
        p.click('#inspect summary')
        p.click('#inspect button:has-text("3DD16")')
        assert 'Grid · Main fuel' in p.inner_text('#inspect')
        p.click('#inspect .marker button')
        assert p.input_value('#addr') == '46BA0'
        p.click('#cal')
        assert '90.36%' in p.inner_text('#stats')
        p.click('#coverage')
        assert '27,203' in p.inner_text('#totals')
        p.click('button[data-class="othergate"]')
        assert p.input_value('#addr')=='4866A' and '1D3A6' in p.inner_text('#inspect')
        p.click('#all')
        p.click('[data-group="switches"]')
        assert p.locator('#found option').count()==129
        p.click('[data-group="marked"]')
        assert p.locator('#found option').count()==3688
        p.click('#reset')
        p.fill('#search','Main spark advance')
        assert 'Main spark advance' in p.inner_text('#inspect')
        p.fill('#search','No matching token 122')
        assert '0 matches' in p.inner_text('#count')
        p.click('#reset')
        for s,wanted in [('0x00000','00000'),('4bfff','4BFFF'),('4C000','4BFFF')]:
            p.fill('#addr',s)
            p.press('#addr','Enter')
            assert p.evaluate('hex(addr)')==wanted
        assert p.inner_text('#msg')
        p.click('#rows .active')
        p.keyboard.press('ArrowLeft')
        assert p.input_value('#addr')=='4BFFE'
        p.click('#map',position={'x':4,'y':2})
        assert p.input_value('#addr')!='4BFFE'
        assert p.evaluate("""() => {
          for (const r of R){
            addr=r.b-1;
            inspect();
            if($('inspect').querySelector('h2').textContent!==r.title) return false;
            if($('inspect').innerText.includes('undefined')) return false;
          }
          return true;
        }""")
        for w in [320,390,571,800,1024,1280]:
            p.set_viewport_size(dict(width=w,height=850))
            for a in [0x46ba0,0x4440c,0x4a622,0x4866a,0x3dd16,0x4bfff]:
                p.evaluate('a=>go(a)',a)
                assert p.evaluate('document.documentElement.scrollWidth <= innerWidth'),(w,a)
        browser.close()
        assert not errors,errors[:5]
        print('All region descriptions, links, search, filters, byte navigation and six viewport widths passed.')


if __name__ == '__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--ui',action='store_true')
    check_data()
    if args.parse_args().ui:
        check_ui()
