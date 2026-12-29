"""Negative controls for the Lab 0.8.1 evidence checker. Uses in-memory copies."""
import json
import unittest

from check_lab081_bench import CASES, DATA, analyze, check_report, decode, nominal_decode


class Pin7Checks(unittest.TestCase):
    def test_bad_waveforms_and_rates(self):
        for rate in CASES:
            with self.subTest(rate=rate):
                rows = (DATA / f"pin7-{rate}-1.txt").read_text().splitlines()
                other = 62000 if rate == 38400 else 38400
                with self.assertRaisesRegex(ValueError, "timebase"):
                    analyze(rows, other)
                with self.assertRaisesRegex(ValueError, "samples"):
                    analyze(rows[:-1], rate)
                v = list(map(float, rows[5:]))
                bit, edges, _ = decode(v, 6.7)
                for wrong in (34000, other):
                    with self.assertRaisesRegex(ValueError, "Nominal"):
                        nominal_decode(v, edges[0], 400e6 / CASES[rate][1] / wrong, 6.7)
                # Flip a start bit in the suffix without altering the preamble.
                v[round(edges[0] + bit * 210.5)] = 12.0
                with self.assertRaisesRegex(ValueError, "Bad framing"):
                    decode(v, 6.7)

    def test_bad_report(self):
        report = json.loads((DATA / "echo-62000-1.json").read_text())
        report["Steps"][0]["MatchedPrefix"] -= 1
        with self.assertRaisesRegex(ValueError, "counts"):
            check_report(report, 62000, 82)


if __name__ == "__main__":
    unittest.main()
