"""Game profiles: a game's actions, so inputs can be shown as what they do in that game (a medium
punch, a Drive Impact) instead of which controller buttons were pressed.

A profile has single-button actions (each drawn as an icon) and combinations: buttons pressed
together that do something of their own, drawn as a labelled badge in place of their buttons. A
recording picks a profile and says which of its recorded buttons is which action (its "action
layout").

A game has one control scheme or more (Street Fighter 6's Classic and Modern), each with the game's
usual layout for it on an Xbox controller. Which one a recording uses isn't kept: its layout's
actions say (scheme_of).

A profile's key, schemes and action names are the hub's for that game (combos/seed/catalog.py
there), so a recording shared from here says the same there. A layout can name an action the profile
hasn't got (the hub had it first, or the file's from a newer app): it's kept, and shown by its name.
A button the layout doesn't name is shown as the button, so nothing pressed goes unseen.

The icons are drawn here, not taken from the game.
"""
from PIL import Image, ImageDraw, ImageFont

from input_list import LIST_BUTTON_ORDER

LIGHT = (86, 190, 255)
MEDIUM = (255, 204, 51)
HEAVY = (255, 82, 82)
DRIVE = (92, 214, 118)
NEUTRAL = (160, 160, 170)
DASH = (199, 199, 217)

