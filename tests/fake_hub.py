"""A stand-in for Wombo Combo Hub on this computer, for tests: what combos/api.py there answers.

with FakeHub() as fake: Hub(fake.address, folder)... fake.answers[path] = (status, body) overrides an
answer; fake.asked and fake.drafts say what it was sent."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import track_file
from helpers import key_input, track


def item(slug, title, **extra):
    return {"slug": slug, "title": title, "game": "SF6", "game_code": "sf6", "character": "Ryu", "kind": "Combo", "difficulty": "Easy",
            "notation": "5MP > 2MP xx 214MK", "version": "Works on Season 3", "author": "someone", "rating": 4.5,
            "ratings": 12, "downloads": 340, "seconds": 1.5, "has_footage": False, "filename": f"SF6 Ryu - {title}.json",
            "page": f"/r/{slug}/", "download": f"/r/{slug}/download/", **extra}


def recording(**extra):
    return track_file.text({"inputs": track((10, 5), (5, 2, "Y"), (20, 5)), "game": "sf6", "character": "ryu",
                            "key_inputs": [key_input(9, 12, buttons=["Y"], direction=2)], **extra})


class FakeHub:
    def __init__(self, items=None):
        self.items = items if items is not None else [
            item("sf6-ryu-stmp-crmp-tatsu", "st.MP, cr.MP, MK Tatsumaki"),
            item("sf6-guile-flash-kick", "Flash Kick punish", character="Guile", has_footage=True)]
        self.answers, self.asked, self.hosts, self.drafts = {}, [], [], []
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def answer(self, status, body, **headers):
                body = body if isinstance(body, bytes) else (body if isinstance(body, str) else json.dumps(body)).encode()
                self.send_response(status)
                for name, value in headers.items():
                    self.send_header(name, value)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                url = urlsplit(self.path)
                fake.asked.append(self.path)
                fake.hosts.append(self.headers["Host"])
                if url.path in fake.answers:
                    status, body, *headers = fake.answers[url.path]
                    return self.answer(status, body, **(headers[0] if headers else {}))
                if url.path == "/api/recordings/":
                    return self.answer(200, fake.found({k: v[0] for k, v in parse_qs(url.query).items()}))
                for one in fake.items:
                    if url.path == f"/api/recordings/{one['slug']}/":
                        return self.answer(200, one)
                    if url.path == one["download"]:
                        return self.answer(200, recording())
                self.answer(404, b"<h1>Not found</h1>")

            def do_POST(self):
                sent = self.rfile.read(int(self.headers["Content-Length"]))
                if self.path in fake.answers:
                    return self.answer(*fake.answers[self.path])
                fake.drafts.append((dict(self.headers), json.loads(sent)))
                self.answer(201, {"upload": "/recordings/upload/?draft=abc_123-x"})

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.address = f"http://127.0.0.1:{self.server.server_port}"

    def found(self, query):
        words = query.get("q", "").lower().split()
        found = [i for i in self.items if all(w in json.dumps(i).lower() for w in words)]
        page, size = int(query.get("page", 1)), 20
        return {"recordings": found[(page - 1) * size:page * size], "count": len(found), "page": page,
                "pages": max(1, -(-len(found) // size)), "sort": "top", "sorts": {"top": "Top rated", "new": "Newest"},
                "games": [{"slug": "sf6", "name": "Street Fighter 6"}], "uploads_open": True}

    def __enter__(self):
        threading.Thread(target=self.server.serve_forever, args=(0.05,), daemon=True).start()
        return self

    def __exit__(self, *args):
        self.server.shutdown()
        self.server.server_close()
