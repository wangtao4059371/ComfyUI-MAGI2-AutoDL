@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
pushd "%~dp0" || exit /b 1
title MAGI-2 Video Studio
set "rc=1"
if /i "%PROCESSOR_ARCHITECTURE%"=="AMD64" goto arch_ok
if /i "%PROCESSOR_ARCHITEW6432%"=="AMD64" goto arch_ok
echo Windows x64 is required.
goto finish

:arch_ok
set "PYTHONUTF8=1"
set "PYTHONNOUSERSITE=1"
set "PYTHONUNBUFFERED=1"
set "PYTHONHOME="
set "PYTHONPATH="
set "VIRTUAL_ENV="
rem Let built-in Windows PowerShell discover its own modules even when called from pwsh.
set "PSModulePath="
set "MAGI_ROOT=%CD%\.magi-win"
if not defined MAGI_DATA set "MAGI_DATA=%CD%\magi-data"
set "UV_PYTHON_INSTALL_DIR=%MAGI_ROOT%\python"
set "UV_CACHE_DIR=%MAGI_ROOT%\cache"
set "UV_NO_CONFIG=1"
set "UV_PYTHON_DOWNLOADS=automatic"
set "UV_HTTP_TIMEOUT=300"
set "UV_LINK_MODE=hardlink"
set "TOOL=%MAGI_ROOT%\uv.exe"
set "PY=%MAGI_ROOT%\venv\Scripts\python.exe"
set "UV_WHEEL_URL=https://files.pythonhosted.org/packages/bf/58/06a44d31faa6c149eb8ff52b5f8788a1a7ab49a99600d648c49c96d0f53d/uv-0.14.0-py3-none-win_amd64.whl"
set "UV_WHEEL_HASH=bf2aa77b0798ddc74520593c4a89f37deca603761eec08a792587a934f42ecb3"
set "UV_BINARY_HASH=6f6a56ca3972fb9cee588969bb47ae8578c8a19e484eb3cb6bea3aeaca8f4646"
if not exist "windows_launcher.py" goto incomplete
if not exist "requirements-win.txt" goto incomplete
if not exist "%MAGI_ROOT%\" mkdir "%MAGI_ROOT%"
if not exist "%MAGI_ROOT%\" goto failed
echo [MAGI-2] Checking the private Python runtime...
rem Verify both the PyPI wheel and its executable. No system installation or policy change.
powershell.exe -NoLogo -NoProfile -NonInteractive -Command ^
 "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue';" ^
 "function Assert-MagiDigest($file, $expected) {" ^
 " $hash=[System.Security.Cryptography.SHA256]::Create(); $stream=[IO.File]::OpenRead($file);" ^
 " try { $actual=[BitConverter]::ToString($hash.ComputeHash($stream)).Replace('-','') } finally { $stream.Dispose(); $hash.Dispose() };" ^
 " if ($actual -ne $expected) {throw ('SHA256 mismatch: '+$file)} };" ^
 "$out=$env:TOOL; $wheel=Join-Path $env:MAGI_ROOT 'uv.whl.part'; $tmp=$out+'.part';" ^
 "if (!(Test-Path -LiteralPath $out)) {" ^
 " [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12;" ^
 " Invoke-WebRequest -UseBasicParsing -Uri $env:UV_WHEEL_URL -OutFile $wheel -TimeoutSec 240;" ^
 " Assert-MagiDigest $wheel $env:UV_WHEEL_HASH;" ^
 " Add-Type -AssemblyName System.IO.Compression.FileSystem; $zip=[IO.Compression.ZipFile]::OpenRead($wheel);" ^
 " try { [IO.Compression.ZipFileExtensions]::ExtractToFile($zip.GetEntry('uv-0.14.0.data/scripts/uv.exe'),$tmp,$true) } finally { $zip.Dispose() };" ^
 " Assert-MagiDigest $tmp $env:UV_BINARY_HASH;" ^
 " [IO.File]::Move($tmp,$out); Remove-Item -LiteralPath $wheel };" ^
 "Assert-MagiDigest $out $env:UV_BINARY_HASH"
if errorlevel 1 goto failed
if exist "%PY%" goto launch
"%TOOL%" venv --no-project --managed-python --python 3.12.16 "%MAGI_ROOT%\venv"
if errorlevel 1 goto failed

:launch
"%PY%" -B -X utf8 "%CD%\windows_launcher.py" %*
set "rc=%ERRORLEVEL%"
goto finish

:incomplete
echo Extract the entire project ZIP first and open Start-Windows.bat in that folder.
goto finish

:failed
echo Setup stopped. Check network access to PyPI and GitHub, disk space, and write access.
echo Use a short local path such as D:\MAGI2. No GPU driver or Windows policy was changed.

:finish
popd
if not defined CI if not defined MAGI_NO_PAUSE if not "%rc%"=="0" pause
exit /b %rc%
