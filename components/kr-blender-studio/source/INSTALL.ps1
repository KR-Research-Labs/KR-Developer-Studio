param(
 [Parameter(Mandatory=$true)][string]$Blender,
 [Parameter(Mandatory=$true)][string]$Compiler,
 [string]$Python="",
 [string]$Workspace="H:\KR-Blender-Studio",
 [ValidateSet("GNU","MSVC")][string]$CompilerKind="GNU"
)
$ErrorActionPreference="Stop"
$Root=(Resolve-Path $PSScriptRoot).Path
function Assert-H([string]$p) { if ([IO.Path]::GetPathRoot([IO.Path]::GetFullPath($p)) -ine 'H:\') { throw "H: required: $p" } }
Assert-H $Root; Assert-H $Workspace; Assert-H $Blender; Assert-H $Compiler
$Blender=(Resolve-Path $Blender).Path; $Compiler=(Resolve-Path $Compiler).Path
# GCC starts cc1plus.exe from its lib directory.  Its runtime DLLs are next
# to g++.exe, so make that directory available to compiler child processes.
$CompilerBin=Split-Path -Parent $Compiler
$env:PATH="$CompilerBin;$env:PATH"
if (!$Python) {
 $Candidate=Get-ChildItem (Split-Path $Blender) -Filter python.exe -Recurse -File | Where-Object {$_.FullName -match '[\\/]python[\\/]bin[\\/]python.exe$'} | Select-Object -First 1
 if (!$Candidate) { throw "Provide portable Python on H: using -Python." }
 $Python=$Candidate.FullName
}
Assert-H $Python; $Python=(Resolve-Path $Python).Path
$runtime=Join-Path $Root runtime
@($runtime,"$runtime\temp","$runtime\cache","$runtime\appdata","$runtime\localappdata","$runtime\pycache","$runtime\blender-config","$runtime\blender-scripts","$runtime\blender-data","$Root\bin","$Workspace") | ForEach-Object { New-Item -ItemType Directory -Force $_ | Out-Null }
$env:TEMP="$runtime\temp"; $env:TMP=$env:TEMP; $env:TMPDIR=$env:TEMP; $env:APPDATA="$runtime\appdata"; $env:LOCALAPPDATA="$runtime\localappdata"; $env:PYTHONPYCACHEPREFIX="$runtime\pycache"; $env:BLENDER_USER_CONFIG="$runtime\blender-config"; $env:BLENDER_USER_SCRIPTS="$runtime\blender-scripts"; $env:BLENDER_USER_DATAFILES="$runtime\blender-data"; $env:XDG_CACHE_HOME="$runtime\cache"
$Bridge="$Root\bin\kr_bridge.exe"
Push-Location "$Root\bin"
try {
 if ($CompilerKind -eq "GNU") { & $Compiler -std=c++20 -O2 -Wall -Wextra -Werror -static -municode "$Root\native\bridge.cpp" -o $Bridge }
 else { & $Compiler /nologo /std:c++20 /EHsc /W4 /WX /O2 "$Root\native\bridge.cpp" "/Fe:$Bridge" }
 if ($LASTEXITCODE -ne 0) { throw "Native build failed: $LASTEXITCODE" }
} finally { Pop-Location }
& $Python -B -c "import sys; assert sys.version_info >= (3,10)"
if ($LASTEXITCODE -ne 0) { throw "Python 3.10+ needed" }
$config=@{python=$Python;blender=$Blender;bridge=$Bridge;workspace="$Workspace\projects";timeout=600}
$mcp=@{mcpServers=@{"kr-blender"=@{command=$Python;args=@("-B","$Root\mcp_server.py");cwd=$Root;timeoutSeconds=660;env=@{TEMP=$env:TEMP;TMP=$env:TMP;APPDATA=$env:APPDATA;LOCALAPPDATA=$env:LOCALAPPDATA;PYTHONPYCACHEPREFIX=$env:PYTHONPYCACHEPREFIX}}}}
function Write-Json($path,$value) { [IO.File]::WriteAllText($path,($value|ConvertTo-Json -Depth 12),[Text.UTF8Encoding]::new($false)) }
Write-Json "$Root\runtime.json" $config
Write-Json "$Root\plugin\mcp_config.json" $mcp
$pluginRoot=Join-Path $env:USERPROFILE ".gemini\config\plugins"
New-Item -ItemType Directory -Force $pluginRoot | Out-Null
$dest=Join-Path $pluginRoot "kr-blender-studio"
if (Test-Path $dest) { throw "Existing plugin at $dest; remove or back up manually before reinstall." }
New-Item -ItemType Directory -Force $dest | Out-Null
Copy-Item "$Root\plugin\*" $dest -Recurse
& $Python -B "$Root\tests\smoke.py" --protocol-only
if ($LASTEXITCODE -ne 0) { throw "MCP smoke test failed" }
Write-Host "Installed Antigravity plugin: $dest"
Write-Host "Restart Antigravity, then open the Plugins page and inspect MCP tools."
Write-Host "For direct MCP config fallback see README. No agy global installation was performed."
