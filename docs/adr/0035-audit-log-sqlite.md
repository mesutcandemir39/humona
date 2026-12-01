---
status: accepted
date: 2026-11-30
deciders: [Mesut]
---

# 0035: Audit log in SQLite outside the vault, append-only, hash-chained

## Context and Problem Statement

PRD-071 requires that every automatic change, every denied or withheld access, every proposal, every
policy change and every `out_of_band` detection is recorded (R-071-16, R-071-17). The record must show
who acted and why, and it must not contain secret values, prompt text or note bodies (R-071-18). The
threat model says a principal or an agent that can write the vault or the policy must not be able to
rewrite the audit trail (TH-9), and that a failed audit write must stop the change (TH-17, R-071-28). The
audit store therefore needs a location, a write model and a tamper-evidence model. The 4.0 state
directory already holds the machine-local SQLite state of ADR 0003, so the audit store can live next to it.

## Decision Drivers

* A principal that can write the vault cannot change the audit trail (TH-9).
* No change is applied without its audit row (R-071-16, R-071-28).
* Rows are append-only and tampering is detectable by a command (R-071-15, R-071-30).
* Query by time, principal and decision must be fast enough for a human command (R-071-19, indexed by `ts`).
* No secret value and no body in any row (R-071-18); the row stores counts and reason codes.
* One storage technology for machine-local state (ADR 0003), no extra service.

## Considered Options

* Option 1: SQLite file in the state directory, outside the vault, with triggers that reject `UPDATE` and `DELETE`, and a hash chain (`prev_hash`, `hash`).
* Option 2: Audit as note history in the vault git repository.
* Option 3: Audit rows in the vault, for example a log note per day.
* Option 4: Plain append-only JSONL file in the state directory, with no chain.

## Decision Outcome

Chosen option: "Option 1: SQLite file in the state directory, append-only, hash-chained", because it is
the only option that keeps the audit store outside anything a principal can write through the vault,
makes tampering detectable (the first broken row is reported by `humona audit --verify`, R-071-30), and
uses the SQLite store that ADR 0003 already requires. Option 2 records changes, but a refusal changes
nothing and leaves no commit, so it cannot hold the refusal record (PRD-071 section 9.3). Option 3 is in
the vault, and a principal with vault write access could edit it. Option 4 has no tamper evidence and no
index for queries.

The table `audit_events` has triggers that fail on `UPDATE` and `DELETE`. Each row stores `prev_hash` and
`hash` (SHA-256 over the canonical field encoding). The only writer is the engine's record function, which
runs under the single writer lock of ADR 0022 (proposed, PRD-022). No command deletes rows (R-071-19).

### Consequences

* Good: a principal that can write the vault cannot rewrite the trail, because the store is not in the vault and not synced by default (TH-9, R-071-15).
* Good: a change whose audit row cannot be written is not applied, and the command exits non-zero (R-071-16, T-071-16).
* Good: a crash between the row and the change leaves a `pending` row that startup reconciles to `reconciled` (T-071-34).
* Good: the export (`--json`, `--jsonl`) carries no body and no secret, checked on stderr and in the export (T-071-18, T-071-19).
* Bad: the chain has no external anchor. A user with OS access can rewrite the whole state directory and the chain then verifies against no prior anchor (PRD-071 section 12.3). PRD-071 Q3 was decided on 2026-11-30 with the option the PRD proposes (see "Decision status" below).
* Bad: audit rows grow with activity (estimate under 1 KB per row, PRD-071 section 12.4); rotation is not in this decision.
* Bad: the audit store is per machine. Audit of a remote machine stays on that remote (PRD-042).

### Confirmation

* Checked by: T-071-15 (`UPDATE` and `DELETE` on `audit_events` fail; an edited row is reported by
  `--verify`), T-071-16 (each automatic change writes one row with the listed fields), T-071-18 (no
  secret, prompt text or note body in the audit database or any audit output) and T-071-30 (`--verify`
  prints `ok` on an intact chain and names the first broken row otherwise).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. All questions this ADR depends on are decided; Mesut accepted it on 2026-11-30.

* PRD-071 Q3: decided: the option PRD-071 proposes (see its section 16).

## Pros and Cons of the Options

### Option 1: SQLite, state directory, append-only, hash-chained

* Good, because triggers and the chain make edits visible to `--verify` (T-071-15, T-071-30).
* Good, because queries by `ts` and `principal` use the same engine as ADR 0003.
* Bad, because a hash chain without an anchor proves consistency, not that the head was not replaced by a full rewrite.

### Option 2: Audit as note history in the vault git repository

* Good, because git already records every change to a note.
* Bad, because it cannot record refusals, withheld items or path denials, which change nothing (PRD-071 section 9.3).
* Bad, because a principal with vault write access can rewrite history on its own copy.

### Option 3: Audit rows in the vault

* Good, because the log is visible next to the notes and syncs with them.
* Bad, because a principal that can write the vault can rewrite the audit trail (PRD-071 section 9.3, TH-9).

### Option 4: Plain append-only JSONL file

* Good, because it is simple to write and to read with standard tools.
* Bad, because there is no tamper evidence and no index for `--since`, `--principal` and `--decision` queries (R-071-19).

## More Information

* Related: PRD-071 (sections 6 R-071-15 to R-071-18, 9.3, 12.2 TH-9, TH-14, TH-17, 12.3, 12.4; open question Q3); ADR 0003 (SQLite for state); ADR 0022 (single writer lock, PRD-022); ADR 0034 (principals and decisions that write rows); ADR 0036 (policy changes are audited).
* Measured: none. The row size estimate under 1 KB is an estimate from PRD-071 section 12.4, not a measurement.
* Revisit: when open question Q3 of PRD-071 is decided (anchor file, rotation by month, or neither); or if the chain must be verified across machines.
