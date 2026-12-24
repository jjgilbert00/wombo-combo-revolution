# Building a release

The download is a standalone Windows build made with [PyInstaller](https://pyinstaller.org): a folder
containing `WomboCombo.exe` and everything it needs. Users don't need Python.

**Releases are built by GitHub**, from the source here, so anyone can check what a download was made from
([Is it safe?](SAFETY.md)):

1. Set the version in `version.py`, and merge that.
2. Tag it: `git tag v0.2.0`, `git push origin v0.2.0`.
3. `.github/workflows/release.yml` tests, builds and scans it, then drafts a release with the zip, its
   checksum and a signed statement of where it came from. Try the zip, then publish the draft.

The same workflow builds every pull request, without the release: the zip is on the run's page for two
weeks.

To build one here to try, use an environment of its own, so it's made from just the packages listed:

```
py -3.10 -m venv .venv-release
.venv-release\Scripts\python -m pip install --require-hashes --only-binary :all: -r requirements-release.txt
.venv-release\Scripts\python build.py
.venv-release\Scripts\python tools/scan_release.py
```

The packages and their fingerprints are in `requirements-release.txt`, made from `requirements-release.in`
(which says how).

This makes:

- `dist/WomboCombo/`: the app. Run `WomboCombo.exe` from it to try the build.
- `dist/WomboCombo-windows.zip`: the same folder zipped. This is what users download.
- `dist/SHA256SUMS.txt`: the zip's checksum.

`WomboCombo.spec` says what goes in:
- Kivy's window, text and image providers, and its SDL2/GLEW/ANGLE DLLs;
- the ffmpeg executable from imageio-ffmpeg (for video);
- the app's `images/`, `samples/` and `docs/`.

`build.py` runs it, then adds a `README.txt` and a `User guide` folder next to the exe, and zips
the folder.

Notes:
- It's a one-folder build rather than a single exe. It starts faster, since nothing is
  unpacked on each launch, and antivirus is less suspicious of it. UPX compression is off for
  the same reason.
- The demo feature's `vgamepad` isn't bundled, since it needs the ViGEmBus driver installed on
  the user's PC anyway. Without it the app runs normally, and Demo explains what to install.
- The exe isn't code-signed, so Windows SmartScreen warns about an unknown publisher on first run.
  Signing it needs a code-signing certificate in someone's name.
- Keep what the app does easy to trust: no system-wide keyboard hook (`keys.HotkeyListener`), no
  administrator rights, nothing downloaded and run, nothing hidden or packed. If an antivirus gets it
  wrong, report the false alarm to its maker rather than working around it.
- Windows limits paths to 260 characters, and the build has some deep ones (Kivy's files). Unzipped
  somewhere with a very long path, it fails to start with "The filename or extension is too
  long" in its log. Anywhere ordinary, such as Downloads or the desktop, is fine.
- Logs from the built app go to `%USERPROFILE%\.kivy\logs`, and settings to
  `%APPDATA%\wombocombo\wombocombo.ini`.
