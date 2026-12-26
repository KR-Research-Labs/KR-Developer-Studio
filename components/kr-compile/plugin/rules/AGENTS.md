# KR Unified Language & KR Compiler IDE Guidelines

> [!NOTE]
> This rule is loaded by the `kr-compile` plugin. It governs agent coding practices for the **KR Unified Language (`.kr`)**, modular projects (`*.krproject`), and integration with the **Windows KR Compiler IDE**.

---

## 1. Core Principles of KR Unified Language (`.kr`)

The KR Unified Language enables writing **C++20, Rust, Go, and Python** inside the same source file (`.kr`) or across modular `.kr` files without synthetic decorators (`@cpp`, `@rust`, `@go`). The KR Compiler automatically parses language segments, resolves cross-language calls, creates a standard C-ABI bridge (`kr_bridge.h`), and compiles native binaries or APKs.

### Language Roles & Strengths
- **C++20**: Memory buffers, vector/tensor math, SDL3 UI, OS integration, and program entry (`int main()`).
- **Rust**: Pure algorithmic computation, mathematical validation, cryptographic hashing, and state machines (`fn`, `match`, immutable references).
- **Go**: Concurrency, channels, background workers, threshold evaluation, I/O orchestration (`func`, goroutines).
- **Python**: Business logic and data transforms. Keep values crossing the generated bridge C-ABI compatible.

---

## 2. Cross-Language Calling Rules (FFI)

Functions in C++, Rust, and Go can directly invoke each other across language borders. The agent MUST adhere to these rules:

1. **Global Identifier Uniqueness**:
   Every exported function across all three languages must have a unique name.
   - ✅ Correct: `cpp_render_frame()`, `rust_compute_fft()`, `go_validate_job()`
   - ❌ Forbidden: Defining `compute()` in C++ and `compute()` in Rust.

2. **Primitive C-ABI Type Matching**:
   Only use C-compatible scalar types and raw pointers across language boundaries:
   | Semantic Type | C++20 | Rust | Go |
   |---|---|---|---|
   | Boolean | `bool` | `bool` | `bool` |
   | Signed 8-bit | `int8_t` | `i8` | `int8` |
   | Unsigned 8-bit | `uint8_t` | `u8` | `uint8` |
   | Signed 32-bit | `int32_t` | `i32` | `int32` |
   | Unsigned 32-bit | `uint32_t` | `u32` | `uint32` |
   | Signed 64-bit | `int64_t` | `i64` | `int64` |
   | Unsigned 64-bit | `uint64_t` | `u64` | `uint64` |
   | 32-bit Float | `float` | `f32` | `float32` |
   | 64-bit Float | `double` | `f64` | `float64` |
   | Void | `void` | `()` | (omitted) |

3. **Memory Ownership & Buffer Passing ("Who allocates, frees")**:
   - Never pass non-trivial C++ objects (`std::string`, `std::vector`) by value across language borders.
   - Pass buffers via raw pointer and length: `const double* data, int32_t len` (C++) <-> `data: *const f64, len: i32` (Rust).
   - The allocating language owns the memory. Rust and Go must never free C++ memory.
   - Go GC-managed pointers must never be retained in long-lived C++ global state.

4. **Single Entry Point (`main`)**:
   - Only ONE language may define `main()`, typically C++ (`int main(int argc, char* argv[])`).
   - Never write `func main()` in Go if C++ defines `main()`.

5. **Fault Isolation Across Borders**:
   - **No C++ Exceptions**: C++ functions called from Rust or Go must catch exceptions internally (`try/catch`) and return an error code or boolean.
   - **No Rust Panics**: Rust functions called from C++ or Go must not use `.unwrap()` or `panic!`. Use defensive checking and return error codes.

---

## 3. Project File Structures

### A. Single-File Project
```text
my-kr-project/
├── main.kr                # Single source file containing C++, Rust, and Go
├── kr-gui-target.txt      # Optional: contains 'gui' or SDL3 target flag
└── KR_BUILD/              # Created by compiler
    ├── build.log.txt      # Build log & diagnostics
    ├── build-result.json  # Output metadata ({ success, target, artifact })
    └── programm-android-arm64.apk / programm.exe / programm
```

### B. Modular Project (`*.krproject` / KR_FORGE Architecture)
```text
my-forge-project/
├── forge.krproject        # Declarative project configuration
├── main.kr                # Root entry point & cross-module orchestration
├── app/                   # Application lifecycle & configuration (.kr)
├── gui/                   # SDL3 / Canvas / UI rendering (.kr)
├── compute/               # High-performance computation kernels (.kr)
├── research/              # Mathematical models & formal logic (.kr)
├── orchestration/         # Job queue, workers, admission (.kr)
├── storage/               # Persistence, SQLite / binary caching (.kr)
└── KR_BUILD/              # Build directory & artifacts
```

### Sample `*.krproject` Format:
```toml
[project]
name = "MyForge"
version = "1.0.0"
entry = "main.kr"
target = "ANDROID" # ANDROID, WINDOWS, LINUX

[modules]
paths = ["app", "gui", "compute", "research", "orchestration", "storage"]

[dependencies]
sdl3 = true
vcpkg = ["opencl", "sqlite3"]

[build]
opt_level = 3
arm64_baseline = "armv8-a"
```

---

## 4. KR Compiler IDE Build and Repair

The Windows KR Compiler IDE is located through `KR_COMPILER_HOME` or its configured local path.
- Before the first build, run `kr doctor`; it must report a ready toolchain.
- Always run `kr check <project>` before building.
- Use `kr build <project> --target WINDOWS` (or `LINUX` / `ANDROID`) for the actual compiler pipeline. A successful check is not a successful build.
- On a failed build, read `KR_BUILD/build.log` with `kr status <project>`, fix source files outside `KR_BUILD/`, then repeat check and build until the compiler exits successfully.
- Report the artifact path produced by the compiler; never edit generated bridge or module files as a permanent fix.
