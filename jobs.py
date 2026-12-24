"""Slow work off the UI thread, one job at a time in the order it was asked for: finishing captured
video, saving, exporting. Its label and progress show in the status bar.
"""
import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from kivy.clock import Clock

logger = logging.getLogger(__name__)


class JobStopped(Exception):
    """The app is closing: raised from a job's progress(), so a long export doesn't hold it up."""


class Jobs:
    """on_message(text, kind, seconds) shows a job's outcome; it's called from the job thread."""

    def __init__(self, on_message):
        self.label = None  # The job running now...
        self.progress = None  # ...and how far through it is (0 to 1), if it says.
        self._on_message = on_message
        self._pool = ThreadPoolExecutor(max_workers=1)
        self._waiting = []  # (future, must_finish)
        self._closing = False

    def run(self, label, work, done_message=None, must_finish=False, on_failure=None):
        """Queues work(progress), where progress(fraction) reports how far it's got. must_finish: it
        still runs if the app is closed first (a save, or what a save needs). on_failure() is called on
        the job thread if it fails, after the message."""

        def report(fraction):
            if self._closing:
                raise JobStopped()
            self.progress = fraction

        def task():
            self.label, self.progress = label, None
            try:
                work(report)
                if done_message:
                    self._on_message(done_message, "info", 4)
            except JobStopped:
                logger.info("%s stopped: the app is closing", label)
            except Exception as e:
                logger.exception("%s failed", label)
                self._on_message(f"{label} failed: {e}", "error", 10)
                if on_failure:
                    on_failure()
            finally:
                self.label = self.progress = None

        self._waiting = [(future, must) for future, must in self._waiting if not future.done()]
        self._waiting.append((self._pool.submit(task), must_finish))

    def busy(self):
        return any(not future.done() for future, _ in self._waiting)

    def close(self):
        """Finishes what must be, and drops the rest (an export part way through stops)."""
        self._closing = True
        for future, must_finish in self._waiting:
            if not must_finish:
                future.cancel()
        self._pool.shutdown(wait=True)


def on_ui(make, progress):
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
