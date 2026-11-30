# verify_repro.ps1 -- run all 7 reproducibility scripts and compare output hashes.
# Pure ASCII only: PowerShell 5.1 decodes UTF-8-without-BOM as ANSI.
#
# What it does:
#   1. snapshot sha256 of every produced json into _pre_repro/
#   2. run each script, record exit code and wall time
#   3. re-hash the jsons and compare
#   4. report PASS / CHANGED / MISSING / FAIL
#
# A CHANGED hash means the script is NOT byte-reproducible (e.g. float ordering,
# unseeded RNG, dict iteration). That is a finding, not a nuisance.

$ErrorActionPreference = 'Stop'
$PY  = "C:\Users\21246\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$ROOT = "C:\Users\21246\Desktop\model1-audit-archive"
$REPRO = Join-Path $ROOT "02-方法\可重跑\repro"
$OUT   = Join-Path $ROOT "04-证据\主结果"
$SNAP  = Join-Path $ROOT "04-证据\_pre_repro"

$env:PYTHONIOENCODING = "utf-8"
if (-not (Test-Path $SNAP)) { New-Item -ItemType Directory -Path $SNAP | Out-Null }

# script -> expected output file (may be empty if the script writes elsewhere)
$jobs = @(
  @{ s = "62_base_recheck.py";      o = "base_recheck.json" },
  @{ s = "81_coordinates_612.py";   o = "coordinates_612.json" },
  @{ s = "85_tau_scan.py";          o = "tau_scan.json" },
  @{ s = "96_recalc_with_null.py";  o = "recalc_with_null.json" },
  @{ s = "97_recon_table.py";       o = "recon_table.json" },
  @{ s = "98_cross_arm_v2.py";      o = "cross_arm_v2.json" },
  @{ s = "99_kneed_pred.py";        o = "kneed_all30.json" }
)

function Hash-Of($path) {
  if (Test-Path $path) { (Get-FileHash -Path $path -Algorithm SHA256).Hash } else { $null }
}

"=== 1) snapshot before ==="
$before = @{}
foreach ($j in $jobs) {
  $p = Join-Path $OUT $j.o
  $h = Hash-Of $p
  $before[$j.o] = $h
  if ($h) {
    Copy-Item $p (Join-Path $SNAP $j.o) -Force
    "{0,-26} sha={1}  len={2}" -f $j.o, $h.Substring(0,16), (Get-Item $p).Length
  } else {
    "{0,-26} MISSING" -f $j.o
  }
}

""
"=== 2) run scripts ==="
$results = @()
foreach ($j in $jobs) {
  $path = Join-Path $REPRO $j.s
  if (-not (Test-Path $path)) {
    "{0,-24} SKIP (script missing)" -f $j.s
    $results += [pscustomobject]@{ script=$j.s; out=$j.o; exit="NOPATH"; sec=0 }
    continue
  }
  $t0 = Get-Date
  $outFile = Join-Path $env:TEMP ("repro_" + $j.s + ".log")
  & $PY $path *> $outFile
  $code = $LASTEXITCODE
  $sec = [math]::Round(((Get-Date) - $t0).TotalSeconds, 1)
  $tail = (Get-Content $outFile -Encoding UTF8 -ErrorAction SilentlyContinue | Select-Object -Last 1)
  "{0,-24} exit={1,-3} {2,6}s   {3}" -f $j.s, $code, $sec, $tail
  $results += [pscustomobject]@{ script=$j.s; out=$j.o; exit=$code; sec=$sec }
}

""
"=== 3) compare after ==="
$rows = @()
foreach ($r in $results) {
  $p = Join-Path $OUT $r.out
  $after = Hash-Of $p
  $bh = $before[$r.out]
  $status = "?"
  if (-not $after) { $status = "MISSING-AFTER" }
  elseif (-not $bh) { $status = "NEW" }
  elseif ($after -eq $bh) { $status = "PASS" }
  else { $status = "CHANGED" }
  "{0,-24} exit={1,-3} {2,-14} before={3} after={4}" -f $r.script, $r.exit, $status,
    $(if($bh){$bh.Substring(0,12)}else{"--"}), $(if($after){$after.Substring(0,12)}else{"--"})
  $rows += [pscustomobject]@{ script=$r.script; out=$r.out; exit=$r.exit; status=$status; sec=$r.sec }
}

""
"=== 4) summary ==="
$pass = ($rows | Where-Object { $_.status -eq "PASS" }).Count
$changed = ($rows | Where-Object { $_.status -eq "CHANGED" }).Count
$missing = ($rows | Where-Object { $_.status -like "MISSING*" }).Count
$failExit = ($rows | Where-Object { $_.exit -ne 0 }).Count
"scripts       = {0}" -f $rows.Count
"byte-identical= {0}" -f $pass
"changed       = {0}" -f $changed
"missing       = {0}" -f $missing
"nonzero exit  = {0}" -f $failExit
$tot = ($rows | Measure-Object -Property sec -Sum).Sum
"total seconds = {0}" -f $tot
""
"snapshot kept at: $SNAP"
if ($failExit -gt 0 -or $missing -gt 0 -or $changed -gt 0) { exit 1 } else { exit 0 }
