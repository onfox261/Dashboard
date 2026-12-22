from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
from time import monotonic
import secrets,json

from modules.paths import ASSETS, state_root
ROOT=state_root()
DEST=ROOT/"data"/"WhatsApp-Painel"

def prepare():
    DEST.mkdir(parents=True,exist_ok=True)
    path=DEST.parent/"bridge.key"
    if not path.exists():path.write_text(secrets.token_hex(32),encoding="ascii")
    key=path.read_text(encoding="ascii").strip()
    if len(key)!=64:raise ValueError("Invalid pairing")
    for file in ("manifest.json","worker.js","chats.js"):
        content=(ASSETS/"extension"/file).read_text(encoding="utf-8-sig").replace("__LOCAL_KEY__",key)
        target=DEST/file
        if not target.exists() or target.read_text(encoding="utf8")!=content:
            target.write_text(content,encoding="utf8")
    return key

class Bridge:
    def __init__(self):
        self.latest=(0,())
        key=prepare()
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_POST(handler):
                handler.connection.settimeout(2)
                if handler.path!="/chats" or not secrets.compare_digest(handler.headers.get("X-Dashboard-Key","").encode(),key.encode()):
                    return handler.send_error(403)
                try:
                    size=int(handler.headers.get("Content-Length",0))
                    if not 0<size<=24000:raise ValueError()
                    names=json.loads(handler.rfile.read(size))
                    if not isinstance(names,list) or len(names)>50 or not all(isinstance(n,str) and 0<len(n)<=100 for n in names):raise ValueError()
                except (ValueError,OSError):return handler.send_error(400)
                self.latest=(monotonic(),tuple(names))
                handler.send_response(204);handler.end_headers()
        self.server=ThreadingHTTPServer(("127.0.0.1",48631),Handler)
        Thread(target=self.server.serve_forever,args=(.1,),daemon=True).start()
    def read(self):
        t,names=self.latest
        if monotonic()-t<16:return names
        return None
    def close(self):
        self.server.shutdown();self.server.server_close()
