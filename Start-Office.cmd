@echo off
setlocal
echo ORBIT AI Office v1.0-rc4
cd /d "%~dp0"
if not exist ".orbit-ai\ollama-0.40.26\ollama.exe" echo Optional local AI: run Install-AI.cmd to install the private environment.
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -X utf8 -B office.py %*
  goto finish
)
echo Local environment missing. Use Install-Office.cmd for documents.
py -3 -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if not errorlevel 1 (
  py -3 -X utf8 -B office.py %*
  goto finish
)
python -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if not errorlevel 1 (
  python -X utf8 -B office.py %*
  goto finish
)
echo Python 3.10+ was not found. Opening the offline demo.
start "" "%~dp0web\index.html"
exit /b 0
:finish
set "status=%errorlevel%"
if not "%status%"=="0" if "%~1"=="" pause
exit /b %status%
