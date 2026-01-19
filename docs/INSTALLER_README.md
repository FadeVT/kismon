# Windows Installer - Quick Start

Want to create a Windows installer for Kismon that bundles everything? Here's how!

## TL;DR - Fastest Method

```bash
# 1. Install MSYS2 from https://www.msys2.org/

# 2. Open "MSYS2 MINGW64" from Start Menu

# 3. Install dependencies
pacman -S mingw-w64-x86_64-gtk3 mingw-w64-x86_64-python mingw-w64-x86_64-python-gobject mingw-w64-x86_64-python-pip
pip install pyinstaller

# 4. Navigate to project
cd "/c/Users/zx6r1/OneDrive/Documents/Visual Studio Projects/Kismon"

# 5. Build installer
python build_windows_installer.py
```

**Done!** Find your installer at `dist/Kismon-1.0.3-Setup.exe`

## What You Get

The build process creates three distributions:

### 1. Windows Installer (Recommended)
- **File**: `dist/Kismon-1.0.3-Setup.exe` (~80-100 MB)
- **Features**:
  - Professional installation wizard
  - Creates Start Menu shortcuts
  - Optional desktop icon
  - Proper Windows uninstaller
  - Checks for GTK dependencies
- **Best for**: End users

### 2. Portable ZIP
- **File**: `dist/Kismon-1.0.3-Portable.zip` (~70-90 MB)
- **Features**:
  - Extract and run
  - No installation needed
  - Runs from USB drive
  - No registry changes
- **Best for**: Portable/testing use

### 3. Standalone Folder
- **Folder**: `dist/kismon/`
- **Features**:
  - Direct access to executable
  - Easy to modify/debug
  - Includes all dependencies
- **Best for**: Development/testing

## Requirements to Build

### Essential (Required)

1. **MSYS2** - https://www.msys2.org/
   - Provides GTK3 and Python environment
   - ~1GB download + installation

2. **PyInstaller**
   ```bash
   pip install pyinstaller
   ```

### Optional (For Full Installer)

3. **Inno Setup 6** - https://jrsoftware.org/isinfo.php
   - Creates the professional setup.exe
   - Without this, you'll only get portable versions
   - ~5MB download

## Step-by-Step Instructions

### First-Time Setup (~20 minutes)

#### Step 1: Install MSYS2

1. Download from: https://www.msys2.org/
2. Run installer, use defaults (`C:\msys64`)
3. Finish installation

#### Step 2: Set Up MSYS2 Environment

1. Open **MSYS2 MINGW64** from Start Menu (important: use MINGW64!)

2. Update MSYS2:
   ```bash
   pacman -Syu
   # Close and reopen if prompted
   pacman -Su
   ```

3. Install required packages:
   ```bash
   pacman -S mingw-w64-x86_64-gtk3 \
             mingw-w64-x86_64-python \
             mingw-w64-x86_64-python-gobject \
             mingw-w64-x86_64-python-cairo \
             mingw-w64-x86_64-python-pip
   ```

4. Install PyInstaller:
   ```bash
   pip install pyinstaller
   ```

#### Step 3: Install Inno Setup (Optional but Recommended)

1. Download from: https://jrsoftware.org/isinfo.php
2. Run installer
3. Use default installation location

### Building the Installer (~5 minutes)

#### Quick Method

In MSYS2 MINGW64 terminal:

```bash
cd "/c/Users/zx6r1/OneDrive/Documents/Visual Studio Projects/Kismon"
python build_windows_installer.py
```

#### Alternative Method

You can also use the batch file:

```bash
./build_installer.bat
```

### What Happens During Build

The script will:

1. ✓ Check requirements (Python, PyInstaller, GTK, Inno Setup)
2. ✓ Clean previous builds
3. ✓ Bundle Kismon with PyInstaller
4. ✓ Include all GTK dependencies
5. ✓ Copy resource files
6. ✓ Create portable ZIP
7. ✓ Build installer with Inno Setup (if available)

**Progress output looks like:**
```
============================================================
Kismon Windows Installer Build Script
============================================================

▶ Checking requirements...
✓ Python 3.11.5
✓ PyInstaller 6.3.0
✓ GTK3 found in MSYS2
✓ Inno Setup found

▶ Cleaning previous build directories...
✓ Build directories cleaned

▶ Building executable with PyInstaller...
✓ PyInstaller build completed

▶ Creating portable ZIP distribution...
✓ Portable ZIP created: dist\Kismon-1.0.3-Portable.zip

▶ Building installer with Inno Setup...
✓ Inno Setup installer created
✓ Installer created: dist\Kismon-1.0.3-Setup.exe

============================================================
Build Summary
============================================================
✓ Executable: dist\kismon\kismon.exe
✓ Portable ZIP: dist\Kismon-1.0.3-Portable.zip
✓ Installer: dist\Kismon-1.0.3-Setup.exe

============================================================
Build completed successfully!
============================================================
```

