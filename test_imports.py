#!/usr/bin/env python3
"""Test imports for Kismon after recent changes"""

import sys
import traceback

def test_import(module_name):
    try:
        __import__(module_name)
        print(f"OK: {module_name}")
        return True
    except Exception as e:
        print(f"FAILED: {module_name}")
        print(f"  Error: {e}")
        traceback.print_exc()
        return False

print("Testing Kismon imports...")
print("=" * 50)

# Test basic imports
modules = [
    'gi',
    'kismon',
    'kismon.widgets',
    'kismon.widgets.statusbar',
    'kismon.widgets.toolstab',
    'kismon.widgets.loglist',
    'kismon.widgets.filtertab',
    'kismon.widgets.networklist',
    'kismon.widgets.servertab',
    'kismon.gui',
    'kismon.core',
    'kismon.client_rest',
]

failed = []
for mod in modules:
    if not test_import(mod):
        failed.append(mod)

print("=" * 50)
if failed:
    print(f"FAILED modules: {failed}")
    sys.exit(1)
else:
    print("All imports OK!")
    sys.exit(0)
