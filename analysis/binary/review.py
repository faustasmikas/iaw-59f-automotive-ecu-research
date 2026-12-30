"""Revisit the original 84 gaps in the exact M3 1812 file.

The original inventory is reconstructed first. New observations may split a
gap but must never overlap a pre-existing claim. One checked exception moves
four referenced bytes out of the old length-based zero-fill estimate.
"""
from collections import Counter, defaultdict
from hashlib import sha256

ORIGINAL = 'a8059a42cea6bac96d7586eddf4c00bd4bc72bd0ab7bbeca9c1d96179764cc38'


def word(d, i, size=2):
    return int.from_bytes(d[i:i + size], 'little')


def bounded_jumps(d, ops):
    """Require the bounds check, index scaling, page, fetch and jump to agree.

    All positions are file offsets. JMPI takes the high segment from the
    instruction's CPU address. The file starts at CPU address 0x004000.
    """
    addresses = list(ops)
    for j, p in enumerate(addresses):
        if d[p] != 0x9C:
            continue
        reg = d[p + 1]
        assert reg < 16
        assert addresses[j-5:j] == [p-16, p-14, p-10, p-6, p-4]
        assert d[p-16:p-14] == bytes((0x5C, 0x10 | reg))  # shift word index left by one
        assert d[p-14:p-8] == bytes.fromhex('e6000100 06') + bytes([0xF0 | reg])
        assert d[p-6:p] == bytes((0xA8, reg * 17)) + bytes.fromhex('e6000100')
        base = word(d, p-8)
        i = j - 6
        if d[addresses[i]] == 0xC0:  # byte-to-word extension before scaling
            assert d[addresses[i] + 1] & 15 == reg
            source = d[addresses[i]+1] >> 4
            i -= 1
        else:
            source = reg
        guard, cond = addresses[i-1:i+1]
        assert d[cond] == 0xED or d[cond:cond+2] == b'\xEA\xE0'  # unsigned greater than
        if d[guard] == 0x47:
            assert d[guard+1] == 0xF0 | source
            bound = word(d, guard+2)
        else:
            assert d[guard] in (0x48, 0x49) and d[guard+1] >> 4 == source
            bound = d[guard+1] & 15
            assert bound <= 7
        segment = ((p + 0x4000) & 0xFF0000) - 0x4000
        destinations = [segment + word(d, base + 2*k) for k in range(bound+1)]
        assert all(t in ops for t in destinations)
        yield base, guard, p, destinations


