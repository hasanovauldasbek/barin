@echo off
cd /d "%~dp0NEURO\NEURO-STUDIO-CODEX\WORKSPACE\NEURO-Studio-6.0.1"
if errorlevel 1 exit /b 1
curl.exe -fsS -H "X-Neuro-Client: studio5" http://127.0.0.1:8765/api/health >nul 2>&1 || start "NEURO Studio" cmd /c START-WINDOWS.bat
timeout /t 2 /nobreak >nul
start "" http://127.0.0.1:8765/
