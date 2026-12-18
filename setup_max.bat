@echo off
cd /d "%~dp0"
py -3 -m pip install playwright
if errorlevel 1 (pause & exit /b 1)
py -3 -m playwright install firefox
pause
