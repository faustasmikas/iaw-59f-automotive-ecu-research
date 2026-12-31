"""Independent BIN/XDF/explorer parity checks. Add --ui for local browser testing."""
from pathlib import Path
import argparse
import csv
import json
import re
import shutil
import struct
import xml.etree.ElementTree as ET
from verify import HERE, IMAGE, SHA, STEM, inspect, sha

d=IMAGE.read_bytes()
html=(HERE/'Explorer.html').read_text(encoding='utf-8')
rows=json.loads(re.search(r'const rows=(.*?),sha="',html).group(1))
db={r['offset']:r for r in rows}
assert len(rows)==len(db)==1403


def files():
    assert sha(d)==SHA
    total,checks=inspect(d)
    assert total==0x7214 and all(checks.values())
    assert sum(d[:0x4000])%65536==0x7752
    assert sum(d[0x4000:])%65536==0xFAC2
    ref=HERE.parent.parent/'firmware/59F/304KiB'
    m1=next(ref.glob('*M1*')).read_bytes()
    m3=next(ref.glob('*M3*')).read_bytes()
    assert d[0x4000:0x8000]==m1[:0x4000]
    assert d[0x18000:0x47F78]==m1[0x14000:0x43F78]
    assert sum(x!=y for x,y in zip(d[0x18000:0x47F78],m3[0x14000:0x43F78]))==156732
    assert d[0x48000:]!=m1[0x44000:]
    for i in [0x100,0x8000,0x47F8D,0x47F86,0x47FB2,0x4ABA2,0x4FFFF]:
        altered=bytearray(d)
        altered[i]^=1
        assert not all(inspect(altered)[1].values())
    for candidate in (d[:-1],d[0x4000:],d+bytes(8192)):
        try:
            inspect(candidate)
        except ValueError:
            continue
        raise AssertionError('Accepted the wrong file size')
    root=ET.parse(HERE/(STEM+'.xdf')).getroot()
    assert root.find('XDFHEADER/REGION').get('size')=='0x50000'
    assert root.find('XDFHEADER/BASEOFFSET').get('offset')=='0'
    objects=list(root)[1:]
    assert len(objects)==len(rows)
    links={obj.get('uniqueid'):obj for obj in objects}
    assert len(links)==len(objects)
    intervals=set()
    changed=[]
    for obj in objects:
        scalar=obj.tag=='XDFCONSTANT'
        target=obj if scalar else obj.find("XDFAXIS[@id='z']")
        meta=target.find('EMBEDDEDDATA')
        st=int(meta.get('mmedaddress'),16)
        key=f'{st:05X}'
        r=db[key]
        assert obj.findtext('title')==r['parameter']+' ['+key+']'
        nr,nc=(int(meta.get(t,1)) for t in ('mmedrowcount','mmedcolcount'))
        assert (r['rows'],r['columns'])==(nr,nc)
        bits=int(meta.get('mmedelementsizebits'))
        width=bits//8
        flags=int(meta.get('mmedtypeflags'),16)
        assert flags in ((0,1) if bits==8 else (2,3))
        assert target.find('MATH').get('equation')=='X'
        assert (('s' if flags&1 else 'u')+str(bits))==r['format']
        end=st+nr*nc*width
        assert 0x48000<=st<end<=len(d) and int(r['last_byte'],16)==end-1
        assert intervals.isdisjoint(range(st,end))
        intervals.update(range(st,end))
        for buf,at,version in [(d,st,'M3'),(m3,int(r['from1812'],16),'1812')]:
            values=[int.from_bytes(buf[j:j+width],'little',signed=bool(flags&1))
                    for j in range(at,at+end-st,width)]
            assert values==r[version],(key,version)
        if r['M3']!=r['1812']:
            changed.append(key)
        if scalar:
            continue
        for axis,count in [('x',nc),('y',nr)]:
            elem=obj.find(f"XDFAXIS[@id='{axis}']")
            assert int(elem.findtext('indexcount'))==count
            link=elem.find('embedinfo')
            if link is not None:
                dest=links[link.get('linkobjid')].find("XDFAXIS[@id='z']/EMBEDDEDDATA")
                assert int(dest.get('mmedaddress'),16)==int(r[axis+'_ref'],16)
                assert int(dest.get('mmedrowcount'))==count
            else:
                assert len(elem.findall('LABEL'))==count
    assert changed==['4C64C','4C9D2','4D2FA'] and len(intervals)==24078
    assert len(root.findall('.//embedinfo'))==265
    with (HERE/'Crosswalk.csv').open(encoding='utf-8-sig',newline='') as f:
        comparison=list(csv.DictReader(f))
    assert len(comparison)==1441
    assert [r['1808_file'] for r in comparison if r['1808_file']]==list(db)
    assert db['4D2FA']['M3'][12]==1750 and db['4D2FA']['1812'][12]==1425
    assert db['4E27E']['M3']==[6500] and db['4E280']['M3']==[6530]
    assert db['4C5B2']['M3']==[1000]*16
    assert db['4E600']['M3'][-1]==6600
    print('Identity, layout, checksum, negative controls and M1/1812 comparisons passed.')
    print('1403 objects, 24078 bytes, 265 links and 1441 comparison rows checked.')


