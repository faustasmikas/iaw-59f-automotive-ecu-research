"""Check saved Hantek 1008C voltage traces for five 59F CAN records.

Offline only. There is no hardware driver or transmit path. Input is one
voltage TXT, or two synchronized channel exports of the same acquisition.
"""
import argparse
from collections import Counter
from dataclasses import dataclass
from math import isfinite
from pathlib import Path
import re
from statistics import median

LENGTH = {0xC7: 7, 0xDD: 7, 0xE5: 4, 0xF0: 8, 0x701: 2}


@dataclass
class Trace:
    channel: str
    division: float
    volts: list[float]


def load(path):
    text = path.read_bytes()
    try:
        rows = text.decode('utf-8-sig').splitlines()
    except UnicodeDecodeError:
        rows = text.decode('cp1252').splitlines()
    if len(rows) < 5:
        raise ValueError(f'{path.name}: incomplete header')
    name = re.fullmatch(r'#CHANNEL:(CH[1-8])', rows[0], re.I)
    clock = re.fullmatch(r'#CLOCK=([\d.]+)\s*([nuµμm]?)s', rows[1], re.I)
    count = re.fullmatch(r'#SIZE=(\d+)', rows[2])
    if not (name and clock and count and rows[3].strip().upper() == '#UNITS:V'):
        raise ValueError(f'{path.name}: expected Hantek CH, CLOCK, SIZE and voltage headers')
    unit = {'n':1e-9, 'u':1e-6, 'µ':1e-6, 'μ':1e-6, 'm':1e-3, '':1}
    division = float(clock[1]) * unit[clock[2].lower()]
    volts = [float(row) for row in rows[4:] if row.strip()]
    if not (0 < division < 1e4 and len(volts) == int(count[1]) and len(volts) >= 64
            and all(isfinite(x) for x in volts)):
        raise ValueError(f'{path.name}: check division, count and samples')
    return Trace(name[1].upper(), division, volts)


def combine(traces):
    first = traces[0]
    if len(traces) == 1:
        return first.volts
    other = traces[1]
    if (first.channel == other.channel or len(first.volts) != len(other.volts)
            or first.division != other.division):
        raise ValueError('Need distinct synchronous channels with matching sample count and timebase')
    return [a-b for a,b in zip(first.volts, other.volts)]


def number(bits):
    result = 0
    for bit in bits:
        result = (result << 1) | bit
    return result


def frame(bits):
    """Parse a Classical CAN standard data frame. Keep unacknowledged attempts distinct."""
    data = []
    prev, run = None, 0

    def consume(count):
        nonlocal run, prev
        for _ in range(count):
            bit = next(bits)
            data.append(bit)
            run = run + 1 if bit == prev else 1
            prev = bit
            if run == 5:
                # Includes a possible stuff bit immediately after the final CRC bit.
                prev = next(bits)
                if prev == bit:
                    raise ValueError('Stuffing error')
                run = 1

    consume(19)
    arb_id, dlc = number(data[1:12]), number(data[15:19])
    if data[0] or any(data[12:15]) or dlc > 8:
        raise ValueError('Expected 11-bit Classical CAN data frame')
    consume(8 * dlc + 15)
    # CRC-15/CAN, SOF through the data field after removing stuff bits.
    crc = 0
    for bit in data[:-15]:
        feedback = bit ^ (crc >> 14)
        crc = ((crc << 1) & 0x7FFF) ^ (0x4599 if feedback else 0)
    if number(data[-15:]) != crc or next(bits) != 1:
        raise ValueError('CRC or delimiter mismatch')
    ack = next(bits) == 0
    if ack:
        for _ in range(8):  # ACK delimiter and seven EOF bits
            if next(bits) != 1:
                raise ValueError('Bad trailer')
    # A missing ACK can be followed by an active error flag rather than a normal EOF.
    return arb_id, bytes(number(data[i:i+8]) for i in range(19, 19 + 8*dlc, 8)), ack


def runs(levels, edges, start, spb):
    """Re-estimate alignment at each transition. Reject imprecise internal runs."""
    remaining = 132
    for k in range(start, len(edges)-1):
        length = (edges[k+1] - edges[k]) / spb
        n = round(length)
        if k == len(edges)-2:
            n = int(length + 0.25)  # trace may end inside the last plateau
        elif length < 7 and abs(n-length) > 0.34:
            return
        if n < 1:
            return
        for _ in range(min(n, remaining)):
            yield levels[edges[k]]
        remaining -= n
        if remaining <= 0:
            return


