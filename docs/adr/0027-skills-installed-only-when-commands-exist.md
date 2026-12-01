---
status: accepted
date: 2026-11-30
deciders: [Mesut]
---

# 0027: Skills installed only when the engine provides their commands

## Context and Problem Statement

The 4.0 skill set has 14 skills and 8 slash commands, but several depend on features that arrive in
later PRDs: dream (PRD-052), soul (PRD-060), agents (PRD-061), history (PRD-070) and connect (PRD-030).
A skill that calls a command missing from the installed binary fails at use time, which is harder to
diagnose than a skip at install time. `setup` must therefore decide, per skill and per command, whether
to install it. PRD-024 Q3 asks whether the not-yet-available commands should ship as stubs that print
"not available in this release"; that choice is open.

## Decision Drivers

* A user must never meet a skill that fails because a command it calls does not exist (PRD-024 9.7).
* The install decision must be checkable by a test without a model (PRD-024 R-024-5).
* Installed skills must match the binary the user runs, including after an upgrade (PRD-024 T-024-28).
* Users must be told what was skipped and why, so that the gap is visible.
* The rule must not overwrite a user's own skill with a managed name (PRD-024 R-024-11).

## Considered Options

* Option 1: Install gated on the engine. `setup` reads `humona commands --json` and installs a skill or
  command only when every CLI command it names is listed; a skip prints the name and the PRD that
  will provide it.
* Option 2: Ship all 14 skills and 8 commands in P2 regardless of the engine.
* Option 3: Ship the not-yet-available skills and commands as stubs that print "not available in this
  release" (PRD-024 Q3, option b).

## Decision Outcome

Chosen option: "Option 1: Install gated on the engine", because a skill is installed only when it can
run, so the user never meets a failing skill, and the skip message names the PRD that will enable it.
The 3.x install set (`remember`, `recall`, `plan`, `board`, `sync`, `migrate`, `eval`, `humona-brain`
and the commands `/remember`, `/recall`, `/board`, `/sync`) is the P2 install set; the other five wait
for their PRDs (PRD-024 9.3).

### Consequences

* Good: no installed skill calls a missing command (T-024-6, T-024-7).
* Good: the same rule runs on every upgrade, so skills appear when their commands ship (T-024-28).
* Good: the install set is a visible table that the conformance test compares with the install output
  (T-024-7).
* Bad: until PRD-052, 060, 061, 070 and 030 land, a user sees fewer skills than the design lists, and
  the design's `/soul`, `/agents`, `/dream` and `/history` are absent.
* Bad: a stub (Option 3) would have shown the commands in the chat; this option does not, which may be
  less discoverable. PRD-024 Q3 is still open, so the default in PRD-024 section 9.3 (leave out) is
  what this ADR records.

### Confirmation

* Checked by: T-024-6 (on a binary without `dream`, setup skips `/dream` and the `dream` skill and prints
  both names and PRD-052), T-024-7 (the install set maps exactly to the commands the P2 binary lists),
  T-024-14 (a user skill with a managed name is skipped with the exact message, not overwritten).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. All questions this ADR depends on are decided; Mesut accepted it on 2026-11-30.

* PRD-024 Q3: decided: the option PRD-024 proposes (see its section 16).

## Pros and Cons of the Options

### Option 1: Install gated on the engine

* Good, because it cannot install a broken skill.
* Good, because it needs no placeholder files.
* Bad, because the user does not see the future commands until their PRD ships.

### Option 2: Ship all skills regardless

* Good, because the skill list is complete from the first release.
* Bad, because a skill that calls a missing command fails at use time (PRD-024 9.7).

### Option 3: Stub skills that print "not available in this release"

* Good, because the user sees the full list and the reason for each gap.
* Bad, because the stubs are extra files to maintain and to test, and they look like features.
* Bad, because a stub still uses a skill slot and a command name that a later release must replace.

## More Information

* Related: PRD-024 (sections 9.3, 16 Q3, tests T-024-6, T-024-7, T-024-28); PRD-052, PRD-060, PRD-061,
  PRD-070, PRD-030 (providers of the deferred commands); ADR 0025 (thin wrappers).
* Revisit: when PRD-052, 060, 061, 070 and 030 are all done, or if users report confusion about the
  missing commands (then reconsider Option 3).
