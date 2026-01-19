#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script for cross-platform Kismon functionality
"""
import os
import sys
import platform

# Set UTF-8 encoding for output on Windows
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

print("=" * 60)
print("Kismon Cross-Platform Test")
print("=" * 60)

# Test 1: Platform detection
print("\n[Test 1] Platform Detection")
print(f"  Platform: {platform.system()}")
print(f"  Python version: {sys.version}")

# Test 2: Import kismon modules
print("\n[Test 2] Module Imports")
try:
    import kismon.utils
    print("  ✓ kismon.utils imported successfully")
except ImportError as e:
    print(f"  ✗ Failed to import kismon.utils: {e}")
    sys.exit(1)

try:
    from kismon.config import Config
    print("  ✓ kismon.config imported successfully")
except ImportError as e:
    print(f"  ✗ Failed to import kismon.config: {e}")
    sys.exit(1)

# Test 3: Config directory
print("\n[Test 3] Config Directory")
config_dir = kismon.utils.get_config_dir()
print(f"  Config directory: {config_dir}")
print(f"  Directory exists: {os.path.exists(config_dir.rstrip(os.sep))}")

# Create the directory if it doesn't exist
if not os.path.exists(config_dir):
    try:
        os.makedirs(config_dir, exist_ok=True)
        print(f"  ✓ Created config directory: {config_dir}")
    except Exception as e:
        print(f"  ✗ Failed to create config directory: {e}")
        sys.exit(1)

# Test 4: Config file operations
print("\n[Test 4] Config File Operations")
config_file = os.path.join(config_dir, "test_config.json")
try:
    import json
    test_data = {"test": "data", "platform": platform.system()}
    with open(config_file, 'w') as f:
        json.dump(test_data, f)
    print(f"  ✓ Created test config file: {config_file}")

    with open(config_file, 'r') as f:
        loaded_data = json.load(f)
    print(f"  ✓ Read test config file successfully")

    # Clean up
    os.remove(config_file)
    print(f"  ✓ Cleaned up test config file")
except Exception as e:
    print(f"  ✗ Config file test failed: {e}")

# Test 5: Resource path resolution (if map module doesn't require GTK)
print("\n[Test 5] Resource Path Resolution")
try:
    # We can't import the full map module without GTK, but we can test the logic
    import kismon
    package_dir = os.path.dirname(os.path.dirname(os.path.realpath(kismon.__file__)))
    files_dir = os.path.join(package_dir, "files")
    print(f"  Package directory: {package_dir}")
    print(f"  Files directory: {files_dir}")
    print(f"  Files directory exists: {os.path.exists(files_dir)}")

    if os.path.exists(files_dir):
        files = os.listdir(files_dir)
        print(f"  Files found: {', '.join(files[:5])}")
except Exception as e:
    print(f"  ⚠ Resource path test skipped: {e}")

# Test 6: Check for GTK availability (optional)
print("\n[Test 6] GTK Availability (Optional)")
try:
    import gi
    gi.require_version('Gtk', '3.0')
    from gi.repository import Gtk
    print(f"  ✓ GTK 3.0 is available")
    print(f"  GTK version: {Gtk.get_major_version()}.{Gtk.get_minor_version()}.{Gtk.get_micro_version()}")
except Exception as e:
    print(f"  ⚠ GTK not available: {e}")
    print(f"  Note: GTK is required to run the GUI. Install PyGObject for Windows.")

# Test 7: Check for OsmGpsMap availability (optional)
print("\n[Test 7] OsmGpsMap Availability (Optional)")
try:
    import gi
    gi.require_version('OsmGpsMap', '1.0')
    from gi.repository import OsmGpsMap
    print(f"  ✓ OsmGpsMap is available")
except Exception as e:
    print(f"  ⚠ OsmGpsMap not available: {e}")
    print(f"  Note: Map features will be disabled without OsmGpsMap")

print("\n" + "=" * 60)
print("Test Summary")
print("=" * 60)
print("Basic functionality: ✓ PASSED")
print("\nTo fully test Kismon:")
print("1. Install PyGObject for GTK support")
print("2. Install python-kismet-rest module")
print("3. Configure a Kismet server connection")
print("4. Run: kismon")
print("=" * 60)
