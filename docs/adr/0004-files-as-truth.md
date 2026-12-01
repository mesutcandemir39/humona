---
status: accepted
date: 2026-11-27
deciders: [Mesut]
---

# 0004: Markdown files are the source of truth

## Context and Problem Statement

The vault is the user's memory. In 3.x it is Markdown with YAML frontmatter and `[[wikilinks]]`,
versioned in git, and readable in any editor. The 4.0 design adds indexes, learning scores and sync.
The question is where the authoritative copy of a note lives: in the files, or in a database that the
files are exported from. The answer constrains PRD-010 (Memory Spec v1), PRD-020 (Rust core), PRD-040
(sync) and PRD-090 (migration from 3.x).

## Decision Drivers

* Notes open in any editor (Obsidian, VS Code, Typora) without a converter (design principle 2).
* Every automatic change is a reasoned, revertible commit (design principle 6).
* The 3.x vault must be readable and usable by 4.0 with no conversion (design section 13).
* Every index can be rebuilt from the files alone.

## Considered Options

* Option 1: Markdown with frontmatter is the truth; all indexes, scores and caches are derived.
* Option 2: SQLite is the truth; Markdown is an export.
* Option 3: A hybrid where whichever copy changed last wins.

## Decision Outcome

Chosen option: "Option 1: files are the truth", because it is the only option where the user can read,
diff and repair the memory without the product, and it makes every index disposable. Option 2 turns
the export into a second copy that drifts. Option 3 makes conflicts unpredictable; the design handles
concurrent edits explicitly instead (atomic writes, a mtime check and a `.conflict` copy, design
section 5).

### Consequences

* Good: `cat`, `grep`, `git diff` and Obsidian work on the vault as they do in 3.x.
* Good: a corrupt index is a rebuild, not a data loss.
* Good: git history per note gives versioning and blame without a second history store.
* Bad: each read of a note parses a file; the index exists to hide that cost (ADR 0003).
* Bad: concurrent writers need the atomic-write and conflict rules, which must be tested.

### Confirmation

* Checked by: PRD-010 conformance tests (`tests/conformance`) that read a vault written by the 3.x
  engine; the PRD-020 rebuild test (ADR 0003); the PRD-090 migration test, which requires that
  `migrate` leaves the note files byte-identical (`tests/migration`). Test IDs are assigned in those
  PRDs.

## Pros and Cons of the Options

### Option 1: Files are the truth

* Good, because the memory survives the product and any editor can open it.
* Good, because git gives history and diffs for free.
* Bad, because parsing cost must be paid for by indexes.

### Option 2: SQLite is the truth

* Good, because queries and transactions are simple.
* Bad, because the Markdown becomes an export that can be stale, and the user cannot edit the
  database with a text editor.

### Option 3: Hybrid, last write wins

* Good, because both copies can be edited.
* Bad, because a silent overwrite of a note is the failure mode the design forbids (principle 6).

## More Information

* Related: PRD-010, PRD-020, PRD-040, PRD-090; design principles 2 and 6, sections 4, 5 and 13.
* Revisit: not planned. A change of this decision needs a new ADR that supersedes this one.
