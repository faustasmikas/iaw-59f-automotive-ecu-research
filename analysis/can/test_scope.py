"""Offline tests for scope.py. All CAN samples here are synthetic."""
import contextlib
from io import StringIO
from pathlib import Path
import random
from tempfile import TemporaryDirectory
import unittest

from scope import Trace, analyze, combine, describe, frame, load, scan


# Fixed SOF through stuffed CRC, no delimiter. The input to crccheck.Crc15Can
# was the destuffed SOF-to-data sequence padded on the LEFT with five zeros.
# CRC values in order: 2A7F, 021F, 5223, 551E, 4D90, 5F96.
ENGINE = '0000110111010000111000001000001000001010000011000001000001101010110101010010111010101010011111011'
ROAD = '000011100101000010000010000111110011100000100000110000100000110000111110'
LEVEL = '00001111000001001000001000001000001000001000001000001000001000001001000101000001000001000001000101001000100011'
SHORT = '00001110010100000111000001001111100111100000100101010100011110'
OTHER = '00110000010010000010101000111100110110010000'
ZERO = '00001101110100001110000010000010001000001000001000001000001000001000001000001000001001011111010010110'
# Synthetic reconstructions of the logged payloads and one opaque all-zero
# fixture. Independent Crc15Can values are 3664, 3CAE, 70C2, respectively.
BENCH_DD = '0000110111010000111000001000001010100000100000100000100000100000100000100000100000100011011001100100'
BENCH_701 = '011100000100100000110000010000011010110011110010101110'
EVENT = '00001100011100001110000010000010000010000010000010000010000010000010000010000010000010111000011000010'
ACK = '10' + '1'*8
MISSING = '11' + '0'*6 + '1'*8
CONTROLS = Path(__file__).resolve().parent.parent.parent / 'bench/lab081'


def example_files():
    """Short high-speed physical layer example at 50 kbit/s. These are NOT ECU captures."""
    data = {}
    bits = ('1'*40 + ENGINE + ACK).ljust(250, '1')
    for ch, states in [('CH1', ('3.50','2.50')), ('CH2', ('1.50','2.50'))]:
        txt = f'#CHANNEL:{ch}\n#CLOCK=500uS\n#SIZE=4000\n#UNITS:V\n\n'
        txt += ''.join((states[int(bit)] + '\n')*16 for bit in bits)
        data[f'SYNTHETIC_{ch}.txt'] = txt.encode('ascii')
    return data


def channels(bits, spb=16, pair=((3.5, 2.5), (1.5, 2.5)), n=4000):
    """Make two sampled voltage arrays using a reproducible imperfect sampling clock."""
    rng = random.Random(913)
    bits = '1'*13 + bits
    result = []
    for ch, levels in enumerate(pair, 1):
        samples = []
        for j in range(n):
            pos = int((j + 0.27 + rng.uniform(-0.15, 0.15)) / spb)
            level = int(bits[pos]) if pos < len(bits) else 1
            samples.append(levels[level] + rng.uniform(-0.04, 0.04))
        result.append(Trace(f'CH{ch}', 0.0005, samples))
    return result


def report(traces, *args):
    stream = StringIO()
    with contextlib.redirect_stdout(stream):
        result = analyze(traces, *args)
    return result, stream.getvalue()


