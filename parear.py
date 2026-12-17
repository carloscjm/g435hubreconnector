"""Pareamento experimental G435 HDT647. O endereço esperado é obrigatório."""
import sys,time
from busca import scan,payload
from diagnostico import Device,ENTER,EXIT,close,discover,query

def identify(data,expected=None):
    hits=[]
    for p in data.split(b'PI'):
        if b'G435' not in p.upper():
            continue
        if not (len(p)>=51 and p[0]==14 and p[6:9]==b'\x39\x00\xf0'
                and p[22:].split(b'\0')[0]==b'G435 Bluetooth Gaming Headset'):
            raise ValueError('Anúncio ambíguo')
        hits.append(p[9:15][::-1])
    if (len(hits)<2 or len(set(hits))!=1 or
            (expected is not None and hits[0]!=expected) or
            not hits[0].startswith(bytes.fromhex('405899'))):
        raise ValueError('G435 esperado não confirmado de forma exclusiva. Nenhum vínculo solicitado.')
    return hits[0]

def packet(addr):
    if len(addr)!=6 or addr[:3]!=bytes.fromhex('405899'):
        raise ValueError('Endereço inválido')
    # AWToolLIB2: mode=0, profile_flag=0xff, bd_addr na ordem do anúncio.
    return bytes.fromhex('06 04 03 0e 00 50 41 0e 05 09 e5 00 ff')+addr[::-1]

def pair(d,expected,progress=None):
    notify=progress or (lambda message: None)
    notify('Verificando a conexão LIGHTSPEED…')
    if query(d):
        print('Já conectado, sem alteração.')
        return 'connected'
    try:
        d.send(ENTER)
        notify('Procurando seu G435… Mantenha o fone próximo ao receptor.')
        _,data=scan(d,6,in_session=True)
        cmd=packet(identify(data,expected))
        print('G435 confirmado. Solicitando conexão uma vez.')
        notify('G435 encontrado. Estabelecendo a conexão…')
        d._transfer(cmd)
        for attempt in range(5):
            for _ in range(24):
                time.sleep(.08)
                for p in payload(d.receive()).split(b'PI'):
                    if len(p)==11 and p[6:10]==bytes.fromhex('03 00 0e 85'):
                        print('Resultado E5:',p[10])
                    if len(p)>=10 and p[8]==0xe5:
                        print('Evento E5:',p[9])
            state=query(d,in_session=True)
            print('Durante a sessão',attempt+1,state)
            if state:
                time.sleep(1)
                if query(d,in_session=True):
                    break
    finally:
        d.send(EXIT)
    print('Saída confirmada.')
    time.sleep(1)
    notify('Conferindo se o vínculo permaneceu ativo…')
    active=query(d)
    print('Conexão ativa:',active)
    return 'paired' if active else 'offline'

if __name__=='__main__':
    if len(sys.argv)!=3 or sys.argv[1]!='--parear':
        sys.exit('Informe --parear e o endereço do G435 verificado.')
    dev=Device(discover())
    try:
        pair(dev,bytes.fromhex(sys.argv[2]))
    finally:
        close(dev.h)
