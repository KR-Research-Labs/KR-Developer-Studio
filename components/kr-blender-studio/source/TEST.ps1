param([switch]$ProtocolOnly,[switch]$AnimationRender)
$ErrorActionPreference="Stop"
$Root=(Resolve-Path $PSScriptRoot).Path
if ([IO.Path]::GetPathRoot($Root) -ine 'H:\') {throw 'H: required'}
$c=Get-Content "$Root\runtime.json" -Raw | ConvertFrom-Json
$env:TEMP="$Root\runtime\temp"; $env:TMP=$env:TEMP; $env:APPDATA="$Root\runtime\appdata"; $env:LOCALAPPDATA="$Root\runtime\localappdata"; $env:PYTHONPYCACHEPREFIX="$Root\runtime\pycache"
$a=@(); if($ProtocolOnly){$a+="--protocol-only"}; if($AnimationRender){$a+="--animation-render"}
& $c.python -B "$Root\tests\smoke.py" @a
exit $LASTEXITCODE
