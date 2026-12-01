---
id: "004"
title: "Similar-note warning"
status: in-progress
version: "3.1"
phase: "3.1"
owner: Mesut
created: 2026-11-27
updated: 2026-12-01
depends_on: []
adrs: ["0061"]
---

# PRD-004: Similar-note warning

## 1. Summary
`humona remember` refuses to write a new note when it finds a "similar" existing note, and prints
`SIMILAR EXISTS`. The gate also blocks on any search hit with a BM25 score above 3.0, a number that grows
with the size of the vault, so unrelated notes block each other. This PRD removes the absolute score as a
blocking criterion. A note is blocked only on real title overlap (at least half of the new title's
tokens) or on a semantic cosine above a threshold when the semantic daemon is already running. Otherwise
the note is written and the close matches are printed as `near:` lines. The flags `--into`, `--replace`,
`--supersedes`, `--new` and `--decide` keep their behaviour. Success is measured by the two observed
unrelated titles being written, and an exact duplicate title still being blocked.

## 2. Problem
Source: `memory/projects/humona/plan-2026-11-27-real-use-fixes.md`, item 4, observed on 2026-11-27.

- A new note titled as a statement about the desktop ("the desktop holds only daily items") was blocked
  by two unrelated notes, one about a document-sample skill and one about pending work on a document
  project. Their BM25 scores were 24.3 and 21.1. The user had to pass `--new` to write it.
- Cause in `cmd_remember()`: the candidate filter is
  `h[0] > 3.0 or len(tt & title_tokens) >= max(1, len(tt) // 2)`. The first clause has no relation to
  similarity. BM25 scores scale with the corpus (`search_docs` uses corpus statistics), so the threshold
  of 3.0 is not calibrated to any vault size. How often this blocks on the real vault is not measured
  yet (Q3); the two observed cases show that it does block unrelated notes.
- The title rule itself uses `len(tt) // 2`, which is one short for odd title lengths (three tokens need
  two overlaps, but the code asks for one).

Measurement to confirm the change: the number of `SIMILAR EXISTS` outputs on the real vault in the 30
days before and after (Q3).

## 3. Goals
- G1: A block means the new note is a near duplicate, not a word match.
- G2: The gate does not depend on the number of notes in the vault.
- G3: Matches that do not block are shown, so the user can still decide.
- G4: Existing write flags behave as before.

## 4. Non-goals
- Merging or de-duplicating notes that are already in the vault. That is the dream cycle (plan phase 2,
  item 8), not this PRD.
- Changing search ranking. `search_docs` is not modified.
- Changing `--decide` (LLM decision). It runs on blocking matches only, as before.
- Any change to the hook path. `remember` is a CLI command.

## 5. Users and real scenarios
- Given a vault containing a note on a document-sample skill and a note on pending document work, when the
  user runs `humona remember -t semantic "Desktop holds only daily items" "..."`, then the note is written,
  the output starts with `ADDED →`, and up to three `near:` lines list the two notes with their scores.
- Given an existing note titled "Deploy targets", when the user runs `remember` with the same title, then
  the output is `SIMILAR EXISTS`, nothing is written, and the flags are listed as before.
- Given the semantic daemon is running and a note about the same subject exists with cosine 0.91, when
  the user writes a new note with a different title on that subject, then the write is blocked and the
  output names the note.
- Given the daemon is not running, when the user writes the same note, then the write is not blocked by
  semantics and the semantic model is not loaded.

## 6. Requirements
- R-004-1 (MUST): A candidate blocks the write only if (a) the count of title tokens shared with the
  candidate's file stem and title is at least half the count of the new title's tokens, that is
  `2 * shared >= n`, or (b) the semantic cosine between the new note and the candidate is at least
  `remember_sem_block` and the daemon is running.
- R-004-2 (MUST): When nothing blocks, the note is written and up to three candidates from the same search
  are printed as `near: PATH  (score)` lines after the `ADDED →` line. The exit code is 0.
- R-004-3 (MUST): A new title equal to an existing note's title after normalisation (lower case, words
  stemmed, punctuation removed) blocks, whatever the scores.
- R-004-4 (MUST): `--into`, `--replace`, `--supersedes`, `--new` and `--decide` keep their observable
  behaviour: the existing tests for these flags pass unchanged, and their output is the same.
- R-004-5 (MUST): The semantic check runs only when the semantic daemon is already running and the
  semantic model is enabled (the same condition as `cmd_hint`). It never starts the daemon or loads a model.
- R-004-6 (SHOULD): `remember_sem_block` is a config key in `state/config.json`, default set from Q2.
- R-004-7 (MUST): No BM25 score is compared with a constant in `cmd_remember` for the purpose of blocking.
  The result of a block does not depend on the number of notes in the vault, only on the titles and the
  semantic cosine.
- R-004-8 (MUST): A new note never overwrites an existing file. When the target path already exists, the
  write uses a new name or is refused; it does not replace content (the path collision check of
  `new_note` is kept).

## 7. Surfaces

