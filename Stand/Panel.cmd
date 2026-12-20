@echo off
cd /d "%~dp0"
python -B tools\panel.py
if errorlevel 1 pause
