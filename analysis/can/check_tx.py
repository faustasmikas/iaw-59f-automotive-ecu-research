"""Offline checks for the 1812 CAN object inventory and scheduling hypothesis.

Run in the project checkout with Python 3.10+. No adapter, CAN or serial API.
All offsets are file offsets in the archived images, except named RAM variables.
"""
from collections import Counter
import csv
from hashlib import sha256
from itertools import groupby, pairwise
from math import ceil, isclose
from statistics import median
from struct import unpack_from

from check import HERE, ROOT, IMAGES, SHA, OLD_SHA, exact

HASHES = {
    'M2': 'b68598f66f7e3f13799c26a957a2b90a047900f3b78f3d440b608bebb66193e4',
    'M3': SHA,
    'M5': 'ba18e970a0e72a4e44b9563f09a00ccb03200269c34f69840b9a59ed89c0bd21',
    'M7': '735665e3ac97792cc6f05500c3a867775a23f33c27cc388e884a55e6917f46da',
}
HIGH, MASK = 0x80000000, 0x7FFFFFFF
EVENT, ENGINE, STATUS = 0x0C7, 0x0DD, 0x701


def images():
    bins = {p.name.split('_')[1]: p.read_bytes() for p in IMAGES.glob('*HW303_1812*.bin')}
    assert {k: sha256(v).hexdigest() for k, v in bins.items()} == HASHES
    d = bins['M3']
    for version, data in bins.items():
        assert data[:0x43F80] == d[:0x43F80]
        assert data[0x4ADC4:0x4B1AC] == d[0x4ADC4:0x4B1AC]
        assert data[0x4A799] == int(version in ('M2', 'M3'))
    old = (ROOT / 'firmware/Earlier_uploads/IAW59F_M3_HW023_3804-ML4_46820323.bin').read_bytes()
    assert sha256(old).hexdigest() == OLD_SHA
    return d, old


def policy(word):
    timed, event = word & MASK != MASK, bool(word & HIGH)
    return {(False, False): 'inactive', (False, True): 'event',
            (True, False): 'periodic', (True, True): 'event+periodic'}[timed, event]


def inventory(d, old):
    """Check all 15 hardware slots, both application lists and the earlier layout."""
    with (HERE / 'messages.csv').open(newline='', encoding='ascii') as source:
        rows = list(csv.DictReader(source))
    by_slot = {int(row['slot']): row for row in rows}
    assert len(rows) == len(by_slot) == 10
    words = {}
    for slot in range(1, 16):
        obj = 0x4B116 + 10 * (slot-1)
        a, b, ident, tx, ext, dlc, pad = unpack_from('<BBIBBBB', d, obj)
        assert (a, b, tx, ext, pad) == (slot, slot, int(slot <= 5), 0, 0)
        record = 0x4ADC4 + 58*(slot-1) if tx else 0x4AEE6 + 56*(slot-6)
        assert unpack_from('<HH', d, record) == (ident, dlc)
        fn = record + 14 + 2*tx
        callback, = unpack_from('<I', d, fn)
        assert unpack_from('<H', d, fn+40) == (slot-1,)
        if ident == 0xFFFF:
            assert slot in (4, 5, 13, 14, 15) and slot not in by_slot and not callback
            continue
        row = by_slot[slot]
        assert ident <= 0x7FF and dlc <= 8
        assert (row['direction'], row['id_hex'], int(row['dlc'])) == (
            'TX' if tx else 'RX', f'0x{ident:03X}', dlc)
        assert tuple(int(row[x + '_offset'], 16) for x in ('object','record','callback')) == (
            obj, record, callback - 0x4000)
        # Each pair is a RAM pointer and width. A terminating zero pair ends the list.
        pairs = [unpack_from('<HH', d, fn+4+4*i) for i in range(9)]
        fields = pairs[:pairs.index((0, 0))]
        assert all(addr and w in (1, 2, 4) for addr, w in fields)
        assert sum(w for addr, w in fields) == dlc
        assert not any(addr or w for addr, w in pairs[len(fields):])
        legacy = 0x3C192 + 80*(slot-1) if tx else 0x3C412 + 80*(slot-6)
        assert unpack_from('>HB', old, legacy) == (ident, dlc)
        if tx:
            word, deadline, busy = unpack_from('<IHH', d, record + 8)
            assert (deadline, busy) == (0xDAFC + 4*(slot-1), 0xDAEA + slot-1)
            assert unpack_from('>I', old, legacy + 10) == (word,)
            assert int(row['schedule_word'], 16) == word and row['policy'] == policy(word)
            assert row['nominal_ticks'] == ('' if word & MASK == MASK else str(ceil((word & MASK)/2)))
            words[ident] = word
            assert fields == {
                EVENT: [(a, 1) for a in range(0xDB54, 0xDB5B)],
                ENGINE: [(0xDB8E, 1), (0xDB8F, 1), (0xDB65, 1), (0xDB66, 1),
                         (0xDB68, 2), (0xDB6A, 1)],
                STATUS: [(0xDB6B, 1), (0xDB90, 1)],
            }[ident]
        else:
            assert not (row['schedule_word'] or row['policy'] or row['nominal_ticks'])
        assert row['bench_1808'] == ('observed' if ident in (ENGINE, STATUS) else 'unseen')
    assert words == {EVENT: 0xFFFFFFFF, ENGINE: 49, STATUS: 0x800007A1}
    print('15 slots checked. Three TX and seven RX records agree across 1812 and 3804. Five placeholders.')
    return words


