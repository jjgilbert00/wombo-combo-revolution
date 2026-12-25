"""The player's own controls: their button for each of a game's actions, picked by pressing it."""
from kivy.metrics import dp
from kivy.resources import resource_find
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.widget import Widget

import theme
from games import GAMES, action_name, default_layout, draw_action_icon, scheme_actions, scheme_of
from layouts.drawing import texture_of
from layouts.ui_kit import (
    DIM_TEXT_COLOR, FONT_SIZE, PANEL_COLOR, TEXT_COLOR, Dialog, button, dropdown, paint_background
)

NO_BUTTON = "-"


class MyControlsPopup(Dialog):
    """Sets the player's layout for each game. "Press them in order" asks for one action after another;
    clicking an action's button asks for just that one. controls is {game: {button: action}}; changes
    apply at once through on_change(game, layout), {} for a game they've taken away. listen(heard)
    calls heard(button) for each press on the controller, until listen(None)."""

    ROW_HEIGHT = dp(34)
    WIDTH = dp(590)

    def __init__(self, game, controls, on_change, listen, **kwargs):
        rows = max(len(scheme_actions(key, scheme)) for key, profile in GAMES.items() for scheme in profile["schemes"])
        super().__init__(size_hint=(None, None), size=(self.WIDTH, dp(250) + self.ROW_HEIGHT * (rows + 2)),
                         background="", background_color=(0, 0, 0, 0.5), **kwargs)
        self.controls = {key: dict(layout) for key, layout in controls.items()}
        self.on_change = on_change
        self.waiting = []  # The actions still to be given a button; the first is being asked for.
        self._start = {}  # What a game that isn't set up yet starts from.
        self.cells = {}
        self._updating = False
        self._font = resource_find("data/fonts/Roboto-Bold.ttf")
        inner = self.WIDTH - dp(32)
        panel = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(6))
        paint_background(panel, PANEL_COLOR)
        panel.add_widget(Label(text="My controls", font_size=theme.TITLE, bold=True, color=TEXT_COLOR, size_hint_y=None,
                               height=dp(24), halign="left", text_size=(inner, None)))
        panel.add_widget(Label(text="Your own button for each action. New recordings are labelled with them, and "
                                    "other people's are shown, scored and demoed on your buttons.",
                               font_size=theme.CAPTION, color=DIM_TEXT_COLOR, size_hint_y=None, height=dp(34),
                               halign="left", valign="middle", text_size=(inner, dp(34))))
        self.game_names = {key: profile["name"] for key, profile in GAMES.items()}
        self.game_spinner = dropdown(list(self.game_names.values()), self.game_names[game], self._choose_game)
        self.scheme_spinner = dropdown([], "", self._choose_scheme)
        for name, spinner in (("Game", self.game_spinner), ("Controls", self.scheme_spinner)):
            spinner.size_hint_y = 1
            panel.add_widget(self._row(self._text(name, dp(150)), spinner))
        self.rows = BoxLayout(orientation="vertical", spacing=dp(6))
        panel.add_widget(self.rows)
        self.message = Label(markup=True, font_size=FONT_SIZE, color=TEXT_COLOR, size_hint_y=None, height=dp(40),
                             halign="left", valign="middle", text_size=(inner, dp(40)))
        panel.add_widget(self.message)
        actions = BoxLayout(size_hint_y=None, height=dp(32), spacing=dp(8))
        self.order_button = button("Press them in order", self._ask_all)
        self.skip_button = button("No button for this", lambda: self._assign(None))
        self.usual_button = button("Usual layout", self._usual, tooltip="You play on the game's own Xbox layout")
        self.forget_button = button("Not set", self._forget, tooltip="Recordings show the buttons they were made with")
        for widget in (self.order_button, self.skip_button, self.usual_button, self.forget_button):
            actions.add_widget(widget)
        actions.add_widget(button("Done", self.dismiss, "primary"))
        panel.add_widget(actions)
        self.add_widget(panel)
        self._show_game(game)
        listen(self.heard)
        self.bind(on_dismiss=lambda *_: listen(None))

    # ---- Showing -----------------------------------------------------------------------------

    def _text(self, text, width):
        return Label(text=text, font_size=FONT_SIZE, color=TEXT_COLOR, halign="left", valign="middle", size_hint_x=None,
                     width=width, text_size=(width, self.ROW_HEIGHT))

    def _row(self, *widgets):
        row = BoxLayout(size_hint_y=None, height=self.ROW_HEIGHT, spacing=dp(10))
        for widget in widgets:
            row.add_widget(widget)
        return row

    def _show_game(self, game):
        self.game = game
        self._show_scheme(scheme_of(game, self.controls.get(game)))

    def _show_scheme(self, scheme):
        self.scheme = scheme
        self.waiting = []
        schemes = GAMES[self.game]["schemes"]
        self._updating = True
        self.scheme_spinner.values = [value["name"] for value in schemes.values()]
        self.scheme_spinner.text = schemes[scheme]["name"]
        self.scheme_spinner.disabled = len(schemes) < 2
        self._updating = False
        self.rows.clear_widgets()
        self.cells = {}
        for action in scheme_actions(self.game, scheme):
            icon = Image(texture=texture_of(draw_action_icon(self.game, action, 52, self._font)), size_hint_x=None,
                         width=dp(30))
            cell = button(NO_BUTTON, lambda action=action: self._ask([action]), size_hint_x=None, width=dp(110))
            cell.size_hint_y = 1
            self.cells[action] = cell
            self.rows.add_widget(self._row(icon, self._text(action_name(self.game, action), dp(110)), cell))
        self.rows.add_widget(Widget())
        self._refresh()

    def _refresh(self, note=""):
        layout = self.controls.get(self.game, {})
        by_action = {action: name for name, action in layout.items()}
        asked = self.waiting[0] if self.waiting else None
        for action, cell in self.cells.items():
            cell.text = "Press it..." if action == asked else by_action.get(action, NO_BUTTON)
        self.skip_button.disabled = not asked
        self.forget_button.disabled = not layout
        if asked:
            text = f"Press your button for [b]{action_name(self.game, asked)}[/b] on the controller."
        elif layout:
            text = "" if note else "Click a button to change it."
        else:
            text = "Not set: recordings show the buttons they were made with."
        self.message.text = f"{note} {text}".strip()

    # ---- Choosing ----------------------------------------------------------------------------

    def _choose_game(self, name):
        game = next(key for key, value in self.game_names.items() if value == name)
        if game != self.game:
            self._show_game(game)

    def _choose_scheme(self, name):
        if self._updating:
            return
        scheme = next(key for key, value in GAMES[self.game]["schemes"].items() if value["name"] == name)
        if scheme != self.scheme:
            # The other scheme's buttons mean nothing in this one: it starts from its usual layout.
            self._show_scheme(scheme)
            self._usual()

    def _ask(self, actions, start=None):
        """start: what the first answer is added to if the game isn't set up (default: the usual layout,
        since someone changing one button has the rest there)."""
        self.waiting = list(actions)
        self._start = default_layout(self.game, self.scheme) if start is None else start
        self._refresh()

    def _ask_all(self):
        self._ask(scheme_actions(self.game, self.scheme), start={})

    def heard(self, name):
        """A button was pressed on the controller."""
        if self.waiting:
            self._assign(name)

    def _assign(self, name):
        """Gives the action being asked for a button (None: it has none), and asks for the next."""
        action = self.waiting.pop(0)
        layout = self.controls.get(self.game) or self._start
        layout = {key: value for key, value in layout.items() if value != action}
        note = ""
        if name:
            if name in layout:
                note = f"{name} was {action_name(self.game, layout[name])}."
            layout[name] = action
        self._set(layout, note)

    def _usual(self):
        self.waiting = []
        self._set(default_layout(self.game, self.scheme))

    def _forget(self):
        self.waiting = []
        self._set({})

    def _set(self, layout, note=""):
        self.controls[self.game] = layout
        self._refresh(note)
        self.on_change(self.game, dict(layout))