def revisit(d, variants, ops, ranges, marker, observations):
    original = [(r['a'], r['b']) for r in ranges if r['k'] == 'unknown']
    raw = b''.join(x.to_bytes(4, 'little') for pair in original for x in pair)
    assert sha256(raw).hexdigest() == ORIGINAL and len(original) == 84
    assert sum(b-a for a, b in original) == 3462
    assignments = []

    def claim(a, b, k, title, note, sites=(), links=(), **extra):
        assert a < b and all(x in ops for x in sites) and all(0 <= x < len(d) for x in links)
        assignments.append(dict(a=a, b=b, k=k, title=title, note=note,
                                sites=list(sites), links=list(links), **extra))
        for pc in sites:
            marker(pc, title, a)

    def check(i, pattern):
        value = bytes.fromhex(pattern)
        assert d[i:i+len(value)] == value, f'Instruction or record changed at {i:05X}'

    def w(i):
        return word(d, i)

    # One table already had its first 33 entries recorded in the old inventory.
    # The unsigned upper bound includes 0x21. Its entry reads the PID 21 selector.
    jumps = list(bounded_jumps(d, ops))
    assert len(jumps) == 31 and sum(len(row[3]) for row in jumps) == 284
    for base, guard, jmp, targets in jumps:
        if base == 0x7DC:
            assert len(targets) == 34 and targets[-1] == 0x1E7EE
            check(0x1E7EE, 'f3fc6986')
            claim(0x81E, 0x820, 'dispatch', 'OBD PID 21 dispatch',
                  'Last entry of the Mode 01 table at 007DC. The handler reads the distance-source selector at 48669.',
                  [guard, jmp], [targets[-1], 0x48669, base], targets=targets[-1:], firstIndex=33)
        else:
            claim(base, base+2*len(targets), 'dispatch', f'Jump table at {base:05X}',
                  f'{len(targets)} little-endian offsets, including repeated destinations. The selected word supplies the near jump target. Selector meaning unresolved.',
                  [guard, jmp], targets=targets)

    # Measurement group descriptors in page 1 join to contiguous ID lists in
    # the calibration bank. The member lookup is conditional on a separate mask.
    check(0x1C782, 'e6ff3a07 e6f20100')
    check(0x1C7B2, 'e6f97e05 e6f70100')
    check(0x1C7DA, 'da023a06')
    check(0x1C658, 'f44d9686 c04d e01f 4cfe 60df')
    members = {d[p]: p for p in range(0x57E, 0x734, 6)}
    assert len(members) == 73
    assert len(observations) == 75
    check(0x1C712,'e6f97e05 e6f70100')
    check(0x1C802,'dc67 d4490200 d4590400 cc00 da03ecff')
    check(0x1C828,'0896 dc47 a989 47f8ff00')
    check(0x1D10C,'c2febc86')
    for r in ranges:
        p = r['a']
        if 0x57E <= p < 0x734:
            assert r['k'] == 'pattern' and d[p+1] == 0 and p == members[d[p]]
            r['title'] = f'Local diagnostic ID {d[p]:02X}'
            r['note'] = ('Six-byte ID and handler record. The single and grouped measurement paths search the same list. '
                         'The first link points to the handler. Signal meaning requires separate evidence.')
            r['links'].extend([0x1C712,0x1C7B2,0x48696+d[p]//8])
        elif p == 0x486BC:
            r['title'] = 'High diagnostic ID selection'
            r['note'] = 'The high-ID path uses a separate byte after subtracting 78 hex from the ID. The low-ID table starts at 486B6.'
            r['links'].append(0x486B6)

    def enabled(n, image=d):
        return bool(image[0x48696 + n//8] & (1 << (n % 8)))

    assert all(enabled(n) == bool(size) for n, size in observations.items())
    end = 0x4AB58
    for g in range(8):
        a = 0x73A + 4*g
        number, count = d[a:a+2]
        start = 0x40000 + w(a+2)
        assert number == 0xA0 + g and start == end and count > 0
        end = start + count
        ids = d[start:end]
        assert set(ids) <= members.keys() & observations.keys() and enabled(number)
        enabled_ids = [i for i in ids if enabled(i)]
        widths = [observations[i] for i in enabled_ids]
        total = sum(widths)
        assert (observations.get(number) == total) if number == 0xA6 else number not in observations
        title = f'Diagnostic group {number:02X}'
        claim(a, a+4, 'diagnostic', title + ' descriptor',
              f'Group ID, member count {count} and a little-endian pointer to the list at {start:05X}.',
              [0x1C782], [start, 0x48696 + number//8])
        note = (f'{count} member IDs. The 1812 M3 mask admits {len(enabled_ids)}. '
                f'Their individually observed 1808 widths total {total} bytes. ')
        note += ('A6 also returned 11 bytes on the 1808 bench. Signal meanings remain open.'
                 if number == 0xA6 else 'Group response length is a prediction only.')
        claim(start, end, 'diagnostic', title + ' members', note, [0x1C7DA],
              [a, 0x48696], members=[[i, observations[i], members[i]] for i in ids])
    assert end == 0x4AB99
    check(0x75A, 'ff000000')
    check(0x1C866,'08f4 dc42 a9ef 47feff00 ea308e07')
    claim(0x75A, 0x75B, 'diagnostic', 'Group list terminator',
          'The loop advances four bytes at a time and stops on ID FF.', [0x1C866,0x1C86C], [0x73A])
    claim(0x75B, 0x75E, 'shaped', 'Possible remainder of the terminator',
          'Three zeros after FF complete a four-byte descriptor. No use of the other fields established.', links=[0x75A])

    # Diagnostic inclusion. Reserve only the bytes for which the index exists.
    # Other bytes between the bases do not automatically belong to a mask.
    claim(0x48696, 0x486B6, 'mask', 'Local measurement availability',
          'One bit per local ID, least significant bit first. All 75 tested IDs agree with the 1808 bench outcomes. Bit values for untested IDs have no physical validation.',
          [0x1C658, 0x1C6D6], [0x73A, 0x4AB8B], localMask=True)
    check(0x1D0E2, 'f42db686 c02d e01f 4cfc 60df')
    check(0x1D192, 'e6f89aab f0d9 5c2d 00d9 5c1d 008d')
    check(0x1D0C2, '47fc7800')
    assert [d[i] for i in range(0x4AB9A, 0x4AC6C, 10)][-4:] == [0x14,0x7D,0x7E,0x7F]
    claim(0x486B6, 0x486B9, 'mask', 'Diagnostic record inclusion bits',
          'The small IDs in the 21-record lookup reach these three bytes. A separate path handles the high IDs. No engine-control meaning established.',
          [0x1D0E2, 0x1D160], [0x4AB9A])
    check(0x1FE5A, 'f44dbe86 c04d e01f 4cfe 60df')
    check(0x1FE90, 'f44dc686 c04d e01f 4cfe 60df')
    check(0x2003E, 'da023c3e')
    check(0x20050, 'd479feac')
    check(0x20112, 'da02723e')
    claim(0x486BE, 0x486C4, 'mask', 'Diagnostic code list selection',
          'A bit test accompanies the 42-entry code lookup at 4ACFE. Six bytes cover 42 indices. No assignment to the six spare bits.',
          [0x1FE5A, 0x2003E, 0x20050], [0x4ACFE])
    claim(0x486C6, 0x486C7, 'mask', 'Additional code list selection',
          'A second test indexes this byte for eight additional positions. Individual effects unverified.',
          [0x1FE90, 0x20098, 0x200D4, 0x20112], [0x75E])
    check(0x2E4CE, '68d3 f4cd3a95')
    claim(0x4953A, 0x4953E, 'indexed', 'Four-byte indexed constants',
          'The index is masked with 3 before a byte lookup. The result is XORed into a working byte. Purpose unresolved.', [0x2E4D0])
    check(0x1506A, 'd4986a40')
    for image in variants.values():
        assert Counter(image[0x4402A:0x4406A]) == {1:59, 2:5}
        assert [word(image, i) for i in range(0x4406A,0x440B2,2)] == ([40000]*5 + [0])*5 + [40000]*6
    for row in (0, 3, 4, 5):
        a = 0x4406A + 12*row
        claim(a, a+12, 'shaped', f'Learning weight layout · row {row}',
              'Fits the six-word stride used at 1506A. All four class grids select only rows 1 and 2. This row has no demonstrated selection and stays outside the XDF.',
              [0x1506A], [0x4402A, 0x44076])

    # Two descriptor arrays share a separate 10-byte index. The stride changes
    # after slot 5. Runtime walks stop at FFFF, so the reserved rows need a
    # separate check against the index rather than a loop reachability claim.
    for pc, expected in {
        0x2B068:'e6f8c4ad', 0x2B306:'e6f8c4ad', 0x2B0A6:'06f83a00',
        0x2B3C6:'06f83a00', 0x2B42C:'e6f8e6ae', 0x2B4E0:'06f83800',
        0x2B4F8:'06f83800', 0x2B0DC:'f4e816b1', 0x2B12A:'f4e816b1',
        0x2B168:'47fc0f00', 0x2B206:'a896 d4760200', 0x2B224:'a897 d4c70200',
        0x1BB96:'f2f406ae f2f508ae',
    }.items():
        check(pc, expected)
    # Receive objects use a one-based slot number. The copy loop reads RAM
    # destination and byte width pairs, reversing 2- and 4-byte values.
    check(0x36724,'da032eac')
    check(0x3672E,'d4800400 d4900600 c4800c00 c4900e00')
    check(0x3673E,'e048 0080 0884 9868 a878 c4601000 c4701200 e0c8 0080 a8c0')
    check(0x36756,'f42c0100 c02d f0ed 5c3e 20ed 5c3e e6f796ad 007e f067 06f61200')
    check(0x36772,'a896 d4c60200 48c1 2d1d 48c2 2d03 48c4 2d09')
    check(0x36786,'f4280100 b929 a928 e4290100 0882')
    check(0x367B6,'9928 b929 0864 a896 3dd9')
    check(0x367D8,'06f80e00 a898 d4680200')
    check(0x367EA,'da03ecff')
    check(0x36D18,'992f f0e8 0881 b92e 08d1')
    check(0x36D3C,'a8dc e4cd0100')
    # Data prepared by the ECU for message object 2. See analysis/can/check.py
    # for the cross-check against the two OBD signals, timer and HW023.
    check(0x2B114,'da03 48ab')
    check(0x2B214,'da03 ecff')
    check(0x2B2B0,'da03 e4aa')
    check(0x2B62A,'f3f6 eddb 4964 3d03 f78e 65db 0d04 f3f2 a4db f7f2 65db')
    check(0x2B64C,'f3f2 a2d3 4926 2d06 f2fc 6adc 7c5c f02c f7f4 6adb db00')
    check(0x2B734,'f3f2 94db 8af1 0170 0d02 e112 0d01 e102 f7f2 7edb')
    check(0x30E78,'c2f8 7fdb c2fc 26dd 208c f3f2 7fdb 43f2 26dd 9d02 06f8 0001')
    # Two independent links between the input records and engine data paths.
    check(0x30C6C,'f3f299a7 ea304a4e')
    check(0x30E4A,'f2f87cdb c4800200 e0a9 f6f80efe d110 5b99 cc00 f60770dc')
    check(0x30E66,'42f80ca3')
    check(0x1E69A,'f2fd70dc da028236')
    check(0x33AA6,'f3f29ca7 ea20e87b f3f499a7 ea30a47b')
    check(0x33BA4,'f3fc7fdd 3d26')
    check(0x33BAA,'c2f882db f0c8 5c2c 00c8 5c1c f6fc80dd')
    check(0x33BBA,'f2f8b2a3 02f8aea3 42f880dd 9d04 e112 f7f27edd 0d09')
    check(0x33BD0,'f2f8b2a3 22f8aea3 42f880dd 8d02 f78e7edd')
    check(0x2B75E,'f3f496db 6941 f7f481db')
    check(0x339E6,'f3f299a7 2d30 f3f49ca7 2d2d f3f681db')
    assert (w(0x4A3B2), w(0x4A3AE), d[0x4A799], d[0x4A79C]) == (180,20,1,1)
    for model,image in variants.items():
        assert image[0x4ADC4:0x4B1AC] == d[0x4ADC4:0x4B1AC]
        assert image[0x4AB58:0x4AB99] == d[0x4AB58:0x4AB99]
        assert image[0x4A799] == (1 if model in ('M2','M3') else 0)
        assert image[0x4A79C] == 1
        assert (word(image,0x4A3B2),word(image,0x4A3AE)) == ((180,20) if image[0x4A799] else (200,50))
        assert {n for n in range(0xA0,0xA8) if not enabled(n,image)} == ({0xA5,0xA7} if model=='M2' else set())
    assert 0x4ADC4 + 5*58 == 0x4AEE6 and 0x4AEE6 + 10*56 == 0x4B116
    assert 0x4B116 + 15*10 == 0x4B1AC
    for i in range(15):
        first = i < 5
        start, step, refs = ((0x4ADC4 + i*58, 58, [0x2B068, 0x2B0A6, 0x2B206])
                             if first else (0x4AEE6 + (i-5)*56, 56, [0x2B42C, 0x2B4E0]))
        index = 0x4B116 + 10*i
        tag, width = w(start), w(start+2)
        assert d[index:index+2] == bytes([i+1, i+1]) and w(start+step-2) == i
        assert w(index+2) == tag and w(index+6) == first and w(index+8) == width <= 8
        extra = start + step - 42
        assert w(extra-4) == 0xDAFC + 4*i and w(extra-2) == 0xDAEA + i
        slots = [(w(q),w(q+2)) for q in range(extra+4,start+step-2,4)]
        assert len(slots) == 9
        assert all((addr==0 and size==0) or (0xDB00 <= addr < 0xDC00 and size in (1,2))
                   for addr,size in slots)
        if tag != 0xFFFF:
            assert word(d,extra,4)-0x4000 in ops and sum(s for _,s in slots) == width
            desc = 'Field lengths add up to the listed byte count. The signal meanings are unresolved.'
        else:
            assert word(d,extra,4) == 0 and not any(s for _,s in slots)
            desc = 'FFFF entry with an empty field list. The runtime loop stops at the first FFFF.'
        name = f'Message slot {i+1} · ID {tag:04X}'
        detail = f'{step}-byte record, declared length {width}. {desc}'
        links = [index]
        if not first:
            assert 0x4AD96 + 56*(i+1) == start and extra+4 == start+18
            refs += [0x36764,0x36772]
        if tag == 0xDD:
            assert i == 1 and width == 7 and word(d,extra,4)-0x4000 == 0x2B59C
            assert slots[:6] == [(0xDB8E,1),(0xDB8F,1),(0xDB65,1),(0xDB66,1),(0xDB68,2),(0xDB6A,1)]
            name += ' · ECU coolant and RPM'
            detail = ('ECU output, 7 bytes. Third byte is coolant + 40, forced to zero in DBED state 4. '
                      'Second byte bit 2 signals DBED nonzero. Last byte is the low byte of RPM shifted '
                      'right 5 (32 RPM steps). State D3A2 = 6 skips the RPM update. '
                      'Timing estimate about 50 ms. No physical capture.')
            refs += [0x2B214,0x2B224,0x2B2B0,0x2B59C,0x2B5C0,0x2B612,0x2B62A,
                     0x2B638,0x2B64C,0x2B654,0x2B658,0x2B65C,0x1E5FC,0x1E678]
            links += [0x7E6,0x7F4]
        elif tag == 0xE5:
            assert i == 7 and slots[:3] == [(0xDB7C,2),(0xDB94,1),(0xDB7F,1)]
            name += ' · road speed'
            detail = ('The first two received bytes form a big-endian word at RAM DB7C. '
                      'The M3 path divides it by 10 and stores the quotient at DC70 for OBD PID 0D. '
                      'Third byte bit 7 feeds the status path. Fourth byte changes are counted modulo 256. '
                      'M5 and M7 select another path at 4A799. No physical bus capture.')
            refs += [0x36D18,0x36D3E,0x36786,0x30C6C,0x30E4A,0x30E5E,0x30E66,0x1E69A]
            refs += [0x2B734,0x2B744,0x30E78,0x30E8C,0x30ED4]
            links += [0x4A799,0x4A30C,0x7F6]
        elif tag == 0xF0:
            assert i == 8 and slots[4:6] == [(0xDB96,1),(0xDB82,1)] and sum(x[1] for x in slots[:5]) == 5
            assert word(d,extra,4)-0x4000 == 0x2B74A
            name += ' · fuel level'
            detail = ('The sixth byte goes to DB82. With DD7F clear, the selected M3 path multiplies it by 10 '
                      'and compares the result with 180 ± 20. The fifth byte supplies a status bit. '
                      'No tank percentage or physical bus capture is available.')
            refs += [0x367B6,0x2B75E,0x339F2,0x33AA6,0x33BA4,0x33BAA,0x33BBA,0x33BD0]
            links += [0x4A799,0x4A79C,0x4A3AE,0x4A3B2]
        # Two already-known direct operands split slot 2. Preserve their bytes.
        if i == 1:
            assert start + 8 == 0x4AE06
            assert word(d,0x4AE06,4) == 49
            claim(start, start+8, 'message', name + ' · header', detail,
                  [0x2B068,0x2B306,0x2B324,0x2B34E,0x2B358,0x2BCB2], [index, 0x4AE06, 0x4AE0A])
            claim(start+12, start+step, 'message', name + ' · fields', detail, refs, links+[start])
            for r in ranges:
                if r['a'] in (0x4AE06, 0x4AE08):
                    assert r['k'] == 'read' and r['b'] - r['a'] == 2
                    r['note'] = ('Also read directly at 1BB96–1BB9A. This pair of words is the 32-bit '
                                 'scheduling interval for CAN ID 00DD. A delay of 49 on a two-count tick '
                                 'suggests about 50 ms. See 4ADFE.')
                    r['links'].append(start)
        else:
            claim(start, start+step, 'message', name, detail, refs, links)
        direction = 'ECU transmit' if first else 'ECU receive'
        config = f'{direction}, standard 11-bit ID' if tag != 0xFFFF else 'Unused entry'
        assert d[index+7] == d[index+9] == 0
        claim(index, index+10, 'message', f'Index for slot {i+1} · ID {tag:04X}',
              f'{config}. Two copies of slot {i+1}, ID {tag:04X}, type {int(first)} and length {width}. Matches the record at {start:05X}.',
              [0x2B0DC,0x2B114,0x36BAA,0x36C10] if first else [0x2B12A,0x2B162,0x36BAA,0x36C10], [start])

    check(0x1D2F2, 'd4480600 d4580800')
    check(0x1D1AC, '46f91500')
    for n in range(21):
        a = 0x4AB9A + n*10
        dest = word(d, a+6, 4)-0x4000
        assert dest in ops
        claim(a, a+10, 'diagnostic', f'Diagnostic record {d[a]:02X}',
              'The program searches 21 records by ID. The last four bytes hold a segmented code pointer. Intermediate fields are only partly understood.',
              [0x1D192,0x1D2F2], [dest])
    assert 0x4AB9A + 21*10 == 0x4AC6C
    check(0x1ECE6, 'e6f85e07 e6f90100')
    check(0x1ECF0, 'e6fc6cac')
    check(0x1FEF4, 'e6fb8e07')
    check(0x1ECFA, 'e6f8c02c e6f91300')
    assert 0x13*0x4000 + 0x2CC0 - 0x4000 == 0x4ACC0
    check(0x1ED40,'dc59 d4c82400')
    check(0x1ED5A,'dc59 d4c82800')
    check(0x1EDB0,'dc49 a888')
    check(0x1EE4A,'dc59 d4683a00')
    diff = [i for i in range(31) if w(0x75E+2*i) != w(0x4ACC0+2*i)]
    assert diff == [20,21,22,23]
    assert all(w(0x75E+2*i)==0x1170 and w(0x4ACC0+2*i)==0x0170 for i in diff)
    # The upper run sits between two existing DTC lists. Do not equate every
    # word with a distinct fault or assign a code to the zero placeholders.
    claim(0x75E, 0x79C, 'diagnostic', 'Supplementary diagnostic words',
          '31 words, including placeholders. 27 match the companion list after the first 42 fault codes. Four adjacent positions use 1170 here and 0170 there.',
          [0x1ECE6,0x1FEB6,0x1FEF4,0x200B2,0x200EC], [0x4ACC0])
    claim(0x4ACC0, 0x4ACFE, 'diagnostic', 'Parallel list of 31 diagnostic words',
          'The alternate base uses page 13 hex and offset 2CC0. The same indexed paths serve this list and 0075E. 27 of 31 words match. Individual event meanings remain open.',
          [0x1ECFA,0x1ED42,0x1ED5C,0x1EDB2,0x1EE4C], [0x75E,0x4AC6C,0x4ACFE])

    check(0x14334, 'e6f86caa 008c')
    for n in range(8):
        a = 0x4AA6C + 4*n
        dest = word(d,a,4)-0x4000
        assert dest in ops
        claim(a, a+4, 'address', f'Segmented code pointer {n}',
              f'Four-byte entry in the array indexed at 14334. The destination {dest:05X} is a decoded instruction boundary.',
              [0x14334], [dest])
    check(0x14726, 'd48c8eaa')
    check(0x14732, '46fc0c00')
    claim(0x4AA8E, 0x4AAA6, 'indexed', 'Twelve-word indexed sequence',
          'The index is doubled for a word fetch, incremented and compared with 12. The neighboring word is fetched separately.',
          [0x14726,0x1474E], [0x4AAA6])
    check(0x3D560, 'e6fca8aa da03f0a5')
    check(0x365F0, 'f6fc74de')
    check(0x2FABC, 'd4c85800')
    check(0x2FB68, 'd4c85a00')
    claim(0x4AAA8, 0x4AB04, 'address', 'Shared data address block',
          'The base is saved at RAM DE74. Field accesses extend through offsets 58 and 5A hex. Most words resemble RAM pointers. Individual field types are unverified.',
          [0x3D560,0x365F0,0x1DB24,0x2FABC,0x2FB68])
    check(0x175EE,'e6fd04ab f0ec 5c2e 20ec 5c1e 00de')
    assert bytes.fromhex('46fc0e00') in d[0x175EE:0x17616]
    assert all(0xD100 <= w(i+j) < 0xD200 for i in range(0x4AB04,0x4AB58,6) for j in (2,4))
    claim(0x4AB04, 0x4AB58, 'indexed', 'Fourteen six-byte records',
          'An index and two RAM address words. The loop computes a six-byte stride and compares the counter with 14.',
          [0x174A4,0x174E8,0x175EE])
    check(0x29AAA, 'e6f65aad 0069 a9e6')
    check(0x29AF2, 'f4ecee94')
    assert bytes.fromhex('0891 46f90800') in d[0x29AF2:0x29B0C]
    claim(0x4AD5A,0x4AD62,'indexed','Eight monitor bit indices',
          'Each byte chooses a bit for the test ahead of combining the corresponding five-byte monitor mask.',
          [0x29AAA,0x29AF2], [0x494EE])
    check(0x2A440, 'e6f462ad e6fa28e2 e083 da046a4a e6f462ad e6fa48e2 e083 da046a4a')
    check(0x40A6A,'e8a4 08a2 a013 edfc')
    claim(0x4AD62,0x4AD72,'initial','Repeated eight-word initialization',
          'Eight words copied into E228 and E248 by the same helper. The contents include four 1000s. Field units unresolved.',
          [0x2A440,0x2A44E,0x40A6A])
    for pc,a,n in [(0x2DE26,0x4AD72,4),(0x2D9B8,0x4AD76,5)]:
        assert d[pc:pc+10] == bytes((0xE6,0xFD,a & 255,0xAD,0xE0,n*16+14,0xDA,3,0xDE,0x24))
        claim(a,a+n,'indexed',f'{n}-byte comparison field',
              f'The caller supplies this base and a count of {n} to a shared byte comparison routine. Field meaning unassigned.',
              [pc], [0x2E4DE])
    check(0x2AF4E,'68f7 f4cfbcad')
    check(0x4ADBC,'80402010 08040201')
    claim(0x4ADBC,0x4ADC4,'mask','Single-bit masks in descending order',
          'Index masked with 7. The eight values select one bit each, from 80 to 01 hex.', [0x2AF50])
    for base, pc in [(0x4AD7C,0x2AF5E),(0x4AD9C,0x2AF7E)]:
        assert w(pc+2)==base-0x40000
        claim(base,base+32,'shaped',f'Indexed byte sequence at {base:05X}',
              'A byte read at the base is followed by a bit test. The next indexed base is 32 bytes away. Exact index range and function unconfirmed.',
              [pc], [0x4ADBC])
    check(0x3BBD8,'f428bcb1')
    assert bytes.fromhex('09e1 49e5') in d[0x3BBD8:0x3BC16]
    claim(0x4B1BC,0x4B1D0,'indexed','Five ID, mask and address records',
          'Five four-byte entries with IDs 39 through 3D hex. The routine compares the first byte and uses a mask and word address.',
          [0x3BBD8,0x3BBEC,0x3BBF2])
    for n,pc in enumerate((0x20650,0x2070E,0x206CA,0x207BA)):
        a = 0x4B1D0 + 14*n
        assert w(pc+2) == a-0x40000 and d[a+7] == d[0x4B1BC+4*n] and w(a+2) == 1000
        claim(a,a+14,'indexed',f'Fixed record with ID {d[a+7]:02X}',
              'One of four separately referenced 14-byte records. The eighth byte matches a neighboring ID. The word at offset two is 1000.',
              [pc], [0x4B1BC+4*n])
    check(0x3D4DA,'e6fc24b2 da037686')
    check(0x346BA,'d4ac0200 d4bc0400')
    check(0x346F6,'f42c0800')
    claim(0x4B224,0x4B22D,'indexed','Hardware setup arguments',
          'Base passed to 34676. The routine reads bytes at offsets 0, 1, 6, 7 and 8, and a 32-bit value at offset 2.',
          [0x3D4DA,0x34676,0x346BA,0x346F6])
    assert d[0x4B22E:0x4B248:2] == bytes([*range(0x10,0x1A),0x3E,0x3F,0x40])
    claim(0x4B22E,0x4B248,'shaped','Thirteen possible ID and index pairs',
          'The first bytes form two increasing runs. All second bytes are distinct and below 16. A reader has not been identified.')

    # Page 1 sources for the common RAM copy. For a copy spanning already
    # catalogued learned cells, count only the words beyond the last cell.
    def le(x):
        return x.to_bytes(2, 'little').hex()

    def copy(pc, src, dest, n):
        size = f'e0{n:x}3' if n < 8 else 'e6f3' + le(n)
        check(pc, f'e6f4{le(src)} e6f50100 e6fa{le(dest)} {size} da04e849')

    check(0x40A08, 'e8a4 08a2 a013 edfc')
    pcs = [0x25E04 + 18*n for n in range(4)]
    for n,pc in enumerate(pcs):
        copy(pc, 0x8F0, 0xD8D4 + n*8, 4)
    claim(0x8F0,0x8F8,'initial','Four zero words reused at four destinations',
          'Four copies target RAM D8D4, D8DC, D8E4 and D8EC. Each copies eight bytes.',
          pcs, [0x409E8])
    assert [w(i) for i in range(0x906,0x9CE,2)] == list(range(0xE65A,0xE6BE))
    check(0x28B5C,'e6fc5ae6 e6fd6400')
    check(0x28B72,'c0c8 5c28 d7500100 d4c80609 cc00 b9ec d7500100 d4c80809 cc00 b9ec 09c1 c0c8 46f83200')
    check(0x28D54,'e6f70609 e6fe0100 f06c 5c26 0076 dc4e a8f7')
    claim(0x906,0x9CE,'address','Fifty pairs of RAM addresses',
          '100 consecutive address words from E65A to E6BD. A loop uses offsets 0 and 2, advances four bytes per iteration and checks against 50.',
          [0x28B7A,0x28B86,0x28D54,0x28D7A,0x2914E])
    for pc, src, ram, n, first in [
        (0x1542C,0xA64,0xE2D0,0xA9,0xBB4), (0x15574,0xBB6,0xE422,0x42,0xC36),
        (0x33D3C,0xCDC,0xE75E,0x31,0xD3C), (0x22754,0xC48,0xE5F2,18,0xC48),
        (0x247B6,0xC6C,0xE616,3,0xC6C), (0x24B8E,0xC72,0xE61C,3,0xC72),
        (0x279C8,0xC78,0xE622,4,0xC78), (0x27A8A,0xC80,0xE62A,4,0xC80),
        (0x29BFC,0xC8C,0xE6D6,40,0xC8C), (0x389A0,0xD3E,0xE7C4,3,0xD3E)
    ]:
        copy(pc, src, ram, n)
        stop = src+2*n
        tail = first != src
        title = 'Final bytes of RAM copy' if tail else 'RAM copy source'
        claim(first,stop,'initial', f'{title} · {ram+first-src:04X}',
              f'The routine copies {n} words from {src:05X} into RAM {ram:04X}. This span reaches {ram+2*n-1:04X}. Individual fields unresolved.',
              [pc], [0x409E8] + ([src] if tail else []))
    for pc in (0x15D3E,0x165DA):
        check(pc,'e6f43a0c e6f50100 f068 5c26 2068 5c16 f0a9 00a6 e033 da04e849')
    check(0x15D58,'0881 46f82a00 8def')
    claim(0xC3A,0xC40,'initial','Six-byte record initializer',
          'Three words copied to a computed destination. One loop initializes 42 records at a six-byte stride.',
          [0x15D3E,0x165DA], [0x409E8])
    for pc, src, ram in [(0x1BF46,0xC40,0xE5EA),(0x22716,0xC44,0xE5EE),(0x28238,0xC88,0xE632)]:
        check(pc-6, f'e6000100 cc00 f2fc{le(src)} f2fd{le(src+2)} e6000100 cc00 f6fc{le(ram)} f6fd{le(ram+2)}')
        claim(src,src+4,'initial',f'Two words copied to {ram:04X}',
              f'Two page-one reads followed by stores at RAM {ram:04X} and {ram+2:04X}. Field meanings unresolved.',
              [pc,pc+4])

    # For the high address constants, require an explicit page override.
    # Where only the neighboring pattern suggests a pointer, say so.
    direct, indexed = defaultdict(list), defaultdict(list)
    for p in ops:
        if d[p] == 0xF2 and d[p-4:p] == bytes.fromhex('d7400100'):
            direct[w(p+2)].append(p)
        if d[p] == 0xD4 and d[p-4:p] == bytes.fromhex('d7500100'):
            indexed[w(p+2)].append(p)
    groups = {**{a:4 for a in range(0xD4C,0xD84,8)}, 0xD84:2, 0xD88:2,
              **{a:4 for a in range(0xD8C,0xDC4,8)}}
    for a,n in groups.items():
        assert [w(a+2*i) for i in range(n)] == [w(a)+32*i for i in range(n)]
        if indexed[a]:
            claim(a,a+2*n,'address',f'Indexed address group · {w(a):04X}',
                  f'A page-one word lookup starts here. The {n} address values differ by 32. The grouping follows the repeating stride. Individual channels unassigned.',
                  indexed[a][:3])
        elif all(direct[a+2*i] for i in range(n)):
            claim(a,a+2*n,'address',f'Address group · {w(a):04X}',
                  f'All {n} values have direct page-one loads. The addresses differ by 32.',
                  [direct[a+2*i][0] for i in range(n)])
        else:
            claim(a,a+2*n,'shaped',f'Possible address group · {w(a):04X}',
                  f'{n} words differing by 32, as in nearby indexed groups. No matching load established.')
    for a in [*range(0xD44,0xD4C,2),*range(0xDC4,0xE22,2)]:
        assert 0xF900 <= w(a) < 0xFE00
        if direct[a]:
            claim(a,a+2,'address',f'Address word · {w(a):04X}',
                  'An explicit page-one load reads this word. The value falls within the same address range as adjacent entries. Exact peripheral assignment unresolved.',
                  direct[a][:3])
        else:
            claim(a,a+2,'shaped',f'Possible address word · {w(a):04X}',
                  'This word resembles nearby address constants. No matching page-one load established.')

    for a in (0xE37,0xE87):
        assert d[a] == 0
        claim(a,a+1,'shaped','Possible string terminator',
              'A zero immediately follows printable text. No runtime use established.', links=[a-1])
    check(0x1BC76,'e6fd6605 e6fe0100')
    check(0x566,'e8040100')
    claim(0x566,0x56A,'shaped','Possible pointer to the 004E8 records',
          'The program passes 00566 and page 1. Its first two words fit the offset and page of the preceding ID list. The enclosing record length is unknown.',
          [0x1BC76], [0x4E8])
    check(0x14004,'0d20 3231465a')
    assert 0x14006 + d[0x14005]*2 == 0x14046
    claim(0x14006,0x1400A,'shaped','Startup tag candidate',
          'The printable bytes 21FZ follow the jump over 64 bytes. Field meaning unresolved.',[0x14004], [0x14046])
    for n, (addr, size) in enumerate([(0x18004,0x2FFF4),(0xD004,0x2D2C),(0x48004,0x7FF0),(0x4000,0x4BFFC)]):
        a = 0x1400E + 8*n
        assert (word(d,a,4),word(d,a+4,4)) == (addr,size)
        claim(a,a+8,'shaped',f'Possible startup range {n+1}',
              f'Two little-endian 32-bit values, {addr:05X} and {size:05X}. A start and length would end at {addr+size:05X} exclusive in CPU space. Interpretation unverified.',
              [0x14004])
    check(0x2A4B2,'d7500600 f4ec0002 cc00 c0cc d7500600 f42c0402')
    check(0x2A4D2,'09c1 49c4 8dec e10c c0cc d7500600 f4ec0002 cc00 c0cc d7501300 f42cec3f cc00 41e2 2d01 0dff 09c1 49c4 8dee')
    assert 0x13*0x4000 + 0x3FEC - 0x4000 == 0x4BFEC
    assert d[0x14200:0x14208] == b'\xff'*8 and d[0x4BFEC:0x4BFF0] == bytes(4)
    claim(0x14200,0x14204,'indexed','First four-byte comparison field',
          'Two four-iteration loops read the same field on page 6. The second compares against 4BFEC.',
          [0x2A4B6,0x2A4E0], [0x14204,0x4BFEC])
    claim(0x14204,0x14208,'indexed','Second four-byte comparison field',
          'The first four-iteration loop reads this field together with 14200.', [0x2A4C2], [0x14200])
    claim(0x4BFEC,0x4BFF0,'indexed','Referenced zeros at the end of the fill estimate',
          'A four-iteration loop reads page 13 hex at offset 3FEC and compares with 14200. Previously counted as possible fill. Runtime reachability untested.',
          [0x2A4EC], [0x14200])
    check(0x2D664,'e6f7813f e6fc1100')
    check(0x2D68E,'0871 0881 0891 4894 fdef')
    claim(0x43F81,0x43F85,'indexed','Four-byte header input',
          'The program walks four bytes starting at page 11 hex, offset 3F81. Three positions differ among the reference files. Encoding unresolved.',
          [0x2D664,0x2D678,0x2D694])
    for pc,src,a,n,fmt,label in [
        (0x1C0B0,0x43F96,0x43F9D,10,'46f80a00','Software ID'),
        (0x1C074,0x43FA4,0x43FAC,11,'46f80b00','Fiat number'),
        (0x1C0FC,0x43FC8,0x43FCD,6,'4886','Family')
    ]:
        check(pc, f'e6f9{le(src & 0x3FFF)} e6f71100 0098 dc47 a929')
        check(pc+36,fmt)
        assert d[a:src+n] == b' ' * (src+n-a)
        claim(a,src+n,'indexed',label+' · trailing spaces',
              f'The program processes {n} bytes beginning at {src:05X}, including these space characters.',
              [pc,pc+36],[src])
    check(0x202A2,'e6fcc73f e6fd1100 e00e f6fd00fe cc00 992c')
    check(0x202C0,'08e1 48e1 8df3')
    claim(0x43FC7,0x43FC8,'indexed','Header byte tested after hardware ID',
          'A separate zero check reads this byte after checking the eleven hardware ID characters. Meaning unclear.',
          [0x202A2,0x202B2],[0x43FB8])

    updated = refine(ranges, assignments, variants)
    describe_unknown(d, updated)
    return updated


def describe_unknown(d, ranges):
    """Keep useful observations even when they do not justify a class."""
    notes = {
        0x004A6: 'Two zeros separate the 113 repeated records from the next jump table.',
        0x0056A: 'The preceding four bytes resemble a pointer. No length or field types established for the following 20 bytes.',
        0x00E88: 'Fourteen bytes follow the comment field. The next long run of zeros begins at 00E96.',
        0x03FE0: 'Last 32 bytes before the shared 64 KiB zero window. A short sequence resembles a loop, but no program entry is established.',
        0x14000: 'Four zero bytes separate the common zero window from the first startup jump.',
        0x1400A: 'Four bytes between the printable startup tag and the possible range pairs. The startup jump skips them.',
        0x1402E: 'The startup jump skips these 24 zero bytes before resuming at 14046.',
        0x14208: 'A little-endian interpretation gives 14. The following text occupies 16 bytes. No length relationship established.',
        0x1421A: 'Two bytes between the startup text and the next decoded program block.',
        0x43F7C: 'Immediately after the header marker. Byte 43F80 differs between versions and precedes the four-byte field read at 2D664.',
        0x43F85: 'AA lies between the four-byte header input and the first stored checksum pair.',
        0x43F8A: 'Two FF bytes and 55 lie between the stored checksum pair and the ISO identification bytes.',
        0x43FAF: 'One space beyond the eleven-byte Fiat number scan. No separate use established.',
        0x43FB4: 'Two FF and two zero bytes before the hardware ID.',
        0x43FC3: 'Four spaces after the eleven characters tested at 2027C. The check resumes at 43FC7.',
        0x43FCE: 'A 42-byte FF run and 14 further bytes separate the family field from the secondary software text. The 64-byte fill rule does not apply.',
        0x44020: 'Six zeros after the secondary software text and before the calibration study window.',
        0x442F6: 'Contains 55 AA at 442F9. This two-byte pattern alone cannot identify a marker or calibration value.',
        0x48049: 'The last two bytes give 40 as a little-endian word. A comparable location at 38436 in HW023 has an idle diagnostic label. No HW303 read confirmed.',
        0x4863E: 'As twelve little-endian words, four zeros, four 1000s and four zeros. The HW023 file repeats this pattern at 3A436 with reversed word byte order. No indexed use established.',
        0x486B9: 'The confirmed low record IDs only need the preceding three mask bytes. The next separate read starts at 486BC.',
        0x486C4: 'A 42-position mask needs six bytes. No further index was established for these two zeros.',
        0x486C7: 'Eight additional positions fit within 486C6. No further index established.',
        0x49516: 'The first byte is 00 in M2 and 01 in M3, M5 and M7. The preceding eight five-byte monitor rows end at 49515. There is no confirmed branch for this byte.',
        0x4A32E: 'Four possible words read 20, 15, 40 and 400. The HW023 file has the same values at 3D48A. The older labels for the first two have no matching HW303 read here.',
        0x4A357: 'The matching interval in HW023 contains a crank reference selector. No selector use is established here.',
        0x4A3A5: 'The byte between a one-byte field and a four-byte field differs from the aligned location at 3D523 in HW023. No label transferred.',
        0x4A3B0: 'As a little-endian word this reads 0 in M2 and M3, 348 in M5 and M7. HW023 labels the aligned word at 3D3B0. The traced HW303 fuel-level comparison reads 4A3AE and 4A3B2, skipping this word.',
        0x4A3C6: 'Value 78 hex at the edge of a long zero run. A wider field could extend into that run.',
        0x4AA69: 'Three bytes separate the final main-window object and the segmented code pointers.',
        0x4AA8C: 'Two bytes after eight code pointers. The indexed word sequence starts at 4AA8E.',
        0x4AB99: 'One zero after the last group member. The descriptor counts stop just before this byte.',
        0x4AD58: 'The next eight monitor bit indices start at 4AD5A. Neither byte is part of that lookup.',
        0x4AD7B: 'One zero beyond the five-byte comparison field. No role established.',
        0x4B22D: 'One zero after the last observed setup field at offset eight from 4B224.',
        0x4B2B0: 'The same four values as 4B2AC in a different order. No direct read of this copy established.',
        0x4BFF0: 'The final 16 bytes contain four FF, eight zeros and four FF. The comparison at 2A4EC ends just before this range.',
    }
    visited = set()
    for r in ranges:
        if r['k'] != 'unknown':
            continue
        a,b = r['a'],r['b']
        r['title'] = f'Unclassified at {a:05X}'
        if a in notes:
            r['note'] = notes[a]
            visited.add(a)
        elif b == a+1 and d[a] == 1:
            r['note'] = 'A single 01 between other fields. No matching byte load followed by a zero test. A switch role is unproven.'
        elif d[a:b] == bytes(b-a):
            r['note'] = ('One zero byte' if b == a+1 else f'{b-a} zero bytes') + ' between classified ranges. Alignment is possible. No role established.'
        if a == 0x4A3B0:
            r['links'] = [0x4A3AE,0x4A3B2,0x33BBA,0x33BD0,0x4AF8E]
    assert visited == notes.keys()


def refine(ranges, assignments, variants):
    """Preserve the exact boundaries and provenance of every former gap."""
    new = []
    todo = sorted(assignments, key=lambda x:x['a'], reverse=True)
    for r in sorted(ranges, key=lambda x:x['a']):
        a, b, key = r['a'], r['b'], r['k']
        prior = [a,b] if key == 'unknown' else None
        pieces = []
        cursor = a
        while todo and todo[-1]['a'] < b:
            part = todo.pop()
            lo, hi = part['a'], part['b']
            assert prior or (key == 'fill' and lo == 0x4BFEC and hi == 0x4BFF0), f'Overlap at {lo:05X}'
            assert cursor <= lo < hi <= b, f'Bad subdivision at {lo:05X}'
            if cursor < lo:
                pieces.append(dict(r, a=cursor, b=lo))
            pieces.append(part)
            cursor = hi
        if cursor < b:
            pieces.append(dict(r,a=cursor))
        if prior:
            for entry in pieces:
                entry['prior'] = prior
                entry['evidence'] = {'unknown':'Unclassified','shaped':'Inferred'}.get(entry['k'],'Linked')
                entry['different'] = [i for i in range(entry['a'],entry['b'])
                                      if len({v[i] for v in variants.values()}) > 1]
        new.extend(pieces)
    assert not todo
    assert all(r['b']==s['a'] for r,s in zip(new,new[1:]))
    return new
