@echo off
cd /d "%~dp0"
py -3 -m pip install Pillow tkinterdnd2
if errorlevel 1 (pause & exit /b 1)
py -3 update_launcher.py
pause
