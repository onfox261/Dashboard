@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto check_env
rem Prefer Windows' Python Launcher, without hardcoded usernames.
py -3.13 -c "import sys; assert sys.version_info[:2] == (3,13)" >nul 2>&1
if not errorlevel 1 (
  py -3.13 -m venv .venv
  if errorlevel 1 goto fail
  goto check_env
)
rem Fallbacks for a per-user install or Python on PATH.
if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" (
  "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" -m venv .venv
  if errorlevel 1 goto fail
  goto check_env
)
python -c "import sys; assert sys.version_info[:2] == (3,13)" >nul 2>&1
if not errorlevel 1 (
  python -m venv .venv
  if errorlevel 1 goto fail
  goto check_env
)
echo Python 3.13 nao encontrado. Instale o Python 3.13 e o Python Launcher.
goto fail
:check_env
".venv\Scripts\python.exe" -c "import sys; sys.exit(0 if sys.version_info[:2] == (3,13) and sys.prefix != sys.base_prefix else 1)"
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip install -r requirements.txt -c requirements-lock.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip check
if errorlevel 1 goto fail
rem Keep release constraints independent of optional local packages.
echo.
echo Dependencias instaladas. Iniciando testes de leitura.
".venv\Scripts\python.exe" -m tests.integrations
if errorlevel 1 goto fail
pause
exit /b 0
:fail
echo.
echo Etapa incompleta. Verifique o erro acima. Nenhum pacote global foi alterado.
pause
exit /b 1
