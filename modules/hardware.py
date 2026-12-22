"""Leituras reais de recursos, sem sensores inventados."""
from time import monotonic
from threading import Lock
_sensor_lock=Lock()
_sensor_cache=(0,{})

def temperatures():
    """Read optional real sensors; never infer CPU temperature from ACPI zones."""
    global _sensor_cache
    import psutil,shutil,subprocess
    with _sensor_lock:
        now=monotonic()
        if now<_sensor_cache[0]:return dict(_sensor_cache[1])
        values={}
        try:
            for name,entries in getattr(psutil,"sensors_temperatures",lambda:{})().items():
                if name.lower() in ("coretemp","k10temp","cpu_thermal"):
                    readings=[float(x.current) for x in entries if x.current is not None]
                    if readings:values["cpu"]=max(readings)
        except (OSError,ValueError,AttributeError,NotImplementedError):pass
        try:
            exe=shutil.which("nvidia-smi")
            if exe:
                result=subprocess.run([exe,"--query-gpu=temperature.gpu","--format=csv,noheader,nounits"],
                    capture_output=True,text=True,timeout=2,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                if result.returncode==0:
                    readings=[float(line.strip()) for line in result.stdout.splitlines() if line.strip().isdigit()]
                    if readings:values["gpu"]=max(readings)
        except (OSError,ValueError,subprocess.TimeoutExpired):pass
        _sensor_cache=(now+25,values)
        return dict(values)

def snapshot():
    from modules.gpu import usage as gpu_usage
    import psutil
    import time
    cpu = psutil.cpu_percent(interval=0.2)
    ram = psutil.virtual_memory()
    disks = []
    for p in psutil.disk_partitions():
        try:
            usage = psutil.disk_usage(p.mountpoint)
            disks.append({"mount": p.mountpoint, "percent": usage.percent})
        except OSError:
            continue
    return {"cpu_percent": cpu, "ram_percent": ram.percent,
            "uptime_seconds": int(time.time() - psutil.boot_time()), "disks": disks,
            "gpu": gpu_usage(), "temperature": temperatures(),
            "ram_total":ram.total,"ram_available":ram.available}

