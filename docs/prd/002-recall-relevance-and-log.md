---
id: "002"
title: "Recall relevance and recall log"
status: in-progress
version: "3.1"
phase: "3.1"
owner: Mesut
created: 2026-11-27
updated: 2026-12-01
depends_on: ["001"]
adrs: ["0059"]
---

# PRD-002: Recall relevance and recall log

## 1. Summary
Auto-recall (`humona hint`) injects note pointers whose only shared word with the prompt is a single
rare token, often a stem that matches a word in another language by accident, and it does not penalise
notes from other projects. This PRD requires a rare token to appear in the note's file name or title,
requires one more shared word for notes of other projects, and appends one line per injection to a
machine-local `state/recall-log.jsonl`. A new `humona recall-stats` reports how many injections were
later opened with `humona recall`, which gives the data needed to tune the thresholds. Success is
measured by zero pointers for the four observed unrelated prompts and by `recall-stats` reporting
injected and opened counts on the real vault, with hint latency within the section 11 budget.

## 2. Problem
Source: `memory/projects/humona/plan-2026-11-27-real-use-fixes.md`, item 2, observed on 2026-11-27.
Note titles are paraphrased here; the real notes and prompts stay in the private vault.

- Four unrelated prompts received pointers to notes on other topics. The pointers were: a note about
  copying a warm-up JAR for one project, a note about Gmail rejections and Notion, a note about a
  framework upgrade, and a note about never rewriting a note header.
- Cause in `cmd_hint()`: a note qualifies when `shared & rare` is non-empty. `shared` is computed over
  the note's stem, title and body snippet together. `rare` is a token of length 5 or more that occurs
  in at most a fifth of the notes. A single body-only word that happens to be rare in an English vault
  is enough. Turkish prompts contain common words (folder, file, move, change) whose stems are rare in
  an English vault, so they match by chance.
- Cause in `cmd_hint()`: a note from project A, injected into a session in project B, gets no penalty.
- There is no record of which injections were useful. Thresholds are changed by guesswork because
  nothing counts injections against later use.

Evidence still needed: the hit rate of the current gate on the real vault over 30 days. That is the
first output of `recall-stats` after this PRD and is listed in Q2.

## 3. Goals
- G1: A pointer needs a shared word that is specific to the note's identity (title or file name), or
  several shared words.
- G2: A note from another project needs more evidence than a note from the current project.
- G3: Every injection can be counted, and whether it was later opened can be counted.
- G4: The recall log never stores prompt text and never leaves the machine.
- G5: Hint latency does not change beyond the section 11 budget.

## 4. Non-goals
- Project guessing. That is PRD-001; this PRD only reads `project_of(cwd)`.
- Utility learning that re-ranks notes from the log (plan phase 2, item 6). The log is its input and
  is specified here; the learning is not.
- A keyed hash of the prompt. Rejected; see section 9.
- Semantic (cosine) auto-recall changes. Unchanged.

## 5. Users and real scenarios
- Given a prompt in Turkish about moving folders and the vault has a note about a folder layout whose
  title does not contain the prompt's words, when `humona hint` runs, then the note is not injected
  because its only shared word is a body-only rare token.
- Given a prompt about an Astro component in project A and a note from project B that shares two body
  words, when `humona hint` runs, then the note is not injected (needs three shared words).
- Given three sessions of injections and one later `humona recall` of an injected note, when the user
  runs `humona recall-stats --days 30`, then the output reports 3 injected, 1 opened, and the rate.

## 6. Requirements
- R-002-1 (MUST): A note whose only qualifying evidence is a single rare shared token qualifies only if
  that token occurs in the note's file stem or title tokens, not only in its body snippet.
- R-002-2 (MUST): A note whose project is not empty, not `general`, and not the cwd project of the
  current hook needs `HINT_COVER + 1` shared words. Global notes keep the current rule.
- R-002-3 (MUST): Each injection appends one JSON line to `state/recall-log.jsonl` with: `ts` (ISO 8601),
  `kind` (`injected`), `sid` (first 8 characters of the session id, or `manual`), `cwd_project`,
  `note` (vault-relative path), `score` (2 decimals), `shared` (count), `prompt_len` (characters). The
  line contains no prompt text, no snippet, and no hash of the prompt.
- R-002-4 (MUST): The log lives under the machine-local state directory, never in the vault. When the
  file exceeds 1 MB, on the next append it is rewritten to its last 2,000 lines.
