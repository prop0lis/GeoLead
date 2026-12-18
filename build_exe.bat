@echo off
cd /d "%~dp0"
py -3 -m pip install Pillow tkinterdnd2 pyinstaller
if errorlevel 1 (pause & exit /b 1)
py -3 -m PyInstaller --noconfirm --clean --onedir --windowed --name GeoLead --collect-all tkinterdnd2 app.py
if errorlevel 1 (pause & exit /b 1)
xcopy materials dist\GeoLead\materials\ /E /I /Y
for %%F in (templates.json prices.json bridge_code.txt send_history.jsonl) do if exist "%%F" copy /Y "%%F" "dist\GeoLead\%%F"
if exist workspace xcopy workspace dist\GeoLead\workspace\ /E /I /Y
 echo EXE: dist\GeoLead\GeoLead.exe
pause
