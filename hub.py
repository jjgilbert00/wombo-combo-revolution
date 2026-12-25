"""Wombo Combo Hub, where recordings are shared: finding them, opening them and sending one to share.

The hub's side is its combos/api.py. Everything it answers is checked before it's used, as recordings
there come from anyone. Nothing about the player is sent: sharing opens the hub's own upload page in
the browser with the recording filled in, and that's where they log in (or not) and publish it.

These calls wait for the network: main.py makes them on a thread of their own.
"""
import ipaddress
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

import track_file

TIMEOUT = 10  # Seconds without an answer.
MAX_ANSWER = 4 * 1024 * 1024  # Bytes. The hub keeps recordings to 2 MB.
SLUG = re.compile(r"[a-z0-9_-]{1,140}", re.ASCII)
# What a recording is shared with: the rest (attempts, the player's button map) is the player's own.
SHARED_PARTS = ("inputs", "notes", "key_inputs", "game", "action_layout", "character", "input_rules", "recorded_side")


class HubError(ValueError):
    """Something that went wrong, as a sentence for the player."""


def normalized_address(text):
    """A hub's address as typed ("hub.example.com/") as it's used: "https://hub.example.com". Raises
    HubError if it isn't one."""
    text = text.strip()
    if "://" not in text:
        text = f"{'http' if _is_local(text) else 'https'}://{text}"
    try:
        parts = urllib.parse.urlsplit(text)
        port = f":{parts.port}" if parts.port else ""
    except ValueError:
        parts = None
    if not parts or parts.scheme not in ("http", "https") or not re.fullmatch(r"[\w.-]+|[\da-f:]+", parts.hostname or ""):
        raise HubError("That isn't a web address: it looks like https://hub.example.com")
    host = f"[{parts.hostname}]" if ":" in parts.hostname else parts.hostname
    return f"{parts.scheme}://{host}{port}"


def _is_local(address):
    """Whether an address without its http:// is this computer or one on the player's own network,
    which won't have a certificate for https."""
    host = address.split("/")[0].rsplit(":", 1)[0].strip("[]").lower()
    try:
        return ipaddress.ip_address(host).is_private
    except ValueError:
        return "." not in host


class _WebOnly(urllib.request.HTTPRedirectHandler):
    """Redirects only to other web pages (a hub can send a download from its cloud storage), and never
    from a private connection (https) to an open one."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        allowed = ("https://",) if req.full_url.lower().startswith("https://") else ("http://", "https://")
        if not newurl.lower().startswith(allowed):
            raise HubError("The hub sent an address that isn't safe to open")
        following = super().redirect_request(req, fp, code, msg, headers, newurl)
        if following and following.host != req.host:
            following.remove_header("Host")  # It's the hub's name, and signed links are for the storage's.
        return following


def _text(value, limit=200):
    return " ".join(value.split())[:limit] if isinstance(value, str) else ""


def _number(value, kind=int):
    return kind(value) if type(value) in (int, float) and 0 <= value < 10 ** 9 else 0


def _is_code(value):
    return isinstance(value, str) and bool(SLUG.fullmatch(value))


def _recording(item):
    """A recording in an answer as the app uses it, or None if it can't be."""
    if not isinstance(item, dict) or not isinstance(item.get("slug"), str) or not SLUG.fullmatch(item["slug"]):
        return None
    return {**{name: _text(item.get(name)) for name in ("title", "game", "character", "kind", "difficulty", "version",
                                                        "author", "filename")},
            "slug": item["slug"], "game_code": item["game_code"] if _is_code(item.get("game_code")) else "",
            "notation": _text(item.get("notation"), 300), "rating": _number(item.get("rating"), float),
            "seconds": _number(item.get("seconds"), float), "has_footage": item.get("has_footage") is True,
            **{name: _number(item.get(name)) for name in ("ratings", "downloads")}}


