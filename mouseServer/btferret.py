import os
import threading

import btfpy


class btferret:
    def __init__(self, config_path=None):
        self._reportmap = [
            0x05,
            0x01,
            0x09,
            0x02,
            0xA1,
            0x01,
            0x85,
            0x01,
            0x09,
            0x01,
            0xA1,
            0x00,
            0x05,
            0x09,
            0x19,
            0x01,
            0x29,
            0x03,
            0x15,
            0x00,
            0x25,
            0x01,
            0x95,
            0x03,
            0x75,
            0x01,
            0x81,
            0x02,
            0x95,
            0x01,
            0x75,
            0x05,
            0x81,
            0x01,
            0x05,
            0x01,
            0x09,
            0x30,
            0x09,
            0x31,
            0x15,
            0x81,
            0x25,
            0x7F,
            0x75,
            0x08,
            0x95,
            0x02,
            0x81,
            0x06,
            0xC0,
            0xC0,
        ]
        self._report = [0, 0, 0]
        self._name = "HID"
        self._appear = [0xC2, 0x03]
        self._pnpinfo = [0x02, 0x6B, 0x1D, 0x46, 0x02, 0x37, 0x05]
        self._protocolmode = [0x01]
        self._hidinfo = [0x01, 0x11, 0x00, 0x02]
        self._reportindex = -1
        self._node = 0
        self._server_thread = None
        resolved_path = config_path or os.path.join(os.path.dirname(__file__), "mouse.txt")
        self._init_blue(resolved_path)

    def _init_blue(self, config_path):
        if btfpy.Init_blue(config_path) == 0:
            raise RuntimeError("Init_blue failed")

        if btfpy.Localnode() != 1:
            address = btfpy.Device_address(btfpy.Localnode())
            raise RuntimeError(f"Edit {config_path} to set ADDRESS = {address}")

        self._node = btfpy.Localnode()
        self._reportindex = self._find_report_index()
        self._write_characteristics()
        self._set_random_address()
        btfpy.Set_le_wait(20000)
        btfpy.Le_pair(btfpy.Localnode(), btfpy.JUST_WORKS, 0)
        btfpy.Set_flags(btfpy.FAST_TIMER, btfpy.FLAG_ON)
        self._start_server()

    def _start_server(self):
        self._server_thread = threading.Thread(
            target=btfpy.Le_server,
            args=(self._lecallback, 20),
            daemon=True,
        )
        self._server_thread.start()

    def _find_report_index(self):
        uuid = [0x2A, 0x4D]
        reportindex = btfpy.Find_ctic_index(self._node, btfpy.UUID_2, uuid)
        if reportindex < 0:
            raise RuntimeError("Failed to find Report characteristic")
        return reportindex

    def _write_characteristics(self):
        uuid = [0x2A, 0x00]
        btfpy.Write_ctic(
            self._node, btfpy.Find_ctic_index(self._node, btfpy.UUID_2, uuid), self._name, 0
        )

        uuid = [0x2A, 0x01]
        btfpy.Write_ctic(
            self._node, btfpy.Find_ctic_index(self._node, btfpy.UUID_2, uuid), self._appear, 0
        )

        uuid = [0x2A, 0x4E]
        btfpy.Write_ctic(
            self._node,
            btfpy.Find_ctic_index(self._node, btfpy.UUID_2, uuid),
            self._protocolmode,
            0,
        )

        uuid = [0x2A, 0x4A]
        btfpy.Write_ctic(
            self._node, btfpy.Find_ctic_index(self._node, btfpy.UUID_2, uuid), self._hidinfo, 0
        )

        uuid = [0x2A, 0x4B]
        btfpy.Write_ctic(
            self._node, btfpy.Find_ctic_index(self._node, btfpy.UUID_2, uuid), self._reportmap, 0
        )

        uuid = [0x2A, 0x4D]
        btfpy.Write_ctic(
            self._node, btfpy.Find_ctic_index(self._node, btfpy.UUID_2, uuid), self._report, 0
        )

        uuid = [0x2A, 0x50]
        btfpy.Write_ctic(
            self._node, btfpy.Find_ctic_index(self._node, btfpy.UUID_2, uuid), self._pnpinfo, 0
        )

    def _set_random_address(self):
        randadd = [0xD3, 0x56, 0xD6, 0x74, 0x33, 0x05]
        btfpy.Set_le_random_address(randadd)

    def _lecallback(self, clientnode, op, cticn):
        if op == btfpy.LE_DISCONNECT:
            return btfpy.SERVER_EXIT
        return btfpy.SERVER_CONTINUE

    def sendMove(self, button, dx, dy):
        self._ensure_range(dx, "dx")
        self._ensure_range(dy, "dy")

        ux = dx + 256 if dx < 0 else dx
        uy = dy + 256 if dy < 0 else dy

        btfpy.Write_ctic(self._node, self._reportindex, [button, ux, uy], 0)

    def close(self):
        btfpy.Close_all()

    @staticmethod
    def _ensure_range(value, name):
        if value < -127 or value > 127:
            raise ValueError(f"{name} out of range: {value}")
