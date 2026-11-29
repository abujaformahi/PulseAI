@echo off
cd /d "%~dp0"
echo ==============================================================
echo             PulseAI v2.4 Standalone Executable Builder
echo ==============================================================
echo.
echo Choose Build Target:
echo [1] Fast Directory Build (dist\PulseAI\PulseAI.exe) - Fastest launch
echo [2] Single Portable File (dist\PulseAI.exe) - 100%% Standalone One-File
echo.
set /p choice="Enter choice (1 or 2, default is 1): "

if "%choice%"=="2" (
    echo.
    echo Building Standalone Single-File PulseAI.exe...
    pyinstaller --noconfirm --clean --onefile --windowed --icon="pulseai.ico" --add-data "pulseai.ico;." --collect-all customtkinter --name "PulseAI" app.py
    echo.
    echo ==============================================================
    echo BUILD SUCCESS! Standalone Single-File: dist\PulseAI.exe
    echo ==============================================================
) else (
    echo.
    echo Building Directory Distribution PulseAI\PulseAI.exe...
    pyinstaller --noconfirm --clean --onedir --windowed --icon="pulseai.ico" --add-data "pulseai.ico;." --collect-all customtkinter --name "PulseAI" app.py
    echo.
    echo ==============================================================
    echo BUILD SUCCESS! Executable folder: dist\PulseAI\PulseAI.exe
    echo ==============================================================
)
pause
