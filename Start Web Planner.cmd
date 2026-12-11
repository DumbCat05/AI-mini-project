@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto usepython
py -3 web_app.py --port 0
goto done
:usepython
python web_app.py --port 0
:done
if errorlevel 1 pause