def anchors(d, old):
    # Initialization, time source and the actual masked deadline / event test.
    exact(d, 0x2B068, 'e6f8 c4ad e6fc 4edb')
    exact(d, 0x2B082, '0891 1870 d4e8 0800 d4f8 0a00 feff 006e 10df')
    exact(d, 0x2B0A6, '06f8 3a00 b9cc 08c1 a868 46f6 ffff 3de4')
    exact(d, 0x2B0B6, 'f78e 6bdb f78e 6cdb f78e 6edb e11c f7fc 6fdb f78e 70db f7fc 50db')
    exact(d, 0x361FE, 'f2f4 0cd0 f2f5 0ed0 db00')
    exact(d, 0x2BC2E, 'e02c 04fc 0cd0 148e 0ed0')
    exact(d, 0x2BCAC, 'f3f2 99a7 2d02 da02 ccf2')
    exact(d, 0x2B302, 'e6f9 4edb e6f8 c4ad')
    exact(d, 0x2B31E, '20de 301f 8d0a d4d8 0800 d4e8 0a00 fefe 26fd ffff 36fe ff7f 3d09')
    exact(d, 0x2B340, '9afe 41f0 a929 ea20 c6f3 88c0 f0c8 da02 96f1')
    exact(d, 0x2B358, 'd4d8 0800 d4e8 0a00 fefe f0f6 f017 00fd 101e a8cc c41c 0200 b8fc e102 b929')
    exact(d, 0x2B3C6, '06f8 3a00 0891 a8c8 46fc ffff 3d9d')
    exact(d, 0x2E538, 'e114 f7f4 4edb')
    exact(d, 0x2E55C, 'e112 f7f2 4edb')
    exact(d, 0x2B7F0, 'e116 f7f6 50db')
    # Busy status, retry threshold, delay, CAN reinit and status packing.
    exact(d, 0x36D84, '66fc 0030 46fc 0010 3d02 e108 db00 e118 db00')
    exact(d, 0x2B1C0, 'da03 74ad 4980 2d18')
    exact(d, 0x2B1CE, 'a886 a9e8 09e1 b9e8 a886 a9e8 49e5 8d0a e6f8 1000 74f8 3adb e11e f7fe fada')
    exact(d, 0x2B3B4, 'a8dc a8ed d4fd 0200 08e1 18f0 c4fd 0200 b8ed')
    exact(d, 0x2B378, 'da03 fea1 f6f4 42db f6f5 44db e12c f7fc fada')
    exact(d, 0x2B394, 'e6fe 9600 e00f da03 16a2 4980 2d19 da02 4cf0 e11c f7fc 6cdb e12e f7fe 70db')
    exact(d, 0x2B6A4, 'f7fc 6ddb c2f7 6cdb 5c67 c0c1 5c41 71e2 c2f1 6edb 5c31 71e2'
          ' c2f1 6fdb 5c21 71e2 73fe 70db f7fe 90db e122 f7f2 70db')
    # Engine status and accumulated pulse-derived word.
    exact(d, 0x2B59C, 'f3f2 78dd 3d02 e112 0d01 e102 f7f2 5bdb')
    exact(d, 0x2B60C, 'c2f2 61db 5c32 c2f3 62db 5c23 7146 c2f3 63db 5c13 7146 73f4 64db f7f4 8fdb')
    exact(d, 0x2B640, 'f78e 66db da01 66fb f6f4 68db')
    exact(d, 0x1BB6E, 'f2f6 40d3 f2f7 42d3 f68e 40d3 f68e 42d3')
    exact(d, 0x1BBB2, 'f2f4 3c86 e005 f0a8 f0b9 da04 4a48 8850 8840 f0c6 f0d7 e6fe 2333')
    exact(d, 0x4863C, 'ee02')
    exact(d, 0x1B5CA, 'e6f8 70d3 c2f9 3ed3 5c29 0089 a898 d468 0200 04f9 40d3 14f6 42d3')
    # Independent HW023 big-endian comparisons, flag, threshold, delay and packing.
    exact(old, 0x1240A, '222a 000a 0281 7fff ffff 0c81 7fff ffff 660e 222a 000a 0801 001f 672c 4a11 6728')
    exact(old, 0x1230A, '286a 0012 5214 0c14 0005 651a')
    exact(old, 0x1247C, '4878 0096 2f2d 50e0 4eb9 0000 b54c')
    exact(old, 0x12490, '4eba fcd2 1b7c 0001 510c 1b7c 0002 5110')
    exact(old, 0x11FEA, 'e94f 4286 1c2d 510c ed4e 8c07 8c00 8c01 8c2d 5110 1b46 5130')
    exact(old, 0x21FEA, '4281 322d a412 4c01 2002 2f02 4878 3323')
    tick_ms = (65536 - unpack_from('<H', d, 0x3BF9C)[0]) * 8 / 25000
    limit = d[0x2B1DB] & 15
    wait, = unpack_from('<H', d, 0x2B396)
    assert (limit, wait) == (5, 150) and isclose(tick_ms, 2.00032)
    return tick_ms, limit, wait


