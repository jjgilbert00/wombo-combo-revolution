"""Opening the app from outside it: a file from Explorer, or the hub's "Open in Wombo Combo" links.

Windows starts a new copy of the app for each. If one is running already, the new one leaves it a note
of what to open and closes, so it opens there. That happens before the window is made (main.py calls
hand_over() first), so nothing flashes up. Links work once the player turns on Settings > Open hub
links, which tells Windows, for their account only, that this app opens them.
"""
import ctypes
import os
import sys
import winreg

import win32api
import win32event
import winerror

from hub import app_link

DATA = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "wombocombo")  # Kivy's user_data_dir.
NOTE = "open-next.txt"
KEY = r"Software\Classes\wombocombo"


def to_open(arguments):
    """What the command line asks to open: a hub link or a recording's file. None for nothing."""
    return next((arg for arg in arguments if app_link(arg) or arg.lower().endswith((".json", ".mp4"))), None)


class Running:
    """Which copy of the app is the running one: the first to ask is, for as long as it lives."""

    def __init__(self, folder=DATA, name=r"Local\WomboComboApp"):
        self.note = os.path.join(folder, NOTE)
        self._mutex = win32event.CreateMutex(None, False, name)  # Held open until the app ends.
        self.first = win32api.GetLastError() != winerror.ERROR_ALREADY_EXISTS

    def hand_over(self, arguments):
        """True if a copy that's running already was asked to open it instead, and this one can go."""
        wanted = to_open(arguments)
        if self.first or not wanted:
            return False
        try:
            os.makedirs(os.path.dirname(self.note), exist_ok=True)
            with open(self.note + ".tmp", "w", encoding="utf-8") as fout:
                fout.write(wanted if app_link(wanted) else os.path.abspath(wanted))
            os.replace(self.note + ".tmp", self.note)
        except OSError:
            return False  # Open it here, then.
        ctypes.windll.user32.AllowSetForegroundWindow(-1)  # The click was here: let that window come forward.
        return True

    def has_been_asked(self):
        """Whether another copy asked this one to open something. Cheap enough to call often."""
        return os.path.exists(self.note)

    def asked(self):
        """What another copy asked this one to open since the last call, or None."""
        if not self.has_been_asked():
            return None
        try:
            with open(self.note, encoding="utf-8") as fin:
                wanted = fin.read(4000)
            os.remove(self.note)
        except (OSError, ValueError):
            return None  # Another copy got to it first.
        return to_open([wanted])

    def forget(self):
        """Drops a note left for a copy that ended before reading it."""
        try:
            os.remove(self.note)
        except OSError:
            pass


# ---- Telling Windows ------------------------------------------------------------------------------

def command():
    """What Windows runs for a link: this app, packaged or from source."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" "%1"'
    return f'"{sys.executable}" "{os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.py")}" "%1"'


def _registered():
    try:
        return winreg.QueryValue(winreg.HKEY_CURRENT_USER, rf"{KEY}\shell\open\command")
    except OSError:
        return None


def register():
    """Makes this copy of the app the one that opens hub links. Raises OSError if Windows won't."""
    if _registered() == command():
        return
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, KEY) as key:
        winreg.SetValueEx(key, "", 0, winreg.REG_SZ, "URL:Wombo Combo")
        winreg.SetValueEx(key, "URL Protocol", 0, winreg.REG_SZ, "")
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"{KEY}\shell\open\command") as key:
        winreg.SetValueEx(key, "", 0, winreg.REG_SZ, command())


def unregister():
    for path in (rf"{KEY}\shell\open\command", rf"{KEY}\shell\open", rf"{KEY}\shell", KEY):
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, path)
        except FileNotFoundError:
            pass
