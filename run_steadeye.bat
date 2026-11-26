@echo off
title Steadeye - keep this window open (auto-restart guard)
cd /d "%~dp0"
set "PY=%~dp0venv\Scripts\python.exe"
if not exist "%PY%" (
  echo Python environment not found. See README.md, section "Install".
  pause
  exit /b 1
)
rem this window restarts Steadeye itself, so tell the app not to start its own copy
set "STEADEYE_GUARD=1"
:loop
"%PY%" steadeye.py 2>> "%LOCALAPPDATA%\Steadeye\crash.log"
if %errorlevel%==0 goto end
echo Steadeye stopped unexpectedly - restarting in 1 second (it comes back OFF = normal camera)...
timeout /t 1 /nobreak >nul
goto loop
:end
