---
id: "003"
title: "humona mv and dead paths"
status: in-progress
version: "3.1"
phase: "3.1"
owner: Mesut
created: 2026-11-27
updated: 2026-12-01
depends_on: []
adrs: ["0060"]
---

# PRD-003: humona mv and dead paths

## 1. Summary
Notes in the vault refer to files by path (absolute, `~/`, or `$HOME/`). When a file moves, the
references break silently. This PRD adds `humona lint` checks for dead paths, `humona refs-to PATH`
to list the notes that mention a path, and `humona mv OLD NEW [--dry-run]`, which moves a file or
directory and rewrites every vault reference to it. Files outside the vault and notes in the shared
vault are listed and never edited. Success is measured by a tmp-vault test in which a moved file leaves
no dead path, and a `--dry-run` that changes no byte of the vault or the file tree.

## 2. Problem
Source: `memory/projects/humona/plan-2026-11-27-real-use-fixes.md`, item 3, observed on 2026-11-27.

- Two plan files were moved off the desktop during one cleanup session. Two vault notes kept the old
  paths (one working-memory note and one project note). They were found by hand with `grep` and fixed
  with `sed`. Nothing reported them: `humona lint` checks wiki links only (`cmd_lint`, `link_graph`), not
  file paths.
- The fix was manual and risky: `sed` over the vault bypasses `write_note`, so the `updated` field, the
  link graph and the recall caches were not refreshed.
- There is no command to answer "which notes mention this file" (`humona refs-to` does not exist).

Measurement that will confirm the need after the change: the count of dead paths `humona lint` reports
on the real vault on the day this PRD is merged (listed in Q4).

## 3. Goals
- G1: A dead path in a note is reported by `humona lint`, with its location.
- G2: Moving a file does not leave dead references in the vault.
- G3: Nothing outside the vault and nothing in the shared vault is edited.
- G4: The user can preview a move exactly.

## 4. Non-goals
- Rewriting paths in repository files or in notes outside the vault. Listed, never edited (R-003-6).
- Windows path forms (`C:\...`). Out of scope for 3.1; see Q2.
- Moving notes between layers or renaming a note's wikilink target. `humona mv` moves files; wikilinks
  are already name-based and are not changed.
- Any hook change. Owned by no PRD; lint and mv are CLI only.

## 5. Users and real scenarios
- Given a note that says the plan lives at a `~/Desktop` path, when the user runs `humona lint`, then
  the note is reported with its path, line and the dead target.
- Given a file under the home directory referenced by three notes in three forms, when the user runs
  `humona mv OLD NEW --dry-run`, then the output lists the three notes and the replacement counts, and
  no file changes.
- Given the same command without `--dry-run`, then the file is moved, the three notes are rewritten with
  the same form, `humona lint` reports no dead path for them, and the exit code is 0.
- Given a file outside the vault that also contains OLD, then `humona mv` lists it with its line and
  leaves it unchanged.

## 6. Requirements
- R-003-1 (MUST): `humona lint` reports each dead reference in a vault note: a path written as absolute,
  `~/`, or `$HOME/`, whose target does not exist. Each finding names the note, the line and the path.
  Lint stays report-only; its exit code is not changed by these findings.
- R-003-2 (MUST): Placeholders are not references. A candidate containing `<`, `>`, `{`, `}`, `*`, or
  `...` is skipped, and so is `$HOME` used with any other variable name.
- R-003-3 (MUST): `humona mv OLD NEW` moves a regular file or a directory. It refuses, with exit code 1
  and no change, when OLD does not exist, NEW already exists, OLD or NEW is a symbolic link, OLD is the
  vault or an ancestor of the vault, or either path is inside the shared vault.
- R-003-4 (MUST): After a successful move, every vault note's reference to OLD is rewritten to NEW in the
  same form it was written in (absolute, `~/`, or `$HOME/`). For a directory move, references to any path
  under OLD are rewritten. A match counts only at a path boundary: the next character is not a letter,
  digit, underscore, hyphen, or slash, and a dot is a boundary only when it is not followed by one of
  those. `a.md` does not match inside `a.md.bak`; `a.md.` at the end of a sentence does match.
- R-003-5 (MUST): `--dry-run` prints the planned move and each note that would change with its
  replacement count, and changes no file. Vault and target tree checksums are equal before and after.
- R-003-6 (MUST): A file outside the vault, or a note in the shared vault, that contains a reference to
  OLD is listed with its path and line. It is never edited.
