"""Run the installer-created interpreter without activating a shell."""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".venv"
PYTHON = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def enter():
    if PYTHON.is_file() and Path(sys.prefix).resolve() != ENV.resolve():
        sys.exit(subprocess.call([str(PYTHON), *sys.argv]))
