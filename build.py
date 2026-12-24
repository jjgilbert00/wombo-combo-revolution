"""Builds the standalone Windows release: dist/WomboCombo/ and dist/WomboCombo-windows.zip.

    python build.py

Needs the packages in requirements-release.txt. The zip is what users download: they unzip it anywhere
and run WomboCombo.exe, with no Python install. Releases are built on GitHub
(.github/workflows/release.yml), not here: see docs/BUILDING.md.
"""
import hashlib
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(HERE, "dist")
APP = os.path.join(DIST, "WomboCombo")

README = """Wombo Combo
===========

Run WomboCombo.exe. The first time, it opens a short warm-up: press Space (or Start on your
controller) and press each input as it reaches the white line. No controller? WASD moves,
U I O punch, J K L kick.

Is it safe? User guide\\SAFETY.md says what it does on your computer, and how to check your
download is the real one.

The full user guide is User guide\\USER_GUIDE.md (F1 in the app opens it too).
Unzip it somewhere with a short path (Downloads or the desktop are fine): Windows can't start it
from very deeply nested folders. Settings are kept in %APPDATA%\\wombocombo. Logs, if something goes wrong, are in
%USERPROFILE%\\.kivy\\logs.
"""


def main():
    # Kivy's packaging opens a window for a moment. ANGLE draws it with DirectX, which works without a
    # graphics card too: the build server hasn't one, and an error box there waits for ever.
    subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "WomboCombo.spec"], cwd=HERE,
                   check=True, env={**os.environ, "KIVY_GL_BACKEND": "angle_sdl2"})
    # Next to the exe, where people look: how to start, and the guide.
    with open(os.path.join(APP, "README.txt"), "w") as fout:
        fout.write(README)
    shutil.copytree(os.path.join(HERE, "docs"), os.path.join(APP, "User guide"), dirs_exist_ok=True)
    archive = shutil.make_archive(os.path.join(DIST, "WomboCombo-windows"), "zip", DIST, "WomboCombo")
    with open(archive, "rb") as fin, open(os.path.join(DIST, "SHA256SUMS.txt"), "w", newline="\n") as fout:
        fout.write(f"{hashlib.sha256(fin.read()).hexdigest()}  {os.path.basename(archive)}\n")
    size = sum(os.path.getsize(os.path.join(root, name)) for root, _, names in os.walk(APP) for name in names)
    print(f"Built {APP} ({size / 1e6:.0f} MB) and {archive} ({os.path.getsize(archive) / 1e6:.0f} MB)")


if __name__ == "__main__":
    main()
