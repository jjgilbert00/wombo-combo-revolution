# Wombo Combo user guide

Wombo Combo records the inputs from your controller (and optionally the game on screen) while you
perform a combo. You then practise against that recording. The recording scrolls towards a line,
you press each input as it reaches the line, and the app shows exactly where your timing drifts.
Frame by frame, and attempt after attempt.

- [Quick start](#quick-start)
- [Sample combos](#sample-combos)
- [The screen](#the-screen)
- [Practising](#practising)
- [Recording your own combos](#recording-your-own-combos)
- [Marking what matters: key inputs](#marking-what-matters-key-inputs)
- [Game actions](#game-actions)
- [Notes](#notes)
- [Reviewing your attempts](#reviewing-your-attempts)
- [Demoing a combo in game](#demoing-a-combo-in-game)
- [Saving, opening and files](#saving-opening-and-files)
- [Wombo Combo Hub](#wombo-combo-hub)
- [Videos and overlay mode](#videos-and-overlay-mode)
- [Displays](#displays)
- [Settings](#settings)
- [Keys and mouse reference](#keys-and-mouse-reference)
- [Troubleshooting](#troubleshooting)

## Quick start

Wombo Combo runs on Windows. Any controller works, or the keyboard: Xbox-style pads directly;
PlayStation, Switch and most other pads and fight sticks through SDL, which reads their buttons by
position, like an Xbox pad's (Cross is A, Square X, L1 LB and so on).

1. Download **WomboCombo-windows.zip** and unzip it anywhere.
2. Run **WomboCombo.exe**. Nothing else to install.

(Windows may warn that the app is from an unknown publisher, since it isn't signed.
[Is it safe?](SAFETY.md) says how to check your download is the real one, and what the app does on your
computer. Then choose *More info > Run anyway*. To run from source instead: `pip install -r requirements.txt`, then
`python main.py`. To build the download yourself, see [BUILDING.md](BUILDING.md).)

**The first time it starts,** the app opens a short warm-up (light, medium and heavy punch, then a
Hadoken) with generous timing. Press **Space**, or **Start** on your controller, and press each
input as it reaches the white line. That's all there is to it. A verdict pops up for each input
("HIT", "LATE +2"...) and the pass ends with your score.

![The first go at the warm-up](images/first-go.png)

![A pass's result](images/pass-result.png)

No controller? Play on the keyboard with SF6's PC layout: **WASD** or the arrow keys to move,
**U I O** for light, medium and heavy punch, **J K L** for kicks. [Other games](#playing-on-the-keyboard)
have keys of their own.

**To practise a combo someone recorded:**

1. Press **Ctrl+O** and pick the recording. Either its `.mp4` or its `.json` works. You can also
   drag the file onto the window.
2. Press **Space** or **Start** on your controller in the app, or **F6** while the game has focus.
3. Press each input as it reaches the white line. The first inputs scroll in over a one-second
   lead-in, so you have time to get ready.

**To record your own:**

1. Press **F8**. This works while the game has focus.
2. Perform the combo.
3. Press **F8** again to stop.
4. Press **F12** to save it.

**To find one other players shared:** press **Ctrl+H** (see [Wombo Combo Hub](#wombo-combo-hub)).

With nothing loaded, the app offers these as buttons:

![The start screen](images/start-screen.png)

## Sample combos

The File menu has two Street Fighter 6 samples, ready to practise. They use the default Xbox
Classic layout (X = LP, **Y = MP**, RB = HP, A = LK, **B = MK**, RT = HK), with the character
facing right.

| Sample | Combo | What it shows |
|---|---|---|
| **SF6 Ryu** | st.MP, cr.MP, 214 MK (medium Tatsumaki) | **Link.** The cr.MP has a tight 3-frame window. **Special cancel.** A motion (`214`) buffered during cr.MP, then MK. **Ignoring noise.** The recording has a stray frame of down-forward, and its buttons are held longer than needed; neither is part of a key input, so neither is scored. |
| **SF6 Guile** | st.MP, cr.MP, [2] 8 MK (medium Flash Kick) | **Charge (a Hold key input).** Down must be held long enough for Flash Kick. Charging on the frame after st.MP is ideal (the purple bar), but you can start as late as the notch and still make it. |

Each sample comes with notes explaining it, and two saved example attempts so you can see how
runs are graded before playing. Ryu's late example shows a cr.MP two frames late (`+2`). Guile's
shows a charge started too late. Hide them from the attempts manager (**A**) once you've seen
them.

The samples were written by hand to be plausible, **not measured in the game**. The link and
cancel windows, and Guile's 36-frame charge, are placeholders. Check them against the game's frame
data (or your own recording) and adjust them by clicking a key input's tag. You can also change
the timeline in `samples/build_samples.py` and run it again.

## Where to find help in the app

You don't need to memorise anything in this guide. The app itself gives you:

- **The hint line** at the bottom left of the window, which always says what to do next for what
  you're doing.
- **Tooltips** when you hover over any button on the menu bar for half a second, or over a lane's
  name in the input list (which explains the lane, the frame meter's colours for one).
- **F1**, which has two tabs: *Getting started* (the steps, and what every colour means) and
  *Keys* (every key, grouped by task, with the ones that work in game marked).
- **Menus** that show each item's shortcut next to it, including the right-click menu.

## The screen

![Practising a Guile combo](images/practice-screen.png)

**The menu bar** runs across the top:

| Item | What it does |
|---|---|
| File, Edit, Attempts, View, Hub, Help | Menus. |
| Settings | Opens the settings (see [Settings](#settings)). |
| ● (red dot) / ■ | Starts and stops recording. |
| ▶ / ❚❚ | Plays or pauses the recording. |
| ❙◀ | Goes back to the first frame. |
| Loop | Whether playback repeats: gold when it's on. |
| Practice \| Review | Whether playing scores you or replays your last attempt: the one that's gold is in use; click the other to switch. |
| Demo | Plays the combo in game through a virtual controller. |

**The status bar** runs along the bottom. On the left is the hint line. On the right:
- the mode (PRACTICE, REVIEW, PAUSED, GET READY or REC) and the time;
- your score;
- messages (warnings, such as *No controller* or *Unsaved*, are pink);
- the controller in use;
- the input sampling rate, only if it's off (it should be about 60 Hz).

**The input list** is where practice happens. Time runs left to right. Inputs slide leftwards and
reach the **white line** on the frame they should be pressed. It works like a rhythm game, but you
read it like text. From the top, the lanes are:

| Lane | What it shows |
|---|---|
| **Frames** | One block per frame of the recording: grey is neutral, slate a direction, white a button. A white tick marks where the input changes. |
| **Target** | The recording. Each box is one input, as wide as it was held. Its label shows how many frames it lasts, the direction and the buttons. |
| **Key inputs** | Only what's required, once you've [marked key inputs](#marking-what-matters-key-inputs). |
| **You** | Your attempt, drawn the same way. The strip above it marks each frame green where you matched the recording and red where you didn't. |
| **Saved attempts / Recent attempts** | One compact, colour-coded row per earlier attempt, with a tick on each hit and a cross on each miss (see [Reviewing your attempts](#reviewing-your-attempts)). |

Under the lanes, next to the line, is your controller's **live input** right now. The line turns
green while you're matching the recording. **Notes** hang below that, pointing at the frames they
describe.

Every lane can be hidden from the **View** menu, which says whether each one is shown or hidden.
In a tall window the list grows to fill it.

## Practising

| To | Do this |
|---|---|
| Play / pause | **Start** on the controller or **Space** (in the app), **F6** / **F7** (in game), or the Play button |
| Start over | **Back** (View) on the controller or **Home** (in the app), **F5** (in game), or Restart |
| Practise one part | Right-click in the list and choose **Practise from here** |
| Look back | Scroll the mouse wheel (one frame per notch) or drag the list sideways |
| Zoom | **Ctrl+Wheel** |

- **Practice and Review.** In **Practice** mode, playing records your controller against the
  recording and scores it. In **Review** mode, playing replays your last attempt next to the
  recording, so you can watch where it went wrong. *Practice | Review* on the menu bar shows the
  mode you're in. **F4** switches.
- **Up next.** While playing, the space left of the line becomes a panel with the next inputs to
  make, still and large, so you don't have to read them on the move. The bar under the first
  fills as it approaches, then turns gold while its window is open. Verdicts (HIT, EARLY, LATE,
  MISS) pop up at the panel's foot. *View > Hide up-next panel* turns it off.
- **Feedback.** The line flares when you hit a key input, and a held arrow (arrow lanes) or a
  pressed button turns green while it's what the recording wants. *Settings > Hit sound* adds a
  soft tick for each hit, handy with the game in front. The grades and the score banner (below)
  can each be turned off in *Settings > Feedback*, as can the hints in the status bar.
- **Scroll speed.** Inputs appear 1.5 seconds before they reach the line. If that's too fast or too
  slow, change *Settings > Scroll speed* (0.75 to 3 seconds), or zoom with **Ctrl+Wheel**. While
  playing, frame counts are hidden and inputs that aren't key inputs fade back.
- **Lead-in.** When practice starts, and on every loop, the list scrolls in for a moment before
  the first frame (1 second by default). You can change or turn this off in
  [Settings](#settings).
- **Verdicts.** Each key input is judged the moment it's settled, next to the line: **HIT**,
  **EARLY -1** or **LATE +2** (frames outside the window), or **MISS**. When the pass ends, a
  banner gives its score and what went wrong, or **PERFECT** and how many in a row, plus your
  best for the recording.
- **Keyboard.** Without a controller, **WASD** or the arrows move and letters are the buttons: which
  ones depends on [the game](#playing-on-the-keyboard). While a pass is playing the letters play; when
  paused they're the usual shortcuts.
- **Loop.** With **Loop on**, the recording repeats. Each pass starts fresh, and the pass you just
  finished is kept in [Recent attempts](#reviewing-your-attempts).

## Recording your own combos

1. If you want the game's video as well as your inputs, check **Settings**: *Record video* is on,
   and *Capture display* is the screen the game is on. For the game's sound too, turn on
   [*Record game sound*](#game-sound).
2. Get into position in the game, then press **F8** (it works while the game has focus). The status
   bar shows **REC** and the time.
3. Perform the combo, then press **F8** again. If video was recorded, the status bar shows
   "Finishing video" for a moment.
4. Press **F12** (File > Save as...) and choose a name. This saves:
   - `name.json`: your inputs, plus any notes, key inputs and saved attempts;
   - `name.mp4`: the video, if it was recorded;
   - `name_overlay.mp4`: the video with your inputs drawn over it, if *Export overlay on save* is
     on.

Recording again replaces the current take. If you've added notes or key inputs that aren't saved,
the app asks first.

Recordings usually contain things you didn't mean: a stray button, a direction held a bit too
long. Rather than editing those out, mark what actually matters, as described in the next section.

### Game sound

With *Settings > Record game sound* on, the video has the game's sound too. It's off until you turn it on.

- **Only the game is recorded.** Not your microphone, voice chat, music or browser, even if they're
  playing at the time. (Voice chat inside the game itself is part of the game's sound: turn it off in the
  game if you don't want it in.)
- **The game** is the program in front on the *Capture display*, looking past Wombo Combo and apps that
  aren't games. The status bar says whose sound it's recording. If the game isn't on that screen yet, the
  sound starts once it is.
- **How loud** it is comes from the game's own volume settings and its level in Windows' volume mixer.
- Videos exported with the inputs drawn over them keep the sound. *Export input video* has none.
- If you share the video on Wombo Combo Hub, its sound goes with it.
- It needs Windows 10 version 2004 or later. If sound can't be recorded, the video is still made, and the
  status bar says why there's no sound.

### Tidying a recording

**Edit > Clean recording (presses only)** reduces every held button to the frame it was pressed. This
is occasionally useful, but it changes the recording, so it's at the bottom of the menu.

## Marking what matters: key inputs

A **key input** says what must be done, and in which frames. Once a recording has key inputs:
- only they are scored;
- everything else (stray presses, over-held directions) fades into the background;
- each key input shows as a hit or a miss.

### Marking one

1. Select the frames where the input may happen. Drag in the **Frames** lane (or the Key inputs
   lane), or click a frame and **Shift+click** another.
2. Press **K** (or right-click > Mark key input).
3. The editor opens with a guess taken from the recording. Check it, trim anything stray, and
   press **Save**.

To change a key input later, click its tag or its block in the Key inputs lane.

![The key input editor](images/key-input-editor.png)

The editor's top-right corner shows the requirement in numpad notation, which is described below.

### The three types

| Type | Colour | Passes when | Example |
|---|---|---|---|
| **Press in window** | Gold | The motion, direction and buttons are done on any frame in the window. At least one of the buttons must be newly pressed. | `236X` (quarter-circle forward + X), `6X`, `A+B` |
| **Hold** | Purple | The direction or buttons are held for at least *N* frames in a row, anywhere in the window. | `[2] 40f`: hold down for 40 frames to charge |
| **Exact span** | Cyan | Every frame in the window matches the recording exactly. | `EXACT 3f`: a 3-frame micro-walk |

- **Motion** is typed in numpad notation. Extra directions in between are allowed, as in most
  games, so a sloppy `2 1 2 3 6` still counts as `236`. Leave it empty for no motion.
- **Direction** is the direction held when the button is pressed. Click the lit key again for "any
  direction". For a **Hold**, directions work like charge: `2` accepts down-back, down and
  down-forward.
- **Buttons** are toggles. Click one to drop a stray button the recording picked up.
- **Hold for** is how many frames in a row a Hold needs. Switching to Hold fills this in with the
  direction the recording holds longest and how long it's held.

**Holds and charge.** Make the window cover every frame the charge is allowed in, from right after
the first attack until the special, and set *Hold for* to the charge time. A purple bar shows the
ideal charge, starting on the window's first frame. A small notch marks the last frame you can
start charging and still make it. After an attempt, the bright part of the result bar shows the
charge you actually held, so a late start shows up as a gap.

**Exact spans.** Only the frames in the window are checked. To enforce "walk for exactly 3
frames", include the neutral frame on each side of the walk in the selection.

### What counts as the same input

Games are lenient in their own ways: in Street Fighter, down-back + HK and down-forward + HK do the
same sweep as down + HK (unless that character has a move of their own there), buttons pressed a
frame apart count as pressed together, and a dragon punch done as 6-3-2-3 still comes out. Wombo
Combo reads your inputs, and marks key inputs, by the recording's game's **input rules**:

- A key input you mark is written the way the game reads it: a press a frame after another is part
  of the same press, the directions before it become the named motion they make (`6323` is `623`),
  and a neutral press is neutral (`5MP`), so forward + MP, often a different move, doesn't count.
- Grading accepts what the game would. When a rule decides a grade, the verdict says why ("1HK
  counted as 2HK"), and a miss says what was off ("MP and MK 4 frames apart; up to 2 count as
  together"). Rules marked *unverified* use a cautious value nobody has measured yet.
- Pick the recording's **character** in *Edit > Game and character...*. A character's own
  moves (a 3HK that isn't a sweep) are then exact. Without a character, only what's the same for
  every character is treated as the same.
- *Strict*, at the top of *Edit > Input rules...*, grades the recording literally instead: exact directions, every
  direction of a motion, buttons on the same frame. It's saved with the recording.

Games without rules of their own get the ones that hold for any game: neutral is neutral, presses a
couple of frames apart are together, and motions are recognised by name. Marvel Tokon: Fighting Souls and
2XKO use those for now too, with their characters to pick from: nobody has documented what else those games
let through, so down-back + H doesn't count as down + H there unless you add it. The same goes for Street
Fighter 6's Modern controls, where a direction with the Special button picks which special comes out.

#### Changing the rules

When the rules are wrong about something, or the game has none of its own yet, change them in
*Edit > Input rules...*. It lists every rule with where it came from (built in, your rules, this
recording); rules marked *unverified* are the likeliest to need it. You can:

- switch a rule off, or change its frames (how far apart buttons count as together, how early a
  press still counts, a motion's time limit, a charge's time);
- add a **move of its own**: a direction and button that isn't part of its group (a 3HK that isn't
  the sweep), or undo one (*Same as its group*);
- add a rule: a **direction group** (directions that do the same press with a button), a
  **motion** (steps in order, e.g. `41236`, or `6 21 3` for 6, then 2 or 1, then 3, with other ways of
  doing it) or a **charge motion** (hold, then release, with its frames).

*Changes go to* says where they're kept: **this recording** (saved with it), **all recordings of
the game**, or **all of the character's recordings**. The last two are your rules, saved at once in
the settings folder and used for every recording. *Undo all changes here* clears that scope.

For a game the app doesn't know, set its game to *None* in *Edit > Game and character...*,
then pick *New rule set...* under *Rules for*: it starts from the rules for any game, and you can add
its characters (*New character...*) and their moves. A recording made with your rule set carries a copy
of it, so whoever opens it grades it the same way.

One key input can also have its own leniency: in the key input editor, *Accepts* says what counts for
it, and *Change...* sets which directions its press takes, how far apart its buttons can be, how
early it can be done, its motion's time limit and its charge, or makes just that input strict.

### Numpad notation

```
7 8 9      up-back    up    up-forward
4 5 6      back     neutral   forward
1 2 3      down-back  down  down-forward
```

These assume your character is facing right: `236` is down, down-forward, forward (a
quarter-circle forward), and `[2]` means hold down.

### Playing from the right side

Recordings are always written as if facing right, so they read the usual way and work from either
side. If your character is on the right (facing left), set *Settings > Your side* to *Right*: the app
mirrors what you do as it comes in, so pushing toward the opponent still reads as 6, your attempts
are graded the right way round, and demos are mirrored back for the game. Recording from the right
side stores the combo facing right too. *Switch sides* can be given a key (see
[Keys and mouse reference](#keys-and-mouse-reference)), and the status bar says when you're on the
right.

A recording made from the right side before this, which reads backwards (`214` for a fireball), can
be turned round once with *Edit > Flip sides*; its key inputs and saved attempts flip with it. A
combo that crosses up keeps the side it started on.

## Game actions

The input list can show what inputs **do** in the game instead of which buttons were pressed. Use
**View > Show game actions** (and **Show controller buttons** to go back).

For Street Fighter 6 with **Classic** controls:

| Shown as | Is | Buttons (usual Xbox layout) |
|---|---|---|
| Fist, light blue / yellow / red | Light / Medium / Heavy Punch | X / Y / RB |
| Shoe, light blue / yellow / red | Light / Medium / Heavy Kick | A / B / RT |
| **DI** badge | Drive Impact | LB, or Heavy Punch + Heavy Kick |
| **DP** badge | Drive Parry | LT, or Medium Punch + Medium Kick |
| **DRC** badge | Drive Rush Cancel | A Drive Parry within 20 frames of a normal |
| **THROW** badge | Throw | Light Punch + Light Kick |

And with **Modern** controls:

| Shown as | Is | Buttons (usual Xbox layout) |
|---|---|---|
| **L** / **M** / **H** | Light / Medium / Heavy | X / A / B |
| **SP** | Special | Y |
| **AUTO** badge | Assist | RT |
| **DI** / **DP** badge | Drive Impact / Drive Parry | LB / RB |
| **THR** badge | Throw | LT, or Light + Medium |

Key input tags follow along too, e.g. `2MP` or `DI`. A Drive Parry is shown as a Drive Rush Cancel when it
comes straight after a normal attack (it cancels the normal) and as itself otherwise.
That's worked out from the recording, so treat it as a close guide rather than the game's own
verdict.

For Marvel Tokon: Fighting Souls, each button is shown by its name, in its own colour:

| Shown as | Is | Xbox button |
|---|---|---|
| **L** / **M** / **H** | Light / Medium / Heavy | X / Y / B |
| **U** | Unique | RB |
| **A** | Assemble | A |
| **QS** | Quick Skill | RT |
| **DASH** / **SWAP** badge | Dash / swap character | LB / LT |

Buttons pressed together are shown as themselves (`L` and `A`, say), since what they do there can depend
on what else is going on.

For 2XKO:

| Shown as | Is | Xbox button |
|---|---|---|
| **L** / **M** / **H** | Light / Medium / Heavy | X / Y / B |
| **S1** / **S2** | Special 1 / Special 2 | LT / RT |
| **T** | Tag | A |
| **DASH** badge | Dash | LB, or Light + Medium |
| **PARRY** badge | Parry | RB, or Light + Heavy |
| **THROW** badge | Throw | Medium + Heavy |
| **SUPER1** / **SUPER2** badge | A super | Special 1 / Special 2 + Light, Medium or Heavy |
| **ULT** badge | Ultimate | Special 1 + Special 2 |
| **BREAK** badge | Break | Tag + Special 1 or Special 2 |

2XKO's buttons only count as together when they go down within 2 frames of each other. Holding Light while
you press Medium is two attacks, not a dash. Dash and Parry buttons are optional in 2XKO, so yours may be
elsewhere: set the layout as below.

**Which button is which action** depends on the layout the recording was made with. By default
that's the game's usual Xbox layout (Classic, for SF6). If the recording used another layout, set it once in
**Edit > Game and character...**: pick the game, its **Controls** (Classic or Modern, for SF6), then the
action for each recorded button (unused buttons are greyed). Giving an action to a button takes it off
the one that had it. **Default layout** puts the usual one back. It's saved with the recording.

A button with no action in the layout is shown as the button itself, and written in brackets, like
`2(LB)`. An action the app hasn't heard of is shown by its name.

This is about the recording's layout. If *you* play on other buttons, set [My controls](#my-controls) once.

New recordings, and older ones that don't say, use *Settings > Game for new recordings*
(Street Fighter 6 unless you change it). The icons are drawn by Wombo Combo, not taken from the
game.

### My controls

If you've changed your buttons in a game, tell the app once in **Edit > My controls...** (it's in Settings
too). Pick the game, then **Press them in order**: it asks for each action and you press your button for it
on the controller. **No button for this** skips one you don't use. To change a single button, click it and
press the new one. If you play on the game's own Xbox layout, choose **Usual layout**. From then on:

- **New recordings** are labelled with your controls. So is a take you haven't saved yet when you set them.
- **Other people's recordings** are shown, scored and demoed on your buttons. The recording's Medium Punch
  is on your Medium Punch, whatever they pressed. The status bar says *On your controls*.
- If a recording uses an action you have no button for, or the other kind of controls (Modern when you play
  Classic), the app says so when it opens.

**Recordings you made before setting this** may have the usual layout on them, though you played on yours.
They'd be moved to the wrong buttons, so open each, choose **My controls** in *Edit > Game and character...*,
and save.

### Remapping buttons

**Edit > Remap buttons...** changes the buttons of one recording by hand, for a game the app doesn't know, say.
Pick the button you press for each recorded one. It's saved with the recording and used instead of My
controls. **Reset to recorded** shows the buttons as they were pressed, and **My controls** goes back to
following yours.

### Playing on the keyboard

**WASD** or the arrows move in every game. The buttons follow the recording's game:

| Game | Keys |
|---|---|
| Street Fighter 6, Classic | **U I O** punches, **J K L** kicks (its own PC keys); **M** Drive Parry, **,** Drive Impact |
| Street Fighter 6, Modern | **U I O** Light, Medium, Heavy; **J** Special, **K** Assist, **L** throw, **M** Drive Parry, **,** Drive Impact |
| Marvel Tokon: Fighting Souls | **U I O** Light, Medium, Heavy; **J** Unique, **K** Assemble, **L** Quick Skill, **M** dash, **,** swap |
| 2XKO | **J K L** Light, Medium, Heavy; **M** Special 1, **,** Special 2, **.** Tag (its own PC keys); **U** dash, **I** parry |

A recording with no game uses Street Fighter 6's Classic keys.

## Notes

Select some frames and press **N** (or right-click > Add note) to attach a note, for example
"hit-confirm here". A note shows as a small card under the list. A brace points at its frames,
and a pale bar sits over them.

- To edit or delete a note, click it.
- **Shift+F3** (View > Hide notes) hides the cards but keeps the bars over their frames, once you know them.
- Notes are included in videos exported from the input list, as they show in the app.

## Reviewing your attempts

![Right-click menu](images/right-click-menu.png)

**Recent attempts.** Every practice pass is kept as a run. That happens when playback loops or
reaches the end, or when you restart partway. Abandoned attempts count too, since they show where
things fall apart. The newest runs are shown as compact rows under your attempt. Each key input is
coloured by how that run did:

| Colour | Meaning |
|---|---|
| Green | Hit |
| Blue | Early: done before the window. Shows how many frames early, e.g. `-2`. |
| Orange | Late: done after the window. Shows how many frames late, e.g. `+3`. |
| Red | Missed |
| Grey | Not reached; that run stopped before this point |

For early and late inputs, a tick marks the frame where you actually did it. Reading down the rows
shows habits at a glance, like a link that's always a frame late. Early and late are looked for up
to 12 frames outside the window, and never inside a neighbouring key input's window. Without any
key inputs, each row shows per-frame matches instead.

*Settings > Recent attempts shown* sets how many rows appear. Recent runs are kept for the session
(up to 50 per recording) and cleared when you open another recording.

**Saving attempts.** Press **S** to keep the attempt on screen with the recording. If there's
nothing on screen, it keeps the latest run instead. Saved attempts get their own rows with gold
names, above the recent ones. They're stored in the recording's `.json`, and if the recording has
already been saved, the file is updated immediately.

**The attempts manager.** Press **A** (or Attempts > All attempts...) to see every saved and recent
attempt with its score and time. From here you can:
- **rename** a saved attempt by typing in its name;
- **Show / Hide** a saved attempt in the input list;
- **Save** a recent run;
- **Replay** any attempt next to the recording. This switches to Review; **F4** goes back to
  practice.
- **Delete** an attempt. This takes a second click to confirm.

![The attempts manager](images/attempts-manager.png)

Changing key inputs re-grades every run, so older attempts are always judged by the current
requirements.

## Demoing a combo in game

Wombo Combo can perform a recording in the game for you, so you can see and hear what the combo
should look like before you try it. It plugs in a **virtual Xbox controller** and plays the
recording on it at the recorded timing. Software can't press the buttons of your own controller,
so the game sees this as a second controller.

**One-time setup:**

1. Install the ViGEmBus driver, which makes the virtual controller possible. It's already there if
   you've used tools like DS4Windows.
2. Install the Python package in the same environment as the app:
   ```
   pip install vgamepad
   ```
   It offers to install the ViGEmBus driver if it's missing. If you already have the driver, you
   can dismiss that installer.

**Demoing:**

1. Get the game ready: for example, Training Mode with the dummy in place and your character on
   the same side as in the recording.
2. From the **Demo** menu, or with a key from inside the game, choose one of:
   - **Demo the recording** (**Shift+F6**) plays the take exactly as recorded, stray inputs and all.
   - **Demo the key inputs** (**Shift+F7**) plays the recording cleaned down to what's required
     (see below). This needs key inputs to be marked.
3. You have a 3-second countdown (*Settings > Demo countdown*) to switch to the game. The virtual
   controller then plays the combo.
4. **F7**, **Space** or **Stop the demo** stops it. **Home** / **F5** starts it again. The demo
   also stops by itself at the end.

While a demo plays, the Demo button is lit, and the **You** lane shows exactly what the virtual
controller is pressing. Nothing is scored.

**The cleaned-up version.** "Demo the key inputs" keeps only what the key inputs require:
- Every other frame is neutral.
- Each press comes on the frame the recording did it and is held for 3 frames.
- A motion is laid out just before its press, 2 frames per direction.
- A hold (like a charge) lasts as long as it did in the recording.
- An exact span is copied frame for frame.

This is the clearest way to see what the combo actually needs, and to check that your key inputs
describe it.

**Making the game use the virtual controller.** The game has to treat the virtual controller as
the one playing your character. How depends on the game and on Steam Input. Usually it works to
press a button on it once (for example, run a short demo from the character select screen), or to
use the game's own controller assignment. If nothing happens in game, this is the first thing to
check.

- Directions are sent on the D-pad, exactly as recorded. A combo recorded facing right will be
  mirrored if your character faces left.
- The virtual controller also shows up as a controller in *Settings > Controller*. Keep the app
  reading your real one.

## Saving, opening and files

| To | Do this |
|---|---|
| Open a recording | **Ctrl+O** / **F11** / File > Open recording, or drop its `.json` or `.mp4` on the window |
| Reopen a recent one | Pick it under Open in the File menu (the last five are listed) |
| Save changes | **Ctrl+S** (File > Save) writes notes, key inputs and attempts into the recording's `.json` |
| Save a new take | **F12** (File > Save as...), which also saves its video |

The status bar shows **Unsaved** when there are changes to save. Opening another recording,
clearing the recording or quitting asks first: **Yes** saves, **No** discards, **Cancel** stops.

Opening a recording always takes you straight to practice: the input list, Practice mode, first
frame. The window title shows the recording's name.

The samples are part of the app, so changes to one are saved as a recording of your own: **Ctrl+S**
asks where.

## Wombo Combo Hub

Wombo Combo Hub is the website where players share recordings. The app works with it directly, from
the **Hub** menu.

**Finding a recording.** *Hub > Browse the hub...* (**Ctrl+H**) lists what's there. Type to search
titles, characters, tags and notation, or pick a game and how to sort. **Practise** opens a recording
straight into practice; **Page** (or **Footage**, when there's video) shows it on the site, with its
ratings and comments. You can also paste a recording's link into the search box.

Recordings you open are kept on your computer (in `%APPDATA%\wombocombo\hub`), along with your
attempts, notes and changes. Opening one again brings all of that back, even with no connection.
*Hub > This recording's page* goes to its page, to rate it or say how it went.

**Sharing yours.** *Hub > Share this recording...* sends the open recording to the hub and opens the
upload page in your browser, with the title, game, character and controls filled in. Nothing is
published until you press **Upload** there. Only the recording goes, with its key inputs, notes and
rules: your attempts and your button map stay with you. If it has video, log in on that page and add
the `.mp4` saved next to it.

**Links from the site.** Turn on *Settings > Open hub links* once, and **Open in Wombo Combo** on a
recording's page opens it in the app. (This tells Windows, for your account only, that the app opens
`wombocombo://` links. Turning it off undoes that.)

**Which hub.** *Settings > Address* is the hub the app uses. It starts as `https://wombocombohub.com`;
change it if you use a hub of your own, such as `http://localhost:8000` for one on this computer.

## Videos and overlay mode

- **File > Export overlay video...** saves the recording's video with the inputs drawn over it.
  The recording must have video.
- **File > Export input video...** saves just the inputs as a video.
- Videos are drawn by the display that's showing, exactly as it looks in the app: the input list
  (with its key inputs and notes, without your attempt), the arrow lanes or the ring. Switch
  display (**F3**) before exporting to choose.
- *Settings > Overlay input delay* shifts the drawn inputs later by a few frames to line up with
  the game's own input lag in the video.

**Overlay mode (F2)** keeps Wombo Combo on top of the game, borderless and see-through, so you can
practise over the game itself. Only what's drawn covers the game: the window's background is
transparent, and the input list drops its lane names. Set how see-through the rest is with
*Overlay opacity*, at the foot of the View menu. *View > See-through overlay* turns the transparent background
off, for the whole window at that opacity instead. With the input list, the overlay shrinks to what
the list draws; with the arrow lanes or ring it keeps its full height.

## Displays

There are three ways to show the recording, and all of them do the same job, so pick whichever
reads best for you. Choose one at the top of the **View** menu, or press **F3** to cycle through them. Each
display shows the practice feedback: the getting-started card, the hint line, a verdict (HIT,
EARLY, LATE, MISS) as each key input is settled, and your score after each pass. Scroll speed
(*Settings > Scroll speed*, or **Ctrl+Wheel**) and the lead-in apply to all three.

- **Input list** (the default): inputs scroll right to left onto a line, with the frame meter,
  key inputs, notes, the up-next panel and your recent and saved attempts.
- **Arrow lanes**: like a dance game. Arrows fall down five lanes onto their outlines at the
  bottom: left, down-left/up-left, down/up, down-right/up-right, right. An up arrow falls down the
  down/up lane pointing up, and that lane's outline is a double-headed arrow that holds either.
  The outline lights up with the direction you're holding. Buttons fall down their own columns on
  the right.
- **Ring**: the stick as a spiral of upcoming directions around a circle, with the buttons falling
  down columns beside it.

**Held inputs.** In every display a held input is one icon with a tail behind it as long as it's
held, like a dance game's hold notes, rather than a stack of icons. Hold it until the tail has
passed.

## Settings

Settings are in groups: Practice, Feedback, Demo, Recording and video, Controller and game, and Wombo Combo Hub.

| Setting | What it does |
|---|---|
| Controller | Which controller to read (default: the first connected). |
| Record video | Capture the screen while recording inputs. |
| Record game sound | Put the game's sound, and nothing else's, in the video (off by default): see [Game sound](#game-sound). |
| Capture display | Which screen to capture. |
| Video size | Scale captured video down to 1080p or 720p, or keep the native size. |
| Encoder | Video encoder: Auto, CPU (x264) or NVIDIA (NVENC). |
| Overlay input delay | Frames to delay drawn inputs in overlay videos. |
| Export overlay on save | Also write `name_overlay.mp4` when saving a recording. |
| Scroll speed | How far ahead of the line inputs appear: 0.75 s (fast) to 3 s (slow), 1.5 s by default. |
| Your side | Left (facing right, the usual) or right (facing left): see [Playing from the right side](#playing-from-the-right-side). |
| Lead-in | The run-up before practice playback: off, 0.5 s, 1 s or 2 s. |
| Grade popups | HIT, EARLY -1, LATE +2 or MISS pops up as each key input is judged (on by default). |
| Score after each run | The banner with a run's score and what went wrong (on by default). |
| Hit sound | A soft tick for each key input you hit while practising (off by default). |
| Hints in the status bar | One line in the status bar on what to do next (on by default). |
| Recent attempts shown | How many recent runs appear as rows. |
| Game for new recordings | Which game's actions new recordings (and older ones that don't say) use. |
| Demo countdown | How long a demo waits before playing, to switch to the game: 1, 2, 3 or 5 s. |
| Address | The [hub](#wombo-combo-hub) to browse and share recordings on. |
| Open hub links | Whether *Open in Wombo Combo* links on the hub open this app (off by default). |

Settings are saved automatically. *Change keys...* at the foot of the dialog changes the keys (see
[Keys and mouse reference](#keys-and-mouse-reference)).

## Keys and mouse reference

These are the default keys. Every one can be changed: *Help > Change keys...* (also in Settings and
Help). Click a key, then press the new one, with Ctrl, Shift or Alt if you like. A key another action
had moves over, and the menus, Help and hints follow the keys you've set. *Reset all to defaults*
puts them back.

Each action can have a **hotkey**, which works even while the game has focus, and a **shortcut**,
which works in the app's window. Hotkeys need an F key, Ctrl or Alt, so they don't go off while you
type or play. Keys used to [play on the keyboard](#playing-on-the-keyboard) (W A S D, U I O, J K L, and M
in some games) still play while you practise on the keyboard; as shortcuts, they work when you aren't.

**In game.** These work even while the game window has focus:

| Key | Action |
|---|---|
| F1 | Help and keys |
| F2 | Overlay mode |
| F3 | Next display: input list, arrow lanes, ring |
| Shift+F3 | Show / hide notes |
| F4 | Practice / Review |
| F5 | Restart |
| F6 / F7 | Play / Pause (F7 also stops a demo) |
| Shift+F6 | Demo the recording in game |
| Shift+F7 | Demo just the key inputs in game |
| F8 | Start / stop recording |
| F11 | Open a recording |
| F12 | Save recording as |

**In the app window:**

| Key | Action |
|---|---|
| Space | Play / pause |
| Home | Restart (a fresh attempt while practising) |
| Ctrl+O / Ctrl+S | Open / save |
| Ctrl+H | Browse the hub |
| N | Add a note to the selection |
| K | Mark the selection as a key input |
| S | Save the attempt |
| A | Attempts manager |
| Esc | Clear the selection |

**Mouse, in the input list:**

| Action | Does |
|---|---|
| Wheel / drag sideways | Move through the recording, one frame per wheel notch |
| Ctrl+Wheel | Zoom |
| Click / Shift+click | Select a frame / extend the selection |
| Drag in Frames (or Key inputs) | Select a range of frames |
| Right-click | Menu for the selection |
| Click a note or key input tag | Edit it |

## Troubleshooting

- **Windows or your antivirus warns about the app.** See [Is it safe?](SAFETY.md).
- **"No controller" in the status bar.** Plug the controller in; the app checks every second. If
  you have several, pick one in *Settings > Controller*.
- **A controller's buttons come out wrong.** One listed as *(joystick: buttons may need remapping)*
  is one SDL doesn't know the layout of, so its buttons are guessed. Fix a recording with
  *Edit > Remap buttons*, or use the pad's XInput or PC mode if it has one (most fight sticks do).
- **The F-keys don't work in game.** If the game runs as administrator, run Wombo Combo as
  administrator too. Windows doesn't pass keys from an elevated window to non-elevated apps.
- **"late frames" while recording, or "Input at ... Hz" in the status bar.** The PC is too busy to sample
  every frame on time. Close heavy programs, or turn off *Record video* or lower *Video size*.
- **A demo hotkey seems to do nothing in game.** Listen for a low error beep: the reason is in the app's status bar (and its log). Usually vgamepad isn't installed yet, or no recording is open. When a demo starts, it ticks once a second through the countdown.
- **Video capture failed.** The recording continues with inputs only, and the message says why.
  Try *Settings > Encoder: CPU (x264)*.
- **"Couldn't reach the hub".** Check your internet connection, and that the address in *Settings >
  Wombo Combo Hub* opens in your browser. A hub on your own computer has to be started first.
- **"The video has no sound".** The message says why. If it couldn't see the game, check *Settings >
  Capture display* is the screen the game is on. If the game made no sound, check its volume settings.
- **"No inputs for that video".** A recording's `.mp4` can only be opened next to its `.json` with
  the same name. Keep the two files together.
- **Settings file.** Settings are kept in `%APPDATA%\wombocombo\wombocombo.ini`. Deleting it
  restores the defaults.
