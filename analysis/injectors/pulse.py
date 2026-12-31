"""Trace selected 59F.M3 HW303 1812-0MZ injector calculations offline.

The binary is read-only. No diagnostic, programming or ECU I/O code.
The isolated pulse builder starts with a supplied request and RAM state.
It does not simulate the fuel strategy, timing peripherals or an injector.
"""
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / 'load-model'))
import replay as rom  # Also checks the 304 KiB M3 file's SHA-256 in make.py.


def words(addr, count, signed=False, buf=rom.buf):
    return struct.unpack_from('<' + str(count) + ('h' if signed else 'H'), buf, addr)


AXES = dict(pressure=words(0x483D6,12), voltage=words(0x4A6A2,16))
CURVES = dict(pg=words(0x483EE,12), po=words(0x48426,12,True),
              vg=words(0x485D2,16), va=words(0x48406,16))
LIMITS = words(0x483C8,5)  # Normal floor, transition, alternate floor, comparison, mode gain.


def interpolate(axis, curve, x):
    """Integer 8-bit fractional weights with endpoint clamping."""
    if x <= axis[0]:
        return curve[0]
    for i, hi in enumerate(axis[1:]):
        if x < hi:
            fraction = (x-axis[i])*256 // (hi-axis[i])
            return curve[i] + (curve[i+1]-curve[i])*fraction // 256
    return curve[-1]


def parameters(p, v):
    """Independent arithmetic model. p is the internal difference, v in decivolts."""
    return tuple(interpolate(AXES['pressure' if k[0]=='p' else 'voltage'], CURVES[k],
                             p if k[0]=='p' else v) for k in ('pg','po','vg','va'))


def flash_lookups(p, v):
    """Replay the actual locator and both signed and unsigned 1D routines."""
    px = rom.replay(0x35532, 0x83EE, p, 11)
    vx = rom.replay(0x35532, 0xA6C2, v, 15)
    return (rom.replay(0x355C8, 0x83EE, px),
            rom.s(rom.replay(0x3556E, 0x8426, px)),
            rom.replay(0x355C8, 0x85D2, vx),
            rom.replay(0x355C8, 0x8406, vx))


