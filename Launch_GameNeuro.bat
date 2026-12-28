@echo off
setlocal
pushd "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo GameNeuro's local Python environment was not found.
    echo Follow the installation instructions in README.md first.
    pause
    popd
    exit /b 1
)
".venv\Scripts\python.exe" -c "import pygame, numpy, pandas, matplotlib" >nul 2>&1
if errorlevel 1 (
    echo GameNeuro dependencies are missing.
    echo Run: .venv\Scripts\python.exe -m pip install -r requirements.txt
    pause
    popd
    exit /b 1
)
".venv\Scripts\python.exe" main.py
set "GAME_EXIT=%ERRORLEVEL%"
if not "%GAME_EXIT%"=="0" (
    echo GameNeuro failed to start or exited with code %GAME_EXIT%.
    pause
)
popd
exit /b %GAME_EXIT%
