@echo off
rem Windows launcher: sets everything up once, then runs the tool.
rem Usage:  run.bat clone --source SRC_ID --target DST_ID
setlocal
cd /d "%~dp0"

set "PY=python"
where py >nul 2>nul
if %errorlevel%==0 set "PY=py -3"

if exist ".venv\.ready" goto run

echo First run: setting things up (needs internet, takes about 30 seconds)...
if exist ".venv" rmdir /s /q ".venv"
%PY% -m venv .venv
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip install --quiet --upgrade pip
".venv\Scripts\python.exe" -m pip install --quiet -r requirements.txt
if errorlevel 1 goto fail
echo ready> ".venv\.ready"

:run
".venv\Scripts\python.exe" server_cloner.py %*
goto end

:fail
echo.
echo Setup failed. Please check:
echo   1. Python 3.8 or newer is installed (python.org) and "Add Python to PATH" was ticked.
echo   2. You are connected to the internet.
echo Then run this file again.

:end
echo.
pause
