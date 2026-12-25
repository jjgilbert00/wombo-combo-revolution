"""A recording's game, and which recorded button is which of its actions."""
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.widget import Widget

import theme
from games import GAMES, default_layout, scheme_actions, scheme_of
from layouts.ui_kit import (
    DIM_TEXT_COLOR, FONT_SIZE, PANEL_COLOR, TEXT_COLOR, Dialog, button, dropdown, paint_background
)


NO_ACTION = "None"
NO_CHARACTER = "Not set (only rules true for everyone)"


class GameActionsPopup(Dialog):
    """Picks the recording's game, its control scheme there (SF6's Classic or Modern) and which
    recorded button is which of its actions, so the input list can show actions (a medium punch, a
    Drive Impact) instead of buttons, and its character, for the game's input rules (a character's own
    moves). Changes apply at once through on_change(game, layout) and on_character(character). mine is
    the player's own controls ({game: layout}): what a game or a scheme starts with, if they're set."""

    ROW_HEIGHT = dp(34)

    def __init__(self, game, layout, used, on_change, characters=None, character=None, on_character=None, mine=None,
                 **kwargs):
        from images import get_standard_button_icon
        super().__init__(size_hint=(None, None), size=(dp(520), dp(198) + self.ROW_HEIGHT * 11),
                         background="", background_color=(0, 0, 0, 0.5), **kwargs)
        self.game_names = {key: profile["name"] for key, profile in GAMES.items()}
        self.game, self.layout = game, dict(layout)
        self.scheme = scheme_of(game, layout) if game else None
        self.on_change = on_change
        self.mine = mine or {}
        self.spinners = {}
        self._updating = False
        panel = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(6))
        paint_background(panel, PANEL_COLOR)
        panel.add_widget(Label(text="Game and character", font_size=theme.TITLE, bold=True, color=TEXT_COLOR,
                               size_hint_y=None, height=dp(24), halign="left", text_size=(dp(488), None)))
        panel.add_widget(Label(text="Which action each recorded button is, in the layout it was recorded with. "
                                    "View > Show game actions switches the list to them.", font_size=theme.CAPTION,
                               color=DIM_TEXT_COLOR, size_hint_y=None, height=dp(32), halign="left", valign="middle",
                               text_size=(dp(488), dp(32))))
        self.characters, self.character, self.on_character = characters or {}, character, on_character
        self.game_spinner = dropdown([NO_ACTION] + list(self.game_names.values()),
                                     self.game_names.get(game, NO_ACTION), self._choose_game)
        self.scheme_spinner = dropdown([NO_ACTION], NO_ACTION, self._choose_scheme)
        self.character_spinner = dropdown([NO_CHARACTER], NO_CHARACTER, self._choose_character)
        for name, spinner in (("Game", self.game_spinner), ("Controls", self.scheme_spinner),
                              ("Character", self.character_spinner)):
            row = BoxLayout(size_hint_y=None, height=self.ROW_HEIGHT, spacing=dp(10))
            row.add_widget(Label(text=name, font_size=FONT_SIZE, color=TEXT_COLOR, halign="left", valign="middle",
                                 size_hint_x=None, width=dp(120), text_size=(dp(120), self.ROW_HEIGHT)))
            spinner.size_hint_y = 1
            row.add_widget(spinner)
            panel.add_widget(row)
        for recorded in ("X", "Y", "A", "B", "LB", "RB", "LT", "RT"):
            row = BoxLayout(size_hint_y=None, height=self.ROW_HEIGHT, spacing=dp(10))
            row.add_widget(Image(source=get_standard_button_icon("XGamepad", "Alt", recorded), size_hint_x=None,
                                 width=dp(26)))
            count = used.get(recorded, 0)
            row.add_widget(Label(text=f"Recorded {recorded}", font_size=FONT_SIZE,
                                 color=TEXT_COLOR if count else DIM_TEXT_COLOR, halign="left", valign="middle",
                                 size_hint_x=None, width=dp(120), text_size=(dp(120), self.ROW_HEIGHT)))
            row.add_widget(Label(text=f"pressed {count}x" if count else "not used", font_size=theme.CAPTION,
                                 color=DIM_TEXT_COLOR, halign="left", valign="middle", size_hint_x=None, width=dp(80),
                                 text_size=(dp(80), self.ROW_HEIGHT)))
            spinner = dropdown([NO_ACTION], NO_ACTION, lambda action, recorded=recorded: self._choose(recorded, action))
            spinner.size_hint_y = 1
            self.spinners[recorded] = spinner
            row.add_widget(spinner)
            panel.add_widget(row)
        actions_row = BoxLayout(size_hint_y=None, height=dp(32), spacing=dp(8))
        actions_row.add_widget(button("Default layout", self._reset))
        self.mine_button = button("My controls", self._use_mine, tooltip="For a recording you made on your own buttons")
        actions_row.add_widget(self.mine_button)
        actions_row.add_widget(Widget())
        actions_row.add_widget(button("Done", self.dismiss, "primary"))
        panel.add_widget(actions_row)
        self.add_widget(panel)
        self._refresh()

    def _refresh(self):
        self._updating = True
        actions = scheme_actions(self.game, self.scheme) if self.game else []
        # An action from elsewhere (the other scheme, or a newer version of the game) can be kept too.
        choices = [NO_ACTION] + actions + sorted(set(self.layout.values()) - set(actions))
        schemes = GAMES[self.game]["schemes"] if self.game else {}
        self.scheme_spinner.values = [scheme["name"] for scheme in schemes.values()] or [NO_ACTION]
        self.scheme_spinner.text = schemes[self.scheme]["name"] if self.game else NO_ACTION
        self.scheme_spinner.disabled = len(schemes) < 2
        for recorded, spinner in self.spinners.items():
            spinner.values = choices
            spinner.text = self.layout.get(recorded, NO_ACTION)
            spinner.disabled = not self.game
        names = self.characters.get(self.game, {})
        self.character_spinner.values = [NO_CHARACTER] + sorted(names.values())
        self.character_spinner.text = names.get(self.character, NO_CHARACTER)
        self.character_spinner.disabled = not names
        self.mine_button.disabled = not self.mine.get(self.game)
        self._updating = False

    def _choose_game(self, name):
        if self._updating:
            return
        game = next((key for key, value in self.game_names.items() if value == name), None)
        if game != self.game:
            self.game = game
            self.character = None  # Characters belong to a game.
            self.scheme = None
            self._start()

    def _choose_scheme(self, name):
        if self._updating:
            return
        scheme = next(key for key, value in GAMES[self.game]["schemes"].items() if value["name"] == name)
        if scheme != self.scheme:
            self.scheme = scheme
            self._start()

    def _choose(self, recorded, action):
        if self._updating:
            return
        self.layout.pop(recorded, None)
        if action != NO_ACTION:
            # An action belongs to one button; the button that had it is left without one.
            for holder in [b for b, a in self.layout.items() if a == action]:
                del self.layout[holder]
            self.layout[recorded] = action
        self._changed()

    def _choose_character(self, name):
        if self._updating:
            return
        names = self.characters.get(self.game, {})
        self.character = next((key for key, value in names.items() if value == name), None)
        if self.on_character:
            self.on_character(self.character)

    def _start(self):
        """The layout for a game or scheme just picked: the player's own, if they play it."""
        mine = self.mine.get(self.game)
        if mine and self.scheme in (None, scheme_of(self.game, mine)):
            self._use_mine()
        else:
            self._reset()

    def _use_mine(self):
        self.layout = dict(self.mine[self.game])
        self.scheme = scheme_of(self.game, self.layout)
        self._changed()

    def _reset(self):
        """The usual layout for the control scheme picked (or the game's first)."""
        self.layout = default_layout(self.game, self.scheme) if self.game else {}
        self.scheme = scheme_of(self.game, self.layout) if self.game else None
        self._changed()

    def _changed(self):
        self._refresh()
        self.on_change(self.game, dict(self.layout))
