# Accuracy Matrix

> **Environment:** Measured on a single 16-core Windows 11 machine using Release builds.
> **Versions:** Decompiler, call graph, speed, debugger, class recovery, and Python numbers reflect **v0.4.0** unless explicitly noted as **v0.5.0**. Decompiler roundtrip checks were re-verified in v0.5.0 with identical results. x86/ARM64 decoder tables and the self-debugging run of `nexus.exe` are from **v0.3.0** and were not repeated.
> **Note:** A dash (`-`) indicates *not measured*. No values are estimated.

---

## 1. Platform & Architecture Support

| Architecture / Format | Load, Symbols, Strings | Disassembly, Functions, CFG, Xrefs | Decompiler & IR | Debugger |
| :--- | :---: | :---: | :---: | :---: |
| **x86-64** (PE, ELF, Mach-O) | Yes | Yes | Yes | PE only (EXE/DLL) |
| **x86-32** (PE, ELF) | Yes | Yes | Yes | No |
| **ARM64** (PE, ELF, Mach-O) | Yes | Yes | Yes | No |
| **ARM32 / Thumb** (ELF) | Yes | Yes (no NEON) | No | No |
| **RISC-V 32 / 64** (ELF) | Yes | Yes | No | No |
| **MIPS** (ELF) | Yes | Yes (hand-made examples only) | No | No |

* **Untested:** ARM32 in PE/Mach-O containers, and stripped ARM32 binaries without symbols (symbols are required to distinguish ARM from Thumb code).

---

## 2. Decompiler

### Behavioral Equivalence (Roundtrip Test)
`tests/roundtrip/run.py` decompiles 11 known functions, recompiles the generated C with `clang`, and compares return values and memory state across **3,000 random inputs** each.

| Compiled Target | Equivalent | Untestable | Wrong |
| :--- | :---: | :---: | :---: |
| x86-64: MSVC `/O2`, `/O1`, `/Od`; `clang -O0` | 44 / 44 | 0 | 0 |
| x86-64: `clang -O2` (PE, ELF, Mach-O) | 30 / 33 | 3 | 0 |
| ARM64: `clang -O2` (PE, ELF, Mach-O) | 30 / 33 | 3 | 0 |
| ARM64: `clang -Os`, `-O0` (ELF) | 22 / 22 | 0 | 0 |
| x86-32: MSVC `/O2`, `/O1`, `/Od`; `clang -O0` ELF | 44 / 44 | 0 | 0 |
| x86-32: `clang -O2` (PE, ELF) | 20 / 22 | 2 | 0 |

* All 8 untestable cases belong to `f_bytes`, which `clang` vectorizes into SIMD; SIMD instructions are emitted as named machine operations rather than compilable C.
* Non-Windows outputs are compared against the MSVC `/Od` build of the same source.
* **Scope:** These 11 small functions do not cover C++ classes, exceptions, floating-point operations, or large real-world programs.

### Real-World C Generation Coverage
Measures how many functions produced C output (*does **not** guarantee semantic correctness*). *Complete* means no operation required fallback to `__asm` or named machine operations.

| Binary | Functions | C Produced | Complete |
| :--- | :---: | :---: | :---: |
| `ntdll.dll` (x64) | 4,704 | 4,704 | 3,314 |
| `ucrtbase.dll` (x64) | 5,037 | 5,036 | 4,648 |
| `user32.dll` (x64) | 3,248 | 3,248 | 3,054 |
| `kernel32.dll` (x64) | 2,642 | 2,642 | 2,573 |
| `ntdll.dll` (x86-32) | 4,779 | 4,708 | 3,857 |
| `ucrtbase.dll` (x86-32) | 5,373 | 5,340 | 4,554 |
| `user32.dll` (x86-32) | 4,322 | 4,222 | 3,906 |
| `kernel32.dll` (x86-32) | 2,912 | 2,912 | 2,783 |
| `mt.exe` (ARM64) | 4,403 | 4,403 | 3,249 |

* On x86-32, call argument counts and 64-bit return values are inferred from surrounding context and may be inaccurate.

---

## 3. Decoder Accuracy (vs. `llvm-objdump 22`)

