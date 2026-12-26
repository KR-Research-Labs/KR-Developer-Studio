param(
    [string]$Workspace = 'H:\KR-Developer-Studio-Release\verify\clone',
    [string]$AxiomaHome = 'D:\MRE_AXIOMA_PORTABLE'
)

$ErrorActionPreference = 'Stop'
$componentRoot = $PSScriptRoot
$pluginSource = Join-Path $componentRoot 'plugin'
$workspaceFull = [IO.Path]::GetFullPath($Workspace)
$axiomaFull = [IO.Path]::GetFullPath($AxiomaHome)

if (!(Test-Path -LiteralPath (Join-Path $pluginSource 'plugin.json') -PathType Leaf)) {
    throw "Pluginquelle fehlt: $pluginSource"
}
if (!(Test-Path -LiteralPath (Join-Path $axiomaFull 'build-axioma\Release\math_research_v03.exe') -PathType Leaf)) {
    throw "Portable AXIOMA-Installation fehlt oder ist unvollstaendig: $axiomaFull"
}
if (!(Test-Path -LiteralPath (Join-Path $axiomaFull 'data\math_re\research.sqlite') -PathType Leaf)) {
    throw "Math_re-Quelldatenbank fehlt: $axiomaFull\data\math_re\research.sqlite"
}

# Workspace-local installation: no Antigravity global plugin directory on C:.
$destination = Join-Path $workspaceFull '.agents\plugins\mre-axioma'
if (Test-Path -LiteralPath $destination) {
    $manifestPath = Join-Path $destination 'plugin.json'
    if (Test-Path -LiteralPath $manifestPath -PathType Leaf) {
        $manifest = Get-Content -Raw -LiteralPath $manifestPath | ConvertFrom-Json
        if ($manifest.name -ne 'mre-axioma') { throw "Unerwartetes Plugin am Ziel: $destination" }
    }
    Remove-Item -LiteralPath $destination -Recurse -Force
}
New-Item -ItemType Directory -Force -Path $destination | Out-Null
Copy-Item -Path (Join-Path $pluginSource '*') -Destination $destination -Recurse -Force

$config = [ordered]@{
    format = 'mre-axioma-antigravity-v1'
    axioma_home = $axiomaFull
    source_database = Join-Path $axiomaFull 'data\math_re\research.sqlite'
    installation = 'workspace-local'
    generated_at = (Get-Date).ToString('s')
}
[IO.File]::WriteAllText((Join-Path $destination 'mre_axioma.config.json'), ($config | ConvertTo-Json), [Text.UTF8Encoding]::new($false))
Write-Host "AXIOMA-Plugin installiert: $destination"
Write-Host "AXIOMA-Laufzeit: $axiomaFull"
Write-Host 'Antigravity im Workspace neu laden; das Plugin steht dann unter Customizations > Plugins bereit.'
