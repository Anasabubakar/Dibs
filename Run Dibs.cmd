@echo off
setlocal
cd /d "%~dp0"
py -3.12 dibs.py
if errorlevel 1 (
  echo Dibs needs Python 3.12 with Tk and the Python launcher.
  pause
  exit /b 1
)
