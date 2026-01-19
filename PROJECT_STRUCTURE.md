# Kismon Project Structure

## Overview

```
Kismon/
├── kismon/                      # Main application package
│   ├── __init__.py
│   ├── core.py                  # Application entry point
│   ├── gui.py                   # Main GUI window
│   ├── map.py                   # Map functionality
│   ├── networks.py              # Network data management
│   ├── config.py                # Configuration handling
│   ├── client_rest.py           # Kismet REST API client
│   ├── tracks.py                # GPS track management
│   ├── logger.py                # Logging utilities
│   ├── utils.py                 # Utility functions
│   ├── widgets/                 # GUI widgets
│   │   ├── filtertab.py
│   │   ├── loglist.py
│   │   ├── networklist.py
│   │   └── servertab.py
│   └── windows/                 # Dialog windows
│       ├── channel.py
│       ├── config.py
│       ├── datasources.py
│       ├── fileimport.py
│       ├── map.py
│       ├── signal.py
│       └── template.py
│
├── bin/                         # Executable scripts
│   └── kismon                   # Main executable
│
├── files/                       # Resource files
│   └── kismon.desktop           # Linux desktop entry
│
├── docs/                        # Documentation
│   ├── README.md                # Documentation index
│   ├── WINDOWS_INSTALL_GUIDE.md
│   ├── INSTALL_NOW.md
│   ├── BUILD_INSTALLER.md
│   ├── INSTALLER_README.md
│   ├── QUICK_START.md
│   ├── TESTING.md
│   ├── CROSS_PLATFORM_CHANGES.md
│   ├── BUILD_SUCCESS.md
│   └── PROJECT_SUMMARY.md
│
├── debian/                      # Debian packaging files
│
├── build_windows_installer.py  # Windows installer build script
├── build_installer.bat          # Windows batch wrapper
├── run_kismon.bat               # Launch script for Windows
├── test_gui.bat                 # GUI test script
├── test_crossplatform.py        # Cross-platform test suite
│
├── kismon.spec                  # PyInstaller configuration
├── installer.iss                # Inno Setup installer script
│
├── setup.py                     # Python package setup
├── Makefile                     # Build automation
├── .gitignore                   # Git ignore patterns
│
├── README.md                    # Main project README
├── COPYING                      # BSD License
└── PROJECT_STRUCTURE.md         # This file

# Build Outputs (not in Git)

dist/                            # Build outputs (ignored by Git)
├── kismon/                      # Standalone executable folder
│   ├── kismon.exe               # Windows executable
│   └── _internal/               # Dependencies
├── Kismon-1.0.3-Portable.zip    # Portable distribution (52 MB)
└── Kismon-1.0.3-Setup.exe       # Windows installer (38 MB)

build/                           # Build artifacts (ignored by Git)
```

## Key Files

### For Users

| File | Purpose |
|------|---------|
| `README.md` | Main project information |
| `docs/` | All documentation |
| `dist/Kismon-Setup.exe` | Windows installer |
| `dist/Kismon-Portable.zip` | Portable version |

### For Developers

| File | Purpose |
|------|---------|
| `setup.py` | Python package configuration |
| `kismon.spec` | PyInstaller bundling configuration |
| `installer.iss` | Inno Setup installer script |
| `build_windows_installer.py` | Automated build script |
| `test_crossplatform.py` | Test suite |

### Build Scripts

| Script | Platform | Purpose |
|--------|----------|---------|
| `build_windows_installer.py` | Windows | Build complete installer |
| `build_installer.bat` | Windows | Batch wrapper for build script |
| `run_kismon.bat` | Windows | Launch Kismon GUI |
| `test_gui.bat` | Windows | Test GUI with error output |
| `Makefile` | Linux | Build and install |

## Configuration Locations

Kismon stores configuration in platform-appropriate locations:

- **Windows**: `%LOCALAPPDATA%\Kismon\` (e.g., `C:\Users\username\AppData\Local\Kismon\`)
- **macOS**: `~/Library/Application Support/Kismon/`
- **Linux/BSD**: `~/.kismon/`

## Development Workflow

1. **Make changes** to source files in `kismon/`
2. **Test locally**: `python -m kismon.core`
3. **Run tests**: `python test_crossplatform.py`
4. **Build installer**: `python build_windows_installer.py`
5. **Test installer**: Run `dist/Kismon-Setup.exe`
6. **Commit changes**: Git will ignore `dist/` and `build/`

## Distribution Files

Only these files are distributed to users:

- `dist/Kismon-1.0.3-Setup.exe` - For Windows users (recommended)
- `dist/Kismon-1.0.3-Portable.zip` - For portable/USB use

All other files are for development and are not needed by end users.
