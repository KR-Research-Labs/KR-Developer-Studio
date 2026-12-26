# Offline Installation & Recovery — KR Developer Studio v1.0.0

The offline package separates the full precompiled engines (~3.56 GiB uncompressed) from the lightweight Git repository.

## Release Artifacts
- `KR-Developer-Studio-Setup-v1.0.0.exe` — 4-language native Windows x64 installer
- `KR-Developer-Studio-Offline-v1.0.0.zip` (or `.part-001`, `.part-002` if split for GitHub's 2 GiB asset limit) — full offline engine & plugin payload
- `KR-Developer-Studio-Plugins-v1.0.0.zip` — plugins-only archive
- `KR-3D-Character-Studio-v1.0.0.zip` — complete reference project with compiled EXE and runtime DLLs
- `SHA256SUMS.txt` — SHA-256 checksums for every release asset
- `RELEASE-MANIFEST.json` — metadata and reconstructed archive hash

## Step-by-Step Recovery Without Original `H:\KR-Plugins-Sources`
```powershell
# 1. Verify checksums of all downloaded release files
powershell -ExecutionPolicy Bypass -File .\scripts\verify-release.ps1 -ArtifactsDir "H:\KR-Downloads"

# 2. Reconstruct split parts (if applicable), verify reconstructed SHA-256, and extract
powershell -ExecutionPolicy Bypass -File .\scripts\restore-offline-package.ps1 `
  -ArtifactsDir "H:\KR-Downloads" `
  -ExtractTo "H:\KR-Plugins-Sources-Restored"

# 3. Verify prerequisites with the installer
H:\KR-Downloads\KR-Developer-Studio-Setup-v1.0.0.exe `
  --source-dir "H:\KR-Plugins-Sources-Restored" `
  --install-dir "H:\KR-Developer-Studio" `
  --check

# 4. Run installation
H:\KR-Downloads\KR-Developer-Studio-Setup-v1.0.0.exe `
  --components all `
  --source-dir "H:\KR-Plugins-Sources-Restored" `
  --install-dir "H:\KR-Developer-Studio"
```

Note: The installer does **not** depend on the original private directory `H:\KR-Plugins-Sources` when `--source-dir` is specified.
