# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for Kismon Windows executable
Bundles GTK3 and all dependencies from MSYS2
"""

import os
import glob
import shutil

block_cipher = None

# MSYS2 paths
MSYS2_ROOT = 'C:\\msys64\\mingw64'
MSYS2_BIN = os.path.join(MSYS2_ROOT, 'bin')
MSYS2_LIB = os.path.join(MSYS2_ROOT, 'lib')
MSYS2_SHARE = os.path.join(MSYS2_ROOT, 'share')

# Add MSYS2 to PATH
if os.path.exists(MSYS2_BIN):
    os.environ['PATH'] = MSYS2_BIN + os.pathsep + os.environ.get('PATH', '')

# Add MSYS2 Python site-packages to sys.path for gi module discovery
import sys
msys2_site_packages = os.path.join(MSYS2_LIB, 'python3.13', 'site-packages')
if os.path.exists(msys2_site_packages) and msys2_site_packages not in sys.path:
    sys.path.insert(0, msys2_site_packages)

# Set GI_TYPELIB_PATH for analysis phase
gi_typelib_path = os.path.join(MSYS2_LIB, 'girepository-1.0')
if os.path.exists(gi_typelib_path):
    os.environ['GI_TYPELIB_PATH'] = gi_typelib_path

# Collect GTK and related DLLs
def collect_dlls():
    """Collect all required DLLs from MSYS2"""
    dlls = []
    dll_patterns = [
        'libgtk-3-*.dll',
        'libgdk-3-*.dll',
        'libgdk_pixbuf-2.0-*.dll',
        'libgio-2.0-*.dll',
        'libglib-2.0-*.dll',
        'libgmodule-2.0-*.dll',
        'libgobject-2.0-*.dll',
        'libpango-1.0-*.dll',
        'libpangocairo-1.0-*.dll',
        'libpangoft2-1.0-*.dll',
        'libpangowin32-1.0-*.dll',
        'libcairo-*.dll',
        'libcairo-gobject-*.dll',
        'libfontconfig-*.dll',
        'libfreetype-*.dll',
        'libfribidi-*.dll',
        'libharfbuzz-*.dll',
        'libpixman-1-*.dll',
        'libpng*.dll',
        'libjpeg-*.dll',
        'libtiff-*.dll',
        'libwebp-*.dll',
        'libatk-1.0-*.dll',
        'libepoxy-*.dll',
        'libintl-*.dll',
        'libiconv-*.dll',
        'libffi-*.dll',
        'libpcre*.dll',
        'zlib*.dll',
        'libbz2-*.dll',
        'liblzma-*.dll',
        'libexpat-*.dll',
        'libxml2-*.dll',
        'librsvg-2-*.dll',
        'libcroco-*.dll',
        'libbrotli*.dll',
        'libdatrie-*.dll',
        'libthai-*.dll',
        'libgraphite2.dll',
        'libstdc++-*.dll',
        'libgcc_s_seh-*.dll',
        'libwinpthread-*.dll',
        'libosmgpsmap-1.0-*.dll',
        'libsoup-2.4-*.dll',
        'libsqlite3-*.dll',
        'libpsl-*.dll',
        'libidn2-*.dll',
        'libunistring-*.dll',
        'libnghttp2-*.dll',
        'libssh2-*.dll',
        'libssl-*.dll',
        'libcrypto-*.dll',
        'libzstd.dll',
        'libjbig-*.dll',
        'libLerc.dll',
        'libdeflate.dll',
        'libsharpyuv-*.dll',
    ]

    for pattern in dll_patterns:
        for dll in glob.glob(os.path.join(MSYS2_BIN, pattern)):
            dlls.append((dll, '.'))

    return dlls

# Collect GI typelibs
def collect_typelibs():
    """Collect GObject Introspection typelib files"""
    typelibs = []
    typelib_dir = os.path.join(MSYS2_LIB, 'girepository-1.0')
    if os.path.exists(typelib_dir):
        needed_typelibs = [
            'Gtk-3.0', 'Gdk-3.0', 'GdkPixbuf-2.0', 'Gio-2.0', 'GLib-2.0',
            'GObject-2.0', 'Pango-1.0', 'PangoCairo-1.0', 'cairo-1.0',
            'Atk-1.0', 'GModule-2.0', 'OsmGpsMap-1.0', 'Soup-2.4',
            'freetype2-2.0', 'fontconfig-2.0', 'HarfBuzz-0.0',
            'PangoFT2-1.0', 'GdkWin32-3.0', 'win32-1.0',
        ]
        for name in needed_typelibs:
            typelib = os.path.join(typelib_dir, f'{name}.typelib')
            if os.path.exists(typelib):
                typelibs.append((typelib, 'lib/girepository-1.0'))
    return typelibs

# Collect GDK-Pixbuf loaders
def collect_pixbuf_loaders():
    """Collect GDK-Pixbuf loader modules"""
    loaders = []
    loader_dir = os.path.join(MSYS2_LIB, 'gdk-pixbuf-2.0', '2.10.0', 'loaders')
    if os.path.exists(loader_dir):
        for loader in glob.glob(os.path.join(loader_dir, '*.dll')):
            loaders.append((loader, 'lib/gdk-pixbuf-2.0/2.10.0/loaders'))
        # Include loaders.cache
        cache = os.path.join(MSYS2_LIB, 'gdk-pixbuf-2.0', '2.10.0', 'loaders.cache')
        if os.path.exists(cache):
            loaders.append((cache, 'lib/gdk-pixbuf-2.0/2.10.0'))
    return loaders

# Collect GTK theme data
def collect_gtk_data():
    """Collect GTK icons, themes, and schemas"""
    data = []

    # Icons (Adwaita for basic icons)
    icon_dirs = [
        ('share/icons/Adwaita', 'share/icons/Adwaita'),
        ('share/icons/hicolor', 'share/icons/hicolor'),
    ]
    for src_rel, dest in icon_dirs:
        src = os.path.join(MSYS2_ROOT, src_rel)
        if os.path.exists(src):
            for root, dirs, files in os.walk(src):
                for f in files:
                    src_file = os.path.join(root, f)
                    rel_path = os.path.relpath(root, MSYS2_ROOT)
                    data.append((src_file, rel_path))

    # GLib schemas
    schema_dir = os.path.join(MSYS2_SHARE, 'glib-2.0', 'schemas')
    if os.path.exists(schema_dir):
        for schema in glob.glob(os.path.join(schema_dir, '*.compiled')):
            data.append((schema, 'share/glib-2.0/schemas'))
        for schema in glob.glob(os.path.join(schema_dir, '*.xml')):
            data.append((schema, 'share/glib-2.0/schemas'))

    return data

# Build the binaries list
binaries = collect_dlls()

# Build the datas list
datas = [
    ('files/*', 'files'),
    ('README.md', '.'),
    ('COPYING', '.'),
]
datas.extend(collect_typelibs())
datas.extend(collect_pixbuf_loaders())
datas.extend(collect_gtk_data())

a = Analysis(
    ['bin/kismon'],
    pathex=['.'],
    binaries=binaries,
    datas=datas,
    hiddenimports=[
        'gi',
        'gi.repository.Gtk',
        'gi.repository.Gdk',
        'gi.repository.GdkPixbuf',
        'gi.repository.GLib',
        'gi.repository.Gio',
        'gi.repository.GObject',
        'gi.repository.Pango',
        'gi.repository.PangoCairo',
        'gi.repository.Atk',
        'cairo',
        'gi.repository.OsmGpsMap',
        'kismon',
        'kismon.client_rest',
        'kismon.config',
        'kismon.core',
        'kismon.gui',
        'kismon.logger',
        'kismon.map',
        'kismon.networks',
        'kismon.tracks',
        'kismon.utils',
        'kismon.widgets',
        'kismon.widgets.channellist',
        'kismon.widgets.clientlist',
        'kismon.widgets.filterlist',
        'kismon.widgets.filtertab',
        'kismon.widgets.loglist',
        'kismon.widgets.networklist',
        'kismon.widgets.servertab',
        'kismon.widgets.signalgraph',
        'kismon.widgets.sources',
        'kismon.widgets.toolbar',
        'kismon.windows',
        'kismon.windows.channel',
        'kismon.windows.config',
        'kismon.windows.datasources',
        'kismon.windows.map',
        'kismon.windows.signal',
        'requests',
        'urllib3',
        'certifi',
        'charset_normalizer',
        'idna',
    ],
    hookspath=[],
    hooksconfig={
        'gi': {
            'module-versions': {
                'Gtk': '3.0',
                'Gdk': '3.0',
                'OsmGpsMap': '1.0',
            },
        },
    },
    runtime_hooks=['hooks/rthook_gi.py'],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='kismon',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,  # Disable UPX - can cause issues with GTK DLLs
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='files/kismon.ico' if os.path.exists('files/kismon.ico') else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='kismon',
)
