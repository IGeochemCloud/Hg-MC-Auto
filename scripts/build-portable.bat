@echo off
REM ============================================================
REM Hg-MC-Auto Offline Package Builder for Windows 7/10
REM ============================================================
REM 
REM Instructions:
REM 1. Run this script on a Windows computer (internet not required)
REM 2. It will create a portable Hg-MC-Auto package
REM 3. Copy the output folder to offline computer if needed
REM
REM Requirements:
REM - Windows 7 or later (64-bit)
REM - ~500 MB disk space
REM ============================================================

setlocal enabledelayedexpansion

set "PYTHON_VERSION=3.8.10"
set "PACKAGE_NAME=Hg-MC-Auto-Portable-Win64"
set "WHEELS_DIR=%~dp0wheels"
set "PYTHON_ZIP=%~dp0python-3.8.10-embed-amd64.zip"
set "SCRIPT_DIR=%~dp0"
set "SOURCE_ROOT=%SCRIPT_DIR%.."
if not exist "%SOURCE_ROOT%\src" set "SOURCE_ROOT=%SCRIPT_DIR%"
set "PACKAGE_DIR=%SCRIPT_DIR%%PACKAGE_NAME%"
set "GET_PIP=%SCRIPT_DIR%get-pip.py"

REM Check for required files
if not exist "%PYTHON_ZIP%" (
    echo ERROR: python-embed.zip not found in %SCRIPT_DIR%
    echo Please download from:
    echo https://www.python.org/ftp/python/3.8.10/python-3.8.10-embed-amd64.zip
    pause
    exit /b 1
)

if not exist "%GET_PIP%" (
    echo ERROR: get-pip.py not found in %SCRIPT_DIR%
    echo Please download from:
    echo https://bootstrap.pypa.io/pip/3.8/get-pip.py
    pause
    exit /b 1
)

REM Create package directory
if exist "%PACKAGE_DIR%" (
    echo Package directory already exists: %PACKAGE_DIR%
    set /p CONTINUE="Re-create? (y/n): "
    if /i not "!CONTINUE!"=="y" goto :end
    rmdir /s /q "%PACKAGE_DIR%"
)

mkdir "%PACKAGE_DIR%"
mkdir "%PACKAGE_DIR%\python"
mkdir "%PACKAGE_DIR%\Scripts"
mkdir "%PACKAGE_DIR%\results"

echo.
echo Step 0: Copying Hg-MC-Auto workflow files and models...
echo.
xcopy "%SOURCE_ROOT%\src" "%PACKAGE_DIR%\src" /E /I /Y >nul
if errorlevel 1 (
    echo ERROR: Failed to copy workflow scripts from the repository src folder.
    pause
    exit /b 1
)
if exist "%SOURCE_ROOT%\model" (
    xcopy "%SOURCE_ROOT%\model" "%PACKAGE_DIR%\model" /E /I /Y >nul
)
if exist "%SOURCE_ROOT%\software_profiles" (
    xcopy "%SOURCE_ROOT%\software_profiles" "%PACKAGE_DIR%\software_profiles" /E /I /Y >nul
)
if exist "%SOURCE_ROOT%\custom_ranges_config.json" (
    copy /Y "%SOURCE_ROOT%\custom_ranges_config.json" "%PACKAGE_DIR%\custom_ranges_config.json" >nul
)

echo.
echo Step 1: Extracting Python %PYTHON_VERSION%...
echo.

powershell -Command "Expand-Archive -Path '%PYTHON_ZIP%' -DestinationPath '%PACKAGE_DIR%\python' -Force"

REM Enable site module by modifying python38._pth
echo.
echo Step 2: Enabling site module...
echo.
(
echo python38.zip
echo .
echo Lib
echo Lib/site-packages
echo import site
) > "%PACKAGE_DIR%\python\python38._pth"

REM Copy get-pip.py
echo.
echo Step 3: Installing pip...
echo.
copy "%GET_PIP%" "%PACKAGE_DIR%\get-pip.py" >nul
"%PACKAGE_DIR%\python\python.exe" "%PACKAGE_DIR%\get-pip.py" --no-index --find-links "%WHEELS_DIR%"

if errorlevel 1 (
    echo WARNING: pip installation may have had issues, continuing...
)

echo.
echo Step 4: Installing Hg-MC-Auto directly (no venv)...
echo.

REM Install Hg-MC-Auto from local wheels (offline)
set "WHEELS_DIR=%SCRIPT_DIR%wheels"
if not exist "%WHEELS_DIR%" (
    echo ERROR: wheels folder not found in %SCRIPT_DIR%
    pause
    exit /b 1
)
"%PACKAGE_DIR%\python\python.exe" -m pip install --no-index --find-links "%WHEELS_DIR%" --target "%PACKAGE_DIR%\python\Lib\site-packages" --no-warn-script-location "hg-mc-auto[ml,desktop]"

if errorlevel 1 (
    echo.
    echo ERROR: Failed to install Hg-MC-Auto
    pause
    exit /b 1
)

echo.
echo Step 5: Creating launcher scripts...
echo.

REM Create batch launcher that sets PYTHONPATH
(
echo @echo off
echo cd /d "%%~dp0"
echo set "PYTHONPATH=%%~dp0;%%~dp0python\Lib\site-packages;%%~dp0python\Lib;%%~dp0python;%%PYTHONPATH%%"
echo set "PATH=%%~dp0python;%%~dp0python\Scripts;%%PATH%%"
echo %%~dp0python\python.exe -m hg_mc_auto.cli %*
) > "%PACKAGE_DIR%\Hg-MC-Auto.bat"

REM Create Scripts folder with hgmc.exe launcher
(
echo @echo off
echo cd /d "%%~dp0.."
echo set "PYTHONPATH=%%~dp0..;%%~dp0..\python\Lib\site-packages;%%~dp0..\python\Lib;%%~dp0..\python;%%PYTHONPATH%%"
echo %%~dp0..\python\python.exe -m hg_mc_auto.cli %*
) > "%PACKAGE_DIR%\Scripts\hgmc.bat"

(
echo @echo off
echo cd /d "%%~dp0.."
echo set "PYTHONPATH=%%~dp0..;%%~dp0..\python\Lib\site-packages;%%~dp0..\python\Lib;%%~dp0..\python;%%PYTHONPATH%%"
echo %%~dp0..\python\python.exe -m hg_mc_auto.cli %*
) > "%PACKAGE_DIR%\Scripts\hg-mc-auto.bat"

REM Create README
(
echo Hg-MC-Auto Portable Package for Windows 7/10 (Offline)
echo ====================================================
echo.
echo REQUIREMENTS:
echo - Windows 7 or later (64-bit)
echo - No internet connection required
echo.
echo USAGE:
echo 1. Extract this folder to any location
echo 2. Double-click "Hg-MC-Auto.bat" to launch
echo.
echo COMMANDS:
echo   Hg-MC-Auto.bat --help              Show help
echo   Scripts\hgmc.bat list-elements     List supported elements
echo   Scripts\hgmc.bat workflow --element hg   Show Hg workflow
echo.
echo VERSION: 0.1.2
) > "%PACKAGE_DIR%\README.txt"

REM Clean up temporary files
del "%PACKAGE_DIR%\get-pip.py" 2>nul

echo.
echo ============================================================
echo Package created successfully!
echo.
echo Location: %PACKAGE_DIR%
echo.
echo Next steps:
echo 1. Copy the "%PACKAGE_NAME%" folder to offline computer
echo 2. Run "Hg-MC-Auto.bat" on the offline computer
echo ============================================================

:end
pause