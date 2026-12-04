param(
    [string]$TargetSid = ""
)

$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Host "[ERROR] Administrator privileges are required. Double-click Enable-LargePages-Admin.bat or run PowerShell as Administrator." -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

$sid = if ($TargetSid) { $TargetSid } else { [System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value }
$user = "$env:USERDOMAIN\$env:USERNAME"
$tmpCfg = "$env:TEMP\strata_secpol.cfg"
$tmpDb  = "$env:TEMP\strata_secpol.sdb"

secedit /export /cfg $tmpCfg /areas USER_RIGHTS | Out-Null
if ($LASTEXITCODE -ne 0 -or -not (Test-Path $tmpCfg)) {
    Write-Host "[ERROR] secedit /export failed (exit $LASTEXITCODE)." -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

$content = Get-Content $tmpCfg -Raw
if ($content -match '(?m)^SeLockMemoryPrivilege\s*=\s*(.*)$') {
    $cur = $Matches[1].Trim()
    if ($cur -notlike "*$sid*") {
        $newVal = if ($cur) { "$cur,*$sid" } else { "*$sid" }
        $content = $content -replace '(?m)^SeLockMemoryPrivilege\s*=.*$', "SeLockMemoryPrivilege = $newVal"
    }
} else {
    $content = $content -replace '\[Privilege Rights\]', "[Privilege Rights]`r`nSeLockMemoryPrivilege = *$sid"
}

[System.IO.File]::WriteAllText($tmpCfg, $content, [System.Text.Encoding]::Unicode)
secedit /configure /db $tmpDb /cfg $tmpCfg /areas USER_RIGHTS
$cfgExit = $LASTEXITCODE
Remove-Item $tmpCfg, $tmpDb -Force -ErrorAction SilentlyContinue

if ($cfgExit -ne 0) {
    Write-Host "`n[ERROR] secedit /configure failed (exit $cfgExit)." -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit $cfgExit
}

Write-Host "`n[OK] SeLockMemoryPrivilege granted to $user ($sid)." -ForegroundColor Green
Write-Host "Sign out or reboot Windows once so Strata can lock 2 MiB Large Pages." -ForegroundColor Cyan
Read-Host "Press Enter to close"
