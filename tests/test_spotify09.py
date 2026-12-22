"""GSMTC Spotify and browser regression tests, isolated from real player sessions."""
import asyncio
from unittest import TestCase, main
from unittest.mock import AsyncMock, Mock, patch

from modules import music


def track(app, status="PLAYING", title="Track"):
    return {"app":app,"title":title,"artist":"Artist","status":status}


class MediaProviderTests(TestCase):
    def setUp(self):
        self.spotify=track("SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify")
        self.youtube=track("music.youtube.com")
        self.browser=track("MSEdge.exe")

    def test_sources(self):
        for app in (
            "Spotify.exe","SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify",
            "Chrome:open.spotify.com","msedge-open.spotify.com","SPOTIFY"
        ):
            self.assertEqual(music.source_type(app),"spotify")
        self.assertEqual(music.source_type("music.youtube.com"),"youtube")
        self.assertEqual(music.source_type("MSEdge.exe"),"browser")
        self.assertEqual(music.source_type("Chrome.exe"),"browser")
        self.assertIsNone(music.source_type(None))
        self.assertIsNone(music.source_type("Unknown.exe"))

    def test_auto_selection(self):
        paused=dict(self.youtube,status="PAUSED")
        self.assertIs(music.select_session([paused,self.spotify]),self.spotify)
        self.assertIs(music.select_session([self.spotify,self.youtube]),self.youtube)
        self.assertIs(music.select_session([self.youtube,self.spotify],self.spotify["app"]),self.spotify)
        self.assertIs(music.select_session([self.youtube,self.browser],self.browser["app"]),self.browser)
        self.assertIs(music.select_session([self.youtube,dict(self.spotify,status="PAUSED")],self.spotify["app"]),self.youtube)

    def test_explicit_selection(self):
        sessions=[self.youtube,self.spotify,self.browser]
        self.assertIs(music.select_session(sessions,provider="spotify"),self.spotify)
        self.assertIs(music.select_session(sessions,provider="youtube"),self.youtube)
        self.assertIs(music.select_session(sessions,provider="browser"),self.browser)
        self.assertIsNone(music.select_session([self.browser],provider="spotify"))
        self.assertIsNone(music.select_session([self.browser],provider="youtube"))
        self.assertIsNone(music.select_session([{},None,track("Spotify.exe",title="")],provider="spotify"))

    def test_spotify_commands_target_correct_session(self):
        spotify=Mock(source_app_user_model_id=self.spotify["app"])
        youtube=Mock(source_app_user_model_id=self.youtube["app"])
        for session in (spotify,youtube):
            session.try_toggle_play_pause_async=AsyncMock(return_value=True)
            session.try_skip_next_async=AsyncMock(return_value=True)
            session.try_skip_previous_async=AsyncMock(return_value=True)
        mgr=Mock()
        mgr.get_sessions.return_value=[youtube,spotify]
        with patch.object(music,"manager",AsyncMock(return_value=mgr)):
            for op in ("toggle","next","previous"):
                self.assertTrue(asyncio.run(music.control(self.spotify["app"],op)))
        spotify.try_toggle_play_pause_async.assert_awaited_once()
        spotify.try_skip_next_async.assert_awaited_once()
        spotify.try_skip_previous_async.assert_awaited_once()
        youtube.try_toggle_play_pause_async.assert_not_awaited()
        youtube.try_skip_next_async.assert_not_awaited()
        youtube.try_skip_previous_async.assert_not_awaited()


if __name__=="__main__":
    main()
