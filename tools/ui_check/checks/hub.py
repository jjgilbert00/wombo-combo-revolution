"""The hub, with a stand-in for it on this computer: browsing, searching, opening, links and sharing."""
import os
import sys
import time

import app_links
import file_dialogs
from pads import popup

sys.path.append(os.path.join(os.getcwd(), "tests"))
from fake_hub import FakeHub, item, recording  # noqa: E402


def until(true, seconds=6):
    """Yields until true() is, for as long as an answer from the hub could take."""
    end = time.time() + seconds
    while not true() and time.time() < end:
        yield 0.05


def steps(h):
    import main
    from kivy.uix.textinput import TextInput
    app, c = h.app, h.app.playalong_controller
    opened = []
    main.webbrowser.open = opened.append  # Nothing opens in the real browser.
    app.settings.set("export_overlay_on_save", 0)
    app.settings.set("capture_video", 0)
    fake = FakeHub()
    fake.items += [item(f"combo-{n}", f"Combo number {n}", notation="2LP > 2LP > 5MP xx 236HP", ratings=0,
                        downloads=n) for n in range(24)]
    with fake:
        app.settings.set("hub", fake.address)
        app.clear_track(); yield 0.3
        h.shot("start"); yield 0.1
        h.find("Browse the hub").dispatch("on_release"); yield 0.1
        p = popup(h, "HubPopup")
        h.check("the start card opens the hub", p is not None)
        yield from until(lambda: p.recordings)
        h.check("it lists a page of recordings", len(p.recordings) == 20 and "26 recordings, page 1 of 2" == p.message.text,
                p.message.text)
        h.check("with its games and sorting to pick from", p.game_picker.values == ["All games", "Street Fighter 6"]
                and p.sort_picker.text == "Top rated", (p.game_picker.values, p.sort_picker.text))
        yield 0.2
        h.shot("browse"); yield 0.1
        p.forward.dispatch("on_release")
        yield from until(lambda: p.page == 2)
        h.check("Next goes to the next page", p.page == 2 and len(p.recordings) == 6 and p.forward.disabled)
        asked = len(fake.asked)
        h.check("typing goes in the search box", p.words.focus)
        for letter in "guile":
            h.text(letter); yield 0.03
        yield from until(lambda: len(p.recordings) == 1)
        h.check("searching as you type asks once", [r["character"] for r in p.recordings] == ["Guile"]
                and len(fake.asked) == asked + 1, fake.asked[asked:])
        p.words.text = "nothing like this"
        yield from until(lambda: not p.recordings)
        h.check("says when nothing matches", "Nothing matches" in p.message.text, p.message.text)
        p.words.text = "https://example.com/r/x/"; yield 0.6
        h.check("a link to another site is refused, with why", "another site" in p.message.text, p.message.text)
        p.words.text = "tatsumaki"
        yield from until(lambda: len(p.recordings) == 1)
        next(w for w in p.walk() if getattr(w, "text", "") == "Practise").dispatch("on_release")
        yield from until(lambda: app.track_path)
        yield 0.3
        h.check("Practise opens it, ready to go", c.track_length() == 35 and c.get_input_rules()[0] == "ryu"
                and popup(h, "HubPopup") is None and "Tatsumaki" in app.track_path, app.track_path)
        c.set_note(None, 1, 2, "mine"); app.unsaved_edits = True
        app.save(); yield from until(lambda: not app.jobs.busy())
        app.clear_track(); yield 0.2
        app.open_given(f"wombocombo://open/{fake.items[0]['slug']}")
        yield from until(lambda: app.track_path); yield 0.2
        h.check("a link opens the copy kept here, with the player's changes", [n["text"] for n in c.get_notes()] == ["mine"],
                c.get_notes())
        app.open_hub_page()
        h.check("its page opens in the browser", opened[-1:] == [f"{fake.address}/r/{fake.items[0]['slug']}/"], opened)
        app.share_recording()
        yield from until(lambda: len(opened) > 1)
        h.check("sharing sends it and opens the upload page", len(fake.drafts) == 1
                and opened[-1] == f"{fake.address}/recordings/upload/?draft=abc_123-x"
                and fake.drafts[0][1]["title"] == "SF6 Ryu - st.MP, cr.MP, MK Tatsumaki", opened)
        fake.answers["/api/drafts/"] = (403, {"error": "The hub isn't taking uploads at the moment."})
        app.share_recording()
        yield from until(lambda: app.message and "taking uploads" in app.message[0]); yield 0.2
        h.check("says why when it can't be shared", "taking uploads" in app.status_bar.status.text)
        app.open_given("wombocombo://open/gone")
        yield from until(lambda: "taken down" in app.message[0])
        h.check("and when a link's recording is gone, keeping the one that's open", "taken down" in app.message[0]
                and c.track_length() == 35)
        # A game the app has no profile for: no other game's names or rules, and it's still said on saving.
        fake.items.append(item("gbvsr-katalina-oki", "Meaty oki", game="GBVSR", game_code="gbvsr", character="Katalina"))
        fake.answers["/r/gbvsr-katalina-oki/download/"] = (200, recording(game=None, character=None))
        app.clear_track(); app.open_from_hub("gbvsr-katalina-oki")
        yield from until(lambda: app.track_path); yield 0.2
        h.check("another game's recording isn't taken for the usual game", c.get_game()[0] is None
                and app._track_data()["game"] == "gbvsr", (c.get_game(), app._track_data()["game"]))
        app.start_recording(); yield 0.1
        app.stop_recording(); yield 0.1
        h.check("a new take is the usual game's again", app._track_data()["game"] == "sf6")
        app.unsaved_take = app.unsaved_edits = False
        # A link clicked while something is open that a new recording mustn't replace unasked.
        app.running = app_links.Running(app.hub_folder, "Local\\WomboComboUiCheck")
        link = f"wombocombo://open/{fake.items[0]['slug']}"
        app.open_from_hub(fake.items[1]["slug"]); yield from until(lambda: "Flash" in (app.track_path or "")); yield 0.2
        app.set_selection(2, 4); app.mark_key_input(); yield 0.2
        with open(app.running.note, "w") as note:
            note.write(link)
        app.check_asked(0); yield 0.5
        h.check("a link waits while a dialog is open", popup(h, "KeyInputPopup") and "Flash" in app.track_path)
        popup(h, "KeyInputPopup").dismiss(); yield 0.4
        app.check_asked(0)
        yield from until(lambda: "Tatsumaki" in app.track_path); yield 0.2
        h.check("and opens once it's closed", "Tatsumaki" in app.track_path, app.track_path)
        asked_about, ask_save = [], file_dialogs.ask_save
        file_dialogs.ask_save = lambda title, text: asked_about.append(text)  # Cancel.
        app.start_recording(); yield 0.4
        app.open_given(link); yield from until(lambda: asked_about); yield 0.2
        h.check("a link during a take asks before replacing it", asked_about and app.track_path is None
                and c.track_length() > 0, (asked_about, app.track_path))
        file_dialogs.ask_save = ask_save
        app.unsaved_take = app.unsaved_edits = False
    # The hub isn't there any more.
    import hub
    hub.TIMEOUT = 1
    app.browse_hub()
    p = popup(h, "HubPopup")
    yield from until(lambda: h.find("Try again"), 10); yield 0.3
    h.check("with no hub to be reached, says so and what to do", h.find("Try again") is not None)
    h.shot("unreachable"); yield 0.1
    h.find("Change the address...").dispatch("on_release"); yield 0.5
    s = popup(h, "SettingsPopup")
    h.check("Change the address opens Settings", s is not None)
    h.shot("settings"); yield 0.1
    field = next(w for w in s.walk() if isinstance(w, TextInput))
    field.text = "hub.example.com/"; field.dispatch("on_text_validate"); yield 0.1
    h.check("an address is tidied and kept", (field.text, app.settings.hub) == ("https://hub.example.com",) * 2, field.text)
    field.text = "ftp://nope"; s.dismiss(); yield 0.4
    h.check("one that can't be is refused", app.settings.hub == "https://hub.example.com" and "web address" in app.message[0])
    for name in ("File", "Edit", "Attempts", "View", "Hub", "Help"):
        h.find(name).dispatch("on_release"); yield 0.3
        h.shot(f"menu_{name}"); yield 0.1
        app.menu_bar.menus[name].dismiss(); yield 0.2
