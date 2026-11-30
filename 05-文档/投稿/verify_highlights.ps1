# Verify each Elsevier Highlight is <= 85 chars and pure ASCII.
# Keep this file pure ASCII: PowerShell 5.1 decodes UTF-8-without-BOM as ANSI.
$lines = @(
  "Aggregate-threshold self-checks fail by capacity, not by miss rate.",
  "Single-defect detection is provably zero for gates that aggregate.",
  "Capacity k_need = floor(N*(1-tau)) + 1 - base_unt fits all 30 documents.",
  "Capacity ranges 1-112 (median 17) across the 12 baseline-passing reports.",
  "Guaranteeing capacity >= 5 requires tau <= 0.85, not the usual 0.90."
)

$bad = 0
$i = 0
foreach ($l in $lines) {
  $i++
  $len = $l.Length
  $nonAscii = ($l.ToCharArray() | Where-Object { [int]$_ -gt 127 }).Count
  $ok = ($len -le 85) -and ($nonAscii -eq 0)
  if (-not $ok) { $bad++ }
  "{0}) len={1,3}  nonASCII={2}  {3}  {4}" -f $i, $len, $nonAscii, $(if($ok){"OK  "}else{"FAIL"}), $l
}
""
"total={0}  failed={1}" -f $lines.Count, $bad
if ($bad -gt 0) { exit 1 } else { exit 0 }
