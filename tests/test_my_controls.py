"""The player's own controls: read back safely, and mapping recordings to their buttons."""
import itertools
import random
import unittest

from helpers import state

from button_map import full_map
from games import GAMES, action_name, default_layout, scheme_actions
from input_list import LIST_BUTTON_ORDER
from my_controls import button_map, cant_play, from_setting, to_setting
from sampler import InputSampler

CLASSIC, MODERN = default_layout("sf6"), default_layout("sf6", "modern")


class Setting(unittest.TestCase):
    def test_it_comes_back_as_it_was(self):
        controls = {"sf6": MODERN, "2xko": {"X": "L", "LB": "PARRY"}}
        self.assertEqual(from_setting(to_setting(controls)), controls)
        self.assertEqual(to_setting({"sf6": {}}), "")

    def test_only_what_the_app_knows_is_read(self):
        self.assertEqual(from_setting("sf6:X=LP,Y=LP,Q=MP,B=??,A;tekken:X=1;;2xko:;junk"), {"sf6": {"X": "LP"}})
        self.assertEqual(from_setting(""), {})


class Mapping(unittest.TestCase):
    def test_each_action_goes_to_the_players_button(self):
        mine = dict(CLASSIC, X="MP", Y="LP")
        self.assertEqual(button_map("sf6", CLASSIC, mine), {"X": "Y", "Y": "X"})
        self.assertEqual(button_map("sf6", CLASSIC, CLASSIC), {})

    def test_nothing_to_go_by_leaves_it_alone(self):
        self.assertEqual(button_map("sf6", CLASSIC, None), {})
        self.assertEqual(button_map("sf6", {}, CLASSIC), {})
        self.assertEqual(button_map(None, {}, None), {})
        self.assertEqual(button_map("sf6", MODERN, CLASSIC), {})

    def test_a_button_left_over_takes_one_with_nothing_on_it(self):
        mine = {"X": "LP", "Y": "MP", "RT": "HP", "A": "LK", "B": "MK", "LB": "HK"}
        mapping = full_map(button_map("sf6", CLASSIC, mine))  # Its LB and LT are DI and DP: mine has neither.
        self.assertEqual((mapping["RB"], mapping["RT"]), ("RT", "LB"))
        self.assertEqual({mapping["LB"], mapping["LT"]}, {"RB", "LT"})

    def test_it_is_always_one_to_one_and_right(self):
        rng = random.Random(1)
        for game, profile in GAMES.items():
            for scheme, _ in itertools.product(profile["schemes"], range(200)):
                actions = scheme_actions(game, scheme)
                theirs, mine = (dict(zip(rng.sample(LIST_BUTTON_ORDER, 8), rng.sample(actions, rng.randint(1, len(actions)))))
                                for _ in range(2))
                mapping = button_map(game, theirs, mine)
                full = full_map(mapping)
                self.assertEqual(sorted(full.values()), sorted(LIST_BUTTON_ORDER))
                if mapping:
                    for button, action in theirs.items():
                        if action in mine.values():
                            self.assertEqual(mine[full[button]], action)

    def test_a_layout_naming_an_action_twice_still_maps(self):
        mapping = full_map(button_map("sf6", {"X": "LP", "Y": "LP", "A": "HK"}, dict(CLASSIC, X="HK", RT="LP")))
        self.assertEqual(sorted(mapping.values()), sorted(LIST_BUTTON_ORDER))


class CantPlay(unittest.TestCase):
    def test_what_their_controls_cant_do_is_said(self):
        mine = {button: action for button, action in CLASSIC.items() if action != "DP"}
        self.assertIn("DP", cant_play("sf6", CLASSIC, mine, {"LT"}))
        self.assertEqual(cant_play("sf6", CLASSIC, mine, {"X"}), "")
        self.assertIn("Modern", cant_play("sf6", MODERN, CLASSIC, {"X"}))
        self.assertEqual(cant_play("sf6", CLASSIC, None, {"X"}), "")


class Presses(unittest.TestCase):
    def test_each_press_is_heard_once(self):
        states = iter([state(5), state(5, "X"), state(5, "X", "LB"), state(5), state(5, "X")])
        sampler = InputSampler(lambda *_: None)
        sampler.reader = type("Pad", (), {"poll": lambda self: next(states)})()
        heard = []
        sampler.on_press = heard.append
        for _ in range(5):
            sampler._poll()
        self.assertEqual(heard, ["X", "LB", "X"])

    def test_every_action_has_a_name(self):
        for game, profile in GAMES.items():
            for scheme in profile["schemes"]:
                for action in scheme_actions(game, scheme):
                    self.assertNotEqual(action_name(game, action), action)


if __name__ == "__main__":
    unittest.main()
