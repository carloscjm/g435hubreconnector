import unittest
from unittest.mock import patch
from busca import scan, summary, ENTER, EXIT, SCAN_ON, SCAN_OFF
from test_diagnostico import Fake,frame

class Search(unittest.TestCase):
    def test_scan(self):
        d=Fake(frame('47 34 33 35'))
        with patch('busca.time.monotonic',side_effect=[0,1,11]):
            self.assertEqual(scan(d),(1,b'G435'))
        self.assertEqual(d.sent,[ENTER,SCAN_ON,SCAN_OFF,EXIT])
    def test_failure(self):
        for cmd in [SCAN_ON,SCAN_OFF,EXIT]:
            d=Fake(None,cmd)
            self.assertRaises((RuntimeError,OSError),scan,d,0)
            self.assertEqual(d.sent[-2:],[SCAN_OFF,EXIT])
    def test_invalid(self):
        d=Fake(b'')
        self.assertRaises(ValueError,scan,d)
        self.assertEqual(d.sent[-2:],[SCAN_OFF,EXIT])
    @patch('builtins.print')
    def test_name(self,_):
        self.assertFalse(summary(1,b'G433'))
        self.assertTrue(summary(1,b'Logitech G435'))
