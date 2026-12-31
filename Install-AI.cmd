@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  call ".\Install-Office.cmd" setup
  if errorlevel 1 exit /b 1
)
echo Installing official portable Ollama and the two approved Qwen 3.5 models in .orbit-ai.
".venv\Scripts\python.exe" -X utf8 -B ai_install.py
set "status=%errorlevel%"
if "%~1"=="" pause
exit /b %status%
