---
status: accepted
date: 2026-11-30
deciders: [Mesut]
---

# 0041: Opt-in vault lock (encryption at rest)

## Context and Problem Statement

ADR 0040 protects memory that leaves the machine. Memory stored on the machine is still plaintext in 3.x:
every note under `memory/` is readable by any program running as the user. A shared computer or a stolen
laptop with a logged-in session exposes the whole vault. PRD-041 adds an optional vault lock that stores
notes encrypted at rest. The lock has real costs: editors and `grep` outside humona cannot read locked notes,
and the search and index layers must handle encrypted notes. The question is whether and how to offer
encryption at rest.

## Decision Drivers

* Encryption at rest is a clear, optional choice, with its trade-offs written down before it is enabled (goal G4).
* Users who do not need it see no change: editors, search and hooks behave as in 3.x by default (R-041-7).
* No plaintext of a locked note remains on disk after the daemon stops (R-041-13).
* A locked vault must not be left in a state where its key is the only copy (recovery verified first, R-041-4 applied to the lock).
* The git plaintext mode cannot expose a vault that the user has locked (R-041-8).

## Considered Options

* Option 1: Opt-in per-vault lock. Off by default; when on, each note is stored as `<name>.md.age`, unlocked through the keychain identity; refused while any git remote is in plaintext mode.
* Option 2: Always encrypt every file in the vault.
* Option 3: No encryption at rest; only the transport is encrypted (ADR 0040).

## Decision Outcome

Chosen option: "Option 1: Opt-in per-vault lock", because it protects a stolen or shared machine for users who
ask for it, and it leaves the default vault readable by the tools the user already uses. Option 2 breaks
editors and `grep` for every user, including users who never need at-rest protection. Option 3 leaves a logged-in
or stolen machine exposing every note, which the threat model in PRD-041 section 9.4 names as a residual risk
that the lock is meant to reduce.

### Consequences

* Good: users who need at-rest protection can turn it on, and the trade-off table (PRD-041 section 9.3) is shown before they do.
* Good: the default vault is unchanged, so 3.x users and 4.0 users with no lock see no new breakage.
* Good: the lock is refused with a plaintext git remote (T-041-8), so history cannot leak through the lock's own remote.
* Bad: locked notes cannot be opened by Obsidian, VS Code, Typora or `grep` until unlocked; this is a real cost for those users.
* Bad: hook decryption may add latency per prompt; the budget (PRD-041 section 11, under 5 ms added) is a proposal, not measured.
* Bad: index files for locked notes are dropped or encrypted and rebuilt on unlock, so search is slower after unlock (R-041-13).
* Bad: whether the lock ships in 4.0-beta or in a later step of P4 was decided on 2026-11-30: P4, as proposed (PRD-041 Q3).

### Confirmation

* Checked by: T-041-7 (lock off by default; with lock on, raw note bytes are not plain Markdown; unlock restores the original bytes),
  T-041-8 (`vault lock` with a plaintext git remote exits 3 and changes no file), T-041-9 (`sync add git` without the
  plaintext flag creates encrypted mode), and T-041-13 (after the daemon stops, a scan of the state directory finds no
  plaintext of a locked note body). The mutation check on the plaintext-remote refusal (PRD-041 section 14, path c) applies.

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. All questions this ADR depends on are decided; Mesut accepted it on 2026-11-30.

* PRD-041 Q3: decided: the option PRD-041 proposes (see its section 16).
* PRD-041 Q7: decided: the option PRD-041 proposes (see its section 16).

## Pros and Cons of the Options

### Option 1: Opt-in per-vault lock

* Good, because protection is available without changing the default experience.
* Good, because the costs are stated and the user chooses them.
* Bad, because tools outside humona cannot read locked notes, and unlock is required for them.

### Option 2: Always encrypt every file

* Good, because no note is ever plaintext on disk.
* Bad, because editors, `grep` and backlink tools break for every user, including those who do not need it.
* Bad, because search and hooks must decrypt on every prompt for every user.

### Option 3: Transport encryption only

* Good, because the vault stays readable by all tools and the code is smaller.
* Bad, because a stolen or shared machine with an open session exposes every note; this does not meet goal G4 for users who need it.

## More Information

* Related: PRD-041 (sections 6, 7.1, 9.3, 9.4, 10, 12, 16), PRD-040 (R-040-4, the `private/` rule), ADR 0040 (device identity and recovery), ADR 0004 (files are the truth: a locked note is still a file, so that decision holds), PRD-022 (hook budget).
* Revisit: at P4 start (Q3), or if measured hook overhead with the lock on exceeds the PRD-041 budget.
