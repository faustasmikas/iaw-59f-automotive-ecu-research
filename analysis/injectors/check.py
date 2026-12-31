"""Regression checks for the 1812-0MZ pulse model. Run from any directory."""
from argparse import ArgumentParser
from bisect import bisect_left
import csv
from hashlib import sha256
from itertools import product
import json
import math
import re
import shutil
import struct
import xml.etree.ElementTree as ET

from pulse import (AXES, CURVES, HERE, LIMITS, ROOT, flash_lookups, normal, parameters,
                   pressure_replay, pulse_replay, rom, words)

PAGE = HERE / 'Explorer.html'
GRID = HERE / 'FIC365-offsets-ms-59F-1812-axes.csv'
META = dict(axes=AXES, curves=CURVES, limits=LIMITS)
FIC = json.loads((HERE/'fic365.json').read_text(encoding="utf-8"))


def match(buf, pos, hexcode):
    code = bytes.fromhex(hexcode)
    assert buf[pos:pos+len(code)] == code, f'Unexpected code at {pos:05X}'


def references():
    """Restrict the reference set to the inventoried binaries by path and hash."""
    folder = ROOT/'firmware'
    with (folder/'manifest.csv').open(encoding='utf-8-sig', newline='') as f:
        hashes = {row['bin_path']:row['sha256'] for row in csv.DictReader(f)}

    def read(path):
        buf = path.read_bytes()
        assert sha256(buf).hexdigest() == hashes[path.relative_to(folder).as_posix()]
        return buf

    images = {path.name.split('_')[1]:read(path) for path in
              (folder/'59F/304KiB').glob('IAW59F_M*_HW303_1812-*.bin')}
    assert set(images) == {'M2','M3','M5','M7'} and images['M3'] == rom.buf
    for buf in images.values():
        for start,end in ((0x1AF48,0x1B186),(0x483C8,0x4843E),
                          (0x485D2,0x485F2),(0x4A6A2,0x4A6C2)):
            assert buf[start:end] == rom.buf[start:end]
    old = read(folder/'Earlier_uploads/IAW59F_M3_HW023_3804-ML4_46820323.bin')
    for pos,key in ((0x3A1CE,'pressure'),(0x3A1E6,'pg'),(0x3A1FE,'va'),
                    (0x3A21E,'po'),(0x3A3CA,'vg'),(0x3DFC6,'voltage')):
        curve = (AXES | CURVES)[key]
        fmt = '>' + str(len(curve)) + ('h' if key == 'po' else 'H')
        assert struct.unpack_from(fmt,old,pos) == curve

    # A *different model* with a similar software prefix. Check actual pointers
    # and signed lookup sites, not just a run of 1000s.
    m1 = read(folder/'59F/304KiB/IAW59F_M1_HW304_1808-06B_46820325.bin')
    match(m1,0x1AFCC,'e6fc ce83 f2fd 96d3 e0be da03 a090')
    match(m1,0x1AFDC,'e6fc ce83 f0d8 da03 3691 f6f4 4cd3')
    match(m1,0x1AFEA,'e6fc 0684 f0d8 da03 dc90 f6f4 48d3')
    match(m1,0x1AFFE,'e6fc b285 f2fd d4df da03 3691 f6f4 4ad3')
    match(m1,0x1B00E,'e6fc e683 f2fd d4df da03 3691 f6f4 46d3')
    assert words(0x48406,2,True,m1) == (0,-186)
    assert words(0x485B2,16,buf=m1) == CURVES['vg']
    assert words(0x485D2,2,buf=m1) == (100,2000)
    print('Four 1812 references, six HW023 curves and the different M1 HW304 layout checked.')


