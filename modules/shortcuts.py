"""Local app launcher. Only opens explicitly selected files or HTTP(S) links."""
from pathlib import Path
from urllib.parse import urlsplit
import os

MAX_SHORTCUTS=32
PRESETS={
    "discord":("Discord",("discord",),"https://discord.com/app"),
    "steam":("Steam",("steam",),"https://store.steampowered.com/"),
    "instagram":("Instagram",("instagram",),"https://www.instagram.com/"),
    "whatsapp":("WhatsApp",("whatsapp",),"https://web.whatsapp.com/"),
    "youtube_music":("YouTube Music",("youtube music",),"https://music.youtube.com/"),
    "edge":("Edge",("microsoft edge","edge"),"https://www.microsoft.com/edge"),
    "explorer":("Explorador",("file explorer","explorador de arquivos"),None),
    "spotify":("Spotify",("spotify",),"https://open.spotify.com/"),
    "github":("GitHub",("github desktop",),"https://github.com/"),
    "vscode":("VS Code",("visual studio code","code"),None),
    "chrome":("Chrome",("google chrome","chrome"),"https://www.google.com/"),
    "settings":("Configurações",(),None),
}
DEFAULT_IDS=("discord","steam","instagram","whatsapp","youtube_music","edge","explorer")

def preset(key):
    return {"kind":"preset","target":key,"name":PRESETS[key][0]}

def defaults():
    return [preset(k) for k in DEFAULT_IDS]

def valid_url(value):
    try:
        u=urlsplit(value)
        return u.scheme.lower() in ("https","http") and bool(u.hostname) and not (u.username or u.password) and not any(c.isspace() for c in value)
    except (ValueError,TypeError):return False

def valid_file(value):
    p=Path(value)
    return p.is_absolute() and p.suffix.lower() in (".exe",".lnk",".url")

def normalize(value):
    if not isinstance(value,list):return defaults()
    items=[]
    for item in value[:MAX_SHORTCUTS]:
        if not isinstance(item,dict):continue
        kind=item.get("kind");target=item.get("target");name=item.get("name")
        if not isinstance(target,str) or not isinstance(name,str):continue
        name=name.strip()[:48]
        if not name or len(target)>4096:continue
        if kind=="preset":
            if target not in PRESETS:continue
        elif kind=="file":
            if not valid_file(target):continue
        elif kind=="url":
            if not valid_url(target):continue
        else:continue
        items.append({"kind":kind,"target":target,"name":name})
    return items

def from_config(config):
    return normalize(config.get("shortcuts"))

def discover():
    """Enumerate installed shortcuts from the standard Start Menu folders."""
    found=[]
    visited=set()
    for var in ("APPDATA","ProgramData"):
        root=os.environ.get(var)
        if not root:continue
        location=Path(root)/"Microsoft"/"Windows"/"Start Menu"/"Programs"
        if not location.is_dir():continue
        try:
            for path in location.rglob("*"):
                if path.suffix.lower() not in (".lnk",".url") or not path.is_file():continue
                key=str(path).casefold()
                if key in visited:continue
                visited.add(key)
                found.append({"kind":"file","target":str(path),"name":path.stem})
        except OSError:continue
    return sorted(found,key=lambda x:x["name"].casefold())

def resolve(entry,installed):
    kind=entry["kind"]
    if kind!="preset":return kind,entry["target"]
    key=entry["target"]
    _,names,url=PRESETS[key]
    if key=="explorer":
        return "file",str(Path(os.environ.get("WINDIR",r"C:\Windows"))/"explorer.exe")
    if key=="settings":return "system","ms-settings:"
    # Exact Start Menu labels prevent a similarly named shortcut from winning.
    for name in names:
        for app in sorted(installed,key=lambda a:len(Path(a["target"]).parts),reverse=True):
            if app["name"].casefold()==name and Path(app["target"]).is_file():
                return app["kind"],app["target"]
    # Known OS/application paths when the app is installed without a shortcut.
    candidates=[]
    if key=="steam":
        for var in ("ProgramFiles(x86)","ProgramFiles"):
            root=os.environ.get(var)
            if root:candidates.append(Path(root)/"Steam"/"steam.exe")
    if key in ("edge","chrome"):
        vendor,exe=("Microsoft/Edge","msedge.exe") if key=="edge" else ("Google/Chrome","chrome.exe")
        for var in ("ProgramFiles(x86)","ProgramFiles","LOCALAPPDATA"):
            root=os.environ.get(var)
            if root:candidates.append(Path(root)/vendor/"Application"/exe)
    if key=="discord":
        root=os.environ.get("LOCALAPPDATA")
        if root:
            try:candidates.extend(sorted((Path(root)/"Discord").glob("app-*/Discord.exe"),reverse=True))
            except OSError:pass
    for path in candidates:
        if path.is_file():return "file",str(path)
    if url:return "url",url
    return None,None

def launch(entry,installed):
    kind,target=resolve(entry,installed)
    if kind=="file":
        if not valid_file(target) or not Path(target).is_file():
            raise FileNotFoundError("O aplicativo ou atalho não foi encontrado.")
    elif kind=="url":
        if not valid_url(target):raise ValueError("O endereço não é válido.")
    elif kind=="system":
        if target!="ms-settings:":raise ValueError("Destino não permitido.")
    else:raise FileNotFoundError("Aplicativo não encontrado. Escolha um arquivo instalado.")
    os.startfile(target)