GAMES = {
    "sf6": {
        "name": "Street Fighter 6",
        "actions": {  # name: (kind, colour), in display order. Kinds: punch, kick, letters, badge.
            "LP": ("punch", LIGHT), "MP": ("punch", MEDIUM), "HP": ("punch", HEAVY),
            "LK": ("kick", LIGHT), "MK": ("kick", MEDIUM), "HK": ("kick", HEAVY),
            # Modern's: three attacks, specials on a button (SP), and Assist (AUTO) for combos and more.
            "L": ("letters", LIGHT), "M": ("letters", MEDIUM), "H": ("letters", HEAVY),
            "SP": ("letters", (255, 95, 210)), "AUTO": ("badge", (232, 232, 245)),
            # One-button shortcuts, in both.
            "DP": ("badge", DRIVE), "DI": ("badge", DRIVE), "THR": ("badge", NEUTRAL),
        },
        # (actions pressed together, name, colour). Checked in order; each button counts once.
        "combos": [
            (("HP", "HK"), "DI", DRIVE),  # Drive Impact
            (("MP", "MK"), "DP", DRIVE),  # Drive Parry, or a Drive Rush Cancel when it cancels a normal
            (("LP", "LK"), "THROW", NEUTRAL),
            (("L", "M"), "THR", NEUTRAL),
        ],
        # A Drive Parry (or MP+MK) straight after a normal is a Drive Rush Cancel instead.
        "after_normal": {"DP": ("DRC", 20)},  # name: (name instead, within this many frames of a normal)
        "normals": {"LP", "MP", "HP", "LK", "MK", "HK", "L", "M", "H"},
        # The usual layouts are as guides list them for an Xbox pad (Dexerto and others, December 2026).
        "schemes": {
            "classic": {
                "name": "Classic",
                "layout": {"X": "LP", "Y": "MP", "RB": "HP", "A": "LK", "B": "MK", "RT": "HK", "LB": "DI", "LT": "DP"},
                # Playing on the PC's keyboard (keys.py): the game's own keys for the attacks, and the app's
                # choice for the rest. WASD and the arrows always move.
                "keys": {"u": "LP", "i": "MP", "o": "HP", "j": "LK", "k": "MK", "l": "HK", "m": "DP", ",": "DI"},
                "keys_hint": (("uio", "punch"), ("jkl", "kick"), ("m", "parry"), (",", "impact")),
            },
            "modern": {
                "name": "Modern",
                "layout": {"X": "L", "A": "M", "B": "H", "Y": "SP", "RT": "AUTO", "RB": "DP", "LB": "DI", "LT": "THR"},
                "keys": {"u": "L", "i": "M", "o": "H", "j": "SP", "k": "AUTO", "l": "THR", "m": "DP", ",": "DI"},
                "keys_hint": (("uio", "attack"), ("j", "special"), ("k", "assist"), ("l", "throw"), ("m", "parry"),
                              (",", "impact")),
            },
        },
    },
    "marvel-tokon": {
        "name": "Marvel Tokon: Fighting Souls",
        "actions": {
            "L": ("letters", (79, 195, 255)), "M": ("letters", (255, 210, 63)), "H": ("letters", (255, 77, 94)),
            "U": ("letters", (180, 107, 255)),  # Unique
            "A": ("letters", (62, 224, 107)),  # Assemble: assists, and with L a counter or crossover
            "QS": ("letters", (255, 138, 31)),  # Quick Skill
            "DASH": ("badge", DASH), "SWAP": ("badge", (95, 227, 208)),
        },
        # None named: what its button pairs do depends on more than the buttons (L+A is a counter, or a
        # crossover while guarding).
        "combos": [],
        "after_normal": {},
        "schemes": {"standard": {
            "name": "Standard",
            "layout": {"X": "L", "Y": "M", "B": "H", "A": "A", "RB": "U", "RT": "QS", "LB": "DASH", "LT": "SWAP"},
            # The app's choice: the game's own PC keys aren't documented.
            "keys": {"u": "L", "i": "M", "o": "H", "j": "U", "k": "A", "l": "QS", "m": "DASH", ",": "SWAP"},
            "keys_hint": (("uio", "attack"), ("j", "Unique"), ("k", "Assemble"), ("l", "Quick Skill"), ("m", "dash"),
                          (",", "swap")),
        }},
    },
    "2xko": {
        "name": "2XKO",
        "actions": {
            "L": ("letters", (220, 176, 255)), "M": ("letters", (189, 125, 255)), "H": ("letters", (154, 107, 255)),
            "S1": ("letters", (63, 196, 255)), "S2": ("letters", (255, 77, 77)), "T": ("letters", (205, 242, 92)),
            "DASH": ("badge", DASH), "PARRY": ("badge", (255, 179, 71)),
        },
        "combos": [
            (("S1", "S2"), "ULT", (255, 214, 90)),
            (("T", "S1"), "BREAK", (205, 242, 92)), (("T", "S2"), "BREAK", (205, 242, 92)),
            *[((special, attack), f"SUPER{n}", colour) for n, special, colour in
              ((1, "S1", (63, 196, 255)), (2, "S2", (255, 77, 77))) for attack in ("L", "M", "H")],
            (("M", "H"), "THROW", NEUTRAL), (("L", "M"), "DASH", DASH), (("L", "H"), "PARRY", (255, 179, 71)),
        ],
        # Combos here roll from one attack into the next, so buttons are only a combination when they go
        # down within this many frames of each other, not when one's still held from the move before.
        "together": 2,
        "after_normal": {},
        "schemes": {"standard": {
            "name": "Standard",
            "layout": {"X": "L", "Y": "M", "B": "H", "A": "T", "LT": "S1", "RT": "S2", "LB": "DASH", "RB": "PARRY"},
            # The game's own keys, except Dash and Parry, which are optional there.
            "keys": {"j": "L", "k": "M", "l": "H", "m": "S1", ",": "S2", ".": "T", "u": "DASH", "i": "PARRY"},
            "keys_hint": (("jkl", "attack"), ("m,", "specials"), (".", "tag"), ("u", "dash"), ("i", "parry")),
        }},
    },
}


# What the actions shown by a short name are called, where that isn't plain.
ACTION_NAMES = {
    "sf6": {"LP": "Light Punch", "MP": "Medium Punch", "HP": "Heavy Punch", "LK": "Light Kick", "MK": "Medium Kick",
            "HK": "Heavy Kick", "L": "Light", "M": "Medium", "H": "Heavy", "SP": "Special", "AUTO": "Assist",
            "DP": "Drive Parry", "DI": "Drive Impact", "THR": "Throw"},
    "marvel-tokon": {"L": "Light", "M": "Medium", "H": "Heavy", "U": "Unique", "A": "Assemble", "QS": "Quick Skill",
                     "DASH": "Dash", "SWAP": "Swap"},
    "2xko": {"L": "Light", "M": "Medium", "H": "Heavy", "S1": "Special 1", "S2": "Special 2", "T": "Tag",
             "DASH": "Dash", "PARRY": "Parry"},
}


def action_name(game, action):
    """An action's name in full: "Drive Parry" for DP."""
    return ACTION_NAMES.get(game, {}).get(action, action)


