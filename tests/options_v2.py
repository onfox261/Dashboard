import os
os.environ["QT_QPA_PLATFORM"]="offscreen"
from tests.test_mixer_ui import QApplication,Dashboard,QFontDatabase
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QDialog
from pathlib import Path
from unittest.mock import Mock,patch
from modules import audio
from contextlib import nullcontext
import sys
app=QApplication([])
for font in ("segoeui","segoeuib","segmdl2"):
    QFontDatabase.addApplicationFont("C:/Windows/Fonts/"+font+".ttf")
app.setStyleSheet(Path("ui/theme.qss").read_text(encoding="utf-8-sig"))
class Panel(Dashboard):
    def timer(self,*args):pass
    def submit(self,*args):pass
p=Panel();p.resize(1366,768);p.show()
p.config.update(widgets=[4,5,3,2,0,1],hidden=[1],center_width=7)
p.apply_layout();app.processEvents()
assert p.cards[1].isHidden() and p.grid.itemAtPosition(0,1).widget()==p.cards[3]
p.config.update(widgets=list(range(6)),hidden=[])
p.apply_layout()
p.render_audio(dict(available=True,device="Teste",master=50,muted=False,sessions=[dict(id=str(i),name="Teste",volume=40,muted=False,exe=sys.executable) for i in range(7)]))
p.update_result("hardware",dict(cpu_percent=5,ram_percent=70,gpu=28,disks=[],uptime_seconds=500),None)
assert p.history[-1]==(5,70,28)
app.processEvents()
assert p.size().width()==1366 and p.size().height()==768
for fn in (p.customize,p.show_history):
    QTimer.singleShot(50,lambda:app.activeModalWidget().reject())
    fn()
p.close()
api=Mock()
api.GetSpeakers.return_value.id="test"
api.GetAllDevices.return_value=[api.GetSpeakers.return_value]
with patch.object(audio,"audio_context",return_value=nullcontext(api)):
    assert audio.choose_output("test")
    api.SetDefaultDevice.assert_called_once()
    audio.microphone(True)
    api.CreateDevice.return_value.EndpointVolume.SetMute.assert_called_once_with(True,None)
print("PASS v0.2.0")
