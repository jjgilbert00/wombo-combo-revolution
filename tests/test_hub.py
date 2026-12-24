"""Finding, opening and sharing recordings on the hub, and being opened by its links."""
import json
import os
import tempfile
import time
import unittest
import urllib.request
from unittest import mock

import app_links
import track_file
from fake_hub import FakeHub, item, recording
from helpers import track
from hub import _WebOnly, Hub, HubError, app_link, normalized_address


class HubCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.fake = FakeHub()
        self.fake.__enter__()
        self.addCleanup(self.fake.__exit__)
        self.hub = Hub(self.fake.address, os.path.join(folder.name, "hub"))
        self.slug = self.fake.items[0]["slug"]

    def refused(self, call, *args):
        with self.assertRaises(HubError) as caught:
            call(*args)
        return str(caught.exception)


class Finding(HubCase):
    def test_search(self):
        answer = self.hub.search("tatsu ryu", game="sf6", page=1)
        self.assertEqual([r["title"] for r in answer["recordings"]], ["st.MP, cr.MP, MK Tatsumaki"])
        self.assertEqual((answer["count"], answer["games"], answer["sorts"][0]),
                         (1, [("sf6", "Street Fighter 6")], ("top", "Top rated")))
        self.assertIn("q=tatsu+ryu", self.fake.asked[0])
        self.assertIn("game=sf6", self.fake.asked[0])

    def test_strange_answers_are_refused_or_cleaned(self):
        for body in ("<html>", "[]", "{}", '{"recordings": 5}', "[" * 100000):
            self.fake.answers["/api/recordings/"] = (200, body)
            with self.subTest(body=body[:20]):
                self.assertIn("isn't a Wombo Combo Hub", self.refused(self.hub.search))
        odd = [5, None, {}, {"slug": "../../x"}, {"slug": "CON:"}, {"slug": 5}, {"slug": "a" * 141},
               {"slug": "fine", "title": ["x"], "rating": "lots", "downloads": -1, "ratings": True, "seconds": 1e400}]
        self.fake.answers["/api/recordings/"] = (200, {"recordings": odd, "count": "x", "games": [5, {"slug": 1}],
                                                       "sorts": [1]})
        answer = self.hub.search()
        self.assertEqual([r["slug"] for r in answer["recordings"]], ["fine"])
        self.assertEqual((answer["recordings"][0]["title"], answer["recordings"][0]["rating"],
                          answer["recordings"][0]["seconds"]), ("", 0, 0))
        self.assertEqual((answer["count"], answer["pages"], answer["games"], answer["sorts"]), (0, 1, [], []))

    def test_says_whats_wrong(self):
        self.fake.answers["/api/recordings/"] = (429, {"error": "Slow down."})
        self.assertEqual(self.refused(self.hub.search), "Slow down.")
        self.assertIn("taken down", self.refused(self.hub.recording, "gone"))
        self.fake.answers["/api/recordings/"] = (500, "<h1>Oops</h1>")
        self.assertIn("error 500", self.refused(self.hub.search))
        nobody = Hub("http://127.0.0.1:9", self.hub.folder)
        with mock.patch("hub.TIMEOUT", 0.5):
            self.assertIn("Couldn't reach the hub at http://127.0.0.1:9", self.refused(nobody.search))

    def test_answers_that_are_too_big_or_redirect_to_a_file(self):
        with mock.patch("hub.MAX_ANSWER", 100):
            self.assertIn("too big", self.refused(self.hub.search))
        self.fake.answers["/api/recordings/"] = (302, "", {"Location": "file:///C:/Windows/win.ini"})
        self.refused(self.hub.search)
        self.fake.answers["/api/recordings/"] = (302, "", {"Location": "ftp://127.0.0.1/x"})
        self.refused(self.hub.search)

    def test_a_hub_on_this_computer_answers_at_once(self):
        """"localhost" is IPv6 first on Windows, which takes 2 seconds to give up."""
        local = Hub(self.fake.address.replace("127.0.0.1", "localhost"), self.hub.folder)
        started = time.time()
        self.assertEqual(local.search()["count"], 2)
        self.assertLess(time.time() - started, 1)
        self.assertEqual(self.fake.hosts[-1], local.address.split("//")[1])

    def test_addresses(self):
        for typed, used in (("localhost:8000/", "http://localhost:8000"), ("hub.example.com", "https://hub.example.com"),
                            (" http://hub.example.com/r/x/ ", "http://hub.example.com"), ("192.168.1.5:8000", "http://192.168.1.5:8000"),
                            ("HTTPS://Hub.Example.com", "https://hub.example.com"), ("mypc", "http://mypc"),
                            ("http://[::1]:8000", "http://[::1]:8000")):
            self.assertEqual(normalized_address(typed), used)
        for typed in ("", "ftp://x.com", "file:///c:/x", "http://", "http://a b", "http://x:port", "http://[oops"):
            with self.subTest(typed=typed), self.assertRaises(HubError):
                normalized_address(typed)


