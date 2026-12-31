"""Reproduce the 59F.M3 HW303 1812 CAN inferences offline. Python 3.10+."""
import argparse
from hashlib import sha256
from math import isclose
from pathlib import Path
import re
from struct import unpack_from


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DBC = HERE / 'IAW59F_M3_HW303_1812.dbc'
IMAGES = ROOT / 'firmware/59F/304KiB'
SHA = '7b8161b0187d2e5478d73c1e828f3677dce9b3cd03c3bd4e0851fe7d98b1f983'
OLD_SHA = '6a179092fa7844303f0c9ee012203fc7e147af6b4ffe667acb7f55e27a97af4b'


def exact(d, pos, hexstr):
    expected = bytes.fromhex(hexstr)
    assert d[pos:pos+len(expected)] == expected, f'Unexpected bytes at {pos:05X}'


def timing(d):
    """Translate the bounded search at 36992. This is a calculation, not a scope reading."""
    def word(addr):
        return unpack_from('<H', d, addr)[0]

    exact(d, 0x2B05C, 'da03 72a9')
    exact(d, 0x3697A, 'e7f2 4100 e6fc 00ef b92c')
    exact(d, 0x369AA, 'd110 1ba8 f2fb 0cfe f2fa 0efe da04 5649 7045 3d36')
    exact(d, 0x369D8, 'da03 7894')
    exact(d, 0x369EE, 'da03 0498')
    exact(d, 0x36A1A, 'f0ed f079 5cc7 5c88 0078 0076 06f7 4000')
    exact(d, 0x36A3A, 'e6f8 04ef b878')
    exact(d, 0x36A8A, 'e1ac e6f9 00ef b9c9')
    error, khz, mult, product = map(word, [0x36996, 0x3699C, 0x369A8, 0x369C4])
    target, scale = word(0x369D6), word(0x369E8)
    assert (khz, mult, product, target, scale) == (25000, 100, 250, 700, 1000)
    assert product * mult == khz and word(0x369F4) == target
    improvements = []
    for brp in range(word(0x36A2E) + 1):
        if khz % (mult * (brp + 1)):
            continue
        quanta = product // (brp + 1)
        sample = quanta * target // scale
        delta = target - sample * scale // quanta
        t1, t2 = sample - 2, quanta - sample - 1
        if delta < error and 2 <= t1 <= 15 and 1 <= t2 <= 7:
            error = delta
            improvements.append((t2 << 12) | (t1 << 8) | word(0x36A28) | brp)
    assert improvements == [0x7F49, 0x2558]
    btr = improvements[-1]
    div = (btr & 63) + 1
    seg1, seg2, sjw = ((btr >> 8) & 15) + 1, ((btr >> 12) & 7) + 1, ((btr >> 6) & 3) + 1
    assert (div, seg1, seg2, sjw) == (25, 6, 3, 2)
    total = 1 + seg1 + seg2
    assert (1 + seg1) * 100 == 70 * total
    # Independent serial baud constant and timer reload corroborate the clock assumption.
    exact(d, 0x3B152, 'e6f4 c2eb e0b5 d4ac 0200 d4bc 0400 da04 da48 2841 f6f4 b4fe')
    asc_base = (d[0x3B157] >> 4) * 65536 + word(0x3B154)
    clock = khz * 1000
    assert asc_base * 32 == clock
    exact(d, 0x3B440, 'e622 95e7 e6a2 0000 e6b2 4f00 6fa2')
    exact(d, 0x3BF96, 'f2fc 44fe 06fc 95e7 f6fc 44fe da02 2efc')
    exact(d, 0x2BC2E, 'e02c 04fc 0cd0 148e 0ed0')
    exact(d, 0x2BCAC, 'f3f2 99a7 2d02 da02 ccf2')
    exact(d, 0x2B358, 'd4d8 0800 d4e8 0a00 fefe f0f6 f017 00fd 101e')
    tick = (65536 - word(0x3BF9C)) * 8 / clock
    delay = unpack_from('<I', d, 0x4AE06)[0]
    assert delay == 49 and isclose(tick * ((delay + 1) // 2), 0.050008)
    rate = clock // (2 * div * total)
    assert rate == 50000
    print(f'BTR 0x{btr:04X}, sample point 70%. At 25 MHz and /2: {rate} bit/s, '
          f'{1e6/rate:g} us/bit. Nominal 0x0DD schedule about 50 ms.')


def records(d, old):
    # Both initialization loops feed the same message-object setup function.
    exact(d, 0x2B114, 'da03 48ab')
    exact(d, 0x2B162, 'da03 48ab')
    exact(d, 0x36BAA, 'd4ec 0200 d48c 0400 f01e 5c5e 5c58 7cb1 7081')
    exact(d, 0x36C10, '5c3c 5c4d 00dc a92f c02c 5c2c 00dc c0cc 06fc 06ef b8dc')
    # Objects in CAN controller order. Map each field to the byte it occupies.
    for slot, pos, ident, size, callback, fields in [
        (2, 0x4ADFE, 0xDD, 7, 0x2B59C, [(0,0xDB8E,1),(1,0xDB8F,1),(2,0xDB65,1),
                                          (3,0xDB66,1),(4,0xDB68,2),(6,0xDB6A,1)]),
        (8, 0x4AF56, 0xE5, 4, 0x2B734, [(0,0xDB7C,2),(2,0xDB94,1),(3,0xDB7F,1)]),
        (9, 0x4AF8E, 0xF0, 8, 0x2B74A, [(4,0xDB96,1),(5,0xDB82,1)]),
    ]:
        tx = int(slot <= 5)
        obj = unpack_from('<BBIBBBB', d, 0x4B116 + 10*(slot-1))
        assert obj == (slot, slot, ident, tx, 0, size, 0)
        assert unpack_from('<HH', d, pos) == (ident, size)
        fn = pos + 14 + 2 * tx
        assert unpack_from('<I', d, fn)[0] - 0x4000 == callback
        offset, actual = 0, []
        for i in range(9):
            addr, width = unpack_from('<HH', d, fn + 4*(i+1))
            if addr:
                actual.append((offset, addr, width))
                offset += width
        assert offset == size and all(f in actual for f in fields)
        # 3804 uses 80-byte rows with eight transmit positions instead of five.
        old_pos = 0x3C192 + 80*(slot-1) if tx else 0x3C412 + 80*(slot-6)
        assert unpack_from('>HB', old, old_pos) == (ident, size)
    # Callback -> packed field(s) -> diagnostics. None of these checks sends a frame.
    exact(d, 0x2B5C0, 'f3f4 eddb 2d02 e112 0d01 e102 f7f2 62db')
    exact(d, 0x2B612, 'c2f3 62db 5c23 7146 c2f3 63db 5c13 7146 73f4 64db f7f4 8fdb')
    exact(d, 0x2B62A, 'f3f6 eddb 4964 3d03 f78e 65db 0d04 f3f2 a4db f7f2 65db')
    exact(d, 0x2B64C, 'f3f2 a2d3 4926 2d06 f2fc 6adc 7c5c f02c f7f4 6adb db00')
    exact(d, 0x1E5FC, 'f2fd a4db da02 8236')
    exact(d, 0x1E678, 'f2fd 6adc da02 4a36')
    exact(d, 0x2B734, 'f3f2 94db 8af1 0170 0d02 e112 0d01 e102 f7f2 7edb')
    exact(d, 0x30E78, 'c2f8 7fdb c2fc 26dd 208c f3f2 7fdb 43f2 26dd 9d02 06f8 0001')
    exact(d, 0x30ED4, 'f3fc 7edb 2d10')
    exact(old, 0x4064, '4bf9 00040022')
    exact(old, 0x3C1F8, '00011eba')
    exact(old, 0x11F5A, '0c02 0004 6606 422d 5106 6006 1b6d 5145 5106')
    exact(old, 0x11F7A, '0c2d 0006 497c 670a 3e2d 521a ea4f 1b47 510a')
    assert unpack_from('>IH', old, 0x3C208) == (0x40022 + 0x5106, 1)
    assert unpack_from('>IH', old, 0x3C21A) == (0x40022 + 0x510A, 1)
    print('Coolant, speed and level records checked in the 1812 and 3804 references.')


def check_dbc(full):
    text = DBC.read_text(encoding='ascii')
    assert re.findall(r'^BO_ (\d+) \w+: (\d+) (\w+)$', text, re.M) == [
        ('199','7','Engine1812'), ('221','7','Engine1812'), ('229','4','UnknownSource'),
        ('240','8','UnknownSource'), ('1793','2','Engine1812')]
    assert len(re.findall(r'^ SG_ ', text, re.M)) == 19
    if not full:
        print('DBC inventory passed. Add --cantools for the independent decoding tests.')
        return
    import cantools
    db = cantools.database.load_file(DBC, strict=True)
    assert all(not m.is_extended_frame and not m.is_fd for m in db.messages)
    assert all(m.cycle_time is None for m in db.messages)
    assert not db.get_message_by_frame_id(0xC7).signals
    assert db.decode_message(0x701, bytes.fromhex('00 56')) == dict(
        NodeByte0Raw=0, NodeStateLow=2, NodeFlag2=1, NodeFlag3=0, AnyListState2=1, CANStateRaw=1)
    for raw in range(256):
        # Exercise every byte value, with nonzero neighbours and alternating status bits.
        data = bytes([raw,raw,raw,9,raw,255-raw,255-raw])
        assert db.decode_message(0xDD, data) == dict(
            InputDD78Zero=raw >> 7, EngineFlag0=raw & 1, EngineFlag1=(raw >> 1) & 1,
            CoolantStateNonzero=(raw >> 2) & 1, EngineStateRaw=(raw >> 3) & 3,
            CoolantCandidate=raw-40, PulseIndexRaw=raw*256+255-raw,
            EngineSpeedFloor=(255-raw)*32)
        assert db.decode_message(0x701, bytes([255-raw, raw])) == dict(
            NodeByte0Raw=255-raw, NodeStateLow=raw & 3, NodeFlag2=(raw >> 2) & 1,
            NodeFlag3=(raw >> 3) & 1, AnyListState2=(raw >> 4) & 1, CANStateRaw=raw >> 6)
        data = bytes([90,35,192,1,raw,255-raw,25,173])
        assert db.decode_message(0xF0, data) == dict(LevelStatusBit=raw & 1, LevelRaw=255-raw)
    for raw in range(65536):
        data = raw.to_bytes(2, 'big') + raw.to_bytes(2, 'little')
        speed = db.decode_message(0xE5, data)
        assert isclose(speed['RoadSpeed'], raw / 10)
        assert speed['SpeedStatusBit'] == (raw >> 7) & 1
        assert speed['MovementCounterRaw'] == raw >> 8
    print(f'cantools {cantools.__version__}: 66,304 synthetic payloads and recorded 00 56 decoded offline.')


def main():
    if not __debug__:
        raise SystemExit('Run without -O so validation is enabled.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cantools', action='store_true', help='also test using the cantools package')
    args = parser.parse_args()
    d = (IMAGES / 'IAW59F_M3_HW303_1812-0MZ_71736339.bin').read_bytes()
    old = (ROOT / 'firmware/Earlier_uploads/IAW59F_M3_HW023_3804-ML4_46820323.bin').read_bytes()
    assert sha256(d).hexdigest() == SHA and sha256(old).hexdigest() == OLD_SHA
    timing(d)
    records(d, old)
    check_dbc(args.cantools)


if __name__ == '__main__':
    main()
