@echo off
REM Windows Installer Build Script for Kismon
REM This script must be run from MSYS2 MINGW64 environment

echo ============================================================
echo Kismon Windows Installer Builder
echo ============================================================
echo.

REM Check if running in MSYS2
if not defined MSYSTEM (
    echo ERROR: This script must be run from MSYS2 MINGW64 terminal!
    echo.
    echo Please:
    echo 1. Open "MSYS2 MINGW64" from Start Menu
    echo 2. Navigate to this directory
    echo 3. Run: ./build_installer.bat
    echo.
    pause
    exit /b 1
)

REM Check if in correct MSYS2 environment
if not "%MSYSTEM%"=="MINGW64" (
    echo WARNING: You should use MINGW64 environment, not %MSYSTEM%
    echo.
    echo For best results, open "MSYS2 MINGW64" from Start Menu
    echo.
    pause
)

echo Current environment: %MSYSTEM%
echo.

REM Run the Python build script
python build_windows_installer.py %*

echo.
echo ============================================================
echo Build process completed!
echo ============================================================
echo.
echo Check the dist/ folder for output files:
echo   - dist/kismon/kismon.exe           (Standalone executable)
echo   - dist/Kismon-1.0.3-Portable.zip   (Portable distribution)
echo   - dist/Kismon-1.0.3-Setup.exe      (Windows installer)
echo.
pause
