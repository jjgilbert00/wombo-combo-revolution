"""Checks everything in a recording file before the app uses it.

Recordings are shared, so a file can come from anyone: it may be damaged, hand-edited, or made to
break things. clean() takes what json gave and returns a recording where every part is what the rest
of the app expects (types, ranges, sizes), so nothing after it has to be careful. A bad frame means
the file isn't a recording (ValueError); anything else that's wrong is left out, and the rest of the
recording still opens. clean_layer() does the same for a set of input rule changes (input_rules.py),
the player's own rule packs included, since those are files people edit too.

The limits are far above what the app makes. They're there so a file can't make it hang.
"""
import math
import re

from input_list import LIST_BUTTON_ORDER

MAX_FRAMES = 60 * 60 * 60  # An hour.
MAX_KEY_INPUTS, MAX_NOTES, MAX_SAVED = 1000, 1000, 1000
MAX_NOTE, MAX_NAME = 2000, 80
MAX_RULES, MAX_EXCEPTIONS, MAX_STEPS, MAX_CHARACTERS = 200, 400, 16, 200
MAX_RULE_FRAMES = 600  # The longest any rule's timing can be: 10 s.
KEY = re.compile(r"[a-z0-9][a-z0-9-]{0,40}")  # Rule sets and characters: also file names, so nothing else.


# ---- Values -------------------------------------------------------------------------------------

def _whole(value, low, high):
    """value if it's a whole number in low..high (true and false aren't numbers), else None."""
    return value if type(value) is int and low <= value <= high else None


def _text(value, longest=MAX_NAME):
    return value[:longest] if isinstance(value, str) else ""


def _items(value, most):
    return value[:most] if isinstance(value, list) else []


def _dict(value):
    return value if isinstance(value, dict) else {}


def _directions(value, most=9):
    """The numpad directions in a list, in order."""
    return [d for d in _items(value, most) if _whole(d, 1, 9)]


def _key(value):
    return value if isinstance(value, str) and KEY.fullmatch(value) else None


def _pairs(value):
    """{button: name} with recorded buttons and short names."""
    return {b: v[:20] for b, v in _dict(value).items() if b in LIST_BUTTON_ORDER and isinstance(v, str) and v}


def _action_layout(value):
    """{recorded button: what it does}. A name the app doesn't know is kept and shown, so only what can
    be: no line breaks or other control characters, no markup, and no brackets, which mean a button."""
    named = {b: "".join(c for c in v if c.isprintable() and c not in "[]&()").strip() for b, v in _pairs(value).items()}
    return {b: v for b, v in named.items() if v}


# ---- The recording ------------------------------------------------------------------------------

def _frame(frame):
    """One controller state; ValueError if it isn't one."""
    if not isinstance(frame, dict) or not _whole(frame.get("direction"), 1, 9):
        raise ValueError("not a controller state")
    return {"direction": frame["direction"], **{b: 1 if frame.get(b) else 0 for b in LIST_BUTTON_ORDER}}


def _attempt(value, length):
    """An attempt: a state, or null where nothing was played, per frame; None if it isn't one."""
    if not isinstance(value, list):
        return None
    try:
        return [None if frame is None else _frame(frame) for frame in value[:length]]
    except ValueError:
        return None


def _span(value, length):
    """(start, end) of a note or key input, within the recording; None if there isn't one."""
    item = _dict(value)
    start, end = _whole(item.get("start"), 0, length - 1), _whole(item.get("end"), 0, MAX_FRAMES)
    return None if start is None or end is None or end < start else (start, min(end, length - 1))


def clean_accept(accept):
    """What a key input accepts of its own (input_rules.with_key_input_overrides)."""
    accept, cleaned = _dict(accept), {}
    if accept.get("strict") is True:
        cleaned["strict"] = True
    directions = _directions(accept.get("directions"))
    if directions:
        cleaned["directions"] = sorted(set(directions))
    for name in ("simultaneous", "buffer", "max_frames"):
        if _whole(accept.get(name), 0, MAX_RULE_FRAMES) is not None:
            cleaned[name] = accept[name]
    charge = _charge(accept.get("charge"))
    if charge:
        cleaned["charge"] = {"frames": charge["frames"], "keep": charge["keep"]}
    return cleaned


