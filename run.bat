@echo off
setlocal
cd /d "%~dp0"

py -3 -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>&1
if not errorlevel 1 (
    py -3 app.py %*
    goto finished
)

for /f "delims=" %%P in ('where python.exe 2^>nul') do (
    "%%P" -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>&1
    if not errorlevel 1 (
        set "pythonExe=%%P"
        goto run
    )
)

set "pythonExe=%LOCALAPPDATA%\Python\bin\python.exe"
"%pythonExe%" -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>&1
if not errorlevel 1 goto run

echo Python 3.9 or later is required. Install Python and run this file again.
pause
exit /b 1

:run
"%pythonExe%" app.py %*

:finished
set "appExit=%errorlevel%"
if not "%appExit%"=="0" pause
exit /b %appExit%
