@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" demo.py --openai
if errorlevel 1 pause
