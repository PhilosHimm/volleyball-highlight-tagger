@echo off
title Highlight tagger setup
if exist "%~dp0..\tagger\server.py" (
  echo This is the source code, not the setup package.
  echo Download Highlight-tagger-setup.zip from this page and run the Setup.bat in it:
  echo https://github.com/PhilosHimm/volleyball-highlight-tagger/releases/latest
  pause
  exit /b 1
)
if not exist "%~dp0files\setup\setup.ps1" (
  echo The other setup files are missing.
  echo Right-click the zip, choose Extract All, then run Setup.bat from the new folder.
  pause
  exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0files\setup\setup.ps1" %*
set "CODE=%ERRORLEVEL%"
if "%~1"=="" pause
exit /b %CODE%
