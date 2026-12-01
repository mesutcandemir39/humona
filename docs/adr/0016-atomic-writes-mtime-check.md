---
status: accepted
date: 2026-11-30
deciders: [Mesut]
---

# 0016: Atomic writes with mtime/size check and conflict copy, no OS lock

## Context and Problem Statement

The vault is edited by Obsidian, VS Code, the CLI and the Rust core at the same time. A note write must
never lose a change made by another editor, and must never leave a half-written file. PRD-020 (Rust core)
defines the write path (section 9.2) and must choose how to detect a concurrent change. An OS advisory
lock is the obvious tool, but the editors the vault is designed for do not honour advisory locks, and
lock files inside the vault are visible to and can be deleted by those editors. The window between the
final check and the rename cannot be closed without an OS lock, so the residual risk must be accepted
and recorded (PRD-020 Q8).

## Decision Drivers

* No silent overwrite of a change made by another process (PRD-020 R-020-3).
* A failed write leaves the target byte-identical to its previous content (R-020-2).
* Works with the editors the vault is used with, which ignore advisory locks.
* No lock file or sidecar state inside the vault that a sync or an editor could leave behind.
* The mechanism is checkable by a test that changes a file between read and write (T-020-5).

## Considered Options

* Option 1: Temporary file, fsync, mtime (nanoseconds) and size check, then rename; on mismatch write a
  `*.conflict-<ts>.md` copy and return `CONFLICT`.
* Option 2: OS advisory lock around each write (lock on the note or on the vault directory).
* Option 3: Lock files inside the vault directory.
* Option 4: Overwrite without any check (3.x behaviour for some paths).

## Decision Outcome

Chosen option: "Option 1: temporary file, mtime and size check, rename, conflict copy", because it
meets the no-silent-overwrite and atomicity drivers with no lock that the editors ignore or that can be
left behind in the vault. Option 2 is not honoured by Obsidian or VS Code, so it protects nothing against
the main concurrent writer. Option 3 is visible to the editors and to sync, and a crash leaves a stale
lock. Option 4 loses edits, which the design forbids.

The window between the stat and the rename stays open. It is measured (PRD-020 section 11) and listed as
a residual risk in PRD-020 section 12. Mesut accepted that window on 2026-11-30 (PRD-020 Q8).

### Consequences

* Good: a concurrent edit that lands before the check produces a conflict copy and `CONFLICT` (exit 3 in
  PRD-021), not a lost change.
* Good: a failure before the rename leaves the target intact and removes the temporary file (PRD-020 R-020-2).
* Good: no lock state exists in the vault, so nothing needs cleaning up after a crash.
* Bad: a change that lands between the final stat and the rename is still overwritten. The window is small
  but not zero, and it cannot be closed on every platform without OS support.
* Bad: conflict copies accumulate in the vault until the user removes them (PRD-020 Q5 decides retention).
* Bad: the 3.x engine writes some paths non-atomically, so mixed use of both engines keeps a residual risk
  until PRD-090 (PRD-021 section 9.4).

### Confirmation

* Checked by: T-020-3 (fault before rename leaves the target unchanged and removes the temporary file),
  T-020-4 (temporary file in the target directory), T-020-5 (second process changes the note after read:
  `CONFLICT`, conflict copy holds the intended bytes), T-020-6 (no external change: no conflict file),
  T-020-35 (symlink swapped between check and rename is refused or not followed).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. All questions this ADR depends on are decided; Mesut accepted it on 2026-11-30.

* PRD-020 Q8: decided: the option PRD-020 proposes (see its section 16).
* PRD-020 Q5: decided: keep until the user deletes them; `humona lint` reports conflict copies older than 30 days.

## Pros and Cons of the Options

### Option 1: Temporary file, mtime and size check, rename, conflict copy

* Good, because it works with the editors the vault is designed for.
* Good, because a lost-update case becomes a visible conflict copy.
* Bad, because a narrow window remains between the check and the rename.

### Option 2: OS advisory lock around each write

* Good, because it closes the check-to-rename window for cooperating processes.
* Bad, because Obsidian and VS Code do not honour advisory locks, so it does not protect against the
  main concurrent writer.

### Option 3: Lock files inside the vault directory

* Good, because it is simple to implement and to inspect.
* Bad, because editors and sync see the file, and a crash leaves a stale lock that blocks writes.

### Option 4: Overwrite without a check

* Good, because it is the simplest code and the 3.x behaviour on some paths.
* Bad, because a change made in an editor is silently lost, which the design forbids.

## More Information

* Related: PRD-020 (R-020-2, R-020-3, section 9.2, section 9.5, section 12, Q8), PRD-021 (R-021-2, exit 3),
  design section 5.
* Revisit: if a platform gains a reliable lock that the target editors honour, or if conflict copies cause
  complaints in practice (measure with PRD-020 Q5).
