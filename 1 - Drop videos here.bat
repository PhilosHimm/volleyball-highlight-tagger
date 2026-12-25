@echo off
if "%~1"=="" (echo Drag one or more videos onto this file. & pause & exit /b)
"%~dp0fast-volleyball-tracking-inference\.venv\Scripts\python.exe" "%~dp0tagger\prepare.py" %*
echo.
echo Next: open "2 - Tag players.bat".
pause
