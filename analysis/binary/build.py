"""Static, read-only byte inventory for the exact M3 1812 file. Python 3.10+."""
import argparse
import base64
import csv
from collections import Counter, defaultdict
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from review import revisit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STUDY = ROOT / 'calibration/HW303_1812'
SHA = '7b8161b0187d2e5478d73c1e828f3677dce9b3cd03c3bd4e0851fe7d98b1f983'
N = 0x4C000
C0, C1 = 0x44026, 0x4AA69  # half-open main study window
SPLIT = 0x43F80
# Labels and groups are also used by the standalone page.
KEY = {
    'map': ('Grid maps', 'XDF', '#168065'),
    'curve': ('Curves', 'XDF', '#309a89'),
    'axis': ('Breakpoint axes', 'XDF', '#137fa9'),
    'index': ('Indexed and discrete data', 'XDF', '#567e46'),
    'scalar': ('Other scalars', 'XDF', '#7360b2'),
    'gate': ('Switch · reviewed role', 'XDF', '#ae4078'),
    'proposed': ('Switch · proposed role', 'XDF', '#c7607f'),
    'open': ('Switch · unresolved role', 'XDF', '#ad392f'),
    'othergate': ('Unresolved switch outside XDF', 'Other evidence', '#91342d'),
    'vector': ('Vector entries', 'Other evidence', '#285775'),
    'default': ('RAM initializer tables', 'Other evidence', '#427b4c'),
    'data': ('Fixed and diagnostic records', 'Other evidence', '#64528c'),
    'meta': ('ID, checksum and text fields', 'Other evidence', '#994d29'),
    'read': ('Fixed reads · purpose unclear', 'Other evidence', '#ab6d1d'),
    'pattern': ('Record patterns · inferred', 'Other evidence', '#9d7a47'),
    'dispatch': ('Bounded jump tables', 'Other evidence', '#48589c'),
    'diagnostic': ('Diagnostic lists and groups', 'Other evidence', '#3e7494'),
    'mask': ('Bit masks', 'Other evidence', '#934b73'),
    'address': ('Address tables and fields', 'Other evidence', '#506b8b'),
    'initial': ('Additional RAM copy sources', 'Other evidence', '#45825d'),
    'message': ('Message records and index', 'Other evidence', '#326f78'),
    'indexed': ('Other referenced fields', 'Other evidence', '#6c668b'),
    'shaped': ('Inferred layout in original gaps', 'Other evidence', '#a16b37'),
    'root': ('Code · vector traversal', 'Program estimate', '#375788'),
    'call': ('Code · additional call targets', 'Program estimate', '#5475a5'),
    'linear': ('Code · linear decode only', 'Program estimate', '#859fbe'),
    'gap': ('Zero-filled file gap', 'Unresolved', '#c8cfd5'),
    'fill': ('Other possible fill', 'Unresolved', '#a8b7b9'),
    'unknown': ('Unclassified bytes', 'Unresolved', '#c58320'),
}


def hx(i):
    return f'{i:05X}'


