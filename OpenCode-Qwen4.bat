@echo off
setlocal
title OpenCode - Strata Qwen4 Local
if not "%~1"=="" (
    cd /d "%~1"
) else if defined STRATA_OPENCODE_DIR (
    cd /d "%STRATA_OPENCODE_DIR%"
)
powershell.exe -NoExit -Command "$Host.UI.RawUI.WindowTitle = 'OpenCode - Strata Qwen4 Local'; opencode --standalone"
