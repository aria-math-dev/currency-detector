@echo off
rem Double-click to update, build and start the trading screen.
cd /d "%~dp0"

set PYTHON=python
py -3 --version >nul 2>nul && set PYTHON=py -3
%PYTHON% --version >nul 2>nul
if errorlevel 1 (
    echo Python is not installed. Get it from https://www.python.org/downloads/
    pause
    exit /b 1
)

echo Getting the newest version...
git pull --ff-only
if errorlevel 1 echo Could not update, so starting the version you have.

where g++ >nul 2>nul
if errorlevel 1 (
    echo g++ is not installed, so the slower Python search will be used.
) else (
    %PYTHON% main.py build
)

echo Opening http://127.0.0.1:8000  Close this window to stop.
start "" /min cmd /c "ping -n 4 127.0.0.1 >nul & start http://127.0.0.1:8000"

:serve
%PYTHON% main.py serve
echo The screen stopped. Starting it again in 5 seconds. Close this window to stop for good.
timeout /t 5 >nul
goto serve
