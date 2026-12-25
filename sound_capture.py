"""Recording the game's sound while a take's video is captured, and putting it in the video afterwards.
Windows gives what one program sends to the speakers or headphones: no other program's sound, and never a
microphone's. It doesn't touch the program itself.

Sound and video are lined up by the clock, not by how much of each there is: Windows sends nothing at all
while nothing plays, and says when each piece it does send was heard.
"""
import ctypes
import logging
import os
import subprocess
import threading
import time
from ctypes import POINTER, byref, c_longlong, c_uint32, c_uint64, c_void_p, wintypes

import comtypes
from comtypes import COMMETHOD, GUID, HRESULT, IUnknown

from video_writer import FFMPEG

logger = logging.getLogger(__name__)

RATE, CHANNELS, SAMPLE_BYTES = 48000, 2, 2  # Windows converts whatever the device uses to this.
FRAME_BYTES = CHANNELS * SAMPLE_BYTES
SLACK = RATE // 200  # 5 ms: a piece this close to where the last one ended follows straight on from it.


# ---- Windows' audio interfaces (mmdeviceapi.h, audioclient.h): the methods used, in place -----------

class WaveFormat(ctypes.Structure):
    _pack_ = 1
    _fields_ = [("tag", wintypes.WORD), ("channels", wintypes.WORD), ("rate", wintypes.DWORD),
                ("bytes_per_second", wintypes.DWORD), ("frame_bytes", wintypes.WORD),
                ("bits", wintypes.WORD), ("extra", wintypes.WORD)]


def _method(name, *argtypes):
    return COMMETHOD([], HRESULT, name, *[(["in"], argtype) for argtype in argtypes])


class IAudioCaptureClient(IUnknown):
    _iid_ = GUID("{C8ADBD64-E71E-48A0-A4DE-185C395CD317}")
    _methods_ = [
        _method("GetBuffer", POINTER(c_void_p), POINTER(c_uint32), POINTER(wintypes.DWORD), POINTER(c_uint64),
                POINTER(c_uint64)),
        _method("ReleaseBuffer", c_uint32),
        _method("GetNextPacketSize", POINTER(c_uint32)),
    ]


class IAudioClient(IUnknown):
    _iid_ = GUID("{1CB9AD4C-DBFA-4C32-B178-C2F568A703B2}")
    _methods_ = [
        _method("Initialize", ctypes.c_int, wintypes.DWORD, c_longlong, c_longlong, POINTER(WaveFormat), c_void_p),
        _method("GetBufferSize", c_void_p),
        _method("GetStreamLatency", c_void_p),
        _method("GetCurrentPadding", c_void_p),
        _method("IsFormatSupported", ctypes.c_int, c_void_p, c_void_p),
        _method("GetMixFormat", c_void_p),
        _method("GetDevicePeriod", c_void_p, c_void_p),
        _method("Start"),
        _method("Stop"),
        _method("Reset"),
        _method("SetEventHandle", wintypes.HANDLE),
        _method("GetService", POINTER(GUID), POINTER(POINTER(IAudioCaptureClient))),
    ]


class IActivateAudioInterfaceAsyncOperation(IUnknown):
    _iid_ = GUID("{72A22D78-CDE4-431D-B8CC-843A71199B6D}")
    _methods_ = [_method("GetActivateResult", POINTER(ctypes.c_long), POINTER(POINTER(IUnknown)))]


class IActivateAudioInterfaceCompletionHandler(IUnknown):
    _iid_ = GUID("{41D949AB-9862-444A-80F6-C261334DA5EB}")
    _methods_ = [_method("ActivateCompleted", POINTER(IActivateAudioInterfaceAsyncOperation))]


class IAgileObject(IUnknown):
    """Says an object may be called from any thread, which Windows insists on here. It has no methods."""
    _iid_ = GUID("{94EA2B94-E9CC-49E0-C0FF-EE64CA8F5B90}")
    _methods_ = []


class _OneProgram(ctypes.Structure):  # AUDIOCLIENT_ACTIVATION_PARAMS
    _fields_ = [("kind", wintypes.DWORD), ("process_id", wintypes.DWORD), ("mode", wintypes.DWORD)]


