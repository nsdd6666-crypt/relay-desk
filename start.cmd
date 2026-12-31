@echo off
setlocal
cd /d "%~dp0"
where py.exe >nul 2>nul
if errorlevel 1 goto use_python
py -3 -B -X utf8 app.py --open %*
if errorlevel 1 pause
exit /b
:use_python
python -B -X utf8 app.py --open %*
if errorlevel 1 pause
