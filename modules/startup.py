"""Optional per-user startup, changed only from an explicit setting."""
import sys
from pathlib import Path
import winreg
ROOT=Path(__file__).resolve().parents[1]
KEY=r"Software\Microsoft\Windows\CurrentVersion\Run"
NAME="PC Dashboard"

def enabled():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,KEY) as key:
            winreg.QueryValueEx(key,NAME)
        return True
    except OSError:return False

def set_enabled(value):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,KEY,0,winreg.KEY_SET_VALUE) as key:
        if value:
            exe=Path(sys.executable)
            command=f'"{exe}"' if getattr(sys,"frozen",False) else f'"{exe.with_name("pythonw.exe")}" "{ROOT/"main.py"}"'
            winreg.SetValueEx(key,NAME,0,winreg.REG_SZ,command)
        else:
            try:winreg.DeleteValue(key,NAME)
            except FileNotFoundError:pass
