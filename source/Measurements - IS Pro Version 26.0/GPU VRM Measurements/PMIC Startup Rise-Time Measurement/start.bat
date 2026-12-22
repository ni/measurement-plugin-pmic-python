@echo off
REM Starts the Startup Rise Time Test measurement service. The -v option shows progress messages.
REM If the service stops with an error, the window stays open so the error can be read.

cd /d "%~dp0"
.venv\Scripts\python.exe measurement.py -v
if errorlevel 1 (
    echo.
    echo ERROR: The measurement service stopped. Read the message above.
    echo If it says python.exe was not found, recreate .venv on this PC.
    pause
)