@echo off
setlocal
cd /d "%~dp0"
set "PY=%LocalAppData%\Python\pythoncore-3.15-64\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" -c "import sys; assert sys.version_info >= (3,11)" || goto fail
node -e "const [major,minor]=process.versions.node.split('.').map(Number); if(major<22||(major===22&&minor<9)||process.arch!=='x64')process.exit(1)" || goto fail
if not exist runtime mkdir runtime
copy /Y dependencies\package*.json runtime\ >nul
call npm.cmd ci --prefix runtime --omit=optional --no-audit --no-fund --ignore-scripts || goto fail
"%PY%" -m pip install --only-binary=:all: --upgrade -r requirements.txt --target vendor || goto fail
"%PY%" tools\setup_speech.py || goto fail
"%PY%" fetch_model.py || goto fail
echo Ready. Run Start-Chhal.cmd
exit /b 0
:fail
echo Setup failed. Verify Python 3.11+ and Node 22.9+ x64 and internet access.
pause
exit /b 1
