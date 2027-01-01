"""Offline IAW 59F.M3 HW303 1808-0MZ checksum corrector. Python 3.9+."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
NAME = 'IAW59F_M3_HW303_1808-0MZ_55181132.bin'
ORIGINAL = HERE / NAME
if not ORIGINAL.is_file():
    ORIGINAL = HERE.parent.parent / 'firmware/59F/320KiB' / NAME
SHA = 'ad68c91d457697eb28afed0b93ad3a13a827a35f4dae95cc48202dbfd5857aa6'
SIZE, CAL = 0x50000, 0x48000
COPIES = ((0x47F86, '>HH'), (0x47FB0, '<HH'))
OFFSETS = {i for p, _ in COPIES for i in range(p, p+4)}

def digest(data):
    return hashlib.sha256(data).hexdigest()

def read_bin(path):
    with path.open('rb') as f:
        data = f.read(SIZE + 1)
    if len(data) != SIZE:
        raise ValueError('Expected exactly 327,680 bytes in the original FGTech layout.')
    return data

def ranges(a, b):
    start = None
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y and start is None:
            start = i
        if x == y and start is not None:
            yield start, i
            start = None
    if start is not None:
        yield start, len(a)

def checkword(image):
    return (sum(image[:0x8000]) + sum(image[0x18000:])) & 0xFFFF

def calculate(data, stock):
    if digest(stock) != SHA:
        raise ValueError('Original does not match the two verified 1808-0MZ spares.')
    if len(data) != SIZE:
        raise ValueError('Expected 320 KiB.')
    buf = bytearray(data)
    # Normalize arbitrary stale or corrupt pairs before summing. Each valid
    # pair contributes 510, independent of byte order and word value.
    for p, fmt in COPIES:
        struct.pack_into(fmt, buf, p, 0, 0xFFFF)
    if data[0x8000:0x18000] != stock[0x8000:0x18000]:
        raise ValueError('The FF padding changed. Check the export layout.')
    first = next((i for i in range(CAL) if i not in OFFSETS and data[i] != stock[i]), None)
    if first is not None:
        raise ValueError(f'Unexpected code or identity difference at 0x{first:05X}.')
    if len(set(data[CAL:])) == 1:
        raise ValueError('Uniform calibration region. Check for an incomplete file.')
    edits = [(CAL+i,CAL+j) for i,j in ranges(stock[CAL:],data[CAL:])]
    delta = sum(data[CAL:]) - sum(stock[CAL:])
    value = checkword(buf)
    if value != (0x7214 + delta) & 0xFFFF:
        raise ValueError('Range sum and reference delta disagree.')
    inv = value ^ 0xFFFF
    pairs = []
    for p, fmt in COPIES:
        struct.pack_into(fmt, buf, p, value, inv)
        pairs.append(dict(offset=f'0x{p:05X}', before=data[p:p+4].hex(' ').upper(),
                          after=buf[p:p+4].hex(' ').upper()))
    out = bytes(buf)
    changed = [i for i,(x,y) in enumerate(zip(data,out)) if x!=y]
    if (len(out) != SIZE or not set(changed) <= OFFSETS or checkword(out) != value
            or any(struct.unpack_from(fmt,out,p)!=(value,inv) for p,fmt in COPIES)):
        raise ValueError('Post-correction verification failed.')
    status = ('correction needed' if changed else
              'original reference' if data == stock else 'already consistent')
    return out, dict(status=status, input_sha256=digest(data), output_sha256=digest(out),
                     calibration_bytes_changed=sum(j-i for i,j in edits),
                     calibration_ranges_inclusive=[[f'0x{i:05X}',f'0x{j-1:05X}'] for i,j in edits],
                     delta=delta, checksum=f'{value:04X}', inverse=f'{inv:04X}', copies=pairs,
                     corrected_offsets=[f'0x{i:05X}' for i in changed],
                     scope='Offline range sum only. Edits and ECU acceptance are unverified.')

def run(path, original=ORIGINAL, output=None):
    data = read_bin(path)
    fixed, report = calculate(data, read_bin(original))
    if output is not None:
        if fixed == data:
            report['saved'] = False
        else:
            # Exclusive create also rejects aliases of either input.
            with output.open('xb') as f:
                f.write(fixed)
            if read_bin(output) != fixed:
                raise ValueError('Saved data failed verification. Discard the output.')
            report['saved'] = True
    return report

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('edited', type=Path)
    parser.add_argument('--original', type=Path, default=ORIGINAL, help='Exact reference BIN')
    parser.add_argument('--out', type=Path, help='Create a new file only if correction is needed')
    args = parser.parse_args()
    try:
        result = run(args.edited,args.original,args.out)
    except (OSError,ValueError) as exc:
        sys.exit(f'Stopped. {exc}')
    print(json.dumps(result, indent=2))
    if result['corrected_offsets'] and not result.get('saved'):
        sys.exit(2)
