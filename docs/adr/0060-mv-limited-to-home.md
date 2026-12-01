---
status: proposed
date: 2026-12-01
deciders: [Mesut]
---

# 0060: `humona mv` moves only under the home directory and edits only vault notes

## Context and Problem Statement
Moving a file by hand left notes pointing at the old path (PRD-003, observed 2026-11-27). `humona mv`
moves a file and rewrites the notes that mention it. A command that moves files and edits text can
damage more than it fixes. Where may it move files, and which files may it edit?

## Decision Drivers
- No change outside the user's own files; no edit of someone else's notes (PRD-003 R-003-6, R-003-11).
- A failed step leaves a state that `refs-to` can find again (R-003-9).
- The vault itself can never be moved away by mistake (R-003-3).

## Considered Options
- Option 1: Moves under HOME only; rewrites our vault notes only; files outside the vault and shared-vault
  notes are listed, never edited; symlinks are never moved or followed for rewriting.
- Option 2: Any path, with dry run as the default.
- Option 3: Rewrite every text file under the workspace too.

## Decision Outcome
Chosen option: "Option 1", because it covers the observed case (files on the desktop) and keeps every
edit inside data humona owns.

### Consequences
- Good: a repository file or a teammate's shared note is never edited; it is printed with its line.
- Good: the move happens first, so a failed rewrite is reported and recoverable.
- Bad: moves outside HOME (another volume) need the shell plus `humona refs-to`.
- Bad: the outside scan reads `.md` and `.txt` files of the workspace, about 0.3 s on a large workspace.

### Confirmation
- Checked by: T-003-5, T-003-6, T-003-8, T-003-10 in `tests/test_humona.py`.

## Pros and Cons of the Options
### Option 1: HOME only, vault notes only
- Good, because the blast radius is the user's own files and notes.
- Bad, because other volumes are not covered.

### Option 2: Any path
- Good, because it is general.
- Bad, because a mistyped path could move system files.

### Option 3: Rewrite the workspace too
- Good, because nothing is left pointing at the old path.
- Bad, because it edits repositories and documents humona does not own.

## More Information
- Related: PRD-003 section 9, Q1 and Q2 (Windows path forms out of scope for 3.1).
