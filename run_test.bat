@echo off
set PATH=C:\msys64\mingw64\bin;%PATH%
cd /d "%~dp0"
C:\msys64\mingw64\bin\python.exe test_imports.py > test_output.txt 2>&1
type test_output.txt