# ---- Control schemes and layouts -----------------------------------------------------------------

def scheme_of(game, layout):
    """Which of a game's control schemes a layout is for: the one with the most of its actions, or
    the game's first if they're level (or there's no layout)."""
    schemes, used = GAMES[game]["schemes"], set((layout or {}).values())
    return max(schemes, key=lambda name: len(used & set(schemes[name]["layout"].values())))  # max keeps the first.


def default_layout(game, scheme=None):
    """The game's usual layout for a control scheme (default: its first)."""
    schemes = GAMES[game]["schemes"]
    return dict(schemes[scheme if scheme in schemes else next(iter(schemes))]["layout"])


def scheme_actions(game, scheme):
    """The actions a control scheme has, in the game's order."""
    has = set(GAMES[game]["schemes"][scheme]["layout"].values())
    return [name for name in GAMES[game]["actions"] if name in has]


def tidy_layout(game, layout):
    """A layout with the game's own spelling of its actions ("lp" is LP) and the rest as they are."""
    known = {name.lower(): name for name in GAMES[game]["actions"]}
    return {button: known.get(action.lower(), action) for button, action in layout.items()}


def keyboard(game, layout=None):
    """(keys, hint) for playing a game on the keyboard: {key: action}, and which keys do what for the
    player, in the layout's control scheme. Only keys for actions the layout has a button for: the rest
    would play nothing. A game the app doesn't know gets Street Fighter 6's."""
    if game not in GAMES:
        game, layout = "sf6", None
    scheme = GAMES[game]["schemes"][scheme_of(game, layout)]
    has = set((layout or scheme["layout"]).values())
    keys = {key: action for key, action in scheme["keys"].items() if action in has}
    hint = [(" ".join(key.upper() for key in group if key in keys), what) for group, what in scheme["keys_hint"]]
    return keys, ", ".join(f"[b]{group}[/b] {what}" for group, what in hint if group)


# ---- Showing inputs as actions -------------------------------------------------------------------

def unnamed(button):
    """How a button the layout has no action for is written among actions: "(LB)", since a plain "A"
    is an action in some games."""
    return f"({button})"


def unnamed_button(name):
    """The button an unnamed() name is for, or None if it's an action."""
    return name[1:-1] if name[:1] == "(" and name[1:-1] in LIST_BUTTON_ORDER else None


def to_actions(game, layout, buttons, after_normal=False, together=lambda buttons: True, button_map=None):
    """The actions for recorded buttons pressed together: combinations first (each button used
    once), then single actions, in the game's order, then ones the game doesn't know and buttons with
    no action in the layout (as unnamed(), renamed through button_map to the player's). after_normal
    says a normal attack was just pressed (for context-dependent names), and together(buttons) whether
    buttons that are down went down together, or make no combination."""
    profile = GAMES[game]
    actions = {}
    for button in buttons:
        if button in layout:
            actions.setdefault(layout[button], button)
    in_context = lambda name: profile["after_normal"].get(name, (name,))[0] if after_normal else name
    shown = []
    for parts, name, _ in profile["combos"]:
        if all(part in actions for part in parts) and together([actions[part] for part in parts]):
            for part in parts:
                del actions[part]
            shown.append(in_context(name))
    shown += [in_context(name) for name in profile["actions"] if name in actions]
    shown += [name for name in actions if name not in profile["actions"]]
    shown += [unnamed((button_map or {}).get(button, button)) for button in buttons if button not in layout]
    return list(dict.fromkeys(shown))  # A shortcut button on top of its combination is one move.


def normal_window(game):
    """How far back to look for a normal attack, for names that depend on it (0 if none do)."""
    return max((frames for _, frames in GAMES[game]["after_normal"].values()), default=0)


def is_normal(game, action):
    """Whether an action is a normal attack, for names that depend on one coming before."""
    return action in GAMES[game].get("normals", ())


def together_window(game):
    """How many frames apart a combination's buttons can go down (0 if being down at once is enough)."""
    return GAMES[game].get("together", 0)


