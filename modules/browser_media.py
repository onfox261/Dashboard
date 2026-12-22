"""Conservative browser music provider identification from visible tab labels.

No URLs, browser history or credentials are queried. Only tab labels with a
recognized service marker are kept briefly in memory, never written to disk.
The UI Automation scan runs on a separate daemon thread.
"""
import ctypes as ct
from ctypes import wintypes as wt
import re
import threading
import time
import unicodedata

# The provider has to be a separate component at an edge of the tab label.
# Requiring separators avoids matching e.g. a song or artist named Spotify.
_SEPARATOR = r"\s+[-–—|•·:]\s+"
_SERVICE = re.compile(r"^(spotify(?: web player)?|youtube music)$", re.I)
_BROWSERS = (
    ("edge", ("msedge", "microsoftedge")),
    ("firefox", ("firefox",)),
    ("brave", ("brave",)),
    ("opera", ("opera",)),
    ("vivaldi", ("vivaldi",)),
    ("chrome", ("chrome",)),
)
_TTL = 3.0
_MAX_AGE = 6.0
_lock = threading.Lock()
_labels = ()
_updated = 0.0
_scanning = False


def browser_family(app):
    if not isinstance(app, str):
        return None
    value = app.casefold()
    return next((family for family, markers in _BROWSERS
                 if any(marker in value for marker in markers)), None)


def _normal(text):
    return " ".join(unicodedata.normalize("NFKC", text or "").casefold().split())


def _marked_label(label):
    """Return provider and track text only for a service-marked tab label."""
    if not isinstance(label, str):
        return None
    parts = re.split(_SEPARATOR, _normal(label))
    if len(parts) < 2:
        return None
    edges = [i for i in (0, len(parts)-1) if _SERVICE.fullmatch(parts[i])]
    if len(edges) != 1:
        return None
    source = "spotify" if parts[edges[0]].startswith("spotify") else "youtube"
    del parts[edges[0]]
    if not all(parts) or any(_SERVICE.fullmatch(part) for part in parts):
        return None
    return source, tuple(parts)


def infer_provider(app, title, labels):
    """Return a provider only for matching track text in the same browser."""
    family = browser_family(app)
    track = _normal(title)
    if not family or not track or _SERVICE.fullmatch(track):
        return None
    # A title can contain a separator itself; preserve whole segment matches.
    title_parts = tuple(re.split(_SEPARATOR, track))
    matches = set()
    for process, label in labels:
        if browser_family(process) != family:
            continue
        marked = _marked_label(label)
        if not marked:
            continue
        source, parts = marked
        if any(parts[i:i+len(title_parts)] == title_parts
               for i in range(len(parts)-len(title_parts)+1)):
            matches.add(source)
    return next(iter(matches)) if len(matches) == 1 else None


def _query_labels():
    """Read Windows UIA tab item names from recognized browser processes."""
    import comtypes
    import comtypes.client
    import psutil

    comtypes.CoInitialize()
    try:
        u = comtypes.client.GetModule("UIAutomationCore.dll")
        a = comtypes.client.CreateObject(u.CUIAutomation, interface=u.IUIAutomation)
        tabs = a.CreatePropertyCondition(u.UIA_ControlTypePropertyId, u.UIA_TabItemControlTypeId)
        user = ct.WinDLL("user32")
        cb = ct.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
        user.EnumWindows.argtypes = [cb, wt.LPARAM]
        user.EnumWindows.restype = wt.BOOL
        user.IsWindowVisible.argtypes = [wt.HWND]
        user.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ct.c_int]
        user.GetWindowThreadProcessId.argtypes = [wt.HWND, ct.POINTER(wt.DWORD)]
        windows = []

        @cb
        def visit(hwnd, _):
            if not user.IsWindowVisible(hwnd):
                return True
            buf = ct.create_unicode_buffer(128)
            user.GetClassNameW(hwnd, buf, len(buf))
            if buf.value in ("Chrome_WidgetWin_1", "MozillaWindowClass"):
                pid = wt.DWORD()
                user.GetWindowThreadProcessId(hwnd, ct.byref(pid))
                try:
                    process = psutil.Process(pid.value).name()
                except (psutil.Error, OSError):
                    return True
                if browser_family(process):
                    windows.append((hwnd, process))
            return True

        user.EnumWindows(visit, 0)
        results = []
        for hwnd, process in windows:
            try:
                root = a.ElementFromHandle(hwnd)
                matches = root.FindAll(u.TreeScope_Descendants, tabs)
                for i in range(matches.Length):
                    label = matches.GetElement(i).CurrentName or ""
                    if _marked_label(label):
                        results.append((process, label))
            except Exception:
                continue
        return tuple(results)
    finally:
        comtypes.CoUninitialize()


def _refresh():
    global _labels, _updated, _scanning
    try:
        labels = _query_labels()
    except Exception:
        labels = ()
    with _lock:
        _labels = labels
        _updated = time.monotonic()
        _scanning = False


def cached_labels():
    """Schedule a refresh at most once per TTL and return recent observations."""
    global _scanning
    now = time.monotonic()
    with _lock:
        if not _scanning and (not _updated or now - _updated >= _TTL):
            _scanning = True
            try:
                threading.Thread(target=_refresh, name="music-browser-labels", daemon=True).start()
            except RuntimeError:
                _scanning = False
        return _labels if _updated and now - _updated < _MAX_AGE else ()


def enrich_sessions(items):
    """Add provider metadata only for unambiguous, browser-hosted sessions."""
    # Import lazily to avoid a cycle with modules.music.
    from modules.music import source_type
    unknown = [s for s in items if source_type(s.get("app")) == "browser" and s.get("title")]
    if not unknown:
        return items
    labels = cached_labels()
    for session in unknown:
        session.pop("provider", None)
        provider = infer_provider(session["app"], session["title"], labels)
        if provider:
            session["provider"] = provider
    return items
