@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python assemble_neuro.py
) else (
  py -3 assemble_neuro.py
)
if errorlevel 1 echo Assembly failed. Check the messages above.
pause
