"""Exporting videos: the inputs on their own, or drawn over the captured game footage. They're drawn
offscreen from a copy of the recording, so the player can carry on meanwhile.
"""
import os
import threading
import time

from kivy.clock import Clock

import theme
from layouts.arrow_lanes_layout import ArrowLanesLayout
from layouts.export_frames import DisplayFrames
from layouts.input_list_layout import InputListLayout
from layouts.ring_layout import RingLayout
from playalong import PlayalongController
from video_writer import video_size, write_capture_and_overlay, write_input_video

EXPORT_SIZE = (1600, 900)  # Input videos, in pixels.


def write_overlay(app, capture, path, count, encoder, progress):
    """On the job thread: the current display drawn over the captured video."""
    size = video_size(capture)  # Known only once the capture is finished (an earlier job).
    frames = _on_ui(lambda: _frames(app, size, count, overlay=True), progress)
    _whole_or_nothing(path, lambda: write_capture_and_overlay(capture, frames.frames(), count, path, encoder=encoder,
                                                              progress=progress))


def write_inputs(app, path, count, encoder, progress):
    """On the job thread: the current display on its own."""
    frames = _on_ui(lambda: _frames(app, EXPORT_SIZE, count, overlay=False), progress)
    _whole_or_nothing(path, lambda: write_input_video(frames.frames(), count, EXPORT_SIZE, path, encoder=encoder,
                                                      progress=progress))


def _whole_or_nothing(path, write):
    try:
        write()
    except BaseException:
        try:
            os.remove(path)  # Half a video.
        except OSError:
            pass
        raise


def _frames(app, size, count, overlay):
    """Frames of the display showing (see layouts/export_frames.py): the input list without the
    player's lanes, or the arrow lanes or ring. An overlay is drawn over a transparent background,
    delayed by Settings > Overlay input delay to line up with the game."""
    controller = app.playalong_controller
    copy = PlayalongController()
    copy.set_lead_in(0)
    copy.set_input_track(controller.get_input_track(), notes=controller.get_notes(),
                         key_inputs=controller.get_key_inputs(), button_map=controller.get_button_map())
    copy.set_game(*controller.get_game())
    copy.set_show_actions(controller.is_showing_actions())
    lookahead = app.input_list_layout.lookahead
    mode = app.settings.input_display
    if mode == "lanes" or mode == "ring":
        display = ArrowLanesLayout() if mode == "lanes" else RingLayout()
        display.set_background((0, 0, 0) if overlay else theme.BACKGROUND)
    else:
        display = InputListLayout()
        display.lanes_shown = {"meter", "target", "keys"}
        display.show_notes, display.show_live, display.minimal = app.input_list_layout.show_notes, False, overlay
        display.textures.buttons.game = copy.get_game()[0]
        display.set_lookahead(lookahead)
    background = (0, 0, 0, 0) if overlay else (*theme.BACKGROUND, 1)
    delay = app.settings.overlay_delay if overlay else 0
    return DisplayFrames(display, copy, size, count, first=-delay, background=background, lookahead=lookahead)


def _on_ui(make, progress):
    """From a job: runs make() on the UI thread (widgets are made there) and returns its result. Gives
    up (progress raises JobStopped) if the app is closing: the UI thread is then waiting for the job."""
    done, result = threading.Event(), {}

    def run(dt):
        try:
            result["value"] = make()
        except Exception as e:
            result["error"] = e
        finally:
            done.set()

    Clock.schedule_once(run)
    give_up = time.monotonic() + 30
    while not done.wait(0.05):
        progress(0)
        if time.monotonic() > give_up:
            raise RuntimeError("the window stopped responding")
    if "error" in result:
        raise result["error"]
    return result["value"]