### 7.1 CLI command and JSON output
```text
humona remember -t <type> "Title" "body" [flags]     # output: ADDED → / SIMILAR EXISTS / near: lines
```
Output rules:
- Blocked: `SIMILAR EXISTS — decide: ...` followed by the blocking candidates, as today. Exit code: as
  today (0).
- Written with near matches:
```text
ADDED → memory/1-ShortTerm/...md
near: memory/3-LongTerm/Core/...md  (21.1)
near: memory/3-LongTerm/Notes/...md  (24.3)
```
`remember` has no `--json` today. Adding it is out of scope (see Q4).

### 7.2 MCP tool
Not applicable in 3.1 (no MCP surface; PRD-023). When PRD-023 lands, the `remember` tool returns the same
blocked/near fields.

### 7.3 Skill and slash command
Not applicable: no skill or slash command changes in 3.1. The skill text that tells the model to pass
`--new` after a block is reviewed in the audit; it stays valid, because `--new` keeps its behaviour.

## 8. Data and spec changes
- Vault schema: none. `SCHEMA` stays 1. No frontmatter key is added.
- Config: one new optional key `remember_sem_block` in `state/config.json`.
- Spec: CLI reference entry for the `near:` output when `docs/spec/` exists (PRD-021).
- Migration: none.

## 9. Design notes
The block decision moves into a pure function that takes the new title tokens, the candidate titles and
stems, and an optional cosine per candidate, and returns the blocking set and the near set. `cmd_remember`
calls it; it does not change `search_docs`.

```text
block(tt, cand):   overlap = tt ∩ toks(stem + title)
                   title_block = 2 * len(overlap) >= len(tt) and len(tt) > 0          (R-004-1 a)
                   sem_block   = daemon_running and cos >= remember_sem_block          (R-004-1 b, R-004-5)
                   dup_block   = normalise(title) == normalise(cand.title)            (R-004-3)
near = top 3 candidates not in blocking set
```

Rejected alternatives:
- A higher absolute BM25 threshold. Rejected: it would still grow wrong with the vault; the new gate has no
  score constant at all.
- Blocking on the semantic cosine without a running daemon. Rejected: it would load a model on the write
  path, a cold start the user would feel.
- Always warning, never blocking. Rejected: exact duplicate titles still create noise; R-004-3 keeps them
  blocked.

Locations touched: `cmd_remember` (candidate filter and output), a pure helper for the gate, the config
read for `remember_sem_block`. `new_note` is not changed.

Decision that needs an ADR before the PRD is done: the blocking rule (section 9 is the record for now).

## 10. Tests
Tests live in `tests/test_humona.py`, named `test_T004_<n>_...` with a `# T-004-<n>` comment, in a
throwaway vault. Titles in fixtures are synthetic, with the same token counts as the observed titles.

| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-004-1 | unit | R-004-1, R-004-2 | all four | Two fixture notes whose BM25 scores are above 3.0 but whose titles share no token with the new title: the note is written, output starts `ADDED →`, two `near:` lines appear, exit 0. |
| T-004-2 | unit | R-004-3 | all four | A new title equal to an existing title (different case and punctuation) is blocked with `SIMILAR EXISTS`; nothing is written. |
| T-004-3 | unit | R-004-1 | all four | Boundary: 4 title tokens with 2 shared blocks; with 1 shared does not. 3 tokens with 2 shared blocks; with 1 does not. |
| T-004-4 | unit | R-004-5 | all four | Daemon not running: the semantic function is not called (patched to fail if called) and the model is not loaded. |
| T-004-5 | integration | R-004-1 (b) | all four | With a fake warm daemon returning cosine 0.91 for a candidate and `remember_sem_block` at 0.85: the write is blocked and names the candidate; at 0.80 it is written. |
| T-004-6 | golden | R-004-4 | all four | The existing tests for `--into`, `--replace`, `--supersedes`, `--new` and `--decide` pass unchanged; the output of each equals the 3.0.1 snapshot. |
| T-004-7 | unit | R-004-7 | all four | A vault of 2,000 synthetic notes: an unrelated title with a high BM25 match is written; the decision is the same as in a 50-note vault. |
| T-004-8 | unit | R-004-6 | all four | `remember_sem_block` read from config: value 0.5 blocks where the default does not, with the same fixture. |
| T-004-9 | unit | R-004-1 | all four | A title with no token left after stop words is not blocked by the title rule and is written. |
| T-004-10 | security | R-004-8 | all four | A write whose generated path already exists creates a new name; the existing file's checksum is unchanged. |

Failure and edge cases:
- T-004-11 (unit, R-004-2): three or more near candidates: exactly three `near:` lines, in score order.
- T-004-12 (unit, R-004-2): no candidates at all: no `near:` line and no `SIMILAR EXISTS`.
- T-004-13 (unit, R-004-1): `--decide` runs only on blocking candidates (a near-only result never calls the model).

Coverage (every requirement and the tests that prove it):
- R-004-1: T-004-1, T-004-3, T-004-5, T-004-9, T-004-13
- R-004-2: T-004-1, T-004-11, T-004-12
- R-004-3: T-004-2
- R-004-4: T-004-6
- R-004-5: T-004-4
- R-004-6: T-004-8
- R-004-7: T-004-7
- R-004-8: T-004-10

