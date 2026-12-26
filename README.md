# KR Developer Studio

**Version 1.0.0**  
**KR Research Labs**

### AI-assisted native software and 3D development ecosystem

> *Notice / Hinweis:* **KR Developer Studio** is an independent research and development ecosystem by **KR Research Labs**. It provides custom extensions and tooling for **Google Antigravity** and is **not** an official Google product.  
> **KR Developer Studio** ist ein eigenständiges Forschungs- und Entwicklungsprojekt von **KR Research Labs**. Es stellt eigene Erweiterungen für **Google Antigravity** bereit und ist **kein** offizielles Google-Produkt.

---

![KR 3D Character Studio — Start Menu](assets/screenshots/01_start_menu.png)

## Overview / Überblick

**English:**  
KR Developer Studio v1.0.0 unifies four Antigravity plugins, their underlying native engines, a reference 3D application (**KR 3D Character Studio**), and a self-hosted 4-language offline installer into one reproducible Windows 11 x64 development ecosystem.

**Deutsch:**  
KR Developer Studio v1.0.0 bündelt vier Antigravity-Plugins, die zugehörigen nativen Entwicklungsengines, eine vollständige 3D-Referenzanwendung (**KR 3D Character Studio**) sowie einen in vier KR-Sprachen selbst entwickelten Offline-Installer zu einem reproduzierbaren Windows-11-x64-Ökosystem.

---

## Architecture / Architektur

```mermaid
flowchart TD
    AG["Google Antigravity Desktop / CLI"]
    AG --> P1["/kr-compile\nKR Compiler IDE v4.3.2"]
    AG --> P2["/orchestrate\nTri-Agent Orchestrator v1.0.0"]
    AG --> P3["/kr-blender-studio\nKR Blender Studio v1.0.0"]
    AG --> P4["/mre-axioma\nMath_re Research + AXIOMA"]

    P1 --> C1["C++20 · Rust · Go · Python-AOT\nNative Windows x64 / Linux / Android"]
    P2 --> C2["Planner · Implementer · Reviewer\nIsolated Git Worktrees · max_workers=3"]
    P3 --> C3["Local Blender MCP Server\n18 Tools · GLB / Rigging / Animation"]
    P4 --> C4["1.2M+ formula corpus · numerical falsification\nrole revision · local Lean status"]

    C1 --> REF["KR 3D Character Studio v1.0.0\nOpenGL 3.3 · GPU Skinning · 69 Meshes"]
    C2 --> REF
    C3 --> REF

    INST["KR-Developer-Studio-Setup-v1.0.0.exe\n(Built with KR Compiler v4.3.2 · 4 Languages)"] --> P1
    INST --> P2
    INST --> P3
    INST --> P4
```

---

## Core Components / Hauptkomponenten

### 1. KR Compiler IDE (`v4.3.2`) — `/kr-compile`
- **EN:** Multilingual native software development uniting **C++20, Rust, Go, and Python-AOT** inside `.kr` source files with automatic C-ABI bridge generation (`kr_bridge.h`).
- **DE:** Sprachübergreifende native Softwareentwicklung mit **C++20, Rust, Go und Python-AOT** in `.kr`-Quelldateien inklusive automatischer C-ABI-Brückenerzeugung (`kr_bridge.h`).

### 2. Tri-Agent Orchestrator (`v1.0.0`) — `/orchestrate`
- **EN:** Fixed-pool multi-agent orchestration (default `max_workers = 3`: `planner`, `implementer`, `reviewer`), isolated Git worktrees per task, shared state store (`.orchestrator/`), approval gates (`terminal`, `network`, `git-push`), and a local progress dashboard (`http://127.0.0.1:47890`).
- **DE:** Parallele KI-Agenten mit festem Worker-Pool (Standard `max_workers = 3`: `planner`, `implementer`, `reviewer`), isolierten Git-Worktrees pro Aufgabe, gemeinsamem Statusspeicher (`.orchestrator/`), Freigabegrenzen (`terminal`, `network`, `git-push`) und lokalem Fortschritts-Dashboard (`http://127.0.0.1:47890`).

### 3. KR Blender Studio (`v1.0.0`) — `/kr-blender-studio`
- **EN:** Local Blender MCP integration exposing **18 MCP tools** for 3D modeling, materials, rigging, animation, rendering, validation, and GLB export.
- **DE:** Lokale Blender-Integration mit **18 MCP-Werkzeugen** für dreidimensionale Modellierung, Materialien, Rigging, Animationen, Rendering, Validierung und GLB-Export.

### 4. MRE AXIOMA Research (`v1.0.0`) — `/mre-axioma`
- **EN:** Local, source-bound mathematical research backed by the canonical Math_re formula corpus, hypothesis discovery, numerical falsification, role revisions and explicit local Lean proof status.
- **DE:** Lokale, quellengebundene mathematische Forschung mit dem kanonischen Math_re-Formelkorpus, Hypothesengenerierung, numerischer Falsifikation, Rollenrevisionen und explizitem lokalem Lean-Status.

---

## Unified Offline Installer / Gemeinsamer Offline-Installer

The installer `KR-Developer-Studio-Setup-v1.0.0.exe` (7.94 MB) is itself written in **KR Unified Language** (`C++20` + `Rust` + `Go` + `Python-AOT`) and compiled with **KR Compiler IDE v4.3.2**.

