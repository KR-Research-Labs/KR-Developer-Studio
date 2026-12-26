param(
    [Parameter(Mandatory = $true)]
    [string]$ArtifactsDir,
    [string]$ExtractTo = "H:\KR-Plugins-Sources-Restored",
    [switch]$Install,
    [string]$InstallDir = "H:\KR-Developer-Studio",
    [string]$PluginsDir = "$env:USERPROFILE\.gemini\config\plugins"
)

$ErrorActionPreference = "Stop"

# 1. Verify individual artifact checksums
& (Join-Path $PSScriptRoot "verify-release.ps1") -ArtifactsDir $ArtifactsDir

# 2. Reconstruct offline zip if split into .part-XXX files
$manifestPath = Join-Path $ArtifactsDir "RELEASE-MANIFEST.json"
$manifest = Get-Content $manifestPath -Raw | ConvertFrom-Json
$offlineName = $manifest.offline_archive.reconstructed_filename
$offlineZip = Join-Path $ArtifactsDir $offlineName

if ($manifest.offline_archive.split) {
    Write-Host "Reconstructing $offlineName from split parts..."
    $outStream = [System.IO.File]::Create($offlineZip)
    try {
        foreach ($partName in $manifest.offline_archive.parts) {
            $partPath = Join-Path $ArtifactsDir $partName
            Write-Host "  + $partName"
            $inStream = [System.IO.File]::OpenRead($partPath)
            try { $inStream.CopyTo($outStream) } finally { $inStream.Dispose() }
        }
    } finally {
        $outStream.Dispose()
    }
}

# 3. Verify reconstructed offline zip SHA-256
$expectedSha = $manifest.offline_archive.reconstructed_sha256.ToLower()
$actualSha = (Get-FileHash -Algorithm SHA256 -Path $offlineZip).Hash.ToLower()
if ($actualSha -ne $expectedSha) {
    throw "Reconstructed archive SHA-256 mismatch! Expected=$expectedSha Actual=$actualSha"
}
Write-Host "[OK] Reconstructed archive SHA-256 verified: $actualSha" -ForegroundColor Green

# 4. Extract offline package
New-Item -ItemType Directory -Force -Path $ExtractTo | Out-Null
Write-Host "Extracting $offlineZip -> $ExtractTo ..."
python -c "import zipfile, sys; z=zipfile.ZipFile(sys.argv[1]); z.extractall(sys.argv[2]); z.close()" $offlineZip $ExtractTo
Write-Host "[OK] Offline package extracted to $ExtractTo" -ForegroundColor Green

# 5. Optional unattended installation
if ($Install) {
    $setupExe = Join-Path $ArtifactsDir "KR-Developer-Studio-Setup-v1.0.0.exe"
    Write-Host "Launching installer: $setupExe"
    & $setupExe --components all --source-dir $ExtractTo --install-dir $InstallDir --plugins-dir $PluginsDir --yes
}
