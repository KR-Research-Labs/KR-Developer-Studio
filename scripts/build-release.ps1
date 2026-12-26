param(
    [string]$SourcesRoot = "H:\KR-Plugins-Sources",
    [string]$ReferenceProject = "H:\KR-3D-Character-Studio",
    [string]$OutDir = "H:\KR-Developer-Studio-Release\artifacts"
)

$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

$builder = "H:\KR-Developer-Studio-Release\build_artifacts.py"
if (Test-Path $builder) {
    python $builder
} else {
    throw "Release artifact builder script not found at $builder. Run build_artifacts.py with matching source/output paths."
}
