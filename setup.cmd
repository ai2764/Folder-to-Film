@echo off
setlocal
cd /d "%~dp0"
python install.py
exit /b %errorlevel%
