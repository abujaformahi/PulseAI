@echo off
cd /d "%~dp0"
title PulseAI v2.4 Launcher
echo ===================================================
echo Starting PulseAI v2.4 (Autonomous AI Cockpit)...
echo ===================================================
python app.py
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo PulseAI exited with error code %ERRORLEVEL%.
    pause
)
