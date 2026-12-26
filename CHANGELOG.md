# Changelog

All notable changes to **KR Developer Studio** are documented in this file.

## [1.0.0] - 2026-12-26

### Added
- **Unified repository layout** under `KR-Research-Labs/KR-Developer-Studio` combining all three Antigravity plugins, versionable source code, documentation, scripts, and the reference project.
- **KR Compiler IDE v4.3.2** (`/kr-compile`) plugin and source snapshot (toolchain/runtime distributed in release offline archive).
- **Tri-Agent Orchestrator v1.0.0** (`/orchestrate`) plugin with `planner`, `implementer`, and `reviewer` agents, fixed `max_workers` pool, isolated Git worktrees, approval gates (`terminal`, `network`, `git-push`), and local web dashboard.
- **KR Blender Studio v1.0.0** (`/kr-blender-studio`) plugin, MCP server (18 tools), Blender addon, and native C++20 bridge sources.
- **KR Developer Studio Offline Installer v1.0.0** (`installer/main.kr`): 4-language (`C++20`, `Rust`, `Go`, `Python-AOT`) native Windows x64 executable with interactive wizard, CLI mode, prerequisite check, self-test, dry-run, dynamic path rewriting, and `install-manifest.json`.
- **Reference project `examples/KR-3D-Character-Studio`** (`v1.0.0`): OpenGL 3.3 GPU-skinned 3D application (69 meshes, 11,382 triangles, 17 bones, 5 animation clips) with full release ZIP containing compiled EXE and required runtime DLLs.
- **Release & recovery scripts**: `build-installer.ps1`, `build-release.ps1`, `verify-release.ps1`, `restore-offline-package.ps1`.
