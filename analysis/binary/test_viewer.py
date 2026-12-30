"""Offline byte-accounting tests. Pass --ui to exercise Chromium via Playwright."""
import argparse
import base64
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import zipfile

from build import HERE, ROOT, N, C0, C1, sources, read, program
from review import ORIGINAL, bounded_jumps


def check_receive(d):
    """Replay two reference record layouts in memory, without a CAN device."""
    def word(i):
        return int.from_bytes(d[i:i+2], 'little')

    def unpack(slot, payload):
        # Use the index rather than hard-coding the field addresses. The upper
        # loop advances 56 bytes per object, while the field stride is four.
        index=0x4B116+10*(slot-1)
        base=0x40000+word(0x36766)+56*d[index+1]
        assert word(base)==word(index+2)
        assert word(base+2)==word(index+8)==len(payload)
        field=base+word(0x3676E)
        offset,ram=0,{}
        while word(field):
            target,n=word(field),word(field+2)
            assert n in (1,2) and offset+n<=len(payload)
            for i in range(n):
                ram[target+i]=payload[offset+n-1-i]
            offset+=n
            field+=4
        assert offset==len(payload)
        return ram

    speed=unpack(8,bytes.fromhex('12 34 56 78'))
    assert speed=={0xDB7C:0x34,0xDB7D:0x12,0xDB94:0x56,0xDB7F:0x78}
    level=unpack(9,bytes(range(1,9)))
    assert level[0xDB96]==5 and level[0xDB82]==6
    # Cross-check the multiplication and both conditional branches at 33BAA
    # for the case where the status test permits a fuel-level update.
    mid=word(0x40000+word(0x33BBC))
    margin=word(0x40000+word(0x33BC0))
    assert (mid,margin)==(180,20)
    assert 0x33BC8+2*d[0x33BC7]==0x33BD0 and 0x33BDE+2*d[0x33BDD]==0x33BE2
    for raw in range(256):
        count=((raw<<2)+raw)<<1
        for previous in (0,1):
            result=previous
            if mid+margin < count:
                result=1
            elif mid-margin >= count:
                result=0
            assert result==(0 if raw<=16 else previous if raw<=20 else 1)
    print('Two receive layouts and 512 synthetic fuel-level comparisons passed.')


