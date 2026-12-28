@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto deps
py -3 -m venv .venv
if errorlevel 1 python -m venv .venv
if errorlevel 1 goto error
:deps
if exist ".venv\audit-installed" goto start
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto error
echo ready > ".venv\audit-installed"
:start
".venv\Scripts\python.exe" launch.py
if not errorlevel 1 exit /b 0
:error
echo Setup failed. Read the message above and the troubleshooting section of README.md.
pause
exit /b 1
