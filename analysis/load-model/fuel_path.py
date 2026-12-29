"""Partial ST10 replay of the 1812 throttle blend, ceiling and divisor branches.

Use only the entry/exit pairs in sample(). Registers are local to each block.
This deliberately stops on unsupported instructions or unprovided RAM. There
is no scheduler, IO, state evolution, or simulation of the whole ECU.
"""
from replay import buf, coordinate, replay, w


def block(start, stop, ram, visited):
    r = [0]*16
    carry = 0
    cmp = 0
    speed_bit = None

    def load(addr, byte=False):
        if addr >= 0xC000:
            return ram[addr]
        return buf[0x40000 + addr] if byte else w(0x40000 + addr)

    pc = start
    for _ in range(200):
        if pc == stop:
            return r[4]
        visited.add(pc)
        op, z = buf[pc:pc+2]
        a, b = divmod(z, 16)
        word = w(pc+2)
        nxt = pc + (4 if (op & 15) in (2, 3, 6, 7, 10) else 2)
        if op == 0xF0:
            r[a] = r[b]
        elif op == 0xF2:
            r[b] = cmp = load(word)
        elif op in (0xF3, 0xE1):
            # All byte destinations in the tested paths use low bytes.
            assert b % 2 == 0
            cmp = load(word, True) if op == 0xF3 else a
            r[b//2] = (r[b//2] & 0xFF00) | cmp
        elif op in (0xF6, 0xF7):
            assert word >= 0xC000
            if z == 0x8E:  # ZEROS register
                ram[word] = 0
            elif op == 0xF6:
                ram[word] = r[b]
            else:
                assert b % 2 == 0
                ram[word] = r[b//2] & 255
        elif op in (0xE0, 0xE6):
            r[b] = a if op == 0xE0 else word
        elif op == 0x22:
            r[b] = (r[b] - load(word)) & 65535
        elif op == 0x40:
            cmp = r[a] - r[b]
        elif op in (0x42, 0x46, 0x48):
            assert op != 0x48 or b < 8
            cmp = r[a]-b if op == 0x48 else r[b]-(load(word) if op == 0x42 else word)
        elif op in (0x47, 0x49):
            reg, rhs = (b, word) if op == 0x47 else (a, b)
            assert reg % 2 == 0 and (op == 0x47 or rhs < 8)
            cmp = (r[reg//2] & 255) - rhs
        elif op in (0x00, 0x20, 0x28, 0x30, 0x38):
            rhs = b if op & 8 else r[b]
            if op & 16:
                rhs += carry
            val = r[a] - rhs if op & 32 else r[a] + rhs
            carry = int(val < 0 or val > 65535)
            r[a] = val & 65535
            if pc in (0x2EA90, 0x2EA9A):
                # Signed 32-bit comparison against zero, high word R15.
                cmp = ((r[15] ^ 0x8000) - 0x8000)*65536 + r[7]
        elif op in (0x0D, 0x2D, 0x3D, 0x8D, 0x9D, 0xBD, 0xFD):
            take = {0x0D: True, 0x2D: cmp == 0, 0x3D: cmp != 0, 0x8D: cmp < 0, 0x9D: cmp >= 0,
                    0xBD: cmp <= 0, 0xFD: cmp <= 0}[op]
            if take:
                nxt += 2*(z if z < 128 else z-256)
        elif op == 0xEA:
            if {0: True, 0x20: cmp == 0, 0x30: cmp != 0}[z]:
                nxt = 0x3C000 + word
        elif op in (0x7E, 0x7F) and z == 3:
            speed_bit = op == 0x7F
        elif op == 0x9A and pc == 0x3F0D0:
            assert z == 3 and word == 0x7003 and speed_bit is not None
            if not speed_bit:
                nxt += 6
        elif op == 0x9A and pc == 0x3DDEC:
            assert z == 0xF1 and word == 0x4006
            if not (r[1] & 0x10):
                nxt += 12
        elif op == 0xDA:
            target = (z << 16) + word - 0x4000
            if target == 0x355C8:
                r[4] = replay(target, r[12], r[13])
            elif target == 0x35720:
                r[4] = replay(target, *r[12:])
            elif target in (0x35478, 0x35804):
                # Unsigned fixed-point multiply/divide, saturated to a word.
                div = 1000 if target == 0x35478 else r[14]
                r[4] = min(65535, r[12]*r[13]//div)
            else:
                raise ValueError(hex(target))
        elif pc in (0x2EAA0, 0x2EAA6) and op in (0x88, 0x98):
            pass  # Saved R13 is unchanged between this push and pop.
        else:
            raise ValueError(f'Unsupported instruction at {pc:05X}: {op:02X} {z:02X}')
        pc = nxt
    raise RuntimeError('No exit from replay block')


def sample(rpm, load, throttle=0, feedback=0, update=1, cached=1000,
           operating=0x20, inhibit=0, coolant=90, previous_speed=None):
    """Use neutral remaining trims. Optional speed transition from state 0 or 2."""
    speed = coordinate('rpm', rpm)
    ram = {0xDFC8: speed, 0xE086: speed, 0xDFC4: coordinate('load', load),
           0xDBD0: throttle, 0xE07C: operating, 0xD972: inhibit,
           0xD961: feedback, 0xDFEF: update, 0xE08C: cached,
           0xDBA4: coolant+40, 0xDFDC: coordinate("water", coolant+40), 0xE0AE: 1000,
           0xE0B2: 1000, 0xE0B8: 1000, 0xE0BA: 1000,
           0xE172: 10000, 0xE17A: 1000, 0xDA1E: 0,
           0xDC87: 0, 0xE16A: 0, 0xE081: 0}
    visited = set()
    block(0x2EA44, 0x2EAD2, ram, visited)
    block(0x3D9A4, 0x3D9D8 if update else 0x3DBB2, ram, visited)
    block(0x3DBB2, 0x3DC14, ram, visited)
    block(0x3DCCC, 0x3DE00, ram, visited)
    if previous_speed is not None:
        # Only model first entry to speed state 2 and the transition 2 -> 4.
        assert (previous_speed == 0 and rpm < w(0x4A2A2)) or (
            previous_speed == 2 and rpm >= w(0x4A2A2))
        ram.update({0xDC6A: rpm, 0xE08A: rpm, 0xDC87: previous_speed, 0xE081: previous_speed})
        block(0x30918, 0x309AA, ram, visited)
    ram[0xE174] = block(0x3EFC8, 0x3F1C4, ram, visited)
    return ram, visited
