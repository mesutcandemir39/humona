---
status: accepted
date: 2026-11-30
deciders: [Mesut]
---

# 0051: Versioning on vault git plus always-on local journal

## Context and Problem Statement

humona 4.0 must give the vault a history that a person can read, compare, restore and attribute (PRD-070). The 3.x
engine has no history command, and without a `.git` directory it keeps no history at all: `sync_push` returns at once
when git is absent, so `humona backup` (tar.gz) is the only copy (PRD-070 section 2). The vault is a git repository in
the maintainer's setup, and git is already the sync transport (PRD-040). The history layer must therefore work with and
without git, and it must not become a second source of truth beside the Markdown files (ADR 0004).

## Decision Drivers

* Everything in PRD-070 works without git (goal G5; R-070-7 and test T-070-7).
* Notes stay the only truth: history records changes and must not hold a copy that can disagree with the files (ADR 0004).
* A write must be recoverable after a crash: the journal and the file must agree after an interrupted write (R-070-1).
* Git remains the sync transport and the remote copy (PRD-040, PRD-041); the history must not duplicate sync.
* The journal is local and is not synced, so no machine-specific history leaves the machine (PRD-070 section 8).

## Considered Options

* Option 1: Git history only, with the journal omitted (history exists only when `.git` exists).
* Option 2: Local journal only, with git used for sync and never read for history.
* Option 3: Two layers: a local journal written before every file change, and the vault's git history when git is present.
* Option 4: SQLite as the history store holding note content.

## Decision Outcome

Chosen option: "Option 3: Two layers", because it is the only option that gives history without git and also uses the
git history that sync already produces. Option 1 fails the no-git goal (G5). Option 2 gives a local history but leaves the
git history unused and gives no remote copy of the revisions. Option 4 stores content beside the files, which makes a
second truth and is rejected by ADR 0004.

The write path is: append the journal entry and store the new content object, then replace the file, then commit when
`.git` exists. The journal is a file (`state/history/journal.jsonl`, append plus fsync) and is not a source of truth; on
disagreement after a crash the file wins and the journal is reconciled at the next start.

The journal retention is 90 days (PRD-070 Q2, decided 2026-11-30).

### Consequences

* Good: history and blame work on a vault without git, with the same output as on the git backend (golden test T-070-6, T-070-7).
* Good: the git history stays the remote copy, and the local journal adds no network traffic.
* Good: an interrupted write leaves the file and journal in agreement (kill test T-070-1).
* Bad: every write is recorded twice on a machine with git (one journal entry and one commit), so the local state grows.
  The size budget is set in PRD-070 section 11 and is not yet measured.
* Bad: two backends must produce the same output, so each history command needs a golden test on both (T-070-6).
* Bad: the journal is a second record of what changed; it must be pruned on the 90-day rule (T-070-16) and not be treated as a backup.

### Confirmation

* Checked by: T-070-1 (kill during write, journal agrees with file), T-070-6 (blame golden on git and no-git backends),
  T-070-7 (every history behaviour holds without `.git`), T-070-15 (old 3.x commits remain readable).
* Audit criterion: PRD-070 section 14, "ADRs 0051 to 0053 exist for the decisions in section 9".

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. All questions this ADR depends on are decided; Mesut accepted it on 2026-11-30.

* PRD-070 Q2: decided: the option PRD-070 proposes (see its section 16).
* PRD-070 Q1: decided: the option PRD-070 proposes (see its section 16).

## Pros and Cons of the Options

### Option 1: Git history only

* Good, because there is one record and no extra write.
* Good, because `git blame` and `git log` already exist and are known to users.
* Bad, because a vault without `.git` has no history at all (PRD-070 section 2).
* Bad, because a write cannot be recorded before the file changes, so a crash can leave history without the change.

### Option 2: Local journal only

* Good, because it works without git and is independent of sync.
* Bad, because the git history that sync already produces is not used, and the revisions are not in the remote copy.
* Bad, because two histories (journal and git) would still exist for users who run sync, with no link between them.

### Option 3: Two layers (journal always, git when present)

* Good, because it meets the no-git goal and uses the git history for sync and the remote copy.
* Good, because the journal is written before the file, so an interrupted write is detectable.
* Bad, because two records must be kept consistent and reconciled after a crash.

### Option 4: SQLite as the history store holding content

* Good, because queries over history are fast and simple.
* Bad, because note content would be stored outside the files, which is a second truth (ADR 0004).
* Bad, because a SQLite file in the vault would need its own sync and backup rules.

## More Information

* Related: PRD-070 (sections 1, 2, 9, 16), PRD-040 (sync transport), PRD-041 (encryption), ADR 0004 (files as truth), ADR 0052, ADR 0053.
* Source PRD: `docs/prd/070-versioning.md`, section 9 "Needed ADRs" and section 16 questions Q1 and Q2.
* Measured 2026-11-27 (as stated in PRD-070 section 2): 144 commits in the maintainer's vault; no history command in 3.x.
* Revisit: if the journal size or write overhead budget in PRD-070 section 11 is missed, or after the answer to Q2 (retention).
