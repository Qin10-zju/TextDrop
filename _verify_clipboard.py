"""Check real Win32 clipboard formats on a fresh noninteractive window station.

Run this file as a standalone Python process. Never fall back to the desktop.
"""

import ctypes as ct
import struct
import sys
import uuid
from contextlib import ExitStack
from ctypes import wintypes as win
from pathlib import Path


def isolated_station():
    user = ct.WinDLL("user32", use_last_error=True)

    def api(name, result, *args):
        fn = getattr(user, name)
        fn.restype, fn.argtypes = result, args
        return fn

    handle, ptr = win.HANDLE, win.LPVOID
    current = api("GetProcessWindowStation", handle)
    create = api("CreateWindowStationW", handle, win.LPCWSTR, win.DWORD, win.DWORD, ptr)
    select = api("SetProcessWindowStation", win.BOOL, handle)
    desktop = api("CreateDesktopW", handle, win.LPCWSTR, ptr, ptr, win.DWORD, win.DWORD, ptr)
    attach = api("SetThreadDesktop", win.BOOL, handle)
    original = current()
    station = create("TextDropTest" + uuid.uuid4().hex, 0, 0xF037F, None)
    if not original or not station or station == original or not select(station) or current() != station:
        raise RuntimeError("Cannot isolate the clipboard, test stopped.")
    desk = desktop("Test", None, None, 0, 0xF01FF, None)
    if not desk or not attach(desk) or current() != station:
        raise RuntimeError("Cannot attach the private test desktop, test stopped.")
    # Both handles are owned solely by this short-lived child process.


def verify():
    isolated_station()
    sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
    from textdrop import clipboard as cb

    window = cb._create_window(0, "STATIC", None, 0x80000000, 0, 0, 0, 0, None, None, None, None)
    if not window:
        raise ct.WinError(ct.get_last_error())

    def install(formats):
        with ExitStack() as resources, cb._opened_clipboard(window):
            cb._install([cb._data_from_bytes(fmt, raw, resources) for fmt, raw in formats])

    def read(fmt, size):
        with cb._opened_clipboard(window):
            handle = cb._get(fmt)
            assert handle
            view = cb._lock(handle)
            assert view
            try:
                return ct.string_at(view, size)
            finally:
                cb._unlock(handle)

    def uni(text):
        return (text + "\0").encode("utf-16-le")

    try:
        with cb._opened_clipboard(window):
            if cb._enum_formats(0):
                raise RuntimeError("Expected an empty, isolated station.")
        rtf = cb._register_format("Rich Text Format")
        bitmap = struct.pack("<IiiHHIIiiII", 40, 1, 1, 1, 32, 0, 4, 0, 0, 0, 0) + bytes([0, 0, 255, 0])
        files = struct.pack("<IiiII", 20, 0, 0, 0, 1) + uni("C:\\Example\\file.txt\0")
        for kind, formats in [
            ("text + RTF", [(13, uni("原文")), (rtf, b"{\\rtf1 Test}\0")]),
            ("DIB", [(8, bitmap)]),
            ("file list", [(15, files)]),
        ]:
            install(formats)
            with cb.temporary_clipboard_text("draft") as owns:
                assert owns() and read(13, len(uni("draft"))) == uni("draft")
            for fmt, raw in formats:
                assert read(fmt, len(raw)) == raw
            print("PASS restore", kind)
        with cb.temporary_clipboard_text("draft") as owns:
            install([(13, uni("new"))])
            assert not owns()
        assert read(13, len(uni("new"))) == uni("new")
        virtual = cb._register_format("FileGroupDescriptorW")
        install([(virtual, b"data")])
        try:
            with cb.temporary_clipboard_text("draft"):
                raise AssertionError("Virtual file was replaced")
        except cb.ClipboardUnavailable:
            assert read(virtual, 4) == b"data"
        print("PASS newer copy wins, unsupported format remains intact")
    finally:
        cb._destroy_window(window)


if __name__ == "__main__":
    verify()