def ui():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'))
        p=browser.new_page(viewport={'width':1270,'height':935})
        errors=[]
        p.on('pageerror',lambda e: errors.append(str(e)))
        # A local response gives Web Crypto a secure origin, with all network requests intercepted.
        def respond(route):
            if route.request.url=='https://localhost/':
                route.fulfill(content_type='text/html',body=html)
            else:
                errors.append(route.request.url)
                route.abort()
        p.route('**/*',respond)
        p.goto('https://localhost/')
        p.set_default_timeout(5000)
        assert not errors,errors
        assert p.locator('#list button').count()==1403
        assert '4840E' in p.inner_text('#heading')
        for k in ('4ABA2','4D7C0','4C5B2','4C3E6','4E27E','4E8F2','4A600','4D2FA'):
            p.click(f'#quick button[data-go="{k}"]')
            assert k in p.inner_text('#heading')
        p.select_option('#compare','1812')
        p.select_option('#mode','delta')
        assert p.evaluate('cur.z[12]')==325
        p.select_option('#filter','different')
        assert p.locator('#list button').count()==3
        p.click('#reset')
        p.fill('#search','0x4ABA2')
        p.press('#search','Enter')
        assert p.locator('#content td').count()==288
        with p.expect_download() as job:
            p.click('#csv')
        with job.value.path().open(encoding='utf-8-sig',newline='') as f:
            cells=list(csv.reader(f))
        assert len(cells)==289 and cells[1][0]=='0x4ABA2' and cells[-1][3]=='810'
        assert p.evaluate("""() => {for(const r of rows){
          sel=r.offset; const c=state(); if(!c.compatible||!draw(c))return false;
        }return true;}""")
        for raw,want in [(d,'Exact spare export'),(d[0x4000:],'Use an unmodified'),
                         (d[:-1]+b'0','differs from the stored pairs'),(d,'Exact spare export')]:
            p.set_input_files('#bin',dict(name='raw',mimeType='application/octet-stream',buffer=raw))
            p.wait_for_function("s=>document.getElementById('identity').textContent.includes(s)",arg=want)
        p.click('#reset')
        p.click('#quick button[data-go="4840E"]')
        for width in (360,768,1280):
            p.set_viewport_size(dict(width=width,height=890))
            assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
        assert not errors,errors
        browser.close()
        print('Local 1808 viewer, all objects, comparison, CSV, file checks and three widths passed.')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--ui',action='store_true')
    args=ap.parse_args()
    if not __debug__:
        raise RuntimeError('Assertions required')
    files()
    if args.ui:
        ui()
