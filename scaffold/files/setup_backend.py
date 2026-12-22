"""Create the backend virtual environment (BACKDIR/.venv) and install the backend packages.

Run from the project root:  npm run setup:backend   (or: python scripts/setup_backend.py)
Uses uv when BACKDIR/pyproject.toml exists and uv is installed, otherwise pip with BACKDIR/requirements.txt.
"""

import shutil
import subprocess
import sys
from pathlib import Path

BACK = Path(__file__).resolve().parent.parent / "BACKDIR"


def run(cmd):
    print("+", " ".join(cmd))
    return subprocess.run(cmd, cwd=BACK).returncode


def main():
    if not BACK.is_dir():
        sys.exit("BACKDIR/ not found: run setup_ai_sdlc.py first")
    if (BACK / "pyproject.toml").exists():
        if not shutil.which("uv"):
            sys.exit("uv is not installed (https://docs.astral.sh/uv/). Install it, then run this again.")
        code = run(["uv", "sync"])
        hint = "cd BACKDIR, then: uv run pytest   (no activation needed)"
    elif (BACK / "requirements.txt").exists():
        venv = BACK / ".venv"
        code = 0 if venv.exists() else run([sys.executable, "-m", "venv", ".venv"])
        py = venv / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
        code = code or run([str(py), "-m", "pip", "install", "-r", "requirements.txt"])
        act = "BACKDIR\\.venv\\Scripts\\activate" if sys.platform == "win32" else "source BACKDIR/.venv/bin/activate"
        hint = f"activate with: {act}, then: pytest"
    else:
        sys.exit("No BACKDIR/pyproject.toml or BACKDIR/requirements.txt found.")
    if code:
        sys.exit(code)
    print("Backend environment ready.", hint)


if __name__ == "__main__":
    main()
