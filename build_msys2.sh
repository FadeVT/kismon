#!/bin/bash
# Windows Installer Build Script for Kismon
# This script must be run from MSYS2 MINGW64 terminal

set -e

echo "============================================================"
echo "Kismon Windows Installer Builder (MSYS2)"
echo "============================================================"
echo ""

# Check if running in MINGW64
if [ "$MSYSTEM" != "MINGW64" ]; then
    echo "ERROR: This script must be run from MSYS2 MINGW64 terminal!"
    echo ""
    echo "Please:"
    echo "1. Open 'MSYS2 MINGW64' from Start Menu"
    echo "2. Navigate to this directory:"
    echo "   cd /c/Users/$USER/path/to/Kismon"
    echo "3. Run: ./build_msys2.sh"
    exit 1
fi

# Use MSYS2's Python explicitly
PYTHON="/mingw64/bin/python"
PIP="/mingw64/bin/pip"

echo "Using Python: $PYTHON"
$PYTHON --version

# Check if PyInstaller is installed in MSYS2 Python
if ! $PYTHON -c "import PyInstaller" 2>/dev/null; then
    echo ""
    echo "PyInstaller not found in MSYS2 Python. Installing..."
    $PIP install pyinstaller
fi

# Check if gi module works
echo ""
echo "Testing gi module..."
if ! $PYTHON -c "import gi; gi.require_version('Gtk', '3.0'); from gi.repository import Gtk; print('GTK version:', Gtk.get_major_version(), Gtk.get_minor_version())" 2>/dev/null; then
    echo "ERROR: gi module not working. Make sure you have installed:"
    echo "  pacman -S mingw-w64-x86_64-python-gobject mingw-w64-x86_64-gtk3"
    exit 1
fi
echo "gi module OK!"

# Clean previous build
echo ""
echo "Cleaning previous build..."
rm -rf build dist

# Run PyInstaller using MSYS2 Python
echo ""
echo "Running PyInstaller..."
$PYTHON -m PyInstaller --clean --noconfirm kismon.spec

# Check if build succeeded
if [ ! -f "dist/kismon/kismon.exe" ]; then
    echo "ERROR: PyInstaller build failed - kismon.exe not found"
    exit 1
fi

echo ""
echo "PyInstaller build completed successfully!"

# Create portable ZIP
echo ""
echo "Creating portable ZIP..."
VERSION=$($PYTHON -c "from kismon.utils import get_version; print(get_version())")
cd dist
zip -r "Kismon-${VERSION}-Portable.zip" kismon/
cd ..
echo "Portable ZIP created: dist/Kismon-${VERSION}-Portable.zip"

# Build installer with Inno Setup (if available)
ISCC="/c/Program Files (x86)/Inno Setup 6/ISCC.exe"
if [ -f "$ISCC" ]; then
    echo ""
    echo "Building installer with Inno Setup..."
    "$ISCC" installer.iss
    echo "Installer created: dist/Install-Kismon-${VERSION}.exe"
else
    echo ""
    echo "Inno Setup not found at: $ISCC"
    echo "Skipping installer creation. Portable ZIP is available."
fi

echo ""
echo "============================================================"
echo "Build completed!"
echo "============================================================"
echo ""
echo "Output files in dist/:"
ls -la dist/
