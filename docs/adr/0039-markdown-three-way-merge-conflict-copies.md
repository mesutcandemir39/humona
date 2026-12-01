---
status: accepted
date: 2026-11-30
deciders: [Mesut]
---

# 0039: Markdown three-way merge and conflict copies

## Context and Problem Statement

When two machines edit the same note while offline, 3.x aborts the rebase or merge (`repair_repo()` in
`engine/humona.py`) and the user's local edit is not kept as a readable file. PRD-040 must merge Markdown
notes that changed on both sides, keep every edit that cannot be merged safely, and never drop an edit
silently. The merge must be predictable enough that a user can trust a clean result, and frontmatter
(which carries kind, project, validity dates and superseded links) must not be changed by a guess.

## Decision Drivers

* No edit is lost silently; both versions survive any conflict (PRD-040 R-040-7, goal G6).
* A merge that reports clean must be correct; a wrong clean merge is the highest-impact risk (PRD-040 section 15).
* Frontmatter is never merged automatically, because its keys carry meaning for recall, validity and supersession.
* Results are the same on Windows and Unix checkouts (CRLF and LF).
* Conflict handling stays inside the core, so the rule is testable for every provider (ADR 0037).

## Considered Options

* Option 1: Three-way merge of the Markdown body with the last common snapshot as base; non-overlapping hunks merge;
  overlapping hunks or any frontmatter conflict write a `<name>.conflict-<host>-<date>.md` copy and keep both versions.
* Option 2: Last writer wins by modification time.
* Option 3: Always keep both versions as copies, with no merge at all.

## Decision Outcome

Chosen option: "Option 1: Three-way body merge with conflict copies on any doubt", because it merges the
common case where two edits touch different paragraphs, and it keeps both versions whenever the result is
not certain. Option 2 drops one side by design, which breaks goal G6. Option 3 is safe but makes every
offline edit to a note a manual task, which the user is not asked to accept for non-overlapping edits.

### Consequences

* Good: disjoint edits in a note body merge without user action, and overlapping edits are never lost (T-040-7).
* Good: both versions are kept byte for byte in a conflict copy, so the user can compare them in any editor.
* Good: frontmatter conflicts always stop for the user, which protects `kind`, `valid_until` and `superseded_by`.
* Bad: a conflict copy is an extra note that the user must resolve; `humona doctor` lists open copies (PRD-040 section 9.4).
* Bad: a clean merge can still be semantically wrong; the rule is conservative but not a proof of meaning.
* Bad: the merge code must handle CRLF on Windows checkouts, which adds fixture cases (T-040-7 edge case).

### Confirmation

* Checked by: T-040-7 (disjoint edits merge clean; overlapping edits write a conflict copy that keeps both versions byte
  for byte; a frontmatter conflict is never auto-merged; CRLF merges like LF), T-040-2 (3.x git scenarios, including the
  interrupted rebase repair, keep their output), and the mutation check on the conflict-copy branch (PRD-040 section 14, path c).

## Pros and Cons of the Options

### Option 1: Three-way body merge with conflict copies

* Good, because it merges common, safe cases and stops on every uncertain one.
* Good, because no edit is dropped and the rule is easy to state.
* Bad, because a conflict copy adds a manual step, and the merge code is more to maintain.

### Option 2: Last writer wins by mtime

* Good, because it is trivial to implement and explain.
* Bad, because the losing side's edits are dropped silently, which breaks goal G6 and the no-silent-loss rule.
* Bad, because mtime is not reliable across machines and copies.

### Option 3: Always keep both as copies

* Good, because nothing is ever merged wrongly and the code is small.
* Bad, because every concurrent edit to a note becomes a manual resolution, even when the edits do not overlap.

## More Information

* Related: PRD-040 (sections 9.4, 10 T-040-7, 14, 15), ADR 0037 (provider trait), ADR 0038 (last common snapshot as base), ADR 0004 (files are the truth), 3.x `repair_repo()` (`engine/humona.py`).
* No open question in PRD-040 section 16 changes this decision.
* Revisit: if conflict copies are found to pile up in real use (measured through `humona doctor` after the first monthly restore test), or if a Markdown-aware merge tool is shown to be safe for frontmatter.
