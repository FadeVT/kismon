#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Windows Installer Build Script for Kismon

This script automates the process of building a Windows installer for Kismon.

Requirements:
1. MSYS2 with GTK3 and Python installed
2. PyInstaller: pip install pyinstaller
3. Inno Setup 6: https://jrsoftware.org/isinfo.php

Usage:
    python build_windows_installer.py [--skip-pyinstaller] [--skip-inno]
"""

import os
import sys
import shutil
import subprocess
import argparse
from pathlib import Path

# Add kismon to path so we can import the version
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kismon.utils import get_version

VERSION = get_version()

# Set UTF-8 encoding for output on Windows
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

class Colors:
    """ANSI color codes for terminal output"""
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

def print_step(message):
    """Print a step message"""
    print(f"\n{Colors.BOLD}{Colors.BLUE}▶ {message}{Colors.RESET}")

def print_success(message):
    """Print a success message"""
    print(f"{Colors.GREEN}✓ {message}{Colors.RESET}")

def print_warning(message):
    """Print a warning message"""
    print(f"{Colors.YELLOW}⚠ {message}{Colors.RESET}")

def print_error(message):
    """Print an error message"""
    print(f"{Colors.RED}✗ {message}{Colors.RESET}")

def check_requirements():
    """Check if all required tools are installed"""
    print_step("Checking requirements...")

    errors = []

    # Check Python
    if sys.version_info < (3, 7):
        errors.append("Python 3.7+ is required")
    else:
        print_success(f"Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")

    # Check PyInstaller
    try:
        import PyInstaller
        print_success(f"PyInstaller {PyInstaller.__version__}")
    except ImportError:
        errors.append("PyInstaller not found. Install with: pip install pyinstaller")

    # Check for GTK (in MSYS2)
    gtk_paths = [
        'C:\\msys64\\mingw64\\bin\\libgtk-3-0.dll',
        'C:\\msys64\\mingw32\\bin\\libgtk-3-0.dll',
    ]
    gtk_found = any(os.path.exists(p) for p in gtk_paths)
    if gtk_found:
        print_success("GTK3 found in MSYS2")
    else:
        print_warning("GTK3 not found in MSYS2. Make sure you're running this from MSYS2 MINGW64 environment")

    # Check for Inno Setup (optional)
    inno_paths = [
        'C:\\Program Files (x86)\\Inno Setup 6\\ISCC.exe',
        'C:\\Program Files\\Inno Setup 6\\ISCC.exe',
    ]
    inno_found = any(os.path.exists(p) for p in inno_paths)
    if inno_found:
        print_success("Inno Setup found")
    else:
        print_warning("Inno Setup not found. Download from: https://jrsoftware.org/isinfo.php")

    if errors:
        print_error("Requirements check failed:")
        for error in errors:
            print(f"  • {error}")
        return False

    return True

def clean_build_dirs():
    """Clean previous build directories"""
    print_step("Cleaning previous build directories...")

    dirs_to_clean = ['build', 'dist']
    for dir_name in dirs_to_clean:
        if os.path.exists(dir_name):
            print(f"  Removing {dir_name}/")
            shutil.rmtree(dir_name)

    print_success("Build directories cleaned")

def build_with_pyinstaller():
    """Build executable with PyInstaller"""
    print_step("Building executable with PyInstaller...")

    try:
        subprocess.run(
            ['pyinstaller', '--clean', '--noconfirm', 'kismon.spec'],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        print_success("PyInstaller build completed")
        return True
    except subprocess.CalledProcessError as e:
        print_error(f"PyInstaller build failed: {e}")
        if e.stdout:
            print("STDOUT:", e.stdout)
        if e.stderr:
            print("STDERR:", e.stderr)
        return False
    except FileNotFoundError:
        print_error("PyInstaller not found. Install with: pip install pyinstaller")
        return False

def build_installer():
    """Build installer with Inno Setup"""
    print_step("Building installer with Inno Setup...")

    # Find Inno Setup
    inno_paths = [
        'C:\\Program Files (x86)\\Inno Setup 6\\ISCC.exe',
        'C:\\Program Files\\Inno Setup 6\\ISCC.exe',
    ]

    iscc_exe = None
    for path in inno_paths:
        if os.path.exists(path):
            iscc_exe = path
            break

    if not iscc_exe:
        print_warning("Inno Setup not found. Skipping installer creation.")
        print("  Download from: https://jrsoftware.org/isinfo.php")
        return False

    # Check if PyInstaller output exists
    if not os.path.exists('dist\\kismon\\kismon.exe'):
        print_error("PyInstaller output not found. Run PyInstaller build first.")
        return False

    try:
        subprocess.run(
            [iscc_exe, 'installer.iss'],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        print_success("Inno Setup installer created")

        # Find the output installer
        installer_file = Path(f'dist/Install-Kismon-{VERSION}.exe')
        if installer_file.exists():
            print_success(f"Installer created: {installer_file}")

        return True
    except subprocess.CalledProcessError as e:
        print_error(f"Inno Setup build failed: {e}")
        if e.stdout:
            print("STDOUT:", e.stdout)
        if e.stderr:
            print("STDERR:", e.stderr)
        return False

def create_portable_zip():
    """Create a portable ZIP distribution"""
    print_step("Creating portable ZIP distribution...")

    if not os.path.exists('dist\\kismon'):
        print_error("PyInstaller output not found. Run PyInstaller build first.")
        return False

    try:
        import zipfile

        zip_path = f'dist\\Kismon-{VERSION}-Portable.zip'
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, files in os.walk('dist\\kismon'):
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, 'dist')
                    zipf.write(file_path, arcname)

        print_success(f"Portable ZIP created: {zip_path}")
        return True
    except Exception as e:
        print_error(f"Failed to create ZIP: {e}")
        return False

def main():
    """Main build process"""
    parser = argparse.ArgumentParser(description='Build Kismon Windows installer')
    parser.add_argument('--skip-pyinstaller', action='store_true',
                        help='Skip PyInstaller build (use existing build)')
    parser.add_argument('--skip-inno', action='store_true',
                        help='Skip Inno Setup installer creation')
    parser.add_argument('--portable-only', action='store_true',
                        help='Only create portable ZIP (skip installer)')
    args = parser.parse_args()

    print("=" * 60)
    print(f"{Colors.BOLD}Kismon Windows Installer Build Script v{VERSION}{Colors.RESET}")
    print("=" * 60)

    # Check requirements
    if not check_requirements():
        print_error("\nBuild cannot continue due to missing requirements.")
        return 1

    # Clean build directories
    if not args.skip_pyinstaller:
        clean_build_dirs()

    # Build with PyInstaller
    if not args.skip_pyinstaller:
        if not build_with_pyinstaller():
            print_error("\nBuild failed at PyInstaller stage.")
            return 1
    else:
        print_warning("Skipping PyInstaller build (using existing build)")

    # Create portable ZIP
    if args.portable_only or not args.skip_inno:
        create_portable_zip()

    # Build installer
    if not args.skip_inno and not args.portable_only:
        build_installer()

    # Summary
    print("\n" + "=" * 60)
    print(f"{Colors.BOLD}Build Summary{Colors.RESET}")
    print("=" * 60)

    if os.path.exists('dist\\kismon\\kismon.exe'):
        print_success("Executable: dist\\kismon\\kismon.exe")

    zip_files = list(Path('dist').glob('Kismon-*-Portable.zip'))
    if zip_files:
        print_success(f"Portable ZIP: {zip_files[0]}")

    installer_files = list(Path('dist').glob('Install-Kismon-*.exe'))
    if installer_files:
        print_success(f"Installer: {installer_files[0]}")

    print("\n" + "=" * 60)
    print(f"{Colors.GREEN}Build completed successfully!{Colors.RESET}")
    print("=" * 60)

    return 0

if __name__ == '__main__':
    sys.exit(main())
