"""Isolated, simulated dashboard captures. No real notifications, audio or settings."""
import os
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch, Mock
from PySide6.QtCore import QPoint, QRect
from PySide6.QtGui import QColor, QFontDatabase, QLinearGradient, QPainter, QPixmap
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from ui import dashboard
from ui.appearance import DEFAULT_APPEARANCE, theme_name
from modules.peaks import Peaks

ROOT = Path(__file__).resolve().parents[1]


class Preview(dashboard.Dashboard):
    def submit(self, *args):
        pass

    def timer(self, *args):
        pass


TRACK = dict(app="music.youtube.com", title="Horizonte", artist="Faixa de teste",
             status="PLAYING", position=92, duration=238, album="Teste")


def populate(panel):
    panel.clock.setText("19:42:08")
    panel.date.setText("22 de dezembro de 2026")
    panel.day.setText("TERÇA-FEIRA")
    panel.update_result("hardware", dict(cpu_percent=34, ram_percent=62, gpu=21,
                        disks=[dict(percent=48)], uptime_seconds=18322), None)
    for i in range(30):
        panel.update_result("network", dict(adapter="Wi-Fi", download_bytes_sec=158000*(i*7%13+2),
                                           upload_bytes_sec=13200*(i*i%11+1)), None)
    panel.render_audio(dict(available=True, device="Saída de teste", master=64, muted=False,
        sessions=[dict(id=i, name=i, exe=None, muted=v==0, volume=v)
                  for i,v in [("Sistema",0), ("Jogo",22), ("Música",78), ("Voz",46)]]))
    devices = [dict(name=n,connected=c,battery=b) for n,c,b in [
        ("Headset",True,83),("Mouse sem fio",True,None),("Controle",False,None),("Teclado",False,None)]]
    panel.config["devices_show_paired"]=True;panel.config["devices_show_usb"]=False
    panel.update_result("bluetooth", [dict(devices=devices)], None)
    panel.chats=["Grupo de teste", "Conversa de exemplo"]
    panel.wa_mode="sender"
    panel.render_notifications()
    panel.render_media(dict(sessions=[TRACK]))
    art=QPixmap(128,128)
    paint=QPainter(art)
    gradient=QLinearGradient(0,0,128,128)
    for pos,color in [(0,"#202353"),(.4,"#be446a"),(.6,"#ffaf75"),(1,"#301c52")]:
        gradient.setColorAt(pos,QColor(color))
    paint.fillRect(art.rect(),gradient)
    paint.setPen(QColor("#fcf1db"))
    for i in range(10):
        paint.drawEllipse(14+i*3,14+i*3,100-i*6,100-i*6)
    paint.end()
    panel.art.setPixmap(art)
    panel.wave.meter.samples.extend([.05,.16,.09,.28,.26,.12,.14,.44,.16,.08,.24,.2,.1,.32]*7)


def bounds(panel,w):
    return QRect(w.mapTo(panel,QPoint()),w.size())


def verify(panel,size):
    assert panel.size().toTuple()==size
    cards=[*panel.cards,panel.time_card,panel.tools,panel.shortcut_dock]
    for card in cards:
        assert card.isVisible() and panel.rect().contains(bounds(panel,card))
    for a,b in combinations(cards,2):
        assert not bounds(panel,a).intersects(bounds(panel,b))
    for card in panel.cards:
        heading=card.heading
        assert heading.width()>=heading.fontMetrics().horizontalAdvance(heading.text()),heading.text()
    controls=[panel.art,panel.progress,panel.wave,*panel.media_buttons]
    for control in controls:
        assert bounds(panel,panel.music_card).contains(bounds(panel,control))
    for a,b in combinations(controls,2):
        assert not bounds(panel,a).intersects(bounds(panel,b))
    assert panel.bt_list.count()==4 and panel.bt_orbit.connected==2


def main():
    app=QApplication([])
    app.setStyle("Fusion")
    for name in ("segoeui","segoeuib","segmdl2"):
        QFontDatabase.addApplicationFont("C:/Windows/Fonts/"+name+".ttf")
    app.setStyleSheet((ROOT/"ui/theme.qss").read_text(encoding="utf-8-sig"))
    out=ROOT/"logs"
    out.mkdir(exist_ok=True)
    with TemporaryDirectory() as tmp, patch.object(dashboard,"ROOT",Path(tmp)),             patch("modules.bridge.Bridge"),patch("modules.shortcuts.discover",return_value=[]),             patch.object(Peaks,"start"):
        p=Preview()
        try:
            p.resize(1366,768)
            p.show()
            populate(p)
            p.tray=Mock()
            for name,theme in [("preto",dict(DEFAULT_APPEARANCE)),
                               ("teia",dict(DEFAULT_APPEARANCE,background_mode="silk",accent="#da3e53"))]:
                p.apply_appearance(theme)
                p.render_media(dict(sessions=[TRACK]))
                assert theme_name(p.backdrop_settings)==("black" if name=="preto" else "spider")
                assert p.wallpaper() is None
                for size in ((1366,768),(1920,1080)):
                    p.resize(*size)
                    QTest.qWait(400)
                    verify(p,size)
                    image=p.grab()
                    assert image.size().toTuple()==size
                    if size[0]==1366:
                        assert image.save(str(out/f"tema-{name}.png"))
                    print("PASS",name,size)
                assert p.animation.isActive() and p.motion_timer.isActive() and p.wave.clock.isActive()
                p.hide_to_tray()
                state=(p.phase,p.web_phase,p.art.angle)
                QTest.qWait(160)
                assert not any(t.isActive() for t in [p.animation,p.motion_timer,p.wave.clock,p.art.anim])
                assert state==(p.phase,p.web_phase,p.art.angle)
                p.show()
                QTest.qWait(120)
                assert p.motion_timer.isActive() and p.animation.isActive()
            assert not (Path(tmp)/"config.json").exists()
        finally:
            p.close()


if __name__=="__main__":
    main()