## Testing Your Installer

### Before Distributing

1. **Test the standalone executable**:
   ```bash
   ./dist/kismon/kismon.exe
   ```
   Should launch Kismon GUI

2. **Test on a clean Windows PC** (virtual machine recommended):
   - Install using `Kismon-1.0.3-Setup.exe`
   - Launch from Start Menu
   - Configure Kismet server connection
   - Verify it works
   - Test uninstall

3. **Test portable version**:
   - Extract ZIP to a folder
   - Run `kismon.exe`
   - Should work without installation

## Customization

### Change Version Number

Edit `kismon/utils.py`:
```python
def get_version():
    return '1.0.4'  # Update this
```

And `installer.iss`:
```
#define MyAppVersion "1.0.4"
```

### Change Icon

Replace `files/kismon.ico` with your icon file (must be .ico format)

### Exclude Map Features

If you don't need the map, skip OsmGpsMap:
- Don't install `mingw-w64-x86_64-osm-gps-map`
- Build proceeds normally, map features just won't work

## Troubleshooting

### "No module named 'gi'"

**Problem**: Not running from MSYS2 MINGW64

**Solution**: Use MSYS2 MINGW64 terminal, not:
- ✗ Windows CMD
- ✗ PowerShell
- ✗ MSYS2 MSYS terminal
- ✓ MSYS2 MINGW64 terminal

### "PyInstaller not found"

**Problem**: PyInstaller not installed

**Solution**:
```bash
pip install pyinstaller
```

### "Failed to execute script"

**Problem**: Missing GTK DLLs during build

**Solution**: Ensure you installed GTK in MSYS2:
```bash
pacman -S mingw-w64-x86_64-gtk3
```

### Installer is very large (>100MB)

**Not a problem**: GTK applications are large due to dependencies. This is normal.

### Antivirus flags the executable

**Problem**: PyInstaller executables sometimes trigger false positives

**Solution**:
- Add exception in antivirus
- Submit to antivirus vendor
- Or code-sign the executable (requires certificate)

## Build Options

### Skip Inno Setup (Portable Only)

```bash
python build_windows_installer.py --skip-inno
```

Creates portable ZIP only, no installer.

### Use Existing PyInstaller Build

```bash
python build_windows_installer.py --skip-pyinstaller
```

Useful when you only want to recreate the installer.

### Portable ZIP Only

```bash
python build_windows_installer.py --portable-only
```

## Distribution

Once built, you can distribute:

- **Installer**: `Kismon-1.0.3-Setup.exe` - Users run this, click through wizard
- **Portable**: `Kismon-1.0.3-Portable.zip` - Users extract and run

Both include everything needed to run Kismon on Windows!

## File Sizes (Approximate)

- Standalone folder: ~200MB (uncompressed)
- Portable ZIP: ~80MB
- Installer EXE: ~90MB

Size is due to GTK3 dependencies, which is normal for GTK applications on Windows.

## Advanced Topics

See [BUILD_INSTALLER.md](BUILD_INSTALLER.md) for:
- Code signing
- CI/CD integration
- Size optimization
- Custom build configurations

## Quick Reference Card

```bash
# Setup (once)
1. Install MSYS2
2. pacman -S mingw-w64-x86_64-gtk3 mingw-w64-x86_64-python mingw-w64-x86_64-python-gobject mingw-w64-x86_64-python-pip
3. pip install pyinstaller
4. Install Inno Setup (optional)

# Build (every time)
cd "/c/Users/zx6r1/OneDrive/Documents/Visual Studio Projects/Kismon"
python build_windows_installer.py

# Output
dist/Kismon-1.0.3-Setup.exe        ← Distribute this!
dist/Kismon-1.0.3-Portable.zip     ← Or this!
```

## Getting Help

If you have issues:
1. Check you're using MSYS2 MINGW64 (not MSYS)
2. Verify GTK installed: `pkg-config --modversion gtk+-3.0`
3. Test Python can import gi: `python -c "import gi"`
4. Run the test script: `python test_crossplatform.py`

## Success Indicators

You've built successfully when:
- ✓ Script completes without errors
- ✓ `dist/kismon/kismon.exe` exists and runs
- ✓ `dist/Kismon-1.0.3-Setup.exe` exists (if Inno Setup installed)
- ✓ Kismon GUI launches and shows the main window

**Congratulations! You've built a Windows installer for Kismon!** 🎉
