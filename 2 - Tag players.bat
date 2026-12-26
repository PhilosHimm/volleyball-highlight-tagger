@echo off
title Highlight tagger
set "PATH=%~dp0bin;%PATH%"
set "PY=%~dp0fast-volleyball-tracking-inference\.venv\Scripts\python.exe"
if not exist "%PY%" (echo The highlight tagger is not set up yet. Run the setup first. & pause & exit /b 1)
"%PY%" "%~dp0tagger\server.py"
if errorlevel 1 pause
