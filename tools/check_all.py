"""Runs every check: the static checks, the unit tests, and the UI checks, as many at once as the
computer has room for.

usage: python tools/check_all.py          everything
       python tools/check_all.py --unit   just the static checks and unit tests (a few seconds)
       python tools/check_all.py --serial one at a time (on a slow computer, where checks that wait for
                                          the app to draw could time out)

The UI checks open the app's window (one each) for a minute or two; leave the mouse and keyboard
alone while they run. docshots isn't run here: it rewrites the guide's screenshots (run it on its own).
"""
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI_CHECKS = ("smoke", "displays", "overlay", "export", "hub", "controls")
ALONE = ("sound",)  # Records the screen, so nothing else may be on it.


def run(name, *command):
    started = time.time()
    done = subprocess.run([sys.executable, *command], cwd=ROOT, capture_output=True, text=True, errors="replace")
    return name, done.returncode, done.stdout, done.stderr, time.time() - started


def main():
    tests = sorted(f for f in os.listdir(os.path.join(ROOT, "tests")) if f.startswith("test_") and f.endswith(".py"))
    quick = [("static checks", os.path.join("tools", "static_check.py"), ROOT)]
    quick += [(name, "-m", "unittest", "discover", "-s", "tests", "-t", "tests", "-p", name) for name in tests]
    harness = os.path.join("tools", "ui_check", "harness.py")
    ui, alone = ([] if "--unit" in sys.argv else [
        (f"UI check {check}", harness, os.path.join("tools", "ui_check", "checks", check + ".py"), ROOT) for check in checks]
        for checks in (UI_CHECKS, ALONE))
    failed = []
    # The UI checks go by the clock, so they don't share the computer with the unit tests, and only a
    # few run at once.
    cores = os.cpu_count() or 2
    for jobs, at_once in ((quick, max(1, cores // 2)), (ui, max(1, min(3, cores // 4))), (alone, 1)):
        with ThreadPoolExecutor(1 if "--serial" in sys.argv else at_once) as pool:
            for done in as_completed([pool.submit(run, *job) for job in jobs]):
                name, code, out, err, seconds = done.result()
                print(f"{'ok  ' if not code else 'FAIL'} {name} ({seconds:.0f} s)", flush=True)
                if code:
                    failed.append(name)
                if jobs is not quick:
                    keep = [line for line in out.splitlines() if line.startswith(("FAIL", "Traceback", "  ")) or "Error" in line]
                    print("".join(f"     {line}\n" for line in keep if code) +
                          f"     {sum(line.startswith('PASS') for line in out.splitlines())} passed", flush=True)
                elif code:
                    print(out + "\n".join(line for line in err.splitlines() if "[INFO" not in line and "[1;32m" not in line))
    print("\nAll checks passed." if not failed else f"\nFailed: {', '.join(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
