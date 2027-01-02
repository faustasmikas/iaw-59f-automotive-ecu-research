"""Public regression tests use the shared flash and synthetic extension only."""
import unittest
from pathlib import Path
from check import check_reference, inspect, compare, flash_warnings, sparse_extension

ROOT = Path(__file__).resolve().parents[2]

FLASH = next((ROOT / "firmware/59F/320KiB").glob("*1808-0MZ*.bin")).read_bytes()
TAIL = bytearray(b'\xff' * 8192)
TAIL[0x50:0x50+47] = (b'55181132   IAW59FHW303\x0018080MZ    \x00\x0059FM3 '
                      + bytes.fromhex("0d 07 8f 19 91"))
BOOT = FLASH + TAIL


class BootChecks(unittest.TestCase):
    def test_partial_readback(self):
        # Keep the first flash range and ID but replace the application with FF.
        partial = FLASH[:0x4000] + b'\xff' * 0x4C000 + TAIL
        self.assertEqual(flash_warnings(BOOT), [])
        self.assertEqual(len(flash_warnings(partial)), 5)
        self.assertEqual(compare(BOOT, partial)["Flash export"], 242815)
        with self.assertRaisesRegex(ValueError, "Incomplete flash"):
            inspect(partial)

    def test_synthetic(self):
        report = inspect(BOOT)
        self.assertTrue(report["ID fields match flash"])
        self.assertEqual(report["Exact 328 KiB file match"], "No known baseline")
        self.assertEqual(report["Non-FF bytes in final 6 KiB"], 0)
        self.assertEqual(report["Flash checksum and inverse"], "7214 / 8DEB")
        self.assertFalse(inspect(FLASH + b'\xff' * 8192)["ID fields match flash"])

    def test_sparse_extension_keeps_correct_flash_and_id(self):
        # A plausible ID and a good flash checksum alone cannot verify the tail.
        populated = bytearray(BOOT)
        populated[len(FLASH)+159] = 0
        self.assertTrue(sparse_extension(populated))
        with self.assertRaisesRegex(ValueError, "only FF after"):
            check_reference(populated)
        populated[len(FLASH)+160] = 1
        self.assertFalse(sparse_extension(populated))
        self.assertTrue(check_reference(populated)["ID fields match flash"])
        self.assertEqual(compare(populated, BOOT)["2 KiB candidate"], 2)
        populated[len(FLASH)+0x50] ^= 1
        with self.assertRaisesRegex(ValueError, "ID differs"):
            check_reference(populated)

    def test_known_file_labels(self):
        from unittest.mock import patch
        from check import FIRST_BOOT, SECOND_BOOT, INCOMPLETE, FILE_LABELS
        self.assertEqual(len({FIRST_BOOT, SECOND_BOOT, INCOMPLETE}), 3)
        for expected, label in ((FIRST_BOOT, "ECU1"), (SECOND_BOOT, "ECU2"),
                                (INCOMPLETE, "Incomplete")):
            self.assertIn(label, FILE_LABELS[expected])
        # Match the entire input, not just its shared flash.
        from hashlib import sha256
        with patch.dict(FILE_LABELS, {sha256(BOOT).hexdigest(): "Synthetic"}):
            self.assertEqual(inspect(BOOT)["Exact 328 KiB file match"], "Synthetic")
            self.assertEqual(inspect(BOOT[:-1]+b'\x00')["Exact 328 KiB file match"], "No known baseline")

    def test_edges(self):
        edited = bytearray(BOOT)
        for i in (0x4FFFF, 0x50000, 0x507FF, 0x50800, 0x51FFF):
            edited[i] ^= 1
        self.assertEqual(compare(BOOT, edited),
                         {"Flash export": 1, "2 KiB candidate": 2, "Final 6 KiB": 2})
        self.assertEqual(compare(BOOT, edited[0x50000:0x50800]), {"2 KiB candidate": 2})
        self.assertEqual(compare(BOOT, TAIL[:2048]), {"2 KiB candidate": 0})
        with self.assertRaises(ValueError):
            inspect(edited)

    def test_invalid_length(self):
        for data in (BOOT[:-1], BOOT + b'x', FLASH, TAIL):
            with self.assertRaises(ValueError):
                inspect(data)
            with self.assertRaises(ValueError):
                compare(BOOT, data)


if __name__ == "__main__":
    unittest.main()