class Opening(HubCase):
    def test_a_recording_is_kept_with_the_players_attempts(self):
        path = self.hub.fetch(self.slug)
        self.assertEqual(os.path.basename(path), "SF6 Ryu - st.MP, cr.MP, MK Tatsumaki.json")
        self.assertEqual(len(track_file.load(path)["inputs"]), 35)
        track_file.update(path, saved_attempts=[{"name": "Mine", "attempt": track((35, 5)), "created": 1}])
        asked = len(self.fake.asked)
        self.assertEqual(self.hub.fetch(self.slug), path)
        self.assertEqual(len(self.fake.asked), asked)  # Nothing downloaded again, so nothing overwritten.
        self.assertEqual(track_file.load(path)["saved_attempts"][0]["name"], "Mine")
        self.assertEqual(self.hub.slug_of(path), self.slug)
        self.assertEqual((self.hub.slug_of(__file__), self.hub.slug_of(None)), ("", ""))

    def test_someone_elses_attempts_arent_the_players(self):
        self.fake.answers[f"/r/{self.slug}/download/"] = (200, recording(
            attempt=track((35, 5)), saved_attempts=[{"name": "Theirs", "attempt": track((35, 5)), "created": 1}],
            button_map={"X": "Y", "Y": "X"}))
        self.assertFalse({"attempt", "saved_attempts", "button_map"} & set(track_file.load(self.hub.fetch(self.slug))))

    def test_the_hub_says_which_game_when_the_file_doesnt(self):
        for code, in_file, kept in (("gbvsr", None, "gbvsr"), ("sf6", "tekken-8", "tekken-8"), ("../x", None, None),
                                    (None, None, None)):
            self.fake.items[:] = [item(f"odd-{code}".replace("../", ""), "Odd", game_code=code)]
            slug = self.fake.items[0]["slug"].lower()
            self.fake.items[0].update(slug=slug, download=f"/r/{slug}/download/")
            self.fake.answers[f"/r/{slug}/download/"] = (200, recording(game=in_file))
            with self.subTest(code=code, in_file=in_file):
                path = self.hub.fetch(slug)
                self.assertEqual(track_file.load(path).get("game"), kept)
                os.remove(path)

    def test_file_names_from_a_stranger_stay_in_the_folder(self):
        for name in ("..\\..\\evil.json", "/etc/x", "C:\\x.json", "a" * 400, "", "...", "con?*<>|.json", "NUL.st.MP.json",
                     "a\nb"):
            self.fake.items[:] = [item("odd", "Odd", filename=name)]
            with self.subTest(name=name[:20]):
                path = self.hub.fetch("odd")
                self.assertEqual(os.path.dirname(path), os.path.join(self.hub.folder, "odd"))
                self.assertTrue(os.path.exists(path))
                os.remove(path)

    def test_a_download_from_the_hubs_cloud_storage(self):
        # Signed links are for the storage's own name, so that's what it has to be asked for by.
        with FakeHub() as storage:
            storage.answers["/bucket/x.json"] = (200, recording())
            self.fake.answers[f"/r/{self.slug}/download/"] = (302, "", {"Location": f"{storage.address}/bucket/x.json"})
            hub = Hub(self.fake.address.replace("127.0.0.1", "localhost"), self.hub.folder)
            self.assertEqual(len(track_file.load(hub.fetch(self.slug))["inputs"]), 35)
            self.assertEqual(storage.hosts, [storage.address.split("//")[1]])

    def test_never_goes_from_a_private_connection_to_an_open_one(self):
        asked = urllib.request.Request("https://hub.example.com/r/x/download/", headers={"Host": "hub.example.com"})
        follow = lambda address: _WebOnly().redirect_request(asked, None, 302, "Found", {}, address)
        self.assertEqual(follow("https://storage.example.com/x").full_url, "https://storage.example.com/x")
        self.assertIn("safe", self.refused(follow, "http://storage.example.com/x"))
        self.assertIn("safe", self.refused(follow, "file:///c:/x"))

    def test_a_file_that_isnt_a_recording(self):
        for body in ("<html>", "{}", json.dumps({"inputs": [{"direction": 50}]}), '{"version": 99, "inputs": [1]}'):
            self.fake.answers[f"/r/{self.slug}/download/"] = (200, body)
            self.assertIn("Couldn't open st.MP", self.refused(self.hub.fetch, self.slug))
        self.assertIsNone(self.hub.local_copy(self.slug))

    def test_links(self):
        self.assertEqual(self.hub.slug_in("cr.MP tatsu"), "")
        for link in (f"{self.fake.address}/r/{self.slug}/", f" {self.fake.address}/r/{self.slug}/?x=1#rating",
                     f"wombocombo://open/{self.slug}"):
            self.assertEqual(self.hub.slug_in(link), self.slug)
        self.assertIn("another site", self.refused(self.hub.slug_in, f"https://example.com/r/{self.slug}/"))
        self.assertIn("isn't to a recording", self.refused(self.hub.slug_in, f"{self.fake.address}/tags/"))
        for link in ("wombocombo://open/../x", "wombocombo://delete/x", "wombocombo://open/", "wombocombo://open/x y",
                     "wombocombo://open/x\" --evil"):
            self.assertEqual(app_link(link), "")


