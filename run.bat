@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" goto setup
.venv\Scripts\python.exe -c "import textdrop.gui" >nul 2>&1 || goto setup
start "" ".venv\Scripts\pythonw.exe" -m textdrop
exit /b
:setup
echo Install the source dependencies once. See README.md or README.en.md.
echo python -m venv .venv
echo .venv\Scripts\python.exe -m pip install -e .
pause
exit /b 1
