# Kismon Windows Installer - Quick Start Guide

## 🎯 Goal
Create a professional Windows installer for Kismon in ~30 minutes.

## 📋 Checklist

### Prerequisites (15 minutes)
- [ ] Download MSYS2: https://www.msys2.org/
- [ ] Install MSYS2 to `C:\msys64`
- [ ] Download Inno Setup: https://jrsoftware.org/isinfo.php
- [ ] Install Inno Setup

### Setup MSYS2 (10 minutes)
- [ ] Open "MSYS2 MINGW64" from Start Menu
- [ ] Run: `pacman -Syu` (update system)
- [ ] Close and reopen if prompted
- [ ] Run: `pacman -Su` (complete update)
- [ ] Install packages:
  ```bash
  pacman -S mingw-w64-x86_64-gtk3 \
            mingw-w64-x86_64-python \
            mingw-w64-x86_64-python-gobject \
            mingw-w64-x86_64-python-pip
  ```
- [ ] Install PyInstaller: `pip install pyinstaller`

### Build Installer (5 minutes)
- [ ] Navigate to project:
  ```bash
  cd "/c/Users/zx6r1/OneDrive/Documents/Visual Studio Projects/Kismon"
  ```
- [ ] Run build script:
  ```bash
  python build_windows_installer.py
  ```
- [ ] Wait for completion (~3-5 minutes)

### Test Installer (5 minutes)
- [ ] Find installer: `dist/Kismon-1.0.3-Setup.exe`
- [ ] Run installer on test PC
- [ ] Launch Kismon from Start Menu
- [ ] Verify GUI opens

## 🎊 Success!
You now have:
- ✅ `dist/Kismon-1.0.3-Setup.exe` - Windows installer
- ✅ `dist/Kismon-1.0.3-Portable.zip` - Portable version
- ✅ `dist/kismon/kismon.exe` - Standalone executable

## 🚀 Next Steps
1. Test the installer thoroughly
2. Distribute to users
3. Create GitHub release

## ❓ Need Help?
- Check `INSTALLER_README.md` for detailed guide
- Run `python test_crossplatform.py` to diagnose issues
- See `BUILD_INSTALLER.md` for troubleshooting

---

## 📊 Visual Build Flow

```
MSYS2 MINGW64 Terminal
         |
         v
Install Dependencies (GTK, Python, PyInstaller)
         |
         v
Run: python build_windows_installer.py
         |
         +-- PyInstaller bundles app ---> dist/kismon/
         |                                    |
         |                                    +-- kismon.exe
         |                                    +-- GTK DLLs
         |                                    +-- resources
         |
         +-- Create ZIP ---------------> dist/Kismon-Portable.zip
         |
         +-- Inno Setup ---------------> dist/Kismon-Setup.exe
         |
         v
      SUCCESS!
```

## 🔧 One-Command Build (After Setup)

```bash
# From MSYS2 MINGW64:
cd "/c/Users/zx6r1/OneDrive/Documents/Visual Studio Projects/Kismon" && python build_windows_installer.py
```

## 📦 What Gets Bundled

The installer includes:
- Kismon application code
- GTK3 runtime libraries (~50MB)
- Python interpreter (~20MB)
- PyGObject bindings
- Resource files (icons, etc.)
- Documentation

**Total size**: ~90MB (compressed in installer)

## ⚡ Speed Tips

- First build: ~5 minutes
- Subsequent builds: ~2 minutes (use `--skip-pyinstaller` if only updating installer)
- Clean build: Delete `dist/` and `build/` folders first

## 🎓 Learning Path

1. ✅ **You are here**: Build your first installer
2. Read `INSTALLER_README.md` for details
3. Explore `BUILD_INSTALLER.md` for advanced topics
4. Customize `installer.iss` for your needs

---

**Ready? Let's build!** 🚀

Open MSYS2 MINGW64 and follow the checklist above!
