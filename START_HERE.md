# 🎯 START HERE - Kismon Project Guide

## What is Kismon?

Kismon is a cross-platform GUI client for Kismet (wireless network scanner). It runs on **Windows, macOS, and Linux**, connecting to Kismet servers via REST API.

## 📍 You Are Here

You're looking at the **Kismon source code repository**. This contains everything needed to build and develop Kismon.

## 🚀 Quick Navigation

### If you want to USE Kismon (as an end user)

**Don't use the source code!** Instead:

1. Go to the **Releases** section on GitHub
2. Download one of these:
   - `Kismon-1.0.3-Setup.exe` (Windows installer - recommended)
   - `Kismon-1.0.3-Portable.zip` (portable version)
3. Run it and follow the installation guide

**📖 User Documentation**: [docs/WINDOWS_INSTALL_GUIDE.md](docs/WINDOWS_INSTALL_GUIDE.md)

---

### If you want to BUILD Kismon from source

**You're in the right place!**

1. **Quick overview**: Read [VISUAL_MAP.txt](VISUAL_MAP.txt)
2. **Understand structure**: Read [FOLDER_GUIDE.txt](FOLDER_GUIDE.txt)
3. **Build installer**: Follow [docs/INSTALLER_README.md](docs/INSTALLER_README.md)

**📖 Developer Documentation**: [docs/BUILD_INSTALLER.md](docs/BUILD_INSTALLER.md)

---

### If you want to DEVELOP/CONTRIBUTE to Kismon

**Welcome, developer!**

1. **Project structure**: [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)
2. **Cross-platform details**: [docs/CROSS_PLATFORM_CHANGES.md](docs/CROSS_PLATFORM_CHANGES.md)
3. **Source code**: [kismon/](kismon/) folder

**📖 Technical Documentation**: [docs/](docs/)

---

## 📁 Essential Files for Different Users

### For End Users (Just Want to Run Kismon)
→ Download from Releases, not from source code
→ See: [docs/WINDOWS_INSTALL_GUIDE.md](docs/WINDOWS_INSTALL_GUIDE.md)

### For Builders (Want to Create Installer)
→ [FOLDER_GUIDE.txt](FOLDER_GUIDE.txt) - Find everything quickly
→ [docs/QUICK_START.md](docs/QUICK_START.md) - 30-minute build checklist
→ [docs/INSTALLER_README.md](docs/INSTALLER_README.md) - Step-by-step guide

### For Developers (Want to Modify Code)
→ [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) - Code organization
→ [docs/CROSS_PLATFORM_CHANGES.md](docs/CROSS_PLATFORM_CHANGES.md) - Technical details
→ [kismon/](kismon/) - Source code

### For Contributors (Want to Submit Changes)
→ [README.md](README.md) - Main project info
→ [ORGANIZATION_SUMMARY.md](ORGANIZATION_SUMMARY.md) - How it's organized
→ `.gitignore` - Already configured

---

## 🎯 Common Questions

### "Where are the installers?"

**Location**: `dist/` folder (after building)
- `Kismon-1.0.3-Setup.exe` - Windows installer with wizard
- `Kismon-1.0.3-Portable.zip` - Portable version

**Note**: These are NOT in Git (too large). Build them yourself or download from Releases.

### "Where is the documentation?"

**Location**: `docs/` folder

**Start with**:
- [docs/README.md](docs/README.md) - Documentation index
- [FOLDER_GUIDE.txt](FOLDER_GUIDE.txt) - Quick reference
- [VISUAL_MAP.txt](VISUAL_MAP.txt) - Visual guide

### "How do I run Kismon from source?"

**Windows**:
```
Double-click: run_kismon.bat
```

**Linux/macOS**:
```bash
python3 -m kismon.core
```

### "How do I build the Windows installer?"

See [docs/INSTALLER_README.md](docs/INSTALLER_README.md) for complete guide.

**Quick version**:
1. Install MSYS2
2. Install dependencies
3. Run `build_windows_installer.py`
4. Find installers in `dist/`

### "What should I upload to GitHub?"

Everything **except** `dist/` and `build/` folders!

The `.gitignore` file handles this automatically.

For releases, upload the installers from `dist/` as release assets.

---

## 📊 Project Organization

```
Kismon/
├── kismon/          → Source code (the app itself)
├── docs/            → All documentation
├── dist/            → Built installers (not in Git)
├── bin/             → Executable scripts
├── files/           → Resource files
│
├── FOLDER_GUIDE.txt        → Quick reference (READ THIS FIRST!)
├── VISUAL_MAP.txt          → Visual project map
├── START_HERE.md           → This file
└── README.md               → Main project README
```

---

## ✨ What Makes This Special

This is **cross-platform Kismon**! The original was Linux-only.

**New features**:
- ✅ Runs on Windows, macOS, Linux
- ✅ Professional Windows installer
- ✅ Portable version (no installation)
- ✅ Platform-appropriate config directories
- ✅ Complete map support (OsmGpsMap)

**Documentation**: [docs/CROSS_PLATFORM_CHANGES.md](docs/CROSS_PLATFORM_CHANGES.md)

---

## 🎓 Learning Path

**Complete beginner** → Just want to use Kismon
1. Download installer from Releases
2. Read [docs/WINDOWS_INSTALL_GUIDE.md](docs/WINDOWS_INSTALL_GUIDE.md)
3. Run and connect to Kismet server

**Want to build installer** → Need a custom build
1. Read [FOLDER_GUIDE.txt](FOLDER_GUIDE.txt)
2. Follow [docs/INSTALLER_README.md](docs/INSTALLER_README.md)
3. Run `build_windows_installer.py`

**Want to develop** → Contributing code
1. Read [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)
2. Review [docs/CROSS_PLATFORM_CHANGES.md](docs/CROSS_PLATFORM_CHANGES.md)
3. Make changes, test, submit PR

---

## 📞 Need Help?

1. **Can't find something?** → Read [FOLDER_GUIDE.txt](FOLDER_GUIDE.txt)
2. **Installation issues?** → See [docs/WINDOWS_INSTALL_GUIDE.md](docs/WINDOWS_INSTALL_GUIDE.md)
3. **Build problems?** → Check [docs/BUILD_INSTALLER.md](docs/BUILD_INSTALLER.md)
4. **Still stuck?** → Check GitHub Issues

---

## 🎉 Ready to Go!

**Pick your path**:
- 👤 **User**: Download from Releases
- 🔨 **Builder**: Read [FOLDER_GUIDE.txt](FOLDER_GUIDE.txt)
- 💻 **Developer**: Check [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)

The project is organized and ready for you!

---

*Last updated: January 2026*
*Kismon v1.0.3 - Cross-Platform Release*