- R-003-7 (MUST): Vault notes are rewritten through `write_note()`, so the header keys follow the existing
  rules (`updated` is set; unknown keys are kept verbatim by `merge_header`) and the link graph and
  recall caches are valid after the run.
- R-003-8 (MUST): `humona refs-to PATH [--json]` lists the vault notes that reference PATH or a path under
  it, each with note path, line and form. Shared-vault and outside-vault references are listed in
  separate sections. `--json` has `schema: 1`.
- R-003-9 (MUST): The move runs before the rewrites. If a rewrite fails for one note, the command reports
  that note's path, exits 1, leaves the moved file where it is, and prints the notes that still refer to
  OLD. Nothing is skipped silently.
- R-003-10 (MUST): On success, `humona mv` prints the moved path, one line per changed note with its
  replacement count, and the total; exit code 0.
- R-003-11 (MUST): The vault side never follows a symbolic link out of the vault: the walk of vault notes
  does not enter symlinked directories, and a symlinked note outside the vault is listed, not read for
  rewriting. The move side is limited to paths under the user's home directory; every model-chosen path
  for the vault side goes through `inside()`.

## 7. Surfaces

### 7.1 CLI command and JSON output
```text
humona lint [-n N] [--json]                  # adds a "dead paths" section; exit code unchanged
humona mv OLD NEW [--dry-run] [--json]       # new; exit 0 ok, 1 refused or failed write
humona refs-to PATH [--json]                 # new; exit 0
```
`humona mv --json`:
```json
{ "schema": 1, "dry_run": false, "moved": {"from": "...", "to": "..."}, "changed": [{"note": "...", "line": 12, "form": "~/", "replacements": 1}], "outside": [{"path": "...", "line": 3}], "shared": [], "failed": [] }
```
The `changed` list uses vault-relative note paths. Paths in `outside` are absolute, because they are not
in the vault.

### 7.2 MCP tool
Not applicable in 3.1 (no MCP surface; PRD-023). Candidate for the tool reference: `mv` as a write tool
with `dry_run` defaulting to true; `refs_to` read-only. Decided when PRD-023 lands.

### 7.3 Skill and slash command
Not applicable: no skill or slash command changes in 3.1. The audit checks that no installed skill tells
the model to move files with `mv` in the shell and skip the command.

## 8. Data and spec changes
- Vault schema: none. `SCHEMA` stays 1.
- Vault content: `mv` rewrites reference text in existing notes. No frontmatter key is added.
- Spec: lint and CLI reference entries for `mv` and `refs-to` when `docs/spec/` exists (PRD-021).
- Migration: none.

## 9. Design notes
Approach: a reference scan over the vault (`iter_docs(shared=False)`, which does not walk symlinked
directories), with a substring prefilter before any parse. The three forms are matched against the
resolved home directory: `~/` and `$HOME/` are expanded for comparison only; the text written back keeps
its form. Lint reuses the same scan with an existence check.

```text
forms(p):  abs  = str(p)
           tilde = "~/" + rel(home, p)       if p under home
           home_var = "$HOME/" + rel(home, p)
scan(note): for each line, for each form of OLD, find matches at a boundary -> (note, line, form, count)
mv:  check guards -> move -> for each note in scan: rewrite via write_note -> report
```

Decisions:
- The move side is limited to paths under the home directory (R-003-11). The brief asked to use the
  `inside()` rules. `inside()` checks the vault, and most moved files are outside the vault (the
  desktop case), so `inside()` guards the vault side only. Q1 asks whether the move should be limited
  further.
- Move first, rewrite second (R-003-9): a failed move changes nothing; a failed rewrite is reported and
  is recoverable by running `refs-to` and fixing the listed notes.
- No change to wikilinks; they are names, not paths.

Locations touched: `cmd_lint` (new dead-path section; link checks unchanged), new `cmd_mv`, new
`cmd_refs_to`, helpers for the forms and the boundary test (`engine/humona.py`).

Rejected: shelling out to `grep`/`sed` (bypasses `write_note` and the guards); rewriting outside the
vault (R-003-6 forbids it); a symlink-following walk (R-003-11 forbids it).

Decision that needs an ADR before the PRD is done: the home-directory limit for the move (section 9 is
the record for now).

## 10. Tests
Tests live in `tests/test_humona.py`, named `test_T003_<n>_...` with a `# T-003-<n>` comment. Each test
sets `HOME` to a temporary directory and uses a throwaway vault, so the real home directory is never
touched.

| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-003-1 | unit | R-003-1, R-003-2 | all four | A note with a dead `~/` path is reported with note, line and path; an existing path is not; `<path>`, `{a,b}` and `$OTHER/` candidates are skipped. |
| T-003-2 | integration | R-003-3, R-003-4, R-003-7, R-003-10 | all four | Note mentions the file in absolute, `~/` and `$HOME/` forms; `mv` moves the file, rewrites the note in the same forms, `lint` reports no dead path for it, exit 0. |
| T-003-3 | unit | R-003-4 | all four | Boundary: `a.md.bak` is not changed by a move of `a.md`; `a.md.` (sentence end) and `a.md:12` are changed. |
| T-003-4 | integration | R-003-5 | all four | `mv --dry-run` prints the changes; checksums of the vault tree and the target tree are equal before and after. |
| T-003-5 | security | R-003-6, R-003-11 | all four | A file under HOME outside the vault containing OLD is listed with line and unchanged (checksum); a shared-vault note containing OLD is listed and unchanged. |
| T-003-6 | security | R-003-3, R-003-11 | all four | Refused with exit 1 and no change: OLD is a symlink; NEW exists; OLD outside HOME; OLD is the vault. |
| T-003-7 | integration | R-003-8 | all four | `refs-to` lists the note, line and form; sections for shared and outside references; `--json` equals the snapshot. |
| T-003-8 | unit | R-003-9 | all four | With `write_note` patched to fail for one note: exit 1, the note path printed, the moved file in its new place, the remaining references listed. |
| T-003-9 | unit | R-003-4 | all four | Directory move: references to `OLD/child.md` become `NEW/child.md`, in the same form. |
| T-003-10 | security | R-003-11 | all four | A symlinked directory inside the vault that points outside holds a note containing OLD: the note is not read for rewriting and not changed; it is listed as outside. |
| T-003-11 | unit | R-003-10 | all four | Summary lines equal the number of changed notes plus the move line; exit 0. |

Failure and edge cases:
- T-003-12 (unit, R-003-3): NEW's parent directory does not exist: refused with a message; nothing moved.
- T-003-13 (unit, R-003-1): a dead path inside a fenced code block is still reported (code is not exempt).
- T-003-14 (unit, R-003-4): a reference in the frontmatter header is rewritten (keys are not exempt).

Coverage (every requirement and the tests that prove it):
- R-003-1: T-003-1, T-003-13
- R-003-2: T-003-1
- R-003-3: T-003-2, T-003-6, T-003-12
- R-003-4: T-003-2, T-003-3, T-003-9, T-003-14
- R-003-5: T-003-4
- R-003-6: T-003-5
- R-003-7: T-003-2
- R-003-8: T-003-7
- R-003-9: T-003-8
- R-003-10: T-003-2, T-003-11
- R-003-11: T-003-5, T-003-6, T-003-10

## 11. Performance budget
| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| `humona lint` total on 507 files | < 2 s warm, dead-path section included | `tools/bench.py` lint row, 10 runs | not measured yet (lint is not in the hook path) |
| `humona mv` scan and rewrite, 507 files, one referenced note | < 1 s | 10 runs, tmp vault | not measured yet |
| `humona refs-to` on 507 files | < 1 s | 10 runs | not measured yet |
| Hook latency | no change (no hook uses this code) | `tools/bench.py` hint row unchanged | 0.20-0.27 s warm, 2026-11-27 |

## 12. Security and privacy
- Threat: a model-chosen OLD or NEW moves a file the user did not intend (for example, a file under home
  that is a credential store). Mitigation: move limited to HOME, refusal list in R-003-3, `--dry-run`
  first, and the skill rule in 7.3. Test: T-003-6.
- Threat: a rewrite writes outside the vault or into the shared vault. Mitigation: R-003-6 and R-003-11;
  vault walk without symlinks. Test: T-003-5, T-003-10.
- Threat: a symlink swaps a target during the move. Mitigation: symlinks refused for OLD and NEW; final
  component not followed. Test: T-003-6.
- Threat: note text (model-written) contains a path that makes `mv` rewrite unrelated text. Mitigation:
  boundary rule R-003-4; rewrite touches only matched forms. Test: T-003-3.
- Stored data: none new. Paths in lint output include the home directory; the output is local.

