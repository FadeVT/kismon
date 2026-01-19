# Building Windows Installer for Kismon

This guide explains how to create a professional Windows installer for Kismon that includes all dependencies.

## Overview

The build process creates:
1. **Standalone executable** - Single folder with all dependencies (via PyInstaller)
2. **Portable ZIP** - Compressed version of the standalone build
3. **Windows Installer** - Professional setup.exe with install wizard (via Inno Setup)

## Prerequisites

### Required Tools

1. **MSYS2 with GTK3 and Python**
   - Download: https://www.msys2.org/
   - Must include: GTK3, Python, PyGObject

2. **PyInstaller**
   ```bash
   pip install pyinstaller
   ```

3. **Inno Setup 6** (for creating installer)
   - Download: https://jrsoftware.org/isinfo.php
   - Install to default location

### Environment Setup

**IMPORTANT**: Build from MSYS2 MINGW64 terminal, not regular Windows CMD/PowerShell!

Open **MSYS2 MINGW64** from Start Menu and navigate to the project:
```bash
cd "/c/Users/zx6r1/OneDrive/Documents/Visual Studio Projects/Kismon"
```

## Quick Build

### One-Command Build (Recommended)

```bash
python build_windows_installer.py
```

This will:
- ✓ Check all requirements
- ✓ Clean previous builds
- ✓ Build executable with PyInstaller
- ✓ Create portable ZIP
- ✓ Create Windows installer (if Inno Setup installed)

### Build Options

```bash
# Skip PyInstaller and use existing build
python build_windows_installer.py --skip-pyinstaller

# Skip installer creation (only create portable ZIP)
python build_windows_installer.py --skip-inno

# Create only portable ZIP
python build_windows_installer.py --portable-only
```

## Manual Build Process

If you prefer to build step-by-step:

### Step 1: Install PyInstaller

```bash
pip install pyinstaller
```

### Step 2: Build Executable

```bash
pyinstaller --clean --noconfirm kismon.spec
```

This creates `dist/kismon/` folder with:
- `kismon.exe` - Main executable
- All DLL dependencies from GTK
- Resource files
- Python libraries

**Test the executable**:
```bash
./dist/kismon/kismon.exe
```

### Step 3: Create Portable ZIP (Optional)

```bash
cd dist
powershell Compress-Archive -Path kismon -DestinationPath Kismon-1.0.3-Portable.zip
cd ..
```

### Step 4: Create Installer with Inno Setup (Optional)

1. Install Inno Setup from https://jrsoftware.org/isinfo.php

2. Build installer:
   ```bash
   "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer.iss
   ```

3. Find installer at: `dist/Kismon-1.0.3-Setup.exe`

## Output Files

After a successful build, you'll find:

```
dist/
├── kismon/                          # Standalone executable folder
│   ├── kismon.exe                  # Main executable
│   ├── *.dll                       # GTK and Python DLLs
│   ├── files/                      # Resource files
│   └── ...
├── Kismon-1.0.3-Portable.zip       # Portable ZIP distribution
└── Kismon-1.0.3-Setup.exe          # Windows installer
```

## Distribution Options

### Option 1: Windows Installer (Recommended)
- File: `Kismon-1.0.3-Setup.exe`
- Best for: End users who want traditional installation
- Features:
  - Professional install wizard
  - Start menu shortcuts
  - Desktop icon (optional)
  - Proper uninstall
  - GTK dependency check

### Option 2: Portable ZIP
- File: `Kismon-1.0.3-Portable.zip`
- Best for: Users who want no-install option
- Features:
  - Extract and run
  - No registry changes
  - Can run from USB drive

### Option 3: Standalone Folder
- Folder: `dist/kismon/`
- Best for: Testing or local deployment
- Features:
  - Direct executable access
  - Easy to debug

## Customization

### Modify Icon

Place your icon file at `files/kismon.ico` and rebuild:
```bash
python build_windows_installer.py
```

### Change Version Number

Edit these files:
1. `kismon/utils.py` - Update `get_version()` function
2. `installer.iss` - Update `#define MyAppVersion`

### Include Additional Files

Edit `kismon.spec`:
```python
datas=[
    ('files/*', 'files'),
    ('your_file.txt', '.'),  # Add your file here
],
```

## Troubleshooting