class Hub:
    """The hub at an address. Recordings opened from it are kept in folder, each in a folder named
    after its page, so the player's attempts at them are kept too."""

    def __init__(self, address, folder):
        self.address = normalized_address(address)
        # Windows looks for "localhost" at its IPv6 address first, and waits 2 seconds there for a hub
        # that's only at the usual one: go straight to that, still asking for the hub by its name.
        parts = urllib.parse.urlsplit(self.address)
        self._name = parts.netloc
        self._reached_at = (self.address.replace("//localhost", "//127.0.0.1", 1)
                            if parts.scheme == "http" and parts.hostname == "localhost" else self.address)
        self.folder = folder
        self._opener = urllib.request.build_opener(_WebOnly)

    # ---- Asking --------------------------------------------------------------------------------

    def _ask(self, path, body=None):
        """The bytes the hub answers with. body (bytes, JSON) makes it a POST."""
        headers = {"User-Agent": "WomboCombo", "Accept": "application/json", "Host": self._name}
        if body is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(self._reached_at + path, data=body, headers=headers)
        try:
            with self._opener.open(request, timeout=TIMEOUT) as response:
                answer = response.read(MAX_ANSWER + 1)
        except urllib.error.HTTPError as e:
            raise HubError(self._refusal(e)) from e
        except HubError:
            raise
        except (OSError, ValueError, urllib.error.URLError) as e:  # No route, refused, timed out, bad certificate...
            raise HubError(f"Couldn't reach the hub at {self.address}. Check your internet connection, and "
                           "the hub's address in Settings") from e
        except Exception as e:  # http.client has errors of its own for a garbled answer.
            raise HubError(f"{self.address} didn't answer like a hub ({type(e).__name__})") from e
        if len(answer) > MAX_ANSWER:
            raise HubError("The hub's answer is too big")
        return answer

    @staticmethod
    def _refusal(error):
        try:
            said = _text(json.loads(error.read(10000)).get("error"))
        except Exception:
            said = ""
        if said:
            return said
        return {404: "The hub doesn't have that. It may have been taken down, or the hub is too old for the app",
                429: "The hub is busy with your last requests. Try again in a minute"
                }.get(error.code, f"The hub couldn't do that (error {error.code})")

    def _ask_json(self, path, body=None):
        raw = self._ask(path, body)
        try:
            answer = json.loads(raw)
        except (ValueError, RecursionError) as e:
            raise HubError(f"{self.address} isn't a Wombo Combo Hub, or is too old for the app") from e
        if not isinstance(answer, dict):
            raise HubError(f"{self.address} isn't a Wombo Combo Hub")
        return answer

    # ---- Finding -------------------------------------------------------------------------------

    def search(self, words="", game="", sort="", page=1):
        """A page of recordings: {"recordings", "count", "page", "pages", "games" and "sorts" (each
        [(key, name)])}."""
        query = {name: value for name, value in (("q", words), ("game", game), ("sort", sort), ("page", page)) if value}
        answer = self._ask_json("/api/recordings/?" + urllib.parse.urlencode(query))
        if not isinstance(answer.get("recordings"), list):
            raise HubError(f"{self.address} isn't a Wombo Combo Hub, or is too old for the app")
        games = answer.get("games") if isinstance(answer.get("games"), list) else []
        sorts = answer.get("sorts") if isinstance(answer.get("sorts"), dict) else {}
        return {"recordings": [r for r in map(_recording, answer["recordings"]) if r],
                "count": _number(answer.get("count")), "page": _number(answer.get("page")) or 1,
                "pages": _number(answer.get("pages")) or 1,
                "games": [(_text(g["slug"]), _text(g.get("name"))) for g in games
                          if isinstance(g, dict) and _text(g.get("slug")) and _text(g.get("name"))],
                "sorts": [(_text(key), _text(name)) for key, name in sorts.items() if _text(name)]}

    def recording(self, slug):
        found = _recording(self._ask_json(f"/api/recordings/{slug}/"))
        if not found:
            raise HubError("The hub's answer about that recording made no sense")
        return found

    def slug_in(self, text):
        """The recording a pasted link is to: "" if the text isn't a link. Raises HubError for a link
        that isn't to a recording on this hub."""
        text = text.strip()
        slug = app_link(text)
        if slug or "://" not in text:
            return slug
        page = re.fullmatch(rf"/r/({SLUG.pattern})(/.*)?", urllib.parse.urlsplit(text).path)
        if not page:
            raise HubError("That link isn't to a recording")
        if urllib.parse.urlsplit(normalized_address(text)).netloc != urllib.parse.urlsplit(self.address).netloc:
            raise HubError(f"That link is to another site. The hub in Settings is {self.address}")
        return page[1]

    # ---- Opening -------------------------------------------------------------------------------

    def local_copy(self, slug):
        """The file of a recording opened from the hub before, or None."""
        folder = os.path.join(self.folder, slug)
        try:
            return next((os.path.join(folder, name) for name in sorted(os.listdir(folder)) if name.endswith(".json")), None)
        except OSError:
            return None

    def slug_of(self, path):
        """Which of the hub's recordings a file is, or "" if it isn't one."""
        folder = os.path.dirname(os.path.abspath(path)) if path else ""
        return os.path.basename(folder) if folder and os.path.dirname(folder) == os.path.abspath(self.folder) else ""

    def fetch(self, slug):
        """The file of one of the hub's recordings, downloaded unless it's here already."""
        kept = self.local_copy(slug)
        if kept:
            return kept
        found = self.recording(slug)
        try:
            data = track_file.parse(self._ask(f"/r/{slug}/download/"))
        except track_file.TrackFileError as e:
            raise HubError(f"Couldn't open {found['title'] or slug}: {e}") from e
        for part in ("attempt", "saved_attempts", "button_map"):
            data.pop(part, None)  # Whoever shared it, not the player.
        if not data.get("game") and found["game_code"]:
            # Old recordings don't say, and would be taken for the player's usual game: the hub knows.
            data["game"] = found["game_code"]
        path = os.path.join(self.folder, slug, _file_name(found) + ".json")
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            track_file.save(path, data)
        except OSError as e:
            raise HubError(f"Couldn't keep the recording on this computer: {e}") from e
        return path

    # ---- Pages and sharing ---------------------------------------------------------------------

    def page(self, slug=""):
        return f"{self.address}/r/{slug}/" if slug else f"{self.address}/"

    def share(self, data, title=""):
        """Sends a recording (its file's parts, see track_file.py) to be shared. Returns the address of
        the hub's upload page with it filled in, for the browser: nothing is published until that's sent."""
        recording = json.loads(track_file.text({part: data[part] for part in SHARED_PARTS if data.get(part)}))
        answer = self._ask_json("/api/drafts/", json.dumps({"recording": recording, "title": title}).encode())
        path = answer.get("upload")
        if not isinstance(path, str) or not re.fullmatch(r"/[\w-][\w/?=&%.-]*", path):
            raise HubError("The hub didn't say where to finish sharing it")
        return self.address + path


def app_link(text):
    """The recording a link from the hub's pages is to (wombocombo://open/<slug>), or ""."""
    link = re.fullmatch(rf"wombocombo://open/({SLUG.pattern})/?", text.strip())
    return link[1] if link else ""


def _file_name(recording):
    """A name Windows allows, with room left in the path for the folders above it."""
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", track_file.base_name(recording["filename"]))[:80].strip(" .")
    if re.match(r"(con|prn|aux|nul|com\d|lpt\d)\s*(\.|$)", name, re.IGNORECASE):
        name = f"_{name}"  # Windows keeps these names for devices, whatever comes after the dot.
    return name or recording["slug"][:80]