| Binary | Instructions | Different Name | Different Length | Rejected |
| :--- | :---: | :---: | :---: | :---: |
| `ntdll.dll` (x64) | 428,997 | 620 | 1,069 | 1 |
| `ucrtbase.dll` (x64) | 311,118 | 1,177 | 139 | 4 |
| `ucrtbase.dll` (x86-32) | 399,989 | 2,173 | 538 | 21 |
| `mt.exe` (ARM64) | 358,349 | 3,277 | 0 | 1 |

* **x64:** Differences stem from naming conventions (`movabs` vs. `mov`), `objdump` printing `lock` separately, and newer instructions (EVEX, `monitorx`, `mwaitx`) shown generically.
* **x86-32:** Many differences are inline data inside the code section decoded by both tools.
* **ARM64:** Differences are words rendered as `.inst` (mostly vector instructions and data). No ordinary instruction received an incorrect mnemonic.
* One "rejected" entry per file is `objdump`'s own header line. Only mnemonics and lengths were compared—not operands.
* ARM32, Thumb, and RISC-V decoders were validated against `llvm-objdump` on random instruction words during development. MIPS was verified only against fixed examples in `tests/tests.cpp` (no MIPS toolchain available).

---

## 4. Call Graph

A synthetic 300-function C program (compiled without inlining) was generated from a known random call list including multiplicity.

| Target Build | Source Edges | Exact | Missing / Wrong | Invented |
| :--- | :---: | :---: | :---: | :---: |
| MSVC `/O2`, x64 PE | 971 | 971 | 0 | 0 |
| MSVC `/Od`, x64 PE | 971 | 971 | 0 | 0 |
| `clang -O2`, x64 ELF | 971 | 971 | 0 | 0 |
| `clang -O2`, ARM64 ELF | 971 | 971 | 0 | 0 |
| ARM32, Thumb, Thumb `-Os` (ELF) | 971 each | 971 each | 0 | 0 |
| RISC-V 64, 64 (no-relax), 32 (ELF) | 971 each | 971 each | 0 | 0 |

* Includes 30 indirect calls via function pointers (targets resolved at runtime; counted and noted beneath the graph, not drawn). Tail calls are rendered in bronze.
* **Rendering Performance:** On `ntdll.dll`, a scroll/repaint step takes **11 ms** (17 ms with up to 384 boxes per column).

---

## 5. C++ Class & RTTI Recovery

* Extracted directly from compiler-emitted RTTI (never guessed). Binaries built with `/GR-` or `-fno-rtti` yield no results.
* Tested with single, multiple, and virtual inheritance across MSVC (x64, x86) and `clang` (x86-64, ARM64, ARM32 ELF); all names, base offsets, and vtables matched the source.
* **Not Supported:** Mach-O. Unnamed virtual functions are numbered (e.g., `Dog::v1`).

---

## 6. Analysis Speed

| Binary | Functions | Instructions | Time |
| :--- | :---: | :---: | :---: |
| `ntdll.dll` (x64) | 4,704 | 375,672 | 75 ms |
| `ucrtbase.dll` (x64) | 5,037 | 248,936 | 59 ms |
| `ntdll.dll` (x86-32) | 4,779 | 380,490 | 1,804 ms |
| `ucrtbase.dll` (x86-32) | 5,373 | 291,027 | 969 ms |
| `mt.exe` (ARM64) | 4,403 | 372,797 | 113 ms |

* Single-run measurements; actual times vary with system load. No cross-tool benchmarks were performed.

---

## 7. Debugger

Validated via `tests/debugger` across 12 runs (2 concurrent): **176–186 checks per run, 0 failures**.

