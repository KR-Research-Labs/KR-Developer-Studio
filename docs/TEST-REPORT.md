# Test Report — KR Developer Studio v1.0.0

This report strictly distinguishes **historical documented results** from **newly executed tests** during this release cycle.

---

## 1. KR Developer Studio Offline Installer (`v1.0.0`) — Newly Executed Tests

| Check | Result | Evidence |
|---|---|---|
| `kr check` | **PASS** | 31 symbols detected (Rust, Go, C++), 0 errors |
| `kr build --target WINDOWS` | **PASS** | Compiled `kr-developer-studio-installer-284ef965.exe` (7,944,169 bytes) with Rust (`libkr_rust.a`), Go (`libkr_go.a`), Python (`AOT_NATIVE_CPP20_BRIDGE`), and C++20 |
| `--self-test` | **PASS** | All 4 language boundaries verified at runtime (`probe=31`, `probe=51`, `readiness=100/75/0`) |
| `--check` | **PASS** | `Readiness Score: 100 / 100` (all 3 source packages, Antigravity plugins dir, Blender Python detected) |
| `--dry-run` | **PASS** | Exit code `0`, zero disk writes |
| Isolated real installation (`H:\KR-Developer-Studio-Test`) | **PASS** | Completed in **56 s**, exit code `0`, live global plugins untouched |
| Dynamic path rewriting | **PASS** | `kr_tool.py` line 330 updated to `H:\KR-Developer-Studio-Test\kr-compile`; valid `mcp_config.json` generated with target paths |
| Post-install `kr_tool.py doctor` | **PASS** | `Toolchain: ready` using `H:\KR-Developer-Studio-Test\kr-compile` |
| Post-install `orchestrator.cmd --help` | **PASS** | Executed cleanly with all subcommands |
| Post-install `mcp_config.json` JSON validation | **PASS** | Valid JSON pointing to detected Blender Python and installed `mcp_server.py` |

---

## 2. KR 3D Character Studio (`v1.0.0`) — Historical vs. Later Corrected Build

### A. Historical 5-Minute Stability Soak (Original Executable)
Documented in `examples/KR-3D-Character-Studio/docs/TESTPROTOKOLL.md`:
- Hardware: `AMD Radeon(TM) Graphics`, OpenGL 3.3.0 Core, `1280 × 720`
- Duration: **300 s** (17,952 frames, avg `16.6756 ms` / ~**60.0 FPS**, VSync ON)
- RAM: `166.09 MB → 161.25 MB` (no leak observed), **0 crashes**, exit code `0`
- Meshes: **69 total** (`kr_nexus.glb`: 37 meshes / 7,176 triangles; `kr_research_lab.glb`: 32 meshes / 4,206 triangles; total **11,382 triangles**)
- Rig & Animation: **17 skeleton bones**, **5 animation clips** (`Idle`, `Walk`, `Run`, `Turn`, `Wave`)

### B. Corrected Polyglot Release Executable (`dist/KR3DCharacterStudio.exe`)
- Separate from the historical 300 s soak of the original EXE.
- Features true C++20 / Rust / Go linkage and full required runtime DLLs (`SDL3.dll`, `libgcc_s_seh-1.dll`, `libiconv-2.dll`, `libstdc++-6.dll`, `libwinpthread-1.dll`).
- Included complete in the `KR-3D-Character-Studio-v1.0.0.zip` release artifact.

---

## 3. Release Verification Checklist
- Secret & personal-path scan on staged repository: **0 tokens**, **0 API keys**, **0 private keys**, **0 remaining personal user profile paths**.
- Release download, reconstruction, SHA-256 verification, and fresh clone check are executed immediately after publishing `v1.0.0` (results reported in the final release summary).
