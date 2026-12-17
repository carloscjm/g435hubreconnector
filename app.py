"""Utilitário pessoal para Windows. Nenhum comando USB ao abrir a janela."""
import ctypes as c
import queue
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from diagnostico import discover, Device, query, close
from parear import pair, identify, packet
from busca import scan

BG, TEXT, SOFT, CYAN = "#102033", "#f1f6fa", "#bed0e0", "#59e4ef"
RESULTS = {
    "connected": "Seu G435 já está conectado. Nenhuma alteração foi necessária.",
    "paired": "Pareamento concluído. Conexão LIGHTSPEED confirmada.",
    "offline": "Sem conexão. Coloque o fone em ciano rápido e tente parear novamente."
}

def execute(repair, report):
    report("Identificando o receptor USB…")
    dev = Device(discover())
    try:
        if isinstance(repair,bytes):
            return pair(dev, repair, report)
        if repair:
            if query(dev):
                return "connected"
            report("Buscando um único G435 compatível…")
            return identify(scan(dev,6)[1])
        return "connected" if query(dev) else "offline"
    finally:
        close(dev.h)

def run():
    root=tk.Tk()
    testing=sys.argv[1:]==["--autoteste"]
    if testing:
        root.withdraw()
    root.title("G435  •  Reparo LIGHTSPEED")
    root.configure(bg=BG)
    root.resizable(False,False)
    scale=root.winfo_fpixels("1i")/96
    width=int(470*scale)
    pad=int(26*scale)
    frame=tk.Frame(root,bg=BG,padx=pad,pady=pad)
    frame.pack()
    def label(text,size=11,color=TEXT,bold=False,gap=6):
        w=tk.Label(frame,text=text,bg=BG,fg=color,justify="left",anchor="w",
                   font=("Segoe UI",size,"bold" if bold else "normal"),wraplength=width)
        w.pack(fill="x",pady=(0,int(gap*scale)))
        return w
    label("G435    /    LIGHTSPEED",10,CYAN,True)
    label("Reconectar o fone",20,TEXT,True,10)
    label("1.  Conecte o receptor USB original e ligue o fone.")
    label("2.  Para parear, com a luz em ciano lento, segure POWER + MUTE por cerca de 10 segundos. Solte quando piscar rápido.")
    label("3.  Deixe o fone perto do receptor e clique em Parear.",gap=14)
    label("Uso pessoal • Ferramenta não oficial",10,SOFT,True,3)
    label("Pode interromper o áudio por alguns segundos. Não use durante uma atualização de firmware.",10,SOFT,False,15)
    bar=ttk.Progressbar(frame,length=width,mode="indeterminate")
    bar.pack(fill="x")
    status=label("Pronto para verificar ou parear.",11,CYAN,True,10)
    status.configure(height=3)
    row=tk.Frame(frame,bg=BG)
    row.pack(fill="x")
    events=queue.Queue()
    busy=False
    def work(repair):
        try:
            state=execute(repair,lambda msg: events.put(("progress",msg)))
            if isinstance(state,bytes):
                events.put(("confirm",state))
            else:
                events.put((state,RESULTS[state]))
        except Exception as exc:
            text=str(exc)
            if "único G435" in text:
                text="Conecte apenas um receptor G435 compatível (046D:0ACB)."
            elif "Anúncio" in text or "esperado" in text:
                text="Não identifiquei seu G435 com segurança. Confira o ciano rápido e tente de novo."
            elif isinstance(exc,OSError):
                text="Falha de comunicação. Feche outros utilitários e reconecte o receptor USB."
            events.put(("error",text))
    def poll():
        nonlocal busy
        while not events.empty():
            kind,msg=events.get()
            if kind=="confirm":
                bar.stop()
                status.config(text="Confira o endereço do fone encontrado.")
                if messagebox.askyesno("Confirmar G435",
                        f"G435 Bluetooth Gaming Headset\n{msg.hex(':').upper()}\n\n"
                        "Este é o seu fone? Parear pode substituir o vínculo do receptor.",
                        default="no",parent=root):
                    busy=False
                    start(msg)
                    return
                kind,msg="cancel","Cancelado. Nenhum pedido de pareamento foi enviado."
            status.config(text=msg,fg="#ffd49b" if kind in ("error","offline") else CYAN)
            if kind!="progress":
                busy=False
                bar.stop()
                for b in buttons:
                    b.config(state="normal")
                return
        root.after(100,poll)
    def start(repair):
        nonlocal busy
        if busy:
            return
        busy=True
        for b in buttons:
            b.config(state="disabled")
        bar.start(16)
        threading.Thread(target=work,args=(repair,)).start()
        root.after(100,poll)
    buttons=[]
    for repair,title in [(False,"Verificar conexão"),(True,"Parear meu G435")]:
        b=tk.Button(row,text=title,command=lambda r=repair:start(r),
                    font=("Segoe UI",11,"bold"),relief="flat",cursor="hand2",
                    bg=CYAN if repair else "#28415b",fg=BG if repair else TEXT,
                    padx=10,pady=9)
        b.pack(side="left",fill="x",expand=True,padx=(8 if repair else 0,0))
        buttons.append(b)
    root.protocol("WM_DELETE_WINDOW",lambda: root.bell() if busy else root.destroy())
    if testing:
        root.update_idletasks()
        assert len(buttons)==2 and len(packet(bytes.fromhex('405899112233')))==19
        assert root.winfo_reqwidth()>300 and root.winfo_reqheight()>250
        root.destroy()
        return
    root.mainloop()

if __name__=="__main__":
    kernel=c.WinDLL("kernel32",use_last_error=True)
    mutex=kernel.CreateMutexW
    mutex.argtypes=[c.c_void_p,c.c_int,c.c_wchar_p]
    mutex.restype=c.c_void_p
    lock=mutex(None,False,r"Local\G435Reparo154c")
    if not lock or c.get_last_error()==183:
        messagebox.showinfo("G435","Feche a outra janela do reparo antes de abrir esta.")
    else:
        try:
            run()
        finally:
            close(lock)
