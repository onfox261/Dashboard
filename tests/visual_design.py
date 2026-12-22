"""Read-only tests for the 0.6.0 visual styles and animation state."""
import os, json
os.environ["QT_QPA_PLATFORM"]="offscreen"
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from PySide6.QtWidgets import QApplication,QPushButton
from PySide6.QtCore import Qt,QTimer
from PySide6.QtGui import QFontDatabase,QPixmap
from PySide6.QtTest import QTest
from ui.dashboard import Dashboard
from ui.appearance import DEFAULT_APPEARANCE,VisualPage,BUILTIN_WALLPAPER,theme_name
from ui import options
from modules.peaks import Peaks
from ui.motion import audio_levels

def main():
    assert not any(audio_levels([0.]*110))
    assert not any(audio_levels([.5]*110,sensitivity=0))
    compressed=[.74,.75,.76,.77,.81,.79,.74,.75]*13
    levels=audio_levels(compressed)
    assert max(levels)<.65 and max(levels)-min(levels)>.25
    assert max(audio_levels([.001]*110))<.01
    assert max(audio_levels(compressed,sensitivity=20))<max(levels)<max(audio_levels(compressed,sensitivity=90))
    assert max(audio_levels([.75]*110))<.15
    app=QApplication([])
    app.setStyle("Fusion")
    for font in ("segoeui","segoeuib","segmdl2"):
        QFontDatabase.addApplicationFont("C:/Windows/Fonts/"+font+".ttf")
    app.setStyleSheet(Path("ui/theme.qss").read_text(encoding="utf8"))
    calls=[]
    class Panel(Dashboard):
        def submit(self,key,fn,*args):calls.append((key,args))
        def timer(self,*args):pass
    with patch.object(Peaks,"start"):
        p=Panel();p.config["appearance"]=dict(DEFAULT_APPEARANCE);p.resize(1366,768);p.apply_appearance(DEFAULT_APPEARANCE);p.show()
        track={"app":"music.youtube.com","title":"Teste visual","artist":"Capa e dados de teste","album":"","status":"PLAYING","position":38,"duration":135}
        p.render_media({"sessions":[track]})
        p.art.setPixmap(QPixmap(BUILTIN_WALLPAPER))
        p.wave.meter.samples.extend([.01,.12,.05,.2,.3,.07,.09,.4,.3,.17,.26,.1,.03,.2]*2)
        p.update_result("hardware",{"cpu_percent":28,"ram_percent":91,"disks":[{"percent":48}],"gpu":None,"uptime_seconds":73*3600},None)
        assert p.metrics["cpu"][1].valid and p.metrics["cpu"][1].value()==28
        assert not p.metrics["gpu"][1].valid
        for i in range(30):
            p.update_result("network",{"adapter":"Wi-Fi","download_bytes_sec":(i%7)**2*1200,"upload_bytes_sec":(i%11)*200},None)
        p.render_audio({"available":True,"device":"SAMSUNG","master":67,"muted":False,"sessions":[
            {"id":"system","name":"Sistema","volume":0,"muted":True,"exe":None},
            {"id":"edge","name":"msedge.exe","volume":14,"muted":False,"exe":None}]})
        p.config["devices_show_paired"]=True;p.config["devices_show_usb"]=False
        p.update_result("bluetooth",[{"devices":[
            {"name":"Mouse (teste)","connected":True,"battery":None},
            {"name":"Headset (teste)","connected":True,"battery":80},
            {"name":"Controle (teste)","connected":False,"battery":None},
            {"name":"Teclado (teste)","connected":False,"battery":None}]}],None)
        QTest.qWait(350)
        assert p.bt_orbit.connected==2 and p.bt_orbit.paired==4
        assert p.motion_timer.isActive() and p.master.mode=="liquid"
        assert p.art.levels and max(p.art.levels)>.1
        assert p.art.cover_alpha==1.
        assert p.bt_orbit.height()==47 and p.bt_list.count()==4
        assert p.metrics["ram"][1].kind=="ram" and p.metrics["disk"][1].kind=="disk"
        assert p.art.anim.isActive() and p.art.angle>0 and p.art.arm>0
        assert p.wave.clock.isActive()
        assert p.size().toTuple()==(1366,768)
        assert p.grab().save("logs/visual-preview.png")
        assert not p.art.spider_music and not p.wave.spider
        spider=dict(DEFAULT_APPEARANCE,background_mode="image",background_image=BUILTIN_WALLPAPER,background_dim=74,accent="#da3e53")
        p.apply_appearance(spider);QTest.qWait(150)
        assert p.art.spider_music and p.wave.spider and p.music_card.theme=="spider"
        assert p.wallpaper() is not None and p.web_phase>0
        assert p.grab().save("logs/spider-preview.png")
        p.resize(1920,1080);app.processEvents();assert p.size().toTuple()==(1920,1080)
        assert p.grab().save("logs/spider-fullhd.png")
        p.resize(1366,768);app.processEvents()
        p.apply_appearance(DEFAULT_APPEARANCE);assert not p.art.spider_music
        QTest.mouseClick(p.art,Qt.MouseButton.LeftButton)
        assert ("media_action",("music.youtube.com","toggle")) in calls
        p.render_media({"sessions":[dict(track,status="PAUSED")]})
        angle=p.art.angle;QTest.qWait(800)
        assert p.art.angle==angle and not p.art.anim.isActive() and p.art.arm==0
        assert not p.wave.clock.isActive() and not p.wave.meter.samples
        p.render_media({"sessions":[track]})
        p.apply_appearance(dict(DEFAULT_APPEARANCE,vinyl_motion=False))
        assert not p.art.anim.isActive()
        p.apply_appearance(dict(DEFAULT_APPEARANCE,vinyl_motion=False,extra_motion=False))
        assert not p.motion_timer.isActive() and not p.master.motion
        p.hide();assert not p.motion_timer.isActive()
        p.show()
        p.apply_appearance(DEFAULT_APPEARANCE);assert p.motion_timer.isActive()
        with TemporaryDirectory() as tmp,patch.object(options,"ROOT",Path(tmp)),patch.object(options.startup,"enabled",return_value=False):
            def interact(save):
                d=app.activeModalWidget()
                page=d.findChild(VisualPage,"visualPage")
                assert page.current_theme=="black"
                page.theme_buttons["spider"].click()
                assert theme_name(p.backdrop_settings)=="spider" and page.spider_group.isVisible()
                assert p.art.spider_music and p.music_card.theme=="spider"
                page.checks["spider_web"].setChecked(False)
                assert not p.backdrop_settings["spider_web"]
                page.checks["spider_web"].setChecked(True)
                page.theme_buttons["black"].click()
                assert theme_name(p.backdrop_settings)=="black" and not page.spider_group.isVisible()
                page.theme_buttons["spider"].click()
                for key,value in (("cover_style","square"),("visualizer","off"),("traffic_style","bars"),("master_style","classic"),("hardware_style","classic")):
                    combo=page.combos[key];combo.setCurrentIndex(combo.findData(value))
                assert p.art.mode=="square" and not p.wave.isVisible()
                assert all(chart.mode=="bars" for _,chart in p.net_series)
                page.sensitivity.setValue(31);page.checks["extra_motion"].setChecked(False);page.checks["bt_orbit"].setChecked(False)
                assert p.wave.sensitivity==31 and not p.bt_orbit.isVisible() and not p.motion_timer.isActive()
                assert p.master.mode=="classic" and p.metrics["cpu"][1].mode=="classic"
                assert d.height()<=768
                app.processEvents()
                items=list(page.combos.values())
                for a,b in zip(items,items[1:]):
                    assert a.mapTo(page,a.rect().bottomLeft()).y()<b.mapTo(page,b.rect().topLeft()).y()
                d.grab().save("logs/visual-settings.png")
                d.findChild(QPushButton,"saveSettings" if save else "cancelSettings").click()
            QTimer.singleShot(120,lambda:interact(False));p.customize(4)
            assert p.art.mode=="vinyl" and p.wave.mode=="bars"
            assert p.bt_orbit.isVisible() and p.motion_timer.isActive() and p.wave.sensitivity==55
            QTimer.singleShot(120,lambda:interact(True));p.customize(4)
            saved=json.loads((Path(tmp)/"config.json").read_text(encoding="utf8"))["appearance"]
            assert theme_name(saved)=="spider"
            assert saved["cover_style"]=="square" and saved["visualizer"]=="off" and saved["traffic_style"]=="bars"
            assert saved["wave_sensitivity"]==31 and not saved["bt_orbit"] and not saved["extra_motion"]
        p.close()
    print("PASS: live-state vinyl animation, playback control, peak visualizer, real-metric rendering, settings preview/cancel/save")
if __name__=="__main__":main()