- R-002-5 (MUST): `humona recall <path>` appends `{"kind": "opened", ...}` for the note when an
  `injected` line for the same `note` exists with `ts` within the 24 hours before the call. The `sid`
  is `manual`, because the CLI call has no session id.
- R-002-6 (MUST): `humona recall-stats [--days N] [--json]` (default `N` = 30) prints injected count,
  opened count, the rate (opened / injected), and the same per `cwd_project`. The `--json` shape is
  `{"schema": 1, "days": N, "injected": n, "opened": n, "rate": r, "by_project": {...}}`.
- R-002-7 (MUST): Hint p95 latency with this PRD is no more than 5% above the baseline in section 11.
- R-002-8 (MUST): A failure to write the log (read-only state directory, full disk) does not change the
  hook output and does not change the exit code. The failure is printed to stderr only when run by hand.
- R-002-9 (MUST): The `humona-recall` block element names and attributes are unchanged; the contract
  of the hook output is not changed.

## 7. Surfaces

### 7.1 CLI command and JSON output
```text
humona hint                                  # hook; output contract unchanged
humona recall <note> [--json]                # unchanged, plus the opened event
humona recall-stats [--days N] [--json]      # new; exit 0; 1 on an unreadable log
```
Human output of `recall-stats`:
```text
recall-stats (last 30 days): injected 12 · opened 3 · rate 25%
  project X   injected 7 · opened 2
  general     injected 5 · opened 1
```
JSON: as in R-002-6. Adding the command is MINOR; the `recall` JSON shape is unchanged.

### 7.2 MCP tool
Not applicable in 3.1 (no MCP surface; PRD-023). Candidate for the tool reference when PRD-023 lands:
`recall_stats`, read-only.

### 7.3 Skill and slash command
Not applicable: no skill or slash command changes in 3.1. The `mem-search` skill text is not changed by
this PRD; the audit checks that it does not describe the injection rule.

## 8. Data and spec changes
- Vault schema: none. `SCHEMA` stays 1. No note is written by this PRD.
- New machine-local file: `state/recall-log.jsonl` (bounded, see R-002-4). Not synced; the state
  directory is excluded from the vault sync by design.
- Spec: the recall log format is documented in `docs/spec/` when that folder is written (PRD-021);
  until then this section is the record.
- Migration: none. The log starts empty.

## 9. Design notes
The gate change is a predicate on the candidate note, placed where the current `shared & rare` test is.
`st` (search stats) and the note stem and title are already in hand, so no extra search pass is added.

```text
keep(h):   shared = sig ∩ toks(stem + title + snippet)
           title  = sig ∩ toks(stem + title)
           need   = HINT_COVER + (1 if proj not in ("", "general", here) else 0)     R-002-2
           ok     = score >= floor and (len(shared) >= need or (title & rare))   (R-002-1; title & rare is one token)
```

Record of the decisions and their reasons:
- No hash of the prompt. The brief allowed "a hash and a length". A keyed hash needs `hashlib` or `hmac`,
  which the hint path does not import today, and PRD-001 and this PRD must not add imports to that path.
  An unkeyed hash of a short prompt can be reversed by guessing. The design therefore stores the length
  only. The join between an injection and the prompt text, if ever needed, is done offline from the
  sensory trace, which already stores redacted prompt lines on the same machine.
- Rule R-002-2 uses the cwd project only. The brief asked for "the cwd project and the routed project".
  The routed project needs a second search pass on the hint path; the cost is not worth it for this
  rule. Q1 asks whether to add it later.
- The log is appended only when an injection is emitted, not on every prompt.
- Opened = `recall` of the same path within 24 hours. The CLI has no session id, so the window is the
  only link; the rate is therefore an estimate and is labelled as such.

Locations touched: `cmd_hint`, `search_docs` callers (no change to `search_docs`), `cmd_recall` (writes
the opened event), a new `cmd_recall_stats`, and a helper that appends to the log (`engine/humona.py`).

Rejected: a keyed hash (imports), storing the prompt (privacy), a separate daemon that tails the
transcript (too much for stdlib-only 3.1).

Decision that needs an ADR before the PRD is done: the log format and its privacy rule (section 9 is
the record for now).

