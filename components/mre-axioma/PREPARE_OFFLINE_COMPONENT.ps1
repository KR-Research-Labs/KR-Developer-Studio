param(
    [string]$MathReRepository = 'H:\Math_re\.github-publish\MathResearchEngine'
)

$ErrorActionPreference = 'Stop'
$componentRoot = $PSScriptRoot
$source = [IO.Path]::GetFullPath($MathReRepository)
$target = Join-Path $componentRoot 'project'
$database = Join-Path $source 'data\math_re\research.sqlite'
$engine = Join-Path $source 'build-axioma\Release\math_research_v03.exe'

if (!(Test-Path -LiteralPath (Join-Path $source '.git') -PathType Container)) {
    throw "MathResearchEngine-Git-Checkout fehlt: $source"
}
Push-Location $source
try {
    & git lfs pull
    if ($LASTEXITCODE -ne 0) { throw "Git LFS konnte den Math_re-Korpus nicht laden: $LASTEXITCODE" }
} finally { Pop-Location }
if (!(Test-Path -LiteralPath $database -PathType Leaf)) {
    throw "Kanonischer Math_re-Korpus fehlt: $database"
}
if (!(Test-Path -LiteralPath $engine -PathType Leaf)) {
    throw "AXIOMA-Executable fehlt: $engine. Den MathResearchEngine-Releasebaum zuerst bauen."
}

# The staging tree is intentionally unversioned in KR Developer Studio. It is
# populated from the independently versioned MathResearchEngine release.
New-Item -ItemType Directory -Force -Path $target | Out-Null
& robocopy $source $target /E /PURGE /XD .git build build-axioma build-windows .runtime AppData dist /XF *.pdb *.ilk *.obj *.exe *.dll /R:1 /W:1 /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { throw "AXIOMA-Projektstaging fehlgeschlagen: Robocopy $LASTEXITCODE" }

$stagedDatabase = Join-Path $target 'data\math_re\research.sqlite'
if (!(Test-Path -LiteralPath $stagedDatabase -PathType Leaf)) { throw 'Der Korpus wurde nicht in das Offline-Paket kopiert.' }
$stagedEngine = Join-Path $target 'build-axioma\Release\math_research_v03.exe'
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $stagedEngine) | Out-Null
Copy-Item -LiteralPath $engine -Destination $stagedEngine -Force
$hash = (Get-FileHash -LiteralPath $stagedDatabase -Algorithm SHA256).Hash
$receipt = [ordered]@{
    format = 'kr-mre-axioma-offline-component-v1'
    source_repository = $source
    database = 'data/math_re/research.sqlite'
    database_bytes = (Get-Item -LiteralPath $stagedDatabase).Length
    database_sha256 = $hash
    engine = 'build-axioma/Release/math_research_v03.exe'
    prepared_at = (Get-Date).ToString('s')
}
[IO.File]::WriteAllText((Join-Path $target 'KR_COMPONENT_RECEIPT.json'), ($receipt | ConvertTo-Json), [Text.UTF8Encoding]::new($false))
Write-Host "MRE AXIOMA Offline-Komponente bereit: $target"
