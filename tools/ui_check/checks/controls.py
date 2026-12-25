"""Which button is which: a recording's control scheme and layout, kept when it's saved and opened
again, with every button pressed shown."""
import os

import track_file
from games import default_layout
from pads import popup

BUTTONS = ("X", "Y", "A", "B", "LB", "RB", "LT", "RT")


def recording(h, name, layout=None):
    """A recording file pressing each button in turn."""
    frames = []
    for pressed in BUTTONS:
        for down in (pressed, None):
            frames += [{"direction": 5, **{b: int(b == down) for b in BUTTONS}} for _ in range(20)]
    path = os.path.join(h.shots, f"{name}.json")
    track_file.save(path, {"inputs": frames, "game": "sf6", "action_layout": layout,
                           "key_inputs": [{"start": 158, "end": 164, "buttons": ["LB"]}]})
    return path


def shown(c):
    return [buttons[0] for _, _, (_, buttons) in c.list_snapshot(0, 400).target_runs if buttons]


def steps(h):
    c = h.app.playalong_controller
    h.app.set_list_zoom(4.0); h.app.input_list_layout.set_lookahead(6.0)
    # Saved by 0.2.0: six buttons named, the shoulders left out.
    path = recording(h, "six", {"X": "LP", "Y": "MP", "RB": "HP", "A": "LK", "B": "MK", "RT": "HK"})
    h.app.open_track(path); yield 0.5
    h.check("buttons without an action show as the buttons",
            shown(c) == ["LP", "MP", "LK", "MK", "(LB)", "HP", "(LT)", "HK"], shown(c))
    h.shot("six"); yield 0.3
    h.app.edit_game_actions(); yield 0.4
    dialog = popup(h, "GameActionsPopup")
    h.check("the dialog knows it's Classic", dialog.scheme_spinner.text == "Classic"
            and dialog.spinners["LB"].text == "None", dialog.scheme_spinner.text)
    dialog.scheme_spinner.text = "Modern"; yield 0.2
    h.check("picking Modern gives its layout and its actions", c.get_game()[1] == default_layout("sf6", "modern")
            and "SP" in dialog.spinners["X"].values and "LP" not in dialog.spinners["X"].values, c.get_game()[1])
    dialog.spinners["LT"].text = "None"; yield 0.2
    h.shot("dialog"); yield 0.3
    dialog.dismiss(); yield 0.3
    h.shot("modern"); yield 0.3
    before = c.get_game()
    h.app.save()
    while h.app.jobs.busy():
        yield 0.1
    h.app.open_track(path); yield 0.4
    h.check("saved and opened again, it's still the same", c.get_game() == before and "SP" in shown(c), c.get_game())
    h.app.edit_game_actions(); yield 0.3
    dialog = popup(h, "GameActionsPopup")
    dialog.game_spinner.text = "2XKO"; yield 0.2
    h.check("a game with one scheme has nothing to pick", dialog.scheme_spinner.disabled
            and dialog.scheme_spinner.text == "Standard" and c.get_game() == ("2xko", default_layout("2xko")))
    dialog.game_spinner.text = "None"; yield 0.2
    h.check("nor does no game", dialog.scheme_spinner.disabled and c.get_game() == (None, {}))
    dialog.game_spinner.text = "Street Fighter 6"; yield 0.2
    h.check("a game starts with its usual controls", c.get_game() == ("sf6", default_layout("sf6")))
    dialog.dismiss(); yield 0.2
    h.app.unsaved_edits = False