def _key_input(value, length):
    span = _span(value, length)
    if span is None:
        return None
    direction = _whole(value.get("direction"), 1, 9)
    motion, buttons = value.get("motion"), value.get("buttons")
    cleaned = {
        "start": span[0], "end": span[1], "direction": direction,
        "motion": _directions(motion, MAX_STEPS),
        "buttons": [b for b in LIST_BUTTON_ORDER if b in _items(buttons, 20)],
        "exact": value.get("exact") is True, "hold": _whole(value.get("hold"), 0, span[1] - span[0] + 1) or 0,
    }
    if value.get("charge") is True:
        cleaned["charge"] = True
    if isinstance(value.get("motion_name"), str) and value["motion_name"]:
        cleaned["motion_name"] = value["motion_name"][:20]
    accept = clean_accept(value.get("accept"))
    if accept:
        cleaned["accept"] = accept
    return cleaned


def _note(value, length):
    span = _span(value, length)
    text = _text(_dict(value).get("text"), MAX_NOTE).strip()
    return {"start": span[0], "end": span[1], "text": text} if span and text else None


def _saved_attempt(value, length):
    attempt = _attempt(_dict(value).get("attempt"), length)
    if attempt is None:
        return None
    created = value.get("created")
    is_time = isinstance(created, (int, float)) and math.isfinite(created) and 0 <= created < 2 ** 32
    return {"name": _text(value.get("name")), "created": created if is_time else 0, "attempt": attempt,
            "shown": value.get("shown") is not False}


def _button_map(value):
    """{recorded button: the player's}, if it's one-to-one; else none."""
    mapping = {b: v for b, v in _pairs(value).items() if v in LIST_BUTTON_ORDER}
    full = [mapping.get(b, b) for b in LIST_BUTTON_ORDER]
    return mapping if len(set(full)) == len(full) else {}


def clean(data):
    """A recording file's contents (a dict with an "inputs" list), checked: only the parts the app
    knows, each as the app would have written it. ValueError if its frames aren't a recording's."""
    frames = data["inputs"]
    if len(frames) > MAX_FRAMES:
        raise ValueError("it's over an hour long")
    inputs = []
    for number, frame in enumerate(frames):
        try:
            inputs.append(_frame(frame))
        except ValueError as e:
            raise ValueError(f"frame {number} is {e}") from e
    length = len(inputs)
    keep = lambda check, name, most: [item for item in (check(v, length) for v in _items(data.get(name), most))
                                      if item is not None]
    cleaned = {
        "inputs": inputs,
        "attempt": _attempt(data.get("attempt"), length),
        "notes": keep(_note, "notes", MAX_NOTES),
        "key_inputs": keep(_key_input, "key_inputs", MAX_KEY_INPUTS),
        "saved_attempts": keep(_saved_attempt, "saved_attempts", MAX_SAVED),
        "button_map": _button_map(data.get("button_map")),
        "game": _key(data.get("game")),
        "action_layout": _action_layout(data.get("action_layout")),
        "character": _key(data.get("character")),
        "input_rules": clean_rule_changes(data.get("input_rules")),
        "recorded_side": data.get("recorded_side") if data.get("recorded_side") in ("left", "right") else None,
    }
    return {name: value for name, value in cleaned.items() if value or name == "inputs"}


# ---- Input rules ---------------------------------------------------------------------------------

def _steps(value):
    """A motion's steps, each the directions it takes; None if any isn't."""
    if not isinstance(value, list) or not 1 <= len(value) <= MAX_STEPS:
        return None
    steps = [_directions(step) for step in value]
    return steps if all(steps) else None


