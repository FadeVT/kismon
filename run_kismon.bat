@echo off
REM Launch Kismon GUI on Windows
REM This script sets up the environment and launches Kismon

echo ============================================================
echo Kismon Launcher
echo ============================================================
echo.

REM Set PATH to include MSYS2 MINGW64 binaries
set PATH=C:\msys64\mingw64\bin;%PATH%

REM Navigate to Kismon directory
cd /d "%~dp0"

echo Starting Kismon...
echo.
echo If you see this window close immediately, there may be an error.
echo Check that Kismet server is configured correctly.
echo.

REM Launch Kismon
C:\msys64\mingw64\bin\python.exe -m kismon.core

echo.
echo Kismon has closed.
pause
