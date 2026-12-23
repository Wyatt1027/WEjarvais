@echo off
setlocal
cd /d "%~dp0"
title J.A.R.V.I.S. Desktop HUD Launcher

set "PYTHON_EXE=%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
set "GUI_FILE=%~dp0jarvis_gui.py"

if not exist "%GUI_FILE%" (
    echo ERROR: jarvis_gui.py was not found beside this launcher.
    echo Put this BAT file and jarvis_gui.py in the same folder.
    echo Current folder: %~dp0
    pause
    exit /b 1
)

if not exist "%PYTHON_EXE%" (
    echo ERROR: Python 3.13 was not found here:
    echo %PYTHON_EXE%
    pause
    exit /b 1
)

echo Starting J.A.R.V.I.S. with:
echo %PYTHON_EXE%
echo.
"%PYTHON_EXE%" -u "%GUI_FILE%"
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" (
    echo.
    echo GUI exited with code %RC%.
    pause
)
endlocal
