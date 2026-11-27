@echo off
setlocal
cd /d "%~dp0"
title DocuLab Stop
echo ============================================
echo   DocuLab - Stop
echo ============================================
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\stop.ps1"
echo.
pause
