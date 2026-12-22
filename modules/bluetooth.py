"""Enumera dispositivos Classic e LE, sem iniciar pareamento."""
BATTERY="{104EA319-6EE2-4701-BD47-8DDBF425BBE5} 2"
def battery(device):
    try:
        value=device.properties[BATTERY]
        if hasattr(value,"get_uint8"):value=value.get_uint8()
        return int(value) if 0<=int(value)<=100 else None
    except Exception:return None

async def snapshot():
    from winrt.windows.devices.bluetooth import BluetoothDevice, BluetoothLEDevice, BluetoothConnectionStatus
    from winrt.windows.devices.enumeration import DeviceInformation
    result = []
    for cls, kind in [(BluetoothDevice, "Classic"), (BluetoothLEDevice, "LE")]:
        paired = await DeviceInformation.find_all_async(cls.get_device_selector_from_pairing_state(True), [BATTERY])
        connected = await DeviceInformation.find_all_async(cls.get_device_selector_from_connection_status(BluetoothConnectionStatus.CONNECTED), [BATTERY])
        connected_ids = {d.id for d in connected}
        by_id = {d.id:d for d in paired}
        by_id.update({d.id:d for d in connected})
        result.append({"type":kind,"paired":len(paired),"connected":len(connected_ids),
                       "devices":[{"name":d.name or "Sem nome","connected":d.id in connected_ids,
                                   "battery":battery(d)} for d in by_id.values()]})
    return result
