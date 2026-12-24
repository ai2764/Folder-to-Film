@echo off
setlocal DisableDelayedExpansion
set "PYTHONUTF8=1"
cd /d "%~dp0"
call python -c "import sys, pathlib, subprocess, tkinter; assert sys.version_info >= (3,10); subprocess.Popen([str(pathlib.Path(sys.executable).with_name('pythonw.exe')), 'desktop.py']+sys.argv[1:])" %*
if errorlevel 1 (
    echo Install Python 3.10 or newer with Tk and add it to PATH.
    pause
)