## 10. Tests
Tests live in `tests/test_humona.py`, named `test_T002_<n>_...` with a `# T-002-<n>` comment, all in a
throwaway vault and state directory. Fixture notes and prompts are synthetic; they reproduce the shape
of the four observed cases (a title that does not match, a rare body-only word, a Turkish common word).

| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-002-1 | unit | R-002-1 | all four | A note sharing one rare token that is in its body only is not injected; the same token in its title is injected. |
| T-002-2 | unit | R-002-2 | all four | A note from another project with two shared words is not injected; with three it is. A global note with two words is injected. |
| T-002-3 | unit | R-002-3 | all four | After an injection, the last line of `recall-log.jsonl` has exactly the fields of R-002-3 with the right types. |
| T-002-4 | security | R-002-3 | all four | A prompt containing a distinctive marker string: the marker appears in no file under the state directory and none under the vault after the hint runs. |
| T-002-5 | integration | R-002-5 | all four | Inject a note, then `humona recall <path>`: the log gains an `opened` line; `recall-stats` reports opened 1. |
| T-002-6 | golden | R-002-6 | all four | `recall-stats --json` for a fixture log equals the snapshot; human output equals the snapshot. |
| T-002-7 | golden | R-002-1, R-002-2 | all four | The four synthetic unrelated prompts of the fixture produce zero pointers for the four fixture notes. |
| T-002-8 | perf | R-002-7 | all four | `tools/bench.py` hint row, 50 warm runs on 507 files: p95 within 5% of the baseline recorded before the change. |
| T-002-9 | unit | R-002-8 | all four | The state directory is read-only: the hook still prints the same block and exits 0. |
| T-002-10 | conformance | R-002-9 | all four | The `humona-recall` element names and attributes in the output equal the 3.0.1 snapshot for a fixture. |
| T-002-11 | unit | R-002-4 | all four | A log above 1 MB is rewritten to its last 2,000 lines on the next append; a smaller log is only appended to. |
| T-002-12 | security | R-002-4 | all four | The log path resolves under the state directory and is not inside the vault; no file named `recall-log*` exists under the vault after a run. |

Failure and edge cases:
- T-002-13 (unit, R-002-5): `recall` of a note with no injection in the last 24 hours writes no opened line.
- T-002-14 (unit, R-002-5): an injection 25 hours before the recall does not count as opened.
- T-002-15 (unit, R-002-6): `recall-stats` with an empty log prints zeros and exits 0; with a corrupt line it skips that line and reports the count skipped.

Coverage (every requirement and the tests that prove it):
- R-002-1: T-002-1, T-002-7
- R-002-2: T-002-2, T-002-7
- R-002-3: T-002-3, T-002-4
- R-002-4: T-002-11, T-002-12
- R-002-5: T-002-5, T-002-13, T-002-14
- R-002-6: T-002-6, T-002-15
- R-002-7: T-002-8
- R-002-8: T-002-9
- R-002-9: T-002-10

## 11. Performance budget
| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| `humona hint` p95, warm, 507 files | no more than 5% above baseline | `tools/bench.py` hint row, 50 runs | 0.20-0.27 s warm, 0.56 s cold, measured 2026-11-27 (design section 2); baseline re-measured in the audit before the change |
| Log append per injection | < 1 ms p95 | timed in T-002-8 harness | not measured yet |
| `recall-stats` on a 1 MB log | < 300 ms | 10 runs | not measured yet |

## 12. Security and privacy
- Threat: the log records what the user asked about, through notes and projects. Mitigation: no prompt
  text, no hash, length only; state directory is machine-local. Test: T-002-4, T-002-12.
- Threat: a log in the synced vault would leak injection history to the sync remote. Mitigation: the
  path is under the state directory and the audit asserts it. Test: T-002-12.
- Threat: the `opened` event could be forged by the model to inflate the rate. Mitigation: the rate is
  a tuning aid, not a gate; no retrieval decision reads it in 3.1. Test: T-002-5 checks the event only
  comes from `recall`.
- Threat: note paths in the log are model-influenced. Mitigation: paths come from the vault index, not
  from the prompt, and pass through `inside()` before `recall` writes. Test: T-002-5 with a path outside
  the vault, expected to be refused (existing `recall-cannot-read-or-write-outside-the-vault` test
  remains green).
- Stored: `recall-log.jsonl` with the fields of R-002-3, for at most the size bound; never deleted by
  this PRD except by the bound.

