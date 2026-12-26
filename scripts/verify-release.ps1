param(
    [Parameter(Mandatory = $true)]
    [string]$ArtifactsDir
)

$ErrorActionPreference = "Stop"
$sumsFile = Join-Path $ArtifactsDir "SHA256SUMS.txt"
if (-not (Test-Path $sumsFile)) {
    throw "SHA256SUMS.txt not found in $ArtifactsDir"
}

$failed = 0
Get-Content $sumsFile | ForEach-Object {
    $line = $_.Trim()
    if (-not $line) { return }
    $parts = $line -split '\s+', 2
    $expected = $parts[0].ToLower()
    $name = $parts[1]
    $path = Join-Path $ArtifactsDir $name
    if (-not (Test-Path $path)) {
        Write-Host "[MISSING] $name" -ForegroundColor Red
        $failed++
        return
    }
    $actual = (Get-FileHash -Algorithm SHA256 -Path $path).Hash.ToLower()
    if ($actual -eq $expected) {
        Write-Host "[OK]      $name" -ForegroundColor Green
    } else {
        Write-Host "[MISMATCH] $name (expected=$expected actual=$actual)" -ForegroundColor Red
        $failed++
    }
}

if ($failed -gt 0) {
    throw "Checksum verification failed for $failed file(s)."
}
Write-Host "All release artifact checksums verified." -ForegroundColor Green
