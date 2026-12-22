@echo off
setlocal
cd /d "%~dp0"
if not exist logs mkdir logs
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --onedir --windowed --name "PC Dashboard 0.9.1" --icon "assets/icons/dashboard.ico" --add-data "ui/theme.qss;ui" --add-data "assets;assets" --add-data "extension;extension" --collect-all winrt --collect-submodules comtypes --collect-submodules pycaw main.py > "logs\build-exe.log" 2>&1
if errorlevel 1 (
    type "logs\build-exe.log"
    exit /b 1
)
echo Executavel compilado: dist\PC Dashboard 0.9.1\PC Dashboard 0.9.1.exe


