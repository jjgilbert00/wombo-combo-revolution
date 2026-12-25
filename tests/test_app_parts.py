"""The parts split out of the app that don't need a window: the recording file, settings and keys."""
import ast
import json
import os
import tempfile
import unittest

from helpers import source, track

import keys
import track_file
from settings import DEFAULTS, Settings


class TrackFile(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.path = os.path.join(self.folder, "take.json")

    def write_raw(self, data):
        with open(self.path, "w") as f:
            json.dump(data, f)

    def test_a_saved_recording_loads_back(self):
        notes = [{"start": 1, "end": 2, "text": "hi"}]
        track_file.save(self.path, {"inputs": track((3, 2)), "notes": notes, "key_inputs": [], "attempt": None})
        data = track_file.load(self.path)
        self.assertEqual((data["inputs"], data["notes"]), (track((3, 2)), notes))
        with open(self.path) as f:
            self.assertEqual(json.load(f)["version"], track_file.VERSION)
        self.assertNotIn("key_inputs", data)  # Empty parts are left out.

    def test_the_side_it_was_recorded_from_is_kept(self):
        track_file.save(self.path, {"inputs": track((3, 2)), "recorded_side": "right"})
        self.assertEqual(track_file.load(self.path)["recorded_side"], "right")

    def test_the_oldest_saves_are_a_bare_list_of_frames(self):
        self.write_raw(track((2, 6)))
        self.assertEqual(track_file.load(self.path)["inputs"], track((2, 6)))

    def test_a_newer_format_is_refused(self):
        self.write_raw({"version": track_file.VERSION + 1, "inputs": []})
        with self.assertRaises(track_file.TrackFileError):
            track_file.load(self.path)

    def test_something_else_is_refused(self):
        self.write_raw({"hello": 1})
        with self.assertRaises(track_file.TrackFileError):
            track_file.load(self.path)

    def test_update_keeps_the_rest(self):
        track_file.save(self.path, {"inputs": track((2, 5)), "notes": [{"start": 0, "end": 0, "text": "n"}]})
        saved = [{"name": "a", "created": 5, "shown": True, "attempt": track((2, 6))}]
        track_file.update(self.path, saved_attempts=saved)
        data = track_file.load(self.path)
        self.assertEqual((len(data["notes"]), data["saved_attempts"]), (1, saved))


class FakeConfig(dict):
    def get(self, section, name):
        return self[name]

    def getint(self, section, name):
        return int(self[name])

    def getfloat(self, section, name):
        return float(self[name])

    def getboolean(self, section, name):
        return str(self[name]) in ("1", "True", "true")

    def set(self, section, name, value):
        self[name] = str(value)


class SettingsAccess(unittest.TestCase):
    def setUp(self):
        self.settings = Settings(FakeConfig({name: str(value) for name, value in Settings.defaults().items()}))

    def test_settings_come_back_as_their_defaults_type(self):
        self.assertIs(self.settings.loop, True)
        self.assertEqual(self.settings.lookahead, 1.5)
        self.assertEqual(self.settings.lead_in, 60)

    def test_an_unknown_name_is_an_error(self):
        with self.assertRaises(AttributeError):
            self.settings.lokahead
        with self.assertRaises(AttributeError):
            self.settings.set("lokahead", 2)

    def test_toggle(self):
        self.assertIs(self.settings.toggle("loop"), False)
        self.assertIs(self.settings.loop, False)

    def test_the_old_hub_address_is_replaced_once(self):
        """0.1.0 and 0.2.0 saved it, so a new default alone wouldn't reach their players."""
        config = self.settings.config
        config.write = lambda: None
        self.settings.set("hub", "http://localhost:8000")
        self.settings.upgrade()
        self.assertEqual(self.settings.hub, "https://wombocombohub.com")
        self.settings.set("hub", "http://localhost:8000")  # A hub of their own, set since.
        self.settings.upgrade()
        self.assertEqual(self.settings.hub, "http://localhost:8000")

    def test_a_hub_the_player_chose_is_kept(self):
        self.settings.config.write = lambda: None
        self.settings.set("hub", "http://192.168.1.5:8000")
        self.settings.upgrade()
        self.assertEqual(self.settings.hub, "http://192.168.1.5:8000")

    def test_the_lanes_default_lists_every_lane(self):
        lanes_layout = source("layouts", "input_list_layout.py")
        for lane in DEFAULTS["lanes"][0].split(","):
            self.assertIn(f'"{lane}":', lanes_layout)


class Keys(unittest.TestCase):
    def test_every_key_names_a_method_the_app_has(self):
        tree = ast.parse(source("main.py"))
        app = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "WomboComboApp")
        methods = {node.name for node in app.body if isinstance(node, ast.FunctionDef)}
        named = [method for method, _, _, _ in keys.ACTIONS]
        self.assertEqual([m for m in named if m not in methods], [])

    def tearDown(self):
        keys.use(keys.Bindings())

    def test_window_shortcuts(self):
        self.assertEqual(keys.window_shortcut(32, []), "toggle_playback")
        self.assertEqual(keys.window_shortcut(115, ["ctrl"]), "save")
        self.assertEqual(keys.window_shortcut(115, ["numlock"]), "save_attempt")  # Locks aren't modifiers.
        self.assertIsNone(keys.window_shortcut(115, ["shift"]))
        self.assertIsNone(keys.window_shortcut(282, []))  # F1 is a hotkey: the listener has it.

    def test_the_defaults_use_each_key_once_and_are_all_allowed(self):
        names = [name for name in keys.Bindings().keys.values() if name]
        self.assertEqual(len(names), len(set(names)))
        for (kind, method), name in keys.Bindings().keys.items():
            if name:
                self.assertEqual(keys.problem(kind, name), "", (kind, method, name))

    def test_key_names(self):
        self.assertEqual(keys.key_name(111, ["ctrl"]), "Ctrl+O")
        self.assertEqual(keys.key_name(284, ["shift", "ctrl"]), "Ctrl+Shift+F3")
        self.assertEqual(keys.key_name(27, []), "Esc")
        self.assertIsNone(keys.key_name(304, ["shift"]))  # Shift on its own.
        self.assertIsNone(keys.key_name(273, []))  # The arrows play the game.
        self.assertIsNone(keys.key_name(115, ["meta"]))  # Win+S is Windows' own.

    def test_hotkeys_are_noticed_without_seeing_any_other_key(self):
        states, asked, called = {}, [], []

        def key_state(vk):
            asked.append(vk)
            return states.get(vk, 0)

        listener = keys.HotkeyListener(called.append, key_state)
        F6, SHIFT = 0x75, 0x10
        states[0x74] = 1 | 0x8000  # F5, already down when the app starts.
        for state, expected in (({}, []), ({F6: 0x8000 | 1}, ["play"]), ({F6: 0x8000}, []),  # Once while held.
                                ({F6: 1}, []), ({F6: 1}, ["play"]),  # A tap between two looks.
                                ({}, []), ({F6: 0x8000, SHIFT: 0x8000}, ["demo_recording"]), ({}, []),
                                ({F6: 0x8000, 0x11: 0x8000}, [])):  # Ctrl+F6 isn't one.
            states.pop(F6, None), states.pop(SHIFT, None), called.clear()
            states.update(state)
            listener.look()
            self.assertEqual(called, expected, state)
        hotkeys = {keys.KEYS[name.split("+")[-1]][1] for (kind, _), name in keys.Bindings().keys.items()
                   if kind == keys.HOTKEY and name}
        self.assertEqual(set(asked) - {0x10, 0x11, 0x12}, hotkeys)

    def test_hotkeys_need_an_f_key_ctrl_or_alt(self):
        self.assertEqual(keys.problem(keys.HOTKEY, "Ctrl+P"), "")
        self.assertEqual(keys.problem(keys.HOTKEY, "Shift+F9"), "")
        self.assertNotEqual(keys.problem(keys.HOTKEY, "P"), "")  # Would go off while typing or playing.
        self.assertNotEqual(keys.problem(keys.HOTKEY, "Shift+F"), "")
        self.assertEqual(keys.problem(keys.SHORTCUT, "P"), "")

    def test_a_key_moves_from_the_action_that_had_it(self):
        bindings, moved = keys.Bindings().assign(keys.SHORTCUT, "add_note", "K")
        self.assertEqual(moved, (keys.SHORTCUT, "mark_key_input"))
        self.assertEqual(bindings.get(keys.SHORTCUT, "add_note"), "K")
        self.assertEqual(bindings.get(keys.SHORTCUT, "mark_key_input"), "")
        # A hotkey also works in the window, so a shortcut can't have the same key.
        bindings, moved = keys.Bindings().assign(keys.SHORTCUT, "save", "F4")
        self.assertEqual(moved, (keys.HOTKEY, "toggle_practice"))
        self.assertIsNone(bindings.method_for(keys.HOTKEY, "F4"))

    def test_changes_are_kept_as_a_setting(self):
        bindings, _ = keys.Bindings().assign(keys.HOTKEY, "play", "Ctrl+Alt+P")
        bindings, _ = bindings.assign(keys.SHORTCUT, "save", "")
        text = bindings.to_setting()
        self.assertEqual(text, "hotkey.play=Ctrl+Alt+P,shortcut.save=")
        again = keys.Bindings.from_setting(text)
        self.assertEqual(again.keys, bindings.keys)
        keys.use(again)
        self.assertIsNone(keys.window_shortcut(115, ["ctrl"]))
        self.assertEqual(keys.fill("{hot_play} / {save} / {open_track}"), "Ctrl+Alt+P / no key / Ctrl+O")
        self.assertEqual(keys.Bindings.from_setting("").keys, keys.Bindings().keys)

    def test_a_bad_setting_is_ignored(self):
        bindings = keys.Bindings.from_setting("hotkey.play=P,shortcut.nothing=X,junk,shortcut.save=Numpad9")
        self.assertEqual(bindings.keys, keys.Bindings().keys)

    def test_the_keyboard_plays_as_a_controller(self):
        layout = {"X": "LP", "Y": "MP", "RB": "HP", "A": "LK", "B": "MK", "RT": "HK"}
        self.assertEqual(keys.keyboard_state({"down", "i"}, layout, {}), {"direction": 2, "Y": 1})
        self.assertEqual(keys.keyboard_state({"i"}, layout, {"Y": "LB", "LB": "Y"}), {"direction": 5, "LB": 1})
        self.assertIsNone(keys.keyboard_state(set(), layout, {}))

    def test_each_game_has_its_own_keys(self):
        self.assertEqual(keys.keyboard_state({"down", "m"}, None, {}, "2xko"), {"direction": 2, "LT": 1})  # 2S1
        self.assertEqual(keys.keyboard_state({"l"}, None, {}, "marvel-tokon"), {"direction": 5, "RT": 1})  # QS
        self.assertEqual(keys.keyboard_state({"i"}, None, {}, None), {"direction": 5, "Y": 1})  # No game: SF6's.
        self.assertEqual([keys.game_key(ord(key), "2xko") for key in "wm.o"], ["up", "m", ".", None])
        self.assertIsNone(keys.game_key(ord("m"), "sf6"))  # Still a shortcut there.
        self.assertEqual(keys.game_key(274, "sf6"), "down")


class Samples(unittest.TestCase):
    def test_every_sample_presses_only_what_it_asks_for(self):
        folder = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "samples")
        samples = [name for name in os.listdir(folder) if name.endswith(".json")]
        self.assertTrue(samples)
        for name in samples:
            with self.subTest(sample=name):
                data = track_file.load(os.path.join(folder, name))
                pressed = {b for frame in data["inputs"] for b, down in frame.items() if b != "direction" and down}
                self.assertEqual(pressed, {b for k in data["key_inputs"] for b in k["buttons"]})


if __name__ == "__main__":
    unittest.main()
