# Cross-Platform Support Changes

This document summarizes the changes made to make Kismon cross-platform compatible.

## Overview

Kismon has been updated to run on Windows, macOS, and Linux. The Kismet server should still run on Linux, but the Kismon GUI client can now run on any platform and connect to the Kismet server via the REST API.

## Changes Made

### 1. Configuration Directory ([kismon/utils.py](kismon/utils.py))

Added `get_config_dir()` function that returns platform-appropriate configuration directories:
- **Windows**: `%LOCALAPPDATA%\Kismon\` (e.g., `C:\Users\username\AppData\Local\Kismon\`)
- **macOS**: `~/Library/Application Support/Kismon/`
- **Linux/BSD**: `~/.kismon/`

### 2. Core Module ([kismon/core.py](kismon/core.py))

Updated to use the new `get_config_dir()` function instead of hardcoded `~/.kismon/` path.
Changed `os.mkdir()` to `os.makedirs(exist_ok=True)` for better error handling.

### 3. Resource Path Discovery ([kismon/map.py](kismon/map.py))

Updated resource file discovery to be platform-agnostic:
- Still checks `/usr/share/kismon` for system installations (Linux/BSD)
- Falls back to relative path from package location using `os.path.join()` and `os.sep`
- Works correctly on Windows with backslashes and other platforms with forward slashes

### 4. Setup Script ([setup.py](setup.py))

- Updated `platforms` from `'UNIX'` to `['Linux', 'Windows', 'Darwin', 'BSD']`
- Made desktop file installation conditional (Linux/BSD only)
- Added comments explaining platform-specific behavior

### 5. Documentation ([README.md](README.md))

Added installation instructions for:
- Linux (existing instructions updated)
- Windows (with PyGObject installation notes)
- macOS (with Homebrew dependencies)
- Added section about connecting to remote Kismet servers

## Platform-Specific Notes

### Windows
- Config files stored in `%LOCALAPPDATA%\Kismon\`
- Requires PyGObject for GTK3 support
- Desktop file not installed (Windows doesn't use .desktop files)

### macOS
- Config files stored in `~/Library/Application Support/Kismon/`
- Requires GTK3 via Homebrew
- Desktop file not installed

### Linux/BSD
- Config files stored in `~/.kismon/`
- Desktop file installed to `/usr/share/applications/`
- Full system integration

## Testing

On Windows, the following tests pass:
- Platform detection: `platform.system()` returns 'Windows'
- Config directory: Returns `C:\Users\username\AppData\Local\Kismon\`
- Setup.py version: Returns correct version (1.0.3)
- Path handling: Uses correct backslashes on Windows

## Dependencies

All platforms require:
- Python 3
- python3-gi (PyGObject)
- GTK+ 3
- python3-cairo
- python3-simplejson
- gir1.2-osmgpsmap-1.0 (optional, for map features)
- python-kismet-rest (Kismet REST API client)

## Remote Server Configuration

Kismon connects to Kismet servers via REST API. Configure the server URI in Kismon's settings to connect to a remote Kismet instance running on Linux (e.g., `http://192.168.1.100:2501`).
