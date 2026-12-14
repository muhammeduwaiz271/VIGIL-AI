@echo off
setlocal
"%~dp0.venv-road\Scripts\python.exe" "%~dp0collision.py" %*
if errorlevel 1 (
  pause
  exit /b 1
)
