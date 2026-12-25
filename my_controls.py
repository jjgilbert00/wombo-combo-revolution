"""The player's own controls: which of their buttons does what in each game ({"sf6": {"X": "LP", ...}}).

A new recording is labelled with them, and a recording made with another layout is mapped to them, so
the list, scoring and demos follow the player's buttons without remapping each recording by hand. A
game they haven't set up isn't in there, and its recordings show the buttons they were made with.

They're one setting, "sf6:X=LP,Y=MP;2xko:X=L", so a player's file never says anything the app can't
check: only games, buttons and actions it knows are read back.
"""
from button_map import full_map
from games import GAMES, scheme_of
from input_list import LIST_BUTTON_ORDER


def from_setting(text):
    """{game: {button: action}} from the setting, leaving out anything that isn't one."""
    controls = {}
    for part in text.split(";"):
        game, _, pairs = part.partition(":")
        if game not in GAMES:
            continue
        layout = {}
        for pair in pairs.split(","):
            button, _, action = pair.partition("=")
            if button in LIST_BUTTON_ORDER and action in GAMES[game]["actions"] and action not in layout.values():
                layout[button] = action
        if layout:
            controls[game] = layout
    return controls


def to_setting(controls):
    return ";".join(f"{game}:" + ",".join(f"{button}={action}" for button, action in layout.items())
                    for game, layout in controls.items() if layout)


def button_map(game, recorded, mine):
    """The button map ({recorded button: the player's}, where they differ) from a recording's layout to
    the player's: each button becomes the player's for the same action. Buttons whose action the player
    has no button for, or that have no action, stay themselves if that's free, or take one that's left,
    since a map has to be one-to-one. {} if there's nothing to go by: no controls set up for the game,
    or the recording uses other ones (Modern, not Classic), where the same action isn't the same move."""
    if not mine or not recorded or scheme_of(game, recorded) != scheme_of(game, mine):
        return {}
    my_button = {action: button for button, action in mine.items()}
    mapping, free = {}, list(LIST_BUTTON_ORDER)
    for button, action in recorded.items():
        if my_button.get(action) in free:
            mapping[button] = my_button[action]
            free.remove(mapping[button])
    left = [button for button in LIST_BUTTON_ORDER if button not in mapping]
    for button in [b for b in left if b in free]:
        mapping[button] = button
        free.remove(button)
    free.sort(key=lambda button: button in mine)  # Ones the player has nothing on first.
    mapping.update(zip([b for b in left if b not in mapping], free))
    return {button: theirs for button, theirs in full_map(mapping).items() if button != theirs}


def cant_play(game, recorded, mine, used):
    """Why the player's controls can't do what a recording does, as a sentence, or "". used: the
    recorded buttons it presses."""
    if not mine or not recorded:
        return ""
    theirs, yours = scheme_of(game, recorded), scheme_of(game, mine)
    if theirs != yours:
        names = {key: scheme["name"] for key, scheme in GAMES[game]["schemes"].items()}
        return f"It was made with {names[theirs]} controls, and yours are {names[yours]}"
    missing = [recorded[button] for button in LIST_BUTTON_ORDER
               if button in used and button in recorded and recorded[button] not in mine.values()]
    return f"It uses {' and '.join(dict.fromkeys(missing))}, which your controls have no button for" if missing else ""