def schedule(words, limit, wait, ticks, stuck=False, events=()):
    """Translate just the normal scheduler and busy path. No clock wrap or competing gates.

    One tick advances D00C:D00E by two. A ready object is assumed free on the
    next tick unless stuck. The event input here is a local mathematical flag.
    A successful queue is not proof of an ACK.
    """
    def initialize(now):
        due = {key: now+i+(word & MASK) for i,(key,word) in enumerate(words.items())}
        return due, {STATUS}, set(), Counter()

    due, flags, occupied, busy = initialize(0)
    state, start = 'run', None
    for tick in range(1, ticks+1):
        now = tick * 2
        if state == 'start_wait':
            start, state = now, 'wait'
            yield tick, 'start_wait', None
        elif state == 'wait':
            if now - start >= wait:
                due, flags, occupied, busy = initialize(now)
                state = 'run'
                yield tick, 'reinit', None
        else:
            flags.update(k for t, k in events if t == tick)
            for k, word in words.items():
                timed = (word & MASK) != MASK and now >= due[k]
                if not (timed or (word & HIGH and k in flags)):
                    continue
                if k in occupied:
                    due[k] += 1
                    busy[k] += 1
                    yield tick, 'busy', k
                    if busy[k] >= limit:
                        state = 'start_wait'
                else:
                    due[k] = now + (word & MASK)
                    flags.discard(k)
                    busy[k] = 0
                    if stuck:
                        occupied.add(k)
                    yield tick, 'queued', k


def check_model(words, limit, wait, tick_ms):
    ready = list(schedule(words, limit, wait, 2050))
    queued = lambda rows, k: [t for t, action, msg in rows if action == 'queued' and msg == k]
    assert queued(ready, ENGINE) == list(range(25, 2051, 25))
    assert queued(ready, STATUS) == [1, 978, 1955]
    assert not queued(ready, EVENT)
    flagged = list(schedule(words, limit, wait, 1000, events=[(2, EVENT), (5, STATUS)]))
    assert queued(flagged, EVENT) == [2]
    assert queued(flagged, STATUS) == [1, 5, 982]
    stuck = list(schedule(words, limit, wait, 400, True))
    assert stuck[:10] == [(1, 'queued', STATUS), (25, 'queued', ENGINE),
                          *[(t, 'busy', ENGINE) for t in range(50, 55)],
                          (55, 'start_wait', None), (130, 'reinit', None), (131, 'queued', STATUS)]
    assert [t for t, action, k in stuck if action == 'reinit'] == [130,260,390]
    cycle = (stuck[9][0] - stuck[0][0]) * tick_ms
    print(f'Available objects: engine {25*tick_ms:.3f} ms, status {977*tick_ms:.3f} ms without events.')
    print(f'Continuously busy after first queue: CAN reinitialization every {cycle:.4f} ms in the model.')
    return cycle


def compare_logs(cycle):
    """Do not combine USB arrival times with the ESP32 clock or cross the recorded gap."""
    pattern = {ENGINE: '00140000000000', STATUS: '0056'}
    for mode, expected in [('focus', (231, 260055)), ('all', (230, 260056))]:
        with (ROOT / 'bench/can/lab010' / (mode + '.csv')).open(newline='') as f:
            frames = [(int(r['s3_rel_us']), int(r['seq']), int(r['id_hex'], 16), r['kind'], r['data_hex'])
                      for r in csv.DictReader(f) if r['source']=='CAN' and int(r['s3_rel_us']) >= 0]
        assert all(y[1] == x[1]+1 for x, y in pairwise(frames))
        assert all(kind == 'no_ack' and data == pattern[k] for _, _, k, kind, data in frames)
        runs = [(k, [r[0] for r in g]) for k, g in groupby(frames, key=lambda x:x[2])]
        assert runs[0][0] == runs[-1][0] == ENGINE
        starts = [times[0] for k, times in runs if k == STATUS]
        observed = median(b-a for a,b in pairwise(starts))
        assert (len(starts), observed) == expected
        assert abs(observed/1000 - cycle) < 0.020
        for key, bits in [(ENGINE, 100), (STATUS, 54)]:
            # Stuffed SOF through CRC lengths are checked independently by test_scope.py.
            spacing = median(b-a for k,times in runs if k == key for a,b in pairwise(times))
            assert spacing == (bits + 27) * 20
        print(f'{mode}: {len(starts)-1} complete cycles. Median {observed/1000:.3f} ms, '
              f'{observed-cycle*1000:+.1f} us versus model.')


def main():
    if not __debug__:
        raise SystemExit('Run without -O so validation is enabled.')
    d, old = images()
    words = inventory(d, old)
    tick_ms, limit, wait = anchors(d, old)
    compare_logs(check_model(words, limit, wait, tick_ms))


if __name__ == '__main__':
    main()