class _Blob(ctypes.Structure):  # A PROPVARIANT holding a blob.
    _fields_ = [("type", wintypes.WORD), ("reserved", wintypes.WORD * 3), ("size", wintypes.ULONG),
                ("data", c_void_p)]


class _Activated(comtypes.COMObject):
    """Told by Windows, on a thread of its own, when the sound asked for is ready."""
    _com_interfaces_ = [IActivateAudioInterfaceCompletionHandler, IAgileObject]

    def __init__(self):
        super().__init__()
        self.done = threading.Event()

    def ActivateCompleted(self, this, operation):
        self.done.set()
        return 0


PROCESS_LOOPBACK, IT_AND_ITS_CHILDREN, VT_BLOB = 1, 0, 65
SHARED = 0
LOOPBACK, CONVERT, CONVERT_WELL = 0x00020000, 0x80000000, 0x08000000
SILENT, BAD_TIME = 0x2, 0x4  # A piece's flags: nothing was playing; its time isn't to be trusted.


class ProgramSound:
    """What one program (and any it started) is playing. Made, used and dropped on one thread."""

    def __init__(self, process_id):
        wanted = _OneProgram(PROCESS_LOOPBACK, process_id, IT_AND_ITS_CHILDREN)
        blob = _Blob(VT_BLOB, (0, 0, 0), ctypes.sizeof(wanted), ctypes.addressof(wanted))
        activate = ctypes.WinDLL("mmdevapi").ActivateAudioInterfaceAsync
        activate.restype = HRESULT
        activate.argtypes = [wintypes.LPCWSTR, POINTER(GUID), POINTER(_Blob),
                             POINTER(IActivateAudioInterfaceCompletionHandler),
                             POINTER(POINTER(IActivateAudioInterfaceAsyncOperation))]
        handler, operation = _Activated(), POINTER(IActivateAudioInterfaceAsyncOperation)()
        activate("VAD\\Process_Loopback", byref(IAudioClient._iid_), byref(blob),
                 handler.QueryInterface(IActivateAudioInterfaceCompletionHandler), byref(operation))
        if not handler.done.wait(1.5):
            raise OSError("Windows didn't answer")
        result, made = ctypes.c_long(), POINTER(IUnknown)()
        operation.GetActivateResult(byref(result), byref(made))
        if result.value < 0:
            raise ctypes.WinError(result.value)
        self._client = made.QueryInterface(IAudioClient)
        layout = WaveFormat(1, CHANNELS, RATE, RATE * FRAME_BYTES, FRAME_BYTES, SAMPLE_BYTES * 8, 0)
        one_second = 10_000_000  # Room for a second, so a busy moment loses nothing.
        self._client.Initialize(SHARED, LOOPBACK | CONVERT | CONVERT_WELL, one_second, 0, byref(layout), None)
        self._capture = POINTER(IAudioCaptureClient)()
        self._client.GetService(byref(IAudioCaptureClient._iid_), byref(self._capture))
        self._client.Start()

    def pieces(self):
        """What's been heard since last asked: (sound, when it started by time.perf_counter() or None)."""
        waiting = c_uint32()
        while True:
            self._capture.GetNextPacketSize(byref(waiting))
            if not waiting.value:
                return
            data, frames, flags = c_void_p(), c_uint32(), wintypes.DWORD()
            position, heard = c_uint64(), c_uint64()
            self._capture.GetBuffer(byref(data), byref(frames), byref(flags), byref(position), byref(heard))
            size = frames.value * FRAME_BYTES
            sound = bytes(size) if flags.value & SILENT else ctypes.string_at(data, size)
            self._capture.ReleaseBuffer(frames.value)
            # In 100 ns units of the same clock as perf_counter.
            yield sound, None if flags.value & BAD_TIME else heard.value / 10_000_000

    def close(self):
        self._client.Stop()


# ---- Recording ----------------------------------------------------------------------------------

