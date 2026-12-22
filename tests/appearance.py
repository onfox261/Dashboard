"""Appearance regression: preview, persistence, cancellation and animation."""
import os
os.environ["QT_QPA_PLATFORM"]="offscreen"
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
from PySide6.QtWidgets import QApplication,QDialog,QPushButton,QSlider
from PySide6.QtCore import QTimer
from PySide6.QtGui import QFontDatabase
from ui.dashboard import Dashboard
from ui.appearance import DEFAULT_APPEARANCE,from_config,AppearancePage,BACKGROUND_DEFAULTS,VISUAL_DEFAULTS
from ui import options

def main():
    app=QApplication([])
    for name in ("segoeui","segoeuib","segmdl2"):
        QFontDatabase.addApplicationFont("C:/Windows/Fonts/"+name+".ttf")
    app.setStyleSheet(Path("ui/theme.qss").read_text(encoding="utf8"))
    class Panel(Dashboard):
        def timer(self,*args):pass
        def submit(self,*args):pass
    p=Panel();p.resize(1366,768);p.show()
    app.processEvents()
    original=from_config(p.config)
    assert DEFAULT_APPEARANCE["cloud_count"]==2
    assert p.backdrop_settings==original
    p.grab().save("logs/appearance-default.png")
    def interact(save):
        d=app.activeModalWidget()
        page=d.findChild(AppearancePage,"appearancePage")
        assert page is not None and d.height()<=768
        page.select_color("#4d9dff")
        page.sliders["cloud_count"].setValue(1)
        page.sliders["glow_intensity"].setValue(30)
        page.sliders["glass_opacity"].setValue(75)
        page.sliders["card_depth"].setValue(80)
        page.motion.setChecked(False)
        app.processEvents()
        assert p.backdrop_settings["accent"]=="#4d9dff"
        assert p.master.accent=="#4d9dff" and p.wave.accent=="#4d9dff"
        assert p.backdrop_settings["glow_intensity"]==30
        assert p.time_card.depth==80 and p.music_card.depth==80
        assert p.time_card.accent=="#4d9dff"
        p.grab()
        assert p.card_shadows() is not None
        page.sliders["card_depth"].setValue(0);app.processEvents()
        assert p.music_card.depth==0 and p.card_shadows() is None
        page.sliders["card_depth"].setValue(80);app.processEvents()
        assert not p.animated  # Spider silk can animate independently of the clouds.
        assert d.grab().save("logs/appearance-settings.png")
        d.findChild(QPushButton,"saveSettings" if save else "cancelSettings").click()
    with TemporaryDirectory() as tmp,patch.object(options,"ROOT",Path(tmp)),patch.object(options.startup,"enabled",return_value=False):
        QTimer.singleShot(120,lambda:interact(False));p.customize()
        assert p.backdrop_settings==original
        assert not (Path(tmp)/"config.json").exists()
        QTimer.singleShot(120,lambda:interact(True));p.customize()
        saved=json.loads((Path(tmp)/"config.json").read_text(encoding="utf8"))
        assert saved["appearance"]["accent"]=="#4d9dff"
        assert saved["appearance"]["cloud_count"]==1
        assert saved["appearance"]["glass_opacity"]==75
        assert saved["appearance"]["card_depth"]==80
        assert not saved["animated_gradient"]
        assert p.backdrop_settings==from_config(saved)
        def reset():
            d=app.activeModalWidget();page=d.findChild(AppearancePage)
            page.findChild(QPushButton,"resetAppearance").click()
            assert page.values()==DEFAULT_APPEARANCE
            d.findChild(QPushButton,"saveSettings").click()
        QTimer.singleShot(120,reset);p.customize()
        # Restore Appearance affects only that tab, retaining selected wallpaper and visual styles.
        expected=dict(DEFAULT_APPEARANCE,**{k:original[k] for k in (*BACKGROUND_DEFAULTS,*VISUAL_DEFAULTS)})
        assert p.backdrop_settings==expected
        assert json.loads((Path(tmp)/"config.json").read_text(encoding="utf8"))["appearance"]==expected
    p.close()
    print("PASS: appearance preview, cancel, persisted preferences and restore defaults")
if __name__=="__main__":main()
