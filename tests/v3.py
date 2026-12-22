"""Regression tests for v0.3; mock external services, never write device settings."""
import os,time,asyncio
os.environ["QT_QPA_PLATFORM"]="offscreen"
from pathlib import Path
from contextlib import nullcontext
from unittest.mock import Mock,patch,AsyncMock
from datetime import timedelta
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt,QPoint
from PySide6.QtTest import QTest
from ui.dashboard import Dashboard
from modules import audio,music

def main():
    app=QApplication([])
    app.setStyleSheet(Path("ui/theme.qss").read_text(encoding="utf8"))
    calls=[]
    class Panel(Dashboard):
        def submit(self,key,fn,*args):calls.append((key,args))
        def timer(self,*args):pass
    from ui.appearance import DEFAULT_APPEARANCE
    p=Panel();p.apply_appearance(DEFAULT_APPEARANCE);p.resize(1366,768);p.show()
    QTest.qWait(100)
    assert p.animation.isActive()
    # Check background pixels in separate cards and the gutter. Comparing the
    # whole screenshot alone could mistake a clock change for moving light.
    points=[(35,145),(500,320),(1120,330),(35,735),(970,380)]
    def colors():
        pic=p.grab().toImage()
        return [pic.pixelColor(x,y).rgb() for x,y in points]
    first=colors()
    QTest.qWait(750)
    second=colors()
    assert sum(a!=b for a,b in zip(first,second))>=3
    p.set_animated(False)
    QTest.qWait(100)
    assert not p.animation.isActive()
    frozen=colors();QTest.qWait(250);assert colors()==frozen
    p.set_animated(True);p.hide();assert not p.animation.isActive()
    p.show()
    p.media_id="youtube"
    p.progress.set_seekable(True)
    QTest.mouseClick(p.progress,Qt.MouseButton.LeftButton,pos=QPoint(p.progress.width()//2,5))
    assert any(k=="media_action" and a[:2]==("youtube","seek") and .45<a[2]<.55 for k,a in calls)
    assert p.size().width()==1366 and p.size().height()==768
    p.close()
    sample={"master":37,"muted":False,"sessions":[{"name":"System","exe":None,"volume":80,"muted":True}]}
    profile=audio.capture_profile(sample)
    api=Mock();session=Mock();session.Process=None
    api.GetAllSessions.return_value=[session]
    profile["apps"]={"sistema":profile["apps"]["system"]}
    with patch.object(audio,"audio_context",return_value=nullcontext(api)):
        assert audio.apply_profile(profile)==1
        api.GetSpeakers.return_value.EndpointVolume.SetMasterVolumeLevelScalar.assert_called_once_with(.37,None)
        session.SimpleAudioVolume.SetMasterVolume.assert_called_once_with(.8,None)
        session.SimpleAudioVolume.SetMute.assert_called_once_with(True,None)
    player=Mock();player.source_app_user_model_id="youtube"
    player.get_playback_info.return_value.controls.is_playback_position_enabled=True
    player.get_timeline_properties.return_value.start_time=timedelta(seconds=10)
    player.get_timeline_properties.return_value.end_time=timedelta(seconds=110)
    player.try_change_playback_position_async=AsyncMock(return_value=True)
    manager=Mock();manager.get_sessions.return_value=[player]
    with patch.object(music,"manager",AsyncMock(return_value=manager)):
        assert asyncio.run(music.control("youtube","seek",.5))
        player.try_change_playback_position_async.assert_awaited_once_with(600_000_000)
    print("PASS: gradient animation, pause, seek UI and API, audio profiles")
if __name__=="__main__":main()
