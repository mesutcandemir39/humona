---
status: accepted
date: 2026-11-30
deciders: [Mesut]
---

# 0029: Python engine kept as humona-3 until the user removes it

## Context and Problem Statement

The 3.0.1 engine is one standard-library Python file, and every 3.x hook and shim points to it (design
section 13). After migration to 4.0, a user needs a way back to 3.x, and a way to compare the two engines
(`humona-3 eval`, PRD-055). The question is how long the Python engine stays installed and under what name.
The release policy in `VERSIONING.md` requires at least two minor releases of warnings before any removal.
PRD-090 Q2 asks how long `humona-3` is kept (until the end of 4.x, until 4.1, or until the user removes it),
and that choice is open.

## Decision Drivers

* A rollback to 3.x must work for the whole time the user may need it (PRD-090 R-090-9, T-090-13).
* Parity between 4.0 and 3.0.1 must be checkable at any time (PRD-090 R-090-6, T-090-8).
* Removal of a shipped command requires advance warning (`VERSIONING.md`).
* The 3.x engine must not take the `humona` name, which belongs to 4.0 (PRD-090 9.1).
* Installed size and maintenance of a second engine must stay small.

## Considered Options

* Option 1: Keep `humona-3` for all of 4.x (one major version).
* Option 2: Keep `humona-3` until 4.1 and then remove it.
* Option 3: Keep `humona-3` until the user removes it, with no fixed end.

## Decision Outcome

Chosen option: "Option 3: Keep `humona-3` until the user removes it", decided by Mesut on 2026-11-30
(PRD-090 Q2). No user loses the rollback and the eval comparison, and no removal date is announced.
The engine is removed only by an explicit user command; a later major release may revisit this with a
new ADR that supersedes this one.

### Consequences

* Good: `humona migrate --rollback` and `humona-3 eval` keep working until the user removes the old engine (T-090-12, T-090-13).
* Good: the 3.0.1 files are never deleted by a migration, so the path manifest keeps growing only by
  additions (T-090-23).
* Good: parity checks can run against the old engine at any time (T-090-8, T-090-10).
* Bad: a second engine stays in every 4.x install, so the package carries extra code and tests.
* Bad: the 3.x engine gets no new features; only fixes needed for rollback and eval parity are made, so
  maintenance has no fixed end date.
* Bad: the removal date is not fixed here; users who never remove `humona-3` keep it indefinitely unless
  a later decision removes it.

### Confirmation

* Checked by: T-090-12 (after commit `humona-3 --version` reports 3.0.1 and the 3.0.1 files are present
  with their SHA-256), T-090-10 (the PRD-011 golden suite passes on the 4.0 binary, and the 3.x engine
  is the reference), T-090-23 (path manifest: no 3.x path removed).
* PRD-090 Q2 decided 2026-11-30: kept until the user removes it.

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. All questions this ADR depends on are decided; Mesut accepted it on 2026-11-30.

* PRD-090 Q2: decided: (c) kept until the user removes it (ADR 0029 updated).

## Pros and Cons of the Options

### Option 1: Keep for all of 4.x

* Good, because rollback and comparison are available for the whole major version.
* Good, because no removal date needs announcing in 4.0.
* Bad, because the second engine is shipped for longer.

### Option 2: Keep until 4.1

* Good, because the second engine is shipped for a shorter time.
* Bad, because the removal must be announced with two minor releases of warnings, and a 4.0 user may
  not yet have finished with the old engine.

### Option 3: Keep until the user removes it

* Good, because no user loses a fallback.
* Bad, because there is no end date to plan maintenance against, and the package keeps growing.

## More Information

* Related: PRD-090 (sections 9.4, 16 Q2; tests T-090-8, T-090-10, T-090-12, T-090-13, T-090-23); PRD-055
  (eval); PRD-011 (golden tests); ADR 0028 (migration pipeline); design section 13 ("Python engine kept
  one major version").
* Revisit: at the start of the next major version (5.0), with a superseding ADR if the rule changes.
