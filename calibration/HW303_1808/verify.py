"""Read-only check for the specific 320 KiB FGTech 59F.M3 HW303 spare export."""
import argparse
import hashlib
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
STEM = 'IAW59F_M3_HW303_1808-0MZ'
NAME = STEM + '_55181132.bin'
IMAGE = HERE / NAME
if not IMAGE.exists():
    IMAGE = HERE.parent.parent / 'firmware' / '59F' / '320KiB' / NAME
SHA = 'ad68c91d457697eb28afed0b93ad3a13a827a35f4dae95cc48202dbfd5857aa6'
FIELDS = {0x47F8D:bytes.fromhex('0D078F1991'), 0x47F96:b'18080MZ',
          0x47FA4:b'55181132', 0x47FB8:b'IAW59FHW303', 0x47FC8:b'59FM3'}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def inspect(b):
    if len(b) != 0x50000:
        raise ValueError(f'Expected the 327680-byte FGTech layout, got {len(b)} bytes.')
    checks = {
        'five identification fields': all(b[i:i+len(s)] == s for i,s in FIELDS.items()),
        'FF interval 08000-17FFF': b[0x8000:0x18000] == b'\xff'*0x10000,
    }
    value = (sum(b[:0x8000])+sum(b[0x18000:])) & 65535
    for pos, order in [(0x47F86,'>'),(0x47FB0,'<')]:
        checks[f'word and inverse at {pos:05X}'] = (
            struct.unpack_from(order+'HH',b,pos) == (value, value ^ 65535))
    checks['exact project spare SHA-256'] = sha(b)==SHA
    return value, checks


def check_pair(paths):
    data = [path.read_bytes() for path in paths]
    valid = True
    for n,b in enumerate(data,1):
        print(f'Read {n}   {len(b)} bytes   SHA-256 {sha(b)}')
        value, checks = inspect(b)
        print(f'Range sum {value:04X}   inverse {value ^ 65535:04X}')
        for k,ok in checks.items():
            print('  '+('OK' if ok else 'DIFFERENT')+'  '+k)
        valid &= all(checks.values())
    if len(paths)==2:
        diffs = [i for i,(x,y) in enumerate(zip(*data)) if x!=y]
        print('Differing bytes',len(diffs))
        if diffs:
            print(f'First {diffs[0]:05X}   last {diffs[-1]:05X}')
            valid = False
        if paths[0].samefile(paths[1]):
            print('Same file supplied twice. No second export to compare.')
            valid = False
    print('Checks apply to the exported files only. No EEPROM, read coverage or write certification.')
    return valid


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reads',type=Path,nargs='*',help='First and optionally second unmodified export')
    args = parser.parse_args()
    if len(args.reads)>2:
        parser.error('Supply at most two files.')
    try:
        sys.exit(0 if check_pair(args.reads or [IMAGE]) else 1)
    except (OSError,ValueError) as exc:
        sys.exit(str(exc))