class SoundTrack:
    """A file of sound where everything is at the time it was heard, counted from `began`."""

    def __init__(self, file, began):
        self._file, self._began = file, began
        self._length = 0  # Frames written.
        self.silent = True  # So far.

    def add(self, sound, heard=None):
        frames = len(sound) // FRAME_BYTES
        if heard is not None:
            gap = round((heard - self._began) * RATE) - self._length
            if gap > SLACK:  # Nothing was playing until now.
                self._silence(gap)
            elif gap < -SLACK:  # The device's clock runs a little fast.
                skip = min(-gap, frames)
                sound, frames = sound[skip * FRAME_BYTES:], frames - skip
        self._file.write(sound)
        self._length += frames
        self.silent = self.silent and sound.count(0) == len(sound)

    def _silence(self, frames):
        self._length += frames
        while frames:
            some = min(frames, RATE)
            self._file.write(bytes(some * FRAME_BYTES))
            frames -= some


class SoundRecorder:
    """Records on its own thread from start() to stop(), then add_to() puts it in the take's video.

    find_game() gives (process id, name) or None; it's asked until there is one, as a full-screen game may
    be out of sight until the player goes back to it. on_found(name) is called on the recording thread."""

    def __init__(self, path, find_game, on_found=lambda name: None):
        self.path = path  # The sound as it comes, until it's in the video.
        self._find_game, self._on_found = find_game, on_found
        self._stop = threading.Event()
        self._problem = "couldn't see which window is the game"  # Why there's no sound, until there is.
        self._began = None
        self._thread = threading.Thread(target=self._run, name="SoundRecorder", daemon=True)

    def start(self):
        self._began = time.perf_counter()
        self._thread.start()

    def stop(self):
        self._stop.set()

    def _run(self):
        try:
            comtypes.CoInitializeEx(comtypes.COINIT_MULTITHREADED)
            try:
                with open(self.path, "wb") as file:
                    self._record(SoundTrack(file, self._began))
            finally:
                comtypes.CoUninitialize()
        except Exception as e:
            logger.exception("Recording sound failed")
            self._problem = str(e)

    def _record(self, track):
        game = source = None
        look_at = 0  # When to look for the game, or try again to hear it.
        stopping = False
        while True:
            try:
                if not source and time.perf_counter() >= look_at:
                    look_at = time.perf_counter() + 0.5
                    if not game:
                        game = self._find_game()
                        if game:
                            logger.info("Recording sound from %s", game[1])
                            self._on_found(game[1])
                    if game:
                        source = ProgramSound(game[0])
                        self._problem = f"{game[1]} made no sound"
                if source:
                    for sound, heard in source.pieces():
                        track.add(sound, heard)
                    if not track.silent:
                        self._problem = None
            except (OSError, comtypes.COMError):
                logger.warning("Can't hear %s", game and game[1], exc_info=True)
                source = None
                if track.silent:
                    self._problem = "this Windows can't record one program's sound (it needs Windows 10 2004 or later)"
            if stopping:
                break
            stopping = self._stop.wait(0.02)
            if stopping and source:
                time.sleep(0.05)  # The last frames' sound is still on its way.
        if source:
            source.close()

    def add_to(self, video, first_frame_at, seconds):
        """Puts the sound heard from first_frame_at (time.perf_counter()) in the video, whose pictures
        aren't touched. Raises RuntimeError if there's none; the video is then as it was."""
        self.stop()
        self._thread.join(5)
        with_sound = video + ".sound.mp4"
        try:
            if self._problem:
                raise RuntimeError(self._problem)
            result = subprocess.run(
                [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", video,
                 "-f", "s16le", "-ar", str(RATE), "-ac", str(CHANNELS),
                 "-ss", f"{max(0.0, first_frame_at - self._began):.6f}", "-i", self.path,
                 "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "apad", "-c:a", "aac", "-b:a", "192k",
                 "-t", f"{seconds:.6f}", with_sound],
                stdin=subprocess.DEVNULL, capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if result.returncode:
                raise RuntimeError(result.stderr.decode(errors="replace").strip()[-300:] or "ffmpeg failed")
            os.replace(with_sound, video)
        finally:
            for leftover in (with_sound, self.path):
                try:
                    os.remove(leftover)
                except OSError:
                    pass
