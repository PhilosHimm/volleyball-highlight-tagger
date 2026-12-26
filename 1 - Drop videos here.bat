@echo off
title Highlight tagger: adding videos
set "PATH=%~dp0bin;%PATH%"
set "PY=%~dp0fast-volleyball-tracking-inference\.venv\Scripts\python.exe"
if not exist "%PY%" (echo The highlight tagger is not set up yet. Run the setup first. & pause & exit /b 1)
if "%~1"=="" (echo Drag one or more videos onto this icon. & pause & exit /b)
"%PY%" "%~dp0tagger\prepare.py" %*
echo.
echo Next: open the Highlight tagger.
pause
