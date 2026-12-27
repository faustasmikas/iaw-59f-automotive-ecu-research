import unittest
from bench import analyze, demo
import numpy as np
class Test(unittest.TestCase):
    def setUp(self):
        self.x,self.a=demo(2000000,3000,70)
    def decode(self,**kwargs):
        return analyze(self.x,2000000,3000,**kwargs)
    def test_polarity(self):
        self.x ^= 136
        d=self.decode(inj_low=True,coil_low=True)
        self.assertAlmostEqual(d['advance_deg_btdc'],self.a,places=2)
        self.assertAlmostEqual(d['inj_pulse_ms'],3.28)
    def test_missing(self):
        self.x[160000:240000] &= 119
        d=self.decode()
        self.assertIn('missing_injection',d['flags'])
        self.assertIn('check_spark_count',d['flags'])
    def test_marker(self):
        self.x[160000:240000] &= 254
        with self.assertRaises(ValueError):self.decode()
    def test_split(self):
        for i in range(1,14):
            self.x[i*80000+42000:i*80000+44000] |= 8
        d=self.decode()
        self.assertEqual(d['inj_pulses_per_720'],2)
        self.assertAlmostEqual(d['inj_total_ms_per_720'],4.28)
    def test_rollover(self):
        self.x=np.roll(self.x,10000)
        d=self.decode(offset=2)
        self.assertAlmostEqual(d['advance_deg_btdc'],self.a+2,places=2)
    def test_no_driver(self):
        self.x &= 1
        self.assertIn('check_spark_count',self.decode()['flags'])
if __name__=='__main__':unittest.main()