def pressure_replay(reference, primary, selected, position, mode):
    """Run 1AF48 up to the two pressure lookup results. Inputs are raw RAM.

    Only the non-overflowing pressure range and positions 0..720 are modeled.
    Calls to the short multiply/divide and saturating add helpers use their
    integer arithmetic. The locator and interpolators run in rom.replay.
    """
    assert 0 <= position <= 720 and 0 <= mode <= 255
    assert all(0 <= p < 2000 for p in (reference,primary,selected))
    ram = {0xDBAC:reference, 0xDBB0:primary, 0xDBAE:selected,
           0xD316:position, 0xDFFE:mode}
    r = [0]*16
    pc = 0x1AF48
    cmp = 0
    for _ in range(80):
        if pc == 0x1AFCE:
            return ram[0xD394],ram[0xD34A],rom.s(ram[0xD346])
        op,spec = rom.buf[pc:pc+2]
        a,b = divmod(spec,16)
        w = rom.w(pc+2)
        nxt = pc+(4 if op&15 in (2,3,6,10) else 2)
        if op == 0x88:
            pass  # prologue only
        elif op == 0xF3 and spec==0xF2:
            r[1] = ram[w]
        elif op == 0x49 and spec==0x21:
            cmp = (r[1]&255)-1
        elif op in (0x0D,0x3D):
            if op==0x0D or cmp:
                nxt += 2*spec  # both branches here are forward
        elif op == 0xF2:
            r[b] = ram[w]
        elif op == 0xF6:
            ram[w] = r[b]
        elif op == 0xF0:
            r[a] = r[b]
        elif op == 0x81:
            r[a] = -r[a] & 65535
        elif op in (0xE0,0xE6):
            r[b] = a if op==0xE0 else w
        elif op == 0x20:
            r[a] = (r[a]-r[b]) & 65535
        elif op in (0x02,0x22):
            r[b] = (r[b]+(1 if op==0x02 else -1)*ram[w]) & 65535
        elif op == 0xDA:
            target = (spec<<16)+w-0x4000
            x,y,z = r[12:15]
            if target == 0x35804:
                r[4] = min(65535,x*y//z)
            elif target == 0x35500:
                prod = rom.s(x)*y
                assert 0 <= y <= 1000
                r[4] = ((1 if prod>=0 else -1)*(abs(prod)//1000)) & 65535
            elif target == 0x35430:
                r[4] = max(0,min(65535,x+rom.s(y)))
            elif target in (0x35532,0x355C8,0x3556E):
                r[4] = rom.replay(target,x,y,z)
            else:
                raise RuntimeError(f'Unexpected helper at {target:05X}')
        else:
            raise RuntimeError(f'Unsupported instruction at {pc:05X}')
        pc = nxt
    raise RuntimeError('No return from the selected pressure path')


def normal(request, params, mode=False, runtime=1000, alt=False):
    """Ordinary positive request, third argument zero, no cut or transition."""
    pg, po, vg, va = params
    base = request * (4*pg) // 1000
    if mode:
        base = base * LIMITS[4] // 1000
    base = base * vg // 1000
    scaled = base * runtime // 1000
    pressure_added = max(scaled + po, 0)
    bounded = max(pressure_added, LIMITS[2 if alt else 0])
    return scaled, pressure_added, bounded, bounded + va if bounded else 0


def pulse_replay(request, params, mode=False, runtime=1000, alt=False, state=0, arg=0):
    """Execute the selected integer block from 1AFF6 through the return value.

    Uses firmware bytes for moves, offsets, gain selection, arithmetic, clamps,
    zero and transition decisions. The long multiply/divide helper at 35A64
    is modeled by positive integer division. Refuse out-of-scope operands.
    Stop before the register restore. Never patch the file or a live ECU.
    """
    pg, po, vg, va = params
    assert 0 < request <= 62500 and 0 <= pg < 8192
    assert 0 <= vg <= 2000 and 0 < runtime <= 2000 and arg in (0, 1)
    assert -32768 <= po <= 32767 and 0 <= va <= 65535
    ram = {0xD34A:pg, 0xD346:po & 0xFFFF, 0xD348:vg, 0xD344:va,
           0xDD75:int(mode), 0xD2F8:int(alt), 0xDFFA:state, 0xDE74:0xAAA8,
           0xD8FC:runtime}
    def read(address):
        return ram[address] if address >= 0xC000 else rom.w(0x40000 + address)
    r = [0]*16
    r[12:15] = [request & 65535, request >> 16, arg]
    stack, comparison, carry = [], 0, 0
    pc = 0x1AFF6
    for _ in range(160):
        if pc == 0x1B180:
            return r[4] | (r[5]<<16)
        op, spec = rom.buf[pc:pc+2]
        a, b = divmod(spec, 16)
        w = rom.w(pc+2)
        nxt = pc + (4 if op & 15 in (2,3,4,5,6,7,10) else 2)
        if op == 0x88:
            assert b == 0
            stack.append(r[a])
        elif op == 0xF0:
            r[a] = r[b]
        elif op in (0xE0, 0xE6):
            r[b] = a if op == 0xE0 else w
        elif op == 0xF2:
            r[b] = read(w)
        elif op == 0xD4:
            assert pc == 0x1B08A and w == 0x52
            r[a] = read(r[b] + w)
        elif op == 0xA8:
            assert r[b] == 0xD8FC
            r[a] = read(r[b])
        elif op in (0xE1,0xF3):
            assert b % 2 == 0
            value = a if op == 0xE1 else read(w)
            r[b//2] = (r[b//2] & 0xFF00) | value
        elif op == 0xF7:
            assert w == 0xD33F
            ram[w] = 0 if spec==0x8E else r[b//2] & 255
        elif op == 0x5C:
            r[b] = (r[b] << a) & 65535
        elif op == 0x7C:
            r[b] >>= a
        elif op == 0xBC:
            assert a==15
            r[b] = (rom.s(r[b]) >> a) & 65535
        elif op == 0xDA:
            assert (spec << 16) + w - 0x4000 == 0x35A64
            assert stack[-2:] == [0,1000]
            prod = (r[12] + (r[13] << 16)) * (r[14] + (r[15] << 16))
            assert 0 <= prod < 65536000  # Direct, non-overflowing DIVU cases only.
            r[4], r[5] = prod // 1000, 0
        elif op == 0x08:
            assert spec == 4  # Pop the two denominator words.
            del stack[-2:]
        elif op in (0x00,0x10):
            val = r[a] + r[b] + (carry if op==0x10 else 0)
            r[a], carry = val & 65535, val >> 16
        elif op in (0x20,0x28):
            value = r[a] - (r[b] if op==0x20 else b)
            r[a], carry = value & 65535, int(value < 0)
            low = r[a]
        elif op in (0x30,0x38):
            # All compared values fit signed 32 bits for the selected cases.
            r[a] = (r[a] - (r[b] if op==0x30 else b) - carry) & 65535
            comparison = (rom.s(r[a]) << 16) + low
        elif op == 0x70:
            r[a] |= r[b]
            comparison = r[a]
        elif op == 0x46:
            comparison = r[b] - w
        elif op == 0x49:
            assert not a%2
            comparison = (r[a//2]&255) - b
        elif op in (0x0D,0x2D,0x3D,0xBD,0xED):
            if {0x0D:True, 0x2D:comparison==0, 0x3D:comparison!=0,
                0xBD:comparison<=0, 0xED:comparison>0}[op]:
                nxt += 2*(spec if spec < 128 else spec-256)
        elif op == 0xEA and spec==0:
            nxt = 0x10000 + w - 0x4000
        else:
            raise RuntimeError(f'Unsupported instruction {pc:05X}: {op:02X} {spec:02X}')
        pc = nxt
    raise RuntimeError('No return from the selected pulse path')
