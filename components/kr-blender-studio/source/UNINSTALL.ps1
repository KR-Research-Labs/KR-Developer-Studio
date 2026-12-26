param([string]$Workspace="H:\KR-Blender-Studio")
$ErrorActionPreference="Stop"
if ([IO.Path]::GetPathRoot([IO.Path]::GetFullPath($Workspace)) -ine 'H:\') {throw 'H: required'}
$p=Join-Path $Workspace ".agents\plugins\kr-blender-studio"
if (Test-Path $p) {
 $m=Get-Content (Join-Path $p "plugin.json") -Raw | ConvertFrom-Json
 if($m.name -ne 'kr-blender-studio'){throw "Unexpected plugin identity"}
 Remove-Item -LiteralPath $p -Recurse -Force
}
Write-Host "Workspace plugin removed; source, runtime and projects retained."