## 13. Rollout and migration
- Default on: the new commands and the lint section exist from the release. Nothing runs automatically.
- Existing vaults: no change on first run.
- Rollback: reinstall 3.0.1. Notes rewritten by `mv` keep the new paths, which is the intended result;
  no data needs restoring. Hooks are not changed, so `settings.json` is untouched.
- Migration: none.

## 14. Audit checklist
- [ ] PASS  [ ] FAIL  Every requirement in section 6 has at least one passing test in section 10.
- [ ] PASS  [ ] FAIL  Every test in section 10 is named after a requirement it proves (no orphan tests).
- [ ] PASS  [ ] FAIL  Tests fail when the feature is removed (mutation check on the key paths named below).
- [ ] PASS  [ ] FAIL  No behaviour outside section 1 and section 6 was added (scope check against the diff).
- [ ] PASS  [ ] FAIL  docs/spec, CLI/JSON reference, MCP reference and skill text match the behaviour (`mv` and `refs-to` in the CLI reference).
- [ ] PASS  [ ] FAIL  Section 11 budgets measured on all four platforms and met.
- [ ] PASS  [ ] FAIL  Section 12 security cases all have passing tests (T-003-5, T-003-6, T-003-10).
- [ ] PASS  [ ] FAIL  Migration tests still green (tests/migration/) and rollback verified. (Not applicable: no migration.)
- [ ] PASS  [ ] FAIL  Full suite green on all four platforms; no regression against the last release.
- [ ] PASS  [ ] FAIL  Checksums of the vault and of the outside files are unchanged after `mv --dry-run` and after every refused move (T-003-4, T-003-5, T-003-6).
- [ ] PASS  [ ] FAIL  No code path in `cmd_mv` writes a file with `open()` or `sed`; every note write goes through `write_note()` (grep the diff).
- [ ] PASS  [ ] FAIL  CHANGELOG entry written; ADR exists for the home-directory limit in section 9.
- Key mutation paths for this PRD: the symlink refusal in the guard; the boundary test in the rewrite; the `write_note` call in the rewrite loop; the `inside()` check on the vault walk.

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| A rewrite misses a form (for example a path inside a code block with a different prefix) | med | med | Three forms tested; lint reports what remains; `refs-to` gives the list to check. |
| The boundary rule rewrites too little (unusual punctuation) | low | low | T-003-3 covers the punctuation set; the dry run shows it before any change. |
| Move succeeds and a rewrite fails | low | med | R-003-9: exit 1 and the remaining list; the user fixes by hand. |
| The home-directory limit is too narrow for some users | med | low | Q1; `mv` refuses with a message, nothing else changes. |
| PRD larger than phase 3.1 allows | med | med | Three commands; dead-path check reuses the scan. |

## 16. Open questions
- Q1: Limit of the move. Options: (a) under HOME (proposed), (b) under HOME and the workspace root only,
  (c) any path with the dry run as the default. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q2: Windows path forms (`C:\Users\...`). Options: (a) out of scope for 3.1 (proposed), (b) detect the
  forms in lint only. Decided by: Mesut, after the Windows CI run is available. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q3: Should lint also check code-fenced paths as references? Proposed: yes (T-003-13). Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q4: How many dead paths does the real vault have today? The count is produced by the first `lint` run
  after the change and recorded in the audit file. Decided by: the audit (not a design choice).
  First count, 2026-12-01: 55 dead references in non-archived notes (43 of them in short-term episodes).

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.1 | In progress: dead-path section in `lint` (and `--json` key `dead_paths`), `humona mv`, `humona refs-to`; `write_note` takes the header text to merge into, so paths inside nested header blocks are rewritten too. T-003-1 to T-003-14 green on macOS arm64. Precision choices from the first real-vault run (883 findings, mostly noise): absolute paths count only under /Users, /home and /Volumes (not /tmp, /etc or API routes); archived notes are skipped as in the rest of lint; `…` marks a truncated placeholder; a path cut at a space is alive when a name in its folder starts with it (Unicode-normalised). Outside-the-vault references are searched in the workspace's `.md` and `.txt` files. `refs-to` 0.8-0.9 s on the real vault and workspace after a substring prefilter. ADR 0060 proposed | Claude Opus 5.5 (build) |
| 2026-12-01 | 1.0 | Approved by Mesut. Questions in section 16 that wait for a measurement, spike or phase start stay open and are decided when that point comes | Mesut (approval) |
| 2026-11-30 | 0.2 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft from plan item 3 | Claude (drafted for Mesut) |
