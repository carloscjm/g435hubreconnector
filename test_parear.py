import unittest
from parear import identify,packet

class Pair(unittest.TestCase):
    def test_address(self):
        a=bytes.fromhex('405899112233')
        p=bytes.fromhex('0e d0 00 00 00 00 39 00 f0')+a[::-1]+bytes(7)+b'G435 Bluetooth Gaming Headset'+bytes(13)
        self.assertEqual(identify(p+b'PI'+p,a),a)
        self.assertEqual(identify(p+b'PI'+p),a)
        self.assertRaises(ValueError,identify,p)
        self.assertRaises(ValueError,identify,p+b'PI'+p.replace(a[::-1],bytes(6)))
        self.assertRaises(ValueError,identify,p+b'PI'+p,bytes.fromhex('405899112234'))
        self.assertRaises(ValueError,identify,p,a)
        self.assertRaises(ValueError,identify,p+b'PI'+p.replace(a[::-1],bytes(6)),a)
        self.assertEqual(packet(a),bytes.fromhex('06 04 03 0e 00 50 41 0e 05 09 e5 00 ff 33 22 11 99 58 40'))
        self.assertEqual(packet(a)[3],len(packet(a))-5)
        self.assertRaises(ValueError,packet,bytes(6))

    def test_poll_without_exiting(self):
        from unittest.mock import patch, Mock
        from parear import pair
        from diagnostico import ENTER, EXIT
        addr=bytes.fromhex('405899112233')
        dev=Mock()
        dev.receive.return_value=b'\x06'+b'\xff'*63
        with patch('parear.scan',return_value=(2,b'')), patch('parear.identify',return_value=addr), patch('parear.query',side_effect=[False,False,True,True,True]) as q, patch('parear.time.sleep'), patch('builtins.print'):
            pair(dev,addr)
        dev._transfer.assert_called_once_with(packet(addr))
        self.assertEqual([x.args[0] for x in dev.send.call_args_list],[ENTER,EXIT])
        self.assertEqual([x.kwargs.get('in_session',False) for x in q.call_args_list],[False,True,True,True,False])
