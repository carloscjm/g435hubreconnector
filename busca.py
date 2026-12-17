"""Busca experimental, sem gravação de nomes ou endereços.
https://gist.github.com/endes0/e802a8a35fdf1fc27abf5db21e3a396b
"""
from diagnostico import Device, discover, ENTER, EXIT, SCAN_ON, SCAN_OFF, close
import sys
import time

def payload(raw):
    if len(raw)!=64 or raw[0]!=6:
        raise ValueError("Resposta incompleta")
    if raw[1:]==b'\xff'*63 or not raw[-1]:
        return b''
    if raw[-1]>62:
        raise ValueError("Comprimento inválido")
    return raw[1:1+raw[-1]]

def scan(dev, seconds=10, *, in_session=False):
    stream=bytearray()
    count=0
    try:
        if not in_session:
            dev.send(ENTER)
        try:
            dev.send(SCAN_ON)
            deadline=time.monotonic()+seconds
            while time.monotonic()<deadline:
                time.sleep(.045)
                part=payload(dev.receive())
                if part:
                    count+=1
                    stream.extend(part)
        finally:
            dev.send(SCAN_OFF)
    finally:
        try:
            if not in_session:
                dev.send(EXIT)
        except Exception as exc:
            raise RuntimeError("Saída não confirmada. Reconecte o USB.") from exc
    return count,bytes(stream)

def summary(count,data):
    print("Relatórios com dados:",count,"Bytes:",len(data))
    print("Confirmações de comando:",data.count(bytes.fromhex('03 00 0e 84 00')))
    found=b'G435' in data.upper() or 'G435'.encode('utf-16-le') in data.upper()
    print("Nome G435 detectado." if found else "Nome G435 ausente. Resultado inconclusivo.")
    return found

def main():
    if sys.argv[1:]!=['--buscar']:
        sys.exit("Para uma busca de 10 segundos, use --buscar")
    dev=Device(discover())
    try:
        count,data=scan(dev)
    finally:
        close(dev.h)
    print("Fim da busca e saída de manutenção confirmados pela interface USB.")
    summary(count,data)

if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,RuntimeError) as exc:
        sys.exit("Inconclusivo. "+str(exc))
