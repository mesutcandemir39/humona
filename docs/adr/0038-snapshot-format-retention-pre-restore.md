---
status: accepted
date: 2026-11-30
deciders: [Mesut]
---

# 0038: Snapshot format, retention and pre-restore snapshot

## Context and Problem Statement

A fresh 3.x install has no backup: the local git history is the only copy and lives in the same folder as
the vault. There is no restore command and no check that a backup can be read back. PRD-040 adds versioned
snapshots, scheduled by the humonad scheduler, restored with `humona backup restore`. The format of a
snapshot, how many are kept, and what happens before a restore overwrites live notes must be fixed, because
they decide what a user can get back and whether a restore can be undone (PRD-040 R-040-5, R-040-6).

## Decision Drivers

* A restore is always from a fixed state: a snapshot is never modified after it is written.
* A restore can be undone, and the live vault is never lost to a bad restore (R-040-6, PRD-070 revert).
* Snapshots are encrypted before they leave the machine and reveal no note title or path (PRD-041 R-041-1, R-041-9).
* Retention prunes archives only and never changes a live note (R-040-5).
* Storage cost stays bounded for a vault of about 500 notes and 10 MB (PRD-040 section 11 proposal).

## Considered Options

* Option 1: One age-encrypted archive per snapshot, with a manifest (path, size, BLAKE3 hash, mtime per file); retention 24 hourly, 14 daily, 8 weekly, 12 monthly; a pre-restore snapshot before any real restore.
* Option 2: Use git commits as the only snapshots, with no separate archive and no retention set.
* Option 3: Mirror the vault file by file with no history, and overwrite the mirror on each run.

## Decision Outcome

Chosen option: "Option 1: One age-encrypted archive per snapshot with a manifest, the 24/14/8/12 retention set,
and a pre-restore snapshot", because it is the only option that gives fixed, restorable states for every
provider (including non-git providers), lets a restore be checked by hash, and makes every restore undoable.
Option 2 works only for the git provider and leaves S3, SFTP and folder providers without history. Option 3
keeps no earlier state, so a bad sync or an accidental delete cannot be undone.

### Consequences

* Good: each snapshot can be restored and checked against its manifest hashes, which the monthly restore test uses (T-040-8).
* Good: a real restore first writes a pre-restore snapshot, so the change can be reverted (T-040-6).
* Good: pruning deletes whole archives only, and T-040-5 checks that the live note tree hash is unchanged after each prune.
* Bad: each snapshot stores whole archives, so storage grows with the retention set; this is bounded only by the retention numbers, which are a proposal.
* Bad: object sizes and counts stay visible to the provider (residual metadata, PRD-041 section 9.4).
* Bad: the retention numbers are not measured; their form (fixed defaults or user-set within bounds) was decided on 2026-11-30 as PRD-040 Q4 proposes.
* Bad: whether `backup prune --all` belongs to PRD-040 or PRD-070 (Q7) is open; this ADR does not decide it.

### Confirmation

* Checked by: T-040-5 (60 simulated days keep the section 9.3 retention set; live tree hash unchanged after each prune),
  T-040-6 (`--dry-run` leaves the tree unchanged; a real restore writes a pre-restore snapshot first; revert returns
  the original tree), T-040-8 (monthly restore test passes on a fixture remote; a corrupted object makes `doctor` print FAIL
  with the object name), and T-040-3 (a fresh install creates one local snapshot).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. All questions this ADR depends on are decided; Mesut accepted it on 2026-11-30.

* PRD-040 Q4: decided: the option PRD-040 proposes (see its section 16).
* PRD-040 Q7: decided: PRD-040 owns `backup prune --all`.

## Pros and Cons of the Options

### Option 1: Encrypted archive per snapshot with manifest and retention set

* Good, because each state is fixed, hash-checked and restorable on any provider.
* Good, because the pre-restore snapshot makes restores reversible.
* Bad, because storage grows with the retention set.

### Option 2: Git commits as the only snapshots

* Good, because git already stores history and needs no new format.
* Bad, because only the git provider has history; S3, SFTP and folder providers would have none.
* Bad, because git history holds plaintext unless PRD-041 encryption is applied, and it cannot carry the retention rule cleanly.

### Option 3: Mirror with no history

* Good, because it is the smallest storage footprint and the simplest code.
* Bad, because an accidental delete or bad sync is copied to the mirror at once, so nothing can be restored.

## More Information

* Related: PRD-040 (sections 8, 9.3, 9.5, 9.6, 10), PRD-041 (R-041-1, R-041-9, 9.2), PRD-070 (revert), PRD-022 (scheduler), ADR 0037 (provider trait), ADR 0011 (local backup at install).
* Revisit: when retention defaults are decided (Q4), or when measured storage use per snapshot is known from the P4 baseline (PRD-040 Q5).
