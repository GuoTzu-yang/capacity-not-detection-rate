# 一键重跑 artifact
$ErrorActionPreference = "Stop"
$py = "C:\Users\21246\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING = "utf-8"
$here = Split-Path -Parent $PSScriptRoot
Push-Location (Join-Path $here "..\..\..")
try {
    Get-ChildItem (Join-Path $here "scripts\*.py") | Sort-Object Name | ForEach-Object {
        Write-Host ""
        Write-Host "=== $($_.Name) ===" -ForegroundColor Cyan
        & $py $_.FullName
        if ($LASTEXITCODE -ne 0) { Write-Host "FAILED: $($_.Name)" -ForegroundColor Red }
    }
} finally { Pop-Location }
