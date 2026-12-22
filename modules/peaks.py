"""Read peak levels only. No audio samples are recorded."""
from threading import Thread,Event
from time import monotonic
from collections import deque

BROWSERS={"msedge.exe","chrome.exe","firefox.exe","brave.exe","opera.exe","vivaldi.exe","youtube music.exe","ytmdesktop.exe"}

class Peaks:
    def __init__(self):
        self.source=""
        self.playing=False
        self.stop=Event()
        self.samples=deque(maxlen=110)
        self.names=()
        self.state="Aguardando reprodução"
        self.thread=None

    def start(self):
        if self.thread is None:
            self.thread=Thread(target=self.run,daemon=True)
            self.thread.start()

    def run(self):
        from modules.audio import audio_context
        from pycaw.api.endpointvolume import IAudioMeterInformation
        while not self.stop.is_set():
            try:
                with audio_context() as api:
                    self.sample(api,IAudioMeterInformation)
            except Exception:
                self.state="Medidor indisponível"
                self.samples.clear();self.stop.wait(3)

    def sample(self,api,interface):
        meters=[];refresh=0
        while not self.stop.wait(.025):
            if not self.playing:
                self.stop.wait(.18)
                refresh=0
                continue
            if monotonic()>=refresh:
                meters=[]
                for session in api.GetAllSessions():
                    try:
                        name=session.Process.name().lower()
                        meter=session._ctl.QueryInterface(interface)
                        meters.append((name,meter,session.SimpleAudioVolume))
                    except Exception:continue
                self.names=tuple(sorted({x[0] for x in meters}))
                refresh=monotonic()+2
            chosen=self.source
            levels=[0 if volume.GetMute() else float(m.GetPeakValue()) for name,m,volume in meters
                    if (name==chosen if chosen else name in BROWSERS)]
            self.state=("Fonte: "+chosen if chosen else "Áudio do navegador") if levels else "Selecione a fonte de áudio"
            self.samples.append(max(levels,default=0))
