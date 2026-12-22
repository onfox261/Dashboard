"""Read-only regression tests for installation, media, mixer, wallpaper, shortcuts."""
import os, json
os.environ["QT_QPA_PLATFORM"]="offscreen"
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from PySide6.QtCore import QTimer
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import QApplication,QPushButton,QToolButton
from ui.dashboard import Dashboard
from ui.appearance import DEFAULT_APPEARANCE,BackgroundPage,BUILTIN_WALLPAPER
from ui.shortcuts import ShortcutPage
from ui import options
from modules import music,runtime,shortcuts

def main():
    Path("logs").mkdir(exist_ok=True)
    app=QApplication([])
    app.setStyle("Fusion")
    for font in ("segoeui","segoeuib","segmdl2"):
        QFontDatabase.addApplicationFont("C:/Windows/Fonts/"+font+".ttf")
    app.setStyleSheet(Path("ui/theme.qss").read_text(encoding="utf8"))
    calls=[]
    class TestPanel(Dashboard):
        def timer(self,*args):pass
        def submit(self,key,fn,*args):
            calls.append((key,args))
            if key.startswith("audio_action:"):self.pending.add(key)
    p=TestPanel();p.resize(1366,768);p.show()
    p.apply_appearance(DEFAULT_APPEARANCE)
    calls.clear()
    key="audio_action:master:volume"
    p.audio_control("master","volume",10)
    p.audio_control("master","volume",30)
    p.audio_control("master","volume",70)
    assert [a[-1] for k,a in calls if k==key]==[10]
    p.update_result(key,True,None)
    assert [a[-1] for k,a in calls if k==key]==[10,70]
    p.update_result(key,True,None)
    assert key not in p.pending and not p.queued_audio
    assert calls[-1][0]=="audio"
    # Independent sessions and operations may finish in a different order.
    requests=[
        ("master","volume",12,44),
        ("game:23","volume",100,0),
        ("msedge:42","volume",15,65),
        ("game:23","mute",True,False),
    ]
    calls.clear()
    for target,operation,first,last in requests:
        p.audio_control(target,operation,first)
        p.audio_control(target,operation,last)
    assert len(calls)==len(requests)==len(p.queued_audio)
    for target,operation,first,last in reversed(requests):
        action=f"audio_action:{target}:{operation}"
        p.update_result(action,True,None)
        assert [a for k,a in calls if k==action]==[(target,operation,first),(target,operation,last)]
        p.update_result(action,True,None)
    assert not p.queued_audio and not p.pending
    browser={"app":"Chrome","title":"Música","artist":"Artista","album":"","status":"PLAYING","position":10,"duration":120}
    youtube=dict(browser,app="music.youtube.com",status="PAUSED")
    assert music.select_session([youtube,browser])==browser
    assert music.select_session([dict(youtube,status="PLAYING"),browser])["app"]=="music.youtube.com"
    with patch.object(p.wave.meter,"start"):
        for source in ("Chrome","chrome.exe","MSEdge","msedge.exe","Microsoft.MicrosoftEdge_8wekyb3d8bbwe!MicrosoftEdge"):
            active=dict(browser,app=source)
            p.render_media({"sessions":[youtube,active]})
            assert p.media_id==source and "navegador" in p.music_card.heading.text()
            p.media_control("toggle")
            assert calls[-1]==("media_action",(source,"toggle"))
    assert "Tocando" in p.duration.text()
    p.render_media({"sessions":[]})
    assert p.media_id is None
    assert not shortcuts.valid_url("file:///C:/Windows/test")
    assert not shortcuts.valid_url("https://user:secret@example.com")
    assert shortcuts.valid_url("https://www.instagram.com/")
    with patch.object(shortcuts.os,"startfile") as launch:
        shortcuts.launch({"kind":"url","target":"https://www.instagram.com/","name":"Instagram"},[])
        launch.assert_called_once_with("https://www.instagram.com/")
    p.shortcut_dock.set_entries(shortcuts.defaults())
    app.processEvents()
    buttons=p.shortcut_dock.findChildren(QToolButton,"quickApp")
    assert len(buttons)==len(shortcuts.defaults()) and all(not b.icon().isNull() for b in buttons)
    # Verify full HD cover and layout; the screenshot is a real Qt render.
    p.apply_appearance(dict(DEFAULT_APPEARANCE,background_mode="image",background_image=BUILTIN_WALLPAPER,background_dim=54))
    p.resize(1920,1080);app.processEvents()
    assert p.size().toTuple()==(1920,1080) and p.wallpaper() is not None
    p.grab().save("logs/wallpaper-fullhd.png")
    p.resize(1366,768);app.processEvents()
    assert p.size().toTuple()==(1366,768)
    p.grab().save("logs/wallpaper-panel.png")
    # Verify persistence without modifying the real config or opening apps.
    with TemporaryDirectory() as tmp,patch.object(options,"ROOT",Path(tmp)),patch.object(options.startup,"enabled",return_value=False):
        def interact():
            d=app.activeModalWidget()
            background=d.findChild(BackgroundPage,"backgroundPage")
            background.mode.setCurrentIndex(1)
            background.dim.setValue(61)
            page=d.findChild(ShortcutPage,"shortcutPage")
            page.set_entries(shortcuts.defaults())
            page.list.setCurrentRow(2);page.move(-1)
            d.findChild(QPushButton,"saveSettings").click()
        QTimer.singleShot(150,interact);p.customize(3)
        saved=json.loads((Path(tmp)/"config.json").read_text(encoding="utf8"))
        assert saved["appearance"]["background_mode"]=="image" and saved["appearance"]["background_dim"]==61
        assert saved["shortcuts"][1]["target"]=="instagram"
        assert p.shortcut_dock.entries[1]["target"]=="instagram"
        assert runtime.smoke_destination(tmp).parent.is_dir()
    p.close()
    print("PASS: queued volume, browser playback, safe shortcut launch, persistence, 1366 and 1920 wallpaper layouts")
if __name__=="__main__":main()
