# Testing Guide for Cross-Platform Kismon

## Quick Test (What We Just Did)

Run the automated test script to verify basic cross-platform functionality:

```bash
python test_crossplatform.py
```

This tests:
- ✓ Platform detection
- ✓ Module imports
- ✓ Config directory creation (Windows: `%LOCALAPPDATA%\Kismon\`)
- ✓ Config file read/write operations
- ✓ Resource path resolution
- GTK availability check
- OsmGpsMap availability check

## Full Installation Testing

### Step 1: Install GTK Dependencies (Windows)

To fully test the GUI, you need PyGObject for Windows:

1. Download and install PyGObject from: https://pygobject.readthedocs.io/en/latest/getting_started.html#windows

   Or use the MSYS2 method:
   ```bash
   # Install MSYS2 first from https://www.msys2.org/
   # Then in MSYS2 terminal:
   pacman -S mingw-w64-x86_64-gtk3 mingw-w64-x86_64-python3-gobject
   ```

2. Install the python-kismet-rest module:
   ```bash
   pip install kismet-rest
   ```

   Or manually:
   ```bash
   git clone https://github.com/kismetwireless/python-kismet-rest.git
   cd python-kismet-rest
   python setup.py install
   ```

### Step 2: Install Kismon

```bash
cd "c:\Users\zx6r1\OneDrive\Documents\Visual Studio Projects\Kismon"
python setup.py install --user
```

Or for development:
```bash
python setup.py develop --user
```

### Step 3: Run Kismon

```bash
kismon
```

Or if the script isn't in your PATH:
```bash
python -m kismon.core
```

## Testing Checklist

### Basic Functionality Tests

- [ ] **Config directory created**
  - Windows: `%LOCALAPPDATA%\Kismon\` (e.g., `C:\Users\username\AppData\Local\Kismon\`)
  - macOS: `~/Library/Application Support/Kismon/`
  - Linux: `~/.kismon/`

- [ ] **Application launches without errors**
  - Run `kismon` or `python -m kismon.core`
  - Main window appears

- [ ] **Config file created**
  - Check for `kismon.conf` in config directory
  - File should be valid JSON

- [ ] **Resource files loaded**
  - Map position marker icon loads
  - No error messages about missing files

### Server Connection Tests

- [ ] **Configure remote Kismet server**
  1. Click on "Server" tab
  2. Enter server URI (e.g., `http://192.168.1.100:2501`)
  3. Enter credentials if required
  4. Click "Connect"

- [ ] **Connection successful**
  - Status shows "Connected"
  - Server information displayed
  - No connection errors in log

- [ ] **Data reception**
  - Network list populates
  - GPS coordinates update (if available)
  - Map updates (if OsmGpsMap installed)

### Map Tests (if OsmGpsMap available)

- [ ] **Map displays**
  - Map widget visible
  - Can zoom in/out
  - Can pan around

- [ ] **Network markers**
  - Networks appear as colored markers
  - Colors indicate encryption type
  - Markers update as new networks discovered

### Cross-Platform Specific Tests

#### Windows-Specific
- [ ] Config in `%LOCALAPPDATA%\Kismon\`
- [ ] Application runs without admin privileges
- [ ] Backslash path separators work correctly

#### macOS-Specific (if testing on Mac)
- [ ] Config in `~/Library/Application Support/Kismon/`
- [ ] GTK theme renders correctly
- [ ] Application bundle works (if created)

#### Linux-Specific
- [ ] Config in `~/.kismon/`
- [ ] Desktop file installed to `/usr/share/applications/`
- [ ] Icon appears in application menu

## Manual Testing Without GTK

If you don't have GTK installed, you can test individual modules:

```python
# Test config handling
from kismon.config import Config
import kismon.logger
logger = kismon.logger.get_logger()

from kismon.utils import get_config_dir
config_dir = get_config_dir()
config_file = config_dir + "test.conf"

config = Config(config_file, logger)
config.read()
print("Config loaded:", config.config)
config.write()
print("Config saved to:", config_file)
```

```python
# Test platform detection
from kismon.utils import get_config_dir
import platform

print(f"Platform: {platform.system()}")
print(f"Config directory: {get_config_dir()}")
```

## Troubleshooting

### Issue: "No module named 'gi'"
**Solution**: Install PyGObject for your platform (see Step 1 above)

### Issue: "Map disabled" message
**Solution**: Install OsmGpsMap (optional, map features will be unavailable without it)

### Issue: Can't connect to Kismet server
**Solution**:
- Ensure Kismet server is running on the remote machine
- Check firewall settings (port 2501 must be accessible)
- Verify server URI is correct
- Check credentials if authentication is enabled

### Issue: Config directory not created
**Solution**: Check permissions for the config directory location

## Current Test Results (Windows)

✓ Platform detection: Windows
✓ Config directory: `C:\Users\zx6r1\AppData\Local\Kismon\`
✓ Config file operations: Working
✓ Resource path resolution: Working
⚠ GTK: Not installed (required for GUI)
⚠ OsmGpsMap: Not installed (optional for map)

## Next Steps

To fully test the GUI on Windows:

1. **Install PyGObject** following the Windows installation guide
2. **Install python-kismet-rest**: `pip install kismet-rest`
3. **Set up a Kismet server** on a Linux machine
4. **Run Kismon** and connect to the remote server
5. **Verify** all features work as expected

## Automated Testing

For continuous testing, you can run:

```bash
# Basic functionality test
python test_crossplatform.py

# Python unit tests (if available)
python -m unittest discover -v

# Test import of all modules
python -c "from kismon import *"
```
