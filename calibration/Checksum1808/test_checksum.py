"""Offline test cases. Includes no edited vehicle file."""
import tempfile
import unittest
from pathlib import Path
import checksum as c

REF = c.read_bin(c.ORIGINAL)

def edit(*changes):
    data = bytearray(REF)
    for pos,value in changes:
        data[pos]=value
    return bytes(data)

class Corrector(unittest.TestCase):
    def checked(self,data,expected):
        out,report = c.calculate(data,REF)
        self.assertEqual(len(out),327680)
        self.assertEqual(sum(out)%65536,expected)
        self.assertEqual(report['checksum'],f'{expected:04X}')
        self.assertEqual(report['inverse'],f'{65535-expected:04X}')
        for p,order in ((0x47F86,'big'),(0x47FB0,'little')):
            self.assertEqual(out[p:p+4],expected.to_bytes(2,order)+(65535-expected).to_bytes(2,order))
        self.assertEqual(out[:0x47F86],data[:0x47F86])
        self.assertEqual(out[0x47F8A:0x47FB0],data[0x47F8A:0x47FB0])
        self.assertEqual(out[0x47FB4:],data[0x47FB4:])
        self.assertEqual(c.calculate(out,REF)[0],out)
        return out,report

    def test_reference(self):
        out,r=self.checked(REF,0x7214)
        self.assertEqual(out,REF)
        self.assertFalse(r['corrected_offsets'])

    def test_increase_decrease(self):
        out,_=self.checked(edit((0x4840e,121)),0x7215)
        self.assertEqual(out[0x47f86:0x47f8a],bytes.fromhex('72 15 8D EA'))
        self.assertEqual(out[0x47fb0:0x47fb4],bytes.fromhex('15 72 EA 8D'))
        self.checked(edit((0x4840e,119)),0x7213)

    def test_equal_sum(self):
        data=edit((0x4840e,119),(0x48410,121))
        out,r=self.checked(data,0x7214)
        self.assertEqual(out,data)
        self.assertEqual(r['calibration_bytes_changed'],2)
        self.assertEqual(r['status'],'already consistent')

    def test_corrupt_mirrors(self):
        for p in c.OFFSETS:
            data=edit((p,REF[p]^128))
            self.assertEqual(self.checked(data,0x7214)[0],REF)
        data=edit(*[(p,0) for p in c.OFFSETS],(0x4840e,121))
        self.checked(data,0x7215)

    def test_rollover(self):
        for value in (0x0000,0xFFFF,0x00FF,0xFF00):
            data=bytearray(REF)
            remaining=(value-0x7214)%65536
            for i in range(0x4840e,0x50000):
                change=min(255-data[i],remaining)
                data[i]+=change
                remaining-=change
                if remaining==0:
                    break
            self.checked(bytes(data),value)

    def test_incompatible(self):
        for pos in (0,0x7fff,0x8000,0x17fff,0x18000,0x47f85,0x47f8a,0x47f96,0x47fb4,0x47fff):
            with self.assertRaises(ValueError):
                c.calculate(edit((pos,REF[pos]^1)),REF)
        for data in (b'',REF[0x4000:],REF+b'!',REF[:c.CAL]+bytes(32768)):
            with self.assertRaises(ValueError):
                c.calculate(data,REF)
        with self.assertRaises(ValueError):
            c.calculate(REF,edit((0x4840e,121)))

    def test_disk(self):
        with tempfile.TemporaryDirectory() as d:
            inp, dest=Path(d)/'input',Path(d)/'output.bin'
            data=edit((0x4840e,121))
            inp.write_bytes(data)
            self.assertTrue(c.run(inp,output=dest)['saved'])
            self.assertEqual(dest.read_bytes(),c.calculate(data,REF)[0])
            for p in (dest,inp):
                with self.assertRaises(FileExistsError):
                    c.run(inp,output=p)
            self.assertEqual(inp.read_bytes(),data)
            self.assertFalse(c.run(dest,output=Path(d)/'third')['saved'])
            self.assertFalse((Path(d)/'third').exists())

if __name__=='__main__':
    unittest.main()
