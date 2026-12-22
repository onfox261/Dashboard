"""Read currently enumerated USB peripherals and merge them with Bluetooth."""
import ctypes as C
from ctypes import wintypes as W
import os
import re


class GUID(C.Structure):
    _fields_ = [("data1", W.DWORD), ("data2", W.WORD), ("data3", W.WORD), ("data4", W.BYTE * 8)]


class DEVPROPKEY(C.Structure):
    _fields_ = [("fmtid", GUID), ("pid", W.DWORD)]


# DEVPKEY_Device_BusReportedDeviceDesc (product string reported by the bus).
BUS_DESCRIPTION = DEVPROPKEY(
    GUID(0x540B947E, 0x8B40, 0x45BC, (W.BYTE * 8)(0xA8, 0xA2, 0x6A, 0x0B, 0x89, 0x4C, 0xBD, 0xA2)), 4
)


class SP_DEVINFO_DATA(C.Structure):
    _fields_ = [("cbSize", W.DWORD), ("ClassGuid", GUID), ("DevInst", W.DWORD), ("Reserved", C.c_size_t)]


def device_kind(name):
    n = name.casefold()
    for kind, words in (
        ("mouse", ("mouse", "trackpad", "touchpad")),
        ("keyboard", ("keyboard", "teclado")),
        ("gamepad", ("controller", "gamepad", "controle", "dualsense", "dualshock", "joystick", "xbox")),
        ("audio", ("headset", "headphone", "fone", "buds", "airpods", "speaker", "audio", "microphone", "microfone")),
        ("phone", ("phone", "iphone", "galaxy", "celular")),
        ("camera", ("camera", "câmera", "webcam")),
        ("storage", ("mass storage", "armazenamento", "flash drive", "pendrive")),
    ):
        if any(word in n for word in words):
            return kind
    return "usb"


def _generic(name):
    n = name.casefold()
    return any(x in n for x in (
        "usb composite device", "dispositivo usb composto", "dispositivo composto usb",
        "usb input device", "dispositivo de entrada usb", "generic usb device",
        "dispositivo usb genérico", "usb device", "dispositivo usb",
    ))


def _excluded(name, service, cls):
    n = name.casefold()
    service = service.casefold()
    cls = cls.casefold()
    if service in {"usbhub", "usbhub3", "usbxhci", "usbehci", "usbohci", "usbuhci", "bthusb"}:
        return True
    if cls in {"system", "bluetooth"}:
        return True
    return any(x in n for x in (
        "root hub", "generic hub", "usb hub", "hub usb", "hub raiz",
        "host controller", "controlador de host", "controlador host",
        "virtual", "bluetooth radio", "rádio bluetooth", "bluetooth adapter",
        "adaptador bluetooth",
    ))


def _physical_devices(records):
    """Choose useful names for directly connected USB VID/PID devnodes."""
    devices = []
    for record in records:
        instance = str(record.get("instance", ""))
        # Skip interfaces of a composite USB device. Count the parent once.
        if not re.match(r"^USB\\VID_[0-9A-F]{4}&PID_[0-9A-F]{4}(?:&[^\\]+)?\\", instance, re.I):
            continue
        if "&MI_" in instance.split("\\", 2)[1].upper():
            continue
        service = str(record.get("service") or "")
        cls = str(record.get("class") or "")
        desc = str(record.get("description") or "")
        names = [str(record.get(k) or "").strip() for k in ("friendly", "bus", "description")]
        name = next((n for n in names if n and not _generic(n)), "")
        if not name or _excluded(name, service, cls) or _excluded(desc, service, cls):
            continue
        kind = device_kind(name)
        if kind == "usb":
            kind = {"mouse": "mouse", "keyboard": "keyboard", "image": "camera", "camera": "camera", "diskdrive": "storage"}.get(cls.casefold(), "usb")
        devices.append({"name": name, "connected": True, "battery": None, "transport": "USB", "kind": kind})
    return merge_devices([], devices)


