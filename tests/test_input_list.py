"""The input list's model: runs of held input, frame matching, button remapping and game actions."""
import unittest

from helpers import key_input, state, track

import input_rules
from games import GAMES, default_layout, keyboard, scheme_actions, scheme_of, to_actions
from button_map import full_map, inverse_map, map_key, map_key_input, map_state
from input_list import LIST_BUTTON_ORDER, input_key, match_runs, runs_in_range
from playalong import PlayalongController


class Runs(unittest.TestCase):
    def test_runs_split_where_the_input_changes(self):
        t = track((3, 5), (2, 2, "Y"), (4, 5))
        self.assertEqual(runs_in_range(t, 0, 9), [(0, 3, (5, ())), (3, 2, (2, ("Y",))), (5, 4, (5, ()))])

    def test_a_run_is_followed_past_the_range_so_its_count_is_right(self):
        t = track((50, 2))
        self.assertEqual(runs_in_range(t, 20, 30), [(0, 50, (2, ()))])

    def test_unplayed_frames_are_skipped(self):
        t = [None, None] + track((3, 6))
        self.assertEqual(runs_in_range(t, 0, 5), [(2, 3, (6, ()))])

    def test_input_key_lists_buttons_in_display_order(self):
        self.assertEqual(input_key(state(6, "B", "X")), (6, ("X", "B")))


class Matching(unittest.TestCase):
    def test_match_runs_mark_matched_and_missed_frames(self):
        target = track((4, 2))
        attempt = track((2, 2), (2, 5))
        self.assertEqual(match_runs(target, attempt, 0, 4), [(0, 2, True), (2, 2, False)])


class ButtonMaps(unittest.TestCase):
    def test_a_map_covers_every_button(self):
        self.assertEqual(full_map({"X": "LB"})["LB"], "LB")
        self.assertEqual(inverse_map({"X": "LB", "LB": "X"})["LB"], "X")

    def test_states_keys_and_key_inputs_are_renamed(self):
        mapping = {"X": "LB", "LB": "X"}
        self.assertEqual(map_state(state(2, "X"), mapping), state(2, "LB"))
        self.assertEqual(map_key((2, ("X",)), mapping), (2, ("LB",)))
        self.assertEqual(map_key_input(key_input(0, 1, buttons=["X"]), mapping)["buttons"], ["LB"])
        self.assertIsNone(map_state(None, mapping))


class GameActions(unittest.TestCase):
    LAYOUT = {"X": "LP", "Y": "MP", "RB": "HP", "A": "LK", "B": "MK", "RT": "HK"}

    def test_single_buttons_are_their_actions(self):
        self.assertEqual(to_actions("sf6", self.LAYOUT, ["Y"]), ["MP"])

    def test_buttons_pressed_together_can_be_one_action(self):
        self.assertEqual(to_actions("sf6", self.LAYOUT, ["RB", "RT"]), ["DI"])
        self.assertEqual(to_actions("sf6", self.LAYOUT, ["Y", "B"]), ["DP"])

    def test_after_a_normal_parry_buttons_are_a_drive_rush_cancel(self):
        self.assertEqual(to_actions("sf6", self.LAYOUT, ["Y", "B"], after_normal=True), ["DRC"])

    def test_every_game_is_complete(self):
        for key, game in GAMES.items():
            with self.subTest(game=key):
                for scheme, controls in game["schemes"].items():
                    layout = controls["layout"]
                    self.assertLessEqual(set(layout), set(LIST_BUTTON_ORDER))
                    self.assertEqual(sorted(layout.values()), sorted(scheme_actions(key, scheme)))  # Each once.
                    self.assertEqual(scheme_of(key, layout), scheme)
                    self.assertEqual(sorted(keyboard(key, layout)[0].values()), sorted(layout.values()))
                    self.assertFalse(set(keyboard(key, layout)[0]) & set("wasd"))  # Those move.
                    self.assertEqual(len(set(controls["keys"])), len(controls["keys"]))
                    input_rules.resolve(key, scheme=scheme, layout=layout, user={})
                self.assertEqual({a for s in game["schemes"] for a in scheme_actions(key, s)}, set(game["actions"]))
                self.assertLessEqual(game.get("normals", set()), set(game["actions"]))
                for parts, _, _ in game["combos"]:
                    self.assertLessEqual(set(parts), set(game["actions"]))
                self.assertTrue(input_rules.has_pack(key))
                self.assertGreater(len(input_rules.pack_characters(key, user={})), 10)
                self.assertLessEqual(set(input_rules.load_pack(key).get("schemes", {})), set(game["schemes"]))

    def test_2xko_combinations(self):
        layout = default_layout("2xko")
        for buttons, shown in ((["X", "Y"], ["DASH"]), (["X", "B"], ["PARRY"]), (["Y", "B"], ["THROW"]),
                               (["LT", "RT"], ["ULT"]), (["A", "RT"], ["BREAK"]), (["LT", "B"], ["SUPER1"]),
                               (["RT", "X"], ["SUPER2"]), (["LB"], ["DASH"]), (["X", "A"], ["L", "T"])):
            with self.subTest(buttons=buttons):
                self.assertEqual(to_actions("2xko", layout, buttons), shown)


