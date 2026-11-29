@echo off
setlocal
cd /d "%~dp0"
title Wenxu Setup
"%~dp0python\python.exe" "%~dp0scripts\local_app.py" setup
if errorlevel 1 (
  echo Setup failed. See the message above.
  pause
  exit /b 1
)
echo Setup complete. Double-click start.bat to open Wenxu.
pause
