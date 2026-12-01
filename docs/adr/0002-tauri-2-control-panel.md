---
status: accepted
date: 2026-11-27
deciders: [Mesut]
---

# 0002: Tauri 2 for the optional control panel

## Context and Problem Statement

The 4.0 design has an optional control panel (tray or menu bar) for health, sync and backup,
approvals, the Soul and agent editor, history and diff, search and a command palette. It is built in
phase P6 (PRD-080), after the chat path is complete. The panel is only a view over the same API as
the CLI and MCP (design principle 3). The choice of desktop shell must be fixed now, because the
Rust core (ADR 0001) and the release pipeline (ADR 0009) depend on it.

## Decision Drivers

* The panel reuses the Rust core directly, without a second runtime that duplicates the engine.
* Runs on macOS x64, macOS arm64, Windows x64 and Linux x64 from one code base.
* Small installed size and low idle memory. These are not measured yet; they are measured at P6
  before the choice is final.
* The app never has a feature the CLI or MCP lacks (design principle 3).

## Considered Options

* Option 1: Tauri 2 (Rust backend, system web view).
* Option 2: Electron (bundled Chromium and Node.js).
* Option 3: No desktop app; CLI, MCP and chat only.

## Decision Outcome

Chosen option: "Option 1: Tauri 2", because it shares the Rust core without a second runtime, targets
the four platforms from one code base, and keeps the panel a thin view. Option 2 duplicates the
runtime and ships a full browser engine per release. Option 3 is kept as the fallback: the chat path
(P2) is complete without the panel, so the panel can be dropped if P6 does not pass its audit.

### Consequences

* Good: the panel calls the same Rust API as the CLI; no second implementation of the logic.
* Good: one code base for four targets.
* Bad: the web view differs per platform (WebKit on macOS, WebView2 on Windows, WebKitGTK on Linux),
  so UI testing must run on all four.
* Bad: the panel's frontend stack is a new dependency surface to audit (PRD-080, PRD-071).

### Confirmation

* Checked by: PRD-080 acceptance criteria (every panel action maps to an API call that the CLI or MCP
  also exposes), checked by the P6 phase audit (`docs/audit/phase-6.md`) and by the four-platform
  run of the UI smoke test. Test IDs are assigned when PRD-080 is written.

## Pros and Cons of the Options

### Option 1: Tauri 2

* Good, because the backend is the Rust core and the release targets are the same four.
* Good, because it uses the system web view and so does not bundle a browser engine.
* Bad, because web view behaviour differs per platform and needs testing on each.

### Option 2: Electron

* Good, because the rendering behaviour is the same on every platform.
* Good, because the ecosystem for panels and tray apps is large.
* Bad, because it bundles Chromium and Node.js, and the Rust core would be reached through a bridge.

### Option 3: No desktop app

* Good, because there is nothing to build, sign or audit beyond the CLI and MCP.
* Good, because the design says the app is optional.
* Bad, because a GUI for approvals, diffs and the Soul editor is a stated goal (design section 5).

## More Information

* Related: PRD-080; design sections 3, 5 and 14 (phase P6); ADR 0008 (app after the chat path).
* Revisit: before P6 starts, with the measured size and idle memory of a prototype.
