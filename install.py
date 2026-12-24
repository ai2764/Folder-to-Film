"""Install this tool locally. No administrator access or GPU downloads."""

import shutil
import subprocess
import sys
import venv

from runtime import ENV, PYTHON, ROOT


def install():
    if sys.version_info < (3, 10):
        sys.exit("Use Python 3.10 or newer.")
    print("Folder to Film   /   Pika H3 Flex", flush=True)
    print("Python       " + sys.version.split()[0], flush=True)
    for name in ("ffmpeg", "ffprobe"):
        print(
            f"{name:<13}" + ("Ready" if shutil.which(name) else "Missing from PATH"),
            flush=True,
        )
    print("Creating a local environment ...", flush=True)
    if not PYTHON.is_file():
        venv.create(ENV, with_pip=True)
    print("Installing Requests and Pillow ...", flush=True)
    subprocess.run(
        [
            str(PYTHON),
            "-m",
            "pip",
            "install",
            "--quiet",
            "--disable-pip-version-check",
            "-r",
            str(ROOT / "requirements.txt"),
        ],
        check=True,
    )
    subprocess.run(
        [
            str(PYTHON),
            str(ROOT / "film.py"),
            str(ROOT / "examples" / "Sailboat"),
            "--check",
        ],
        check=True,
    )
    (ENV / "ready").touch()
    print("Installed. Next, run python connect.py" if sys.platform=="win32" else "Installed. Next, run python3 connect.py")


if __name__ == "__main__":
    install()
