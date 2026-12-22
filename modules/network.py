import psutil
import time

_previous=None

def snapshot():
    global _previous
    stats=psutil.net_if_stats()
    counters=psutil.net_io_counters(pernic=True)
    candidates=[k for k,v in stats.items() if v.isup and k in counters and not any(x in k.lower() for x in ("loopback","pseudo","vpn","virtual","vethernet","tunnel","tap-"))]
    if not candidates:
        _previous=None
        return {"adapter":None}
    def priority(k):
        return (k.lower().startswith(("ethernet","wi-fi","wlan")),stats[k].speed)
    k=max(candidates,key=priority)
    t=time.monotonic()
    c=counters[k]
    old=_previous
    _previous=(k,t,c)
    result={"adapter":k,"speed":stats[k].speed,"download_bytes_sec":None,"upload_bytes_sec":None}
    if old and old[0]==k and t>old[1]:
        for name,field in [("download","bytes_recv"),("upload","bytes_sent")]:
            result[name+"_bytes_sec"]=max(0,getattr(c,field)-getattr(old[2],field))/(t-old[1])
    return result

def rate(value):
    if value is None:return "—"
    v=value*8
    for unit in ("bps","kbps","Mbps","Gbps"):
        if v<1000 or unit=="Gbps":
            return (f"{v:.0f}" if v>=100 or unit=="bps" else f"{v:.1f}")+" "+unit
        v/=1000
