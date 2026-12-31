@echo off
setlocal
cd /d "%~dp0"
call ".\Start-Office.cmd" --diagnose
pause
