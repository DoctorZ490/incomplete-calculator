"""Checks the setup (scripts\\setup.ps1, which "Set up.bat" runs) on a throwaway
copy of the program, as on a computer with nothing installed.

It really downloads Python (about 15 MB) and the packages, into temporary
folders that are deleted afterward. It doesn't touch your desktop.
Takes a minute or two. Run from this folder:

    %USERPROFILE%\\incomplete_calculator_python\\Scripts\\python scripts\\check_setup.py
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
failures = 0


def check(label: str, ok: bool) -> None:
    global failures
    print(("PASS  " if ok else "FAIL  ") + label)
    if not ok:
        failures += 1


def run_setup(root: Path, tmp: Path) -> tuple[int, str]:
    r = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(root / "scripts" / "setup.ps1"),
         "-VenvDir", str(tmp / "venv"), "-PythonDir", str(tmp / "Python312"), "-DesktopDir", str(tmp / "desktop"),
         "-IgnoreInstalledPython", "-DontOpen"],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout + r.stderr


with tempfile.TemporaryDirectory() as t:
    tmp = Path(t)
    root = tmp / "a folder with spaces"
    shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns("__pycache__", ".git", "*.csv"))
    (tmp / "desktop").mkdir()

    code, out = run_setup(root, tmp)
    check("setup finishes with nothing installed", code == 0 and "Done." in out)
    venv_py = tmp / "venv" / "Scripts" / "python.exe"
    started = subprocess.run([str(venv_py), "-c", "import sys; sys.path.insert(0, '.'); from pathlib import Path; "
                              "from calculator.app import create_app; "
                              "print(create_app(Path('x')).test_client().get('/').status_code)"],
                             cwd=root, capture_output=True, text=True) if venv_py.exists() else None
    check("the program starts with only what setup installed", started is not None and started.stdout.strip() == "200")
    script = (f"$s = (New-Object -ComObject WScript.Shell).CreateShortcut('{tmp / 'desktop' / 'Incomplete Calculator.lnk'}'); "
              "$s.TargetPath; $s.Arguments; $s.WorkingDirectory")
    lines = subprocess.run(["powershell", "-NoProfile", "-Command", script], capture_output=True, text=True).stdout.splitlines()
    check("the desktop shortcut opens it",
          len(lines) == 3 and Path(lines[0]) == venv_py and lines[1] == "scripts\\start.py" and Path(lines[2]) == root)
    if code != 0:
        print(out)
    code, out = run_setup(root, tmp)
    check("running it again is fine and downloads nothing", code == 0 and "Downloading" not in out)

print(f"\n{'All checks passed.' if not failures else f'{failures} check(s) FAILED.'}")
sys.exit(1 if failures else 0)
