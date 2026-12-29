"""Audit the 1812 base mixture hypothesis using the 59F fuel control branches.

All addresses are file offsets unless explicitly identified as RAM.
Only --plot needs matplotlib. No ECU access or writes to tuning files.
"""
import argparse
import csv
import io
import struct

from fuel_path import sample
from make import HERE, buf, data
from replay import coordinate, replay, w

DEST = HERE.parent / '59F_1812_fuel_divisor.csv'
PLOT = HERE.parent / '59F_1812_fuel_divisor.png'
RPM, LOAD = data['rpm'], data['load']
FUEL = 0x46BA0
CURVE = struct.unpack_from('<24H', buf, 0x47038)
LOW = struct.unpack_from('<24H', buf, 0x4969E)
HIGH = struct.unpack_from('<24H', buf, 0x4966E)


def trace():
    """Guard the supporting manual trace against a changed image."""
    for offset, pattern in {
        0x3D8EE: 'f2fcc8df f6fc86e0 f2fd6adc f6fd8ae0 f2fefadf f6fe7ce0',
        0x3D91C: 'da049e19 da04c81c da04c22f f6f474e1 da04061e',
        0x3DD04: 'f2f8c4df e6fca06b f0d8 f2fe86e0 e6ff1800 da032097',
        0x3DE50: 'f2f874e1 f078 f2fdfc75 d110 1b7d',
        0x3DE88: 'f2fcc6db e00d e6fe127a e00f da03649a',
        0x3F086: 'f2f8b6e0 ea00a831',
        0x3F14E: 'f2f80076 7f03 0d29',
        0x1E706: 'f2fcd0db e6fdff00 f2fed6db 22fed4db da030498',
        0x26BB0: 'f2fdcadb f2f8fadf f2f66adc f2f99adb',
        0x26E06: '42f97a61 ed21',
        0x26E4E: 'f3fc61d9 49c2 3d06 da03fea1 f6f440d9 f6f542d9 e14c f7fc61d9',
        0x3E86E: 'e6fce803 f6fc8ce0 e6fd1027 f6fd72e1 f6fc7ae1 f6fc74e1',
        0x3DDD4: 'f2f98a70 46f9e803 2d05 f0c8 f0d9 da037894 f084',
        0x35478: 'e6f4e803 d120 1bcd 7b44',
        0x3DDFC: 'f6f8b6e0',
        0x3F1B0: '46f8d007 fd03 e6f8d007 0d03 4880 3d01 e018 f048',
        0x3DEFC: 'f2f868d9 46f8409c 2d09 f0c6 e6fd409c f0e8 da030498',
        # The selected value (RAM E174) feeds the rear oxygen reference curve.
        0x28178: 'e6fc2a62 f2fd74e1 e07e da033295 f084 e6fc2a62 f0d8 '
                 'da036e95 f084 f2fc2ee6 f0d8 da033094 f6f4bed9',
        # The adaptive branch forms the absolute difference from RAM D96E.
        0x26F30: 'e6ffe803 f6ff6ed9',
        0x149C6: 'f2f66ed9 e007 f2f874e1 e009 2068 3079 f0c6 f0d7 28c0 '
                 '38d0 dd06 f086 f097 8180 1890 8190 0d02 f086 f097 f2f6b240',
        # Diagnostic pointer setup, fuel system status and short term trim.
        0x3D560: 'e6fca8aa da03f0a5',
        0x365F0: 'f6fc74de db00',
        0x17A1A: 'f2f874de d4982e00 a949 f092 d4780400 a9e7',
        0x17AAC: 'f7fc4ed1',
        0x1E5B6: 'f3fc4ed1',
        0x1E60A: 'f2f874de d4980a00 a8d9 f2fee25d f2ffe45d da02ce35',
        0x1E758: 'f2f874de d4980a00 a8d9 f2fee25d f2ffe45d da02ce35',
    }.items():
        assert buf.startswith(bytes.fromhex(pattern), offset), hex(offset)
    assert (w(0x4708A), w(0x475FC), w(0x440B2)) == (1000, 146, 20)
    assert (w(0x4AAAC), w(0x4AAB2)) == (0xD961, 0xD968)
    assert [w(0x7DC + 2*i) + 0x1C000 for i in (3, 6, 0x14)] == [0x1E5B6, 0x1E608, 0x1E736]
    assert buf[0x4708E] == 1 and w(0x476CE) == 1000 and w(0x4768A) == 1000
    assert (w(0x46DE0), w(0x4617A), w(0x47600)) == (120, 990, 1300)
    assert struct.unpack_from('<16H', buf, 0x47068) == (1000,)*16
    assert struct.unpack_from('<288H', buf, FUEL) == data['fuel']
    axis = struct.unpack_from('<8H', buf, 0x4621A)
    assert axis == (980, 988, 994, 998, 1000, 1001, 1003, 1008)
    assert struct.unpack_from('<8h', buf, 0x4622A) == (170,)*8
    for i, d in enumerate(axis):
        assert replay(0x35532, 0x622A, d, 7) == 256*i


