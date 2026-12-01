---
status: accepted
date: 2026-11-30
deciders: [Mesut]
---

# 0048: Soul propose-and-accept gate and injection cap

## Context and Problem Statement

The Soul is a short identity and rules file (`0-Soul/SOUL.md`) that is injected into every session.
Its text can be changed by feedback notes, which may contain text copied from web pages or tool output,
so an automatic edit could add an instruction the user never approved. The file is also paid for in every
session, so its length needs a limit. PRD-060 requires that the brain never writes SOUL.md, that only an
explicit accept by Mesut changes it, and that the injected block is at most 1,500 characters. This ADR fixes
the gate that connects proposal to acceptance and the cap that bounds injection. The cap is fixed at
1,500 characters for 4.0 (PRD-060 Q1, decided 2026-11-30).

## Decision Drivers

* No write to SOUL.md without an explicit approval by Mesut (PRD-060 R-060-5, R-060-6; PRD-071 approval class).
* A stale proposal must never overwrite a newer edit (PRD-060 R-060-8).
* The injected block has a fixed, measurable size so session cost is bounded (PRD-060 R-060-3, T-060-15).
* Files are the source of truth, so the user can open and edit the Soul in any editor (ADR 0004).
* Rules that protect the user (the "Never do" section) must survive a proposal (PRD-060 R-060-11).

## Considered Options

* Option 1: Propose-and-accept gate. The brain writes a complete proposed text to `0-Soul/proposals/`. Only
  `humona soul accept <id>`, run by Mesut, writes SOUL.md, after a base-hash check. Injection is capped at 1,500 characters.
* Option 2: The brain edits SOUL.md directly when the change is small.
* Option 3: The Soul is a database record, and the files are generated from it.
* Option 4: No cap; the whole SOUL.md is injected.

## Decision Outcome

Chosen option: "Option 1: propose-and-accept gate with a 1,500-character injection cap", because it is the only
option that keeps the approval class for every Soul change, lets the user verify a full diff before any write,
and keeps the file as the truth that any editor can open. The cap bounds the cost of every session and keeps
the rules near the top of the injected text.

The gate has three fixed steps. A proposal is a complete text, not a patch, and records the base SHA-256 of
SOUL.md at proposal time. Accept refuses a proposal whose base hash differs from the current file (exit 3, nothing
written), and it refuses a proposal that removes a "Never do" line unless `--confirm-guardrail` is given. A rejected
proposal is moved to the archive and never deleted.

### Consequences

* Good: every Soul change is a reviewed, committed version with its proposal id (R-060-7; T-060-7, T-060-8).
* Good: a prompt-injection path through feedback notes ends at a proposal the user reads; the `instruction-like`
  flag and the guardrail flag add warnings (T-060-11, T-060-12).
* Good: the three injection paths (SessionStart hook, MCP resource, instruction-file block) share one function,
  so they stay byte-identical (R-060-4; T-060-4).
* Good: the injected size is bounded, and the bound is tested with a property test over seeded fixtures (T-060-3, T-060-15).
* Bad: every change needs a manual step from Mesut, so the Soul changes more slowly than the feedback notes.
* Bad: the cap of 1,500 characters may cut useful text; a section that does not fit is dropped with a marker, so the
  user must keep the Soul short (R-060-3).
* Bad: the gate depends on the approval class of PRD-071 being enforced in humona; that enforcement is part of
  4.0 work that does not exist yet.

### Confirmation

* Checked by: T-060-5 and T-060-6 (no write path except accept, no accept or edit in the MCP registry), T-060-7
  (accept without approval exits 5), T-060-9 (base hash conflict exits 3), T-060-11 and T-060-12 (secret and
  guardrail checks), and T-060-3 and T-060-14 (size cap in the block and in doctor).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. All questions this ADR depends on are decided; Mesut accepted it on 2026-11-30.

* PRD-060 Q1: decided: fixed at 1,500 characters for 4.0; a config key may come later.
* PRD-060 Q2: decided: the option PRD-060 proposes (see its section 16).
* PRD-060 Q3: decided: the option PRD-060 proposes (see its section 16).
* PRD-060 Q4: decided: as drafted: `0-Soul/proposals/` pending, `Archive/soul-proposals/` rejected.

## Pros and Cons of the Options

### Option 1: Propose-and-accept gate with a 1,500-character cap

* Good, because every write to SOUL.md has an explicit approval and a base-hash check.
* Good, because the proposal shows a full diff, so the user sees the exact text that will be written.
* Good, because the cap makes the per-session cost known in advance.
* Bad, because it adds a manual step to each change.

### Option 2: The brain edits SOUL.md directly for small changes

* Good, because small corrections need no review step.
* Bad, because a small change can still remove or weaken a rule, and the design puts Soul edits in the approval class.
* Bad, because it lets an injected instruction in a feedback note reach the file without the user reading it.

### Option 3: The Soul is a database record

* Good, because records are easy to query and version in SQLite.
* Bad, because the user could not open the Soul in an editor, which breaks ADR 0004 (files as truth).
* Bad, because two sources (record and file) would need to be kept in sync.

### Option 4: No cap on the injected Soul

* Good, because the user can write as much identity text as they want.
* Bad, because the block is paid for in every session and a long text dilutes the rules that matter most.
* Bad, because the per-session cost is unbounded.

## More Information

* Related: PRD-060 (source), PRD-051 (feedback notes), PRD-052 (dream cycle, see PRD-060 Q2), PRD-071 (approval class),
  PRD-032 (instruction-file rendering); design section 17, answer 8; ADR 0004, ADR 0010, ADR 0012.
* Open, which makes this ADR proposed: PRD-060 Q1 (is the 1,500-character cap fixed or a config key with that default),
  Q2 (may proposals be generated without an explicit `humona soul propose`), Q3 (is `Never do` a flag or a closed list
  enforced by test), Q4 (proposal directory layout). Decided by Mesut. The decision of Q1 changes only the cap source, not the gate.
* Revisit: after Q1 and Q3 are decided, and before PRD-060 is implemented in the Rust core (PRD-020).
