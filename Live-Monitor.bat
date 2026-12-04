@echo off
setlocal
title Strata Live Telemetry (Read / Write tok/s)
mode con: cols=98 lines=26 >nul 2>&1
set "ROOT=%~dp0"
cd /d "%ROOT%terminal"
"%ROOT%terminal\.venv\Scripts\python.exe" "%ROOT%terminal\live_monitor.py" --url http://127.0.0.1:8080
pause
