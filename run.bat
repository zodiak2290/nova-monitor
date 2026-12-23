@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo NOVA is not installed yet. Run install.bat first.
  pause
  exit /b 1
)
.venv\Scripts\python.exe nova_monitor.py
if errorlevel 1 pause
