"""Read-only checks for PC Dashboard 0.9.1."""
import time,asyncio,sys
from modules import audio,bluetooth,hardware,network,music,notifications
from pathlib import Path

def check(name,fn):
    try:
        value=fn()
        print(name,":",value if value is not None else "sem leitura")
    except Exception as exc:
        print(name,": indisponivel",type(exc).__name__,getattr(exc,"winerror",""))

def bt():
    groups=asyncio.run(asyncio.wait_for(bluetooth.snapshot(),12))
    devices=[d for g in groups for d in g["devices"] if d["connected"]]
    return f"{len(devices)} conectados, {sum(d['battery'] is not None for d in devices)} com bateria informada"

def run():
    print("PC Dashboard 0.9.1 | Python",sys.version.split()[0])
    check("CPU (%)",lambda:hardware.snapshot()["cpu_percent"])
    import psutil
    ram=psutil.virtual_memory()
    print(f"RAM: {ram.percent}% | {ram.available/1024**3:.2f} GB livres de {ram.total/1024**3:.2f} GB")
    groups={}
    for p in psutil.process_iter(["name","memory_info"]):
        try:
            name=p.info["name"];mem=p.info["memory_info"]
            if mem:groups[name]=groups.get(name,0)+mem.rss
        except (psutil.Error,AttributeError):continue
    print("Maior uso de RAM por nome (RSS aproximado, pode contar memoria compartilhada):")
    for name,mem in sorted(groups.items(),key=lambda pair:pair[1],reverse=True)[:5]:
        print(f"  {name}: {mem/1024**2:.0f} MB")
    check("Rede",lambda:network.snapshot()["adapter"])
    check("Saidas ativas",lambda:len(audio.outputs()))
    check("Microfone",lambda:"silenciado" if audio.microphone() else "ativo")
    check("Sessoes de audio",lambda:len(audio.snapshot().get("sessions",[])))
    check("Bluetooth",bt)
    check("Midia",lambda:len(asyncio.run(asyncio.wait_for(music.snapshot(),10))["sessions"]))
    check("Notificacoes",lambda:asyncio.run(asyncio.wait_for(notifications.snapshot(),10))["access"])
    time.sleep(1)
    check("GPU (%)",lambda:hardware.snapshot()["gpu"])
    check("Temperaturas (°C)",lambda:hardware.temperatures() or "sensores nao disponiveis")
    print("Extensao preparada:",Path("data/WhatsApp-Painel/manifest.json").is_file())

if __name__=="__main__":run()