class Sharing(HubCase):
    def test_sends_the_recording_without_the_players_own_parts(self):
        data = track_file.parse(recording(attempt=track((35, 5)), button_map={"X": "Y", "Y": "X"},
                                          saved_attempts=[{"name": "Mine", "attempt": track((35, 5)), "created": 1}]))
        address = self.hub.share(data, "SF6 Ryu - Mine")
        self.assertEqual(address, f"{self.fake.address}/recordings/upload/?draft=abc_123-x")
        headers, sent = self.fake.drafts[0]
        self.assertEqual((headers["Content-Type"], headers["User-Agent"], sent["title"]),
                         ("application/json", "WomboCombo", "SF6 Ryu - Mine"))
        self.assertEqual(set(sent["recording"]), {"version", "fps", "inputs", "key_inputs", "game", "character"})

    def test_the_browser_is_only_sent_to_the_hub(self):
        for path in ("https://evil.example/", "//evil.example/", "javascript:alert(1)", None, "/\\evil.example", "/x y"):
            self.fake.answers["/api/drafts/"] = (201, {"upload": path})
            with self.subTest(path=path):
                self.refused(self.hub.share, {"inputs": track((5, 5))})

    def test_says_when_uploads_are_off(self):
        self.fake.answers["/api/drafts/"] = (403, {"error": "The hub isn't taking uploads at the moment."})
        self.assertEqual(self.refused(self.hub.share, {"inputs": track((5, 5))}),
                         "The hub isn't taking uploads at the moment.")


class OpenedFromOutside(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder, self.name = folder.name, f"Local\\WomboComboTest{os.getpid()}{id(self)}"

    def test_a_second_copy_hands_over_to_the_first(self):
        first = app_links.Running(self.folder, self.name)
        self.assertFalse(first.hand_over(["wombocombo://open/x"]))  # Nothing is running: open it here.
        second = app_links.Running(self.folder, self.name)
        self.assertFalse(second.hand_over([]))  # Started on its own: a second window, as asked.
        with mock.patch("app_links.ctypes"):
            self.assertTrue(second.hand_over(["wombocombo://open/x"]))
            self.assertEqual((first.asked(), first.asked()), ("wombocombo://open/x", None))
            self.assertTrue(second.hand_over(["Combo.json"]))
            self.assertEqual(first.asked(), os.path.abspath("Combo.json"))

    def test_only_links_and_recordings(self):
        self.assertIsNone(app_links.to_open(["--flag", "wombocombo://format/c", "x.exe"]))
        self.assertEqual(app_links.to_open(["--flag", "a.MP4"]), "a.MP4")

    def test_windows_is_told_and_untold(self):
        keys = {}
        fake = mock.MagicMock(HKEY_CURRENT_USER="HKCU", REG_SZ=1)
        fake.CreateKey.side_effect = lambda root, path: mock.MagicMock(
            __enter__=lambda s: keys.setdefault(path, {}), __exit__=lambda *a: False)
        fake.SetValueEx.side_effect = lambda key, name, _, kind, value: key.__setitem__(name, value)
        fake.QueryValue.side_effect = lambda root, path: keys[path][""] if path in keys else (_ for _ in ()).throw(OSError())
        fake.DeleteKey.side_effect = lambda root, path: keys.pop(path, None)
        with mock.patch("app_links.winreg", fake):
            app_links.register()
            self.assertIn("URL Protocol", keys[app_links.KEY])
            command = keys[rf"{app_links.KEY}\shell\open\command"][""]
            self.assertTrue(command.endswith('main.py" "%1"'), command)
            writes = fake.SetValueEx.call_count
            app_links.register()  # Already so: nothing is written.
            self.assertEqual(fake.SetValueEx.call_count, writes)
            app_links.unregister()
        self.assertEqual(keys, {})


if __name__ == "__main__":
    unittest.main()