## 11. Performance budget
| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| `humona remember` p95, warm, daemon not running, 507 files | no regression above 5% against the baseline | timed script in `tools/bench.py` (new row), 20 runs | not measured yet; baseline to be taken before the change |
| Semantic check when the daemon is warm | < 50 ms extra p95 | 20 runs with the fake daemon | not measured yet |
| `humona hint` | no change (not on the path) | `tools/bench.py` hint row | 0.20-0.27 s warm, 2026-11-27 |

## 12. Security and privacy
- Threat: a blocked write leads the user to pass `--new` and create duplicates. Mitigation: the output
  names the candidate; the gate is narrower than before. Not a security threat, a quality one; covered
  by T-004-1 and T-004-2.
- Threat: a new note overwrites an existing note through a path collision. Mitigation: R-004-8; `new_note`
  keeps its check. Test: T-004-10.
- Threat: the semantic path starts a process or loads a model on a write. Mitigation: R-004-5, only when the
  daemon is already running. Test: T-004-4.
- Stored data: none new.

## 13. Rollout and migration
- Default on: the gate is replaced. A config key `remember_sem_block` changes only the semantic rule.
- Existing vaults: no change on first run.
- Rollback: reinstall 3.0.1; notes already written are kept; no hook change.
- Migration: none.

## 14. Audit checklist
- [ ] PASS  [ ] FAIL  Every requirement in section 6 has at least one passing test in section 10.
- [ ] PASS  [ ] FAIL  Every test in section 10 is named after a requirement it proves (no orphan tests).
- [ ] PASS  [ ] FAIL  Tests fail when the feature is removed (mutation check on the key paths named below).
- [ ] PASS  [ ] FAIL  No behaviour outside section 1 and section 6 was added (scope check against the diff).
- [ ] PASS  [ ] FAIL  docs/spec, CLI/JSON reference, MCP reference and skill text match the behaviour (`near:` lines in the CLI reference).
- [ ] PASS  [ ] FAIL  Section 11 budgets measured on all four platforms and met.
- [ ] PASS  [ ] FAIL  Section 12 security cases all have passing tests (T-004-4, T-004-10).
- [ ] PASS  [ ] FAIL  Migration tests still green (tests/migration/) and rollback verified. (Not applicable: no migration.)
- [ ] PASS  [ ] FAIL  Full suite green on all four platforms; no regression against the last release.
- [ ] PASS  [ ] FAIL  The existing tests for `--into`, `--replace`, `--supersedes`, `--new`, `--decide` pass unchanged (T-004-6).
- [ ] PASS  [ ] FAIL  No BM25 constant remains in the blocking condition of `cmd_remember` (grep the diff for `> 3.0`).
- [ ] PASS  [ ] FAIL  CHANGELOG entry written; ADR exists for the blocking rule in section 9.
- Key mutation paths for this PRD: the `2 * shared >= n` comparison; the daemon-running check before the cosine; the normalised-title duplicate check; the `near` slice to three.

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Near duplicates are written more often, so the vault grows with copies | med | med | `near:` lines show them at write time; the dream cycle (phase 2) merges later. |
| The title rule misses paraphrases | med | low | Semantic rule when the daemon is warm; `near:` shows the rest. |
| The cosine threshold is set wrong | med | med | Default from Q2 measurement; config key tunes it without a release. |
| PRD larger than phase 3.1 allows | low | low | One pure function, one output change. |

## 16. Open questions
- Q1: Should `near:` lines also appear in `--json` output if `remember` gets `--json` later? Options:
  keep text only (proposed), or add `--json` in a later PRD. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q2: Default `remember_sem_block`. Proposed 0.85, to be measured on pairs of real notes (duplicates and
  non-duplicates) before the release. Decided by: Mesut, from the measurement.
- Q3: Baseline count of `SIMILAR EXISTS` outputs. The current number is not recorded anywhere; the first
  step is to count it from the sensory trace or from the session logs before the change. Decided by: the
  audit, which records the number.
- Q4: Should `remember` gain `--json` now (design section 6 asks for JSON everywhere)? Options: this PRD
  (adds scope), a later PRD (proposed). Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.1 | In progress: `similar_gate` (title overlap 2 x shared >= n, equal normalised title, warm cosine >= `remember_sem_block`, default 0.85), `near:` lines after `ADDED →`; the semantic call never starts the daemon (`embed_remote(spawn=False)`). T-004-1 to T-004-13 green on macOS arm64; the flag outputs equal the snapshot taken before the change (`tests/golden/004/`). ADR 0061 proposed | Claude Opus 5.5 (build) |
| 2026-12-01 | 1.0 | Approved by Mesut. Questions in section 16 that wait for a measurement, spike or phase start stay open and are decided when that point comes | Mesut (approval) |
| 2026-11-30 | 0.2 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft from plan item 4 | Claude (drafted for Mesut) |