def guard_trace():
    d = rom.buf
    anchors = {
        0x3DE50:'f2f8 74e1 f078 f2fd fc75 d110 1b7d', # mixture term and 146
        0x3DE88:'f2fc c6db e00d e6fe 127a e00f da03 649a',
        0x1E656:'f2fd aadb da02 1c36',  # Successful MAP PID branch
        0x1F61C:'e0ae f6fd 0efe d110 5bee f2fd 0efe',
        0x2F834:'f2f8 aadb f6f8 b0db', 0x3022A:'f2f9 b0db f6f9 aedb',
        0x2E660:'f2fc 9c97 f6fc acdb', 0x2F3EC:'f2fc 6adc 42fc 9e97',
        0x2F46E:'f2f8 aadb 42f8 acdb 8d1d 42f8 b097 ed0b 42f8 ae97',
        0x2F484:'f6f8 acdb', 0x2F8D8:'42f8 b097 ed0b 42f8 ae97',
        0x1AF68:'f2fc 16d3 e6fd e803 e6fe d002 da03 0498 e6f9 e803 2094',
        0x1AF7E:'f2fc aedb 22fc b0db f0d9 da03 0095 f084 02f8 b0db',
        0x1AF92:'f2fc acdb f0d8 81d0 da03 3094 f6f4 94d3',
        0x35508:'d130 0bcd e6f4 e803 6b44',
        0x35804:'d120 1bdc 7bee',
        0x35430:'f04c 004d 8afc 05f0 9afd 08f0 7d07 e004 db00',
        0x2F194:'f2fc dcdb da03 9af8',
        0x3B89A:'88c0 e6fc c2a6 98d0 e0fe da03 3295 f6f4 d0df',
        0x1AF54:'f2fc acdb f2fd b0db 81d0 da03 3094 f6f4 94d3',
        0x1AFA2:'e6fc ee83 f2fd 94d3 e0be da03 3295 f084',
        0x1AFB2:'e6fc ee83 f0d8 da03 c895 f6f4 4ad3',
        0x1AFC0:'e6fc 2684 f0d8 da03 6e95 f6f4 46d3',
        0x1AFD4:'e6fc d285 f2fd d0df da03 c895 f6f4 48d3',
        0x1AFE4:'e6fc 0684 f2fd d0df da03 c895 f6f4 44d3',
        0x1B012:'f2f8 4ad3 5c38 7c18 e00f f0e8 da03 649a',
        0x1B064:'f2fe 48d3 e00f da03 649a',
        0x1B086:'f2f8 74de d498 5200 a899 e00f f0e9 da03 649a',
        0x1B16C:'f087 7089 2d05 f2f8 44d3 e006 0098 1076 f049 f057',
        0x35ABE:'1bec f2f6 0efe f2f7 0cfe',
        0x35CEA:'f6f7 0cfe f6f6 0efe d110 7baa 5d09',
        0x3D560:'e6fc a8aa da03 f0a5', 0x365F0:'f6fc 74de db00',
        0x26106:'e6fc e803 f6fc fcd8', 0x4AAFA:'fcd8',
        0x1BBB2:'f2f4 3c86 e005 f0a8 f0b9 da04 4a48'
    }
    for pos,code in anchors.items():
        match(d,pos,code)
    for pos in (0x3D8C2,0x1B2BA):
        match(d,pos,'da01 d4ef')
    calls = [i for i in range(0x14000,0x40B36,2) if d.startswith(bytes.fromhex('da01 f6ef'),i)]
    assert calls == [0x1B2C8,0x1B5FC,0x1B8BA,0x1B934]
    for pc in calls:
        match(d,pc-2,'e01e' if pc == 0x1B934 else 'e00e')
    assert words(0x475FC,1) == (146,) and words(0x4863C,1) == (750,)
    assert words(0x4979C,2) == (1010,3500) and words(0x497AE,2) == (600,1036)
    assert LIMITS == (600,300,600,400,1100)
    assert CURVES['vg'] == (1000,)*16 and CURVES['va'][8:13:4] == (310,143)
    tree = ET.parse(ROOT/'calibration/HW303_1812/IAW59F_M3_HW303_1812-0MZ.xdf')
    table, = [t for t in tree.iter('XDFTABLE')
              if t.findtext('title') == 'Pulse gain by battery voltage [485D2]']
    assert table.find('CATEGORYMEM').get('category') == '14'
    z = table.find("XDFAXIS[@id='z']")
    metadata = z.find('EMBEDDEDDATA')
    assert [int(metadata.get(k),0) for k in ('mmedaddress','mmedelementsizebits','mmedrowcount',
           'mmedcolcount','mmedtypeflags')] == [0x485D2,16,1,16,2]
    assert z.find('MATH').get('equation') == 'X' and z.findtext('units') == 'raw'
    print('1812 lookup sites, pulse scaling, four callers, helper, pointer and XDF checks passed.')


