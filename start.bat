@echo off
setlocal
cd /d "%~dp0"
title DocuLab Launcher
echo ============================================
echo   DocuLab - Start
echo ============================================
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\dev.ps1"
if errorlevel 1 (
  echo.
  echo Startup failed. Check the messages above.
  pause
  exit /b 1
)
echo.
echo DocuLab is running: http://localhost:5173
echo To stop it, double-click stop.bat
echo.
pause
