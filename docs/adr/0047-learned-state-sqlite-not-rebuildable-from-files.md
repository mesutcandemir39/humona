---
status: accepted
date: 2026-11-30
deciders: [Mesut]
---

# 0047: Learned state (utility, associations, candidates) lives in SQLite and is not rebuildable from files

## Context and Problem Statement

Four features keep state that is learned from events over time: utility values (PRD-050), correction
candidates and rejections (PRD-051), skill candidates and rejections (PRD-053), and co-recall associations and
review state for decay (PRD-054). None of these values can be recomputed from the vault. The vault shows the
notes, but not which were opened after an injection, which were corrected, or which sessions repeated a
procedure. Keeping this state in the notes would rewrite them on every read, and PRD-054 already rejects weights
in frontmatter. This ADR decides where the learned state lives, and what losing it means.

## Decision Drivers

* Note files change only by the user's own edits or approved actions; learning never writes them (ADR 0004; T-050-1, T-054-8).
* Losing learned state resets learning, not knowledge: notes, archive and links survive (T-054-14).
* Archive moves and never deletes (R-054-8).
* Learned state is local to the machine and excluded from the vault and from sync (PRD-054 section 12).

## Considered Options

* Option 1: Learned values stored in note frontmatter.
* Option 2: Fixed age-based decay with no learned state.
* Option 3: Learned state in SQLite in the state directory, outside the vault, with its own replay or export source (chosen).

## Decision Outcome

Chosen option: "Option 3: SQLite in the state directory", because it keeps the note files free of learning
data (driver 1), it separates learning from knowledge so that a reset is safe (driver 2), and it is the only option
that reacts to use. Option 1 rewrites notes on each co-recall. Option 2 is the 3.x rule, which gives the same
archive day to a note used daily and to one never used.

"Not rebuildable from files" means not rebuildable from the vault. The state directory keeps the replay sources:
the outcome journal for PRD-050 and the export file for PRD-054 (`usage export` and `usage import`).

### Consequences

* Good: deleting the state tables leaves every note hash equal, and the archived set equal to the 3.x set on the migration copy (T-054-14, T-054-7).
* Good: rollback sets `usage.mode` to `off`, and the archive falls back to the 3.x rule on the same day; the tables can be dropped without losing knowledge (R-054-14).
* Good: the hint path reads nothing from these tables (T-054-16), so a learning fault cannot slow or break ranking.
* Bad: learned state is lost with a machine unless it is exported or backed up. The backup question is PRD-050 Q3.
* Bad: two stores describe each note, the vault and the state. Renames and forgets must update both in one transaction (T-054-19, T-050-12).
* Bad: the 3.x engine reads only the mirror keys `recall_count` and `last_recalled`, so the frontmatter mirrors must be kept until PRD-054 Q5 is decided (T-054-10).

### Confirmation

* Checked by: T-054-14 (state tables deleted, note hashes and archived set equal, export and import restore), T-054-7
  (archived set equals the 3.x `decay_short()` set on a copy of a frozen 3.0.1 vault), T-054-8 (no delete calls in the
  decay, consolidate and association modules outside `forget`), T-054-16 (hint reads nothing from these tables),
  T-050-1 (no `utility` key in any note), T-054-10 (3.x engine still reads and rewrites the mirrors).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. All questions this ADR depends on are decided; Mesut accepted it on 2026-11-30.

* PRD-054 Q5: decided: the option PRD-054 proposes (see its section 16).
* PRD-054 Q3: decided: the option PRD-054 proposes (see its section 16).

## Pros and Cons of the Options

### Option 1: Learned values in note frontmatter

* Good, because values travel with the note and are visible by hand.
* Bad, because each recall or co-recall rewrites the note, which breaks the files-as-truth rule (ADR 0004).

### Option 2: Fixed age-based decay

* Good, because it needs no learned state and is easy to explain.
* Bad, because it does not react to use; this is the problem that PRD-054 sets out to fix.

### Option 3: SQLite in the state directory (chosen)

* Good, because notes are unchanged by learning, and resets are safe.
* Good, because decay follows real use through the review state.
* Bad, because the state is a second store that needs its own backup and migration rules.

## More Information

* Related: PRD-050 (utility; Q3 on machine-local or synced), PRD-051 (correction candidates), PRD-053 (skill candidates), PRD-054 (associations and decay), PRD-002 (recall log), PRD-040 (backup).
* Related ADRs: 0003 (SQLite for state, vectors and provenance), 0004 (files as truth), 0043 (utility is machine-local SQLite state), 0046 (skills installed only by chat approval).
* Revisit: at Memory Spec v2 (PRD-010), or if the backup decision in PRD-050 Q3 changes where learned state is kept.
