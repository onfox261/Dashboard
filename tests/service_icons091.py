"""Verify that the player switches service name and actual logo with its session."""
import os
os.environ["QT_QPA_PLATFORM"]="offscreen"
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from tests.themes070 import Preview, ROOT
from ui import dashboard
from ui.studio import spotify_icon,youtube_music_icon,neutral_music_icon
from modules.peaks import Peaks

app=QApplication([])
app.setStyleSheet((ROOT/"ui/theme.qss").read_text(encoding="utf-8-sig"))
with TemporaryDirectory() as tmp, patch.object(dashboard,"ROOT",Path(tmp)), patch("modules.bridge.Bridge"),patch("modules.shortcuts.discover",return_value=[]),patch.object(Peaks,"start"):
    p=Preview();p.resize(1366,768);p.show()
    try:
        def track(app, **kwargs):
            return dict(app=app,title="Song",artist="Artist",status="PLAYING",duration=180,position=22,**kwargs)
        def verify(s,title,icon):
            p.render_media({"sessions":[s]})
            assert p.music_card.heading.text()==title
            assert p.music_card.mark.accessibleName()==title
            actual=p.music_card.mark.pixmap().toImage().scaled(32,32)
            expected=icon().toImage().scaled(32,32)
            # Qt may convert between premultiplied and normal RGBA internally.
            for x,y in ((16,5),(5,16),(16,27),(27,16),(16,16)):
                a,b=actual.pixelColor(x,y),expected.pixelColor(x,y)
                assert max(abs(a.red()-b.red()),abs(a.green()-b.green()),abs(a.blue()-b.blue()),abs(a.alpha()-b.alpha()))<35,(x,y,a.name(),b.name())
        verify(track("Spotify.exe"),"Spotify",spotify_icon)
        verify(track("music.youtube.com"),"YouTube Music",youtube_music_icon)
        verify(track("msedge.exe",provider="spotify"),"Spotify",spotify_icon)
        verify(track("msedge.exe",provider="youtube"),"YouTube Music",youtube_music_icon)
        verify(track("msedge.exe"),"Mídia do navegador",neutral_music_icon)
        p.render_media({"sessions":[]})
        assert p.music_card.heading.text()=="Música"
        assert p.music_card.mark.pixmap().toImage().scaled(32,32).pixelColor(16,5).name()==neutral_music_icon().toImage().scaled(32,32).pixelColor(16,5).name()
        print("PASS automatic Spotify/YouTube logos and neutral fallbacks")
    finally:p.close()
