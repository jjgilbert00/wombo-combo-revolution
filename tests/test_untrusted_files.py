"""Recording files come from strangers: whatever's in one, it opens as a recording the app can play,
or it's refused with TrackFileError. Nothing else."""
import copy
import json
import os
import random
import tempfile
import unittest

import input_rules
import track_file
from helpers import key_input, state, track
from input_rules import match_steps
from playalong import PlayalongController

FULL = {
    "version": 2, "fps": 60,
    "inputs": track((10, 5), (3, 2), (3, 3), (6, 6, "Y"), (20, 5)),
    "attempt": [None] * 10 + track((3, 2), (3, 3), (6, 6, "Y")),
    "notes": [{"start": 3, "end": 9, "text": "wait"}],
    "key_inputs": [dict(key_input(8, 20, [2, 3, 6], None, ["Y"]), motion_name="236",
                        accept={"directions": [3, 6], "buffer": 5, "charge": {"frames": 30, "keep": 8}}),
                   key_input(22, 30, direction=2, hold=4), key_input(31, 33, exact=True)],
    "saved_attempts": [{"name": "Best", "created": 1700000000.5, "shown": True, "attempt": track((42, 5))}],
    "button_map": {"X": "Y", "Y": "X"}, "game": "sf6", "action_layout": {"X": "LP", "Y": "MP"}, "character": "ryu",
    "input_rules": {"rules": [{"id": "buffer", "frames": 6},
                              {"id": "my-hcf", "type": "motion", "name": "Hcf", "steps": [[4], [1, 2], [6]],
                               "shortcuts": [[[4], [6]]], "max_frames": 20},
                              {"id": "my-charge", "type": "motion", "name": "Boom", "written": [4, 6],
                               "steps": [[4, 1], [6]], "charge": {"frames": 45, "keep": 10}}],
                    "except": [{"rule": "crouching", "direction": 3, "button": "HK"}],
                    "pack": "my-game", "pack_data": {"name": "My game", "custom": True, "characters": {
                        "big-guy": {"name": "Big Guy", "rules": [{"id": "buffer", "enabled": False}]}}}},
    "recorded_side": "right",
}
JUNK = [None, True, False, -1, 0, 3, 10 ** 30, 2.5, float("nan"), float("inf"), "", "x", "../../secrets", "[b]", [], {},
        [[]], [None], [{}], {"id": 5}, [[1, [2]]], "\x00", [0, 99], {"frames": -5, "keep": "x"}]


def open_and_use(data):
    """What the app does with a recording it opens: everything it reads from the file, used."""
    controller = PlayalongController()
    controller.set_input_track(data["inputs"], data.get("attempt"), data.get("notes"), data.get("key_inputs"),
                               data.get("saved_attempts"), data.get("button_map"), data.get("recorded_side"))
    controller.set_game(data.get("game"), data.get("action_layout"))
    rules = data.get("input_rules") or {}
    controller.set_input_rules(data.get("character"), rules.get("strict"))
    controller.set_rule_changes({k: v for k, v in rules.items() if k != "strict"})
    controller.set_lead_in(0)
    for show in (False, True):
        controller.set_show_actions(show)
        controller.set_frame(0)
        controller.play()
        for frame in data["inputs"][:60]:
            controller.tick(frame)
        controller.list_snapshot(20, 60)
    controller.status()
    controller.flip_recording()
    return controller


def places(value, path=()):
    """Every place in some JSON, as a path of keys and indexes."""
    yield path
    items = value.items() if isinstance(value, dict) else enumerate(value) if isinstance(value, list) else ()
    for key, item in items:
        yield from places(item, path + (key,))


def put(value, path, new):
    for step in path[:-1]:
        value = value[step]
    value[path[-1]] = new


