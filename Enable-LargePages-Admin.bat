@echo off
setlocal
title Enable Windows 2 MiB Large Pages for Strata (Admin)
set "SCRIPT=%~dp0Enable-LargePages.ps1"
for /f "usebackq delims=" %%S in (`powershell -NoProfile -Command "[System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value"`) do set "USER_SID=%%S"
powershell -NoProfile -Command "Start-Process powershell.exe -Verb RunAs -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','%SCRIPT%','-TargetSid','%USER_SID%'"