def _colour_of(game, name):
    profile = GAMES[game]
    if name in profile["actions"]:
        return profile["actions"][name][1]
    for _, combo, colour in profile["combos"]:
        if combo == name:
            return colour
    for base, (alt, _) in profile["after_normal"].items():
        if alt == name:
            return _colour_of(game, base)
    return NEUTRAL


DARK = (30, 30, 36, 255)


def _fist(draw, s, colour):
    """A fist seen from the front: four knuckles along the top, fingers folded, the thumb across."""
    line = max(2, s // 40)
    draw.rounded_rectangle([s * 0.24, s * 0.3, s * 0.78, s * 0.72], radius=s * 0.1, fill=colour)
    for i in range(4):  # Knuckles
        x = s * 0.25 + i * s * 0.132
        draw.ellipse([x, s * 0.22, x + s * 0.13, s * 0.36], fill=colour)
    for i in range(1, 4):  # Gaps between the folded fingers
        x = s * 0.25 + i * s * 0.132
        draw.line([x, s * 0.3, x, s * 0.46], fill=DARK, width=line)
    draw.rounded_rectangle([s * 0.2, s * 0.5, s * 0.64, s * 0.64], radius=s * 0.07, fill=colour, outline=DARK,
                           width=line)  # Thumb
    draw.rectangle([s * 0.36, s * 0.72, s * 0.68, s * 0.82], fill=colour)  # Wrist


def _foot(draw, s, colour):
    """A shoe from the side, toe forward: the kick icon."""
    line = max(2, s // 40)
    points = [(0.2, 0.7), (0.2, 0.3), (0.42, 0.3), (0.46, 0.44), (0.62, 0.5), (0.8, 0.54), (0.84, 0.7)]
    draw.polygon([(x * s, y * s) for x, y in points], fill=colour)
    draw.ellipse([s * 0.7, s * 0.52, s * 0.88, s * 0.72], fill=colour)  # Rounded toe
    draw.rounded_rectangle([s * 0.16, s * 0.68, s * 0.88, s * 0.8], radius=s * 0.05, fill=colour, outline=DARK,
                           width=line)  # Sole
    for i in range(3):  # Laces
        x = s * (0.47 + i * 0.08)
        draw.line([x, s * (0.46 + i * 0.02), x + s * 0.03, s * (0.53 + i * 0.02)], fill=DARK, width=line)


def _letters(draw, s, colour, name, font_path):
    """The button's own name, as the game writes it on its button."""
    font = ImageFont.truetype(font_path, int(s * (0.62 if len(name) == 1 else 0.46)))
    draw.text((s / 2, s / 2), name, font=font, fill=colour, anchor="mm")


def draw_action_icon(game, name, size, font_path):
    """An RGBA icon for an action: a fist, a foot or the button's letters in its colour on a dark
    disc, or for a combination (or an action that isn't an attack), its name on a badge in its colour."""
    scale = 4
    s = size * scale
    image = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    colour = _colour_of(game, name)
    kind = GAMES[game]["actions"].get(name, ("badge",))[0]
    if kind != "badge":
        draw.ellipse([s * 0.0, s * 0.0, s * 1.0, s * 1.0], fill=DARK)  # A dark rim around the coloured ring.
        draw.ellipse([s * 0.07, s * 0.07, s * 0.93, s * 0.93], fill=DARK, outline=colour + (255,),
                     width=max(2, s // 16))
        if kind == "letters":
            _letters(draw, s, colour + (255,), name, font_path)
        else:
            (_fist if kind == "punch" else _foot)(draw, s, colour + (255,))
    else:
        draw.rounded_rectangle([s * 0.02, s * 0.14, s * 0.98, s * 0.86], radius=s * 0.18, fill=colour + (255,),
                               outline=(20, 20, 24, 255), width=max(2, s // 20))
        font_size = int(s * (0.5 if len(name) <= 2 else 0.38 if len(name) == 3 else 0.24 if len(name) < 6 else 0.21))
        font = ImageFont.truetype(font_path, font_size)
        width = font.getlength(name)
        if width > s * 0.9:  # A name the game doesn't have, longer than any of its own.
            font = ImageFont.truetype(font_path, max(1, int(font_size * s * 0.9 / width)))
        draw.text((s / 2, s / 2), name, font=font, fill=(20, 20, 24, 255), anchor="mm")
    return image.resize((size, size), Image.LANCZOS)
