"""Action layouts: a recording's own is never lost or misread, whichever controls it's in, and a
button that was pressed is always shown."""
import unittest

from kivy.resources import resource_find

from helpers import key_input, state, track

import input_rules
import recording_check
from games import GAMES, default_layout, draw_action_icon, keyboard, scheme_actions, scheme_of, to_actions, unnamed_button
from input_list import LIST_BUTTON_ORDER
from key_inputs import HIT, MISS
from playalong import PlayalongController
from rule_edits import RulesSession

CLASSIC, MODERN = default_layout("sf6"), default_layout("sf6", "modern")
SIX_BUTTONS = {"X": "LP", "Y": "MP", "RB": "HP", "A": "LK", "B": "MK", "RT": "HK"}  # What the app saved up to 0.2.0.


def opened(layout, *spans, game="sf6", key_inputs=(), button_map=None):
    controller = PlayalongController()
    controller.set_lead_in(0)
    controller.set_input_track(track(*spans), key_inputs=list(key_inputs), button_map=button_map)
    controller.set_game(game, layout)
    controller.set_show_actions(True)
    return controller


def shown(controller):
    return [buttons for _, _, (_, buttons) in controller.list_snapshot(0, 200).target_runs if buttons]


class Schemes(unittest.TestCase):
    def test_a_layouts_actions_say_which_controls_its_for(self):
        self.assertEqual(scheme_of("sf6", CLASSIC), "classic")
        self.assertEqual(scheme_of("sf6", MODERN), "modern")
        self.assertEqual(scheme_of("sf6", {"RB": "L", "LT": "DP", "LB": "DI"}), "modern")
        for undecided in ({}, None, {"LB": "DP"}, {"X": "Something else"}):
            self.assertEqual(scheme_of("sf6", undecided), "classic")

    def test_each_scheme_offers_its_own_actions(self):
        self.assertEqual(scheme_actions("sf6", "classic"), ["LP", "MP", "HP", "LK", "MK", "HK", "DP", "DI"])
        self.assertEqual(scheme_actions("sf6", "modern"), ["L", "M", "H", "SP", "AUTO", "DP", "DI", "THR"])

    def test_the_keyboard_plays_the_recordings_controls(self):
        self.assertEqual(keyboard("sf6", CLASSIC)[0]["u"], "LP")
        self.assertEqual(keyboard("sf6", MODERN)[0]["u"], "L")
        self.assertEqual(keyboard("tekken-8", {"X": "1"})[0]["u"], "LP")  # A game the app doesn't know.


    def test_only_keys_the_layout_has_a_button_for_play(self):
        self.assertEqual(keyboard("sf6", CLASSIC)[1],
                         "[b]U I O[/b] punch, [b]J K L[/b] kick, [b]M[/b] parry, [b],[/b] impact")
        self.assertEqual(keyboard("sf6", {})[1], keyboard("sf6", CLASSIC)[1])
        keys, hint = keyboard("sf6", SIX_BUTTONS)
        self.assertEqual("".join(keys), "uiojkl")
        self.assertEqual(hint, "[b]U I O[/b] punch, [b]J K L[/b] kick")


class KeepingLayouts(unittest.TestCase):
    def test_a_modern_recording_keeps_its_layout_and_shows_it(self):
        controller = opened(MODERN, (5, 5), (4, 6, "Y"), (5, 5), (4, 5, "RT", "A"))
        self.assertEqual(controller.get_game(), ("sf6", MODERN))
        self.assertEqual(shown(controller), [("SP",), ("M", "AUTO")])

    def test_an_action_the_app_doesnt_know_is_kept_and_shown_by_name(self):
        layout = dict(SIX_BUTTONS, LB="NEW")
        controller = opened(layout, (5, 5), (4, 5, "LB", "X"))
        self.assertEqual(controller.get_game()[1], layout)
        self.assertEqual(shown(controller), [("LP", "NEW")])
        session = RulesSession(controller)
        self.assertEqual(session.button_names()[-1], "NEW")

    def test_an_actions_case_doesnt_matter(self):
        self.assertEqual(opened({"X": "lp", "Y": "Mp"}, (5, 5)).get_game()[1], {"X": "LP", "Y": "MP"})

    def test_names_from_a_file_can_only_be_names(self):
        cleaned = recording_check.clean({"inputs": track((3, 5)), "action_layout": {
            "X": "[b]LP[/b]", "Y": "a\nb\x00", "A": " (LB) ", "B": "[]", "LB": "x" * 50, "RB": 7, "ZZ": "LP"}})
        self.assertEqual(cleaned["action_layout"], {"X": "bLP/b", "Y": "ab", "A": "LB", "LB": "x" * 20})

    def test_any_name_can_be_drawn(self):
        font = resource_find("data/fonts/Roboto-Bold.ttf")
        for name in ("W" * 20, "日本", "é", ".") + tuple(GAMES["sf6"]["actions"]):
            self.assertEqual(draw_action_icon("sf6", name, 52, font).size, (52, 52))


