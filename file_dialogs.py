"""Native Windows file dialogs.

These replace tkinter, which was being created on the hotkey listener thread (never destroyed and
not thread safe). Call from the Kivy main thread; rendering pauses while the dialog is open, but
input sampling and recording keep running on their own thread.
"""
import os

import pywintypes
import win32con
import win32gui
from kivy.core.window import Window

import track_file

FLAGS = win32con.OFN_EXPLORER | win32con.OFN_NOCHANGEDIR


def _owner():
    try:
        return Window.get_window_info().window
    except Exception:
        return None


def _run(dialog, **kwargs):
    try:
        path, _, _ = dialog(hwndOwner=_owner(), **kwargs)
        return path
    except pywintypes.error as e:
        if e.winerror == 0:  # Cancelled.
            return None
        raise


def open_file(title, filter_name, pattern):
    """pattern may list several, e.g. "*.json;*.mp4"."""
    return _run(win32gui.GetOpenFileNameW, Title=title, Filter=f"{filter_name}\0{pattern}\0",
                Flags=FLAGS | win32con.OFN_FILEMUSTEXIST)


def save_file(title, filter_name, pattern, default_extension, file_name=""):
    return _run(win32gui.GetSaveFileNameW, Title=title, Filter=f"{filter_name}\0{pattern}\0",
                DefExt=default_extension, File=file_name, Flags=FLAGS | win32con.OFN_OVERWRITEPROMPT)


def save_recording(title, suggested="", with_video=False):
    """Where to save a recording: its path without an extension (it's a .json, and a .mp4 if it has
    video), or None if cancelled. Asks before replacing what's there."""
    path = _run(win32gui.GetSaveFileNameW, Title=title, Filter="Recordings (*.json)\0*.json\0", File=suggested,
                Flags=FLAGS)
    if not path:
        return None
    base = track_file.base_name(path)
    existing = [os.path.basename(base + ext) for ext in ((".json", ".mp4") if with_video else (".json",)) if os.path.exists(base + ext)]
    if existing and win32gui.MessageBox(_owner(), f"{' and '.join(existing)} already exist{'s' * (len(existing) == 1)}. "
                                                  "Replace?", title,
                                        win32con.MB_YESNO | win32con.MB_ICONWARNING | win32con.MB_DEFBUTTON2) != win32con.IDYES:
        return None
    return base


def ask_save(title, message):
    """Save / Don't save / Cancel. Returns "save", "discard" or "cancel"."""
    answer = win32gui.MessageBox(_owner(), message, title,
                                 win32con.MB_YESNOCANCEL | win32con.MB_ICONWARNING | win32con.MB_DEFBUTTON1)
    return {win32con.IDYES: "save", win32con.IDNO: "discard"}.get(answer, "cancel")