def read(name):
    with (STUDY / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def digest(raw):
    return sha256(raw).hexdigest()


def sources():
    d = next((STUDY / 'Reference').glob('*.bin')).read_bytes()
    assert len(d) == N and digest(d) == SHA
    files = sorted((ROOT / 'firmware/59F/304KiB').glob('*HW303_1812*.bin'))
    variants = {p.name.split('_')[1]: p.read_bytes() for p in files}
    assert sorted(variants) == ['M2', 'M3', 'M5', 'M7'] and variants['M3'] == d
    manifest = (ROOT / 'firmware/manifest.csv').read_text(encoding='utf-8-sig')
    for b in variants.values():
        assert len(b) == N and b[:SPLIT] == d[:SPLIT] and digest(b) in manifest
    return d, variants


def program(d):
    """Same width and transfer model as Research/c16.py. No indirect target guessing."""
    def size(i):
        return 4 if d[i] & 15 in (2, 3, 4, 5, 6, 7, 10) else 2

    def rel(b):
        return 2 * (b if b < 128 else b - 256)

    def target(i):
        op, b = d[i:i+2]
        if op in (0xDA, 0xFA, 0xCA, 0xEA):
            seg = b if op in (0xDA, 0xFA) else (i + 0x4000) >> 16
            return (seg << 16) + int.from_bytes(d[i+2:i+4], 'little') - 0x4000
        if op & 15 == 13 or op == 0xBB:
            return i + 2 + rel(b)
        if op in (0x8A, 0x9A, 0xAA, 0xBA):
            return i + 4 + rel(d[i+2])

    ops = {}
    for i, stop in ((0x14004, 0x14006), (0x14046, 0x141B2), (0x1421C, 0x40B36)):
        while i < stop:
            ops[i] = size(i)
            i += ops[i]
        assert i == stop
    assert all(target(i) is None or target(i) in ops for i in ops)

    def follow(entries):
        pending, seen = list(entries), set()
        while pending:
            i = pending.pop()
            if i in seen:
                continue
            assert i in ops
            seen.add(i)
            op = d[i]
            dest = target(i)
            if dest is not None:
                pending.append(dest)
            if op in (0xFB, 0xDB, 0xCB, 0xEB, 0xFA, 0x0D):
                continue
            if op in (0x9C, 0xEA) and d[i+1] >> 4 == 0:
                continue
            pending.append(i + ops[i])
        return seen

    vectors = {i: target(i) for i in range(0, 512, 4)}
    assert all(d[i] in (0xDA, 0xFA) for i in vectors)
    main = follow(vectors.values())
    extended = main | follow(target(i) for i in ops if d[i] in (0xDA, 0xCA, 0xBB))
    assert (len(ops), len(main), len(extended)) == (62566, 22917, 51996)
    return ops, vectors, {i: 'root' if i in main else 'call' if i in extended else 'linear' for i in ops}


def read_xdf(d):
    """Check actual XDF storage, counting the Z data once per table."""
    pars = {r['uid']: r for r in read('Parameters')}
    root = ET.parse(next(STUDY.glob('*.xdf'))).getroot()
    catalog = {}
    for obj in root:
        if obj.tag == 'XDFHEADER':
            continue
        assert obj.tag in ('XDFCONSTANT', 'XDFTABLE')
        p = pars[obj.get('uniqueid')]
        z = obj if obj.tag == 'XDFCONSTANT' else obj.find("XDFAXIS[@id='z']")
        el = z.find('EMBEDDEDDATA')
        start = int(el.get('mmedaddress'), 0)
        bits = int(el.get('mmedelementsizebits'))
        rows, cols = (int(el.get(k, '1')) for k in ('mmedrowcount', 'mmedcolcount'))
        stop = start + rows * cols * (bits // 8)
        assert not any(int(el.get('mmed' + x + 'stridebits')) for x in ('major', 'minor'))
        flags = int(el.get('mmedtypeflags'), 0)
        assert bits in (8, 16, 32) and (bits == 8 or flags & 2)
        assert ('s' if flags & 1 else 'u') + str(bits) == p['format']
        assert hx(start) == p['offset'] and hx(stop-1) == p['last_byte']
        assert (rows, cols) == (int(p['rows']), int(p['columns']))
        assert digest(d[start:stop]) == p['sha256'] and start not in catalog
        catalog[start] = p
    assert len(catalog) == len(pars) == 1441
    return catalog


def observations():
    with (ROOT / 'bench/1808-0MZ-pf1c.csv').open(encoding='ascii', newline='') as f:
        return {int(r['local_id_hex'],16):int(r['data_bytes']) for r in csv.DictReader(f)}


def inventory():
    d, variants = sources()
    ops, vectors, tier = program(d)
    pars = read_xdf(d)
    ranges, marks = [], []
    used = bytearray(N)

    def add(a, b, k, title, note, **extra):
        assert k in KEY and 0 <= a < b <= N and not any(used[a:b]), (hx(a), hx(b), title)
        used[a:b] = b'\1' * (b-a)
        ranges.append(dict(a=a, b=b, k=k, title=title, note=note, **extra))

    def marker(i, text, dest=None):
        assert i in ops and (dest is None or 0 <= dest < N)
        marks.append([i, ops[i], text, dest])

    for i, dest in vectors.items():
        add(i, i+4, 'vector', f'Vector slot {i//4}', 'Far transfer to a program entry. Interrupt assignment unverified.', links=[dest])
    notes = {'root': 'Static path from a vector, following direct transfers and fall-through.',
             'call': 'Additional code reached when direct call targets in the linear decode are used as entry points.',
             'linear': 'Instruction boundaries fit the program layout. No path found in either traversal. Data may be mixed in.'}
    blocks = []
    for i, k in tier.items():
        if blocks and blocks[-1][1] == i and blocks[-1][2] == k:
            blocks[-1][1] += ops[i]
        else:
            blocks.append([i, i+ops[i], k])
    for a, b, k in blocks:
        add(a, b, k, 'ST10 application code' if k != 'linear' else 'Possible application code', notes[k])
    for i, text in {
        0x14004:'Startup jump', 0x14046:'Startup register initialization',
        0x35532:'Breakpoint locator · endpoint clamp and interpolation fraction',
        0x3556E:'Signed curve lookup', 0x355C8:'Unsigned curve lookup',
        0x3560C:'Signed grid lookup', 0x35720:'Unsigned grid lookup',
        0x30918:'Speed limiter state logic', 0x31800:'Overspeed diagnostic path',
        0x2F59E:'Store calculated load', 0x3D8EE:'Copy speed coordinate for fuel',
        0x3DE50:'Fuel calculation · divisor arithmetic', 0x1E3B4:'Mode 01 response path',
        0x3A774:'Idle coefficient lookup by mode',
    }.items():
        marker(i, text)

    # A branch on zero demonstrates a local conditional use, not a Boolean data type.
    tests, reads = defaultdict(list), defaultdict(list)
    for r in read('Evidence/Operand_sites'):
        i, a = int(r['site'], 16), int(r['target'], 16)
        assert d[i:i+4] == bytes.fromhex(r['instruction'])
        marker(i, r['type'].capitalize() + ' · ' + (r['parameter'] or 'data at ' + hx(a)), a)
        if r['type'] != 'fixed':
            continue
        reads[a].append((i, int(r['bits'])//8))
        j = i + 4
        if d[i] != 0xF3 or j not in ops or any(b[a] not in (0,1) for b in variants.values()):
            continue
        cond = d[j] >> 4 if d[j] in (0x2D, 0x3D) else d[j+1] >> 4 if d[j] == 0xEA else None
        if cond in (2, 3):
            what = 'zero' if cond == 2 else 'nonzero'
            tests[a].append([i, what])
            marker(j, 'Branch on ' + what + ' after reading ' + hx(a), a)
    # Explicit exclusions from high-confidence role assignment. See the report.
    unclear = {0x44220, 0x44221, 0x442E8, 0x49413, 0x4A398, 0x4A399, 0x4A3AA, 0x4A3BC}
    assert set(tests) - pars.keys() == {0x4866A} and unclear <= tests.keys()
    axes = {hx(i) for i in pars if pars[i]['kind'] == 'Breakpoint'}
    for a, p in pars.items():
        k = {'Grid':'map', 'Curve':'curve', 'Scalar':'scalar', 'Breakpoint':'axis'}.get(p['kind'], 'index')
        if a in tests:
            assert k == 'scalar' and p['format'] == 'u8'
            k = 'open' if a in unclear else 'proposed' if p['role_basis']=='HW023 transfer' else 'gate'
        fields = {key:p[key] for key in ('category','kind','format','role_basis','access','z_unit','equation','x_signal','y_signal')}
        for dim in ['x', 'y']:
            ref = p[dim+'_ref']
            if ref in axes:
                fields[dim] = int(ref, 16)
        fields.update(rows=int(p['rows']), cols=int(p['columns']), sites=[int(t,16) for t in p['trace_pcs'].split()])
        add(a, int(p['last_byte'],16)+1, k, p['parameter'], p['description'], obj=fields, tests=tests.get(a,[]))
    add(0x4866A,0x4866B,'othergate','Diagnostic branch byte','Three byte loads followed by zero tests. The effect remains unresolved. Excluded from the XDF.',tests=tests[0x4866A])
    for r in read('Evidence/Lookup_calls'):
        i = int(r['site'],16)
        dest = int(r['target'][:5],16) if re.match('^[0-9A-F]{5}',r['target']) else None
        assert d[i] == 0xDA and d[i:i+4] == bytes.fromhex(r['lookup_bytes'])[-4:]
        marker(i, r['call'] + ' · ' + (pars[dest]['parameter'] if dest in pars else r['target']), dest)
    # Add a second layer of evidence without counting any instruction twice.
    connections = {(i,a) for i,_,_,a in marks}
    for a,p in pars.items():
        for site in p['trace_pcs'].split():
            i = int(site,16)
            if (i,a) not in connections:
                marker(i, 'Trace · '+p['parameter'], a)
    for r in read('Evidence/Axis_links'):
        i = int(r['coordinate_site'],16)
        a = int(r['axis'],16) if re.fullmatch('[0-9A-F]{5}',r['axis']) else int(r['table'],16)
        marker(i, r['dimension']+' coordinate · '+r['source']+' for '+r['table'], a)
    for r in read('Evidence/Unit_evidence'):
        for site in r['sites'].split():
            marker(int(site,16),r['signal']+' · '+r['reason'],int(r['offset'],16))
    for r in read('Evidence/Learned_defaults'):
        a, b = int(r['file_default'],16), int(r['last_byte'],16)+1
        assert digest(d[a:b]) == r['sha256']
        add(a,b,'default',r['interpretation'],f"{r['rows']} × {r['columns']} {r['format']} initial cells copied to RAM {r['ram']}. These are initial values, not the live adaptations.",links=[int(r['x'],16),int(r['y'],16)])
    # The prefix participates in the same RAM copy as the first two tables.
    # Do not let a run of zeros reclassify it as padding.
    assert d[0x1542C:0x15440] == bytes.fromhex('e6f4 640a e6f5 0100 e6fa d0e2 e6f3 a900 da04 e849')
    add(0xA64,0xAA4,'data','RAM initialization prefix','Zero bytes preceding the learned tables, copied toward E2D0. Individual fields unresolved.',links=[0x1543C,0xAA4])
    for i, t in [(0x1543C,'Fuel adaptation'),(0x15584,'Rear feedback'),(0x33D4C,'Knock correction')]:
        marker(i, t+' · RAM initializer copy')
    marker(0x409E8,'Word copy routine used for RAM initialization')
    for j in range(4):
        a = 0x4B1B4 + 2*j
        assert int.from_bytes(d[a:a+2],'little') == 0xE75E + 24*j
        add(a,a+2,'data','Knock adaptation pointer '+str(j),f'RAM address {0xE75E + 24*j:04X} for this channel. Linked to the corresponding default cells.', links=[0xCDC+24*j])
    for r in read('Evidence/Fixed_records'):
        a,b = int(r['first'],16),int(r['last'],16)+1
        assert d[a:b] == bytes.fromhex(r['raw'])
        add(a,b,'data','Fixed record '+r['record']+' at '+r['base'],r['description'],links=[int(x,16) for x in r['sites'].split()])
    for r in read('Evidence/Diagnostic_indices'):
        for col in ('list1','list2'):
            a = int(r[col],16)
            add(a,a+2,'data',f"{r['base_code']} · {col} entry {r['index']}",'Diagnostic code list. '+r['notes'],links=[int(r[key],16) for key in ('record6','record4','monitor_masks','summary')])
    for r in read('Evidence/Diagnostic_units'):
        marker(int(r['handler'],16),'PID '+r['PID']+' · '+r['signal'])
        marker(int(r['load'],16),r['signal']+' from RAM '+r['ram']+' · '+r['encoding'])
    # Preserve the initial inventory through PID 20 to reproduce the original
    # gap list. revisit() checks the inclusive bound and adds PID 21.
    assert d[0x1e3cc:0x1e3d0] == bytes.fromhex('47 fc 21 00')
    for pid in range(33):
        a = 0x7DC + 2*pid
        dest = int.from_bytes(d[a:a+2],'little')+0x1C000
        assert dest in ops
        add(a,a+2,'data',f'OBD PID {pid:02X} dispatch','Near handler entry for Mode 01. Some entries share a default target.',
            links=[dest],targets=[dest],firstIndex=pid)
    for a, uses in reads.items():
        b = a + max(w for _,w in uses)
        if not any(used[a:b]):
            add(a,b,'read','Fixed operand outside the XDF','Read by application code. The function or enclosing record is unresolved.',links=[i for i,_ in uses])

    # Distinct six-byte patterns, kept separate from proven record roles and code.
    assert all(d[i:i+2] == b'\x05\0' for i in range(0x200,0x4A6,6))
    add(0x200,0x4A6,'pattern','113 repeated six-byte records','Each starts with 05 00, then two words resembling a RAM address and size. Purpose unverified.')
    for start, stop in [(0x4E8,0x560),(0x57E,0x734)]:
        for i in range(start,stop,6):
            dest = int.from_bytes(d[i+2:i+6],'little') - 0x4000
            assert dest in ops and d[i+1] == 0
            add(i,i+6,'pattern',f'Possible dispatch record {d[i]:02X}','A small ID followed by a segmented address matching an instruction boundary. Use unverified.',links=[dest])
        assert d[stop:stop+6] == b'\xff'+bytes(5)
        add(stop,stop+6,'pattern','Possible record terminator','FF followed by five zero bytes at the end of the repeated pattern.')
    for a,b,name in [(0xE22,0xE37,'Timer text'),(0xE38,0xE87,'Comment area text'),
                     (0x1420A,0x1421A,'Startup text'),(0x43F96,0x43F9D,'Software ID'),
                     (0x43FA4,0x43FAC,'Fiat drawing number'),(0x43FB8,0x43FC3,'Hardware ID'),
                     (0x43FC8,0x43FCD,'Family'),(0x44006,0x44020,'Secondary software text'),
                     (0x4B2B4,0x4B2B7,'Trailing tag')]:
        assert d[a:b].isascii() and d[a:b].decode().isprintable(), hx(a)
        add(a,b,'meta',name,d[a:b].decode().strip())
    add(0x43F8D,0x43F92,'meta','ISO identification bytes','0D 07 8F 19 91 also appears in the 1808 diagnostic ID. This match alone does not identify a build.')
    assert d[0x43F8D:0x43F92] == bytes.fromhex('0d 07 8f 19 91')
    for a,order in [(0x43F86,'big'),(0x43FB0,'little')]:
        val,inv = [int.from_bytes(d[j:j+2],order) for j in (a,a+2)]
        assert val == 0x1AB8 and inv+val == 65535
        add(a,a+4,'meta','Stored checksum pair',f'{order.capitalize()}-endian value 1AB8 and complement E547. Agreement does not validate the flash.')
    for i in [0x43F78,0x43F92,0x43FA0]:
        assert d[i:i+4] == bytes.fromhex('aa55cc33')
        add(i,i+4,'meta','Header marker','AA 55 CC 33 precedes header fields.')
    assert all(b[0x4000:0x14000] == bytes(65536) for b in variants.values())
    add(0x4000,0x14000,'gap','64 KiB zero window','All four 1812 exports contain zeros here. File layout evidence only. Physical coverage and free space are unknown.')
    for m in re.finditer(rb'\x00{64,}|\xff{64,}',d):
        for gap in re.finditer(rb'\x00{64,}',used[m.start():m.end()]):
            a,b = m.start()+gap.start(),m.start()+gap.end()
            if all(buf[a:b] == d[a:b] for buf in variants.values()):
                add(a,b,'fill',f'Possible fill · repeated {d[a]:02X}','At least 64 identical 00 or FF bytes across the four files after removing prior claims. No proof this region is unused.')
    excluded = read('Evidence/Outside_XDF')
    for m in re.finditer(rb'\x00+', bytes(used)):
        a,b = m.span()
        clues = [r['comment'] for r in excluded if int(r['first'],16)<=a and int(r['last'],16)>=b and r['first']!='00000']
        add(a,b,'unknown','Unclassified bytes',clues[0] if clues else 'No specific role assigned. May contain constants, embedded tables, alignment or code.')
    ranges.sort(key=lambda r:r['a'])
    assert all(used) and sum(r['b']-r['a'] for r in ranges)==N
    assert sum(r['b']-r['a'] for r in ranges if 'obj' in r)==24594
    ranges = revisit(d,variants,ops,ranges,marker,observations())
    assert ranges[0]['a'] == 0 and ranges[-1]['b'] == N and all(r['k'] in KEY for r in ranges)
    return d, variants, ranges, [list(m) for m in sorted(set(map(tuple,marks)))]


def csv_text(columns, rows):
    out = StringIO()
    w = csv.writer(out, lineterminator='\n')
    w.writerow(columns)
    w.writerows(rows)
    return out.getvalue()


def outputs():
    d, variants, ranges, marks = inventory()
    counts = Counter()
    subcounts = Counter()
    rows, switches, reviewed = [], [], []
    offsets = lambda items: ' '.join('0x'+hx(i) for i in items)
    for r in ranges:
        a, b, k = r['a'], r['b'], r['k']
        counts[k] += b-a
        subcounts[k] += max(0, min(b,C1)-max(a,C0))
        obj = r.get('obj', {})
        rows.append(['0x'+hx(a), '0x'+hx(b-1), b-a, KEY[k][1], KEY[k][0], r['title'],
                     r['note'],obj.get('format',''),obj.get('role_basis',''),obj.get('access','')])
        if 'prior' in r:
            low,high = r['prior']
            reviewed.append(['0x'+hx(low), '0x'+hx(high-1), '0x'+hx(a), '0x'+hx(b-1), b-a,
                             r['evidence'],KEY[k][0],r['title'],r['note'],
                             offsets(r.get('sites',[])), offsets(r.get('links',[])),
                             offsets(r.get('targets',[])), offsets(r['different'])])
        if r.get('tests'):
            switches.append(['0x'+hx(a),KEY[k][0],r['title'],*[buf[a] for buf in variants.values()],
                             ' | '.join('0x'+hx(pc)+' branch on '+t for pc,t in r['tests']),r['note']])
    summary = [[title, group, counts[k], f'{100*counts[k]/N:.5f}',subcounts[k],
                f'{100*subcounts[k]/(C1-C0):.5f}'] for k,(title,group,_) in KEY.items()]
    assert len(switches)==129 and sum(counts.values())==N and sum(subcounts.values())==C1-C0
    assert sum(counts[k] for k in KEY if KEY[k][1]=='Program estimate') == 182920
    assert sum(subcounts[k] for k in KEY if KEY[k][1]=='XDF')==24580
    payload = dict(key=KEY, ranges=ranges, marks=marks, sha=SHA, size=N, split=SPLIT,observed=observations(),
                   window=[C0,C1], data=base64.b64encode(d).decode(),
                   tails={k:base64.b64encode(b[SPLIT:]).decode() for k,b in variants.items() if k!='M3'})
    template = (HERE / 'viewer.in').read_text(encoding='utf-8')
    content = json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    assert template.count('@@PAYLOAD@@') == 1
    return {'Viewer.html':template.replace('@@PAYLOAD@@', content),
            'coverage.csv':csv_text(['Class','Group','Bytes','Percent of file','Main window bytes','Percent of main window'],summary),
            'ranges.csv':csv_text(['First','Last inclusive','Bytes','Group','Class','Name','Description','Format','Role evidence','Access'], rows),
            'review.csv':csv_text(['Original first','Original last inclusive','First','Last inclusive','Bytes',
                                   'Evidence','Class','Name','Description','Instruction sites','Related offsets',
                                   'Jump targets in entry order','Positions varying across 1812 files'],reviewed),
            'switches.csv':csv_text(['File offset','Evidence','Label',*variants.keys(),'Load offsets and following test','Description'],switches),
            'sites.csv':csv_text(['First','Last inclusive','Annotation','Related file byte'],
                                 (['0x'+hx(i),'0x'+hx(i+n-1),text,'0x'+hx(dest) if dest is not None else ''] for i,n,text,dest in marks))}


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--check',action='store_true',help='Recompute and compare without writing')
    check = ap.parse_args().check
    for name, text in outputs().items():
        path = HERE / name
        raw = text.encode('utf-8')
        if check:
            if path.read_bytes() != raw:
                raise SystemExit('Stale output: '+name)
        else:
            path.write_bytes(raw)
        print(name, len(raw), 'bytes')
