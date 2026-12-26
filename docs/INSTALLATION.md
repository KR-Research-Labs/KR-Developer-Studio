# Installation Guide — KR Developer Studio v1.0.0

## Prerequisites (External, Not Bundled)
- **Windows 11 x64**
- **Google Antigravity** Desktop App
- **Blender 4.x / 5.x** (required only for `kr-blender-studio`)
- **Python 3.10+** (required for `kr_tool.py` and `orchestrator.py`)
- **~6 GB free space** on `H:` when installing `mre-axioma` (includes the 1.49 GB Math_re corpus)

## Quick Install (from Release v1.0.0)
1. Download all artifacts from the GitHub Release `v1.0.0` into `H:\KR-Downloads`.
2. Restore and verify the offline payload:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\scripts\restore-offline-package.ps1 `
     -ArtifactsDir "H:\KR-Downloads" `
     -ExtractTo "H:\KR-Plugins-Sources-Restored" `
     -Install `
     -InstallDir "H:\KR-Developer-Studio"
   ```
3. Restart Google Antigravity so newly installed plugins appear in **Customizations → Plugins**.

## Selective Component Install
```powershell
.\KR-Developer-Studio-Setup-v1.0.0.exe `
  --components kr-compile,orchestrate,mre-axioma `
  --source-dir "H:\KR-Plugins-Sources-Restored" `
  --install-dir "H:\KR-Developer-Studio"
```

## Isolated Test Install (Does Not Touch Live Plugins)
```powershell
.\KR-Developer-Studio-Setup-v1.0.0.exe `
  --components all `
  --source-dir "H:\KR-Plugins-Sources-Restored" `
  --install-dir "H:\KR-Developer-Studio-Test" `
  --plugins-dir "H:\KR-Developer-Studio-Test\_plugins" `
  --yes
```
