"""Integration tests for preferences and device/media widgets."""
import os,json
os.environ["QT_QPA_PLATFORM"]="offscreen"
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication,QComboBox,QCheckBox,QPushButton,QListWidget
from tests.themes070 import Preview, ROOT
from ui import dashboard,options
from modules.peaks import Peaks

app=QApplication([])
app.setStyleSheet((ROOT/"ui/theme.qss").read_text(encoding="utf-8-sig"))
with TemporaryDirectory() as tmp, patch.object(dashboard,"ROOT",Path(tmp)), patch.object(options,"ROOT",Path(tmp)), patch("modules.bridge.Bridge"),patch("modules.shortcuts.discover",return_value=[]),patch.object(Peaks,"start"),patch("modules.startup.enabled",return_value=False):
    p=Preview();p.resize(1366,768);p.show()
    try:
        bt=[{"devices":[{"name":"Fone","connected":True,"battery":60},{"name":"Controle","connected":False,"battery":None}]}]
        usb=[{"name":"Teclado","connected":True,"battery":None,"transport":"USB","kind":"keyboard"}]
        p.update_result("bluetooth",bt,None);p.update_result("usb_devices",usb,None)
        assert p.bt_list.count()==2 and p.bt_orbit.connected==2
        sp=dict(app="Spotify.exe",title="Teste",artist="Artista",status="PLAYING",position=11,duration=120)
        yt=dict(sp,app="music.youtube.com",status="PAUSED")
        p.render_media({"sessions":[sp,yt]})
        assert p.music_card.heading.text()=="Spotify"
        def save():
            d=app.activeModalWidget()
            provider=d.findChild(QComboBox,"mediaProvider")
            provider.setCurrentIndex(provider.findData("youtube"))
            d.findChild(QCheckBox,"devicesBluetooth").setChecked(False)
            for box in d.findChildren(QListWidget):
                for i in range(box.count()):
                    item=box.item(i)
                    if item.text()=="Rede":
                        from PySide6.QtCore import Qt
                        item.setCheckState(Qt.CheckState.Unchecked)
            d.findChild(QPushButton,"saveSettings").click()
        QTimer.singleShot(80,save)
        p.customize()
        saved=json.loads((Path(tmp)/"config.json").read_text())
        assert saved["media_provider"]=="youtube" and not saved["devices_show_bluetooth"]
        assert 1 in saved["hidden"] and p.cards[1].isHidden()
        assert p.bt_list.count()==1 and p.bt_orbit.connected==1
        assert p.music_card.heading.text()=="YouTube Music"
        print("PASS Spotify/YouTube, device filters, hide widget, persisted settings")
    finally:
        p.close()
