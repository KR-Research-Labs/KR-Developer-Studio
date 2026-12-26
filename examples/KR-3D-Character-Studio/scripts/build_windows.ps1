$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
if (-not $env:KR_COMPILER_HOME -or -not (Test-Path $env:KR_COMPILER_HOME)) {
    $env:KR_COMPILER_HOME = "H:\KR-Compiler\release-stage-v4.3.2\KR-Compiler-Windows-x64-v4.3.2"
}

$KrTool   = "%USERPROFILE%\.gemini\config\plugins\kr-compile\skills\kr-compile\scripts\kr_tool.py"
$TcBin    = Join-Path $env:KR_COMPILER_HOME "toolchain\bin"
$TcInc    = Join-Path $env:KR_COMPILER_HOME "toolchain\include"
$TcLib    = Join-Path $env:KR_COMPILER_HOME "toolchain\lib"
$CargoExe = Join-Path $env:KR_COMPILER_HOME "toolchain\rust\bin\cargo.exe"
$GoExe    = Join-Path $env:KR_COMPILER_HOME "toolchain\go\bin\go.exe"
$DistDir  = Join-Path $ProjectRoot "dist"
$StageDir = Join-Path $ProjectRoot "tmp\kr_polyglot_stage"

New-Item -ItemType Directory -Force -Path $DistDir | Out-Null
if (Test-Path $StageDir) { Remove-Item -Recurse -Force $StageDir }
New-Item -ItemType Directory -Force -Path "$StageDir\src" | Out-Null