### Core Capabilities (v0.4.0)
| Check | Result |
| :--- | :---: |
| Entry-point & breakpoint stop with accurate `rcx` argument | Pass |
| Step into, step over recursive call, step out (registers & return match) | Pass |
| 4 threads hitting one breakpoint 200 times (200 stops, none lost) | Pass |
| Concurrent breakpoint hits mixed with pauses and single-stepping | Pass |
| Pause running target, set live breakpoint, terminate | Pass |
| Handled exception passed through; unhandled exception breaks | Pass |
| Exit code preserved compared to non-debugged execution | Pass |
| Register, stack pointer, and memory modification reflect in output | Pass |
| Overwriting an instruction with a breakpoint preserves both | Pass |
| Writing to unreadable memory is safely rejected | Pass |
| Conditional breakpoints break only when true and count all hits | Pass |
| Hardware watches (write, access, execute); 5th watch rejected | Pass |
| XMM register inspection and modification | Pass |
| Switching active threads without dropping breakpoint hits | Pass |
| Attach to running process and cleanly detach | Pass |
| Debug loaded DLL from its entry point inside host process | Pass |

* **Self-Debugging:** Successfully ran `nexus.exe` (2,871 functions, multi-threaded) to normal exit using the standard Windows heap (0.3 s vs. 8.5 s with the default debug checking heap).
* **Attach Enumeration (v0.4.1):** Reduced from >1 s (v0.4.0) to ≤15 ms for processes and ≤141 ms for a DLL loaded in 85 processes.

### Added in v0.5.0
| Check | Result |
| :--- | :---: |
| 60-step trace matches 60 manual single-steps exactly | Pass |
| Trace over calls to return, until condition, or until breakpoint | Pass |
| Run to address with unchanged exit code | Pass |
| Log-only breakpoints (non-stopping) | Pass |
| Breakpoints in `kernelbase.dll` persist across runs without exposing `INT3` byte | Pass |
| Break on handled exceptions and module loads | Pass |
| Memory map (permissions, sections, thread stacks) and exact function search | Pass |
| Patched file bytes take effect upon launch | Pass |
| Suspended thread remains held and resumes upon detach | Pass |

* **Trace Speed:** ~14,000–15,000 steps/sec (capped at 200,000 recorded steps).
* **Fixed Race Condition:** Resolved a bug where a thread spawned while another stepped off a breakpoint could bypass it (3/230 runs under load prior to fix; 0/366 after fix).

### Debugger Limitations
* 64-bit Windows targets only (including attach). Target runs with current user privileges (no sandboxing) and child processes are not followed.
* Breakpoints in external DLLs do not support conditions or hit counts and persist until process exit.
* Attaching does not patch modified bytes into the live target. Register edits on threads waiting inside Windows calls may not persist.
* No anti-anti-debugging stealth; untested on large commercial binaries.

---

## 8. Assembler

* Re-assembled `nexus.exe`'s own disassembly and compared text output: **306,418 / 307,203 instructions (99.7%)** roundtripped identically with **0 mismatches**.
* The remaining 785 unsupported instructions are mostly AVX and some SSE encodings.
* Supports **x86 and x86-64 only**. Encodings may differ from the original bytes while representing the same instruction. Patching does not relocate subsequent code (longer instructions overwrite following ones, with UI notification).

---

## 9. Plugins, Python API & Projects

* **Python & Plugins:** `tests/api_test.py` passes **28 checks** (including a full debugging session). `tests/tests.cpp` verifies example plugin/script execution and error reporting. Plugin DLLs run in-process; scripts run out-of-process.
* **Projects:** Tested saving/reopening names, notes, and breakpoints, relocating both files, and reopening after binary modification (warning displayed). **2,000 corrupted project files** were rejected or handled without crashing.

---

## 10. Known Issues

* **ARM64 Code Sharing:** In `mt.exe`, **20,543 / 351,298 instructions (5.8%)** overlap across multiple functions (improved from v0.3.0).
* **ARM64X Hybrid Binaries:** The x64 slice is skipped with a warning.
* **Fuzzing:** 6,610 malformed-file checks pass in `tests/tests.cpp`, though no extended fuzzing campaign has been run.
* **Fixed Crash:** Stack exhaustion when recovering very large functions (v0.3.0) was resolved in v0.4.0 with regression tests.

---

## 11. Not Implemented

* Vulnerability scanning, binary similarity/diffing, and compiler fingerprinting.
* Symbolic execution and taint analysis (the *Values* tab tracks intra-procedural argument origins only).
* Decompilation (C recovery) for ARM32, MIPS, and RISC-V.
* NEON support on ARM32 and 32-bit process debugging.[cite: 17]
