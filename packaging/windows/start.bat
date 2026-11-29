@echo off
setlocal
cd /d "%~dp0"
title Wenxu Launcher
"%~dp0python\python.exe" "%~dp0scripts\local_app.py" start
if errorlevel 1 (
  echo Startup failed. See the message above.
  pause
  exit /b 1
)
