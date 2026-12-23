#!/usr/bin/env python3
"""
Offline Package Builder for Hg-MC-Auto

Creates a portable, offline-installable package for Windows 7 (offline computers).

Usage:
    python package_offline.py [--output OUTPUT_DIR] [--python-version VERSION]

Requirements:
    - Python 3.8.x (for Windows 7 compatibility)
    - Run on internet-connected Windows machine
    - 7-Zip or similar for creating .zip archive

Steps:
    1. Download Python 3.8.10 portable
    2. Create virtual environment
    3. Install Hg-MC-Auto and all dependencies
    4. Package everything into a .zip file
"""

import os
import sys
import urllib.request
import zipfile
import shutil
from pathlib import Path


# Configuration
PYTHON_VERSION = "3.8.10"
PYTHON_URL = f"https://www.python.org/ftp/python/{PYTHON_VERSION}/python-{PYTHON_VERSION}-embed-amd64.zip"
GET_PIP_URL = "https://bootstrap.pypa.io/pip/3.8/get-pip.py"


def download_file(url: str, dest: Path):
    """Download file with progress indicator."""
    print(f"Downloading {url}...")
    urllib.request.urlretrieve(url, dest)
    print(f"  -> Saved to {dest}")


def main():
    # Parse arguments
    import argparse
    parser = argparse.ArgumentParser(description="Build offline Hg-MC-Auto package")
    parser.add_argument("--output", "-o", default=".", help="Output directory")
    parser.add_argument("--python-version", default=PYTHON_VERSION, help="Python version")
    args = parser.parse_args()

    output_dir = Path(args.output).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    package_name = f"Hg-MC-Auto-Portable-Win64"
    package_dir = output_dir / package_name
    python_zip = output_dir / f"python-{args.python_version}-embed-amd64.zip"
    get_pip = output_dir / "get-pip.py"

    print("=" * 60)
    print("Hg-MC-Auto Offline Package Builder")
    print("=" * 60)

    # Step 1: Download Python
    if not python_zip.exists():
        download_file(PYTHON_URL, python_zip)
    else:
        print(f"Python archive already exists: {python_zip}")

    # Step 2: Extract Python
    python_dir = package_dir / "python"
    if not python_dir.exists():
        print(f"\nExtracting Python to {python_dir}...")
        python_dir.mkdir(parents=True)
        with zipfile.ZipFile(python_zip, 'r') as zip_ref:
            zip_ref.extractall(python_dir)
    else:
        print(f"Python already extracted: {python_dir}")

    # Step 3: Download get-pip.py
    if not get_pip.exists():
        download_file(GET_PIP_URL, get_pip)

    # Step 4: Install pip
    print("\nInstalling pip...")
    pip_exe = python_dir / "Scripts" / "pip.exe"
    if not pip_exe.exists():
        result = os.system(f'"{python_dir / "python.exe"}" "{get_pip}"')
        if result != 0:
            print("ERROR: Failed to install pip")
            sys.exit(1)
    else:
        print("pip already installed")

    # Step 5: Create venv
    venv_dir = package_dir / "hg-mc-auto"
    if not venv_dir.exists():
        print("\nCreating virtual environment...")
        result = os.system(f'"{python_dir / "python.exe"}" -m venv "{venv_dir}"')
        if result != 0:
            print("ERROR: Failed to create venv")
            sys.exit(1)
    else:
        print("Virtual environment already exists")

    # Step 6: Install Hg-MC-Auto
    print("\nInstalling Hg-MC-Auto...")
    pip_exe = venv_dir / "Scripts" / "pip.exe"
    result = os.system(f'"{pip_exe}" install --upgrade pip')
    if result != 0:
        print("WARNING: Failed to upgrade pip")
    
    result = os.system(f'"{pip_exe}" install hg-mc-auto')
    if result != 0:
        print("ERROR: Failed to install hg-mc-auto")
        sys.exit(1)

    # Step 7: Create launcher script
    print("\nCreating launcher scripts...")
    
    # Windows batch file
    batch_file = package_dir / "Hg-MC-Auto.bat"
    batch_content = '''@echo off
cd /d "%~dp0"
call python\\python.exe hg-mc-auto\\Scripts\\activate.bat
echo.
echo Hg-MC-Auto activated! Type 'hgmc --help' to get started.
echo.
cmd /k
'''
    batch_file.write_text(batch_content, encoding='utf-8')

    # PowerShell script
    ps1_file = package_dir / "Hg-MC-Auto.ps1"
    ps1_content = '''# Hg-MC-Auto Portable Launcher
$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "Activating Hg-MC-Auto..." -ForegroundColor Green
& "$ScriptDir\\python\\python.exe" "$ScriptDir\\hg-mc-auto\\Scripts\\Activate.ps1"

Write-Host ""
Write-Host "Hg-MC-Auto activated!" -ForegroundColor Green
Write-Host "Type 'hgmc --help' to get started." -ForegroundColor Cyan
Write-Host ""
'''
    ps1_file.write_text(ps1_content, encoding='utf-8')

    # Step 8: Create README
    readme_file = package_dir / "README.txt"
    readme_content = '''Hg-MC-Auto Portable Package for Windows 7 (Offline)
====================================================

REQUIREMENTS:
- Windows 7 or later (64-bit)
- No internet connection required

USAGE:
1. Extract this folder to any location (e.g., D:\\Software\\)
2. Double-click "Hg-MC-Auto.bat" to launch
3. Or run "Hg-MC-Auto.ps1" in PowerShell

COMMANDS:
  hgmc --help              Show help
  hgmc list-elements       List supported elements
  hgmc workflow --element hg   Show Hg workflow
  hgmc run --element hg --task predict   Run prediction

TROUBLESHOOTING:
- If activation fails, run as Administrator
- Make sure the path doesn't contain special characters

VERSION: 0.1.2
'''
    readme_file.write_text(readme_content, encoding='utf-8')

    # Step 9: Create zip archive
    print("\nCreating zip archive...")
    zip_file = output_dir / f"{package_name}.zip"
    if zip_file.exists():
        zip_file.unlink()
    
    with zipfile.ZipFile(zip_file, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(package_dir):
            for file in files:
                file_path = Path(root) / file
                arcname = file_path.relative_to(output_dir)
                # Skip large unnecessary files
                if any(x in str(file_path) for x in ['__pycache__', '.pyc', 'pip-', 'setuptools-']):
                    continue
                zipf.write(file_path, arcname)

    print(f"\n{'=' * 60}")
    print("Package created successfully!")
    print(f"Archive: {zip_file}")
    print(f"Size: {zip_file.stat().st_size / 1024 / 1024:.1f} MB")
    print(f"\nCopy '{zip_file}' to the offline computer and extract.")
    print("=" * 60)


if __name__ == "__main__":
    main()