"""Windows entry point. Drop a folder, or pick it on double-click."""

import argparse
import os
import sys
from pathlib import Path


def pick_folder():
    import tkinter as tk
    from tkinter.filedialog import askdirectory

    root = tk.Tk()
    root.withdraw()
    try:
        return askdirectory(
            parent=root,
            title="Make Film — Choose your keyframes folder",
            initialdir=str(Path(__file__).resolve().parent),
            mustexist=True,
        )
    finally:
        root.destroy()


def run(folder=None, no_open=False, plan_only=False):
    from film import make_film

    folder = folder or pick_folder()
    if not folder:
        return
    if not Path(folder).is_dir():
        raise ValueError("Select a folder of numbered keyframes, for example 01_The door opens.png.")
    path = make_film(folder, plan_only=plan_only)
    print(path, flush=True)
    if not no_open and hasattr(os, "startfile"):
        os.startfile(str(path))
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?")
    parser.add_argument("--no-open", action="store_true")
    parser.add_argument("--plan-only", action="store_true")
    options = parser.parse_args()
    try:
        run(**vars(options))
    except KeyboardInterrupt:
        sys.exit(130)
    except Exception as exc:
        print("Could not finish the film.\n" + str(exc), file=sys.stderr)
        if not options.no_open and sys.stdin.isatty():
            input("Press Enter to close.")
        sys.exit(1)
