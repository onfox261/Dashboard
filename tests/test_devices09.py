import unittest
from unittest.mock import patch
from modules import devices

class DeviceTests(unittest.TestCase):
    def test_usb_filtering(self):
        records = [
            {"instance": r"USB\VID_1234&PID_1234\A", "description": "USB Composite Device", "bus": "Gaming Keyboard"},
            {"instance": r"USB\VID_1234&PID_1234&MI_00\A", "friendly": "Gaming Keyboard"},
            {"instance": r"USB\VID_1234&PID_5678\B", "friendly": "USB Root Hub", "service": "USBHUB3"},
            {"instance": r"ROOT\VIRTUAL\0", "friendly": "Virtual Controller"},
            {"instance": r"USB\VID_1234&PID_2222\C", "friendly": "Bluetooth Radio", "service": "BTHUSB"},
            {"instance": r"USB\VID_1234&PID_3333\D", "description": "USB Composite Device"},
        ]
        with patch.object(devices, "_enumerate_usb", return_value=records):
            self.assertEqual(devices.snapshot(), [{"name":"Gaming Keyboard","connected":True,"battery":None,"transport":"USB","kind":"keyboard"}])

    def test_merge(self):
        bt=[{"devices":[{"name":"Mouse","connected":False,"battery":None},
                        {"name":"mouse","connected":True,"battery":78},
                        {"name":"Gamepad","connected":False,"battery":None}]}]
        usb=[{"name":"mouse","connected":True,"battery":None},{"name":"Keyboard","connected":True}]
        merged=devices.merge_devices(bt,usb)
        self.assertEqual([d["name"] for d in merged],["Keyboard","mouse"])
        self.assertEqual(merged[1]["battery"],78)
        self.assertEqual(merged[1]["transport"],"Bluetooth")
        self.assertEqual(len(devices.merge_devices(bt,usb,show_bluetooth=False)),2)
        self.assertEqual(len(devices.merge_devices(bt,usb,show_usb=False,show_paired=True)),2)

if __name__=="__main__":
    unittest.main()
