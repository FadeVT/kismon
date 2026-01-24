"""
Runtime hook for PyGObject (gi) module.
Sets up the GI environment before the application imports gi.
"""
import os
import sys

# Get the base path of the frozen application
if getattr(sys, 'frozen', False):
    base_path = sys._MEIPASS
else:
    base_path = os.path.dirname(os.path.abspath(__file__))

# Set GI_TYPELIB_PATH to find typelib files
typelib_path = os.path.join(base_path, 'lib', 'girepository-1.0')
if os.path.exists(typelib_path):
    os.environ['GI_TYPELIB_PATH'] = typelib_path

# Set XDG_DATA_DIRS for GTK data files
share_path = os.path.join(base_path, 'share')
if os.path.exists(share_path):
    os.environ['XDG_DATA_DIRS'] = share_path

# Set GDK_PIXBUF_MODULE_FILE for pixbuf loaders
pixbuf_loaders = os.path.join(base_path, 'lib', 'gdk-pixbuf-2.0', '2.10.0', 'loaders.cache')
if os.path.exists(pixbuf_loaders):
    os.environ['GDK_PIXBUF_MODULE_FILE'] = pixbuf_loaders

# Add the base path to PATH for DLL loading on Windows
if sys.platform == 'win32':
    os.environ['PATH'] = base_path + os.pathsep + os.environ.get('PATH', '')

    # Also add _internal directory if it exists (PyInstaller 6.x structure)
    internal_path = os.path.join(base_path, '_internal')
    if os.path.exists(internal_path):
        os.environ['PATH'] = internal_path + os.pathsep + os.environ['PATH']

        # Update typelib path for _internal structure
        internal_typelib = os.path.join(internal_path, 'lib', 'girepository-1.0')
        if os.path.exists(internal_typelib):
            os.environ['GI_TYPELIB_PATH'] = internal_typelib
