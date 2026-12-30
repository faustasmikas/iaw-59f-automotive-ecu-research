"""Offline tests. No pySerial, hardware, private logs or calendar clock needed."""
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import patch

import kwp_59f_id as app


START = bytes.fromhex("81 10 F1 81 03")
ID = bytes.fromhex("82 10 F1 21 80 24")
ACK = bytes.fromhex("83 F1 10 C1 EF 8F C3")
# Public fields plus an invented tail. This is not a copy of a raw ID log.
RECORD = (b"55181132   IAW59FHW303\x0018080MZ    \x00\x0059FM3 "
          + bytes.fromhex("0D 07 8F 19 91") + b"synthetic tail")


def reply(payload, explicit=False):
    head = bytes([0x80 if explicit else 0x80 + len(payload), 0xF1, 0x10])
    body = head + (bytes([len(payload)]) if explicit else b"") + payload
    return body + bytes([sum(body) % 256])


ID_REPLY = reply(b"\x61\x80" + RECORD)


class Bench:
    """Provide scheduled receive chunks for each write, in simulated seconds."""
    def __init__(self, *steps):
        self.steps = iter(steps)
        self.clock = 0.0
        self.pending = []
        self.writes = []
        self.clears = []
        self.breaks = []

    def monotonic(self):
        return self.clock

    def sleep(self, duration):
        self.clock += duration

    def reset_input_buffer(self):
        self.clears.append(self.clock)

    def set_break(self, on):
        self.breaks.append((on, self.clock))

    break_condition = property(fset=set_break)

    def write(self, tx):
        self.writes.append(tx)
        self.pending.extend((self.clock + delay, data) for delay, data in next(self.steps))
        return len(tx)

    @property
    def in_waiting(self):
        return sum(len(data) for when, data in self.pending if self.clock >= when)

    def read(self, n):
        if not self.in_waiting:
            self.clock += 0.010
        out = b""
        while self.in_waiting and len(out) < n:
            when, data = self.pending.pop(0)
            take = n - len(out)
            out += data[:take]
            if len(data) > take:
                self.pending.insert(0, (when, data[take:]))
        return out

    def run(self):
        report = {"Exchanges": []}
        with patch.object(app, "time", self):
            report["Result"] = app.identify(self, report)
        return report


