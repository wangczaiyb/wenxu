@echo off
setlocal
cd /d "%~dp0"
title Wenxu Stop
"%~dp0python\python.exe" "%~dp0scripts\local_app.py" stop
if errorlevel 1 (
  echo Shutdown failed. See the message above.
  pause
  exit /b 1
)