### Issue: "No module named 'gi'"
**Cause**: Not building from MSYS2 MINGW64 environment
**Solution**: Use MSYS2 MINGW64 terminal, not regular Windows terminal

### Issue: "Failed to execute script kismon"
**Cause**: Missing GTK DLLs
**Solution**:
1. Build from MSYS2 MINGW64 environment
2. Check that GTK is installed in MSYS2:
   ```bash
   pacman -S mingw-w64-x86_64-gtk3
   ```

### Issue: Executable is too large (>100MB)
**Normal**: GTK applications are large due to GTK dependencies. Expected size: 80-150MB

### Issue: "ISCC.exe not found"
**Cause**: Inno Setup not installed or not in standard location
**Solution**:
1. Install Inno Setup from https://jrsoftware.org/isinfo.php
2. Or edit `build_windows_installer.py` to add your Inno Setup path

### Issue: Antivirus flags the executable
**Cause**: PyInstaller executables sometimes trigger false positives
**Solution**:
1. Add exception in antivirus
2. Submit to antivirus vendor as false positive
3. Code-sign the executable (requires certificate)

## Testing the Installer

### Before Distribution

1. **Test on clean VM or PC**
   - Install Windows without GTK
   - Run the installer
   - Verify it prompts for GTK if needed
   - Test the application launches

2. **Test all features**
   - Connect to Kismet server
   - Verify map displays (if OsmGpsMap included)
   - Check config file creation
   - Test network list updates

3. **Test uninstall**
   - Uninstall via Control Panel
   - Verify all files removed
   - Check Start Menu shortcuts removed

## Advanced: Including OsmGpsMap

To include map functionality, install OsmGpsMap in MSYS2 before building:

```bash
pacman -S mingw-w64-x86_64-osm-gps-map
```

Then rebuild:
```bash
python build_windows_installer.py
```

## Build Environment Details

### Recommended MSYS2 Packages

```bash
# Essential
pacman -S mingw-w64-x86_64-gtk3 \
          mingw-w64-x86_64-python \
          mingw-w64-x86_64-python-gobject \
          mingw-w64-x86_64-python-cairo \
          mingw-w64-x86_64-python-pip

# Optional (for map features)
pacman -S mingw-w64-x86_64-osm-gps-map

# Build tools
pip install pyinstaller
```

### Python Packages

```bash
pip install pyinstaller
pip install kismet-rest  # Or install from source
```

## Size Optimization (Optional)

To reduce executable size:

1. **Use UPX compression** (already enabled in spec file)
   ```bash
   pacman -S upx
   ```

2. **Exclude unused GTK modules** in `kismon.spec`:
   ```python
   excludes=['tkinter', 'matplotlib', ...],
   ```

## Code Signing (Optional)

For professional distribution, consider code signing:

1. Obtain code signing certificate
2. Sign the executable:
   ```bash
   signtool sign /f certificate.pfx /p password dist/kismon/kismon.exe
   ```

## CI/CD Integration

To automate builds with GitHub Actions or similar:

1. Use MSYS2 in CI environment
2. Install dependencies
3. Run build script
4. Upload artifacts

Example GitHub Actions snippet:
```yaml
- uses: msys2/setup-msys2@v2
  with:
    msystem: MINGW64
    install: >-
      mingw-w64-x86_64-gtk3
      mingw-w64-x86_64-python
      mingw-w64-x86_64-python-gobject

- name: Build installer
  shell: msys2 {0}
  run: python build_windows_installer.py
```

## Support

For build issues:
- Check MSYS2 is MINGW64 variant (not MSYS or UCRT64)
- Verify GTK installation: `pkg-config --modversion gtk+-3.0`
- Check Python can import gi: `python -c "import gi; print('OK')"`

## Summary

The complete build process:

```bash
# 1. Open MSYS2 MINGW64 terminal
# 2. Navigate to project
cd "/c/Users/zx6r1/OneDrive/Documents/Visual Studio Projects/Kismon"

# 3. Install build tools
pip install pyinstaller

# 4. Build everything
python build_windows_installer.py

# 5. Find outputs in dist/ folder
```

**Time estimate**: First build ~10-15 minutes, subsequent builds ~2-3 minutes

**Result**: Professional Windows installer that bundles all dependencies!
