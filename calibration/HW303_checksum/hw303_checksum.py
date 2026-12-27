"""Read-only, experimental IAW 59F HW303 304 KiB additive checksum comparison.
Run with Python 3.8+ and one or two BIN paths. Uses only the standard library.
A field relationship or an arithmetic match is not proof of ECU acceptance.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys

SIZE = 0x4C000
PAIRS = ((0x43F86, "big"), (0x43FB0, "little"))
MASK = 0xffff
KNOWN_PREFIX = '0982182a1c71a2ffe0c211bd073654bdd00dcbf44a43284ff69310009e5d5609'
def hex16(n):
    return f'0x{n & MASK:04X}'

def field(b,offset,order):
    return int.from_bytes(b[offset:offset+2],order)

def inspect(b):
    if len(b) != SIZE:
        raise ValueError(f'Expected a 311296-byte BIN, received {len(b)} bytes. No resizing performed.')
    if b[0x43FB8:0x43FC3] != b'IAW59FHW303' or b[0x43FC8:0x43FCB] != b'59F':
        raise ValueError('Missing IAW59FHW303 or 59F identification in this layout.')
    sw = b[0x43F96:0x43F9D].decode('ascii','replace')
    model = b[0x43FC8:0x43FCD].decode('ascii','replace')
    primary = field(b,0x43FB0,'little')
    words = [field(b,p+z,endian) for p,endian in PAIRS for z in (0,2)]
    consistent = words == [primary,primary ^ MASK]*2
    total = (sum(b[:0x4000]) + sum(b[0x14000:])) & MASK
    return dict(model=model, software=sw, sha256=hashlib.sha256(b).hexdigest(),
                matches_installer_program=hashlib.sha256(b[:0x43f80]).hexdigest()==KNOWN_PREFIX,
                primary_LE=hex16(primary), primary_inverse_LE=hex16(words[3]),
                mirror_BE=hex16(words[0]), mirror_inverse_BE=hex16(words[1]),
                fields_consistent=consistent, visible_sum=hex16(total),
                residual=hex16(primary-total) if consistent else None,
                known_middle_padding=not any(b[0x4000:0x14000]))

def compare(original,edited):
    old=inspect(original)
    new=inspect(edited)
    if not old['fields_consistent']:
        raise ValueError('Original checksum copies or complements disagree. No prediction.')
    if not old['known_middle_padding']:
        raise ValueError('Original has a different layout in the expected zero-filled gap. No prediction.')
    for start,end in ((0,0x43f86),(0x43f8a,0x43fb0),(0x43fb4,0x44000)):
        if original[start:end]!=edited[start:end]:
            raise ValueError('Different program, header or padding. Use the same original BIN and its calibration edit.')
    diff=[i for i in range(0x44000,SIZE) if original[i]!=edited[i]]
    delta=sum(edited[i]-original[i] for i in diff)
    candidate=(int(old['primary_LE'],16)+delta)&MASK
    return dict(changed_bytes_in_tail=len(diff),
                first_change=f'0x{diff[0]:05X}' if diff else None,
                last_change=f'0x{diff[-1]:05X}' if diff else None,
                signed_byte_sum_change=delta,
                candidate_16bit=hex16(candidate),
                edited_fields_match_candidate=new['fields_consistent'] and new['primary_LE']==hex16(candidate),
                warning='Experimental arithmetic only. Zero change is a self-comparison. No ECU test or flash approval.')

def read_bin(path):
    if path.stat().st_size != SIZE:
        raise ValueError(f'{path.name} must be 304 KiB (311296 bytes).')
    return path.read_bytes()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('original',type=Path)
    parser.add_argument('edited',nargs='?',type=Path)
    args=parser.parse_args()
    try:
        orig=read_bin(args.original)
        result={'original':inspect(orig),'notice':'Read-only research calculation. A consistent field can still contain a stale value. No verification of ECU acceptance. 1808-0MZ is untested.'}
        if args.edited is not None:
            edit=read_bin(args.edited)
            result.update(edited=inspect(edit),comparison=compare(orig,edit))
        print(json.dumps(result,indent=2))
    except (OSError,ValueError) as err:
        print(str(err),file=sys.stderr)
        return 2
    return 0
if __name__=='__main__':
    sys.exit(main())
