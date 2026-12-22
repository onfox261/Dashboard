"""Conservative browser provider identification; no browser or media I/O."""
from unittest import TestCase, main
from unittest.mock import patch

from modules import browser_media as web, music


class WebSourceTests(TestCase):
    def test_explicit_native_markers(self):
        for app in ("music.youtube.com", "YouTube Music", "YouTubeMusic.exe"):
            self.assertEqual(music.source_type(app), "youtube")
        self.assertEqual(music.source_type("Spotify.exe"), "spotify")
        for app in ("youtube.com", "YouTube", "Chrome.youtube.com"):
            self.assertEqual(music.source_type(app), "browser")

    def test_same_browser_track_marker(self):
        observations = [
            ("msedge.exe", "Blue – Artist | Spotify"),
            ("chrome.exe", "Blue - YouTube Music"),
        ]
        self.assertEqual(web.infer_provider("MSEdge.exe", "Blue", observations), "spotify")
        self.assertEqual(web.infer_provider("Chrome.exe", "Blue", observations), "youtube")
        self.assertIsNone(web.infer_provider("firefox.exe", "Blue", observations))
        self.assertIsNone(web.infer_provider("Chrome.exe", "Blu", observations))
        self.assertEqual(web.infer_provider("Chrome.exe", "Blue • Sky",
            [("chrome.exe", "Blue • Sky | YouTube Music")]), "youtube")

    def test_unknown_or_ambiguous(self):
        for labels in [
            [("chrome.exe", "YouTube Music")],
            [("chrome.exe", "Blue - YouTube")],
            [("chrome.exe", "Blue cover | Spotify")],
            [("chrome.exe", "Blue in Spotify")],
            [("chrome.exe", "Blue | Spotify"), ("chrome.exe", "Blue | YouTube Music")],
        ]:
            self.assertIsNone(web.infer_provider("Chrome.exe", "Blue", labels))

    def test_enrichment_and_selection(self):
        native = {"app":"Spotify.exe","title":"Track","status":"PAUSED"}
        browser = {"app":"MSEdge.exe","title":"Track","status":"PLAYING"}
        with patch.object(web, "cached_labels", return_value=(("msedge.exe","Track | YouTube Music"),)) as scan:
            result = web.enrich_sessions([native,browser])
            scan.assert_called_once()
        self.assertEqual(browser["provider"],"youtube")
        self.assertEqual(music.session_source(browser),"youtube")
        self.assertIs(music.select_session(result),browser)
        self.assertIs(music.select_session(result,provider="youtube"),browser)
        self.assertIs(music.select_session(result,provider="browser"),browser)
        self.assertIs(music.select_session(result,provider="spotify"),native)
        self.assertEqual(music.session_source(dict(native,provider="youtube")),"spotify")
        with patch.object(web,"cached_labels",return_value=()):
            web.enrich_sessions(result)
        self.assertEqual(music.session_source(browser),"browser")
        self.assertNotIn("provider",browser)


if __name__=="__main__":
    main()
