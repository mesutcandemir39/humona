---
status: proposed
date: 2026-11-27
deciders: [Mesut]
---

# 0033: Managed block contract for instruction-file rendering

## Context and Problem Statement

Each harness reads instruction files at session start: the user-level `CLAUDE.md` (and its equivalents for other
harnesses), a per-area file in the workspace, and a per-repository file. 3.x writes a block into the user-level
file between two markers (`setup/install.py:43-44`, `install_claude_md` at `:149-160`). 4.0 renders more
targets, and some are files that humona does not otherwise own. The rendering contract (which bytes humona may
change, how it recognises its own block, and which file it may overwrite) must be fixed before PRD-032 is built.
Source: PRD-032 sections 9.1 to 9.4, requirements R-032-1 to R-032-5 and R-032-12.

## Decision Drivers

* Bytes outside the humona block are never changed, including CRLF, BOM, trailing spaces and missing final newlines (T-032-3).
* A whole-file target is overwritten only when humona generated it, marked by an ownership marker, or when the user approves an adoption (R-032-12).
* Only rules and Soul text, never notes, logs or secrets, reach a rendered file; private content is refused in repository paths (R-032-9, R-032-10).
* A render is repeatable: the same sources give the same bytes, so a second run changes nothing (R-032-6, T-032-6).
* Writes go through a temporary file and a rename, and never through a symbolic link (R-032-13).

## Considered Options

* Option 1: A managed block between two markers in each target, with a whole-file target only when the file carries the generated marker, and a scope split (global, area, project, directory).
* Option 2: Symbolic links from one master file into each harness location.
* Option 3: A full templating engine with include directives inside the harness file.
* Option 4: Render a timestamp or the last session summary into the file.

## Decision Outcome

Chosen option: "Option 1: Managed block with markers, ownership marker and scope split", because it is the only
option that keeps user text byte-identical (driver 1), needs no symbolic links (driver 5), and keeps the static
files free of per-session data (driver 3). Option 2 fails on Windows without elevated rights, differs between
harnesses in how they follow links, and would expose the vault inside a repository (PRD-032 section 9.4).
Option 3 adds an engine and an include syntax that support differs by harness. Option 4 breaks the repeatable
render (driver 4) and sends per-session data into files read every session.

### Consequences

* Good: the same marker strings as 3.x are kept, so a 3.0.1 `CLAUDE.md` is replaced in place on the first 4.0 render (T-032-2, T-032-23).
* Good: a malformed block (start only, end only, two blocks, marker in the body) is reported with exit 3 and the file is not touched (T-032-5).
* Good: `--check` runs the same build and compares bytes without writing, so drift is visible in `doctor` (T-032-7, T-032-20).
* Good: Soul text is limited to global targets and agent files, so project files carry only a pointer (T-032-9).
* Bad: the block budget (2,000 tokens for the global scope, a proposal) may need a measured value before the P3 audit (PRD-032 Q4).
* Bad: whole-file targets need an explicit adoption step for files that already exist without the marker (T-032-12).
* Bad: the harness file locations for Gemini CLI, Cursor and other harnesses are verified only at the P3 build; until then those templates are not shipped (PRD-032 Q3).

### Confirmation

* Checked by: T-032-3 (bytes outside the block identical over CRLF, BOM and no-final-newline fixtures), T-032-5 (malformed blocks rejected), T-032-6 (second render reports `unchanged`), T-032-9 (Soul only in global output), T-032-12 (whole-file ownership and adoption), T-032-13 (no write through a symbolic link; crash before rename leaves old bytes), T-032-18 (revert refused after an edit outside the block), T-032-23 (3.0.1 file replaced in place).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. Questions still open keep this ADR proposed.

* PRD-032 Q1: decided: the option PRD-032 proposes (see its section 16).
* PRD-032 Q2: decided: (c) ask once per repository at first render and remember the answer.
* PRD-032 Q3: still open (waits for a measurement, a spike or a phase start).
* PRD-032 Q4: still open (waits for a measurement, a spike or a phase start).

## Pros and Cons of the Options

### Option 1: Managed block with markers and scope split

* Good, because user text is kept byte-identical and the contract is checkable by a byte diff.
* Good, because the 3.x marker strings and append rules are reused, so migration is in place.
* Bad, because a user who edits inside the block loses that edit on the next render; the block is documented as generated.

### Option 2: Symbolic links from a master file

* Good, because one file serves every harness.
* Bad, because Windows needs elevated rights for symbolic links, and a linked project file would expose the vault in a repository (PRD-032 section 9.4).

### Option 3: Templating engine with include directives

* Good, because it can compose text from several sources.
* Bad, because include support differs by harness and the block becomes harder to audit; the PRD defers it.

### Option 4: Timestamp or session summary in the file

* Good, because the file shows when it was last rendered.
* Bad, because it breaks R-032-6 and places per-session data into a file that is read every session.

## More Information

* Source PRD: PRD-032 (instruction-file rendering). Related: PRD-030 (harness adapters, the connect path), PRD-060 (Soul), PRD-071 (permissions, the only grant path), PRD-061 (agent files); ADR 0010 (English soul files), ADR 0004 (files as truth).
* Revisit: before the P3 audit, when the global budget is measured; and when a harness changes how it loads instruction files.
