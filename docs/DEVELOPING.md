# Developing Wombo Combo

## Checking your changes

```
python tools/check_all.py
```

runs everything: the static checks, the unit tests, then six UI checks that each open the app for a minute or so
(leave the mouse and keyboard alone while they run). It ends with "All checks passed." or a list
of what failed. `--unit` skips the UI checks, which leaves a few seconds' worth.

**Static checks** (`tools/static_check.py`) read the source without running it: imports that
don't resolve, unused imports, names used but never defined, and widget classes named like one of
Kivy's built-in style rules (a class called `Switch` would be drawn as Kivy's switch).

**Unit tests** (`tests/`) cover the rules with no UI: grading key inputs (`test_key_inputs.py`),
runs, matching, button maps and game actions (`test_input_list.py`), layouts and control schemes
(`test_layouts.py`), and the playalong controller
driven tick by tick, the way the sampler thread drives it (`test_playalong.py`). They use the
standard library's `unittest`; `tests/helpers.py` has builders such as `track((10, 5), (2, 2, "Y"))`
(ten neutral frames, then two of down + Y). Run one file with
`python -m unittest discover -s tests -t tests -p test_key_inputs.py`.

**UI checks** (`tools/ui_check/`) run the real app in-process and drive it from a script:
`harness.py` feeds it clicks and keys, stands in for the controller (`checks/pads.py`), takes
screenshots, and records PASS/FAIL lines. Settings start from defaults every run and are kept apart
from your own. Screenshots and the log land in
`tools/ui_check/shots/<check>/`.

| Check | What it covers |
|---|---|
| `smoke` | A scored pass, the key input editor, remapping, game actions, saving attempts, overlay mode, help, cycling displays |
| `displays` | A practice pass in each of the three displays, the score banner, the hit flare |
| `overlay` | Overlay mode's window size with and without the card, across displays, the see-through background, and putting the window back |
| `export` | Exporting an input video (from the input list and the arrow lanes) and an overlay over a stand-in capture: a frame per recorded frame, the display drawn, the capture showing through |
| `controls` | A recording's control scheme and layout: picking, saving and opening them again, and every button showing; the player's own controls |
| `sound` | Records a stand-in game that flashes and beeps, and checks the video has both together. Runs by itself: nothing else may be on the screen |
| `hub` | Browsing, searching, opening, links and sharing against a stand-in hub (`tests/fake_hub.py`), and what's said when there's no hub |
| `docshots` | Not a check: regenerates the user guide's screenshots in `docs/images/` |

Run one with `python tools/ui_check/harness.py tools/ui_check/checks/overlay.py`. To write a new
one, copy a check: `steps(h)` is a generator that yields how long to wait between actions.

## Where things live

**The rules** (no UI; covered by the unit tests):

| File | What's in it |
|---|---|
| `key_inputs.py` | What a key input is, whether an attempt does it, and grading (hit, early, late, miss) |
| `input_list.py` | A track as runs of held input, and frame-by-frame matching |
| `button_map.py` | Remapping a recording's buttons to the player's |
| `my_controls.py` | The player's own layout per game, and the button map it gives a recording |
| `games.py` | Game profiles: actions, combinations, layouts, and their icons |
| `playalong.py` | The controller: playing, recording, practice scoring, runs and saved attempts, demos. Its state is private behind a lock |
| `playalong_views.py` | What the displays are given to draw, from the controller's state |
| `playalong_state.py` | `RunningState`, and `PlayalongStatus` (the controller's `status()`) |
| `track_file.py` | Reading and writing recordings (the `.json` format, versioned) |
| `recording_check.py` | Checks and tidies everything in a recording's file before it's used: they come from strangers |

**Input and output:** `sampler.py` (the 60 Hz input thread) and `timing.py`, `controller.py`
(reading pads), `virtual_pad.py` (demos), `screen_capture.py` and `video_writer.py` (recording and
encoding video; exports are drawn by the displays themselves, see `layouts/export_frames.py`),
`sound_capture.py` (the game's sound, put in the video once it's finished) and `game_window.py` (which
program is the game),
`file_dialogs.py` (Windows' open and save pickers).

**Wombo Combo Hub:** `hub.py` asks the website for recordings and sends one to be shared; the other
side is `combos/api.py` in the hub's repository, so a change to either has to suit the other.
Released versions of the app keep using it: add to its answers rather than change them.
`app_links.py` handles the app being started with a file or a `wombocombo://open/<name>` link, by the
copy that's already running if there is one. Calls to the hub are made on a thread of their own
(`main._ask_hub`), and nothing it answers is trusted.

**The app:**

| File | What's in it |
|---|---|
| `main.py` | The app: builds the window and wires everything together; actions the menus, keys and dialogs call |
| `jobs.py` | Saves and exports, one at a time off the UI thread; saves finish even as the app closes |
| `exports.py` | Writing the overlay and input videos |
| `settings.py` | Every setting with its default and type, and the Settings dialog's contents |
| `version.py` | The version, for the exe's details and releases |
| `keys.py` | Every action's keys (hotkeys and window shortcuts, which the player can change) and playing on the keyboard |
| `overlay.py` | Overlay mode's window: on top, opacity, see-through, fitting, putting it back |
| `guidance.py` | What the card, hint line and status bar say |
| `help_content.py` | What the Help dialog says |
| `theme.py` | Colours and type sizes |
| `glyphs.py` | The direction arrows, drawn |

**On screen** (`layouts/`):

| File | What's in it |
|---|---|
| `input_list_layout.py` | The input list display |
| `arrow_lanes_layout.py` | The arrow lanes display |
| `ring_layout.py` | The ring display |
| `falling.py` | Prompts falling down columns, with hold lines (arrow lanes, ring buttons) |
| `feedback.py` | Verdicts, the pass banner and the getting-started card, for every display |
| `export_frames.py` | Draws a display offscreen, frame by frame, for exported videos |
| `menu_bar.py` | The menu bar |
| `dialogs/` | One module per dialog |
| `ui_kit.py` | The app's own buttons, toggles, pickers, menus, tooltips, status bar, and `Dialog` |
| `drawing.py` | Texture helpers shared by the displays |
