"""Grades kept up to date a frame at a time while playing are the ones worked out from scratch."""
import random
import time
import unittest

from helpers import key_input, state, track
from key_inputs import grade_all, result
from playalong import PlayalongController

BUTTONS = ["X", "Y", "RB", "A", "B", "RT"]


def random_track(length, rng):
    frames = []
    while len(frames) < length:
        held = state(rng.randint(1, 9), *rng.sample(BUTTONS, rng.choice((0, 0, 1, 1, 2))))
        frames += [dict(held) for _ in range(rng.randint(1, 6))]
    return frames[:length]


def random_key_inputs(target, rng):
    found = []
    for start in range(5, len(target) - 25, rng.randint(9, 16)):
        end = start + rng.randint(0, 18)
        kind = rng.random()
        if kind < 0.15:
            found.append(key_input(start, end, exact=True))
        elif kind < 0.3:
            found.append(key_input(start, end, direction=rng.choice((2, 4, 6)), hold=rng.randint(1, end - start + 1)))
        else:
            k = key_input(start, end, motion=rng.choice(([], [2, 3, 6], [6, 2, 3], [4, 6], [2, 1, 4])),
                          direction=rng.choice((None, 2, 5, 6)), buttons=rng.sample(BUTTONS, rng.randint(1, 2)))
            if rng.random() < 0.3:
                k["accept"] = {"buffer": rng.randint(0, 6), "simultaneous": rng.randint(0, 4)}
            found.append(k)
    return found


class IncrementalGrading(unittest.TestCase):
    def check(self, controller):
        """The kept outcomes and verdicts match result() and grade_all() done from scratch."""
        args = (controller._attempt_track, controller._input_track, controller._rules)
        self.assertEqual(controller._outcomes, [result(k, *args) for k in controller._key_inputs])
        self.assertEqual([controller._verdict(i) for i in range(len(controller._key_inputs))],
                         grade_all(controller._key_inputs, *args))

    def test_matches_grading_from_scratch(self):
        for seed in range(12):
            rng = random.Random(seed)
            target = random_track(160, rng)
            controller = PlayalongController()
            controller.set_input_track(target, key_inputs=random_key_inputs(target, rng))
            controller.set_game(rng.choice((None, "sf6", "2xko", "marvel-tokon")))
            controller.set_input_rules("guile" if seed % 3 == 0 else None, strict=seed % 4 == 0)
            controller.set_lead_in(0)
            controller.play()
            shift, noise = rng.randint(-3, 3), random_track(160, rng)
            for step in range(400):
                if rng.random() < 0.02:  # Go back or skip ahead, and carry on from there.
                    controller.set_frame(rng.randint(0, 158))
                if not controller.is_playing():
                    controller.set_frame(rng.randint(0, 100))
                    controller.play()
                frame = controller.get_current_frame()
                played = target[max(0, min(159, frame + shift))] if rng.random() < 0.9 else noise[frame]
                controller.tick(played, ticks=rng.choice((1, 1, 1, 1, 2, 3)))
                if step % 7 == 0:  # From scratch is slow; that's the point.
                    with self.subTest(seed=seed, step=step):
                        self.check(controller)

    def test_rules_and_key_input_changes_regrade(self):
        target = track((10, 5), (4, 2, "Y"), (20, 5))
        controller = PlayalongController()
        controller.set_input_track(target, key_inputs=[key_input(8, 14, direction=2, buttons=["Y"])])
        controller.set_game("sf6")
        controller.set_attempt_track(track((10, 5), (4, 1, "Y"), (20, 5)))
        self.assertEqual(controller.key_input_score(), (1, 1))  # 1MP is 2MP under the game's rules...
        controller.set_input_rules(None, strict=True)
        self.assertEqual(controller.key_input_score(), (0, 1))  # ...and not under strict ones.
        controller.set_key_input(0, key_input(8, 14, direction=1, buttons=["Y"]))
        self.assertEqual(controller.key_input_score(), (1, 1))
        controller.remove_key_input(0)
        self.assertEqual(controller.key_input_score(), (0, 0))

    def test_shortening_the_track_drops_key_inputs_past_its_end(self):
        controller = PlayalongController()
        controller.set_input_track(track((60, 5)), key_inputs=[key_input(5, 9, buttons=["X"]),
                                                               key_input(50, 55, buttons=["X"])])
        controller.truncate(20)
        self.assertEqual(controller.key_input_score(), (0, 1))
        controller.set_input_track(track((10, 5)))
        self.assertEqual(controller.key_input_score(), (0, 0))

    def test_a_long_recording_is_graded_well_within_a_frame(self):
        rng = random.Random(1)
        target = random_track(3000, rng)
        controller = PlayalongController()
        controller.set_input_track(target, key_inputs=random_key_inputs(target, rng))
        controller.set_game("sf6")
        controller.set_lead_in(0)
        controller.play()
        started = time.perf_counter()
        for frame in range(600):
            controller.tick(target[max(0, frame - 2)])
        # A frame is 16.7 ms; going through every key input took more than that on average.
        self.assertLess((time.perf_counter() - started) / 600, 0.004)


if __name__ == "__main__":
    unittest.main()
