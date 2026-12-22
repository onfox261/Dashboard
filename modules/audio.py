"""Core Audio: volume and mute operations only on explicit UI actions."""
from contextlib import contextmanager

@contextmanager
def audio_context():
    import comtypes
    from pycaw.pycaw import AudioUtilities
    comtypes.CoInitialize()
    try:
        yield AudioUtilities
    finally:
        comtypes.CoUninitialize()

def snapshot():
    with audio_context() as api:
        device = api.GetSpeakers()
        if device is None:
            return {"available": False, "reason": "Sem saída padrão"}
        endpoint = device.EndpointVolume
        sessions = []
        for s in api.GetAllSessions():
            try:
                v = s.SimpleAudioVolume
                try:path=s.Process.exe() if s.Process else None
                except Exception:path=None
                sessions.append({"id": s.InstanceIdentifier, "exe":path,
                    "name": s.Process.name() if s.Process else "Sistema",
                    "volume": round(v.GetMasterVolume() * 100),
                    "muted": bool(v.GetMute())})
            except Exception:
                continue
        return {"available": True, "device": device.FriendlyName,
                "master": round(endpoint.GetMasterVolumeLevelScalar() * 100),
                "muted": bool(endpoint.GetMute()), "sessions": sessions}

def control(target, operation, value):
    with audio_context() as api:
        if target == "master":
            v = api.GetSpeakers().EndpointVolume
            if operation == "volume":
                v.SetMasterVolumeLevelScalar(max(0,min(100,value))/100, None)
                if value > 0 and v.GetMute():
                    v.SetMute(False, None)
            else:
                v.SetMute(bool(value), None)
        else:
            for s in api.GetAllSessions():
                if s.InstanceIdentifier == target:
                    v = s.SimpleAudioVolume
                    if operation == "volume":
                        v.SetMasterVolume(max(0,min(100,value))/100, None)
                        if value > 0 and v.GetMute():
                            v.SetMute(False, None)
                    else:
                        v.SetMute(bool(value), None)
                    break
            else:
                raise RuntimeError("Sessão de áudio não está mais disponível")
    return True

def outputs():
    with audio_context() as api:
        current=api.GetSpeakers()
        return [(d.id,d.FriendlyName,d.id==getattr(current,"id",None)) for d in api.GetAllDevices(0,1)]

def choose_output(identifier):
    with audio_context() as api:
        from pycaw.constants import ERole
        if identifier not in {d.id for d in api.GetAllDevices(0,1)}:
            raise RuntimeError("Dispositivo não disponível")
        api.SetDefaultDevice(identifier,[ERole.eConsole,ERole.eMultimedia])
        return api.GetSpeakers().id==identifier

def microphone(mute=None):
    with audio_context() as api:
        mic=api.CreateDevice(api.GetMicrophone())
        if mute is not None:mic.EndpointVolume.SetMute(bool(mute),None)
        return bool(mic.EndpointVolume.GetMute())


def profile_key(session):
    """Match executable paths across restarts, with a conservative name fallback."""
    return (session.get("exe") or session["name"]).casefold()

def capture_profile(data):
    return {"master":data["master"],"muted":data["muted"],
            "apps":{profile_key(s):{"volume":s["volume"],"muted":s["muted"]} for s in data["sessions"]}}

def apply_profile(profile):
    with audio_context() as api:
        v=api.GetSpeakers().EndpointVolume
        v.SetMasterVolumeLevelScalar(max(0,min(100,profile["master"]))/100,None)
        v.SetMute(bool(profile["muted"]),None)
        applied=0
        for s in api.GetAllSessions():
            try:
                proc=s.Process
                try:path=proc.exe() if proc else None
                except Exception:path=None
                key=profile_key({"exe":path,"name":proc.name() if proc else "Sistema"})
                setting=profile["apps"].get(key)
                if setting is None:continue
                v=s.SimpleAudioVolume
                v.SetMasterVolume(max(0,min(100,setting["volume"]))/100,None)
                v.SetMute(bool(setting["muted"]),None)
                applied+=1
            except Exception:continue
    return applied