class EveryButtonShows(unittest.TestCase):
    def test_a_button_the_layout_leaves_out_shows_as_the_button(self):
        controller = opened(SIX_BUTTONS, (5, 5), (4, 5, "LB"), (5, 5), (4, 2, "X", "LT"),
                            key_inputs=[key_input(4, 8, buttons=["LB"])])
        self.assertEqual(shown(controller), [("(LB)",), ("LP", "(LT)")])
        self.assertEqual(controller.list_snapshot(0, 60).upcoming[0][0], "(LB)")
        self.assertEqual(controller.list_snapshot(0, 60).key_inputs[0][1]["buttons"], ["(LB)"])

    def test_remapped_it_shows_as_the_players(self):
        controller = opened(SIX_BUTTONS, (5, 5), (4, 5, "LB"), button_map={"LB": "LT", "LT": "LB"})
        self.assertEqual(shown(controller), [("(LT)",)])
        controller.tick(state(5, "LT"))  # The player's.
        self.assertEqual(controller.list_snapshot(0, 60).live_key, (5, ("(LT)",)))

    def test_only_a_buttons_name_in_brackets_is_one(self):
        self.assertEqual(unnamed_button("(LB)"), "LB")
        for action in ("LB", "(ZZ)", "()", "(", "", "A"):
            self.assertIsNone(unnamed_button(action))

    def test_nothing_pressed_goes_unseen_in_any_layout(self):
        for game in GAMES:
            for scheme in GAMES[game]["schemes"]:
                for layout in (default_layout(game, scheme), {}):
                    for button in LIST_BUTTON_ORDER:
                        self.assertTrue(to_actions(game, layout, [button]), (game, scheme, button))


class Shortcuts(unittest.TestCase):
    def test_shortcut_buttons_are_named(self):
        self.assertEqual(shown(opened(None, (5, 5), (4, 5, "LB"), (30, 5), (4, 5, "LT"))), [("DI",), ("DP",)])
        self.assertEqual(shown(opened(MODERN, (5, 5), (4, 5, "LT"), (30, 5), (4, 5, "X", "A"))), [("THR",), ("THR",)])

    def test_a_parry_button_after_a_normal_is_a_drive_rush_cancel(self):
        self.assertEqual(shown(opened(None, (5, 5), (4, 2, "Y"), (6, 5), (4, 5, "LT"))), [("MP",), ("DRC",)])
        self.assertEqual(shown(opened(MODERN, (5, 5), (4, 2, "A"), (6, 5), (4, 5, "RB"))), [("M",), ("DRC",)])

    def test_moving_the_stick_doesnt_rename_a_held_parry(self):
        for buttons in (("LT",), ("Y", "B")):
            after = opened(None, (5, 5), (4, 2, "Y"), (6, 5), (12, 5, *buttons), (12, 6, *buttons))
            self.assertEqual(shown(after), [("MP",), ("DRC",), ("DRC",)])
            alone = opened(None, (5, 5), (12, 5, *buttons), (12, 6, *buttons))
            self.assertEqual(shown(alone), [("DP",), ("DP",)])

    def test_a_shortcut_isnt_a_normal(self):
        self.assertEqual(shown(opened(None, (5, 5), (4, 5, "LB"), (6, 5), (4, 5, "LT"))), [("DI",), ("DP",)])

    def test_a_shortcut_with_its_own_combination_is_one_move(self):
        self.assertEqual(to_actions("sf6", CLASSIC, ["Y", "B", "LT"]), ["DP"])


class ModernRules(unittest.TestCase):
    def grade(self, layout, direction, button="Y"):
        """How a press of the button in this direction does for one recorded at neutral."""
        controller = opened(layout, (10, 5), (3, 5, button), (20, 5),
                            key_inputs=[key_input(9, 13, direction=5, buttons=[button])])
        controller.play()
        for frame in track((10, direction), (3, direction, button), (20, 5)):
            controller.tick(frame)
        return controller.get_judgements()[0][2]

    def test_a_direction_with_special_is_another_special(self):
        self.assertEqual(self.grade(MODERN, 5), HIT)
        self.assertEqual(self.grade(MODERN, 6), MISS)

    def test_classic_is_as_it_was(self):
        self.assertEqual(self.grade(CLASSIC, 6, "X"), HIT)  # 6LP is the same jab as 5LP.

    def test_the_rules_say_which_controls_they_are_for(self):
        self.assertIn("Modern", input_rules.resolve("sf6", scheme="modern", user={}).name)
        layers = RulesSession(opened(MODERN, (5, 5))).layers()
        self.assertEqual([layers.rules[r]["enabled"] for r in ("crouching", "standing")], [False, False])


if __name__ == "__main__":
    unittest.main()
