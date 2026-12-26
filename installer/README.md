# KR Developer Studio — Offline Installer

Native Windows x64 offline installer compiled with the **KR Compiler IDE** from a single 4-language `.kr` source file (`C++20` + `Rust` + `Go` + `Python`).

## Components

1. **`kr-compile`** — KR Compiler IDE (`project/`) + Antigravity plugin (`plugin/`), dynamically updates `kr_tool.py` fallback compiler path and creates `set-kr-env.bat`.
2. **`orchestrate`** — Tri-Agent Orchestrator Antigravity plugin (`tri-agent-orchestrator`) + `orchestrator.cmd` wrapper.
3. **`kr-blender-studio`** — KR Blender Studio (`project/`) + Antigravity plugin (`plugin/`), dynamically regenerates `mcp_config.json` with the detected or specified Blender `python.exe` and target installation path.
4. **`mre-axioma`** — MathResearchEngine + AXIOMA project (`project/`) containing the canonical 1.49 GB Math_re SQLite corpus plus the Antigravity research plugin (`plugin/`).

## Usage

### Interactive Wizard
Double-click `KR_BUILD\kr-installer-*.exe` (or run without arguments) to pick components, target path, and Blender Python path interactively.

### CLI Options
```powershell
# Verify all 4 KR language boundaries
.\KR_BUILD\kr-installer-*.exe --self-test

# Check prerequisites and source packages
.\KR_BUILD\kr-installer-*.exe --check

# Safe dry-run simulation (no files modified)
.\KR_BUILD\kr-installer-*.exe --components all --install-dir "C:\KR-Developer-Studio" --dry-run

# Unattended install of selected components
.\KR_BUILD\kr-installer-*.exe --components kr-compile,orchestrate,mre-axioma --install-dir "H:\KR-Developer-Studio" --yes
```

## Build

```powershell
python "%USERPROFILE%\.gemini\config\plugins\kr-compile\skills\kr-compile\scripts\kr_tool.py" check H:\KR-Plugins-Sources\installer-kr
python "%USERPROFILE%\.gemini\config\plugins\kr-compile\skills\kr-compile\scripts\kr_tool.py" build H:\KR-Plugins-Sources\installer-kr --target WINDOWS
```