def check_model():
    pressure_count=0
    for ref,primary,selected,position,mode in product(
            (600,950,1000,1010,1036),(200,300,808,1000,1036),(255,300,801,1000),
            (0,1,173,360,655,719,720),(1,2)):
        weight = 1000-position*1000//720
        manifold = primary if mode==1 else primary+math.trunc((selected-primary)*weight/1000)
        p = max(0,ref-manifold)
        gain,offset = parameters(p,140)[:2]
        assert pressure_replay(ref,primary,selected,position,mode)==(p,gain,offset)
        pressure_count+=1
    assert pressure_replay(1000,300,300,360,2)==(700,511,-87)
    assert pressure_replay(1000,200,200,360,2)==(800,511,-87)
    assert pressure_replay(1000,1036,1036,360,2)==(0,501,110)
    print(f'{pressure_count} pressure selections, including blends and out-of-axis inputs, passed.')
    pairs = [(p,133) for p in range(702)] + [(455,v) for v in range(201)]
    pairs += list(product(AXES['pressure'],AXES['voltage']))
    for p,v in pairs:
        assert parameters(p,v) == flash_lookups(p,v), (p,v)
    count = 0
    for p,v in product(AXES['pressure'],AXES['voltage']):
        pg,po,vg,va = flash_lookups(p,v)
        for x,g,mode in product((190,350,500,2000,6000),(vg,833,438,432),(False,True)):
            params = pg,po,g,va
            flags = dict(mode=mode, runtime=(950 if mode else 1000), alt=mode)
            a = normal(x,params,**flags)
            b = pulse_replay(x,params,**flags)
            assert a[-1] == b, (x,params,mode,a,b)
            count += 1
    ref = parameters(0,140)
    trial = ref[:2]+(833,ref[3])
    assert normal(2000,ref) == (4008,4118,4118,4261)
    assert normal(2000,trial) == (3338,3448,3448,3591)
    assert normal(190,ref) == (380,490,600,743)
    assert normal(190,trial) == (316,426,600,743)
    for gain,expected,exit_pair in [(1000,4261,(246,337)),(438,2008,(560,769)),(432,1984,(568,780))]:
        for p,first in zip((0,700),exit_pair):
            pg,po,_,va = parameters(p,140)
            prm = pg,po,gain,va
            assert pulse_replay(first-1,prm) == 743 and pulse_replay(first,prm) > 743
            if p==0:
                assert pulse_replay(2000,prm)==expected
                assert pulse_replay(500,prm) == (1255 if gain==1000 else 743)
    assert pulse_replay(2000,ref,state=0x400) == 0
    for state in (0x200,0x800,0x1000,0x2000):
        assert pulse_replay(95,ref,state=state) == 0
        assert pulse_replay(96,ref,state=state) == 445
        assert pulse_replay(2000,ref,state=state,arg=1) == 0
    assert pulse_replay(145,ref,arg=1) == 0
    assert pulse_replay(146,ref,arg=1) == 545
    assert normal(1,parameters(700,140))[1] == 0
    assert pulse_replay(1,parameters(700,140)) == 743
    print(f'{len(pairs)} lookup sets, {count} pulse replays and separate state checks passed.')


def check_page():
    html = PAGE.read_text(encoding="utf-8")
    obj, = re.findall(r'<script type="application/json" id="cal">(.+?)</script>',html)
    assert json.loads(obj) == json.loads(json.dumps(META))
    data, = re.findall(r'<script type="application/json" id="ficdata">(.+?)</script>',html)
    assert json.loads(data)==FIC
    assert len(FIC['psi'])==13 and len(FIC['volts'])==len(FIC['us'])==5
    assert [row[0] for row in FIC['us']]==[1715,1108,770,538,408]
    assert [row[3]-row[0] for row in FIC['us']]==[145,94,66,45,35]
    assert all(len(row)==13 and row==sorted(row) for row in FIC['us'])
    assert FIC['kPa']==[300,350,400,450,500] and set(map(int,FIC['extra_us']))=={6,9,11,13,15}
    assert FIC['sheet_flow_cc_min']==dict(Haltech=[370,395,425,450,475],
                                            MaxxECU=[370,400,425,450,475])
    assert all(len(row)==5 and row==sorted(row) for row in FIC['extra_us'].values())
    assert not re.search(r'<(?:script|link|iframe|img)\b[^>]+(?:src|href)=',html)
    print('Embedded reference curves, limits and standalone page checked.')


