---
status: accepted
date: 2026-11-30
deciders: [Mesut]
---

# 0022: Single writer via OS advisory lock on the state directory

## Context and Problem Statement

In 3.x there is no writer lock. Two sessions that run `humona remember` or `humona working` at the same
time can each read and rewrite the same note, and the temp-file write path does not prevent two
read-modify-write cycles from interleaving (PRD-022 section 2). In 4.0 the vault is written by the daemon
(PRD-022) and by direct mode (the CLI and hooks when the daemon is absent), and the desktop app and
external editors such as Obsidian can also change files. The writer must be exclusive for the duration of a
read-modify-write, and a crashed writer must not leave a lock that blocks the next start.

## Decision Drivers

* A crashed process releases its lock without manual cleanup (no stale lock after SIGKILL, PRD-022 T-022-18).
* Only one process writes a vault file at a time, and a second writer gets a clear busy result (exit 3 or -32020).
* The lock must not kill a live process that holds it (PRD-022 T-022-37).
* The daemon and direct mode must use the same lock, so the rules cannot drift (PRD-022 section 9.4).
* Atomic writes and the mtime and size check still protect against external editors (PRD-022 R-022-10).

## Considered Options

* Option 1: OS advisory file lock on a lock file in the state directory, held by the daemon for its life and
  by direct mode per write.
* Option 2: PID file as the lock, with a liveness check.
* Option 3: No lock; rely on atomic rename plus the mtime and size check only.

## Decision Outcome

Chosen option: "Option 1: OS advisory file lock", because the lock is released by the operating system when
the holder exits or crashes, so a stale lock cannot block the vault, and it needs no liveness check that
could race. Option 2 stays stale after a crash and needs a check that can race with another start.
Option 3 covers the case where another editor changed the note between read and rename, but it does not
stop two writers from each reading the same version and both committing, which is the 3.x failure in
PRD-022 section 2.

Open items, not decided here: the exit code for a busy vault (PRD-022 Q4, a new exit 3 or a stable error
code with exit 1) is decided with PRD-021, and the lock file location follows the state directory of
ADR 0017 (proposed). The busy exit is code 3 (PRD-022 Q4, decided 2026-11-30).

### Consequences

* Good: a crashed writer releases the lock automatically, so the next start is not blocked (PRD-022 T-022-18).
* Good: the daemon holds the lock while it runs; direct mode takes it per write and releases it after the rename (PRD-022 section 9.4).
* Good: a read-modify-write under the lock, followed by the mtime and size check, turns an interleaved write into a conflict file, not a lost update (T-022-10).
* Good: a live but hung holder is not killed; direct mode exits busy and the daemon keeps running (T-022-37).
* Bad: advisory locks are not enforced against processes that ignore them, so an external editor is covered only by the mtime and size check.
* Bad: lock semantics differ between Unix `flock` or `fcntl` and Windows file locking, which needs one test on each platform.
* Bad: a busy exit code is new to the CLI table (PRD-022 Q4), so the exit-code contract of PRD-021 changes.

### Confirmation

* Checked by: T-022-9 (direct-mode `remember` while the daemon holds the lock exits 3 after about 2 s and the
  vault bytes are unchanged), T-022-37 (hung holder is not killed), T-022-10 (mtime or size change gives a
  conflict file and a fault before rename leaves the note intact), T-022-18 (SIGKILL then generation check
  and rebuild, stale socket removed only after the lock is taken).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. All questions this ADR depends on are decided; Mesut accepted it on 2026-11-30.

* PRD-022 Q4: decided: (a) add exit 3 to the global table, the same code as conflicts (PRD-021 Q3).

## Pros and Cons of the Options

### Option 1: OS advisory file lock

* Good, because the OS releases it on exit or crash.
* Good, because it has no liveness check that can race.
* Bad, because it is advisory and differs by platform.

### Option 2: PID file

* Good, because it is simple to read and to inspect by hand.
* Bad, because a crash leaves it stale, and a liveness check based on PID reuse can be wrong.

### Option 3: No lock, atomic rename and mtime check only

* Good, because it adds no lock code and matches the 3.x write path.
* Bad, because two read-modify-write cycles can interleave and both commit, which is the failure this ADR addresses.

## More Information

* Related: PRD-022 (sections 2, 9.4, 12; R-022-9, R-022-10; Q4), PRD-021 (exit codes), ADR 0017, ADR 0020, ADR 0021.
* Revisit: when PRD-022 Q4 is decided, or if a platform lock behaves differently than tests show.
