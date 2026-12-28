param([switch]$RegenerateSources)
$ErrorActionPreference = 'Stop'
$reportDirectory = $PSScriptRoot
$workspaceDirectory = Split-Path $reportDirectory -Parent
$tectonicBinary = Join-Path $workspaceDirectory 'tmp/tectonic/tectonic.exe'
if (-not (Test-Path -LiteralPath $tectonicBinary)) {
    $tectonicBinary = (Get-Command tectonic -ErrorAction Stop).Source
}
if ($RegenerateSources) {
    & (Join-Path $workspaceDirectory '.venv/Scripts/python.exe') (Join-Path $reportDirectory 'redesign_sources.py')
    if ($LASTEXITCODE -ne 0) { throw 'Report source generation failed.' }
}
$env:TECTONIC_CACHE_DIR = Join-Path $workspaceDirectory 'tmp/tectonic-cache'
Push-Location $reportDirectory
try {
    & $tectonicBinary --only-cached --keep-logs --keep-intermediates pedagoai_report.tex
    if ($LASTEXITCODE -ne 0) { throw 'LaTeX compilation failed.' }
} finally { Pop-Location }
