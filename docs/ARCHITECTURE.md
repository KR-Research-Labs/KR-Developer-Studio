# Architecture — KR Developer Studio v1.0.0

KR Developer Studio separates versionable source code (Git repository) from heavy precompiled toolchains and runtimes (GitHub Release offline package).

## Component Layers

1. **Host IDE (External Prerequisite)** — Google Antigravity Desktop / CLI loads the three plugins from `%USERPROFILE%\.gemini\config\plugins\`.
2. **Plugin Layer**
   - `kr-compile` (`/kr-compile`) — rules, skill, and `kr_tool.py` CLI wrapping the KR Compiler IDE.
   - `tri-agent-orchestrator` (`/orchestrate`) — fixed worker pool (`max_workers = 3`), `planner` / `implementer` / `reviewer` agent definitions, isolated Git worktrees, approval gates, and local web dashboard (`127.0.0.1:47890`).
   - `kr-blender-studio` (`/kr-blender-studio`) — MCP server exposing 18 Blender tools, addon, and native C++20 bridge.
3. **Engine & Toolchain Layer (Release Offline Archive)**
   - **KR Compiler IDE v4.3.2**: OpenJDK runtime, `KR-Compiler-IDE.jar`, MinGW-w64, Cargo/Rust, Go, Zig, SDL3.
   - **KR Blender Studio v1.0.0**: Python MCP server (`mcp_server.py`), Blender worker, native C++20 bridge.
4. **Unified Installer (`installer/main.kr`)**
   - Self-hosted 4-language (`C++20` + `Rust` + `Go` + `Python-AOT`) native Windows x64 executable that copies selected components, rewrites absolute paths dynamically, validates prerequisites, and writes `install-manifest.json`.
5. **Reference Application (`examples/KR-3D-Character-Studio`)**
   - OpenGL 3.3 Core application with GPU skinning and true C++20/Rust/Go linkage demonstrating all three plugins working together.
