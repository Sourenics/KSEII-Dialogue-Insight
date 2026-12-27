@echo off
setlocal
cd /d "%~dp0" || exit /b 1
where py.exe >nul 2>nul
if errorlevel 1 goto python
py -3 -B -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>nul
if errorlevel 1 goto python
py -3 -B installer.py
goto done
:python
python -B -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>nul
if errorlevel 1 goto missing
python -B installer.py
goto done
:missing
echo Please install Python 3.10 or later for Windows from python.org and try again.
pause
exit /b 1
:done
set "result=%errorlevel%"
echo.
pause
exit /b %result%
