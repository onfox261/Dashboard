"""Runtime configuration regression tests. No hardware or user files are changed."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import Mock

from modules import runtime


class RuntimeTests(TestCase):
    def test_display_selection(self):
        app = Mock()
        primary, external, tv = Mock(), Mock(), Mock()
        primary.name.return_value = r"\\.\DISPLAY1"
        external.name.return_value = "USB Monitor"
        tv.name.return_value = "SAMSUNG"
        app.screens.return_value = [primary, external, tv]
        app.primaryScreen.return_value = primary
        for key, expected in (("primary", primary), ("usb monitor", external),
                              ("auto", tv), ("missing", tv)):
            with self.subTest(display=key):
                self.assertIs(runtime.choose_screen(app, key), expected)
        app.screens.return_value = [primary, external]
        self.assertIs(runtime.choose_screen(app, "auto"), external)
        app.screens.return_value = [primary]
        self.assertIs(runtime.choose_screen(app, "auto"), primary)

    def test_window_size(self):
        self.assertEqual(runtime.window_size({}), (1366, 768))
        for width, height, expected in [(1920, 1080, (1920, 1080)),
                                        (None, "invalid", (1366, 768)),
                                        (-1, 9999, (1000, 2160)),
                                        (9999, -1, (3840, 640))]:
            with self.subTest(width=width, height=height):
                self.assertEqual(runtime.window_size(dict(reference_width=width,
                                                          reference_height=height)), expected)

    def test_refresh(self):
        self.assertEqual(runtime.refresh_ms({}, 650), 650)
        for interval, expected in [(0, 325), (2000, 1300), (6500, 3250), ("invalid", 650)]:
            with self.subTest(interval=interval):
                self.assertEqual(runtime.refresh_ms({"refresh_interval_ms": interval}, 650), expected)

    def test_missing_log_directory(self):
        with TemporaryDirectory() as tmp:
            expected = Path(tmp) / "logs" / "smoke.png"
            self.assertFalse(expected.parent.exists())
            self.assertEqual(runtime.smoke_destination(tmp), expected)
            self.assertTrue(expected.parent.is_dir())
            self.assertEqual(runtime.smoke_destination(tmp), expected)


class LayoutTests(TestCase):
    def test_invalid_layout(self):
        from modules.runtime import normalize_layout
        result=normalize_layout(dict(widgets=[0,None],hidden=42,center_width="x"))
        self.assertEqual(result,dict(widgets=list(range(6)),hidden=[],center_width=7))
        self.assertEqual(normalize_layout(dict(hidden=list(range(6))))["hidden"],[])

if __name__ == "__main__":
    main()
