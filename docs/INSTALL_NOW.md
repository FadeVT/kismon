# Quick Start: Install GTK and Run Kismon NOW

## Status Check
- ✓ Python 3.14 installed
- ✓ Kismon installed (development mode)
- ✓ Core functionality tested
- ✗ GTK/PyGObject needed for GUI

## Fastest Method: MSYS2 (Recommended)

### Step 1: Download MSYS2
**Direct Download**: https://github.com/msys2/msys2-installer/releases/latest/download/msys2-x86_64-latest.exe

### Step 2: Install MSYS2
1. Run the installer
2. Use default installation path: `C:\msys64`
3. Click through the installer
4. **Check "Run MSYS2 now"** at the end

### Step 3: Update MSYS2 (in MSYS2 terminal that opened)
```bash
pacman -Syu
```
- If prompted to close terminal, close it and reopen "MSYS2 MINGW64" from Start Menu
- Run update again:
```bash
pacman -Su
```

### Step 4: Install GTK and Python (in MSYS2 MINGW64 terminal)
```bash
pacman -S mingw-w64-x86_64-gtk3 mingw-w64-x86_64-python mingw-w64-x86_64-python-gobject mingw-w64-x86_64-python-cairo mingw-w64-x86_64-python-pip
```

Type `y` when prompted to proceed.

### Step 5: Navigate to Kismon directory
```bash
cd "/c/Users/zx6r1/OneDrive/Documents/Visual Studio Projects/Kismon"
```

### Step 6: Install Kismon dependencies
```bash
# Install kismet REST API client
pip install kismet-rest

# Or install from source
git clone https://github.com/kismetwireless/python-kismet-rest.git /tmp/python-kismet-rest
cd /tmp/python-kismet-rest
python setup.py install --user
cd "/c/Users/zx6r1/OneDrive/Documents/Visual Studio Projects/Kismon"
```

### Step 7: Install Kismon
```bash
python setup.py install --user
```

### Step 8: Run the test script
```bash
python test_crossplatform.py
```

This should now show GTK as available!

### Step 9: Launch Kismon GUI
```bash
python -m kismon.core
```

🎉 **Kismon should launch!**

---

## Alternative: Try GTK Runtime Installer (Simpler but may have issues)

### Step 1: Download GTK Runtime
**Direct Download**: https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer/releases/latest

Download: `gtk3-runtime-x.x.x-x86_64.exe`

### Step 2: Install GTK Runtime
1. Run the installer
2. **Check all components** during installation
3. **Check "Add to PATH"** if prompted
4. Complete installation

### Step 3: Close and reopen your terminal
This ensures PATH changes take effect.

### Step 4: Install PyGObject
```powershell
python -m pip install PyGObject pycairo
```

### Step 5: Install kismet-rest
```powershell
python -m pip install kismet-rest
```

### Step 6: Test
```powershell
cd "C:\Users\zx6r1\OneDrive\Documents\Visual Studio Projects\Kismon"
python test_crossplatform.py
```

### Step 7: Run Kismon
```powershell
python -m kismon.core
```

---

## Troubleshooting

### If MSYS2 method fails to find python
Make sure you're using **MSYS2 MINGW64** terminal, not "MSYS2 MSYS" or "MSYS2 UCRT64"

### If GTK Runtime method fails with DLL errors
The GTK Runtime method sometimes has PATH issues. MSYS2 is more reliable.

### If you get "No module named 'gi'" after installing
- **MSYS2**: Make sure you're in the MINGW64 terminal
- **GTK Runtime**: Restart your terminal/computer to reload PATH

---

## Quick Commands Reference

### After MSYS2 is set up:
```bash
# Open MSYS2 MINGW64 terminal and run:
cd "/c/Users/zx6r1/OneDrive/Documents/Visual Studio Projects/Kismon"
python -m kismon.core
```

### To configure Kismet server:
Once Kismon launches:
1. Click the "Server" tab
2. Enter your Kismet server address (e.g., `http://192.168.1.100:2501`)
3. Enter credentials if needed
4. Click "Connect"

---

## What You'll See When It Works

1. Kismon window opens
2. Menu bar with File, View, Tools
3. Server configuration tab
4. Network list (empty until connected to Kismet)
5. Map view (if OsmGpsMap is available)
6. Status bar at bottom

---

## Time Estimate

- MSYS2 download + install: ~5 minutes
- Package installation: ~5-10 minutes
- Testing: ~1 minute

**Total: ~15 minutes to have Kismon running with full GUI**

---

## Need Help?

Run the test script at any point to check what's working:
```bash
python test_crossplatform.py
```

This will tell you exactly what's installed and what's missing.
