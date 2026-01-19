@echo off
REM Test Kismon GUI Launch

set PATH=C:\msys64\mingw64\bin;%PATH%
cd /d "%~dp0"

echo Testing Kismon launch...
echo.
echo This will show any error messages.
echo.

C:\msys64\mingw64\bin\python.exe -m kismon.core 2>&1

echo.
echo ============================================================
echo.
echo If you saw errors above, they need to be fixed.
echo If the GUI appeared and closed, that's normal.
echo.
pause