def check_locator(page):
    """Exercise the actual file input without publishing or writing test BINs."""
    page.click('#locate summary')
    expected = {
        # Voltage reader, voltage gain, pressure gain, battery axis, normal floor.
        '18080MZ':(0x1EFFE,0x4C5B2,0x4C3CE,0x4E680,0x4C3A8),
        '180806B':(0x1AFFE,0x485B2,0x483CE,0x4A680,0x483A8),
        '19CCW29':(0x1B026,0x485D8,0x483F4,0x4A826,0x483CE),
        '19BAW34':(0x1AFCC,0x485D4,0x483F0,0x4A814,0x483CA),
        '20B8W6F':(0x1A8D0,0x485D6,0x483F2,0x4A8AC,0x483CA)
    }
    for sw in ('18120F5','18120MZ','18120YZ'):
        expected[sw] = (0x1AFD4,0x485D2,0x483EE,0x4A6A2,0x483C8)

    def select(data,success):
        page.set_input_files('#bin',dict(name='test.bin',mimeType='application/octet-stream',
                                         buffer=data))
        page.wait_for_function("document.getElementById('verdict').textContent.length > 0")
        verdict = page.locator('#verdict').text_content()
        assert page.is_visible('#matches') == success, verdict
        assert page.locator('#gain').text_content() == '432'
        return verdict

    def verify(data,sw,shift=0):
        verdict = select(data,True)
        q,vg,pg,vaxis,lo = (offset+shift for offset in expected[sw])
        assert sw in verdict and f'0x{q:X}' in verdict
        rows = page.locator('#found tr').evaluate_all(
            'rows=>rows.map(r=>Array.from(r.cells,c=>c.textContent))')
        addresses = [vg,pg+24,vaxis,pg,pg+56,pg-24,lo,lo+4,lo+2,lo+6,lo+8]
        assert [int(r[1],16) for r in rows] == addresses
        for i,(row,addr) in enumerate(zip(rows,addresses)):
            count = 16 if i<3 else 12 if i<6 else 1
            assert tuple(map(int,row[2].split(', '))) == words(addr,count,i==4,data)
        assert words(vg,16,buf=data) == CURVES['vg']
        assert words(vaxis,16,buf=data) == AXES['voltage']

    num = 0
    with (ROOT/'firmware/manifest.csv').open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            if row['bin_path'].startswith(('59F/304KiB/','59F/320KiB/','5AF/')):
                data = (ROOT/'firmware'/row['bin_path']).read_bytes()
                assert sha256(data).hexdigest() == row['sha256']
                verify(data,row['software_text'])
                num += 1
    assert num == 9
    verify(bytes(0x4000)+rom.buf,'18120MZ',0x4000)  # Additional synthetic 1812 layout.
    # A non-unity table must be reported from its pointer, not from pattern-matching 1000s.
    trial = bytearray(rom.buf)
    struct.pack_into('<H',trial,0x485D2,833)
    select(bytes(trial),True)
    assert page.locator('#found tr:first-child td:last-child').text_content().startswith('833, ')
    for invalid in [rom.buf[:-1],bytes(len(rom.buf)),rom.buf+bytes(0x4000)]:
        select(invalid,False)
    for addr in [0x1B064,0x1B066,0x1B174,0x1B148,0x1AFEA,0x35532,0x35A64,0x43FB8]:
        invalid = bytearray(rom.buf)
        invalid[addr] ^= 1
        select(bytes(invalid),False)
    invalid = bytearray(rom.buf)
    invalid[0x483D6:0x483EE] = bytes(24)
    select(bytes(invalid),False)
    invalid = bytearray(rom.buf)
    invalid[0x1C000:0x1C200] = rom.buf[0x1AFA2:0x1B1A2]
    assert 'Multiple matches' in select(bytes(invalid),False)
    verify(rom.buf,'18120MZ')
    print('Local BIN input checked on nine references including the 1808 spare, synthetic layout and rejection cases.')


