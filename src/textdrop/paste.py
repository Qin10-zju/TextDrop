# Copyright (C) 2026  alone-tree
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

import ctypes
import os
import threading
import time
from contextlib import contextmanager
from ctypes import wintypes

import pyautogui

from .clipboard import ClipboardRestoreError, ClipboardUnavailable, temporary_clipboard_text
from .delivery import DeliveryUncertain, InputBusy, TargetChanged

_user32 = ctypes.WinDLL("user32")
_foreground = _user32.GetForegroundWindow
_foreground.argtypes = ()
_foreground.restype = wintypes.HWND
_window_pid = _user32.GetWindowThreadProcessId
_window_pid.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.DWORD))
_window_pid.restype = wintypes.DWORD


def _target() -> tuple[int, int]:
    # Don't classify arbitrary browser/editor widgets by window class, or collect titles.
    hwnd = _foreground()
    pid = wintypes.DWORD()
    if not hwnd or not _window_pid(hwnd, ctypes.byref(pid)) or pid.value == os.getpid():
        raise TargetChanged
    return hwnd, pid.value


_input_lock = threading.Lock()


@contextmanager
def _input_slot():
    if not _input_lock.acquire(blocking=False):
        raise InputBusy
    try:
        pyautogui.PAUSE = 0.02
        yield
    finally:
        _input_lock.release()


def paste_text(text: str, auto_enter: str = "", replace: bool = False) -> None:
    with _input_slot():
        initial = _target()
        # A clipboard owner providing delayed formats can stall snapshotting.
        deadline = time.monotonic() + 1.5
        attempted = False
        try:
            with temporary_clipboard_text(text) as still_current:
                def issue(*keys: str) -> None:
                    nonlocal attempted
                    if not still_current():
                        raise ClipboardUnavailable("The clipboard changed during delivery.")
                    if time.monotonic() > deadline:
                        raise InputBusy
                    if _target() != initial:
                        raise TargetChanged
                    attempted = True
                    pyautogui.hotkey(*keys)

                if replace and text:
                    issue("ctrl", "a")
                issue("ctrl", "v")
                if auto_enter:
                    issue("enter")
        except ClipboardRestoreError:
            # The context manager only raises this after the entire key sequence succeeded.
            raise
        except Exception as exc:
            if attempted:
                raise DeliveryUncertain from exc
            raise


def press_key(key_name: str) -> None:
    with _input_slot():
        _target()
        try:
            pyautogui.press(key_name)
        except Exception as exc:
            raise DeliveryUncertain from exc
