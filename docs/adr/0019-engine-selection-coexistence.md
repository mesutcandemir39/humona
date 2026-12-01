---
status: accepted
date: 2026-11-30
deciders: [Mesut]
---

# 0019: Engine selection and coexistence (HUMONA_ENGINE, delegation set)

## Context and Problem Statement

During 4.0-alpha the Python 3.x engine and the Rust binary are both installed. Both read and write the same
vault and state directory, and the Rust binary delegates some commands to Python while others are not yet
ported (PRD-021 section 9.3). The user must be able to choose the engine, the hooks must name one engine,
and the default must stay safe until the Rust engine has passed its audit. PRD-021 (CLI parity) must decide
how the engine is selected, which commands are delegated, and when the default switches. Q1 (the delegated
set) and Q4 (when the default switches) are open and are to be decided by Mesut in this ADR.

## Decision Drivers

* Installing 4.0-alpha never removes or overwrites the 3.x engine (R-021-11).
* The default engine does not change before the phase P2 audit (PRD-090).
* Delegated commands behave exactly as in 3.x, with the same argv, environment and exit code (R-021-12).
* The delegation set is closed and tested, so it cannot grow silently (section 15 risk).
* Two engines on PATH that disagree are reported by `humona doctor`.

## Considered Options

* Option 1: `HUMONA_ENGINE` selects `python` (default), `rust` or an absolute entry point; a closed
  delegation set runs the Python engine for protocol and sync commands; the default switches at PRD-090.
* Option 2: The Rust engine is the default from the first alpha, with `HUMONA_ENGINE=python` as the escape.
* Option 3: A separate binary name (for example `humona-rs`) with no selection mechanism; the hooks never
  point at it.

## Decision Outcome

Chosen option: "Option 1: `HUMONA_ENGINE` with Python as default, closed delegation set, switch at PRD-090",
because it lets users opt in to the Rust engine on day one while the 3.x behaviour stays the default, which
protects the vault during coexistence (driver 1 and 2). Option 2 exposes every user to an engine that has
not passed the golden suite on four targets. Option 3 gives no way to switch the hooks back and forth, so
rollback is manual.

The delegated set in PRD-021 section 9.3 is the proposal of PRD-021 Q1 (option a, keep the set as written).
The switch timing (Q4: after the P2 audit) is the proposal in PRD-021 section 13. Mesut confirmed both on
2026-11-30 (PRD-021 Q1 and Q4).

### Consequences

* Good: the default vault behaviour is unchanged for 3.x users during the alpha.
* Good: rollback is one setting (`HUMONA_ENGINE=python`) and the saved `settings.json` restores the hook
  values byte-identical (T-021-8).
* Good: `doctor` reports the active engine and warns on disagreement, which covers the two-engine risk.
* Bad: while both engines exist, a write from the Python engine can race a write from the Rust engine; the
  Rust core refuses conflicting writes (ADR 0016), but the Python write path is not atomic on some paths.
* Bad: the delegated commands (`mcp`, `memory-tool`, `sync`, `backup`, `update`, `upgrade`, `llm`, `decide`,
  `distill`) keep a Python dependency in the alpha, so a Python install is still needed for them.
* Bad: a closed set means every new delegated command needs an update to the set and to the test.

### Confirmation

* Checked by: T-021-11 (`HUMONA_ENGINE` values `python`, `rust`, absolute path, invalid value exits 2, default
  is `python`), T-021-12 (delegated command receives the same argv and environment, returns the fixture exit
  code; the set equals section 9.3; missing entry point exits 2 naming `HUMONA_PY_ENGINE`), T-021-17 (`doctor`
  engine line and SKIP for delegated checks), T-021-8 (hook rollback byte-identical).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. All questions this ADR depends on are decided; Mesut accepted it on 2026-11-30.

* PRD-021 Q1: decided: (a), the recommendation of this draft.
* PRD-021 Q4: decided: the option PRD-021 proposes (see its section 16).

## Pros and Cons of the Options

### Option 1: `HUMONA_ENGINE`, Python default, closed delegation set

* Good, because the default is the proven engine and the switch is explicit and reversible.
* Good, because delegation keeps the unported commands working during the alpha.
* Bad, because two engines and a Python dependency coexist for a time.

### Option 2: Rust default from the first alpha

* Good, because users get the new engine without opting in.
* Bad, because it changes behaviour for every user before the golden suite passes on all four targets.

### Option 3: Separate binary name, no selection

* Good, because there is no switching logic to test.
* Bad, because hooks cannot be moved to the Rust engine or back without rewriting the settings by hand.

## More Information

* Related: PRD-021 (R-021-8, R-021-11, R-021-12, section 9.3, section 9.4, section 13, Q1, Q4), PRD-020
  (section 13 rollback), PRD-090 (migration and default switch), PRD-040 (sync), ADR 0016 (conflicts).
* Revisit: at PRD-090, when the default engine switches (PRD-021 Q4), and whenever the delegated set changes.
