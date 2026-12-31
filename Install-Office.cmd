@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto install
python -c "import sys;sys.exit(sys.version_info < (3,11))" >nul 2>&1
if not errorlevel 1 (
  python -m venv .venv
) else (
  py -3 -m venv .venv
)
if errorlevel 1 goto fail
:install
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check --only-binary=:all: -r requirements.txt
if errorlevel 1 goto fail
echo Installed. Double-click Start-Office.cmd.
if "%~1"=="" pause
exit /b 0
:fail
echo Setup failed. Use Python 3.15 x64 and check network access and folder permissions.
if "%~1"=="" pause
exit /b 1
