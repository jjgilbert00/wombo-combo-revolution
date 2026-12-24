"""Jobs: in order, saves survive the app closing, exports don't hold it up."""
import threading
import time
import unittest

import exports
import track_file
from helpers import key_input, state, track
from jobs import Jobs
from playalong import PlayalongController


class JobQueue(unittest.TestCase):
    def setUp(self):
        self.messages = []
        self.jobs = Jobs(lambda text, kind, seconds: self.messages.append((text, kind)))

    def test_a_save_waiting_behind_another_job_still_happens_when_closing(self):
        started, go, done = threading.Event(), threading.Event(), []
        self.jobs.run("Finishing video", lambda progress: (started.set(), go.wait(5)), must_finish=True)
        self.jobs.run("Exporting", lambda progress: done.append("export"))
        self.jobs.run("Saving", lambda progress: done.append("save"), must_finish=True)
        started.wait(5)
        threading.Timer(0.1, go.set).start()
        self.jobs.close()
        self.assertEqual(done, ["save"])

    def test_closing_doesnt_wait_for_a_window_that_waits_for_it(self):
        # Quitting straight after a save with footage: its overlay needs the UI thread, which is in close().
        saved = []

        def save(progress):
            saved.append(True)
            exports._on_ui(lambda: None, progress)

        self.jobs.run("Saving", save, "Saved", must_finish=True)
        began = time.monotonic()
        self.jobs.close()
        self.assertEqual(saved, [True])
        self.assertLess(time.monotonic() - began, 3)

    def test_closing_stops_an_export_part_way(self):
        started, stopped = threading.Event(), []

        def export(progress):
            started.set()
            try:
                for i in range(10 ** 9):
                    progress(i / 10 ** 9)
            finally:
                stopped.append(True)

        self.jobs.run("Exporting", export, "Exported")
        started.wait(5)
        self.jobs.close()
        self.assertEqual((stopped, self.messages), ([True], []))

    def test_a_failure_is_reported_and_the_next_job_runs(self):
        failed, done = [], threading.Event()
        self.jobs.run("Saving", lambda progress: 1 / 0, "Saved", on_failure=lambda: failed.append(True))
        self.jobs.run("Next", lambda progress: done.set())
        self.assertTrue(done.wait(5))
        self.jobs.close()
        self.assertEqual((failed, self.messages), ([True], [("Saving failed: division by zero", "error")]))
        self.assertFalse(self.jobs.busy())


class NewTracks(unittest.TestCase):
    def test_a_new_take_or_recording_starts_with_plain_rules(self):
        for replace in (lambda c: c.start_recording(), lambda c: c.set_input_track(track((5, 5)))):
            controller = PlayalongController()
            controller.set_input_track(track((9, 5)), key_inputs=[key_input(1, 3, buttons=["X"])])
            controller.set_game("sf6")
            controller.set_input_rules("ryu", strict=True)
            controller.set_rule_changes({"rules": [{"id": "buffer", "frames": 9}], "pack": "my-game"})
            replace(controller)
            character, strict, rules = controller.get_input_rules()
            self.assertEqual((character, strict, controller.get_rule_changes()), (None, False, {}))
            self.assertEqual(rules.buffer, 4)
            controller.tick(state())

    def test_dots_in_a_name_arent_an_extension(self):
        for path, base in (("a/st.MP, cr.MP, MK Tatsumaki", "a/st.MP, cr.MP, MK Tatsumaki"),
                           ("a/st.MP.json", "a/st.MP"), ("a/st.MP.MP4", "a/st.MP")):
            self.assertEqual(track_file.base_name(path), base)


if __name__ == "__main__":
    unittest.main()
