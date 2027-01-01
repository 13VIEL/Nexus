# Nexus (`nx`)

A fast, lightweight C++ reverse engineering and binary analysis toolkit featuring multi-architecture decoders, an x86 assembler, a call graph builder, and C++ RTTI class recovery[cite: 7, 8, 9, 10, 11, 12, 13, 14, 15, 16].

![Platform](https://img.shields.io/badge/platform-Windows%2064--bit-blue)
![Language](https://img.shields.io/badge/language-C%2B%2B20-orange)
![License](https://img.shields.io/badge/license-MIT-green)

## Overview

Nexus (`nx`) is built for low-level binary inspection, providing clean programmatic APIs and core analysis components without heavy external dependencies.

## Features

* **Multi-Architecture Disassemblers**
  * **x86 / x86-64 (`arch_x86.cpp`):** Table-driven decoder supporting Legacy, REX, VEX, x87, SSE, and AVX instructions. EVEX prefixes are decoded for exact instruction length only (operands are omitted).
  * **MIPS (`arch_mips.cpp`):** Supports MIPS32 and MIPS64 up to Release 2 with scalar FPU, delay slots, and both big/little-endian byte orders.
  * **RISC-V (`arch_riscv.cpp`):** Supports RV32 and RV64 (`I`, `M`, `A`, `F`, `D`, `C`, `Zicsr`, `Zifencei`) with automatic expansion of compressed instructions prior to decoding.
  * **Shared RISC Layer (`arch_text.hpp`):** Unified operand building and formatting across ARM, MIPS, and RISC-V decoders.
* **x86 Assembler (`assembler.hpp`, `assembler.cpp`)**
  * Encodes single x86/x86-64 instructions into raw bytes using disassembler-style syntax.
  * Supports `lock`, `rep`, `repne` prefixes, RIP-relative addressing, XMM operands, and expression evaluation.
* **Call Graph Builder (`callgraph.hpp`, `callgraph.cpp`)**
  * Constructs call and tail-call graphs from analyzed functions.
  * Tracks unresolved indirect targets per function and provides level-based neighborhood queries via `around()`.
* **C++ Class & RTTI Recovery (`classes.hpp`, `classes.cpp`)**
  * Recovers class hierarchies, base class offsets, and virtual function tables (`vtables`) from **PE** (MSVC RTTI) and **ELF** (Itanium ABI) binaries.
* **Windows 64-bit Debugger**
  * Supports conditional breakpoints, hardware watches, and execution tracing (~14,000–15,000 steps/sec)[cite: 1, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16].

## Architecture & Limitations

| Component | Supported | Not Supported / Limitations |
| :--- | :--- | :--- |
| **x86 / x86-64 Decoder** | Legacy, REX, VEX, x87, SSE, AVX | EVEX operand formatting (length only) |
| **MIPS Decoder** | MIPS32/64 (up to R2), scalar FPU | Release 6, microMIPS, MIPS16, DSP/MSA |
| **RISC-V Decoder** | RV32/64 I, M, A, F, D, C, Zicsr, Zifencei | Vector & other unimplemented extensions |
| **x86 Assembler** | Core integer, branches, stack, common SSE | Full VEX/EVEX & advanced system instructions |
| **Decompiler** | x86-64, x86-32, ARM64 | ARM32, MIPS, RISC-V (disassembly only) |
| **Debugger** | Windows 64-bit binaries & DLLs | 32-bit targets[cite: 1, 7, 8, 10, 11] |

> **Note:** On Windows, MSVC symbol demangling in `classes.cpp` relies on `UnDecorateSymbolName` guarded by a mutex (`dbghelp` is single-threaded)[cite: 15].

## Documentation

* [`ACCURACY.md`](ACCURACY.md) — Detailed accuracy benchmarks, roundtrip test results, and known analysis edge cases[cite: 1].

## License

Add a `LICENSE` file (e.g., MIT) before publishing publicly.
