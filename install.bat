@echo off
setlocal
cd /d "%~dp0"
echo [NOVA] Creating virtual environment...
py -3 -m venv .venv
if errorlevel 1 goto :error
echo [NOVA] Updating pip...
.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto :error
echo [NOVA] Installing dependencies...
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto :error
echo.
echo [NOVA] Installation completed. Run run.bat to start the widget.
pause
exit /b 0
:error
echo.
echo [NOVA] Installation failed. Verify Python 3.10+ is installed and available as 'py'.
pause
exit /b 1
