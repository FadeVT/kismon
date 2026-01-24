"""
Runtime hook for PyGObject (gi) module.
Sets up the GI environment before the application imports gi.

This hook runs before any imports in the main application.
"""
import os
import sys

def setup_gi_environment():
    """Configure environment for GObject Introspection in frozen app."""

    # Get the base path of the frozen application
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))

    # For Windows, ensure DLLs can be found
    if sys.platform == 'win32':
        # Add base path to PATH for DLL resolution
        os.environ['PATH'] = base_path + os.pathsep + os.environ.get('PATH', '')

        # Use os.add_dll_directory on Python 3.8+ for better DLL search
        if hasattr(os, 'add_dll_directory'):
            try:
                os.add_dll_directory(base_path)
            except OSError:
                pass

    # Set GI_TYPELIB_PATH to find typelib files
    typelib_path = os.path.join(base_path, 'lib', 'girepository-1.0')
    if os.path.exists(typelib_path):
        os.environ['GI_TYPELIB_PATH'] = typelib_path

    # Set XDG_DATA_DIRS for GTK data files (icons, themes, schemas)
    share_path = os.path.join(base_path, 'share')
    if os.path.exists(share_path):
        os.environ['XDG_DATA_DIRS'] = share_path

    # Set GDK_PIXBUF_MODULE_FILE for pixbuf loaders
    pixbuf_loaders = os.path.join(base_path, 'lib', 'gdk-pixbuf-2.0', '2.10.0', 'loaders.cache')
    if os.path.exists(pixbuf_loaders):
        os.environ['GDK_PIXBUF_MODULE_FILE'] = pixbuf_loaders

    # Set GTK_DATA_PREFIX for GTK to find its data files
    os.environ['GTK_DATA_PREFIX'] = base_path

# Run setup immediately when hook is loaded
setup_gi_environment()
