@echo off
setlocal
title Stop Strata and Unload Model
set "ROOT=%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%ROOT%terminal\stop_strata.ps1"
pause
