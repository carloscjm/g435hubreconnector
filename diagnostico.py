"""Diagnóstico local G435 (046d:0acb), Windows, Python 3.10+ sem dependências.
Referência independente https://github.com/deddroid/logitech-g435-battery/blob/main/docs/PROTOCOL.md
"""
import ctypes as c
from ctypes import wintypes as w
import sys
import time

K = c.WinDLL("kernel32", use_last_error=True)
H = c.WinDLL("hid", use_last_error=True)
CM = c.WinDLL("cfgmgr32", use_last_error=True)
P, D, B = c.c_void_p, w.DWORD, w.BOOL
def api(lib, name, ret, *args):
    f = getattr(lib, name)
    f.restype, f.argtypes = ret, args
    return f

create = api(K,'CreateFileW',P,w.LPCWSTR,D,D,P,D,D,P)
close = api(K,'CloseHandle',B,P)
event = api(K,'CreateEventW',P,P,B,B,w.LPCWSTR)
read = api(K,'ReadFile',B,P,P,D,P,P)
wait = api(K,'WaitForSingleObject',D,P,D)
cancel = api(K,'CancelIoEx',B,P,P)
result = api(K,'GetOverlappedResult',B,P,P,P,B)
get_data = api(H,'HidD_GetPreparsedData',c.c_ubyte,P,P)
free_data = api(H,'HidD_FreePreparsedData',c.c_ubyte,P)
caps = api(H,'HidP_GetCaps',D,P,P)
output = api(H,'HidD_SetOutputReport',c.c_ubyte,P,P,D)
feature = api(H,'HidD_GetFeature',c.c_ubyte,P,P,D)
get_guid = api(H,'HidD_GetHidGuid',None,P)
size = api(CM,'CM_Get_Device_Interface_List_SizeW',D,P,P,P,D)
paths = api(CM,'CM_Get_Device_Interface_ListW',D,P,P,P,D,D)

class Overlap(c.Structure):
    _fields_ = [('internal',P),('high',P),('offset',c.c_uint64),('event',P)]

def check(ok):
    if not ok:
        raise c.WinError(c.get_last_error())

def handle(path, access=0):
    h = create(path, access, 3, None, 3, 0x40000000, None)
    check(h != P(-1).value)
    return h

def discover():
    guid, n = c.create_string_buffer(16), D()
    get_guid(guid)
    if size(c.byref(n),guid,None,0):
        raise RuntimeError("Falha ao enumerar HID")
    buf = c.create_unicode_buffer(n.value)
    if paths(guid,None,buf,n,0):
        raise RuntimeError("Lista USB mudou. Tente novamente.")
    matches = []
    for path in buf[:].split('\0'):
        if not path.lower().startswith(r'\\?\hid#vid_046d&pid_0acb&mi_03&col'):
            continue
        h = handle(path)
        try:
            data, info = P(), (c.c_ushort*32)()
            check(get_data(h,c.byref(data)))
            try:
                if caps(data,info) != 0x110000:
                    raise RuntimeError("Descritor HID inválido")
            finally:
                free_data(data)
            print("Página %04X, entrada %d, saída %d, recurso %d" % tuple(info[1:5]))
            if info[1:5] == [0xffc0,8,515,64]:
                matches.append(path)
        finally:
            close(h)
    if len(matches) != 1:
        raise RuntimeError("Esperava um único G435 compatível. Nenhum comando enviado.")
    return matches[0]

ENTER = bytes.fromhex('06 01 03')
STATUS = bytes.fromhex('06 04 03 06 00 50 41 0e 01 01 e3')
EXIT = bytes.fromhex('06 08 03')
SCAN_ON = bytes.fromhex('06 04 03 07 00 50 41 0e 04 02 f0 01')
SCAN_OFF = bytes.fromhex('06 04 03 07 00 50 41 0e 04 02 f0 00')

