@echo off
setlocal
cd /d "%~dp0"
if not exist "dist\PC Dashboard 0.9.1\PC Dashboard 0.9.1.exe" (
    echo Executavel nao encontrado. Execute compilar-091.bat primeiro.
    pause
    exit /b 1
)
powershell.exe -NoProfile -Command "$desktop=[Environment]::GetFolderPath('DesktopDirectory'); $exe=(Resolve-Path -LiteralPath 'dist\PC Dashboard 0.9.1\PC Dashboard 0.9.1.exe').Path; $w=New-Object -ComObject WScript.Shell; $link=$w.CreateShortcut((Join-Path $desktop 'PC Dashboard.lnk')); $link.TargetPath=$exe; $link.WorkingDirectory=(Split-Path -Parent $exe); $link.IconLocation=$exe+',0'; $link.Description='Painel de controle do PC'; $link.Save()"
if errorlevel 1 (
    echo Nao foi possivel criar o atalho.
    pause
    exit /b 1
)
echo Atalho PC Dashboard criado na area de trabalho.