## 13. Rollout and migration
- Default on for the rule change; the log is on by default because it contains no prompt text. A config
  key `recall_log: false` in `state/config.json` turns the log off (the rule change stays on). The key
  is added with the log and tested with the same fixture.
- Existing vaults: the log is created on the first injection. No vault file changes.
- Rollback: reinstall 3.0.1. The log file stays and is ignored by 3.0.1. No hook change, so
  `~/.claude/settings.json` is not touched.
- Migration: none.

## 14. Audit checklist
- [ ] PASS  [ ] FAIL  Every requirement in section 6 has at least one passing test in section 10.
- [ ] PASS  [ ] FAIL  Every test in section 10 is named after a requirement it proves (no orphan tests).
- [ ] PASS  [ ] FAIL  Tests fail when the feature is removed (mutation check on the key paths named below).
- [ ] PASS  [ ] FAIL  No behaviour outside section 1 and section 6 was added (scope check against the diff).
- [ ] PASS  [ ] FAIL  docs/spec, CLI/JSON reference, MCP reference and skill text match the behaviour (`recall-stats` added to the CLI reference).
- [ ] PASS  [ ] FAIL  Section 11 budgets measured on all four platforms and met: hint p95 within 5% of the baseline in the audit file.
- [ ] PASS  [ ] FAIL  Section 12 security cases all have passing tests (T-002-4, T-002-5, T-002-12).
- [ ] PASS  [ ] FAIL  Migration tests still green (tests/migration/) and rollback verified. (Not applicable: no migration; reinstall of 3.0.1 checked with `humona doctor`.)
- [ ] PASS  [ ] FAIL  Full suite green on all four platforms; no regression against the last release.
- [ ] PASS  [ ] FAIL  The log record has no key other than those in R-002-3 (grep the log writer for every key written).
- [ ] PASS  [ ] FAIL  The four unrelated prompts, as fixtures of T-002-7, give zero pointers for the four notes.
- [ ] PASS  [ ] FAIL  CHANGELOG entry written; ADR exists for the log format and the no-hash decision in section 9.
- Key mutation paths for this PRD: the `title` test in R-002-1; the `HINT_COVER + 1` branch in R-002-2; the append in `cmd_hint`; the 24-hour window in `cmd_recall`.

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Rule R-002-1 hides useful body-only matches | med | med | Two shared words still qualify; `recall-stats` shows the injected count change after 30 days (Q2). |
| Hint latency rises from the log write | low | med | One append per injection; no read on the normal path; section 11 budget. |
| Opened rate is misread as precision | med | low | Output labels it as an estimate; the window is documented. |
| Log grows without bound | low | low | 1 MB bound (R-002-4), tested. |
| PRD larger than phase 3.1 allows | med | med | The rule change and the log are small; `recall-stats` is a single function. |

## 16. Open questions
- Q1: Add the routed project to rule R-002-2 later? It needs a second search pass on the hint path.
  Options: (a) keep cwd only (proposed for 3.1), (b) add routed project after measuring the cost.
  Decided by: Mesut, after the budget measurement in the audit.
- Q2: What threshold change is justified by the data? The first 30 days of `recall-stats` on the real
  vault set the next change. Decided by: Mesut, from the recorded numbers.
- Q3: Keep the `opened` window at 24 hours? Options: 24 h (proposed), session-bound (needs the session
  id passed to `recall`, a CLI change). Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q4: Is a keyed hash ever wanted? It would need `hmac` and `hashlib` on the hint path, which breaks
  the import rule of 3.1. Options: keep no hash (proposed), or move the hash to the sensory writer,
  which runs in its own process. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.1 | In progress: title rule (R-002-1), other-project rule (R-002-2), `state/recall-log.jsonl` with bounded size, `opened` events from `recall`, `humona recall-stats`; a read-only state directory no longer breaks the hook (the session ledger write is guarded too). T-002-1 to T-002-15 green on macOS arm64; T-002-8 is opt-in (`HUMONA_PERF=1` with `tests/perf/hint-baseline.json`). Two 3.x tests now use two shared words, because a lone rare body word no longer qualifies by design. ADR 0059 proposed | Claude Opus 5.5 (build) |
| 2026-12-01 | 1.0 | Approved by Mesut. Questions in section 16 that wait for a measurement, spike or phase start stay open and are decided when that point comes | Mesut (approval) |
| 2026-11-30 | 0.2 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft from plan item 2; no-hash decision recorded | Claude (drafted for Mesut) |