- Native Windows 11 x64 executable (no external installer framework)
- Selective or full installation (`kr-compile`, `orchestrate`, `kr-blender-studio`, `mre-axioma`)
- Interactive wizard & unattended CLI mode (`--components`, `--install-dir`, `--plugins-dir`, `--yes`, `--dry-run`, `--check`, `--self-test`)
- Default target path: `H:\KR-Developer-Studio` (user-configurable)
- Dynamic path rewriting for `kr_tool.py`, `set-kr-env.bat`, `orchestrator.cmd`, and Blender `mcp_config.json`
- Writes `install-manifest.json`

---

## Quick Start & Offline Installation / Schnellstart

### System Requirements / Systemvoraussetzungen
- **Windows 11 x64**
- **Google Antigravity** (Desktop App — external prerequisite, not bundled)
- **Blender 4.x / 5.x** (external prerequisite for `kr-blender-studio`, not bundled)
- **Python 3.10+** (for `kr_tool.py` and `orchestrator.py` helper CLIs)
- **~6 GB free disk space** on `H:` (including the 1.49 GB Math_re formula corpus)

### Install from Release Artifacts / Installation aus dem Release
1. Download the release artifacts from **Releases → `v1.0.0`**.
2. Reconstruct & verify the offline payload:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\scripts\restore-offline-package.ps1 `
     -ArtifactsDir "H:\KR-Downloads" `
     -ExtractTo "H:\KR-Plugins-Sources-Restored"
   ```
3. Run the installer (isolated or default):
   ```powershell
   .\KR-Developer-Studio-Setup-v1.0.0.exe `
     --components all `
     --source-dir "H:\KR-Plugins-Sources-Restored" `
     --install-dir "H:\KR-Developer-Studio"
   ```
   For details see [docs/OFFLINE-INSTALLATION.md](docs/OFFLINE-INSTALLATION.md) and [docs/INSTALLATION.md](docs/INSTALLATION.md).

---

## Antigravity Plugin Commands

| Command | Plugin | Purpose |
|---|---|---|
| `/kr-compile` | `kr-compile` | Validate, scaffold, build, and repair multilingual `.kr` projects |
| `/orchestrate` | `tri-agent-orchestrator` | Coordinate `planner`, `implementer`, and `reviewer` in isolated Git worktrees |
| `/kr-blender-studio` | `kr-blender-studio` | Create, rig, animate, validate, render, and export original 3D assets |
| `/mre-axioma` | `mre-axioma` | Develop source-bound Math_re hypotheses, test them, revise them and report Lean status |

---

## Reference Project: KR 3D Character Studio (`v1.0.0`)

| Metric | Verified Value |
|---|---|
| Total Meshes | **69** (`kr_nexus.glb`: 37, `kr_research_lab.glb`: 32) |
| Total Triangles | **11,382** (`kr_nexus.glb`: 7,176, `kr_research_lab.glb`: 4,206) |
| Skeleton Bones | **17** |
| Animation Clips | **5** (`Idle`, `Walk`, `Run`, `Turn`, `Wave`) |
| Renderer | Native **OpenGL 3.3 Core** with **GPU Skinning** |
| Runtime | True C++20 / Rust / Go linkage + full runtime DLLs (`SDL3.dll`, MinGW runtime) |

| Start Menu | Idle (Third-Person) | Wave Animation | Lab Inspect |
|---|---|---|---|
| ![Start Menu](assets/screenshots/01_start_menu.png) | ![Idle](assets/screenshots/02_idle_third_person.png) | ![Wave](assets/screenshots/06_wave_fixed_a.png) | ![Lab Inspect](assets/screenshots/07_inspect_lab.png) |

---

## Verified Test Summary / Testergebnisse

Full report with clear separation between historical and re-executed tests: [docs/TEST-REPORT.md](docs/TEST-REPORT.md).

- **KR Developer Studio Installer (`v1.0.0`):** 31 KR symbols, 4 languages, `kr check` PASS, Windows x64 build PASS, `--self-test` PASS, Readiness Score `100/100`, `--dry-run` PASS, isolated real install in **56 s** (with dynamic path rewriting, `kr doctor` ready, `orchestrator.cmd` verified, and valid Blender `mcp_config.json`).
- **KR 3D Character Studio (`v1.0.0`):** Historical 5-minute stability soak (17,952 frames, ~60 FPS, ~161 MB RAM, Exit 0) documented separately from the later Clean-PATH and live render verification of the corrected polyglot executable.

---

## Documentation / Dokumentation

- [ARCHITECTURE.md](docs/ARCHITECTURE.md)
- [INSTALLATION.md](docs/INSTALLATION.md)
- [OFFLINE-INSTALLATION.md](docs/OFFLINE-INSTALLATION.md)
- [ANTIGRAVITY-INTEGRATION.md](docs/ANTIGRAVITY-INTEGRATION.md)
- [USER-GUIDE.md](docs/USER-GUIDE.md)
- [DEVELOPER-GUIDE.md](docs/DEVELOPER-GUIDE.md)
- [TEST-REPORT.md](docs/TEST-REPORT.md)
- [KNOWN-LIMITATIONS.md](docs/KNOWN-LIMITATIONS.md)
- [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md)
- [CHANGELOG.md](CHANGELOG.md)

## Known Limitations / Bekannte Grenzen

See [docs/KNOWN-LIMITATIONS.md](docs/KNOWN-LIMITATIONS.md). In particular, **Google Antigravity** and **Blender** must be installed separately, and precompiled toolchains/runtimes are distributed via GitHub Release archives rather than Git history.
