"""Offline regression tests. Only the public 1808 flash and synthetic arrays are used."""
from contextlib import redirect_stdout, redirect_stderr
import io
from pathlib import Path
import struct
import unittest

import records as rec


BIN = next((Path(__file__).resolve().parents[2] / "firmware/59F/320KiB").glob("*1808*.bin"))
FLASH = BIN.read_bytes()


def extract_calls():
    """Recognize the two immediate argument encodings separately from rec.layout()."""
    for pc in range(0x18008, 0x44700, 2):
        if FLASH[pc:pc+4] != bytes.fromhex("DA03 3E9F"):
            continue
        if FLASH[pc-4:pc-2] == bytes.fromhex("E6FD"):
            length = int.from_bytes(FLASH[pc-2:pc], "little")
            site = pc-8
        elif FLASH[pc-2] == 0xE0 and FLASH[pc-1] & 15 == 13:
            length = FLASH[pc-1] >> 4
            site = pc-6
        else:
            continue
        if FLASH[site:site+2] != bytes.fromhex("E6FC"):
            continue
        base = int.from_bytes(FLASH[site+2:site+4], "little")
        if 0xE2CE <= base < 0xE7CE:
            start = base - 0xE226
            yield rec.Record(start, start+length+2, pc)


def synthetic():
    # Zero payloads with the constant check word. Never a real EEPROM image.
    data = bytearray(rec.ARRAY)
    for r in rec.layout():
        data[r.end-2:r.end] = b"\xaa\x55"
    return bytes(data)


class RecordTests(unittest.TestCase):
    def at(self, pos, hexdata):
        data = bytes.fromhex(hexdata)
        self.assertEqual(FLASH[pos:pos+len(data)], data, hex(pos))

    def test_sites_and_coverage(self):
        self.assertTrue(rec.reference(FLASH))
        found = sorted(extract_calls())
        self.assertEqual(found, list(rec.layout()))
        self.assertEqual((len(found), found[0].start, found[-1].end), (25, 0xA8, 0x5A8))
        self.assertEqual(sum(r.end-r.start for r in found), 1280)
        self.at(0x39F58, "E6F8 24E2 E001 20E8 30F1")
        self.at(0x39F7A, "DA03 3C9E")
        self.at(0x39E3C, "8880 E6F8 AA55 F0FC 28F1 00FD 0D03 A81C 2081 08C2 40CF 8DFB")
        self.at(0x39E6A, "408E 3D02 E118 0D01 E108")
        self.at(0x1ACBA, "E6FC CEE7 E0CD DA03 3E9F")

    def test_serial_read_window(self):
        self.at(0x413A8, "DA02 B68A DA01 B6AC DA01 209D")
        self.at(0x28AD4, "E6F8 0AD0 E009 0D14 F07C F0C9 DA02 A28D")
        self.at(0x28AF4, "0871 46F7 1000 9D03 46F8 0AD8 8DF5 0891 46F9 7F00 ED03 46F8 0AD8 8DE6")
        self.at(0x28DE8, "5C48 F068 E10C E4C0 0A00 E03C")
        self.at(0x28E2A, "E488 F0E7 09C1 C0C8 46F8 0F00 CDF4")
        self.at(0x28B5A, "E6F8 26E2 E009 0D27 F0C9 DA02 A28D")

    def test_axis_end_pointers_and_grid_stride(self):
        for pc, axis, source, count in (
            (0x19318, 0x480C8, 0xDBB2, 8), (0x1932A, 0x480B8, 0xDC6E, 8),
            (0x1933C, 0x480D8, 0xDBA8, 9), (0x19598, 0x4A23C, 0xDC6E, 8),
            (0x195A8, 0x4A24C, 0xDBB2, 8)
        ):
            self.at(pc, "E6FC")
            ptr = int.from_bytes(FLASH[pc+2:pc+4], "little")
            self.assertEqual(ptr + 0x44000 - 2*count, axis)
            self.at(pc+4, "F2FD " + struct.pack("<H", source).hex() + f" E0{count-1:X}E DA03 A090")
        self.at(0x390A0, "F04E F01C 2812")
        self.at(0x1934E, "E6FC 9EE3 F2FD 52D0 F2FE 54D0 E6FF 1000 DA03 A692")
        self.at(0x19376, "E6FC 0EE3 F2FD 52D0 F2FE 3ED0 E6FF 1000 DA03 A692")
        self.at(0x195B8, "E6FC 20E4 E6FF 1000 98E0 DA03 9291")
        self.at(0x193DE, "F0C8 E6FD 409C F2FE 4ED0 DA03 8A93")
        self.assertEqual(rec.words(FLASH[0x4AA4:0x4BB4]), (40000,)*136)

    def test_diagnostic_indices(self):
        self.at(0x22CEE, "E6FC 4AAC")
        self.assertEqual(FLASH[0x4EC4A:0x4EC9E], FLASH[0x4ECDC:0x4ED30])
        table = rec.words(FLASH[0x4EC4A:0x4EC9E])
        self.assertEqual([table[i] for i in (0x24, 9, 2, 0, 41, 40)],
                         [0xD600, 0x500, 0x130, 0x120, 0x170, 0x1171])

    def test_formats_and_failures(self):
        data = synthetic()
        for bad in (b"", data[:-1], data+b"x", FLASH, FLASH+data, bytes(rec.BOOT+1)):
            with self.assertRaises(ValueError):
                rec.parse(bad)
        self.assertEqual(rec.parse(data), (data, None))
        self.assertEqual(rec.parse(FLASH+data+b"\xff"*6144), (data, FLASH))
        self.assertEqual(rec.status(bytes.fromhex("0100 A955")), "pass")
        self.assertEqual(rec.status(bytes.fromhex("0001 55A9")), "mismatch")
        self.assertEqual(rec.status(bytes.fromhex("FFFF AB55")), "pass")
        for r in rec.layout():
            for pos in (r.start, r.end-1):
                mutated = bytearray(data)
                mutated[pos] ^= 1
                self.assertEqual([q for q, s in rec.audit(mutated) if s != "pass"], [r])
        blank = data[:160] + b"\xff"*(rec.ARRAY-160)
        self.assertEqual([s for _,s in rec.audit(blank)], ["all FF"]*25)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(rec.report(blank, FLASH), 2)
            self.assertEqual(rec.report(data, bytes(rec.FLASH)), 2)
            self.assertEqual(rec.report(data, FLASH), 0)
        with redirect_stderr(io.StringIO()):
            self.assertEqual(rec.main([str(BIN)]), 1)
        for array, flash in ((blank, FLASH), (data, None), (data, bytes(rec.FLASH))):
            with self.assertRaises(ValueError):
                list(rec.grids(array, flash))

    def test_grid_decoding(self):
        rows = list(rec.grids(synthetic(), FLASH))
        self.assertEqual(len(rows), 200)
        self.assertEqual(rows[0][1:5], ("0E8", 0, "degC", 265))
        self.assertEqual(rows[71][1:5], ("176", 80, "degC", 750))
        self.assertEqual(rows[72][1:5], ("178", 750, "rpm", 265))
        self.assertEqual(rows[135][1:5], ("1F6", 3550, "rpm", 750))
        self.assertEqual(rows[136][1:5], ("1FA", 1500, "rpm", 200))
        self.assertEqual(rows[199][1:5], ("278", 4200, "rpm", 1020))


if __name__ == "__main__":
    unittest.main()
