"""Record game sound: records a stand-in game that turns white as it plays a (very quiet) tone, and checks
the video has the tone when it has the white. Needs something to play sound through."""
import os
import subprocess
import sys
import wave

import cv2
import numpy as np

import game_window
import main
from sampler import FPS
from video_writer import FFMPEG

RATE = 48000


def steps(h):
    tone = os.path.join(h.shots, "tone.wav")
    samples = np.sin(2 * np.pi * 1000 * np.arange(int(RATE * 0.3)) / RATE) * 300
    with wave.open(tone, "wb") as file:
        file.setparams((2, 2, RATE, 0, "NONE", ""))
        file.writeframes(np.repeat(samples.astype("<i2")[:, None], 2, 1).tobytes())
    game = subprocess.Popen([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "stand_in_game.py"),
                             tone], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        process, left, top = map(int, game.stdout.readline().split())
        # Whatever else is open on this computer isn't the game.
        main.find_game = lambda monitor: game_window.find_game(
            monitor, [w for w in game_window._windows() if w["process"] in (process, os.getpid())])
        yield from record(h, game, left, top)
    finally:
        game.stdin.close()


def record(h, game, left, top):
    app = h.app
    app.settings.set("capture_video", False)
    app.settings.set("capture_sound", True)
    app.check_sound_setting(); yield 0.2
    h.check("sound without video says it needs video", "Record video" in app.message[0], app.message[0])
    app.settings.set("capture_video", True)
    yield 1
    app.start_recording(); yield 0.8
    h.check("says whose sound it's recording", "'s sound" in app.message[0], app.message[0])
    for _ in range(3):
        game.stdin.write("flash\n"); game.stdin.flush(); yield 1
    app.stop_recording()
    while app.jobs.busy():
        yield 0.2
    video, count = app.capture_path, app.playalong_controller.track_length()

    capture = cv2.VideoCapture(video)
    screen_height = app_screen_height()
    white = []
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        scale = frame.shape[0] / screen_height
        x, y = round((left + 150) * scale), round((top + 150) * scale)
        white.append(frame[y:y + 20, x:x + 20].mean() > 128)
    capture.release()
    raw = subprocess.run([FFMPEG, "-loglevel", "error", "-i", video, "-map", "0:a:0?", "-f", "s16le", "-ac", "1",
                          "-ar", str(RATE), "-"], capture_output=True, stdin=subprocess.DEVNULL).stdout
    heard = np.abs(np.frombuffer(raw, "<i2").astype(int)) > 100
    flashes = [i / FPS for i in range(1, len(white)) if white[i] and not white[i - 1]]
    at = np.nonzero(heard)[0] / RATE
    tones = [float(t) for i, t in enumerate(at) if i == 0 or t - at[i - 1] > 0.3]
    h.check("a video frame per recorded frame", len(white) == count, (len(white), count))
    h.check("the sound is as long as the video", abs(len(heard) / RATE - count / FPS) < 0.05,
            (round(len(heard) / RATE, 3), round(count / FPS, 3)))
    h.check("every flash and its tone are there", len(flashes) == len(tones) == 3, (flashes, tones))
    # Windows takes a few hundredths of a second to start a sound, and longer for a program's first.
    apart = [round((t - f) * 1000) for f, t in zip(flashes, tones)]
    h.check("they're together (ms from flash to tone)", apart and all(-40 < gap < 130 for gap in apart[1:]), apart)


def app_screen_height():
    import win32api
    return win32api.GetSystemMetrics(1)
