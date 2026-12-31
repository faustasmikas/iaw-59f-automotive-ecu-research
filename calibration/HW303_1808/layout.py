"""Reproduce the 1808 file-offset comparison with 1812. No ECU communication."""
from collections import defaultdict, Counter
import csv
from pathlib import Path
import struct
from verify import IMAGE, HERE, STEM, inspect, sha

OLD = HERE.parent / 'HW303_1812'
DATA = IMAGE.read_bytes()
REFERENCE = next((OLD/'Reference').glob('*1812-0MZ*.bin')).read_bytes()
assert all(inspect(DATA)[1].values())
assert sha(REFERENCE) == '7b8161b0187d2e5478d73c1e828f3677dce9b3cd03c3bd4e0851fe7d98b1f983'
# Old start, exclusive end, offset to add for this particular pair only.
# Each whole interval has an identical and unique match in the 1808 tail.
BLOCKS = [
    (0x44020,0x442E0,0x4000), (0x442EE,0x476F3,0x4002),
    (0x48000,0x4839A,0x4000), (0x483C4,0x48681,0x3FE0),
    (0x48696,0x4889C,0x3FE0), (0x4889E,0x489F4,0x3FDE),
    (0x489F6,0x4931C,0x3FDE), (0x4933C,0x4AA69,0x3FDE),
    (0x4AD55,0x4ADD0,0x3FDE), (0x4B0EB,0x4B1B4,0x3FDE),
]
# Separately inspected direct references in or between blocks. Do not silently
# transfer definitions at a changed boundary, even for small equal scalars.
SPECIAL = {
    0x483BA:(0x4C39C,0x1EA38), 0x483BC:(0x4C39E,0x1EA30),
    0x483BE:(0x4C3A0,0x1ED14), 0x483C0:(0x4C3A2,0x1EC1E),
    0x4866C:(0x4C64C,0x224BC), 0x489F4:(0x4C9D2,0x2611A),
    0x4931C:(0x4D2FA,0x28998), 0x4B21C:(0x4F1FA,0x1E7BC)
}
for start,end,delta in BLOCKS:
    span = REFERENCE[start:end]
    assert DATA[start+delta:end+delta]==span and DATA.count(span,0x48000)==1, hex(start)
for old,(address,site) in SPECIAL.items():
    assert int.from_bytes(DATA[site+2:site+4],'little')+0x44000==address
for address,code in {
    0x1CDB6:'e6fc 0e44 f2fd c8df f2fe ccdf e6ff 1800 da03 9291',
    0x41996:'f2f8 c8df e6fc a26b f0d8 f2fe 8ae0 e6ff 1800 da03 a692',
    0x41580:'f2fc ccdf f6fc 8ae0',
    0x32A16:'e6fc c097 f2fd d6df f2fe ccdf e6ff 1800 da03 a692',
    0x3F4C0:'e6fc f0a5 a8d0 e0be da03 a090 f6f4 c8df',
    0x3F4EA:'e6fc 30a6 f0d8 e6fe 1700 da03 a090 f6f4 ccdf',
    0x3F55A:'e6fc b8a6 a8d0 e0be da03 a090 f6f4 d6df',
    0x33E22:'f2f8 7ea2 f6f8 82dc f2f9 80a2 f6f9 84dc',
    0x33E4A:'f2f8 6edc 42f8 82dc 8d30 0d2c f2f8 6edc 42f8 84dc',
    0x3F532:'e6fc a0a6 98d0 e0fe da03 a090 f6f4 d4df',
    0x28998:'e6fc fa92 f2fd d4df da03 3691',
    0x28A28:'e6fc fa92 f2fd d4df da03 3691',
    0x1EFCC:'e6fc ce83 f2fd 96d3 e0be da03 a090',
    0x1EFDC:'e6fc ce83 f0d8 da03 3691 f6f4 4cd3',
    0x1EFEA:'e6fc 0684 f0d8 da03 dc90 f6f4 48d3',
    0x1EFFE:'e6fc b285 f2fd d4df da03 3691 f6f4 4ad3',
    0x1F00E:'e6fc e683 f2fd d4df da03 3691 f6f4 46d3',
    0x1F03C:'f2f8 4cd3 5c38 7c18 e00f f0e8 da03 ea95',
    0x1F08E:'f2fe 4ad3 e00f da03 ea95',
    0x1F0CC:'f2f8 48d3 f0e8 bcfe 0098 107e',
    0x1F172:'f2f8 ac83 0d02 f2f8 a883',
    0x1F196:'f087 7089 2d05 f2f8 46d3 e006 0098 1076',
    0x1F1B4:'e6fc 3284 f2fd c8df f2fe cedf e6ff 1800 da03 a692',
}.items():
    assert DATA.startswith(bytes.fromhex(code),address),hex(address)


