"""Game sound: only the game's, lined up with the video by the clock, and never at the video's expense."""
import io
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import wave
from unittest import mock

import numpy as np

import game_window
import sound_capture
from sound_capture import FRAME_BYTES, RATE, SoundRecorder, SoundTrack
from video_writer import FFMPEG, FfmpegWriter, write_capture_and_overlay


def tone(seconds, level=8000):
    wave_ = np.sin(2 * np.pi * 1000 * np.arange(round(seconds * RATE)) / RATE) * level
    return np.repeat(wave_.astype("<i2")[:, None], 2, 1).tobytes()


def heard_in(video):
    """A video's sound as one channel of samples (none: it has no sound)."""
    result = subprocess.run([FFMPEG, "-loglevel", "error", "-i", video, "-map", "0:a:0?", "-f", "s16le", "-ac", "1",
                             "-ar", str(RATE), "-"], capture_output=True, stdin=subprocess.DEVNULL)
    return np.frombuffer(result.stdout, "<i2")


def loud(samples, begin, end):
    return np.abs(samples[round(begin * RATE):round(end * RATE)].astype(int)).max() > 2000


def make_video(path, frames=60):
    writer = FfmpegWriter(path, 64, 64, "bgr24")
    for _ in range(frames):
        writer.write(np.zeros((64, 64, 3), np.uint8))
    writer.close()


def pictures(video):
    return subprocess.run([FFMPEG, "-loglevel", "error", "-i", video, "-map", "0:v", "-c", "copy", "-f", "md5", "-"],
                          capture_output=True, stdin=subprocess.DEVNULL).stdout


def window(handle, name, process=None, monitor=1, size=(1920, 1080)):
    return {"handle": handle, "name": name, "process": process or handle * 10, "monitor": monitor, "size": size}


class WhichProgram(unittest.TestCase):
    def find(self, *windows, monitor=1, front=0):
        found = game_window.find_game(monitor, windows, front)
        return found and found[1]

    def test_the_game_in_front(self):
        self.assertEqual(self.find(window(1, "StreetFighter6"), window(2, "Tekken8"), front=1), "StreetFighter6")

    def test_an_overlay_on_top_isnt_the_game_being_played(self):
        self.assertEqual(self.find(window(1, "SomeOverlay"), window(2, "StreetFighter6"), front=2), "StreetFighter6")

    def test_wombo_combo_over_the_game_is_looked_past(self):
        ours = window(1, "WomboCombo", process=os.getpid())
        self.assertEqual(self.find(ours, window(2, "StreetFighter6"), front=1), "StreetFighter6")

    def test_chat_music_and_browsers_are_never_the_game(self):
        for name in ("Discord", "Spotify", "chrome", "msedge", "obs64", "explorer"):
            self.assertEqual(self.find(window(1, name), window(2, "StreetFighter6"), front=1), "StreetFighter6", name)
            self.assertIsNone(self.find(window(1, name), front=1), name)

    def test_only_on_the_screen_captured(self):
        self.assertEqual(self.find(window(1, "Tekken8", monitor=2), window(2, "StreetFighter6"), front=1), "StreetFighter6")
        self.assertIsNone(self.find(window(1, "Tekken8", monitor=2), front=1))

    def test_popups_arent_games(self):
        self.assertIsNone(self.find(window(1, "Updater", size=(300, 100)), front=1))

    def test_the_real_windows_can_be_listed(self):
        for found in game_window._windows():
            self.assertTrue({"handle", "name", "process", "monitor", "size"} <= set(found))


class LiningUp(unittest.TestCase):
    def setUp(self):
        self.file = io.BytesIO()
        self.track = SoundTrack(self.file, began=100.0)

    def frames(self):
        return len(self.file.getvalue()) // FRAME_BYTES

    def test_time_with_nothing_playing_is_silence(self):
        self.track.add(tone(0.1), 102.0)
        samples = np.frombuffer(self.file.getvalue(), "<i2")[::2]
        self.assertEqual(self.frames(), round(2.1 * RATE))
        self.assertFalse(samples[:2 * RATE].any())
        self.assertTrue(samples[2 * RATE:].any())

    def test_pieces_a_moment_off_run_on_without_a_click(self):
        for i in range(10):
            self.track.add(tone(0.01), 100 + i * 0.01 + (0.002 if i % 2 else 0))
        self.assertEqual(self.frames(), round(0.1 * RATE))

    def test_a_fast_clock_doesnt_drift_away(self):
        for i in range(1000):  # Each piece says it's 10 ms, but they come every 9.9 ms.
            self.track.add(tone(0.01), 100 + i * 0.0099)
        self.assertAlmostEqual(self.frames() / RATE, 9.9, delta=0.02)

    def test_a_piece_without_a_time_follows_on(self):
        self.track.add(tone(0.01), 100.0)
        self.track.add(tone(0.01), None)
        self.assertEqual(self.frames(), round(0.02 * RATE))

    def test_knows_whether_anything_was_heard(self):
        self.track.add(bytes(400), 100.0)
        self.assertTrue(self.track.silent)
        self.track.add(tone(0.01), 100.1)
        self.track.add(bytes(400), 100.2)
        self.assertFalse(self.track.silent)


