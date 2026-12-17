@echo off
rem Double-click once. Safe to run again. scripts\setup.ps1 does the work:
rem it installs Python 3.12 if it's missing and makes the desktop shortcut.

if not exist "%~dp0scripts\setup.ps1" (
    echo Unzip the whole folder first: right-click the zip, choose Extract All,
    echo then open the new folder and double-click Set up there.
    pause
    exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\setup.ps1"
if errorlevel 1 (
    echo.
    echo Setup didn't finish. See the message above. It's safe to run this again.
)
pause
