"""Read-only replay of three 59F.M3 HW303 1808-0MZ limiter branches.

No serial IO or binary changes. Only the instruction forms and flag uses on
these paths are implemented. The caller supplies both speeds and two clocks.
"""
from hashlib import sha256
from pathlib import Path
from struct import unpack_from

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / "firmware/59F/320KiB/IAW59F_M3_HW303_1808-0MZ_55181132.bin"
BIN = IMAGE.read_bytes()
if sha256(BIN).hexdigest() != "ad68c91d457697eb28afed0b93ad3a13a827a35f4dae95cc48202dbfd5857aa6":
    raise ValueError("This replay is specific to the archived 1808-0MZ spare read")
if not __debug__:
    raise RuntimeError("Run without -O so the instruction checks are enabled")


def word(p):
    return unpack_from("<H", BIN, p)[0]


def run(pc, stops, ram, clock=0, events=0):
    """Stop before a channel action. Simulate the five called arithmetic/time helpers."""
    r = [None] * 16
    cmp = None

    def load(addr):
        return ram[addr] if addr >= 0xC000 else word(0x44000 + addr)

    for _ in range(100):
        if pc in stops:
            return pc
        op, z = BIN[pc:pc+2]
        hi, lo = divmod(z, 16)
        n = word(pc+2)
        nxt = pc + (4 if (op & 15) in (2, 3, 6, 7, 10) else 2)
        if op == 0xF2:
            r[lo] = cmp = load(n)
        elif op == 0xF0:
            r[hi] = r[lo]
        elif op in (0xE0, 0xE6):
            r[lo] = hi if op == 0xE0 else n
        elif op in (0xF3, 0xE1):
            # All byte destinations are low bytes, never used as full words.
            assert lo % 2 == 0
            r[lo // 2] = cmp = ram[n] if op == 0xF3 else hi
        elif op in (0xF6, 0xF7):
            assert n >= 0xC000 and (z == 0x8E or hi == 15)
            if z == 0x8E:  # ZEROS register
                ram[n] = 0
            elif op == 0xF6:
                ram[n] = r[lo]
            else:
                assert lo % 2 == 0
                ram[n] = r[lo // 2] & 255
        elif op in (0x42, 0x48):
            cmp = r[lo] - load(n) if op == 0x42 else r[hi] - lo
        elif op in (0x47, 0x49):
            reg, rhs = (lo, n) if op == 0x47 else (hi, lo)
            assert reg % 2 == 0
            cmp = (r[reg // 2] & 255) - rhs
        elif op == 0x22:
            r[lo] = (r[lo] - load(n)) & 65535
        elif op == 0x7C:
            r[lo] >>= hi
        elif op == 0x66:
            r[lo] &= n
        elif op == 0x02:
            r[lo] = (r[lo] + load(n)) & 65535
        elif op in (0x0D, 0x2D, 0x3D, 0x8D, 0x9D, 0xED, 0xFD):
            take = {0x0D: True, 0x2D: cmp == 0, 0x3D: cmp != 0,
                    0x8D: cmp < 0, 0x9D: cmp >= 0, 0xED: cmp > 0, 0xFD: cmp <= 0}
            if take[op]:
                nxt += 2 * (z if z < 128 else z - 256)
        elif op == 0xEA and z == 0:
            nxt = (pc & 0xF0000) | n
        elif op == 0xDA:
            target = (z << 16) | n
            if target == 0x3938A:
                r[4] = min(65535, r[12] * r[13] // r[14])
            elif target in (0x39D84, 0x39DB6):
                now = clock if target == 0x39D84 else events
                r[4], r[5] = now & 65535, now >> 16
            elif target in (0x39D9C, 0x39DCE):
                now = clock if target == 0x39D9C else events
                since = (r[13] << 16) | r[12]
                threshold = (r[15] << 16) | r[14]
                r[4] = int(((now - since) & 0xFFFFFFFF) >= threshold)
            else:
                raise ValueError(f"Unexpected call to {target:05X}")
        else:
            raise ValueError(f"Unsupported instruction at {pc:05X}: {op:02X} {z:02X}")
        pc = nxt
    raise RuntimeError("Unexpected branch loop")


def state(previous, rpm):
    ram = {0xDC8B: previous, 0xDC6E: rpm, 0xDC86: word(0x4E282)}
    run(0x33E22, {0x33ED4}, ram)
    return ram


def check_landmarks():
    """Static anchors outside the three replayed blocks."""
    for pc, sequence in {
        0x338E2: "f2fe 82a2 f6fe 86dc",         # Release margin to DC86
        0x33CB4: "f2fc 68a2 f2fd c2dc f2fe c4dc f2ff 6edc da03 be9b",
        0x33CD6: "f6f4 72dc",                   # Filter output
        0x42C5A: "f3f2 8bdc 2d0c 4922 ea20 202d 4924 ea20 e02d",
        0x42DE0: "f2f8 0276 7f03 0d29",         # State 4 divisor
        0x1C786: "da01 a4df f0d4 f0c8 da04 1643",  # Timing correction and add
        0x1E2D0: "f2f4 18d2",                   # Return correction
        0x1E168: "f2f8 0a59 f6f8 1ad2",         # State 4 timing target
        0x1E226: "f2f8 0c59 f6f8 1ad2",         # State 8 timing target
        0x1F46A: "c2fc 40d3 da03 b465 ea00 22f8",  # Alternate channel path
        0x1F626: "da01 20f0 f6f4 3cd3 f6f5 3ed3",  # Ordinary pulse calculation
        0x1F702: "c2fc 40d3 f2fd 18d3 f2fe 3cd3 f2ff 3ed3 da03 065a",
    }.items():
        assert BIN.startswith(bytes.fromhex(sequence), pc), hex(pc)
    assert [word(a) for a in (0x4B602, 0x4990A, 0x4990C)] == [1300, 100, 50]
    assert BIN[0x4F1FA:0x4F1FE] == bytes([0, 1, 1, 0])
    print("Fuel, spark and RPM instruction anchors matched.")


def check():
    check_landmarks()
    assert [word(a) for a in (0x4E27E, 0x4E280, 0x4E282)] == [6500, 6530, 50]
    assert BIN[0x4E2EC] == 0 and word(0x4E2EE) == 6600
    assert word(0x4C5E4) == 0 and unpack_from("<I", BIN, 0x4C5E6)[0] == 1000
    # Compare each prior state with the expected transitions on both edges.
    speeds = (6449, 6450, 6499, 6500, 6529, 6530, 6531)
    expected = {0: (0, 0, 0, 2, 2, 2, 2), 2: (8, 8, 8, 2, 2, 4, 4),
                4: (2, 2, 2, 2, 2, 4, 4), 8: (0, 8, 8, 2, 2, 2, 2)}
    for old, row in expected.items():
        for rpm, new in zip(speeds, row):
            ram = state(old, rpm)
            assert ram[0xDC8B] == new, (old, rpm, ram)
            assert ram[0xDC8A] == int(rpm >= 6500 or new == 8)
    print("28 state and active-flag boundary cases passed.")
    # Start at the injector gate after earlier channel checks have passed.
    # The first clock has an origin of zero. The second counts event ticks.
    for filtered, ticks, level in [(6529, 998, 0), (6530, 998, 0),
                                   (6531, 0, 100), (6530, 1000, 100),
                                   (6529, 1002, 100)]:
        ram = state(2, 6530)
        ram.update({0xDC72: filtered, 0xD356: 0, 0xD358: 0,
                    0xD35A: 0, 0xD35C: 0, 0xD354: 0})
        run(0x1F9A6, {0x1FA8A}, ram, clock=ticks)
        assert ram[0xD35E] == level
        assert ram[0xD360] == int(level > 0)
        assert ram[0xD352] == (256 if level else 0)
        # 1F46A prepares the channel for 365B4. 1F476 resumes ordinary logic.
        exits = {0x1F46A, 0x1F476}
        assert run(0x1F426, exits, ram, events=10) == (0x1F46A if level else 0x1F476)
        if level:
            assert ram[0xD354] == 256
            assert run(0x1F426, exits, ram, events=10) == 0x1F476
            assert run(0x1F426, exits, ram, events=11) == 0x1F46A
        print(f"Filtered {filtered}, elapsed {ticks} -> level {level}, increment {ram[0xD352]}")
    # State 4 alone is insufficient. Conversely, state 2 plus a lagging
    # filtered reading above the secondary threshold can request a skip.
    ram = state(0, 6529)
    ram[0xDC72] = 6531
    run(0x1F9A6, {0x1FA8A}, ram)
    assert ram[0xDC8B] == 2 and ram[0xD35E] == 100
    # Once the active flag clears, the base timestamp is refreshed. Choose
    # values that avoid the separate low-speed and other intervention paths.
    ram = state(8, 6449)
    ram.update({0xDC74: 100, 0xD15A: 0})
    run(0x1F9A6, {0x1FA8A}, ram, clock=0x10002)
    assert (ram[0xD356], ram[0xD358], ram[0xD360]) == (2, 1, 0)
    print("Inactive reset and injection branch checks passed. No output pins simulated.")


if __name__ == "__main__":
    check()
