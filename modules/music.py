"""GSMTC with session-specific commands and album image."""
from datetime import datetime, timezone

async def manager():
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager
    return await GlobalSystemMediaTransportControlsSessionManager.request_async()

async def artwork(thumb):
    from winrt.windows.storage.streams import DataReader
    if thumb is None:
        return b""
    with await thumb.open_read_async() as stream:
        size = int(stream.size)
        if not 0 < size <= 8_000_000:
            return b""
        with DataReader(stream.get_input_stream_at(0)) as reader:
            n = await reader.load_async(size)
            out = bytearray(n)
            reader.read_bytes(out)
            return bytes(out)

async def snapshot():
    mgr = await manager()
    items = []
    for s in mgr.get_sessions():
        try:
            props = await s.try_get_media_properties_async()
            if props is None:
                continue
            playback = s.get_playback_info()
            tl = s.get_timeline_properties()
            pos = tl.position.total_seconds()
            end = tl.end_time.total_seconds()
            start = tl.start_time.total_seconds()
            try:
                if playback.playback_status.name == "PLAYING":
                    dt = tl.last_updated_time
                    if dt.tzinfo is None: dt = dt.replace(tzinfo=timezone.utc)
                    pos += max(0,(datetime.now(timezone.utc)-dt).total_seconds())
            except Exception:
                pass
            items.append({"app": s.source_app_user_model_id, "title": props.title,
                          "artist": props.artist, "album": props.album_title,
                          "thumbnail": props.thumbnail is not None,
                          "status": playback.playback_status.name,
                          "position": max(0,min(pos-start,max(0,end-start))),
                          "duration": max(0,end-start),
                          "seekable": bool(playback.controls.is_playback_position_enabled and end>start)})
        except Exception as exc:
            items.append({"app": s.source_app_user_model_id, "error": str(exc)})
    from modules.browser_media import enrich_sessions
    return {"sessions": enrich_sessions(items)}

async def cover(track):
    app=track[0]
    mgr = await manager()
    for s in mgr.get_sessions():
        if s.source_app_user_model_id == app:
            props = await s.try_get_media_properties_async()
            if props is not None and (app,props.title,props.artist,props.album_title or "")==track:
                import asyncio
                return await asyncio.wait_for(artwork(props.thumbnail),timeout=3)
    return b""

async def control(app, action, fraction=None):
    mgr = await manager()
    for s in mgr.get_sessions():
        if s.source_app_user_model_id == app:
            methods = {"toggle": s.try_toggle_play_pause_async,
                       "next":s.try_skip_next_async, "previous":s.try_skip_previous_async}
            if action=="seek":
                if not s.get_playback_info().controls.is_playback_position_enabled:
                    raise RuntimeError("Player não permite mudar a posição")
                tl=s.get_timeline_properties()
                start=tl.start_time.total_seconds()
                end=tl.end_time.total_seconds()
                if end<=start:raise RuntimeError("Duração indisponível")
                position=start+(end-start)*max(0.,min(1.,float(fraction)))
                success=await s.try_change_playback_position_async(round(position*10_000_000))
            else:
                success=await methods[action]()
            if not success:
                raise RuntimeError("A sessão de mídia recusou o comando")
            return True
    raise RuntimeError("Sessão de mídia não encontrada")


# Browser sessions reveal media metadata, but not always the internet tab's URL.
BROWSERS=("chrome","msedge","microsoftedge","firefox","brave","opera","vivaldi")

PROVIDERS=("auto","youtube","spotify","browser")


def source_type(app):
    """Identify the provider only from the Windows session's application ID."""
    app=app.casefold() if isinstance(app,str) else ""
    if any(mark in app for mark in ("music.youtube.com","youtube music","youtubemusic","youtube_music","youtube-music","youtube.music")):return "youtube"
    if "spotify" in app:return "spotify"
    if "youtube" in app or any(name in app for name in BROWSERS):return "browser"
    return None


def session_source(session):
    """Return a trustworthy service ID, retaining generic browsers as fallback."""
    if not isinstance(session,dict):return None
    source=source_type(session.get("app"))
    inferred=session.get("provider")
    if source=="browser" and inferred in ("youtube","spotify"):return inferred
    return source


def select_session(sessions,previous=None,provider="auto"):
    """Select a matching GSMTC session; keep a playing/paused tie on the current app."""
    if provider not in PROVIDERS:provider="auto"
    candidates=[]
    for session in sessions or ():
        if not isinstance(session,dict) or not session.get("title"):continue
        source=session_source(session)
        if source and (provider=="auto" or source==provider or (provider=="browser" and source_type(session.get("app"))=="browser")):
            candidates.append(session)
    def score(s):
        source=session_source(s)
        return (s.get("status")=="PLAYING",s.get("app")==previous,
                source=="youtube",source=="spotify",bool(s.get("artist")))
    return max(candidates,key=score,default=None)


STATUS_PT={"PLAYING":"Tocando","PAUSED":"Pausada","STOPPED":"Parada","CHANGING":"Carregando","OPENED":"Pronta","CLOSED":"Fechada"}

def status_pt(status):
    return STATUS_PT.get(status,"Indisponível")
