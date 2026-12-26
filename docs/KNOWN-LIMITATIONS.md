# Known Limitations — KR Developer Studio v1.0.0

1. **External Prerequisites Not Bundled:** **Google Antigravity** and **Blender** (4.x / 5.x) must be installed separately by the user.
2. **Offline Payload Split:** The full precompiled KR Compiler toolchain and runtimes (~3.56 GiB uncompressed) are distributed in GitHub Release archives (`KR-Developer-Studio-Offline-v1.0.0.zip` or `.part-XXX` split files) rather than inside normal Git history.
3. **Windows 11 x64 Primary Target:** The unified installer executable (`KR-Developer-Studio-Setup-v1.0.0.exe`) targets Windows 11 x64.
4. **Python AOT Subset:** Within `.kr` files, the Python AOT C++20 bridge works best with typed scalar functions and standard `if/else` control flow (avoid inline ternary expressions like `1 if cond else 0`).
5. **Precompiled Components:** Parts of the offline package (OpenJDK runtime, MinGW-w64, Cargo/Rust, Go, Zig, SDL3 DLLs, `KR-Compiler-IDE.jar`) are precompiled runtimes/toolchains and are explicitly documented as such rather than source code.
6. **Non-Google Product:** KR Developer Studio is an independent research project by **KR Research Labs** and is not affiliated with or officially endorsed by Google.
