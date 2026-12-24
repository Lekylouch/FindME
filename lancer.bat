@echo off
rem Double-cliquer pour lancer FindME sous Windows.
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (python lancer.py %*) else (py lancer.py %*)
pause
