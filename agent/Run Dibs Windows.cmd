@echo off
cd /d "%~dp0"
py -3.12 try_windows.py
if errorlevel 1 pause
