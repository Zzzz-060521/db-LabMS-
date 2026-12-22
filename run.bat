@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Smart Library System

set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"

if /i "%~1"=="reset" "%PY%" init_data.py --reset

echo.
echo   Open in browser:  http://127.0.0.1:5000
echo   Admin  admin / admin123        Student  2023000001 / 123456
echo   Close this window to stop the server.
echo.

if /i not "%~1"=="nobrowser" start "" cmd /c "timeout /t 4 >nul && start http://127.0.0.1:5000"
"%PY%" app.py

pause