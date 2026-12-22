"""Runtime choices read from config.json, including legacy files."""
from pathlib import Path

def bounded_int(value,default,lo,hi):
    try:return max(lo,min(hi,int(value)))
    except (ValueError,TypeError,OverflowError):return default

def window_size(config):
    return (bounded_int(config.get("reference_width"),1366,1000,3840),
            bounded_int(config.get("reference_height"),768,640,2160))

def refresh_ms(config,base):
    interval=bounded_int(config.get("refresh_interval_ms"),1000,500,5000)
    return round(base*interval/1000)

def choose_screen(app,display):
    screens=app.screens()
    primary=app.primaryScreen()
    if display=="primary":return primary
    if isinstance(display,str):
        for s in screens:
            if s.name().casefold()==display.casefold():return s
    return next((s for s in screens if "SAMSUNG" in s.name().upper() and s!=primary),
                next((s for s in screens if s!=primary),primary))

def smoke_destination(root):
    dest=Path(root)/"logs"/"smoke.png"
    dest.parent.mkdir(parents=True,exist_ok=True)
    return dest

def normalize_layout(config):
    config=dict(config) if isinstance(config,dict) else {}
    order=config.get("widgets")
    if not (isinstance(order,list) and all(type(i) is int for i in order)
            and sorted(order)==list(range(6))):
        config["widgets"]=list(range(6))
    hidden=config.get("hidden")
    ids=[i for i in hidden if type(i) is int and 0<=i<6] if isinstance(hidden,list) else []
    config["hidden"]=list(dict.fromkeys(ids)) if len(set(ids))<6 else []
    config["center_width"]=bounded_int(config.get("center_width"),7,5,9)
    return config
