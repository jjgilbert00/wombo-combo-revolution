"""The recording file: a track and everything made for it, as a .json file next to its .mp4.

    {"version": 2,
     "fps": 60,
     "inputs": [frame, ...],              # the recording: one controller state per frame
     "attempt": [frame or null, ...],     # the player's last attempt, if any
     "notes": [...],                      # see PlayalongController
     "key_inputs": [...],                 # see key_inputs.py
     "saved_attempts": [...],             # attempts the player kept
     "button_map": {...},                 # recorded button -> the player's
     "game": "sf6", "action_layout": {...},
     "character": "ryu",                  # for the game's input rules (rule_packs/)
     "input_rules": {"strict": true,      # graded literally, not by the game's rules
                     "rules": [...], "except": [...], "allow": [...],   # the recording's own changes
                     "pack": "my-game", "pack_data": {...}},           # a custom rule set, and a copy
     "recorded_side": "left" or "right"}  # the side of the screen it was recorded from

Directions are numpad notation as if the character faces right (6 is forward), whichever side the
recording was made from (see facing.py): "recorded_side" says which that was, for whoever watches its
video. A file without it was saved before the app knew sides, so one recorded from the right side
reads mirrored until it's flipped (Edit > Flip sides). Only "inputs" is required; empty parts are left
out. Version 1 files are the same without "version"; the oldest saves are a bare list of frames.
load() reads all of them, and checks everything in them: a recording can come from anyone
(recording_check.py).

Reading and writing the file happens here and only here.
"""
import json
import os

import recording_check
from sampler import FPS

VERSION = 2
PARTS = ("attempt", "notes", "key_inputs", "saved_attempts", "button_map", "game", "action_layout", "character",
         "input_rules", "recorded_side")


class TrackFileError(ValueError):
    """The file isn't a recording this app can read."""


def base_name(path):
    """A recording's path without its extension. Only .json and .mp4 are extensions: names are often
    notation ("st.MP, cr.MP, MK Tatsumaki"), whose dots are part of the name."""
    base, extension = os.path.splitext(path)
    return base if extension.lower() in (".json", ".mp4") else path


def parse(raw):
    """The recording in a file's contents (str or bytes), as a dict with "inputs" and whichever parts it
    has, all checked. Raises TrackFileError if it isn't a recording."""
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError) as e:
        raise TrackFileError(f"not a recording ({e})") from e
    if isinstance(data, list):  # The oldest saves: just the frames.
        data = {"inputs": data}
    if not isinstance(data, dict) or not isinstance(data.get("inputs"), list) or not data["inputs"]:
        raise TrackFileError("not a recording (no inputs)")
    version = data.get("version", 1)
    if type(version) is not int:
        raise TrackFileError("not a recording (its version isn't a number)")
    if version > VERSION:
        raise TrackFileError(f"made by a newer version of the app (format {version})")
    try:
        return recording_check.clean(data)
    except ValueError as e:
        raise TrackFileError(f"not a recording ({e})") from e


def load(path):
    """The recording in a file (see parse()). Raises OSError if it can't be read, TrackFileError if it
    isn't a recording."""
    with open(path, "rb") as fin:
        return parse(fin.read())


def text(data):
    """A recording (a dict with "inputs" and any parts; empty ones are left out) as its file's text:
    one frame, note or key input to a line, so it's quick to write and easy to compare."""
    out = {"version": VERSION, "fps": FPS, "inputs": data["inputs"]}
    out.update({part: data[part] for part in PARTS if data.get(part)})

    def lines(items):
        return "[\n" + ",\n".join("  " + json.dumps(item, sort_keys=True) for item in items) + "\n ]"

    parts = [f" {json.dumps(name)}: " + (lines(value) if isinstance(value, list) and value else
                                         json.dumps(value, sort_keys=True))
             for name, value in sorted(out.items())]
    return "{\n" + ",\n".join(parts) + "\n}\n"


def save(path, data):
    """Writes a recording: a dict with "inputs" and any parts (empty ones are left out). It's written
    beside the file and then swapped in, so a crash or a full disk can't leave half a recording where a
    good one was."""
    temporary = f"{path}.tmp"
    try:
        with open(temporary, "w", encoding="utf-8", newline="\n") as fout:
            fout.write(text(data))
        os.replace(temporary, path)
    except OSError:
        if os.path.exists(temporary):
            os.remove(temporary)
        raise


def update(path, **parts):
    """Rewrites some parts of a saved recording (e.g. saved_attempts=...), keeping the rest."""
    data = load(path)
    data.update(parts)
    save(path, data)
