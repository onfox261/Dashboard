@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" -m tests.check_v2
pause
