@echo off
setlocal
cd /d "%~dp0"
if not exist logs mkdir logs
set /p VERSION=<VERSION
".venv\Scripts\python.exe" tools\prepare_release_assets.py
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --onefile --windowed --name "PC-Dashboard-%VERSION%-Windows-x64" --distpath "..\outputs" --workpath "build\onefile" --icon "assets/icons/dashboard.ico" --add-data "ui/theme.qss;ui" --add-data "build/public-release/assets;assets" --add-data "extension;extension" --add-data "build/public-release/third-party;third-party" --collect-all winrt --collect-submodules comtypes --collect-submodules pycaw main.py > "logs\build-onefile.log" 2>&1
if errorlevel 1 (
    type "logs\build-onefile.log"
    exit /b 1
)
echo Executavel unico compilado.