def check_offset_grid():
    """Verify the published 2 × 12 × 16 grid against independent point lookups."""
    def blend(x,xs,ys):
        i=bisect_left(xs,x)
        if xs[i]==x:
            return ys[i]
        assert 0<i<len(xs)
        return (ys[i-1]*(xs[i]-x)+ys[i]*(x-xs[i-1]))/(xs[i]-xs[i-1])

    with GRID.open(newline='',encoding='utf-8') as stream:
        header,*rows=csv.reader(stream)
    assert len(rows)==24 and len(header)==22
    assert header[6:]==[f'FIC_offset_ms_{v/10:.1f}V' for v in AXES['voltage']]
    assert rows[0][0:6]==['3.0','0','300','370.0','370.0','370.0']
    assert rows[11][0:6]==['3.0','70','370','410.9','407.0','410.0']
    assert rows[12][0:6]==['3.5','0','350','399.6','395.0','400.0']
    assert rows[-1][0:6]==['3.5','70','420','437.8','435.0','435.0']
    for (gauge,p),row in zip(product((3,3.5),AXES['pressure']),rows):
        kpa=gauge*100+p/10
        assert len(row)==22 and list(map(float,row[:3]))==[gauge,p/10,kpa]
        assert abs(float(row[3])-370*math.sqrt(kpa/300))<=0.05
        for value,sheet in zip(row[4:6],('Haltech','MaxxECU')):
            assert abs(float(value)-blend(kpa,FIC['kPa'],FIC['sheet_flow_cc_min'][sheet]))<=0.05
        psi=43.5 if kpa==300 else kpa*0.14503773773
        times={v:blend(psi,FIC['psi'],us) for v,us in zip(FIC['volts'],FIC['us'])}
        extra=[43.5,*(k*0.14503773773 for k in FIC['kPa'][1:])]
        times.update({int(v):blend(psi,extra,us) for v,us in FIC['extra_us'].items()})
        volts=sorted(times)
        for v,entry in zip(AXES['voltage'],row[6:]):
            expected=blend(v/10,volts,[times[t] for t in volts])
            assert abs(expected-1000*float(entry))<=0.5000001
    print('FIC grid checked for 384 offsets and all flow columns.')


def check_fic(page):
    def txt(selector):
        return page.locator('#'+selector).text_content()
    def table():
        return page.locator('#cases tr').evaluate_all(
            'rows=>rows.map(r=>Array.from(r.cells,c=>c.textContent))')
    assert txt('gain')=='432' and '4,261 to 1,984' in txt('status')
    assert '246 counts' in txt('floor') and '568' in txt('floor')
    assert '0.538 ms' in txt('ficfocus') and '269 counts' in txt('ficfocus')
    assert '253 counts' in txt('ficstock')
    assert '1.486 ms' in txt('floorTime')
    assert '0.948 ms' in txt('remaining') and '0.920 ms' in txt('remaining')
    assert table()==[['3.0','3.000','370.0','0.538'],['3.5','3.500','399.6','0.566']]
    assert '395.0400.0' in txt('sheetflows')
    assert '0.5380.566' in page.locator('#ficrows .sample').text_content()
    page.click('#medium')
    assert '1,255 to 743' in txt('status')
    page.click('#idle')
    assert table()==[['3.0','3.700','410.9','0.578'],['3.5','4.200','437.8','0.608']]
    assert '407.0410.0' in txt('sheetflows') and '435.0435.0' in txt('sheetflows')
    assert '0.908 ms' in txt('remaining') and '0.878 ms' in txt('remaining')
    assert '337 counts' in txt('floor') and '780' in txt('floor')
    page.select_option('#psi','rail35')
    assert '0.608 ms' in txt('ficfocus')
    assert page.locator('#ficrows .sample .picked').text_content()=='0.608'
    page.select_option('#psi','55')
    assert '0.583 ms' in txt('ficfocus')
    assert page.locator('#ficrows .sample .picked').text_content()=='0.583'
    assert page.locator('#ficrows .sample td').count()==5
    with page.expect_download() as download:
        page.click('#exportFic')
    file=download.value
    assert file.suggested_filename==GRID.name and file.path().read_bytes()==GRID.read_bytes()
    page.locator('#p').press('Home')
    assert 'D394 = 800' in txt('proxy') and 'last breakpoint' in txt('proxy')
    page.locator('#p').press('End')
    assert 'D394 = 0' in txt('proxy') and table()[0][-1]=='—'
    page.locator('#v').press('Home')
    assert '2.854 ms' in txt('ficfocus')
    page.select_option('#psi','75')
    assert 'No offset' in txt('ficfocus')
    page.select_option('#psi','43.5')
    assert '2.630 ms' in txt('ficfocus')
    page.click('#nominal')
    assert txt('gain')=='438' and '4,261 to 2,008' in txt('status')
    assert page.evaluate('fic.volts.map(v=>fic.psi.map(p=>offset(v,p)))')==FIC['us']
    assert page.evaluate('offset(7,80)===null && offset(14,101)===null && offset(14,43)===null')
    for volts,row in FIC['extra_us'].items():
        vals=page.evaluate('v=>psiAxis.map(p=>offset(v,p))',int(volts))
        assert vals==row
    for v in (8,9,11,13,15,16):
        assert page.evaluate('v=>[43.5,...psiAxis.slice(1),75].every(p=>Math.abs(offset(v,p+0.00001)-offset(v,p))<0.01)',v)
    assert math.isclose(page.evaluate('offset(6,4.2*14.503773773)'),2974.8)
    assert page.evaluate('offset(7,43.5)')==2172.5
    assert page.evaluate('offset(11.5,43.5)')==848
    assert page.evaluate('offset(8,55)-offset(8,43.5)')==145
    assert page.evaluate('offset(14,55)-offset(14,43.5)')==45
    for q,g in [(365,438),(370,432)]:
        assert round(1000*109.4/.684/q)==g
        for rail in (3,3.5):
            for m in (30,60,100):
                result=page.evaluate('c=>scenario(...c)',[rail,1000,m*10,140])
                dp=rail+(100-m)/100
                assert math.isclose(result['dp'],dp) and math.isclose(result['flow'],370*math.sqrt(dp/3))
    print('FIC 365 table, effective-time estimates, gauge pressure scenarios and floor transitions checked.')


