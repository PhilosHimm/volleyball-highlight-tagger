@echo off
title Highlight tagger setup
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
