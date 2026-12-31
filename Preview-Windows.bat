@echo off
setlocal EnableExtensions DisableDelayedExpansion
call "%~dp0Start-Windows.bat" --preview
exit /b %ERRORLEVEL%
