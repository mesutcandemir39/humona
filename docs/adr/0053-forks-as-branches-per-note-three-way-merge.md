---
status: accepted
date: 2026-11-30
deciders: [Mesut]
---

# 0053: Forks as git branches; per-note three-way merge

## Context and Problem Statement

The design requires that parallel work is isolated: an agent or a fork writes to its own copy of the brain, and merging
into the main memory is explicit (design section 10; PRD-070 goal G3). Agents that write to memory need a place to write
that the main vault does not see until a merge. The merge changes the main memory, so it needs the user's approval
(design answer 8: merge, delete and Soul edits always need approval). A vault without git has no branches, so the fork
mechanism must also work with a directory copy. PRD-070 defines `fork`, `merge` and `discard` for both backends.

## Decision Drivers

* The main vault must be unchanged by writes in a fork, which is checked by a hash test (R-070-8, T-070-8).
* Merge changes the main memory, so it is a dry run by default and runs only with `--yes` (R-070-9).
* No conflict marker may be written into a note: a marker is a broken note that the AI may read as content (R-070-9, T-070-9).
* Fork and merge must work without git, with the same rules (R-070-7).
* A discarded fork can be brought back for a retention period before any purge (R-070-10).

## Considered Options

* Option 1: Forks as git branches, and merge as a whole-branch git merge (conflicts written as markers by git).
* Option 2: Forks as directory copies on every backend, with no branch, and merge as a file copy.
* Option 3: Forks as git branches when git is present, or directory copies without git; merge per note with a three-way merge (base, fork, main); a conflicting note is left unchanged on both sides and listed.
* Option 4: Automatic merge of forks when a fork is closed.

## Decision Outcome

Chosen option: "Option 3: git branch or directory copy, with per-note three-way merge", because it isolates writes
(driver 1), keeps the merge under the `--yes` gate (driver 2), never writes markers into notes (driver 3) and works without
git (driver 4). Option 1 makes git write conflict markers into notes and cannot run without git. Option 2 isolates writes
but gives no shared history for the fork and no cheap comparison on git machines. Option 4 changes the main memory
without approval, which the design's autonomy rule forbids.

Decided on 2026-11-30 (PRD-070 Q3): a discarded fork moves to `state/forks/.trash/` for 30 days (this PRD's
proposal).

### Consequences

* Good: an agent can write to memory without changing the main vault until the user runs `merge --yes` (T-070-8, T-070-9).
* Good: a conflicting note is never changed by a merge, so the main memory cannot contain a half-merged note (T-070-9).
* Good: rewind and merge share the same per-note three-way merge, so one merge test covers both (T-070-11).
* Bad: the merge code must handle note frontmatter key by key, a known risk (PRD-070 section 15); conflicts left unchanged mean the user resolves them by hand.
* Bad: two fork backends (branch and copy) must behave the same, so each fork test runs on both (T-070-8).
* Bad: a fork in the copy backend takes disk space in proportion to the vault until it is discarded or purged.

### Confirmation

* Checked by: T-070-8 (main vault hash unchanged by fork writes; fork trailer equals the fork name), T-070-9 (merge dry run changes nothing; no file contains `<<<<<<<`), T-070-10 (discard to trash, restore within 30 days, early purge refused), T-070-12 (path escape refused before any write).
* Mutation check: removing the `--yes` gate on `merge` must fail T-070-9 (PRD-070 section 14).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. All questions this ADR depends on are decided; Mesut accepted it on 2026-11-30.

* PRD-070 Q3: decided: the option PRD-070 proposes (see its section 16).

## Pros and Cons of the Options

### Option 1: Git branches and whole-branch git merge

* Good, because git already provides branches and a merge command.
* Bad, because git writes conflict markers into the working files, which breaks notes that the AI may read (PRD-070 section 9, rejected alternative).
* Bad, because it does not work without git.

### Option 2: Directory copies on every backend

* Good, because one mechanism works everywhere and needs no git.
* Bad, because a fork has no shared history with the main vault, so comparison and attribution need a separate mechanism.

### Option 3: Branch or copy, per-note three-way merge

* Good, because writes are isolated and merge is explicit and reversible.
* Good, because a conflict leaves both sides unchanged and is listed, so no note is broken by a merge.
* Bad, because the three-way merge for frontmatter is custom code with its own tests.

### Option 4: Automatic merge of forks

* Good, because it needs no user action.
* Bad, because it changes the main memory without approval, which the design's autonomy rule (answer 8) forbids.

## More Information

* Related: PRD-070 (sections 4, 5, 6, 9, 12, 16), PRD-062 (agent worktrees, which define the agent's runtime), PRD-071 (approval rules and audit line), ADR 0051, ADR 0052.
* Source PRD: `docs/prd/070-versioning.md`, section 9 "Needed ADRs"; question Q3 in section 16.
* Design: `memory/projects/humona/design-2026-11-27-rust-app.md`, section 10 (fork and merge for the whole brain or one agent) and the autonomy answer 8.
* Revisit: after the answer to Q3 (trash retention), or if a merge is found to change a note that was not in conflict.