def ui():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
        page = browser.new_page(viewport=dict(width=1160,height=900))
        errors,network = [],[]
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.on('request',lambda r: network.append(r.url))
        page.set_content(PAGE.read_text(encoding='utf-8'))
        def txt(selector):
            return page.locator('#'+selector).text_content()
        check_fic(page)
        page.click('#example')
        assert txt('gain') == '833' and txt('factor') == '0.8333×'
        assert '4,261 to 3,591' in txt('status')
        page.click('#short')
        assert 'Both requests reach the minimum' in txt('status') and '743 to 743' in txt('status')
        page.click('#long')
        page.fill('#qn','131.28')
        page.fill('#pn','4.32')  # 20% more flow at 44% more differential = same injector.
        assert txt('gain') == '1,000' and '4,261 to 4,261' in txt('status')
        page.fill('#pn','0')
        assert page.is_visible('#error') and not page.is_visible('#results')
        page.click('#reset')
        for field,bad in (('qo',''),('qn','-1'),('qn','1'),('x','1.5'),('x','8001')):
            page.fill('#'+field,bad)
            assert page.is_visible('#error') and not page.is_visible('#results')
            page.click('#reset')
        page.click('#example')
        page.fill('#x','350')
        page.click('#idle')
        assert '771 to 743' in txt('status') and 'trial reaches' in txt('status')
        page.locator('#v').press('Home')
        assert txt('volts') == '6.0 V' and '2,588 to 2,560' in txt('status')
        page.click('#same')
        assert txt('gain') == '1,000' and '2,588 to 2,588' in txt('status')
        page.click('#reset')
        assert txt('gain') == '432' and txt('volts') == '14.0 V'
        page.click('#reference summary')
        assert page.locator('#vb tr').count() == 16 and page.locator('#pb tr').count() == 12
        # Non-breakpoint interpolations, negative offsets and the full UI extremes.
        cases = list(product((1,190,350,2000,8000),(0,72,200,401,490,517,700),
                             (60,88,130,133,140,159,160),(1,833,1000,1137,2000)))
        actual = page.evaluate('''cases=>cases.map(c=>{
              const s=pulse(...c);
              return [s.pg,s.po,s.va,s.scaled,s.corrected,s.bounded,s.total]
            })''',cases)
        for (x,p,v,g),values in zip(cases,actual):
            pg,po,_,va = flash_lookups(p,v)
            params = (pg,po,g,va)
            assert values == [pg,po,va,*normal(x,params)] and values[-1] == pulse_replay(x,params)
        check_locator(page)
        page.select_option('#psi','43.5')
        for width in (320,390,575,600,780,781,920,1170):
            page.set_viewport_size(dict(width=width,height=820))
            page.evaluate("window.dispatchEvent(new Event('resize'))")
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
            assert page.locator('#plot path').count() >= 7
        assert errors == [] and network == [], (errors,network)
        browser.close()
        print(f'Chromium actions, errors, sizing, eight viewports and {len(cases)} JS pulses checked.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--ui',action='store_true',help='Also run local Playwright and Chromium')
    args = parser.parse_args()
    references()
    guard_trace()
    check_model()
    check_page()
    check_offset_grid()
    if args.ui:
        ui()
