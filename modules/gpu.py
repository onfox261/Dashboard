"""Windows GPU engine counters. Report the busiest physical engine."""
import ctypes as c
from collections import defaultdict
from time import monotonic
import re
from threading import Lock

class Item(c.Structure):
    _fields_=[("name",c.c_wchar_p),("status",c.c_uint32),("value",c.c_double)]

pdh=c.WinDLL("pdh")
query=c.c_void_p()
counter=c.c_void_p()
lock=Lock()
retry=0

def usage():
    global retry
    with lock:
        if monotonic()<retry:return None
        try:
            if not query.value:
                if pdh.PdhOpenQueryW(None,0,c.byref(query)):raise OSError()
                if pdh.PdhAddEnglishCounterW(query,r"\GPU Engine(*)\Utilization Percentage",0,c.byref(counter)):raise OSError()
                pdh.PdhCollectQueryData(query)
                return None
            if pdh.PdhCollectQueryData(query):raise OSError()
            size=c.c_uint32();count=c.c_uint32()
            get=pdh.PdhGetFormattedCounterArrayW
            get(counter,0x200,c.byref(size),c.byref(count),None)
            if not 0<size.value<16000000:return None
            buf=c.create_string_buffer(size.value)
            if get(counter,0x200,c.byref(size),c.byref(count),buf):return None
            totals=defaultdict(float)
            for x in (Item*count.value).from_buffer(buf):
                if x.status in (0,1) and x.name:
                    totals[re.sub(r"^pid_\d+_","",x.name)]+=max(0,x.value)
            return round(min(100,max(totals.values())),1) if totals else None
        except (OSError,ValueError,AttributeError):
            if query.value:pdh.PdhCloseQuery(query)
            query.value=None;retry=monotonic()+30
            return None
