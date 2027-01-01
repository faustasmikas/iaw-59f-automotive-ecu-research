"""Offline verifier for the two spare-2 KKL recordings. Standard library only.
Optional --private takes the extracted user folder and compares both dump files
and each stream with the sanitized release. No session data is printed.
"""
import argparse
from bisect import bisect_right
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = 'IAW59F_M3_HW303_1808-0MZ_55181132.bin'
IMAGE = HERE / NAME
if not IMAGE.exists():
    IMAGE = HERE.parent.parent / 'firmware/59F/320KiB' / NAME
DIGEST = 'ad68c91d457697eb28afed0b93ad3a13a827a35f4dae95cc48202dbfd5857aa6'
META = {
    'A': ('a089e3ab996aa1c0d666980c26a9d2718a3b6d2f3a4ba325803d3c18ddefbdc7', 401, 5),
    'B': ('e474a425df019fc37d7ff73ef9068c53d2d345d948678c0fda4c614826014dc1', 126, 3),
}
COLUMNS = 'record,stream_offset,bytes,first_us,last_us'

def require(cond, message):
    if not cond:
        raise ValueError(message)

def sha(b):
    return sha256(b).hexdigest()

def extract(raw, start=0, private=False):
    """Select only positive data replies in the observed spare export layout."""
    pos, payload, spans = start, bytearray(), []
    for i in range(5472):
        j = i % 342
        if private and i:
            pos += 10 if j else 29
        n = 48 if j < 341 else 16
        frame = raw[pos:pos+n+11]
        expected = bytes((0x80,1,16,n+6,0x76,0x21,0x40+(48*j)//256,0,0,n))
        require(len(frame)==n+11 and frame[:10]==expected, f'Frame layout at record {i+1}')
        require(sum(frame[:-1])%256==frame[-1], f'Frame checksum at record {i+1}')
        payload.extend(frame[10:-1])
        spans.append((pos,len(frame)))
        pos += len(frame)
    require(pos==len(raw) and len(payload)==0x40000, 'Coverage or trailing data')
    image = payload[:0x8000] + b'\xff'*0x10000 + payload[0x8000:]
    return bytes(image), spans

def sanitize(key, stream, reference):
    """Accept only the two pinned input streams. Never copy a private header."""
    raw = stream.read_bytes()
    signature, start, warnings = META[key]
    summary = json.loads(stream.with_name('summary.json').read_text())
    require(sha(raw)==signature==summary['SHA256'] and summary['FileVerified'], 'Input hash')
    require(summary['Baud']==10400 and summary['Bytes']==len(raw), 'Source metadata')
    require(summary['Confirmed']==(key=='A'), 'ID status')
    image, spans = extract(raw, start, True)
    require(image==reference, 'Private payload differs from the public reference')
    chunks = [json.loads(x) for x in stream.with_name('timeline.jsonl').read_text().splitlines()]
    require(chunks[0]['kind']=='start' and chunks[-1]['kind']=='end' and
            chunks[-1]['offset']==len(raw), 'Timeline bounds')
    events = chunks[1:-1]
    require(len(events)==summary['Chunks'], 'Timeline length')
    offsets, flags, end, last = [], [], 0, 0
    for e in events:
        require(e['kind']=='rx' and e['offset']==end and e['length']>0 and
                isinstance(e['us'],int) and e['us']>=last, 'Chunk bounds or ordering')
        offsets.append(end)
        end += e['length']
        last = e['us']
        if e.get('flags'):
            flags.append(e['flags'])
            require(end<=start, 'Unexpected flag in transfer')
    require(end==len(raw) and flags==[16]*warnings and summary['Warnings']==warnings, 'Flags')
    def stamp(p):
        return events[bisect_right(offsets,p)-1]['us']
    t0 = stamp(start)
    rows = [COLUMNS]
    public = bytearray()
    for i,(p,n) in enumerate(spans,1):
        rows.append(f'{i},{len(public)},{n},{stamp(p)-t0},{stamp(p+n-1)-t0}')
        public.extend(raw[p:p+n])
    return {'stream.raw':bytes(public), 'timing.csv':('\n'.join(rows)+'\n').encode()}

def verify(private=None, export=None):
    ref = IMAGE.read_bytes()
    require(len(ref)==327680 and sha(ref)==DIGEST, 'Reference hash')
    if export and not private:
        raise ValueError('--export requires --private')
    if private:
        for name in ['spare ecu nr2','spare ecu nr2 second read']:
            require((private/name).read_bytes()==ref, 'Dump differs from first spare')
        print('Both private dumps and original reference are byte-identical.')
        sources = {sha(p.read_bytes()):p for p in private.glob('*/stream.raw')}
        require(set(sources)=={r[0] for r in META.values()}, 'Unexpected source streams')
    for key,(digest,_,_) in META.items():
        dest = (export or HERE) / key
        if private:
            cleaned = sanitize(key,sources[digest],ref)
            if export:
                dest.mkdir(parents=True,exist_ok=False)
                for name,data in cleaned.items():
                    (dest/name).write_bytes(data)
            for name,data in cleaned.items():
                require((dest/name).read_bytes()==data, 'Public copy mismatch')
        raw = (dest/'stream.raw').read_bytes()
        image,spans = extract(raw)
        require(image==ref, 'Captured image mismatch')
        table = (dest/'timing.csv').read_text().splitlines()
        require(len(table)==5473 and table[0]==COLUMNS, 'Timing row count')
        last = 0
        for i,((p,n),row) in enumerate(zip(spans,table[1:]),1):
            ident,offset,size,t1,t2 = map(int,row.split(','))
            require((ident,offset,size)==(i,p,n) and last<=t1<=t2 and
                    (i>1 or t1==0), 'Timing index')
            last = t2
        print(f'{key}  {len(raw)} reply bytes  {len(spans)} records  {last/1e6:.6f} s  {sha(raw)}')
    print(f'Both reconstructions match {sha(ref)} with 64 KiB of FF padding.')

if __name__=='__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--private',type=Path,help='Optional original extracted folder')
    ap.add_argument('--export',type=Path,help='Write reviewed data frames into a new directory')
    args = ap.parse_args()
    verify(args.private,args.export)
