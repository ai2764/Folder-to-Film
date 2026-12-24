@echo off
setlocal DisableDelayedExpansion
set "PYTHONUTF8=1"
if exist "%~dp0.venv\Scripts\python.exe" (
    "%~dp0.venv\Scripts\python.exe" "%~dp0launch.py" %*
) else (
    python "%~dp0launch.py" %*
)