def scan(volts, spb, threshold, dominant_high):
    if spb < 6:
        raise ValueError('Need at least six samples per bit')
    levels = [int((v > threshold) != dominant_high) for v in volts]
    edges = [0] + [i for i in range(1,len(levels)) if levels[i-1] != levels[i]] + [len(levels)]
    for k in range(1, len(edges)-1):
        if levels[edges[k]] != 0:
            continue
        # A trace may start during idle. Otherwise require a long recessive gap.
        if edges[k]-edges[k-1] < (0.5 if k == 1 else 7.5) * spb:
            continue
        try:
            msg = frame(runs(levels, edges, k, spb))
        except (ValueError, StopIteration):
            continue
        yield (edges[k], *msg)


def describe(ident, data):
    if ident not in LENGTH:
        return 'outside study'
    if len(data) != LENGTH[ident]:
        return 'DLC differs from 1812. Fields withheld.'
    if ident == 0xC7:
        return 'event record, payload unassigned'
    if ident == 0x701:
        return (f'node status {data.hex(" ").upper()}, CAN state {data[1] >> 6}, '
                f'list flag {(data[1] >> 4) & 1}, low state {data[1] & 3}')
    if ident == 0xDD:
        state = (data[1] >> 2) & 1
        temp = f'{data[2]-40} degC' if data[2] else 'raw zero, possible substitution'
        return (f'coolant {temp}, status {state}, RPM bin {data[6]*32} (may be stale), '
                f'pulse index {int.from_bytes(data[4:6], "big")} raw')
    if ident == 0xE5:
        raw = int.from_bytes(data[:2], 'big')
        return f'speed {raw/10:.1f} km/h, status {data[2] >> 7}, counter {data[3]}'
    return f'level raw {data[5]}, status {data[4] & 1}'


def analyze(traces, sample_rate=None, threshold=None):
    volts = combine(traces)
    fs = sample_rate if sample_rate is not None else len(volts) / (10*traces[0].division)
    if not (isfinite(fs) and fs > 0):
        raise ValueError('Sample rate must be positive')
    if threshold is None:
        v = sorted(volts)
        trim = len(v)//100
        threshold = (v[trim] + v[-1-trim]) / 2
    if not isfinite(threshold):
        raise ValueError('Threshold must be finite')
    high = [i for i, x in enumerate(volts) if x > threshold]
    low = [i for i, x in enumerate(volts) if x <= threshold]
    if not high or not low:
        raise ValueError('No transition across the voltage threshold')
    source = 'assumes 10 divisions' if sample_rate is None else 'user supplied'
    print(f'{len(volts)} samples at {fs:g} Sa/s ({source}), threshold {threshold:.3f} V')
    for trace in traces:
        print(f'{trace.channel} medians at low/high comparator output: '
              f'{median(trace.volts[i] for i in low):.2f}/{median(trace.volts[i] for i in high):.2f} V')
    matched, other = 0, Counter()
    for rate in (50000, 100000):
        spb = fs / rate
        if spb < 6:
            print(f'Skipped {rate} bit/s. Only {spb:.2f} samples per bit.')
            continue
        for rising in (True, False):
            for start, ident, data, ack in scan(volts, spb, threshold, rising):
                label = 'ACK + EOF' if ack else 'NO ACK, attempt only'
                direction = 'rising' if rising else 'falling'
                if ident not in LENGTH:
                    other[rate, direction, label] += 1
                    continue
                print(f'{start*1e3/fs:.3f} ms  {rate} bit/s  {traces[0].channel} {direction} dominant  '
                      f'0x{ident:03X} DLC {len(data)}  CRC OK  {label}  {describe(ident, data)}')
                matched += len(data) == LENGTH[ident]
    for (rate, direction, label), count in other.items():
        print(f'{count} outside study at {rate} bit/s, {traces[0].channel} {direction} dominant, {label}.')
    print(f'{matched} matching ID/DLC attempts. {sum(other.values())} other CRC-matched standard frames.')
    if not matched:
        print('No 1812 match. Check window, sample rate, threshold and wiring. Silence is inconclusive.')
    return matched


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('first', type=Path, help='One Hantek channel exported as voltage TXT')
    parser.add_argument('second', nargs='?', type=Path, help='Optional simultaneous second channel')
    parser.add_argument('--sample-rate', type=float, help='Recorded Sa/s per channel instead of ten divisions')
    parser.add_argument('--threshold', type=float, help='Volts on first or first minus second')
    args = parser.parse_args()
    try:
        traces = [load(p) for p in (args.first, args.second) if p]
        matched = analyze(traces, args.sample_rate, args.threshold)
    except (OSError, ValueError) as err:
        parser.error(str(err))
    return 0 if matched else 1


if __name__ == '__main__':
    raise SystemExit(main())
