# PyInstaller build for a standalone Windows release: no Python needed to run it.
# Build with `python build.py` (which runs this and zips the result), or `pyinstaller WomboCombo.spec`.
import sys

from kivy.tools.packaging.pyinstaller_hooks import get_deps_minimal, hookspath, runtime_hooks
from kivy_deps import angle, glew, sdl2
from PyInstaller.utils.hooks import collect_all
from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo, VarStruct, VSVersionInfo
)

sys.path.insert(0, SPECPATH)
from version import VERSION

# Who the program says it is, in its Properties > Details, and to Windows and antivirus.
numbers = tuple(int(n) for n in VERSION.split(".")) + (0,)
about = VSVersionInfo(
    ffi=FixedFileInfo(filevers=numbers, prodvers=numbers),
    kids=[
        StringFileInfo([StringTable("040904B0", [
            StringStruct("ProductName", "Wombo Combo"),
            StringStruct("FileDescription", "Wombo Combo: practise fighting game combos"),
            StringStruct("CompanyName", "Wombo Combo"),
            StringStruct("Comments", "https://github.com/jjgilbert00/wombo-combo-revolution"),
            StringStruct("OriginalFilename", "WomboCombo.exe"),
            StringStruct("InternalName", "WomboCombo"),
            StringStruct("FileVersion", VERSION),
            StringStruct("ProductVersion", VERSION),
        ])]),
        VarFileInfo([VarStruct("Translation", [0x0409, 1200])]),
    ],
)

# Kivy's providers for windows, text and images only; the app uses no Kivy video, audio or camera.
kivy_deps = get_deps_minimal(video=None, audio=None, camera=None, spelling=None)
ffmpeg_datas, ffmpeg_binaries, ffmpeg_hidden = collect_all("imageio_ffmpeg")  # Bundles the ffmpeg executable.

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=kivy_deps["binaries"] + ffmpeg_binaries,
    datas=[
        ("images", "images"),  # Button icons.
        ("samples/*.json", "samples"),  # The warm-up and sample combos.
        ("docs", "docs"),  # The user guide, opened from F1.
        ("rule_packs", "rule_packs"),  # Each game's input rules.
    ] + ffmpeg_datas,
    hiddenimports=kivy_deps["hiddenimports"] + ffmpeg_hidden + [
        "win32timezone",
    ],
    hookspath=hookspath(),
    runtime_hooks=runtime_hooks(),
    excludes=kivy_deps["excludes"] + ["tkinter", "moviepy", "matplotlib", "IPython"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="WomboCombo",
    console=False,  # A windowed app; logs go to %USERPROFILE%\.kivy\logs.
    icon="images/app_icon.ico",
    version=about,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    *[Tree(path) for path in (sdl2.dep_bins + glew.dep_bins + angle.dep_bins)],
    strip=False,
    upx=False,  # UPX-packed executables are flagged by antivirus far more often.
    name="WomboCombo",
)
