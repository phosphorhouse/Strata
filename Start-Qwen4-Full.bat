@echo off
setlocal
title Strata + Telemetry + OpenCode Launcher (Qwen4-35B-A3B)
set "ROOT=%~dp0"
cd /d "%ROOT%"

set "CFG=%ROOT%terminal\strata-qwen4-ud-iq4_xs.json"
if not exist "%CFG%" (
    echo [ERROR] Config not found: %CFG%
    echo Copy terminal\examples\strata-qwen4-ud-iq4_xs.example.json to terminal\strata-qwen4-ud-iq4_xs.json and edit your model paths.
    pause
    exit /b 1
)

rem 1. Start Strata server only if port 8080 is not already listening
powershell -NoProfile -Command "try { Invoke-RestMethod http://127.0.0.1:8080/health -TimeoutSec 1 | Out-Null; exit 0 } catch { exit 1 }" >nul 2>&1
if errorlevel 1 (
    echo Starting Strata Qwen4-35B-A3B server + Live Telemetry monitor...
    if exist "%ROOT%terminal\run-qwen4-ud-iq4_xs.bat" (
        start "Strata Server" cmd /c ""%ROOT%terminal\run-qwen4-ud-iq4_xs.bat""
    ) else (
        start "Strata Live Telemetry" cmd /c ""%ROOT%Live-Monitor.bat""
        start "Strata Server" cmd /c "cd /d ""%ROOT%terminal"" && ""%ROOT%terminal\.venv\Scripts\python.exe"" ""%ROOT%terminal\serve\server.py"" --engine strata --config ""%CFG%"" --port 8080"
    )
) else (
    echo Strata server already running on 127.0.0.1:8080. Opening Live Telemetry...
    start "Strata Live Telemetry" cmd /c ""%ROOT%Live-Monitor.bat""
)

rem 2. Launch OpenCode terminal (if installed)
where opencode >nul 2>&1
if not errorlevel 1 (
    start "OpenCode - Strata Qwen4 Local" cmd /c ""%ROOT%OpenCode-Qwen4.bat""
)
