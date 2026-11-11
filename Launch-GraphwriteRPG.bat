@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0qa\windows\Launch-GraphwriteRPG.ps1" -SurfaceMode jdr %*
exit /b %errorlevel%
