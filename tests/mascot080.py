"""Exercise mascot state and visibility without touching Windows services."""
import os
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QWidget

from modules.peaks import Peaks
from tests.themes070 import Preview, ROOT
from ui import dashboard
from ui.appearance import DEFAULT_APPEARANCE, BUILTIN_WALLPAPER


def main():
    app = QApplication([])
    app.setStyle("Fusion")
    app.setStyleSheet((ROOT / "ui/theme.qss").read_text(encoding="utf-8-sig"))
    with (
        TemporaryDirectory() as tmp,
        patch.object(dashboard, "ROOT", Path(tmp)),
        patch("modules.bridge.Bridge"),
        patch("modules.shortcuts.discover", return_value=[]),
        patch.object(Peaks, "start"),
    ):
        panel = Preview()
        try:
            panel.tray = Mock()
            panel.resize(1366, 768)
            panel.show()
            silk = dict(DEFAULT_APPEARANCE, background_mode="silk", extra_motion=True)
            panel.apply_appearance(silk)
            QTest.qWait(120)
            pet = panel.mascot
            pet.tick()
            assert isinstance(pet, QWidget) and panel.isAncestorOf(pet)
            assert pet.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            assert pet.isVisible()
            panel.toggle_dnd()
            pet.tick()
            assert pet.state == "sleep"
            panel.toggle_dnd()
            pet.tick()
            panel.wa_mode = "sender"
            panel.chats = None
            panel.bridge.read.side_effect = [["A"], ["A", "B"], ["C"]]
            panel.poll_chats()
            assert pet.state != "alert"
            panel.poll_chats()
            assert pet.state == "alert"
            panel.toggle_dnd()
            panel.poll_chats()
            assert pet.state == "sleep"
            panel.toggle_dnd()
            for phase, expected in [(6,"walk"), (16,"climb"), (31,"idle")]:
                pet.phase = phase
                pet.tick()
                assert pet.state == expected
                assert not pet.grab().isNull()
            pet.alert()
            pet.tick()
            assert pet.state == "alert"
            panel.hide_to_tray()
            frozen = (pet.pos(), pet.state)
            QTest.qWait(200)
            assert not panel.motion_timer.isActive() and not pet.isVisible()
            assert not pet.frame_timer.isActive()
            assert frozen == (pet.pos(), pet.state)
            panel.show()
            QTest.qWait(120)
            pet.tick()
            assert panel.motion_timer.isActive() and pet.isVisible()
            assert pet.frame_timer.isActive()
            wallpaper = dict(DEFAULT_APPEARANCE, background_mode="image",
                             background_image=BUILTIN_WALLPAPER, extra_motion=True)
            panel.apply_appearance(wallpaper)
            pet.tick()
            assert pet.isVisible()
            panel.apply_appearance(dict(wallpaper, spider_web=False))
            pet.tick()
            assert pet.isVisible()
            panel.apply_appearance(dict(wallpaper, spider_mascot=False))
            pet.tick()
            assert not pet.isVisible()
            panel.apply_appearance(dict(wallpaper, extra_motion=False))
            pet.tick()
            assert not pet.isVisible()
            panel.apply_appearance(dict(DEFAULT_APPEARANCE))
            pet.tick()
            assert not pet.isVisible()
            assert not pet.frame_timer.isActive()
            print("PASS mascot visibility, input, sleep, alert, tray and resume")
        finally:
            panel.close()


if __name__ == "__main__":
    main()
