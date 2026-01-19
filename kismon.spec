# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for Kismon Windows executable
"""

import os

block_cipher = None

# Add MSYS2 bin directory to PATH so PyInstaller can find GTK libraries
msys2_bin = 'C:\\msys64\\mingw64\\bin'
if os.path.exists(msys2_bin):
    os.environ['PATH'] = msys2_bin + os.pathsep + os.environ.get('PATH', '')

a = Analysis(
    ['bin/kismon'],
    pathex=['.'],  # Add current directory so kismon module can be found
    binaries=[],
    datas=[
        ('files/*', 'files'),  # Include resource files
        ('README.md', '.'),
        ('COPYING', '.'),
    ],
    hiddenimports=[
        'gi',
        'gi.repository.Gtk',
        'gi.repository.Gdk',
        'gi.repository.GdkPixbuf',
        'gi.repository.GLib',
        'gi.repository.Gio',
        'gi.repository.GObject',
        'gi.repository.Pango',
        'gi.repository.Cairo',
        'cairo',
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
        'kismon.windows',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

# Add OsmGpsMap if available (optional)
try:
    a.hiddenimports.append('gi.repository.OsmGpsMap')
except:
    pass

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
    upx=True,
    console=False,  # Set to True for debugging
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
    upx=True,
    upx_exclude=[],
    name='kismon',
)
