"""Build the 1808 checksum page and the two public offline packages."""
import argparse
import base64
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'downloads'
LAB = ROOT / 'calibration/Checksum1808'
EVIDENCE = ROOT / 'bench/spare2'
REF = ROOT / 'firmware/59F/320KiB/IAW59F_M3_HW303_1808-0MZ_55181132.bin'
ORIGINAL = 'ad68c91d457697eb28afed0b93ad3a13a827a35f4dae95cc48202dbfd5857aa6'
PACKAGES = {
    '59F_Checksum_1808_1.0': (LAB, ('Corrector.html','checksum.py','test_checksum.py','README.md')),
    '59F_HW303_1808_Spare2': (EVIDENCE, ('A/stream.raw','A/timing.csv','B/stream.raw',
                                         'B/timing.csv','verify_captures.py','README.md')),
}

def digest(data):
    return sha256(data).hexdigest()

def page():
    raw = REF.read_bytes()
    if digest(raw)!=ORIGINAL:
        raise ValueError('Reference mismatch')
    with (ROOT/'calibration/HW303_1808/Crosswalk.csv').open(encoding='utf-8-sig',newline='') as f:
        rows = [[int(r['1808_file'],16),int(r['bytes']),r['parameter']]
                for r in csv.DictReader(f) if r['1808_file']]
    end = 0x48000
    for start,n,_ in rows:
        if start<end or n<=0 or start+n>len(raw):
            raise ValueError('Crosswalk ranges')
        end = start+n
    if len(rows)!=1403 or sum(n for _,n,_ in rows)!=24078:
        raise ValueError('Crosswalk inventory')
    source = (LAB/'Corrector.template').read_text(encoding='utf-8')
    source = source.replace('__REF__',ORIGINAL)
    source = source.replace('__TAIL__',base64.b64encode(raw[0x48000:]).decode())
    return source.replace('/*CATALOG*/',json.dumps(rows,separators=(',',':')).replace('</','<\\/')).encode()

def entries(stem):
    folder, paths = PACKAGES[stem]
    data = {n:(folder/n).read_bytes() for n in paths}
    data[REF.name] = REF.read_bytes()
    data['SHA256SUMS.txt'] = ''.join(f'{digest(data[n])}  {n}\n' for n in sorted(data)).encode()
    return {f'{stem}/{n}':v for n,v in data.items()}

def build(check=False, page_only=False):
    target = LAB/'Corrector.html'
    content = page()
    if not check:
        target.write_bytes(content)
    if target.read_bytes()!=content:
        raise ValueError('Rebuild Corrector.html')
    if page_only:
        return
    manifest = OUT/'SHA256SUMS.txt'
    lines = manifest.read_text().splitlines()
    for stem in PACKAGES:
        file = OUT/(stem+'.zip')
        data = entries(stem)
        if not check:
            dest = io.BytesIO()
            with ZipFile(dest,'w') as archive:
                for name in sorted(data):
                    item = ZipInfo(name, date_time=(2027,1,1,0,0,0))
                    item.create_system=3
                    item.external_attr=0o100644<<16
                    archive.writestr(item,data[name],compress_type=ZIP_DEFLATED,compresslevel=9)
            file.write_bytes(dest.getvalue())
        with ZipFile(file) as archive:
            if sorted(archive.namelist())!=sorted(data) or any(archive.read(k)!=v for k,v in data.items()):
                raise ValueError(f'Package mismatch {stem}')
        line = f'{digest(file.read_bytes())}  {file.name}'
        if not check:
            lines = [x for x in lines if not x.endswith('  '+file.name)]+[line]
        if lines.count(line)!=1:
            raise ValueError('Download hash mismatch')
        print(line)
    if not check:
        manifest.write_text('\n'.join(lines)+'\n')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--check',action='store_true')
    ap.add_argument('--page-only',action='store_true')
    args=ap.parse_args()
    build(args.check,args.page_only)