class CheckID(unittest.TestCase):
    def test_wire_lengths_and_checksum(self):
        self.assertEqual((app.START, app.ID), (START, ID))
        for frame in (START, ID, ACK, ID_REPLY):
            self.assertEqual(len(frame), 4 + (frame[0] & 63))
            self.assertEqual(sum(frame[:-1]) % 256, frame[-1])
        self.assertEqual(len(RECORD), 61)

    def test_good_exchange_and_delayed_usb(self):
        bench = Bench([(0, START), (0.24, ACK[:3]), (0.27, ACK[3:])],
                      [(0, ID), (0.2, ID_REPLY[:33]), (0.32, ID_REPLY[33:])])
        report = bench.run()
        self.assertEqual(bench.writes, [START, ID])
        self.assertEqual(report["Result"], "project_id")
        self.assertEqual([x[0] for x in bench.breaks], [True, False])
        self.assertAlmostEqual(bench.breaks[1][1] - bench.breaks[0][1], 0.025)
        self.assertEqual([round(x, 3) for x in bench.clears], [0.400, 0.450])
        first, second = report["Exchanges"]
        self.assertEqual(first["OffsetMs"], 450)
        self.assertAlmostEqual(second["OffsetMs"] - first["OffsetMs"] - first["Chunks"][-1]["EndMs"], 60)
        self.assertEqual(second["ID"], app.EXPECTED)
        self.assertAlmostEqual(second["ElapsedMs"] - second["FrameCompleteMs"], 20)
        self.assertEqual(second["RX"], app.hx(ID + ID_REPLY))
        self.assertEqual(app.replay(report, {"Exchanges": []}), "project_id")

    def test_every_split_and_single_bytes(self):
        for start in (True, False):
            data = START + ACK if start else ID + ID_REPLY
            for i in range(1, len(data)):
                split = [(0.01, data[:i]), (0.29, data[i:])]
                steps = (split, [(0, ID_REPLY)]) if start else ([(0, ACK)], split)
                self.assertEqual(Bench(*steps).run()["Result"], "project_id")
        slow = [[(i * 0.004, bytes([b])) for i, b in enumerate(d)]
                for d in (START + ACK, ID + ID_REPLY)]
        self.assertEqual(Bench(*slow).run()["Result"], "project_id")

    def test_failed_starts_never_send_id(self):
        bad = bytes([ACK[-1] ^ 1])
        for data, result in [
                (b"", "silence"), (b"\x00", "zero_only"), (START, "echo_only"),
                (b"\0" + START, "echo_only"), (START[:3], "partial_echo"),
                (START + ACK[:-1], "partial_frame"), (ACK[:-1] + bad, "bad_checksum"),
                (START + START + ACK, "wrong_header"), (ACK + b"\0", "trailing_bytes"),
                (b"\x83\x10\xF1" + ACK[3:], "wrong_header"),
                (bytes.fromhex("83 33 F1 81 28"), "wrong_header"),
                (reply(b"\x7f\x81\x11"), "negative"), (reply(b"\x7f\x21\x11"), "unexpected_payload"),
                (reply(b"\xc1"), "unexpected_payload"), (ID_REPLY, "unexpected_payload"),
                (b"\x80\xf1\x10\x00", "empty_frame"), (bytes(300), "overflow")]:
            with self.subTest(result=result):
                bench = Bench([(0, data)] if data else [])
                report = bench.run()
                self.assertEqual(report["Result"], result)
                self.assertEqual(bench.writes, [START])
                self.assertEqual(report["Exchanges"][0]["RX"], app.hx(data[:app.LIMIT + 1]))

    def test_failures_after_valid_start(self):
        for raw, status in [(b"", "silence"), (ID, "echo_only"), (ID_REPLY[:-1], "partial_frame"),
                            (reply(b"\x7F\x21\x22"), "negative"), (b"\x00" + ID_REPLY, "wrong_header"),
                            (reply(b"\x61\x80" + bytes(59)), "unexpected_payload"),
                            (reply(b"\x61\x80" + bytes(61)), "invalid_id_fields"),
                            (reply(b"\x61\x80" + RECORD.replace(b"1808", b"1812")), "different_id")]:
            bench = Bench([(0, ACK)], [(0, raw)])
            self.assertEqual(bench.run()["Result"], status)
            self.assertEqual(bench.writes, [START, ID])

    def test_late_noise_and_timeout(self):
        late = Bench([(0, ACK), (0.030, b"\0")])
        self.assertEqual(late.run()["Result"], "trailing_bytes")
        self.assertEqual(late.writes, [START])
        late = Bench([(0, ACK)], [(0, ID_REPLY), (0.010, b"\0")])
        self.assertEqual(late.run()["Result"], "trailing_bytes")
        slow = Bench([(0, START), (0.84, ACK[:4]), (1.01, ACK[4:])])
        self.assertEqual(slow.run()["Result"], "partial_frame")
        self.assertEqual(slow.writes, [START])

    def test_explicit_length_and_wake_noise(self):
        first = b"\0\0" + START + reply(ACK[3:-1], True)
        second = reply(ID_REPLY[3:-1], True)
        report = Bench([(0, first)], [(0, second)]).run()
        self.assertEqual(report["Result"], "project_id")
        self.assertEqual(report["Exchanges"][0]["LeadingZeros"], 2)
        self.assertFalse(report["Exchanges"][1]["Echo"])

    def test_replay_checks_bytes_and_never_opens_port(self):
        trace = {"Trace": ["TX " + app.hx(START), "RX " + app.hx(START + ACK),
                           "TX " + app.hx(ID), "RX " + app.hx(ID + ID_REPLY)]}
        with tempfile.TemporaryDirectory() as folder, patch.object(app, "live") as live:
            log = Path(folder) / "probe.json"
            for value, code in [(trace, 0), ({"Events": [{"ID": trace}]}, 0),
                                ({"Exchanges": [{"TX": app.hx(START), "RX": "00",
                                                 "Status": "start_ok"}]}, 1),
                                ({"Trace": ["TX 83 33 F1 81 28", "RX 00"]}, 1),
                                ({"Trace": trace["Trace"][:2]}, 1), ({"Trace": ["TX 81"]}, 2),
                                ({"Exchanges": [{"Echo": True}]}, 2), ({"Result": "project_id"}, 2)]:
                log.write_text(json.dumps(value), encoding="utf-8-sig")
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    self.assertEqual(app.main(["--replay", str(log)]), code)
            live.assert_not_called()

    def test_request_guard_and_release_break(self):
        bench = Bench()
        for request in (ID, bytes.fromhex("83 33 F1 81 28")):
            with self.assertRaises(ValueError):
                app.exchange(bench, {"Exchanges": []}, request, 0)
        with self.assertRaises(ValueError):
            app.exchange(bench, {"Exchanges": [{"Status": "silence"}]}, START, 0)
        self.assertFalse(bench.writes)
        with patch.object(bench, "sleep", side_effect=[None, KeyboardInterrupt]):
            with self.assertRaises(KeyboardInterrupt):
                bench.run()
        self.assertEqual([x[0] for x in bench.breaks], [True, False])

    def test_failed_checks_preserve_separate_logs(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(app, "live") as fake:
            fake.side_effect = [OSError("test port error"), KeyboardInterrupt]
            old = os.getcwd()
            try:
                os.chdir(folder)
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    for _ in range(2):
                        self.assertEqual(app.main(["--port", "COM3"]), 1)
                    for args in (["--port", "COM3", "--mode", "all"], ["--port", "COM3", "--replay", "file"],
                                 ["--port", "invalid"], []):
                        with self.assertRaises(SystemExit):
                            app.main(args)
                self.assertEqual(fake.call_count, 2)
                logs = list(Path(".").glob("59F-kwp-id-*.json"))
                self.assertEqual(len(logs), 2)
                self.assertEqual({json.loads(p.read_bytes())["Result"] for p in logs},
                                 {"serial_error", "interrupted"})
            finally:
                os.chdir(old)


if __name__ == "__main__":
    unittest.main()
