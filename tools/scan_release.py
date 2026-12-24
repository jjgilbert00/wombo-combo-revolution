"""Scans a build with Microsoft Defender, and fails unless it comes back clean.

usage: python tools/scan_release.py [--prove] [folder, by default dist]

--prove first checks the scanner finds something: the EICAR test file, which is harmless and which every
antivirus is made to detect. Only for the build server, since on your own computer Defender would
announce it. A scan that can't be done is a failure too, never a pass.
"""
import glob
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN, FOUND = 0, 2


def scanner():
    """Defender's command line: the newest update's, else the one that came with Windows."""
    updates = glob.glob(os.path.join(os.environ["ProgramData"], r"Microsoft\Windows Defender\Platform\*\MpCmdRun.exe"))
    came_with = os.path.join(os.environ["ProgramFiles"], r"Windows Defender\MpCmdRun.exe")
    found = max(updates, key=os.path.getmtime) if updates else came_with
    if not os.path.exists(found):
        sys.exit("Microsoft Defender isn't on this computer, so the build can't be scanned")
    return found


def scan(command, path):
    done = subprocess.run([command, "-Scan", "-ScanType", "3", "-File", os.path.abspath(path), "-DisableRemediation"],
                          capture_output=True, text=True, errors="replace")
    return done.returncode, done.stdout.strip()


def main():
    arguments = [a for a in sys.argv[1:] if a != "--prove"]
    folder = arguments[0] if arguments else os.path.join(ROOT, "dist")
    if not os.path.isdir(folder) or not os.listdir(folder):
        sys.exit(f"Nothing to scan in {folder}")
    command = scanner()
    if "--prove" in sys.argv:
        with tempfile.TemporaryDirectory() as test:
            # In two parts, so this file isn't taken for the test file itself.
            with open(os.path.join(test, "eicar.com"), "w") as fout:
                fout.write(r"X5O!P%@AP[4\PZX54(P^)7CC)7}$" + "EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*")
            code, said = scan(command, test)
        if code != FOUND:
            sys.exit(f"The scanner didn't find the test file (exit code {code}), so its answers mean nothing:\n{said}")
        print("The scanner works: it found the test file.")
    code, said = scan(command, folder)
    print(said)
    if code != CLEAN:
        sys.exit(f"Not clean (exit code {code})")


if __name__ == "__main__":
    main()
