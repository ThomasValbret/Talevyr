@echo off
setlocal
set "ROOT=%~dp0"
if exist "%ROOT%.venv\Scripts\pythonw.exe" (
  "%ROOT%.venv\Scripts\pythonw.exe" "%ROOT%GraphwriteRPGLauncher.pyw" %*
  exit /b %errorlevel%
)
where pyw >nul 2>nul
if %errorlevel%==0 (
  pyw "%ROOT%GraphwriteRPGLauncher.pyw" %*
  exit /b %errorlevel%
)
where pythonw >nul 2>nul
if %errorlevel%==0 (
  pythonw "%ROOT%GraphwriteRPGLauncher.pyw" %*
  exit /b %errorlevel%
)
python "%ROOT%GraphwriteRPGLauncher.py" %*