class ScopeTest(unittest.TestCase):
    def test_reference_transmit_records(self):
        for bits, ident, data, length, label in [
                (BENCH_DD, 0xDD, '00 14 00 00 00 00 00', 100, 'pulse index 0 raw'),
                (BENCH_701, 0x701, '00 56', 54, 'CAN state 1, list flag 1, low state 2'),
                (EVENT, 0xC7, '00 00 00 00 00 00 00', 101, 'payload unassigned')]:
            self.assertEqual(len(bits), length)
            self.assertEqual(frame(map(int, bits + '11')), (ident, bytes.fromhex(data), False))
            for trailer in (ACK, MISSING):
                n, text = report(channels(bits + trailer))
                self.assertEqual(n, 1, text)
                self.assertIn(label, text)
            self.assertIn('withheld', describe(ident, b''))
        self.assertIn('pulse index 258 raw', describe(0xDD, bytes.fromhex('00 00 00 00 01 02 00')))

    def test_voltage_families_polarities_and_rate(self):
        for pair in [((3.5,2.5),(1.5,2.5)), ((3.7,0.1),(1.3,4.9))]:
            for spb, rate in [(16.1,50000),(15.9,50000),(8.05,100000),(7.95,100000)]:
                hi, lo = channels(ENGINE + ACK, spb, pair)
                for traces in [[hi], [lo], [hi,lo], [lo,hi]]:
                    n, text = report(traces)
                    self.assertEqual(n, 1, text)
                    self.assertIn(f'{rate} bit/s', text)
                    self.assertIn('CH1 rising' if traces[0] is hi else 'CH2 falling', text)
                    self.assertIn('ACK + EOF', text)
                    self.assertIn('coolant 90 degC, status 0, RPM bin 2976', text)

    def test_two_frames_and_unacknowledged_retry(self):
        n, text = report(channels(ROAD + ACK + '111' + LEVEL + ACK))
        self.assertEqual(n, 2)
        self.assertIn('speed 50.3 km/h, status 0, counter 33', text)
        self.assertIn('level raw 20, status 1', text)
        n, text = report(channels(ENGINE + MISSING + '111' + ENGINE + MISSING))
        self.assertEqual(n, 2)
        self.assertEqual(text.count('NO ACK, attempt only'), 2)
        self.assertNotIn('ACK + EOF', text)
        self.assertIn('possible substitution', report(channels(ZERO + ACK))[1])

    def test_rejection(self):
        # Flip one bit anywhere up to and including the CRC delimiter.
        for base in [ENGINE, ROAD, LEVEL]:
            bits = base + ACK
            for i in range(len(base) + 1):
                flipped = bits[:i] + str(1-int(bits[i])) + bits[i+1:]
                with self.assertRaises((ValueError, StopIteration)):
                    frame(map(int, flipped))
        for bits in [ENGINE[:-7], ROAD + '10' + '1110', LEVEL[:-4] + ACK]:
            with self.assertRaises((ValueError, StopIteration)):
                frame(map(int, bits))
        n, text = report(channels(SHORT + ACK + '111' + OTHER + ACK))
        self.assertEqual(n, 0)
        self.assertIn('Fields withheld', text)
        self.assertIn('1 other CRC-matched', text)
        self.assertIn('1 outside study at 50000 bit/s', text)
        self.assertNotIn('km/h', text)
        self.assertEqual(describe(0x301,b'G'), 'outside study')
        self.assertEqual(report(channels(ENGINE + ACK, 8), 200000)[0], 0)
        with self.assertRaises(ValueError):
            list(scan([0.0]*200, 3, 0.5, True))

    def test_file_roundtrip(self):
        a,b = channels(ROAD + ACK)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'ch1.txt'
            txt = '#CHANNEL:CH1\n#CLOCK=500uS\n#SIZE=4000\n#UNITS:V\n\n'
            path.write_text(txt + '\n'.join(map(str, a.volts)), encoding='utf-8')
            self.assertEqual(report([load(path), b])[0], 1)
            for change in ['#SIZE=2', '#SIZE=400x']:
                path.write_text(txt.replace('#SIZE=4000', change) + '1\n2\n', encoding='utf-8')
                with self.assertRaises(ValueError):
                    load(path)
        with self.assertRaises(ValueError):
            combine([a,a])
        with self.assertRaises(ValueError):
            combine([a,Trace('CH2',0.001,b.volts)])
        with self.assertRaises(ValueError):
            report([Trace('CH1',0.001,[2.5]*4000)])

    def test_examples(self):
        with TemporaryDirectory() as tmp:
            traces = []
            for name, data in example_files().items():
                path = Path(tmp) / name
                path.write_bytes(data)
                traces.append(load(path))
            n, text = report(traces)
            self.assertEqual(n, 1)
            self.assertIn('0.800 ms  50000 bit/s  CH1 rising dominant  0x0DD DLC 7', text)
            self.assertIn('coolant 90 degC, status 0, RPM bin 2976', text)

    @unittest.skipUnless(CONTROLS.is_dir(), 'Requires the repository K-Line controls')
    def test_real_k_line_negative_controls(self):
        paths = list(CONTROLS.glob('pin7-*.txt'))
        self.assertEqual(len(paths), 4)
        for path in paths:
            n, text = report([load(path)])
            self.assertEqual(n, 0, path)
            self.assertIn('0 other CRC-matched', text)


if __name__ == '__main__':
    unittest.main()
