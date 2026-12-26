$ErrorActionPreference="Stop"
$Root=(Resolve-Path $PSScriptRoot).Path
if ([IO.Path]::GetPathRoot($Root) -ine 'H:\') {throw 'H: required'}
$c=Get-Content "$Root\runtime.json" -Raw | ConvertFrom-Json
$env:TEMP="$Root\runtime\temp"; $env:TMP=$env:TEMP; $env:APPDATA="$Root\runtime\appdata"; $env:LOCALAPPDATA="$Root\runtime\localappdata"; $env:BLENDER_USER_CONFIG="$Root\runtime\blender-config"; $env:BLENDER_USER_SCRIPTS="$Root\runtime\blender-scripts"; $env:BLENDER_USER_DATAFILES="$Root\runtime\blender-data"; $env:XDG_CACHE_HOME="$Root\runtime\cache"
Start-Process -FilePath $c.blender -WorkingDirectory $Root
