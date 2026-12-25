"""Which program is the game: the window in front on the screen being captured."""
import ctypes
import os
from ctypes import wintypes

import win32api
import win32con
import win32gui
import win32process

# Never the game, though often in front of it or beside it. Their sound stays out of recordings.
NOT_GAMES = set("""
    discord discordptb discordcanary slack teams ms-teams zoom skype telegram whatsapp signal
    spotify itunes applemusic vlc foobar2000 musicbee wmplayer music.ui video.ui mpc-hc64 tidal
    chrome msedge firefox brave opera opera_gx vivaldi iexplore arc zen thunderbird outlook olk
    steam steamwebhelper epicgameslauncher battle.net eadesktop ubisoftconnect galaxyclient playnite.desktopapp
    obs64 obs32 medal rtss msiafterburner gamebar gamebarftserver
    explorer searchhost searchapp startmenuexperiencehost shellexperiencehost textinputhost lockapp taskmgr
    systemsettings notepad code cursor devenv claude windowsterminal cmd powershell pwsh wsl mstsc winword excel
""".split()) | {"nvidia overlay", "nvidia share", "nvidia app", "streamlabs obs", "streamlabs desktop"}
SMALLEST = (320, 240)  # Pixels: anything smaller is a pop-up, not a game.
_kernel32 = ctypes.WinDLL("kernel32")
_kernel32.OpenProcess.restype = wintypes.HANDLE
CLOAKED = 14  # DWMWA_CLOAKED: Windows keeps some closed apps' windows "visible" but undrawn.


def find_game(monitor=None, windows=None, front=None):
    """(process id, program name) of the game, or None. Looks at the window being used first, then down
    from the top one; only on the monitor (its handle), if given. windows and front are for tests."""
    windows = _windows() if windows is None else windows
    front = win32gui.GetForegroundWindow() if front is None else front
    for window in sorted(windows, key=lambda window: window["handle"] != front):  # Otherwise in order.
        if monitor and window["monitor"] != monitor:
            continue
        if window["process"] == os.getpid() or window["name"].lower() in NOT_GAMES:
            continue
        if window["size"][0] >= SMALLEST[0] and window["size"][1] >= SMALLEST[1]:
            return window["process"], window["name"]
    return None


def _windows():
    """The windows on screen, topmost first."""
    found = []

    def look(handle, _):
        try:
            if not win32gui.IsWindowVisible(handle) or win32gui.IsIconic(handle) or _cloaked(handle):
                return
            if win32gui.GetWindowLong(handle, win32con.GWL_EXSTYLE) & win32con.WS_EX_TOOLWINDOW:
                return
            process = win32process.GetWindowThreadProcessId(handle)[1]
            name = _program(process)
            if name.lower() == "applicationframehost":  # A Store app: this is only the frame around it.
                process = _inside(handle, process)
                name = _program(process)
            left, top, right, bottom = win32gui.GetWindowRect(handle)
            found.append({"handle": handle, "process": process, "name": name, "size": (right - left, bottom - top),
                          "monitor": int(win32api.MonitorFromWindow(handle, win32con.MONITOR_DEFAULTTONEAREST))})
        except win32gui.error:
            pass  # It closed meanwhile.

    win32gui.EnumWindows(look, None)
    return found


def _cloaked(handle):
    value = wintypes.DWORD()
    ctypes.windll.dwmapi.DwmGetWindowAttribute(wintypes.HWND(handle), CLOAKED, ctypes.byref(value), 4)
    return bool(value.value)


def _inside(frame, frame_process):
    inside = []
    win32gui.EnumChildWindows(
        frame, lambda child, _: inside.append(win32process.GetWindowThreadProcessId(child)[1]), None)
    return next((process for process in inside if process != frame_process), frame_process)


def _program(process):
    """A program's file name without its .exe. Works for ones run as administrator too."""
    handle = _kernel32.OpenProcess(0x1000, False, process)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return ""
    try:
        path, size = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
        if not _kernel32.QueryFullProcessImageNameW(wintypes.HANDLE(handle), 0, path, ctypes.byref(size)):
            return ""
        return os.path.splitext(os.path.basename(path.value))[0]
    finally:
        _kernel32.CloseHandle(wintypes.HANDLE(handle))
