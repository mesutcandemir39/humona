---
status: proposed
date: 2026-11-27
deciders: [Mesut]
---

# 0028: Migration is copy, verify, commit, with rollback; vault never rewritten

## Context and Problem Statement

Users of humona 3.x have a working install: hooks in `~/.claude/settings.json`, PATH shims, a state
directory, and a vault of Markdown notes. Moving them to 4.0 changes the engine, the state database and
the hook commands. A failure in the middle must not leave hooks or shims pointing at a broken engine,
and the user's vault must not change, because it is the user's own memory and must open in any editor
(design principle 2). PRD-090 defines the migration pipeline; this ADR records the shape of the
pipeline. Open question Q1 of PRD-090 (where the 4.0 binary lives, and who chooses that folder) and Q3
(snapshot retention) do not change the shape, but are not yet decided.

## Decision Drivers

* A failure before the commit point must leave the 3.x install working (PRD-090 R-090-10, T-090-15).
* The vault must be byte-identical before and after, including on rollback (R-090-3, T-090-4, T-090-23).
* Rollback must restore the settings file to the snapshot bytes (R-090-9, T-090-13).
* The migration must be verified on a copy before any user-facing file changes (R-090-6, T-090-8).
* A user must be able to stop at any step and rerun the command (R-090-11, T-090-17).

## Considered Options

* Option 1: Copy, verify, commit, with rollback. Steps 0 to 5 write only to the migration folder and
  the 4.0 folder; step 5 verifies on a vault copy; step 6 is the single commit point, made of two
  atomic writes (hook commands and shims) that roll back in the same run on failure.
* Option 2: In-place upgrade of `engine/humona.py` into the 4.0 binary.
* Option 3: Rewrite vault notes during migration to add the 4.0 keys.

## Decision Outcome

Chosen option: "Option 1: Copy, verify, commit, with rollback", because the 3.x install is untouched
until the commit point, the verification runs on a copy so that an engine that differs from 3.x is
caught before the user sees it, and the commit is two atomic writes that can each be undone from the
snapshot. Option 2 has no in-place path between Python and Rust, and the old engine would stop working
partway (PRD-090 9.5). Option 3 breaks the byte-level rollback story and the 3.x golden tests, and the
4.0 keys are optional in any case (PRD-010 R-010-15).

### Consequences

* Good: any fault before step 6 leaves hooks, shims and 3.x state byte-identical (T-090-15).
* Good: a process kill during the run is recognised on the next run and rolled back first (T-090-17).
* Good: the vault is never written; the manifest of `memory/` is checked before and after (T-090-4).
* Good: rollback is byte-exact for `settings.json` when the user has not edited it since (T-090-13).
* Bad: the snapshot and the 4.0 index use disk space in addition to the 3.x install (PRD-090 9.3).
* Bad: the migration takes longer than an in-place change, and the timing is not yet measured (PRD-090
  Q5: the first dry run on a copy of the real vault has not been done).
* Bad: a rollback after a manual edit of `settings.json` needs `--force` or leaves a `.pre-rollback`
  copy (T-090-14).

### Confirmation

* Checked by: T-090-4 (vault SHA-256 unchanged), T-090-13 (rollback restores `settings.json` byte-identical),
  T-090-15 (fault injection at F0 to F6 leaves 3.x byte-identical before the commit point), T-090-16
  (fault inside step 6 rolls back in the same run), T-090-17 (kill at F4 is rolled back on the next
  run), T-090-23 (no path removed from the 3.x install).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. Questions still open keep this ADR proposed.

* PRD-090 Q1: decided: (c) the PRD-091 installer decides; the default is the platform application folder.
* PRD-090 Q3: decided: (a) kept until the user removes them, plus (c) `humona migrate --prune-snapshots`.
* PRD-090 Q5: still open (waits for a measurement, a spike or a phase start).

## Pros and Cons of the Options

### Option 1: Copy, verify, commit, with rollback

* Good, because every failure before the commit point is invisible to the user's hooks.
* Good, because each step writes a status file, so an interruption is known.
* Bad, because it duplicates state on disk and takes more time.

### Option 2: In-place upgrade

* Good, because there is no duplicate state.
* Bad, because there is no in-place path between the Python engine and the Rust binary (PRD-090 9.5),
  so the 3.x hooks would fail partway.

### Option 3: Rewrite notes to add 4.0 keys

* Good, because the notes would carry the new fields from the start.
* Bad, because it changes the user's files, which breaks the byte-level rollback and the 3.x golden
  tests (PRD-090 9.5).

## More Information

* Related: PRD-090 (sections 9.1, 9.3, 9.5, 12, 16; tests T-090-4, T-090-13, T-090-15 to T-090-17,
  T-090-23); PRD-010 (Memory Spec v1, optional keys); PRD-091 (installer that records the share folder);
  ADR 0029 (the Python engine kept as `humona-3`); ADR 0011 (state is never synced).
* Revisit: after the first dry run on a copy of the real vault (PRD-090 Q5), if the measured time or
  disk use is not acceptable.
