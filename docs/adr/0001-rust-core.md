---
status: accepted
date: 2026-11-27
deciders: [Mesut]
---

# 0001: Rust core for humona 4.0

## Context and Problem Statement

humona 3.x is one standard-library Python file. The cost of a prompt is dominated by re-scanning
notes, not by the language: `humona hint` takes 0.2-0.27 s warm and 0.56 s cold on 507 Markdown
files (312 searchable), while Python startup alone is 0.05 s. The 4.0 design needs a persistent
index, a file watcher, a local API, an MCP server and an embedding layer, with a hook p95 under
30 ms. The implementation language and process model of the core must be chosen before PRD-020
(Rust core) and PRD-021 (CLI parity) start.

## Decision Drivers

* Hook p95 under 30 ms on all four targets (design section 14, phase P1 check).
* One binary per target: macOS x64, macOS arm64, Windows x64, Linux x64, with no runtime to install.
* Parity with the 3.x golden tests before anything new (design principle 7).
* Memory safety for code that confines paths and writes user files (atomic writes, design section 5).
* Libraries exist for the search and embedding stack chosen in ADR 0003.

## Considered Options

* Option 1: Rust core (crate `humona-core`, daemon `humonad`).
* Option 2: Go core.
* Option 3: Stay on Python and add a persistent index.

## Decision Outcome

Chosen option: "Option 1: Rust core", because it meets the hook budget and the single-binary driver,
gives memory safety for path and file handling, and the search library chosen in ADR 0003 (tantivy)
is a Rust library. Option 2 meets the first two drivers, but would need bindings or a rewrite for the
search stack. Option 3 keeps the stdlib-only rule only by hand-building the index.

### Consequences

* Good: a persistent index held by `humonad` removes the per-prompt re-scan; hook clients stay thin
  (PRD-022).
* Good: one static binary per target simplifies the installers (PRD-091).
* Good: no garbage collector pauses in the file watcher and atomic-write code.
* Bad: contributors need Rust; the pool of contributors who know the 3.x Python code is not the same.
* Bad: two engines exist side by side until the migration is complete (design risk "two engines in
  parallel"; PRD-090).
* Bad: cross-compilation for four targets must be set up and kept green in CI (PRD-091).

### Confirmation

* Checked by: the PRD-020 and PRD-021 performance budget (hook p95 under 30 ms on four platforms,
  `tests/perf`), and the golden parity tests of PRD-011 run against the Rust binary. Test IDs are
  assigned when those PRDs are written.

## Pros and Cons of the Options

### Option 1: Rust core

* Good, because it meets the hook and memory budgets without a runtime.
* Good, because the search, SQLite, file-watching and MCP libraries named in the design exist for it.
* Bad, because development cost is higher and the contributor pool is smaller.

### Option 2: Go core

* Good, because it builds small static binaries and is quick to write.
* Bad, because the search and embedding libraries named in the design are Rust libraries, so the
  core would need bindings or reimplementation.

### Option 3: Stay on Python with a persistent index

* Good, because there is no rewrite and the 3.x golden tests keep running unchanged.
* Good, because the 0.05 s interpreter start is already measured.
* Bad, because a usable index and an embedding layer need third-party packages, which breaks the
  stdlib-only rule of 3.x; a hand-built index is a maintenance cost.
* Bad, because one binary per target is harder to produce from Python.

## More Information

* Related: PRD-020, PRD-021, PRD-022; design sections 3, 5 and 14.
* Measured 2026-11-27: Python start 0.05 s; `humona hint` 0.2-0.27 s warm, 0.56 s cold on 507 md files.
* Versions of the Rust toolchain and crates are pinned at P1 start in ADR 0013.
* Revisit: if the hook p95 budget is missed on any target after the persistent index is in place.