class Device:
    def __init__(self,path):
        self.h = handle(path, 0xc0000000)

    def send(self,packet):
        if packet not in (ENTER,STATUS,EXIT,SCAN_ON,SCAN_OFF):
            raise ValueError("Comando bloqueado")
        self._transfer(packet)

    def _transfer(self,packet):
        ov, msg, count = Overlap(), c.create_string_buffer(8), D()
        ov.event = event(None,True,False,None)
        check(ov.event)
        pending = False
        try:
            if not read(self.h,msg,8,None,c.byref(ov)):
                check(c.get_last_error() == 997)
                pending = True
            check(output(self.h,c.create_string_buffer(packet,515),515))
            if wait(ov.event,1000) != 0:
                raise TimeoutError("Sem confirmação HID")
            check(result(self.h,c.byref(ov),c.byref(count),False))
            pending = False
            if count.value < 2 or msg.raw[:2] != b'\x06\x5a':
                raise RuntimeError("Confirmação inesperada " + msg.raw.hex(' '))
        finally:
            if pending:
                cancel(self.h,c.byref(ov))
                result(self.h,c.byref(ov),c.byref(count),True)
            close(ov.event)

    def receive(self):
        buf = c.create_string_buffer(b'\x06',64)
        check(feature(self.h,buf,64))
        return buf.raw

def parse(raw):
    if len(raw)!=64 or raw[0]!=6:
        raise ValueError("Resposta incompleta")
    if raw[1:] == b'\xff'*63 or raw[-1]==0:
        return None
    if raw[-1]>62:
        raise ValueError("Tamanho inesperado")
    data = raw[1:1+raw[-1]].removeprefix(b'PI')
    # O receptor pode agrupar a resposta E3 e a confirmação no mesmo relatório.
    if b'PI' in data and len(data)>11:
        states=[parse_payload(p) for p in data.split(b'PI')]
        values={x for x in states if x is not None}
        if len(values)>1:
            raise ValueError("Estados conflitantes")
        return next(iter(values),None)
    return parse_payload(data)

def parse_payload(data):
    if len(data)==11 and data[:2]==b'\x01\xc0' and data[6:9]==bytes.fromhex('03 00 0e') and data[9] in (129,132,133) and data[10]==0:
        return None
    if len(data)==10 and data[0]==14 and data[1]&0x80 and data[2:6]==bytes(4):
        data=data[6:]
    if data == bytes.fromhex('03 00 0e 81 00'):
        return None
    if data in (b'\x02\x00\xe3\x00',b'\x02\x00\xe3\x01'):
        return bool(data[-1])
    raise ValueError("Resposta não reconhecida " + data.hex(' '))

def query(dev, *, in_session=False):
    try:
        if not in_session:
            dev.send(ENTER)
        dev.send(STATUS)
        stream=bytearray()
        for _ in range(12):
            time.sleep(.035)
            raw=dev.receive()
            if len(raw)!=64 or raw[0]!=6:
                raise ValueError("Resposta incompleta")
            if raw[1:]==b'\xff'*63 or not raw[-1]:
                continue
            if raw[-1]>62:
                raise ValueError("Tamanho inesperado")
            stream.extend(raw[1:1+raw[-1]])
            try:
                state=parse(raw)
            except ValueError:
                import re
                frames=re.findall(rb'(?:^|PI)\x0e[\x80-\xff]\x00{4}\x02\x00\xe3([\x00\x01])',stream)
                if not frames:
                    continue
                if len(set(frames))!=1:
                    raise ValueError("Respostas conflitantes")
                state=frames[0]==b'\x01'
            if state is not None:
                return state
        if stream:
            raise ValueError("Sem resposta de conexão válida")
        raise TimeoutError("Sem resposta de conexão")
    finally:
        try:
            if not in_session:
                dev.send(EXIT)
        except Exception as e:
            raise RuntimeError("Saída não confirmada. Reconecte o USB. " + str(e)) from e

def main():
    args=sys.argv[1:]
    if args not in ([],['--consultar']):
        raise ValueError('Use sem argumentos para identificar ou --consultar para testar.')
    path=discover()
    print("G435 046D:0ACB identificado.")
    if args:
        dev=Device(path)
        try:
            state=query(dev)
        finally:
            close(dev.h)
        print("Saída do modo de manutenção confirmada.")
        print("LIGHTSPEED conectado." if state else "LIGHTSPEED sem conexão no momento da consulta.")

if __name__=='__main__':
    try:
        main()
    except (OSError,RuntimeError,ValueError) as exc:
        sys.exit("Inconclusivo. "+str(exc))

