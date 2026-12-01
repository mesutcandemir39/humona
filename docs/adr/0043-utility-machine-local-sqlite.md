---
status: proposed
date: 2026-11-27
deciders: [Mesut]
---

# 0043: Utility is machine-local SQLite state, not a note key

## Context and Problem Statement

PRD-050 gives every note a utility value `u` that moves with observed outcomes: the note was opened after
an injection, the task it was injected for was verified, it was injected and ignored, or the user corrected
the assistant right after it. Ranking reads `u` on every hook call, under a hook p95 budget of 30 ms. The
open question is where `u` lives: on the note as a frontmatter key, or in derived state outside the vault.
Files are the source of truth (ADR 0004), and a frontmatter key would turn every recall into a vault write.
Whether the value should follow the vault to other machines (PRD-050 Q3) is still open.

## Decision Drivers

* Files are the truth: no vault file changes because of an injection, an opened event or a fold (T-050-1).
* Hook budget: ranking reads a local table; no network call and no model call on the path (R-050-14, R-050-17).
* Privacy: outcome rows hold no prompt text and no note body (R-050-10, T-050-11).
* Reversibility: the value can be dropped and rebuilt from the outcome journal without touching notes (T-050-2).

## Considered Options

* Option 1: `utility` as a frontmatter key on each note.
* Option 2: `utility` in machine-local SQLite state, derived from outcome events (chosen).
* Option 3: `utility` in SQLite, included in PRD-040 backup snapshots or synced with the vault (PRD-050 Q3 options b and c).

## Decision Outcome

Chosen option: "Option 2: machine-local SQLite state", because it keeps the vault unchanged by reads and
outcomes (driver 1), keeps the lookup inside the hook budget (driver 2), and stores no prompt text (driver 3).
Option 1 writes the note on every recall and breaks driver 1. Option 3 is not rejected on principle; it moves
a derived value into the sync path before the ablation shows it helps, so it waits for PRD-050 Q3.

The storage decision only. The ranking constants (explore term, threshold, deltas, clamp, half-life) are
PRD-050 Q4 and are not fixed by this ADR.

### Consequences

* Good: outcomes never change a vault file; the vault hash is equal before and after an injection and a fold (T-050-1).
* Good: a lost or corrupted utility table is rebuilt by replaying the outcome journal from an empty table (T-050-2).
* Good: the hook can run with `state/humona.db` read-only; it appends one journal line and folds later (T-050-15).
* Bad: `u` does not follow the vault to a second machine. Each machine learns on its own until Q3 is decided.
* Bad: the ranking reason for a note is not visible in its file; `humona utility <note>` is the only view (T-050-10).
* Bad: a second source of truth exists beside the vault. The state must be migrated, backed up and forgotten with its note (T-050-12).

### Confirmation

* Checked by: T-050-1 (vault hashes equal, no `utility` key in any note), T-050-2 (replay equals fold),
  T-050-11 (a marker prompt string appears in no state or vault file), T-050-12 (`humona mv` and `humona forget`
  move and remove only the note's rows), T-050-21 (migration copy leaves the vault hash unchanged).
* The default-on decision is a separate gate: T-050-14 (utility on and off on `utility-history-v1`, precision@k
  difference of at least 0.02) decides the mode, not this ADR.

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. Questions still open keep this ADR proposed.

* PRD-050 Q3: decided: the option PRD-050 proposes (see its section 16).
* PRD-050 Q4: still open (waits for a measurement, a spike or a phase start).

## Pros and Cons of the Options

### Option 1: `utility` as a frontmatter key

* Good, because a note carries its own value and is easy to inspect by hand.
* Bad, because each recall or fold rewrites the note, which breaks the files-as-truth rule (ADR 0004).
* Bad, because it departs from the key list in design section 4, which this ADR proposes to change.

### Option 2: machine-local SQLite state (chosen)

* Good, because the vault is never written by learning, and the hook reads a local table.
* Good, because the value can be dropped and rebuilt from the journal (T-050-2).
* Bad, because the value does not travel with the vault or to a second machine.

### Option 3: SQLite included in backups or synced

* Good, because a second machine and a restored backup start with the learned values.
* Bad, because derived outcome data enters the sync and backup path before its value is measured.
* Bad, because it needs a privacy review under PRD-040 and PRD-041 before it can ship.

## More Information

* Related: PRD-050 (utility learning), PRD-002 (recall log), PRD-040 (sync and backup, Q3), PRD-055 (eval).
* Related ADRs: 0003 (SQLite for state), 0004 (files as truth), 0047 (learned state in SQLite, shared with PRD-054).
* Design sections 4 and 17 (answer 8: utility updates are automatic and revertible).
* Revisit: when PRD-050 Q3 is decided; and if machines with the same vault show visibly different rankings in practice.
