"""Read only the unread count from browser tab labels exposed by Windows."""
import re
import ctypes as ct
from ctypes import wintypes as wt

def count_from_tab(text):
    m=re.match(r"^\s*(?:\((\d+)\)\s*)?WhatsApp(?: Web)?(?:\s+[-–—,].*)?\s*$",text,re.I)
    return int(m[1] or 0) if m else None

def count():
    import comtypes as com
    import comtypes.client as client
    com.CoInitialize()
    try:
        return _query(client)
    finally:
        com.CoUninitialize()

def _query(client):
    u=client.GetModule("UIAutomationCore.dll")
    a=client.CreateObject(u.CUIAutomation,interface=u.IUIAutomation)
    tabs=a.CreatePropertyCondition(u.UIA_ControlTypePropertyId,u.UIA_TabItemControlTypeId)
    user=ct.WinDLL("user32")
    cb=ct.WINFUNCTYPE(wt.BOOL,wt.HWND,wt.LPARAM)
    user.EnumWindows.argtypes=[cb,wt.LPARAM]
    user.GetClassNameW.argtypes=[wt.HWND,wt.LPWSTR,ct.c_int]
    user.IsWindowVisible.argtypes=[wt.HWND]
    windows=[]
    @cb
    def visit(hwnd,_):
        buf=ct.create_unicode_buffer(128)
        if user.IsWindowVisible(hwnd):
            user.GetClassNameW(hwnd,buf,128)
            if buf.value in ("Chrome_WidgetWin_1","MozillaWindowClass"):
                windows.append(hwnd)
        return True
    user.EnumWindows(visit,0)
    counts=[]
    for hwnd in windows:
        try:
            root=a.ElementFromHandle(hwnd)
            matches=root.FindAll(u.TreeScope_Descendants,tabs)
            for i in range(matches.Length):
                n=count_from_tab(matches.GetElement(i).CurrentName or "")
                if n is not None:counts.append(n)
        except Exception:continue
    return max(counts,default=None)