def check_review(data, d, variants, ops):
    rows = [r for r in data['ranges'] if 'prior' in r]
    with (HERE/'review.csv').open(encoding='utf-8', newline='') as f:
        ledger = list(csv.DictReader(f))
    assert len(ledger) == len(rows) == 311
    counts, main, gaps, changed = Counter(), Counter(), {}, set()
    sites = {(i,a) for i,_,_,a in data['marks']}
    parts = set()
    for r,line in zip(rows,ledger):
        a,b = r['a'],r['b']
        lo,hi = r['prior']
        assert lo <= a < b <= hi and gaps.get((lo,hi),lo) == a
        gaps[lo,hi] = b
        assert [int(line[key],16) for key in ('Original first','Original last inclusive','First','Last inclusive')] == [lo,hi-1,a,b-1]
        assert line['Name'] == r['title'] and line['Description'] == r['note'] and int(line['Bytes']) == b-a
        assert line['Evidence'] == r['evidence']
        for key,col in [('sites','Instruction sites'),('links','Related offsets'),('targets','Jump targets in entry order'),
                        ('different','Positions varying across 1812 files')]:
            assert [int(x,16) for x in line[col].split()] == r.get(key,[])
        assert all((p,a) in sites for p in r.get('sites',[]))
        assert all(0<=p<N for p in r.get('links',[]))
        counts[r['evidence']] += b-a
        main[r['evidence']] += max(0,min(C1,b)-max(C0,a))
        varying = [i for i in range(a,b) if any(v[i] != d[i] for v in variants.values())]
        assert r['different'] == varying
        changed.update(varying)
        parts.update(range(a,b))
    assert len(gaps)==84 and all(b==end for (_,b),end in gaps.items()) and len(parts)==3462
    assert sha256(b''.join(x.to_bytes(4,'little') for pair in gaps for x in pair)).hexdigest()==ORIGINAL
    assert counts=={'Linked':2920,'Inferred':223,'Unclassified':319}
    assert main=={'Linked':46,'Inferred':48,'Unclassified':105}
    assert len(changed)==21
    unknown = {i for r in data['ranges'] if r['k']=='unknown' for i in range(r['a'],r['b'])}
    assert len(unknown)==319 and unknown <= parts
    assert unknown & changed == {0x43F80,0x49516,0x4A3B0,0x4A3B1}
    assert sum(d[i]==0 for i in unknown if C0<=i<C1)==85
    assert len([r for r in rows if r['k']=='unknown'])==76

    # Verify both the old PID rows and the new table boundaries against
    # independently reconstructed destinations for all 284 entries.
    actual = {r['a']+2*j:t for r in data['ranges'] for j,t in enumerate(r.get('targets',[]))}
    tables = list(bounded_jumps(d,ops))
    assert len(actual)==284 and len(tables)==31
    for base,_,jmp,targets in tables:
        for j in range(len(targets)):
            a = base+2*j
            dest = ((jmp+0x4000)//65536)*65536 + d[a]+256*d[a+1]-0x4000
            assert actual[a]==dest and dest in ops
    assert actual[0x81E]==0x1E7EE
    # Negative control. A modified bound and an odd destination must be
    # rejected, even if a future builder stops checking the file digest.
    for address in (0x1E3CE,0x81E):
        altered=bytearray(d)
        altered[address] ^= 1
        try:
            trial=list(bounded_jumps(altered,ops))
        except AssertionError:
            continue
        assert address==0x1E3CE and sum(len(r[-1]) for r in trial)!=284

    groups = [r for r in rows if 'members' in r]
    assert [sum(n for _,n,_ in r['members']) for r in groups]==[18,18,18,22,12,4,11,4]
    assert sum(len(r['members']) for r in groups)==65
    for r in groups:
        for j,(local,width,p) in enumerate(r['members']):
            assert local==d[p]==d[r['a']+j] and data['observed'][str(local)]==width
            assert bool(width)==bool(d[0x48696+local//8] & (1<<(local%8)))
    assert [i for i,n,_ in groups[6]['members'] if n]==[0x30,0x53,0x57,0x58,0x59,0x5A,0x5B,0x5C]
    # Check the HW023 contextual notes against the exact other architecture.
    old=(ROOT/'firmware/Earlier_uploads/IAW59F_M3_HW023_3804-ML4_46820323.bin').read_bytes()
    assert sha256(old).hexdigest()=='6a179092fa7844303f0c9ee012203fc7e147af6b4ffe667acb7f55e27a97af4b'
    for old_a,new_a,n in [(0x38436,0x4804A,1),(0x3A436,0x4863E,12),(0x3D48A,0x4A32E,4),(0x3D3B0,0x4A3B0,1)]:
        for i in range(0,n*2,2):
            assert old[old_a+i:old_a+i+2]==d[new_a+i:new_a+i+2][::-1]
    assert old[0x3D4B3]==d[0x4A357] and old[0x3D523]!=d[0x4A3A5]
    print('Original 84 gaps match. 2,920 linked, 223 inferred, 319 still unclassified. 21 varying bytes.')
    return groups[6]['members']


def check_private(members,lab,diagnostics):
    """Optional exact offline replay. Never copy input files or print their contents."""
    sys.path.insert(0,str(ROOT/'tools'))
    from check_guzzi_bench import frame, logs, pairs

    def replay(run):
        values=defaultdict(list)
        identified=False
        for request,reply in run:
            if request in (b'\x1a\x80', b'\x21\x80'):
                identified |= all(tag in reply for tag in [b'IAW59FHW303',b'18080MZ',b'55181132'])
            if len(request)==2 and request[0]==0x21 and reply[:2]==bytes((0x61,request[1])):
                values[request[1]].append(reply[2:])
        assert identified and values[0xA6] and all(len(v)==11 for v in values[0xA6])
        required=[(i,n) for i,n,_ in members if n]
        if not all(values[i] for i,_ in required):
            return 0,len(values[0xA6])
        assert all(len(set(values[i]))==1 and len(values[i][0])==n for i,n in required)
        joined=b''.join(values[i][0] for i,_ in required)
        assert all(x==joined for x in values[0xA6])
        return len(values[0xA6]),0

    if lab:
        run=[]
        for r in json.loads(lab.read_bytes().decode('utf-8-sig'))['Exchanges']:
            tx,rx,reply=(bytes.fromhex(r[k]) for k in ('TX','RX','Reply'))
            assert rx==tx+reply
            a,request=frame(tx)
            b,response=frame(reply)
            assert a==b[::-1] and response==bytes.fromhex(r['Payload'])
            run.append((request,response))
        assert replay(run)==(1,0)
        print('Lab A6 matches all eight individual measurements in the same stationary run.')
    if diagnostics:
        results=sorted(replay(pairs(raw)) for _,raw in logs(diagnostics))
        assert results==[(0,6),(0,9),(71,0)]
        print('71 A6 payloads match the same-trace individual values. Another 15 have length evidence only.')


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
    assert len(annotated)==13860 and not xdf.intersection(annotated)
    assert len(data['marks'])==4208 and len({m[0] for m in data['marks']})==3614
    assert labels[0x4BFEB]=='fill' and labels[0x4BFEC:0x4BFF0]==['indexed']*4 and labels[0x4BFF0]=='unknown'
    assert labels[0x4AE06:0x4AE0A]==['read']*4 and labels[0x4B116]=='message'
    assert labels[0x48696]=='mask' and labels[0x4406A]=='shaped' and labels[0x81E]=='dispatch'
    check_receive(d)
    members=check_review(data,d,variants,ops)
    print(f'{len(labels):,} bytes partitioned, {len(xdf):,} XDF bytes, {len(annotated):,} annotated instruction bytes.')
    with zipfile.ZipFile(ROOT/'interactive/59F-interactive.zip') as archive:
        assert archive.read('pages/analysis/binary/Viewer.html') == html.encode('utf-8')
    print('Bundled viewer matches.')
    return members


def check_review_ui(p):
    p.click('[data-group="prior"]')
    assert '3,462 bytes in 84 original gaps' in p.inner_text('#review')
    assert p.locator('#found option').count()==311
    for k,n in [('linked',206),('shaped',29),('unknown',76),('changed',21),('openDiff',4)]:
        p.click(f'#review button[data-review="{k}"]')
        assert p.locator('#found option').count()==n
    assert p.input_value('#addr')=='43F80' and p.is_disabled('#prevHit')
    for a in ('49516','4A3B0','4A3B1'):
        p.click('#nextHit')
        assert p.input_value('#addr')==a
    assert p.is_disabled('#nextHit')
    p.click('#prevHit')
    assert '348 in M5 and M7' in p.inner_text('#inspect')
    p.click('#cal')
    assert '199 bytes in 53 original gaps' in p.inner_text('#review')
    assert '105 B' in p.inner_text('#stats') and '102 B' in p.inner_text('#stats')
    assert p.locator('#found option').count()==3
    p.click('#coverage')
    p.click('#gapReport [data-review="unknown"]')
    assert not p.is_visible('#report') and p.locator('#found option').count()==51
    p.click('#all')
    p.click('#reset')
    assert '319 B' in p.inner_text('#stats') and '6,056 B' in p.inner_text('#stats')
    p.click('#quick button:has-text("Group A6")')
    assert p.input_value('#addr')=='4AB8B' and '11 bytes' in p.inner_text('#inspect')
    assert p.locator('#inspect .off').count()==2
    p.click('#inspect button:has-text("ID 30")')
    assert p.input_value('#addr')=='4869C' and p.locator('#inspect tbody tr').count()==8
    assert 'NRC 12' in p.inner_text('#inspect')
    p.click('#back')
    p.click('#inspect button:has-text("30 · 2 B")')
    assert 'Local diagnostic ID 30' in p.inner_text('#inspect')
    p.click('#quick button:has-text("CAN output")')
    assert p.input_value('#addr')=='4AE0A' and '32 RPM steps' in p.inner_text('#inspect')
    p.click('#inspect button:has-text("4B120")')
    assert 'ECU transmit' in p.inner_text('#inspect')
    p.click('#quick button:has-text("Speed input")')
    assert 'DB7C' in p.inner_text('#inspect')
    p.click('#inspect button:has-text("30E4A")')
    assert 'road speed' in p.inner_text('#inspect')
    p.click('#quick button:has-text("Fuel level")')
    assert 'DB82' in p.inner_text('#inspect')
    p.evaluate('go(0x81f)')
    p.click('#inspect button:has-text("Jump to 1E7EE")')
    assert p.input_value('#addr')=='1E7EE'
    p.evaluate('go(0x4BFEF)')
    assert 'Previously counted as possible fill' in p.inner_text('#inspect')
    p.click('#inspect button:has-text("2A4EC")')
    assert p.input_value('#addr')=='2A4EC'
    p.evaluate('go(0x4B116)')
    p.click('#inspect button:has-text("4ADC4")')
    assert 'Message slot 1' in p.inner_text('#inspect')
    print('Gap filters, result arrows, scope totals, group IDs, masks, jump targets and record links passed.')


def check_menu(browser, errors):
    """Resolve the actual offline ZIP shortcuts in memory, without a server."""
    with zipfile.ZipFile(ROOT/'interactive/59F-interactive.zip') as archive:
        menu=browser.new_page()
        menu.set_content(archive.read('index.html').decode('utf-8'))
        links=menu.locator('nav[aria-label="HW303 byte review"] a').evaluate_all(
            "links=>links.map(a=>a.getAttribute('href'))")
        menu.close()
        expected={'prior':(311,'004A6'),'unknown':(76,'004A6'),'openDiff':(4,'43F80')}
        for href in links:
            path,fragment=href.split('#')
            count,first=expected.pop(fragment)
            page=browser.new_page()
            page.on('pageerror',lambda e: errors.append(str(e)))
            page.on('request',lambda r: errors.append(r.url))
            page.evaluate('f=>location.hash=f',fragment)
            page.set_content(archive.read(path).decode('utf-8'))
            assert page.input_value('#filter')==fragment
            assert page.input_value('#addr')==first
            assert page.locator('#found option').count()==count
            assert not page.locator('#'+fragment).count()
            page.close()
        assert not expected
        print('All three review shortcuts resolve inside the offline ZIP.')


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
        assert p.locator('#found option').count()==4208
        p.click('#reset')
        check_review_ui(p)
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
            if($('inspect').textContent.includes('undefined')) return false;
            for(const b of $('inspect').querySelectorAll('button[data-go]')){
              if(!valid(Number(b.dataset.go)))return false;
            }
          }
          return true;
        }""")
        p.click('[data-group="prior"]')
        for w in [320,390,571,800,1024,1280]:
            p.set_viewport_size(dict(width=w,height=850))
            for a in [0x46ba0,0x4440c,0x4a622,0x4866a,0x3dd16,0x4bfff,
                      0x4ab8b,0x4869c,0x4a3b0,0x81e,0x4af56,0x1d192]:
                p.evaluate('a=>go(a)',a)
                assert p.evaluate('document.documentElement.scrollWidth <= innerWidth'),(w,a)
        p.close()
        check_menu(browser,errors)
        browser.close()
        assert not errors,errors[:5]
        print('All region descriptions, links, search, filters, byte navigation and six viewport widths passed.')


if __name__ == '__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--ui',action='store_true')
    args.add_argument('--lab',type=Path,help='Optional original 1808 Lab records JSON')
    args.add_argument('--diagnostics',type=Path,help='Optional original PF1C diagnostic logs ZIP')
    opts=args.parse_args()
    a6=check_data()
    if opts.lab or opts.diagnostics:
        check_private(a6,opts.lab,opts.diagnostics)
    if opts.ui:
        check_ui()