# Stage single main.kr + headers so KR Compiler sees exactly 1 KR source unit.
Copy-Item -Force (Join-Path $ProjectRoot "main.kr") (Join-Path $StageDir "main.kr")
Copy-Item -Force (Join-Path $ProjectRoot "kr_studio.krproject") (Join-Path $StageDir "kr_studio.krproject")
Copy-Item -Force (Join-Path $ProjectRoot "kr-gui-target.txt") (Join-Path $StageDir "kr-gui-target.txt")
Copy-Item -Force (Join-Path $ProjectRoot "src\*") (Join-Path $StageDir "src\")

Write-Host "=== KR 3D Character Studio v1.0.0 — Polyglot Windows x64 Build ==="
Write-Host "KR_COMPILER_HOME: $env:KR_COMPILER_HOME"

Write-Host "`n[1/5] Running kr_tool.py check (isolated single main.kr stage)..."
python $KrTool check $StageDir
if ($LASTEXITCODE -ne 0) { throw "kr_tool.py check failed!" }

Write-Host "`n[2/5] Running KR Compiler v4.3.2 codegen + Rust/Go build..."
$prevErr = $ErrorActionPreference
$ErrorActionPreference = "Continue"
python $KrTool build $StageDir --target WINDOWS
$ErrorActionPreference = $prevErr

$RustRs = Join-Path $StageDir "KR_BUILD\rust_module\src\lib.rs"
$GoSrc  = Join-Path $StageDir "KR_BUILD\go_module\main.go"
$CppGen = Join-Path $StageDir "KR_BUILD\kr_cpp.cpp"

if (-not (Test-Path $RustRs)) { throw "Missing KR-generated Rust module: $RustRs" }
if (-not (Test-Path $GoSrc))  { throw "Missing KR-generated Go module: $GoSrc" }
if (-not (Test-Path $CppGen)) { throw "Missing KR-generated C++20 file: $CppGen" }

Write-Host "`n[3/5] Exporting C-ABI symbols in KR-generated Rust & Go modules and rebuilding static libs..."
# Export Rust functions with C ABI
$rsText = Get-Content -Raw $RustRs
$rsText = [regex]::Replace($rsText, '(?m)^fn (rust_[A-Za-z0-9_]+)\(', "#[no_mangle]`r`npub extern `"C`" fn `$1(")
[System.IO.File]::WriteAllText($RustRs, $rsText, [System.Text.UTF8Encoding]::new($false))

$env:CARGO_HOME  = Join-Path $StageDir "KR_BUILD\.cache\cargo-home"
$env:RUSTUP_HOME = Join-Path $StageDir "KR_BUILD\.cache\rustup-home"
$env:PATH        = "$TcBin;$env:KR_COMPILER_HOME\toolchain\rust\bin;$env:KR_COMPILER_HOME\toolchain\go\bin;$env:PATH"
$env:GOCACHE     = Join-Path $StageDir "KR_BUILD\.cache\go-cache"
$env:GOMODCACHE  = Join-Path $StageDir "KR_BUILD\.cache\go-mod-cache"
$env:GOTMPDIR    = Join-Path $StageDir "KR_BUILD\.cache\go-tmp"
$env:CGO_ENABLED = "1"
$env:CC          = Join-Path $TcBin "gcc.exe"

Push-Location (Join-Path $StageDir "KR_BUILD\rust_module")
& $CargoExe build --release --offline
if ($LASTEXITCODE -ne 0) { Pop-Location; throw "Cargo Rust C-ABI rebuild failed!" }
Pop-Location

$RustLib = Join-Path $StageDir "KR_BUILD\rust_module\target\release\libkr_rust.a"
if (-not (Test-Path $RustLib)) {
    $RustLib = Get-ChildItem -Path "$StageDir\KR_BUILD\rust_module\target\release" -Filter "*kr_rust*.a" | Select-Object -First 1 -ExpandProperty FullName
}
if (-not $RustLib) { throw "Missing compiled Rust archive!" }

# Export Go function with cgo //export
$goText = Get-Content -Raw $GoSrc
$goText = [regex]::Replace($goText, '(?m)^func (go_[A-Za-z0-9_]+)\(', "//export `$1`r`nfunc `$1(")
[System.IO.File]::WriteAllText($GoSrc, $goText, [System.Text.UTF8Encoding]::new($false))

$GoLib = Join-Path $StageDir "KR_BUILD\go_module\libkr_go.a"
Push-Location (Join-Path $StageDir "KR_BUILD\go_module")
& $GoExe build -buildmode=c-archive -o $GoLib .
if ($LASTEXITCODE -ne 0) { Pop-Location; throw "Go c-archive C-ABI rebuild failed!" }
Pop-Location

Write-Host "  Rust C-ABI archive: $RustLib ($([Math]::Round((Get-Item $RustLib).Length / 1MB, 2)) MB)"
Write-Host "  Go   C-ABI archive: $GoLib ($([Math]::Round((Get-Item $GoLib).Length / 1MB, 2)) MB)"

Write-Host "`n[4/5] Linking TRUE polyglot executable (kr_cpp.cpp + libkr_rust.a + libkr_go.a)..."
$Gpp = Join-Path $TcBin "g++.exe"
$ExeOut = Join-Path $DistDir "KR3DCharacterStudio.exe"

& $Gpp -std=c++20 -O3 -Wall -Wextra -Wno-unused-parameter `
    $CppGen $RustLib $GoLib `
    "-I$StageDir" "-I$StageDir\KR_BUILD" "-I$TcInc" "-L$TcLib" `
    "-Wl,--allow-multiple-definition" `
    "-lSDL3" "-lopengl32" "-lgdi32" "-lpsapi" "-lwinmm" "-lws2_32" "-luserenv" "-lntdll" "-lbcrypt" `
    -o $ExeOut

if ($LASTEXITCODE -ne 0) { throw "Polyglot link failed with exit code $LASTEXITCODE" }

Write-Host "`n[5/5] Staging ALL portable runtime DLLs..."
$RuntimeDlls = @("SDL3.dll", "libgcc_s_seh-1.dll", "libiconv-2.dll", "libstdc++-6.dll", "libwinpthread-1.dll")
foreach ($dll in $RuntimeDlls) {
    $src = Join-Path $TcBin $dll
    if (Test-Path $src) {
        Copy-Item -Force $src (Join-Path $DistDir $dll)
        Write-Host "  + $dll"
    }
}

$exeSize = [Math]::Round((Get-Item $ExeOut).Length / 1MB, 2)
Write-Host "`nTRUE POLYGLOT BUILD SUCCESSFUL!"
Write-Host "  Components: C++20 (kr_cpp.cpp) + Rust (libkr_rust.a) + Go (libkr_go.a)"
Write-Host "  NO standalone_main.cpp C++ shim used!"
Write-Host "  Artifact:   $ExeOut ($exeSize MB)"
