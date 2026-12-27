@echo off
setlocal
cd /d "%~dp0"
set "PY=%LocalAppData%\Python\pythoncore-3.15-64\python.exe"
if not exist "%PY%" set "PY=python"
if not exist runtime mkdir runtime
set "RUN=runtime\groq-%RANDOM%-%RANDOM%"
echo Using Groq for the three included sample profiles. Use a Free plan key.
"%PY%" -X utf8 compare_providers.py groq "%RUN%.jsonl"
if errorlevel 1 echo Review errors or failed checks above. Incomplete runs cannot be compared.
"%PY%" -X utf8 provider_report.py docs\local-comparison.jsonl "%RUN%.md" --groq "%RUN%.jsonl"
if not errorlevel 1 echo Comparison written to %RUN%.md
pause
