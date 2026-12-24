"""Browse the hub: search its recordings and open one to practise."""
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

import theme
from layouts.ui_kit import (
    DIM_TEXT_COLOR, FONT_SIZE, PANEL_COLOR, TEXT_COLOR, Dialog, button, dropdown, paint_background, text_field
)

ALL_GAMES = "All games"


def details(recording):
    """The line under a recording's name: what it is and how people like it."""
    parts = [f"{recording['game']} {recording['character']}".strip(), recording["kind"], recording["difficulty"],
             f"{recording['seconds']:.1f} s" if recording["seconds"] else "",
             f"rated {recording['rating']:.1f} by {recording['ratings']}" if recording["ratings"] else "",
             f"by {recording['author']}" if recording["author"] else "", recording["version"]]
    return "  \u00b7  ".join(part for part in parts if part)


class HubPopup(Dialog):
    """The hub's recordings, searched as you type, a page at a time.

    search(filters, done, failed) asks the hub: done(answer) and failed(message) are called when it
    answers (see hub.Hub.search). open_recording(slug, done, failed) opens one; done() closes the
    dialog. show_page(slug) shows one in the browser. link_slug(text) is the recording a pasted link
    is to ("" for ordinary words; raises ValueError with why not)."""

    ROW_HEIGHT = dp(70)
    WAIT = 0.35  # Seconds after the last letter typed before searching.

    def __init__(self, address, search, open_recording, show_page, link_slug, change_address, **kwargs):
        super().__init__(size_hint=(None, 0.88), width=dp(880), background="", background_color=(0, 0, 0, 0.5), **kwargs)
        self.search, self.open_recording, self.show_page = search, open_recording, show_page
        self.link_slug, self.change_address = link_slug, change_address
        self.page = self.pages = 1
        self.recordings = []
        self._games, self._sorts = {ALL_GAMES: ""}, {}
        self._asked = 0  # Numbers each search, so an answer to an older one is ignored.
        self._filling = False
        panel = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(10))
        paint_background(panel, PANEL_COLOR)
        header = BoxLayout(size_hint_y=None, height=dp(24))
        header.add_widget(self._text("Wombo Combo Hub", TEXT_COLOR, theme.TITLE, bold=True))
        address_label = self._text(address, DIM_TEXT_COLOR, theme.CAPTION)
        address_label.halign = "right"
        header.add_widget(address_label)
        panel.add_widget(header)

        filters = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(8))
        self.words = text_field(hint="Search combos, characters, notation, or paste a recording's link")
        self._typed = Clock.create_trigger(lambda dt: self.refresh(), self.WAIT)
        self.words.bind(text=lambda *_: self._typed(), on_text_validate=lambda *_: self.refresh())
        self.game_picker = dropdown([ALL_GAMES], ALL_GAMES, lambda _: self._filling or self.refresh())
        self.sort_picker = dropdown([], "", lambda _: self._filling or self.refresh())
        for picker, width in ((self.game_picker, dp(210)), (self.sort_picker, dp(150))):
            picker.size_hint, picker.width = (None, 1), width
        for widget in (self.words, self.game_picker, self.sort_picker):
            filters.add_widget(widget)
        panel.add_widget(filters)

        self.rows = GridLayout(cols=1, size_hint_y=None, spacing=dp(4))
        self.rows.bind(minimum_height=self.rows.setter("height"))
        self.scroll = ScrollView(do_scroll_x=False, bar_width=dp(6))
        self.scroll.add_widget(self.rows)
        panel.add_widget(self.scroll)

        footer = BoxLayout(size_hint_y=None, height=dp(32), spacing=dp(8))
        self.message = self._text("", DIM_TEXT_COLOR, FONT_SIZE)
        footer.add_widget(self.message)
        self.back = button("\u2039 Back", lambda: self._turn(-1))
        self.forward = button("Next \u203a", lambda: self._turn(1))
        footer.add_widget(self.back)
        footer.add_widget(self.forward)
        footer.add_widget(button("Close", self.dismiss))
        panel.add_widget(footer)
        self.add_widget(panel)
        self.refresh()

    def on_open(self):
        self.words.focus = True

    def on_dismiss(self):
        self._typed.cancel()
        self._asked += 1  # Whatever is still being asked for, no one is waiting for it.

    @staticmethod
    def _text(text, color, size, **kwargs):
        label = Label(text=text, font_size=size, color=color, halign="left", valign="middle", shorten=True,
                      shorten_from="right", **kwargs)
        label.bind(size=lambda l, size: setattr(l, "text_size", size))
        return label

    # ---- Searching -----------------------------------------------------------------------------

    def _turn(self, by):
        self.refresh(page=self.page + by)

    def refresh(self, page=1):
        """Asks the hub for what the filters say. What's listed stays until it answers."""
        self._typed.cancel()
        try:
            linked = self.link_slug(self.words.text)
        except ValueError as e:
            self._say(str(e), theme.WARNING)
            return
        if linked:
            self._open(linked)
            return
        self._asked += 1
        number = self._asked
        self._say("Searching..." if self.recordings else "Asking the hub...")
        self.back.disabled = self.forward.disabled = True
        filters = {"words": self.words.text.strip(), "game": self._games.get(self.game_picker.text, ""),
                   "sort": self._sorts.get(self.sort_picker.text, ""), "page": page}
        self.search(filters, lambda answer: number == self._asked and self._show(answer),
                    lambda message: number == self._asked and self._failed(message))

    def _show(self, answer):
        self.recordings, self.page, self.pages = answer["recordings"], answer["page"], answer["pages"]
        self._filling = True
        self._games = {ALL_GAMES: "", **{name: slug for slug, name in answer["games"]}}
        self.game_picker.values = list(self._games)
        self._sorts = {name: key for key, name in answer["sorts"]}
        self.sort_picker.values = list(self._sorts)
        if not self.sort_picker.text and answer["sorts"]:
            self.sort_picker.text = answer["sorts"][0][1]
        self._filling = False
        self.rows.clear_widgets()
        for recording in self.recordings:
            self.rows.add_widget(self._row(recording))
        self.scroll.scroll_y = 1
        self.back.disabled, self.forward.disabled = self.page <= 1, self.page >= self.pages
        count = answer["count"]
        if not count:
            self._say("Nothing matches. Try fewer words, or all games" if self.words.text or
                      self.game_picker.text != ALL_GAMES else "Nothing has been shared here yet")
        else:
            self._say(f"{count} recording{'s' * (count != 1)}" + (f", page {self.page} of {self.pages}" if self.pages > 1 else ""))

    def _failed(self, message):
        """The hub couldn't be asked: says so in the list too, with what to do about it."""
        self.recordings = []
        self.rows.clear_widgets()
        self.rows.add_widget(Widget(size_hint_y=None, height=dp(60)))
        label = Label(text=message, font_size=theme.LARGE, color=TEXT_COLOR, size_hint_y=None, height=dp(60), halign="center",
                      valign="middle", text_size=(dp(640), None))
        self.rows.add_widget(label)
        choices = BoxLayout(size_hint=(1, None), height=dp(34), spacing=dp(8))
        choices.add_widget(Widget())
        choices.add_widget(button("Try again", self.refresh, "primary"))
        choices.add_widget(button("Change the address...", lambda: (self.dismiss(), self.change_address())))
        choices.add_widget(Widget())
        self.rows.add_widget(choices)
        self._say("")

    def _say(self, text, color=DIM_TEXT_COLOR):
        self.message.text, self.message.color = text, color

    # ---- A recording ---------------------------------------------------------------------------

    def _row(self, recording):
        row = BoxLayout(size_hint_y=None, height=self.ROW_HEIGHT, padding=(dp(12), dp(8)), spacing=dp(8))
        paint_background(row, (*theme.SURFACE_RAISED, 1))
        words = BoxLayout(orientation="vertical")
        words.add_widget(self._text(recording["title"] or recording["slug"], TEXT_COLOR, FONT_SIZE, bold=True))
        words.add_widget(self._text(recording["notation"], (*theme.ACCENT, 1), FONT_SIZE))
        words.add_widget(self._text(details(recording), DIM_TEXT_COLOR, theme.CAPTION))
        row.add_widget(words)
        slug = recording["slug"]
        for widget in (button("Footage" if recording["has_footage"] else "Page", lambda: self.show_page(slug),
                              tooltip="See it on the hub: footage, notes, ratings and comments"),
                       button("Practise", lambda: self._open(slug), "primary")):
            holder = BoxLayout(size_hint_x=None, width=widget.width, padding=(0, dp(11)))
            widget.bind(width=holder.setter("width"))
            holder.add_widget(widget)
            row.add_widget(holder)
        return row

    def _open(self, slug):
        self._asked += 1  # A search still going mustn't replace what's said here.
        number = self._asked
        self._say("Opening...")
        self.open_recording(slug, lambda: number == self._asked and self.dismiss(),
                            lambda message: number == self._asked and self._say(message, theme.WARNING))
