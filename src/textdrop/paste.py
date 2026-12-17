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
import sys
import threading

import pyautogui

from .clipboard import ClipboardUnavailable, temporary_clipboard_text

# --- editable-target detection (Windows) -----------------------------------

_EDITABLE_CLASSES = frozenset({
    "edit", "richedit20w", "richedit50w", "scintilla",
    "textedit", "afx:", "internet explorer_server",
    "rctrl_renwnd32",  # some rich-text hosts
    "codewindow",       # some IDE editor panes
})


def is_editable_target() -> bool:
    """Check whether the foreground window likely accepts text input."""
    if sys.platform != "win32":
        return True  # can't check on other platforms
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()

        # Skip check if foreground window belongs to TextDrop itself
        pid = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value == os.getpid():
            return True

        buf = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(hwnd, buf, 256)
        cls = buf.value.lower()
        return any(hint in cls for hint in _EDITABLE_CLASSES)
    except Exception:
        return True  # if detection fails, allow paste


# --- paste / replace / key-press -------------------------------------------

_input_lock = threading.Lock()


def paste_text(text: str, auto_enter: str = "", replace: bool = False) -> None:
    with _input_lock, temporary_clipboard_text(text) as still_current:
        pyautogui.PAUSE = 0.02
        if replace and text:
            pyautogui.hotkey("ctrl", "a")
        if not still_current():
            raise ClipboardUnavailable("The clipboard changed before pasting.")
        pyautogui.hotkey("ctrl", "v")
        if auto_enter:
            pyautogui.hotkey(*auto_enter.split("+"))


def press_key(key_name: str) -> None:
    """Simulate a single key press (esc, tab, up, down, …)."""
    with _input_lock:
        pyautogui.PAUSE = 0.02
        pyautogui.press(key_name)
