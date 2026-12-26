# Developer Guide — KR Developer Studio v1.0.0

## Rebuilding the Offline Installer
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\build-installer.ps1
```
The installer (`installer/main.kr`) uses:
- **Rust** (`rust_validate_component_mask`, `rust_count_selected_components`, `rust_validate_install_path_len`, `rust_installer_probe`)
- **Go** (`go_select_install_step`, `go_estimate_required_mb`, `go_installer_probe`)
- **Python AOT** (`python_check_readiness`) — avoid Python inline ternary (`a if c else b`) for AOT bridge compatibility; use standard `if/else` blocks
- **C++20** (`krs::Options`, Windows detection, `robocopy`, dynamic `mcp_config.json` & `kr_tool.py` rewriting)

## Rebuilding Release Artifacts
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\build-release.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\verify-release.ps1 -ArtifactsDir "H:\KR-Developer-Studio-Release\artifacts"
```

## Working Rules
- Keep all temporary, build, and release staging files on `H:`.
- Never commit secrets, personal `%USERPROFILE%` paths, `KR_BUILD/`, or multi-GB toolchains to Git history.
- Keep existing engine source snapshots intact unless performing an explicit versioned release update.
