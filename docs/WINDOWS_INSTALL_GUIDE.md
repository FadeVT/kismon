# Windows Installation Guide for Kismon

## Current Status

✓ Kismon is installed and core functionality works
✗ PyGObject/GTK needs to be installed for GUI functionality

## Option 1: MSYS2 (Recommended - Most Complete)

MSYS2 provides a complete GTK environment for Windows with all dependencies.

### Steps:

1. **Download and Install MSYS2**
   - Download from: https://www.msys2.org/
   - Install to default location (C:\msys64)
   - Run MSYS2 MINGW64 terminal (not MSYS2 MSYS)

2. **Update MSYS2 packages**
   ```bash
   pacman -Syu
   # Close and reopen terminal if prompted
   pacman -Su
   ```

3. **Install GTK3 and Python packages**
   ```bash
   pacman -S mingw-w64-x86_64-gtk3 \
             mingw-w64-x86_64-python \
             mingw-w64-x86_64-python-gobject \
             mingw-w64-x86_64-python-cairo \
             mingw-w64-x86_64-python-pip
   ```

4. **Install Kismon in MSYS2 environment**
   ```bash
   cd "/c/Users/zx6r1/OneDrive/Documents/Visual Studio Projects/Kismon"
   python setup.py install --user
   ```

5. **Install python-kismet-rest**
   ```bash
   pip install kismet-rest
   ```

6. **Run Kismon**
   ```bash
   python -m kismon.core
   ```

## Option 2: Pre-built PyGObject Wheels

Use pre-built wheels from the GNOME project.

### Steps:

1. **Install GTK3 Runtime**
   - Download GTK3 runtime installer from: https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer/releases
   - Run the installer and follow prompts
   - Add GTK bin directory to PATH

2. **Install PyGObject wheel**
   ```bash
   python -m pip install PyGObject
   ```

   If this fails, try downloading pre-built wheels from:
   - https://github.com/pygobject/pygobject/releases

3. **Install other dependencies**
   ```bash
   python -m pip install pycairo
   ```

4. **Install python-kismet-rest**
   ```bash
   python -m pip install kismet-rest
   ```

5. **Run Kismon**
   ```bash
   python -m kismon.core
   ```

## Option 3: Anaconda/Conda (Alternative)

If you use Anaconda, you can install GTK through conda-forge.

### Steps:

1. **Install Anaconda/Miniconda**
   - Download from: https://www.anaconda.com/

2. **Create environment with GTK**
   ```bash
   conda create -n kismon python=3.11
   conda activate kismon
   conda install -c conda-forge gtk3 pygobject
   ```

3. **Install Kismon**
   ```bash
   cd "C:\Users\zx6r1\OneDrive\Documents\Visual Studio Projects\Kismon"
   python setup.py install
   ```

4. **Install python-kismet-rest**
   ```bash
   pip install kismet-rest
   ```

5. **Run Kismon**
   ```bash
   python -m kismon.core
   ```

## Quick Test Without Full Installation

If you want to test without installing GTK, you can verify the REST API client works:

```python
# Test REST client (no GUI needed)
from kismon.client_rest import RestClient

# This will fail to connect but proves imports work
client = RestClient(uri='http://127.0.0.1:2501')
print("REST client created successfully")
```

## Troubleshooting

### Issue: "No module named 'gi'"
**Cause**: PyGObject not installed
**Solution**: Follow one of the installation options above

### Issue: "ImportError: DLL load failed"
**Cause**: GTK runtime not found
**Solution**: Ensure GTK bin directory is in PATH, or use MSYS2 terminal

### Issue: "Failed to load module 'cairo'"
**Cause**: Cairo library missing
**Solution**: Install pycairo: `pip install pycairo`

### Issue: Fonts look wrong
**Cause**: GTK theme not configured
**Solution**: In MSYS2, GTK themes are automatically configured. For other methods, you may need to set GTK_THEME environment variable.

## My Recommendation

For the easiest experience on Windows, I recommend **Option 1 (MSYS2)** because:

1. ✓ All dependencies included and properly configured
2. ✓ Native Windows application (not a VM)
3. ✓ Easy updates via pacman
4. ✓ Well-maintained and widely used
5. ✓ Includes all optional dependencies like OsmGpsMap

## Next Steps

Once you choose an installation method and have GTK installed:

1. Configure your Kismet server connection
2. Test the GUI: `python -m kismon.core`
3. Verify map features work (if OsmGpsMap installed)
4. Connect to your remote Linux Kismet server

## Alternative: Run Without GUI

If you only need to process Kismet data programmatically without the GUI:

```python
from kismon.client_rest import RestClient
from kismon.networks import Networks
import kismon.logger

logger = kismon.logger.get_logger()
networks = Networks(config={}, logger=logger)

# Connect to Kismet server
client = RestClient(uri='http://192.168.1.100:2501')
# Process data...
```

This works without GTK and can be useful for headless processing or automation.
