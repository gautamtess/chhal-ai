@echo off
setlocal
cd /d "%~dp0"
set "PY=%LocalAppData%\Python\pythoncore-3.15-64\python.exe"
if not exist "%PY%" set "PY=python"
if not exist runtime\model.gguf if not defined CHHAL_MODEL (
  echo Run Setup.cmd first.
  pause
  exit /b 1
)
"%PY%" server.py
if errorlevel 1 pause
