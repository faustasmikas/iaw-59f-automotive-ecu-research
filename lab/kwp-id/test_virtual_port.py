"""Optional Linux integration check with pySerial 3.5 and a local pseudo-terminal."""
import os
import select
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from importlib.util import find_spec

import kwp_59f_id as app
from test_kwp_59f_id import ACK, ID, ID_REPLY, START


@unittest.skipUnless(sys.platform == "linux" and find_spec("serial"), "requires Linux and pySerial")
class VirtualPort(unittest.TestCase):
    def exercise(self, start_answer, expected, positive=False):
        master, slave = os.openpty()
        report = {"Exchanges": []}

        def receive(wanted):
            wire = b""
            while len(wire) < len(wanted):
                self.assertTrue(select.select([master], [], [], 2)[0], "no request")
                wire += os.read(master, 512)
            self.assertEqual(wire, wanted)

        try:
            with ThreadPoolExecutor(max_workers=1) as pool:
                task = pool.submit(app.live, os.ttyname(slave), report)
                receive(START)
                if start_answer:
                    os.write(master, start_answer)
                if positive:
                    time.sleep(0.18)
                    os.write(master, ACK)
                    receive(ID)
                    os.write(master, ID)
                    time.sleep(0.20)
                    os.write(master, ID_REPLY[:44])
                    time.sleep(0.11)
                    os.write(master, ID_REPLY[44:])
                self.assertEqual(task.result(timeout=3), expected)
                self.assertFalse(select.select([master], [], [], 0)[0], "extra transmission")
                self.assertEqual(len(report["Exchanges"]), 2 if positive else 1)
                self.assertEqual(app.replay(report, {"Exchanges": []}), expected)
        finally:
            os.close(slave)
            os.close(master)

    def test_fragmented_reply(self):
        self.exercise(START, "project_id", True)

    def test_zero_only(self):
        self.exercise(b"\x00", "zero_only")

    def test_echo_only(self):
        self.exercise(START, "echo_only")

    def test_silence(self):
        self.exercise(b"", "silence")


if __name__ == "__main__":
    unittest.main()
