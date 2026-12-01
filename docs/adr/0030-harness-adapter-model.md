---
status: proposed
date: 2026-11-27
deciders: [Mesut]
---

# 0030: Harness adapter model: capability detection, tagged reversible connect

## Context and Problem Statement

3.x wires humona into Claude Code by writing hook entries into one settings file and removes them with a
substring rule ("humona" or "brain"). Other harnesses (Codex CLI, Gemini CLI, Cursor, herdr, OpenCode) keep
their configuration in other formats and locations, and their lifecycle hook events are not verified. 4.0
needs one `humona connect <harness>` that can write to any of them without losing user configuration, can be
undone exactly, and never writes a hook for an event that has not been verified. The choice of adapter model
is needed before PRD-030 is built. Source: PRD-030 (harness adapters); 3.x wiring at `setup/install.py:71-110`.

## Decision Drivers

* No harness file is written without a plan, a backup and a recorded sha256 (PRD-030 R-030-3, R-030-4).
* A hook capability is written only with a verified fixture for the detected version (R-030-2).
* Disconnect removes exactly humona's entries; restore is byte-identical only when the file is unchanged since connect (R-030-7, R-030-8).
* A file that cannot be rewritten losslessly (for example JSON with comments) is refused, not rewritten (R-030-9).
* No network access and no code download during connect (R-030-18).

## Considered Options

* Option 1: Compiled per-harness manifests (data plus one code path per file format), capability detection per row, tagged reversible connect.
* Option 2: String templates per harness, written without a parser.
* Option 3: One installer per harness, with no capability model.
* Option 4: MCP as the only path for every harness.

## Decision Outcome

Chosen option: "Option 1: Compiled per-harness manifests", because it is the only option that tells humona
content from user content in every format (driver 5 and the reversal drivers), keeps the verification rule in
one place (driver 2), and adds a harness with one manifest and one fixture directory. Option 2 cannot separate
user entries from humona entries, so disconnect cannot be exact. Option 3 multiplies the installer and test
matrix per harness. Option 4 would drop the hook fast path that Claude Code needs to stay within the hint
budget (PRD-030 section 9.8); MCP stays as the fallback and as the only path for herdr (PRD-030 R-030-15).

### Consequences

* Good: a new harness is one manifest in `core/adapters/` plus a fixture directory (PRD-030 section 9.1); the conformance check of T-030-15 runs for every harness.
* Good: the tag and the recorded sha256 together make disconnect and `--restore` exact (T-030-7, T-030-8).
* Good: manifests are compiled into the binary, so a changed manifest cannot change what is written into a harness config (PRD-030 section 9.8).
* Bad: a harness without a verified fixture gets MCP or instruction-file wiring only, and no hooks, until the fixture exists (T-030-2).
* Bad: a user edit made after connect blocks the byte-identical restore by design; the user must resolve it by hand (T-030-8).
* Bad: adoption of 3.x entries works only for the exact 3.x command shape; other user hooks are kept, which can leave a duplicate that the user must remove (T-030-22).

### Confirmation

* Checked by: T-030-2 (unverified versions are never written), T-030-6 (tags present, user entries kept), T-030-8 (restore and user-edit refusal), T-030-9 (lossy format refused), T-030-11 (symbolic links refused), T-030-12 (hook command is an argument list with no secrets), T-030-16 (herdr: MCP path only), T-030-22 (3.x adoption without duplicates).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. Questions still open keep this ADR proposed.

* PRD-030 Q1: still open (waits for a measurement, a spike or a phase start).

## Pros and Cons of the Options

### Option 1: Compiled per-harness manifests

* Good, because the verification rule, the tag and the backup logic are in one code path per format.
* Good, because adding a harness does not add an installer or a test matrix.
* Bad, because each manifest needs a fixture per harness version before hooks are written.

### Option 2: String templates per harness

* Good, because it is quick to write for one harness.
* Bad, because it cannot tell user content from humona content, so disconnect cannot be exact (PRD-030 section 9.8).

### Option 3: One installer per harness

* Good, because each harness can follow its own format without a shared model.
* Bad, because every harness change needs a new installer path and test matrix, and no capability rule is shared.

### Option 4: MCP only

* Good, because MCP is the portable surface (ADR 0005) and needs no hook format.
* Bad, because it is slower than the hook path for Claude Code and cannot provide the lifecycle events the hint and sense paths use.

## More Information

* Source PRD: PRD-030 (harness adapters). Related: PRD-021 (selection function), PRD-023 (MCP surface), PRD-055 (recall relevance), PRD-031 (memory proxy); ADR 0005 (MCP surface); ADR 0014 (reserved, release supply chain).
* Revisit: after Q1 is answered for each candidate harness, or if a harness changes its configuration format.
