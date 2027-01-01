"""Cross-check Lab 0.11 against the 320 KiB spare export. No hardware I/O.
Optional private inputs: --records <Lab 0.9 JSON> --diag <PF1C diagnostic ZIP>.
Only aggregate results are printed. No file contents are executed.
"""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile
from check_guzzi_bench import pairs, frame

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'lab/0.11/source'
D=(ROOT/'firmware/59F/320KiB/IAW59F_M3_HW303_1808-0MZ_55181132.bin').read_bytes()
assert sha256(D).hexdigest()=='ad68c91d457697eb28afed0b93ad3a13a827a35f4dae95cc48202dbfd5857aa6'
def w(i):
    return int.from_bytes(D[i:i+2],'little')
def expect(pos,template):
    data=bytes.fromhex(template)
    assert D[pos:pos+len(data)]==data,hex(pos)
def enabled(offset,number):
    return bool(D[offset+number//8] & 1<<(number%8))

def inventory():
    table={D[i]:w(i+2)+w(i+4)*65536 for i in range(0x44e8,0x4560,6)}
    assert table[0x30]==0x21126 and table[0x14]==0x20eb8 and table[0x21]==0x2067a
    expect(0x20ee8,"c0c6 0096 46f9 00ff 3d1f da02 ee41 e7fc 5400")
    expect(0x20c66,"f2fc 78de d4dc 2800 a92d 3d1b e6fd 0013")
    expect(0x20c9a,"e7fe e000")
    expect(0x4c642,"be3eb811")
    expect(0x227be,"f3fc 4886")
    assert D[0x4c648]==0x80 and w(0x48114)==w(0x49de4)==30000 and w(0x48116)==w(0x49de6)==50000
    expect(0x2274c,"f2fd e2db da02 de36")
    expect(0x22788,"f2fd e4db da02 de36")
    expect(0x236de,"e05e f6fd 0efe d110 5bee")
    expect(0x4ea86+0x40,"f6d1 02d2")
    expect(0x1f654,"f2f8 3cd3 f6f8 16d3")
    expect(0x4ea86+0x28,"f6e5")
    expect(0x3a176,"f6fc 78de")
    expect(0x412a6,"e6fc 86aa da03 76a1")
    expect(0x23802,"da03 10fe db00")
    expect(0x3fe10,"e01c da02 2465")
    expect(0x237f0,"f2fc 78de d44c 1200 d45c 1400 da02 f8ff")
    expect(0x4ea98,"a087 0100")
    expect(0x187a0,"e01c da02 2465")
    expect(0x2652a,"e6fc f6e5 e6fd 2200")
    expect(0x210e2,"f42d 9686")
    expect(0x21192,"e6f8 78ab")
    expect(0x211b2,"47fc 7d00 2d03 47fc 7e00 3d02 49e4")
    expect(0x2125c,"49e7")
    expect(0x2129c,"49e0")
    expect(0x212c6,"49e4")
    outputs={k:int(i,0) for k,i in re.findall(r'\{"(\w+)", "(?:actuators|adjustments)", .*?, (\w+)\},',(SRC/'service.go').read_text())}
    targets={'ac':0x2382c,'coil1':0x2384a,'coil2':0x238a0,'idle':0x238f6,'pump':0x23982,'tach':0x239a0,
             'inj1':0x239fc,'inj2':0x23a5c,'inj3':0x23aba,'inj4':0x23b1a,'fan1':0x23b7a,'fan2':0x23b98,
             'front':0x23bb6,'rear':0x23c16,'purge':0x23c76,'mil':0x23d14,'temp':0x23d44}
    entries={D[i]:i for i in range(0x4eb78,0x4ec4a,10)}
    assert set(outputs.values())|{0,127}==set(entries) and len(outputs)==19
    for name,i in outputs.items():
        assert (enabled(0x4c696,i) if i<0x78 else enabled(0x4c69c,i-0x78)),name
        a=entries[i]
        fn=w(a+6)+65536*w(a+8)
        if name in targets:
            selector=D[a+5]
            assert D[a+1:a+4]==b'\1\1\0' and fn==0x23808
            assert 0x20000+w(0x4872+2*(selector-1))==targets[name],name
        else:
            assert D[a+3]==1 and fn=={'adaptive':0x237f0,'phonic':0x23802}[name]
    with (ROOT/'bench/1808-0MZ-pf1c.csv').open() as f:
        widths={int(row['local_id_hex'],16):int(row['data_bytes']) for row in csv.DictReader(f)
                if row['reply']=='positive' and int(row['local_id_hex'],16)<128}
    assert set(widths)=={i for i in range(0x30,0x80) if enabled(0x4c676,i)}
    lists=re.findall(r'\{"A[0-7]", "[^"]+", \[\]byte\{([^}]+)\}',(SRC/'fiat.go').read_text())
    assert len(lists)==8
    groups={}
    for j,line in enumerate(lists):
        p=0x473a+4*j
        i=D[p]
        assert i==160+j and enabled(0x4c676,i)
        ptr=0x44000+w(p+2)
        members=[x for x in D[ptr:ptr+D[p+1]] if enabled(0x4c676,x)]
        assert members==[int(k,16) for k in line.split(',')]
        assert sum(widths[x] for x in members)==[18,18,18,22,12,4,11,4][j]
        groups[i]=members
    print('Verified 64 IDs, eight firmware groups, 17 output dispatch targets and two learning paths. Physical effects untested.')
    return groups

def private_records(path,members):
    raw=json.loads(path.read_text())
    rows={}
    for row in raw['Exchanges']:
        if not row['Action'].startswith('Local '):
            continue
        tx=bytes.fromhex(row['TX'])
        rx=bytes.fromhex(row['RX'])
        assert rx.startswith(tx)
        addr,p=frame(tx)
        addr2,q=frame(rx[len(tx):])
        assert addr==addr2==b'' and p[0]==33 and q[:2]==bytes((97,p[1]))
        rows[p[1]]=q[2:],int(row['ElapsedMs'])
    assert len(rows)==65 and rows[166][0]==b''.join(rows[k][0] for k in members)
    print("A6 payload match. Millisecond budget with 60 ms gaps, single vs grouped:",
          sum(rows[k][1]+60 for k in members),rows[166][1]+60)

def private_diag(path):
    with ZipFile(path) as z:
        records=[(a,b) for n in z.namelist() if n.lower().endswith('.log') for a,b in pairs(z.read(n))]
    for a,b in [('14ff00','54ff00'),('307e04','707e04'),('1800ff00','5800')]:
        assert (bytes.fromhex(a),bytes.fromhex(b)) in records
    print('Confirmed prior clear and reset acknowledgements. No physical effects inferred.')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--records',type=Path)
    parser.add_argument('--diag',type=Path)
    args=parser.parse_args()
    groups=inventory()
    if args.records:
        private_records(args.records,groups[166])
    if args.diag:
        private_diag(args.diag)
