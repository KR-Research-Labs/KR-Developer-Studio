# Third-Party Notices

**KR Developer Studio v1.0.0** (`KR Research Labs`) references, builds with, or bundles in its **Release Offline Archive** the following third-party software components. Each component remains subject to its own original license; no existing license terms are modified by this repository.

| Component | Distribution | License / Terms | Notes |
|---|---|---|---|
| **SDL3** (`SDL3.dll`, headers, static libs) | Release offline archive & `KR-3D-Character-Studio-v1.0.0.zip` | zlib License (license file bundled in original toolchain at `toolchain/licenses/sdl3/LICENSE.txt`) | Cross-platform windowing, input, and OpenGL context creation. |
| **MinGW-w64 / GCC Runtime** (`libgcc_s_seh-1.dll`, `libstdc++-6.dll`, `libwinpthread-1.dll`, `libiconv-2.dll`) | Release offline archive & `KR-3D-Character-Studio-v1.0.0.zip` | GPLv3 with GCC Runtime Library Exception / LGPL / MinGW-w64 licenses (as distributed by upstream toolchain) | Required native runtime DLLs for Windows x64 executables compiled with MinGW-w64. |
| **Rust Toolchain (Cargo / rustc)** | Release offline archive (`toolchain/rust/`) | Dual MIT / Apache-2.0 (upstream Rust license) | Used by KR Compiler IDE to compile Rust segments (`libkr_rust.a`). |
| **Go Toolchain** | Release offline archive (`toolchain/go/`) | BSD 3-Clause License (upstream Go license) | Used by KR Compiler IDE to compile Go segments (`libkr_go.a`). |
| **Zig Toolchain** | Release offline archive (`toolchain/zig/`) | MIT License (upstream Zig license) | Portable cross-compilation toolchain used by KR Compiler IDE. |
| **OpenJDK Runtime** | Release offline archive (`runtime/jdk/`) | GPLv2 with Classpath Exception (upstream OpenJDK license) | Bundled Java runtime executing `KR-Compiler-IDE.jar`. |
| **Android SDK / NDK components** | Release offline archive (`toolchain/android/` if present) | Apache-2.0 / Android SDK terms (as distributed upstream) | External Android build support. |
| **Google Antigravity** | **External prerequisite (NOT bundled)** | Proprietary (Google) | Host desktop IDE for plugins. KR Developer Studio is not an official Google product. |
| **Blender** | **External prerequisite (NOT bundled)** | GPLv3 (Blender Foundation) | Local 3D runtime invoked via `kr-blender-studio` MCP server. |

## Verification Note

Only components whose original source/runtime files were verified on disk are listed above. No new license has been invented or applied retroactively to upstream third-party binaries. For individual upstream license texts, refer to the respective `licenses/` directories inside the offline archive or the official upstream projects.