def positions():
    # Selected ST10 linear instruction spans. The two gaps around the entry code
    # are data. A linear reference is not proof of execution or physical units.
    for p,end in [(0x18046,0x181B2),(0x1821C,0x44780)]:
        while p<end:
            yield p
            p+=4 if (DATA[p]&15) in (2,3,4,5,6,7,10) else 2
        assert p==end


def word(p):
    return int.from_bytes(DATA[p:p+2],'little')


def operands():
    matches = defaultdict(list)
    ops=list(positions())
    skip=set()
    for i,p in enumerate(ops):
        op,b = DATA[p:p+2]
        if op in (0xD7,0xDC):
            skip.update(ops[i+1:i+2+((b>>4)&3)])
        if p in skip:
            continue
        target=0x44000+word(p+2)
        if not 0x48020<=target<0x4F300:
            continue
        if (op<=0x73 and (op&15) in (2,3)) or op in (0xF2,0xF3,0xC2,0xD2,0x82,0x92,0xA2,0xB2):
            matches['read',target,8 if op%2 or op in (0xC2,0xD2) else 16].append(p)
        elif op in (0xD4,0xF4):
            matches['index',target,8 if op==0xF4 else 16].append(p)
        elif op==0xE6 and b>=0xF0:
            matches['pointer',target,0].append(p)
            if b!=0xFC:
                continue
            args={}
            for j in ops[i+1:i+11]:
                o,v=DATA[j:j+2]
                if o in (0xDA,0xDB,0xCB,0xBB):
                    if o==0xDA and v==3:
                        func=word(j+2)
                        if func==0x90A0 and 14 in args:
                            count=args[14]+1
                            matches['locator',target-2*count,count].append(j)
                        if func in (0x90DC,0x9136):
                            matches['curve',target,0].append(j)
                        if func in (0x9192,0x92A6) and 15 in args:
                            matches['grid',target,args[15]].append(j)
                    break
                if o==0xE6 and v>=0xF0 or o==0xE0:
                    if v&15==12:
                        break
                    args[v&15]=word(j+2) if o==0xE6 else v>>4
    return matches


def values(r,b,at):
    fmt={'s8':'b','s16':'h','s32':'i','u8':'B','u16':'H','u32':'I'}[r['format']]
    return list(struct.unpack_from('<'+str(int(r['rows'])*int(r['columns']))+fmt,b,at))


def compare():
    hits=operands()
    with (OLD/'Parameters.csv').open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    evidence={}
    for r in rows:
        old=int(r['offset'],16)
        n=int(r['bytes'])
        addr=next((old+shift for x,y,shift in BLOCKS if x<=old and old+n<=y),None)
        if old in SPECIAL:
            addr=SPECIAL[old][0]
        if addr is None:
            continue
        width=int(r['format'][1:])
        if r['kind']=='Breakpoint':
            typ,count='locator',n//2
        elif r['access']=='Interpolation':
            typ,count=('grid',int(r['columns'])*2) if r['kind']=='Grid' else ('curve',0)
        elif r['access']=='Direct read':
            typ,count='read',min(16,width)
        elif r['access']=='Indexed read':
            typ,count='index',width
        else:
            typ,count='pointer',0
        sites=hits[typ,addr,count]
        if not sites and old in SPECIAL:
            typ,sites='operand',[SPECIAL[old][1]]
        if not sites and typ in ('grid','curve','read','index'):
            typ,sites='pointer',hits['pointer',addr,0]
        if not sites:
            typ='block'
        if width==32 and typ=='read' and not hits['read',addr+2,16]:
            typ='low word'
        evidence[r['offset']]=(addr,typ,sites)
    # Reject anything without a corroborating code reference, including its dependents.
    for k in list(evidence):
        if evidence[k][1] in ('block','low word'):
            del evidence[k]
    for r in rows:
        if any(r[s+'_ref'].startswith('4') and r[s+'_ref'] not in evidence for s in 'xy'):
            evidence.pop(r['offset'],None)
    return rows,evidence


if __name__=='__main__':
    rows,ev=compare()
    print(len(ev),Counter(v[1] for v in ev.values()))
    print('Omitted',[(r['offset'],r['parameter'][:18]) for r in rows if r['offset'] not in ev])
