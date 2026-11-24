@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0qa\windows\Install-GraphwriteRPG.ps1" -SurfaceMode jdr %*
exit /b %errorlevel%