def _enumerate_usb():
    api = C.WinDLL("setupapi", use_last_error=True)
    api.SetupDiGetClassDevsW.argtypes = [C.POINTER(GUID), W.LPCWSTR, W.HWND, W.DWORD]
    api.SetupDiGetClassDevsW.restype = W.HANDLE
    api.SetupDiEnumDeviceInfo.argtypes = [W.HANDLE, W.DWORD, C.POINTER(SP_DEVINFO_DATA)]
    api.SetupDiEnumDeviceInfo.restype = W.BOOL
    api.SetupDiGetDeviceRegistryPropertyW.argtypes = [
        W.HANDLE, C.POINTER(SP_DEVINFO_DATA), W.DWORD, C.POINTER(W.DWORD),
        C.POINTER(W.BYTE), W.DWORD, C.POINTER(W.DWORD)
    ]
    api.SetupDiGetDeviceRegistryPropertyW.restype = W.BOOL
    api.SetupDiGetDeviceInstanceIdW.argtypes = [
        W.HANDLE, C.POINTER(SP_DEVINFO_DATA), W.LPWSTR, W.DWORD, C.POINTER(W.DWORD)
    ]
    api.SetupDiGetDeviceInstanceIdW.restype = W.BOOL
    api.SetupDiGetDevicePropertyW.argtypes = [
        W.HANDLE, C.POINTER(SP_DEVINFO_DATA), C.POINTER(DEVPROPKEY), C.POINTER(W.DWORD),
        C.POINTER(W.BYTE), W.DWORD, C.POINTER(W.DWORD), W.DWORD
    ]
    api.SetupDiGetDevicePropertyW.restype = W.BOOL
    api.SetupDiDestroyDeviceInfoList.argtypes = [W.HANDLE]
    api.SetupDiDestroyDeviceInfoList.restype = W.BOOL
    handle = api.SetupDiGetClassDevsW(None, "USB", None, 0x02 | 0x04)  # PRESENT | ALLCLASSES
    if handle == C.c_void_p(-1).value:
        raise C.WinError(C.get_last_error())

    def property_text(dev, prop, bus=False):
        dtype, needed = W.DWORD(), W.DWORD()
        buf = C.create_unicode_buffer(2048)
        ptr = C.cast(buf, C.POINTER(W.BYTE))
        size = C.sizeof(buf)
        if bus:
            ok = api.SetupDiGetDevicePropertyW(handle, C.byref(dev), C.byref(BUS_DESCRIPTION), C.byref(dtype), ptr, size, C.byref(needed), 0)
        else:
            ok = api.SetupDiGetDeviceRegistryPropertyW(handle, C.byref(dev), prop, C.byref(dtype), ptr, size, C.byref(needed))
        return buf.value if ok else ""

    result = []
    try:
        index = 0
        while True:
            dev = SP_DEVINFO_DATA()
            dev.cbSize = C.sizeof(dev)
            if not api.SetupDiEnumDeviceInfo(handle, index, C.byref(dev)):
                error = C.get_last_error()
                if error == 259:  # ERROR_NO_MORE_ITEMS
                    break
                raise C.WinError(error)
            index += 1
            instance = C.create_unicode_buffer(1024)
            if not api.SetupDiGetDeviceInstanceIdW(handle, C.byref(dev), instance, len(instance), None):
                continue
            result.append({
                "instance": instance.value,
                "friendly": property_text(dev, 12),  # SPDRP_FRIENDLYNAME
                "description": property_text(dev, 0),
                "service": property_text(dev, 4),
                "class": property_text(dev, 7),
                "bus": property_text(dev, None, bus=True),
            })
    finally:
        api.SetupDiDestroyDeviceInfoList(handle)
    return result


def snapshot():
    """Return present USB peripherals without changing any device settings."""
    if os.name != "nt":
        return []
    return _physical_devices(_enumerate_usb())


def merge_devices(bluetooth_groups, usb_devices, show_bluetooth=True, show_usb=True, show_paired=False):
    """Flatten, filter and deduplicate the two inventories without inventing status."""
    merged = {}
    def add(device, transport):
        name = str(device.get("name") or "").strip()
        if not name or (not device.get("connected") and not show_paired):
            return
        battery = device.get("battery")
        if not isinstance(battery, (int, float)) or not 0 <= battery <= 100:
            battery = None
        kind = device.get("kind") or device_kind(name)
        if kind == "usb" and transport == "Bluetooth":
            kind = "bluetooth"
        item = {"name": name, "connected": bool(device.get("connected")),
                "battery": battery, "transport": transport, "kind": kind}
        key = name.casefold()
        current = merged.get(key)
        if current is None or (item["connected"], item["battery"] is not None) > (current["connected"], current["battery"] is not None):
            merged[key] = item

    if show_bluetooth:
        for group in bluetooth_groups or []:
            for device in group.get("devices") or []:
                add(device, "Bluetooth")
    if show_usb:
        for device in usb_devices or []:
            add(device, "USB")
    return sorted(merged.values(), key=lambda d: (not d["connected"], d["name"].casefold()))
