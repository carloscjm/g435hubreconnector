import unittest
from diagnostico import ENTER,STATUS,EXIT,parse,query

def frame(hexdata):
    data=bytes.fromhex(hexdata)
    return b'\x06'+data.ljust(62,b'\xff')+bytes([len(data)])

class Fake:
    def __init__(self,reply=None,fail=None):
        self.sent=[]
        self.reply=reply
        self.fail=fail
    def send(self,cmd):
        self.sent.append(cmd)
        if cmd==self.fail:
            raise OSError('falha simulada')
    def receive(self):
        return self.reply

class Tests(unittest.TestCase):
    def test_fragment(self):
        d=Fake()
        parts=iter([frame("50"),frame("49 0e e3 00 00 00 00 02 00 e3 01")])
        d.receive=lambda: next(parts)
        self.assertIs(query(d),True)
        self.assertEqual(d.sent[-1],EXIT)
    def test_receiver_header(self):
        self.assertIs(parse(frame('0e c3 00 00 00 00 02 00 e3 00')),False)
        self.assertIsNone(parse(frame('01 c0 29 1e 02 00 03 00 0e 81 00')))
        self.assertIs(parse(frame('50 49 0e c2 00 00 00 00 02 00 e3 01')),True)
        self.assertIs(parse(frame('0e c2 00 00 00 00 02 00 e3 00 50 49 01 c0 93 71 02 00 03 00 0e 81 00')),False)
    def test_states(self):
        for data,state in [('02 00 e3 00',False),('50 49 02 00 e3 01',True)]:
            d=Fake(frame(data))
            self.assertIs(query(d),state)
            self.assertEqual(d.sent,[ENTER,STATUS,EXIT])
    def test_invalid(self):
        for data in [b'',frame('02 00 e3 02'),frame('02 00 e0 01')]:
            d=Fake(data)
            self.assertRaises(ValueError,query,d)
            self.assertEqual(d.sent[-1],EXIT)
    def test_no_data(self):
        self.assertIsNone(parse(frame('03 00 0e 81 00')))
        d=Fake(b'\x06'+b'\xff'*63)
        self.assertRaises(TimeoutError,query,d)
        self.assertEqual(d.sent[-1],EXIT)
    def test_errors(self):
        for cmd in [ENTER,STATUS,EXIT]:
            d=Fake(frame('02 00 e3 01'),cmd)
            self.assertRaises(RuntimeError if cmd==EXIT else OSError,query,d)
            self.assertEqual(d.sent[-1],EXIT)

