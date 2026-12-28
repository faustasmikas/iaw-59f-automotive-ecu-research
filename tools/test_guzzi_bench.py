"""Small public fixtures for the PF1C log checker. No hardware needed."""
import unittest

from check_guzzi_bench import HEX, check_public, check_reader_log, pairs


def log(*frames):
    lines = []
    for i, frame in enumerate(frames):
        direction = "Rx" if i % 2 else "Tx"
        lines.extend(f"5AM  123ms {direction}: 0x{v:02X}" for v in HEX(frame))
    return "\r\n".join(lines).encode()


class MonitorTest(unittest.TestCase):
    def test_short(self):
        raw = log("02 21 3C 5F", "04 61 3C 00 86 27", "02 21 36 59", "03 7F 21 12 B5")
        self.assertEqual(list(pairs(raw)), [(HEX("21 3C"), HEX("61 3C 00 86")),
                                            (HEX("21 36"), HEX("7F 21 12"))])

    def test_addressed_and_explicit(self):
        raw = log("81 10 F1 81 03", "83 F1 10 C1 EF 8F C3",
                  "87 10 01 83 03 00 FF 00 FF 00 1C", "80 01 10 02 C3 03 59")
        self.assertEqual([b for a, b in pairs(raw)], [HEX("C1 EF 8F"), HEX("C3 03")])

    def test_reject(self):
        for raw in [log("02 21 3C 5F"), log("02 21 3C 5F", "04 61 3C 00 86 28"),
                    log("02 21 3C 5F", "05 61 3C 00 86 28"),
                    log("81 10 F1 81 03", "83 10 F1 C1 EF 8F C3"),
                    log("02 21 36 59", "03 7F 22 12 B6"), b"unrelated"]:
            with self.assertRaises(ValueError):
                list(pairs(raw))

    def test_reader_milestones(self):
        session = [b"Fast init", b"Init Ok", b"Hardware: IAW59FHW303",
                   b"Diagnostic 2 started", b"Baudrate switched", b"Login Ok"]
        self.assertEqual(check_reader_log([b"Fast init"] + session), b"Fast init")
        self.assertEqual(check_reader_log([b"Slow init"] + session[1:]), b"Slow init")
        for bad in (session[1:], session[:-1], session + [b"later event"],
                    session[:3] + [b"IAW59M detected"] + session[3:],
                    session[:3] + [session[4], session[3], session[5]]):
            with self.assertRaises(ValueError):
                check_reader_log(bad)

    def test_summary(self):
        self.assertEqual(len(check_public()), 75)


if __name__ == "__main__":
    unittest.main()