def _charge(value):
    value = _dict(value)
    frames, keep = _whole(value.get("frames"), 1, MAX_RULE_FRAMES), _whole(value.get("keep"), 0, MAX_RULE_FRAMES)
    if frames is None or keep is None:
        return None
    charge = {"frames": frames, "keep": keep}
    for name in ("frames_two", "keep_two"):
        if _whole(value.get(name), 0, MAX_RULE_FRAMES):
            charge[name] = value[name]
    return charge


# What a rule of each type can't do without; a change to a rule from another layer can have any of them.
_NEEDS = {"direction_classes": ("classes",), "neutral": (), "multi_press": ("window",), "buffer": ("frames",),
          "motion": ("steps",)}


def _rule(value):
    """A rule entry: a whole rule, or a change to one by id. None if it's neither."""
    value = _dict(value)
    rule_id = _text(value.get("id"), 60)
    if not rule_id:
        return None
    rule = {"id": rule_id}
    for name in ("enabled", "remove"):
        if isinstance(value.get(name), bool):
            rule[name] = value[name]
    for name, longest in (("name", MAX_NAME), ("about", 500)):
        if _text(value.get(name)):
            rule[name] = value[name][:longest]
    for name in ("window", "frames", "max_frames", "max_step_gap"):
        if _whole(value.get(name), 0, MAX_RULE_FRAMES) is not None:
            rule[name] = value[name]
    source = _dict(value.get("source"))
    if source:
        rule["source"] = {"verified": source.get("verified") is not False,
                          **({"note": source["note"][:500]} if _text(source.get("note")) else {})}
    classes = [directions for directions in map(_directions, _items(value.get("classes"), 9)) if directions]
    if classes:
        rule["classes"] = classes
    if _steps(value.get("steps")):
        rule["steps"] = _steps(value["steps"])
    if isinstance(value.get("shortcuts"), list):
        rule["shortcuts"] = [steps for steps in map(_steps, _items(value["shortcuts"], 12)) if steps]
    if _directions(value.get("written"), MAX_STEPS):
        rule["written"] = _directions(value["written"], MAX_STEPS)
    if _charge(value.get("charge")):
        rule["charge"] = _charge(value["charge"])
    if "type" in value:
        kind = value["type"]
        if not isinstance(kind, str) or kind not in _NEEDS or any(name not in rule for name in _NEEDS[kind]):
            return None
        rule["type"] = kind
    return rule


def _exception(value):
    value = _dict(value)
    rule, direction, button = _text(value.get("rule"), 60), _whole(value.get("direction"), 1, 9), _text(value.get("button"), 20)
    return {"rule": rule, "direction": direction, "button": button} if rule and direction and button else None


def clean_layer(layer):
    """A layer of rule changes (input_rules.py: "Your rules"): its rules, exceptions and characters."""
    layer, cleaned = _dict(layer), {}
    if _text(layer.get("name")):
        cleaned["name"] = _text(layer["name"])
    if layer.get("custom") is True:
        cleaned["custom"] = True
    for part, check, most in (("rules", _rule, MAX_RULES), ("except", _exception, MAX_EXCEPTIONS),
                              ("allow", _exception, MAX_EXCEPTIONS)):
        entries = [entry for entry in map(check, _items(layer.get(part), most)) if entry]
        if entries:
            cleaned[part] = entries
    characters = {}
    for key, character in list(_dict(layer.get("characters")).items())[:MAX_CHARACTERS]:
        if _key(key):
            characters[key] = clean_layer({k: v for k, v in _dict(character).items() if k != "characters"})
    if characters:
        cleaned["characters"] = characters
    return cleaned


def clean_rule_changes(value):
    """A recording's "input_rules": its own changes, whether it's strict, and its custom rule set."""
    value = _dict(value)
    cleaned = {part: entries for part, entries in clean_layer(value).items() if part in ("rules", "except", "allow")}
    if value.get("strict") is True:
        cleaned["strict"] = True
    if _key(value.get("pack")):
        cleaned["pack"] = value["pack"]
        pack = clean_layer(value.get("pack_data"))
        if pack:
            cleaned["pack_data"] = pack
    return cleaned