class InTheVideo(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.video = os.path.join(self.folder, "take_1.mp4")
        make_video(self.video)

    def record(self, source, find_game=lambda: (1, "Game"), seconds=0.3, found=None):
        recorder = SoundRecorder(os.path.join(self.folder, "take_1.sound"), find_game, found or (lambda name: None))
        with mock.patch.object(sound_capture, "ProgramSound", source):
            recorder.start()
            time.sleep(seconds)
            recorder.stop()
            recorder._thread.join(5)
        return recorder

    def playing(self, at, length):
        """A program playing a tone `at` seconds after it's first listened to."""
        test = self

        class Playing:
            def __init__(self, process_id):
                self.sent = False
                test.at = time.perf_counter() + at

            def pieces(self):
                if not self.sent:
                    self.sent = True
                    yield tone(length), test.at

            def close(self):
                pass
        return Playing

    def test_sound_goes_in_where_it_was_heard(self):
        recorder, before = self.record(self.playing(0.5, 0.2)), pictures(self.video)
        recorder.add_to(self.video, first_frame_at=self.at - 0.4, seconds=1)
        samples = heard_in(self.video)
        self.assertAlmostEqual(len(samples) / RATE, 1, delta=0.05)
        self.assertEqual([loud(samples, *span) for span in ((0, 0.37), (0.43, 0.57), (0.63, 1))], [False, True, False])
        self.assertEqual(pictures(self.video), before)
        self.assertEqual(os.listdir(self.folder), ["take_1.mp4"])

    def refuses(self, recorder, why):
        before = open(self.video, "rb").read()
        with self.assertRaisesRegex(RuntimeError, why):
            recorder.add_to(self.video, time.perf_counter(), 1)
        self.assertEqual(open(self.video, "rb").read(), before)
        self.assertEqual(os.listdir(self.folder), ["take_1.mp4"])

    def test_no_game_leaves_the_video_alone(self):
        self.refuses(self.record(self.playing(0, 0.1), find_game=lambda: None), "which window is the game")

    def test_a_silent_game_says_so(self):
        source = self.playing(0, 0.1)
        source.pieces = lambda self: iter([(bytes(400), None)])
        self.refuses(self.record(source), "Game made no sound")

    def test_a_windows_that_cant_never_falls_back_to_everything(self):
        self.refuses(self.record(mock.Mock(side_effect=OSError("not implemented"))), "can't record one program")

    def test_keeps_looking_for_a_game_out_of_sight(self):
        answers, found = iter([None, (7, "Game")]), []
        recorder = self.record(self.playing(0, 0.1), find_game=lambda: next(answers), seconds=0.8, found=found.append)
        recorder.add_to(self.video, self.at, 1)
        self.assertEqual(found, ["Game"])
        self.assertTrue(heard_in(self.video).any())

    def overlay(self, frames=60):
        path = os.path.join(self.folder, "overlay.mp4")
        write_capture_and_overlay(self.video, (np.zeros((64, 64, 4), np.uint8) for _ in range(frames)), frames, path)
        return path

    def test_an_overlay_video_keeps_the_sound(self):
        self.record(self.playing(0.2, 0.2)).add_to(self.video, self.at - 0.2, 1)
        samples = heard_in(self.overlay())
        self.assertEqual([loud(samples, *span) for span in ((0, 0.17), (0.23, 0.37), (0.43, 1))], [False, True, False])

    def test_an_overlay_of_a_silent_video_is_silent(self):
        self.assertEqual(len(heard_in(self.overlay())), 0)


@unittest.skipUnless(sys.platform == "win32", "Windows' sound")
class RealSound(unittest.TestCase):
    """Two programs each play a tone, as quiet as can be told apart; one is recorded. Skipped where there's
    nothing to play through, such as the build server."""

    PLAYER = ("import sys, winsound\nsys.stdin.readline()\n"
              "winsound.PlaySound(sys.argv[1], winsound.SND_FILENAME | winsound.SND_NODEFAULT)")

    def test_only_the_one_program(self):
        if not self.can_play():
            self.skipTest("no speakers or headphones")
        with tempfile.TemporaryDirectory() as folder:
            players = []
            for name, pitch in (("game", 1000), ("other", 3000)):
                path = os.path.join(folder, name + ".wav")
                samples = np.sin(2 * np.pi * pitch * np.arange(RATE // 2) / RATE) * 60
                with wave.open(path, "wb") as file:
                    file.setparams((2, 2, RATE, 0, "NONE", ""))
                    file.writeframes(np.repeat(samples.astype("<i2")[:, None], 2, 1).tobytes())
                players.append(subprocess.Popen([sys.executable, "-c", self.PLAYER, path], stdin=subprocess.PIPE))
            raw, listening = os.path.join(folder, "take.sound"), threading.Event()
            recorder = SoundRecorder(raw, lambda: (players[0].pid, "Game"), lambda name: listening.set())
            recorder.start()
            listening.wait(2)
            time.sleep(0.3)
            for player in players:
                player.communicate(b"\n", timeout=10)
            recorder.stop()
            recorder._thread.join(5)
            samples = np.fromfile(raw, "<i2")[::2].astype(float)
        self.assertIsNone(recorder._problem)
        strength, pitches = np.abs(np.fft.rfft(samples)), np.fft.rfftfreq(len(samples), 1 / RATE)
        game, other = (strength[np.abs(pitches - pitch) < 20].max() for pitch in (1000, 3000))
        self.assertGreater(game, 100 * other)

    @staticmethod
    def can_play():
        import ctypes
        return ctypes.windll.winmm.waveOutGetNumDevs() > 0


if __name__ == "__main__":
    unittest.main()
