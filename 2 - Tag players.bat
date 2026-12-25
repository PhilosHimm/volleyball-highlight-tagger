@echo off
cd /d "%~dp0tagger"
"..\fast-volleyball-tracking-inference\.venv\Scripts\python.exe" server.py
pause