class RolledButtons(unittest.TestCase):
    """In 2XKO, a button still held from the move before doesn't make a combination with the next one."""

    def controller(self, game, *spans):
        controller = PlayalongController()
        controller.set_lead_in(0)
        controller.set_input_track(track(*spans))
        controller.set_game(game)
        controller.set_show_actions(True)
        return controller

    def shown(self, *args):
        return [buttons for _, _, (_, buttons) in self.controller(*args).list_snapshot(0, 60).target_runs if buttons]

    def test_pressed_together_or_in_turn(self):
        self.assertEqual(self.shown("2xko", (5, 5), (4, 5, "X", "Y"), (5, 5)), [("DASH",)])
        self.assertEqual(self.shown("2xko", (5, 5), (2, 5, "X"), (4, 5, "X", "Y")), [("L",), ("DASH",)])
        self.assertEqual(self.shown("2xko", (5, 5), (3, 5, "X"), (4, 5, "X", "Y")), [("L",), ("L", "M")])
        self.assertEqual(self.shown("2xko", (3, 5, "X", "Y"),), [("DASH",)])  # Down from the first frame.
        # Turning the stick doesn't change what was pressed.
        self.assertEqual(self.shown("2xko", (9, 5, "X"), (3, 5, "X", "Y"), (3, 6, "X", "Y")),
                         [("L",), ("L", "M"), ("L", "M")])

    def test_a_long_hold_of_both_is_one(self):
        self.assertEqual(self.shown("2xko", (5, 5), (3, 6, "X", "Y"), (200, 5, "X", "Y"), (5, 6, "X", "Y"))[0], ("DASH",))
        controller = self.controller("2xko", (200, 5, "X", "Y"), (5, 6, "X", "Y"))
        controller.set_frame(202)
        self.assertEqual(controller.list_snapshot(1, 1).target_runs[0][2], (6, ("DASH",)))

    def test_street_fighter_is_as_it_was(self):
        self.assertEqual(self.shown("sf6", (5, 5), (9, 5, "X"), (4, 5, "X", "A")), [("LP",), ("THROW",)])

    def test_the_live_input_reads_the_same(self):
        for before, shown in ((1, ("DASH",)), (6, ("L", "M"))):
            controller = self.controller("2xko", (30, 5))
            for frame in track((5, 5), (before, 5, "X"), (4, 5, "X", "Y")):
                controller.tick(frame)
            self.assertEqual(controller.list_snapshot(1, 1).live_key, (5, shown))

    def test_the_snapshot_says_whose_actions_it_shows(self):
        controller = self.controller("marvel-tokon", (5, 5, "A"))
        self.assertEqual(controller.list_snapshot(1, 5).game, "marvel-tokon")
        controller.set_show_actions(False)
        self.assertIsNone(controller.list_snapshot(1, 5).game)
        controller.set_show_actions(True)
        controller.set_game("ggst")  # One the app doesn't know: its buttons.
        self.assertIsNone(controller.list_snapshot(1, 5).game)


if __name__ == "__main__":
    unittest.main()
