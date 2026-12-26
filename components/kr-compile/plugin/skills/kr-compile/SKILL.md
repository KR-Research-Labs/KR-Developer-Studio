---
name: kr-compile
description: Expert skill for multilingual KR Unified Language (.kr) development, C++20/Rust/Go/Python fusion, project scaffolding, Windows KR Compiler builds, and build-error repair.
---

# KR Compiler IDE & Multilingual KR Programming Skill

Use this skill when developing, refactoring, reviewing, building, or repairing **KR Unified Language (`.kr`)** files and projects with the **Windows KR Compiler IDE**.

---

## 1. Core Principles of KR Unified Language (`.kr`)

In `.kr` files, **C++20**, **Rust**, **Go**, and **Python** are written together seamlessly in the same source file without decorators or synthetic macros (`@cpp`, `@rust`, `@go` are not needed).

- **C++20**: Controls memory layouts, tensors, SDL3 graphics, OS interfacing, and the single application entry point (`int main()`).
- **Rust**: Algorithmic core, mathematical validation, state transitions, cryptographic hashing (`fn`, `match`, immutable references).
- **Go**: Goroutines, channels, I/O orchestration, background queues, budget checks (`func`, channels).
- **Python**: Business logic and data transformations. Keep exposed ABI values primitive-only and let the KR compiler generate its AOT C++ bridge.

---

## 2. Cross-Language FFI Rules

1. **Unique Identifiers**: Every function name in C++, Rust, and Go within the project must be globally unique (e.g. `cpp_calc()`, `rust_verify()`, `go_admit()`).
2. **C-ABI Matching Types**:
   - `bool` <-> `bool` <-> `bool`
   - `int32_t` <-> `i32` <-> `int32`
   - `uint64_t` <-> `u64` <-> `uint64`
   - `double` <-> `f64` <-> `float64`
3. **Buffer Ownership**: "Who allocates, frees." Pass buffers as pointer + length (`const double* data, int32_t len` <-> `data: *const f64, len: i32`). Never pass `std::string` or `std::vector` by value over language borders.
4. **Single Entry Point**: Exactly one `main()`, usually in C++. Never write `func main()` in Go if C++ defines `main()`.
5. **No FFI Panics / Exceptions**: Do not throw C++ exceptions into Rust/Go; do not call `panic!` or `.unwrap()` in Rust FFI functions.

---

## 3. CLI Helper Tool (`kr`)

Run the bundled helper as `python skills/kr-compile/scripts/kr_tool.py` (or expose it as `kr` on the agent PATH):

```bash
# Validate syntax, entry points, and cross-language FFI:
kr check <file.kr or project_dir>

# Scaffold a new project (console, gui, or modular):
kr new MyProject --type console --dir C:\\src
kr new MyGuiApp --type gui --dir C:\\src
kr new MyForgeApp --type modular --dir C:\\src

# Check runtime/toolchain, build through the real compiler, then inspect its log:
kr doctor
kr build C:\\src\\MyProject --target WINDOWS
kr status /path/to/project/
```

---

## 4. Build-and-Repair Workflow

1. **Write or Refactor Code in Antigravity**:
   - Edit or create `.kr` files or `*.krproject` structures.
2. **Validate before building**:
   - Run `kr check <project>` to ensure zero naming collisions and clean C-ABI signatures.
3. **Compile with the real compiler**:
   - Run `kr build <project> --target WINDOWS` (or `LINUX` / `ANDROID`). Do not claim a build passed until it exits with code 0.
4. **Repair failures iteratively**:
   - On failure run `kr status <project>`, inspect `KR_BUILD/build.log`, repair source files (never generated files under `KR_BUILD/`), then repeat `check` and `build`.
5. **Report the artifact**:
   - State the artifact path printed by `kr build` and any target-specific limitations.