def variants():
    """Compare the same coordinates, including the actual row and column axes."""
    root = HERE.parents[1] / 'firmware' / '59F' / '304KiB'
    for name in ('M2', 'M3', 'M5', 'M7'):
        path, = root.glob(f'*_{name}_HW303_1812-*.bin')
        image = path.read_bytes()
        assert struct.unpack_from('<12H', image, 0x4A5FA) == LOAD
        assert struct.unpack_from('<24H', image, 0x4A622) == RPM
        grid = struct.unpack_from('<288H', image, FUEL)
        diff = sum(a != b for a, b in zip(data['fuel'], grid))
        expected = (0, 230, 810) if name in ('M2', 'M3') else (63, 224, 920)
        assert (diff, grid.count(1000), min(grid)) == expected and max(grid) == 1000
        assert struct.unpack_from('<24H', image, 0x47038) == CURVE
        matches = sum(c == grid[12*i+11] for i, c in enumerate(CURVE))
        assert matches == (21 if name in ('M2', 'M3') else 1)
        print(f'{name}   {diff} cells differ from M3, {matches} rows match the ceiling curve')


def grids():
    # Compare the executed blocks to an independent equation at all breakpoints.
    native = []
    for i, (n, low, high, limit) in enumerate(zip(RPM, LOW, HIGH, CURVE, strict=True)):
        row = data['fuel'][i*12:i*12+12]
        assert row[:6] == (1000,)*6
        assert min(row) == row[-1] and (row[-1] == limit) == (n >= 1100)
        native.append(row)
        for t in (low-1, low, low+1, (low+high)//2, high, high+1):
            blend = min(1000, max(0, (t-low)*1000//(high-low)))
            cap = 1000 - blend + limit*blend//1000
            for load, d in zip(LOAD, row, strict=True):
                mem, path = sample(n, load, t)
                assert mem[0xDB9A] == blend and mem[0xE0B0] == cap
                assert {0x3DD16, 0x3DD94, 0x3F086} <= path
                assert mem[0xE174] == min(d, cap), (n, load, t)
    for feedback, address in [(2, 0x3DCDE), (8, 0x3DCF4)]:
        for update in (0, 1):
            mem, path = sample(5600, 5000, 375, feedback=feedback, update=update, cached=940)
            assert address in path and {0x3DD16, 0x3DD98}.isdisjoint(path)
            assert mem[0xE174] == 1000 and mem[0xE08C] == 940
    mem, path = sample(5600, 5000, 375, update=0, cached=940)
    assert 0x3DD16 not in path and 0x3DD98 in path and mem[0xE174] == 940
    for throttle, kwargs, expected in (
        (220, {}, 970), (297, {}, 940), (375, {}, 880), (375, {'feedback': 4}, 880),
        (375, {'operating': 0x80}, 880), (375, {'operating': 0x40}, 970),
        (375, {'inhibit': 1}, 970), (375, {'coolant': 0}, 831),
    ):
        mem, _ = sample(5600, 5000, throttle, **kwargs)
        assert mem[0xE174] == expected
    # Independent first entries into the three speed paths. No injector scheduling.
    assert (w(0x4A2A0), w(0x4A2A2), w(0x47602)) == (6500, 6530, 1050)
    for n, previous, state, before, after in (
        (6499, 0, 0, 817, 817), (6500, 0, 2, 817, 857), (6530, 2, 4, 815, 1300),
    ):
        mem, path = sample(n, 9000, previous_speed=previous)
        assert (mem[0xDC87], mem[0xE0B6], mem[0xE174]) == (state, before, after)
        assert {0: 0x3F086, 2: 0x3F132, 4: 0x3F14E}[state] in path
    # Interpolated point between the last two columns, on the 3,000 RPM row.
    assert coordinate('load', 8424) == 10*256+108
    assert sample(3000, 8424)[0][0xE174] == 963
    return native


def as_csv(native):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator='\n')
    writer.writerow(['RPM', *[f'load {v}' for v in LOAD], '47038 ceiling at full blend',
                     '4969E throttle lower (raw)', '4966E throttle upper (raw)'])
    for n, row, cap, low, high in zip(RPM, native, CURVE, LOW, HIGH, strict=True):
        writer.writerow([n, *row, cap, low, high])
    return stream.getvalue()


def plot(native):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.patches import Rectangle

    ink, muted, accent = '#142e43', '#496679', '#ad440d'
    scale = LinearSegmentedColormap.from_list('mixture', ['#103354', '#116785', '#4bb7b5', '#c4eee5'])
    fig = plt.figure(figsize=(14, 11), facecolor='white')
    def label(x, y, text, size, color=ink, weight='normal'):
        fig.text(x, y, text, fontsize=size, color=color, weight=weight, va='center')
    label(.04, .962, 'FIAT  /  IAW 59F.M3     •     HW303     •     1812-0MZ', 11, muted, 'bold')
    label(.04, .916, 'How throttle can change the base fuel divisor', 23, ink, 'bold')
    label(.04, .87, 'Smaller divisors increase the base fuel term. All values are raw counts. Pale blank cells equal 1,000.', 13)
    label(.089, .817, '0x46BA0    /    Calculated load', 14, ink, 'bold')
    label(.757, .817, 'Throttle blend', 14, ink, 'bold')
    ax = fig.add_axes([.09, .177, .86, .58])
    ax.set(xlim=(0,16), ylim=(24,0))
    ax.set_axis_off()
    ax.text(-.16, -.59, 'RPM', ha='right', color=muted, weight='bold', fontsize=10)
    for j, v in enumerate([*LOAD, '', 'Ceiling', 'Lower', 'Upper']):
        ax.text(j+.5, -.59, str(v), ha='center', color=muted, weight='bold', fontsize=10)
    for i, (n, row) in enumerate(zip(RPM, native)):
        ax.text(-.16, i+.5, str(n), va='center', ha='right', fontsize=10.4,
                color=accent if n == 5600 else muted, weight='bold' if n == 5600 else 'normal')
        for j, value in enumerate([*row, None, CURVE[i], LOW[i], HIGH[i]]):
            if value is None:
                continue
            color = '#eef2f5' if value == 1000 else scale((value-810)/190)
            if j >= 14:
                color = '#f6f2ea'
            ax.add_patch(Rectangle((j, i), 1, 1, facecolor=color, edgecolor='white', linewidth=1.3))
            if value != 1000:
                ax.text(j+.5, i+.5, str(value), ha='center', va='center', fontsize=10.5,
                        weight='bold' if j < 14 else 'normal', color=ink if value >= 918 or j >= 14 else 'white')
    for col, width in [(7, 1), (13, 3)]:
        ax.add_patch(Rectangle((col, RPM.index(5600)), width, 1, fill=False, edgecolor=accent,
                               linewidth=2.2, clip_on=False))
    label(.04, .131, '5,600 RPM   /   5,000 load', 12, accent, 'bold')
    label(.30, .131, 'The map gives 970. With the ceiling active, 297 throttle counts give 940 and 375 give 880.', 11.6)
    label(.04, .087, 'The ceiling comes from 0x47038. The lower and upper throttle thresholds come from 0x4969E and 0x4966E.', 11.6, muted)
    label(.04, .058, 'Example assumes an updated grid and neutral corrections. Two feedback states can skip the grid and supply 1,000.', 11.6, muted)
    label(.04, .029, 'Offline reference only. The 6,600 RPM row exceeds the limiter thresholds. Neither actual lambda nor pulse width is shown.', 11.6, muted)
    fig.savefig(PLOT, dpi=145)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--check', action='store_true', help='Verify the native CSV without writing files')
    group.add_argument('--plot', action='store_true', help='Render the chart using matplotlib')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Verification requires Python assertions')
    trace()
    variants()
    native = grids()
    text = as_csv(native)
    if args.check:
        assert DEST.read_text(encoding='utf-8') == text
    else:
        DEST.write_text(text, encoding='utf-8', newline='')
    if args.plot:
        plot(native)
    print('Verified 288 original cells at six throttle inputs, plus bypass, cache and correction cases.')
