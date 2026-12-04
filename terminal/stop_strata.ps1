# Gracefully unloads the active Strata model from VRAM/RAM and stops the server and live monitor.
$ErrorActionPreference = 'SilentlyContinue'
$repoRoot = Split-Path -Parent $PSScriptRoot

Write-Host '[1/3] Unloading model from VRAM/RAM (/unload)...' -ForegroundColor Cyan
try {
    Invoke-RestMethod -Uri 'http://127.0.0.1:8080/unload' -Method Post -ContentType 'application/json' -Body '{}' -TimeoutSec 5 | Out-Null
    Start-Sleep -Milliseconds 600
} catch {
    # Server may already be offline; continue to process cleanup.
}

Write-Host '[2/3] Stopping Strata server, engine, and live telemetry monitor...' -ForegroundColor Cyan
$targets = Get-CimInstance Win32_Process | Where-Object {
    $_.Name -in @('strata.exe', 'strata-poly.exe', 'strata-vision.exe') -or
    ($_.Name -like 'python*' -and $_.CommandLine -and (
        ($_.CommandLine -like "*$repoRoot*server.py*") -or
        ($_.CommandLine -like "*$repoRoot*live_monitor.py*")
    ))
}
foreach ($p in $targets) {
    Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue
}
Start-Sleep -Milliseconds 800

Write-Host '[3/3] Verification:' -ForegroundColor Cyan
$still = Get-CimInstance Win32_Process | Where-Object { $_.Name -in @('strata.exe', 'strata-poly.exe', 'strata-vision.exe') }
$port = Get-NetTCPConnection -LocalPort 8080 -ErrorAction SilentlyContinue | Where-Object { $_.State -eq 'Listen' }
if (-not $still -and -not $port) {
    Write-Host '[OK] Strata and model unloaded cleanly (port 8080 closed).' -ForegroundColor Green
} else {
    Write-Host '[WARN] Some processes may still be exiting; wait a few seconds and re-check.' -ForegroundColor Yellow
}

if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
    $nv = nvidia-smi --query-gpu=memory.used,memory.total,memory.free --format=csv,noheader
    Write-Host "GPU VRAM status : $nv" -ForegroundColor White
}
$os = Get-CimInstance Win32_OperatingSystem
$freeRam = [math]::Round($os.FreePhysicalMemory / 1MB, 2)
Write-Host "Free System RAM : $freeRam GB" -ForegroundColor White