class UntrustedFiles(unittest.TestCase):
    def test_a_whole_recording_comes_through_unchanged(self):
        loaded = track_file.parse(json.dumps(FULL))
        for part in track_file.PARTS:
            if part != "attempt":
                self.assertEqual(loaded[part], FULL[part], part)
        self.assertEqual(track_file.parse(track_file.text(loaded)), loaded)
        self.assertEqual(open_and_use(loaded).get_key_inputs()[0]["accept"]["directions"], [1, 4])  # Mirrored too.

    def test_junk_anywhere_in_the_file(self):
        """Every place in the file (one frame standing for them all), replaced by every kind of junk."""
        small = copy.deepcopy(FULL)
        spots = [p for p in places(small) if p and not (len(p) > 1 and p[0] == "inputs" and p[1] != 12)
                 and not (p[0] == "attempt" and len(p) > 1 and p[1] != 12)
                 and not (p[0] == "saved_attempts" and len(p) > 3 and p[3] != 12)]
        opened = set()  # Much of the junk cleans down to the same recording; each is only used once.
        for path in spots:
            for junk in JUNK:
                data = copy.deepcopy(small)
                put(data, path, junk)
                with self.subTest(path=path, junk=junk):
                    try:
                        loaded = track_file.parse(json.dumps(data))
                    except track_file.TrackFileError:
                        self.assertIn(path[0], ("inputs", "version"))
                        continue
                    cleaned = track_file.text(loaded)
                    if cleaned not in opened:
                        opened.add(cleaned)
                        open_and_use(loaded)

    def test_files_that_arent_recordings(self):
        for raw in ("", "{", "[]", "5", "null", '"x"', '{"inputs": 5}', '{"inputs": []}', '{"inputs": [1]}', "[" * 100000,
                    b"\xff\xfe\x00", b"\x00" * 50, '{"version": 99, "inputs": [{"direction": 5}]}',
                    '{"version": "2", "inputs": [{"direction": 5}]}'):
            with self.subTest(raw=raw[:30]), self.assertRaises(track_file.TrackFileError):
                track_file.parse(raw)

    def test_the_oldest_files_still_open(self):
        self.assertEqual(track_file.parse('[{"direction": 5, "A": 1}]')["inputs"], [state(5, "A")])

    def test_a_rule_sets_name_cant_reach_other_files(self):
        for name in ("../sf6", "..\\..\\x", "C:/x", "a/b", ".", "SF6"):
            data = dict(FULL, input_rules={"pack": name, "pack_data": {"name": "x", "custom": True}}, game=name)
            loaded = track_file.parse(json.dumps(data))
            self.assertNotIn("input_rules", loaded)
            self.assertNotIn("game", loaded)
            self.assertFalse(input_rules.has_pack(name))
            self.assertEqual(input_rules.load_pack(name)["name"], "Any game")

    def test_a_motion_made_to_take_forever_doesnt(self):
        """Steps that match everywhere but the first: trying every combination would never end."""
        rng = random.Random(1)
        frames = [state(rng.choice((2, 6))) for _ in range(600)]
        steps = [(9,)] + [(2, 6)] * 15
        for gap in (0, 30):
            self.assertIsNone(match_steps(steps, frames, 0, 599, gap))
        self.assertEqual(match_steps([(2,), (6,)], [state(2), state(5), state(6), state(5), state(6)], 0, 4, 2), [0, 2])


class Saving(unittest.TestCase):
    def test_a_failed_save_leaves_the_old_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "combo.json")
            track_file.save(path, FULL)
            before = track_file.load(path)
            with self.assertRaises(TypeError):
                track_file.save(path, dict(FULL, notes=[object()]))
            self.assertEqual(track_file.load(path), before)
            track_file.update(path, saved_attempts=[])
            after = track_file.load(path)
            self.assertNotIn("saved_attempts", after)
            self.assertEqual(after["key_inputs"], before["key_inputs"])
            self.assertEqual(os.listdir(folder), ["combo.json"])


if __name__ == "__main__":
    unittest.main()
