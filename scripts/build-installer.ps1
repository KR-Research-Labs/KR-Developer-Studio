param(
    [string]$InstallerProject = "H:\KR-Developer-Studio-Release\repo\installer",
    [string]$CompilerHome = $env:KR_COMPILER_HOME
)

$ErrorActionPreference = "Stop"

if (-not $CompilerHome) {
    $candidates = @(
        "H:\KR-Developer-Studio\kr-compile",
        "H:\KR-Compiler\release-stage-v4.3.2\KR-Compiler-Windows-x64-v4.3.2",
        "H:\KR-Compiler\KR-Compiler-Windows-x64-v4.3.1"
    )
    foreach ($c in $candidates) {
        if (Test-Path "$c\dist\KR-Compiler-IDE.jar") {
            $CompilerHome = $c
            break
        }
    }
}

if (-not $CompilerHome -or -not (Test-Path "$CompilerHome\dist\KR-Compiler-IDE.jar")) {
    throw "KR Compiler IDE not found. Set -CompilerHome or KR_COMPILER_HOME."
}

$env:KR_COMPILER_HOME = $CompilerHome
$krTool = Join-Path $PSScriptRoot "..\components\kr-compile\plugin\skills\kr-compile\scripts\kr_tool.py"

Write-Host "Using KR_COMPILER_HOME: $CompilerHome"
python $krTool doctor --compiler-home $CompilerHome
python $krTool check $InstallerProject
python $krTool build $InstallerProject --target WINDOWS --compiler-home $CompilerHome
Write-Host "Installer build completed. Check $InstallerProject\KR_BUILD for the generated .exe."
