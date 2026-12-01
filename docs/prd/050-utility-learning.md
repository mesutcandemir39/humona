---
id: "050"
title: "Utility learning"
status: approved
version: "4.0-beta"
phase: "P5"
owner: "Mesut"
created: 2026-11-27
updated: 2026-12-01
depends_on: ["002", "003", "010", "011", "020", "022", "055"]
adrs: ["0003", "0004", "0012"]
---

# PRD-050: Utility learning

## 1. Summary
PRD-050 gives every note a utility value that is updated from observed outcomes: the note was opened
after an injection, the task it was injected for was verified done, it was injected and never used, or
the user corrected the assistant right after it was injected. Ranking multiplies the text score by a
bounded effective multiplier, so notes that helped rise, new notes keep room to be tried, and no note is
injected without text evidence. The method is non-parametric: no model is trained and no model is called.
It belongs to 4.0-beta (phase P5), builds on the PRD-002 recall log, and is switched on by default only if
the PRD-055 ablation shows that utility on beats utility off on the replay set. Success is measured by that
ablation (R-050-13) and by the replay golden test (T-050-6), both passing on four platforms.

## 2. Problem
No feedback loop exists in 3.x. Evidence observed on 2026-11-27:

- The 3.x hint path (`cmd_hint`, `engine/humona.py` around line 2722) ranks by BM25 only. Every injected note
  is treated the same whether it helped or not. Design section 2 names the result "learning gap = no feedback
  loop".
- Health baseline of 2026-11-27 (design section 2): 43 orphan long-term notes, 27% of long-term notes never
  recalled. Nothing in 3.x distinguishes a note that answered the last ten prompts from one that never did,
  so both compete on the same footing.
- The desktop-cleanup session of 2026-11-27 (plan items 1, 2 and 5) produced wrong project guesses and wrong
  recall pointers. The user corrected them by hand. None of the corrections and none of the unhelpful
  injections were recorded anywhere.
- No number exists yet for how often injected notes are opened. PRD-002 R-002-6 (`humona recall-stats`)
  produces that number once the recall log has run on the real vault for 30 days. Until then the value of
  utility is unmeasured (open question Q1).

## 3. Goals
- G1: Every note carries an outcome-derived utility, stored in the machine-local SQLite state and never in
  the vault (R-050-1, R-050-2, R-050-3).
- G2: Ranking uses utility as a bounded multiplier of the text score, with exploration room for new notes
  (R-050-5, R-050-6).
- G3: The value is explainable: `humona utility` shows the value, every count and the multiplier (R-050-9).
- G4: Utility is proven or switched off: the PRD-055 ablation decides the default (R-050-12, R-050-13).
- G5: The feature stores no prompt text, calls no model and opens no network connection (R-050-10,
  R-050-17).

## 4. Non-goals
- Training or fine-tuning any model, or runtime reinforcement learning on model weights (the MemRL paper's
  core; research only, design section 8). Owner: none; rejected.
- Scoring notes with a language model. Owner: none; utility is arithmetic over recorded events, and
  ADR 0012 keeps internal model work in the user's session.
- Detecting corrections. Owner: PRD-051. This PRD only consumes `corrected` and `retracted` events.
- Link weights (Hebbian links) and decay of links. Owner: PRD-054. This PRD decays utility only.
- Skill distillation from repeated episodes. Owner: PRD-053.
- Syncing utility between machines. Machine-local in 4.0-beta; the policy is open question Q3.
- Writing utility into note frontmatter. Rejected (ADR 0043, which answers PRD-010 Q1 with option a).
- Changing which notes are eligible for injection, how many are injected, or the project-guess gate. Owners:
  PRD-002 and PRD-001.
- Deleting or archiving low-utility notes. Decay and archiving never delete (design section 17, answer 8).

## 5. Users and real scenarios
Users: the maintainer; a Claude Code user whose hooks inject notes; a user of another harness that calls the
MCP recall tool; a script that parses `humona utility --json`.

- S1: Given note A is injected and opened in five different sessions, and note B has the same text score,
  is injected five times and is never opened, when a prompt matches both, then A ranks first, and
  `humona utility <A>` shows `n_opened` 5 and multiplier 1.5 (R-050-5, R-050-9).
- S2: Given a note with utility 1.5 and no text match for the prompt, when the hook runs, then that note is
  not injected (R-050-6).
- S3: Given a note added today with no history, when a related prompt arrives, then the note is not ranked
  below its text score, so it gets a chance to be opened (R-050-5, the exploration floor).
- S4: Given the user rejects a correction candidate that was wrongly detected (PRD-051), when the rejection
  is recorded, then the `corrected` penalty on the injected note is reversed by a `retracted` event
  (R-050-16).

## 6. Requirements
- R-050-1 (MUST): Utility is stored in the machine-local SQLite state (`state/humona.db`, table `utility`),
  derived from the append-only `outcome_events` table. No vault file changes and no frontmatter key is
  written by any utility event.
- R-050-2 (MUST): Replaying all outcome events from an empty table reproduces the stored utility, counts and
  last-event time exactly.
- R-050-3 (MUST): Each event id is the first 16 hex characters of SHA-256 over `kind|note|sid|injection_ts`.
  An event whose id is already stored is ignored, so folding the same journal twice changes nothing.
- R-050-4 (MUST): Deltas, each applied at most once per (session id, note) pair: `opened` +0.10; `verified`
  +0.05, only when no `opened` exists for the pair; `ignored` -0.01, only at session finalization and only when
  neither `opened` nor `verified` exists; `corrected` -0.10. `retracted` reverses the delta of the `corrected`
  event it names. Utility is clamped to [0.5, 1.5]. A new note starts at 1.0.
- R-050-5 (MUST): The effective multiplier is m = clamp(base + 0.3 / sqrt(1 + n), 0.5, 1.5), where n is the
  number of injections of the note and base is the decayed utility when n >= 5, or max(decayed utility, 1.0)
  when n < 5. The ranking score is the text score multiplied by m.
- R-050-6 (MUST): Utility never adds a candidate. A note with no text score, or one that fails the injection
  rules of PRD-002 R-002-1 and R-002-2, is not injected whatever its utility. With no outcome events recorded,
  the `humona-recall` and `humona-project-guess` output is identical to the PRD-002 golden snapshot.
- R-050-7 (MUST): Decayed utility = 1 + (u - 1) x 0.5^(d / 60), where d is the number of days since the note's
  last outcome event, computed when read from the stored values. A negative d is treated as 0. Reading never
  writes.
- R-050-8 (MUST): An `opened` event is recorded for `humona recall <path>` and for the MCP recall call only when
  an `injected` line for the same note exists within the 24 hours before the call (the PRD-002 R-002-5 rule).
  The event key is the timestamp of that injection line.
- R-050-9 (MUST): `humona utility <note> [--json]` prints the stored utility, the decayed value, n_injected,
  n_opened, n_verified, n_ignored, n_corrected, the last event timestamp and the multiplier m. It exits 1 for an
  unknown note and 2 for a usage error.
- R-050-10 (MUST): Outcome events and utility rows hold only the fields listed in section 8. They contain no
  prompt text, no snippet, no note body and no hash of a prompt. They live under the state directory, never
  under the vault.
- R-050-11 (MUST): `humona mv` (PRD-003) moves the utility rows and events to the new path. An archived note keeps
  its rows and is excluded from ranking. `humona forget` deletes the rows and events of the forgotten note only.
- R-050-12 (MUST): Ablation switch: the config key `utility` in `state/config.json`, or the environment variable
  `HUMONA_UTILITY=0`, sets m = 1.0 for every note. Events are recorded in both states, so the on and off runs
  use the same history.
- R-050-13 (MUST): On the utility-history eval set (section 9.5), `humona eval` with utility on has precision@k at
  least 0.02 higher than with utility off, and no metric of PRD-055 R-055-6 is worse. The default stays off until
  this passes. The PRD cannot be audited while the default is on without this result.
- R-050-14 (MUST): The hook path never writes SQLite. It appends one line to `state/outcomes.jsonl`. humonad or the
  next CLI call folds the journal into SQLite. The fold is idempotent (R-050-3). A partial last line in the journal
  is ignored and the rest is folded.
- R-050-15 (MUST): A session is finalized once: its `ignored` events are written at the SessionEnd hook or by humonad.
  A session with no end event and no activity for 12 hours is finalized at the next start. A second finalization
  writes nothing.
- R-050-16 (MUST): A `retracted` event reverses its `corrected` event for the same (session id, note) pair. The
  resulting utility equals the value without either event.
- R-050-17 (MUST): PRD-050 makes no model call and opens no network connection, on any path, including the fold, the
  ranking, the CLI and the MCP tools. This is the confirmation check of ADR 0012.
- R-050-18 (SHOULD): `humona utility --list [--limit N] [--json]` lists the notes with the highest and the lowest
  multiplier, default N = 10.

## 7. Surfaces
### 7.1 CLI command and JSON output
```text
humona utility <note> [--json]          # exit 0 ok; 1 unknown note; 2 usage
humona utility --list [--limit N] [--json]
```
```json
{ "schema": 1,
  "note": "3-LongTerm/Semantic/example-note.md",
  "utility": 1.12,
  "utility_decayed": 1.10,
  "counts": { "injected": 7, "opened": 3, "verified": 1, "ignored": 2, "corrected": 1 },
  "last_event": "2026-11-20T09:14:02Z",
  "multiplier": 1.22,
  "enabled": true }
```
`--list --json` returns `{ "schema": 1, "entries": [ { "note": "...", "utility": 1.5, "multiplier": 1.5 } ] }`.
Human wording may change. Adding a field is not a MAJOR change; renaming or removing one is.

### 7.2 MCP tool
- name: `humona_utility`; read-only: yes; input: `{ "note": string }`; output: the `--json` object above; error
  shape as PRD-023 defines it, with code `unknown_note`. Reference entry in `docs/spec/` (the MCP reference that
  PRD-023 owns).
- name: `humona_utility_list`; read-only: yes; input: `{ "limit": integer, default 10 }`; output: the `--list --json`
  object.
- The existing recall tool (PRD-023) records `opened` events under R-050-8. Its read-only annotation is therefore
  "no": it writes to the state journal and never to the vault.

### 7.3 Skill and slash command
- skill: `humona-recall` (PRD-024) gains one line: when the user asks why a note ranks where it does, run
  `humona utility <note>` and show the counts. The skill never edits utility values.
- slash command: none added by this PRD.

## 8. Data and spec changes
- Vault schema: none. `SCHEMA` stays 1. Memory Spec v1 (PRD-010) is unchanged, and no frontmatter key is added (ADR
  0043).
- New machine-local SQLite tables in `state/humona.db` (ADR 0003):
  - `outcome_events(id TEXT PRIMARY KEY, ts TEXT, kind TEXT, note TEXT, sid TEXT, injection_ts TEXT NULL, delta REAL)`;
    `kind` is one of `opened`, `verified`, `ignored`, `corrected`, `retracted`.
  - `utility(note TEXT PRIMARY KEY, u REAL, n_injected INT, n_opened INT, n_verified INT, n_ignored INT,
    n_corrected INT, last_ts TEXT, archived INT)`.
  - `sessions_finalized(sid TEXT PRIMARY KEY, finalized_ts TEXT)`.
- New journal `state/outcomes.jsonl`, one line per event with the fields `ts, kind, note, sid, injection_ts`. No other
  field is allowed (R-050-10).
- Read-only input: the recall log of PRD-002 (`state/recall-log.jsonl`, fields of its R-002-3).
- Migration: the tables are created on first run of 4.0-beta. A 3.x vault has no history, so every note starts at
  utility 1.0 with no counts. The vault files are not touched.

## 9. Design notes
### 9.1 Event flow
```text
UserPromptSubmit hook ── injected line ──> recall-log.jsonl (PRD-002)
recall <path> / MCP recall ── opened ──┐
task done --verify / episode ── verified ─┤                 hook: append only
PRD-051 candidate ─────────── corrected ──┼──> outcomes.jsonl ──fold (humonad or next CLI)──> humona.db
SessionEnd / stale session ── ignored ────┘                                                   utility, outcome_events
```

### 9.2 Update rules
| Event | Key (once per) | Delta | Condition |
|---|---|---|---|
| opened | (sid, note) | +0.10 | an injection of the note exists within 24 h (R-050-8) |
| verified | (sid, note) | +0.05 | task or episode marked verified in that session, and no opened for the pair |
| ignored | (sid, note) | -0.01 | session finalized, no opened, no verified |
| corrected | (sid, note) | -0.10 | a PRD-051 candidate's turn follows the injection in the same session |
| retracted | (sid, note) | reverses corrected | the PRD-051 candidate is rejected |

`u` stays within [0.5, 1.5]. A manual `humona recall` is recorded under sid `manual`, so its key is the injection
timestamp and it counts once per injection.

### 9.3 Ranking and worked examples
The text score (BM25 as in 3.x, PRD-002 gates first) is multiplied by m:

| Note state | base | m |
|---|---|---|
| n = 0, u = 1.0 (new) | max(1.0, 1.0) = 1.0 | 1.0 + 0.30 = 1.30 |
| n = 5, opened in 5 sessions, u = 1.5 | 1.5 | min(1.5 + 0.12, 1.5) = 1.50 |
| n = 5, ignored in 5 sessions, u = 0.95 | 0.95 | 0.95 + 0.12 = 1.07 |
| n = 20, u = 0.5 | 0.50 | 0.50 + 0.07 = 0.57 |

The explore term 0.3 / sqrt(1 + n) gives young notes a boost that fades with exposure. The floor max(u, 1.0)
for n < 5 stops early penalties from burying a new note before it has been tried. Ties are broken by the path,
so the output is deterministic (PRD-055 R-055-8).

### 9.4 Decay
Decay is a pure function of time since the last outcome. A note used a year ago drifts back toward 1.0 with a
60-day half-life. Nothing is written on read, so decay never causes a write (R-050-7).

### 9.5 Ablation proof set
`tests/eval/cases/utility-history-v1/` (synthetic, 60 or more prompts). Each case carries a `history` block: a
replayed sequence of injections and outcome events that runs before the case. The labels are the notes that a
correct answer needs. Running `humona eval` with utility on and off on this set gives the R-050-13 comparison.
Replaying history needs an extension of PRD-055 (open question Q2).

### 9.6 Alternatives rejected
- Utility in frontmatter (design section 4 lists it as a key): rejected. Vault writes on every recall break the
  "files are the truth" boundary for something that is derived, and they make every read a write (ADR 0043).
- Bayesian Beta posterior per note: rejected for 4.0-beta. It needs more parameters to explain and gives no better
  decision on this data size. Revisit with the real eval set.
- Full UCB over notes with a log term: rejected. The sqrt term keeps the explore effect and stays explainable with
  one formula.
- Language-model scoring of outcomes: rejected by ADR 0012 and by the privacy rule that prompt text does not leave
  the session.

### 9.7 Code locations
- 3.x reference: `engine/humona.py` `route_project` around line 2635 and `cmd_hint` around line 2722 (the ranking
  this PRD changes, through R-050-5).
- 4.0 planned: `core/src/utility.rs` (fold, multiplier, decay), `core/src/hint.rs` (ranking call), humonad fold task
  (PRD-022). Paths are planned and move with PRD-020.

### 9.8 Decisions and ADRs
- ADR 0043 (proposed, to be written on approval): utility is machine-local SQLite state derived from outcome events, not
  a note key; ranking is a bounded multiplier of the text score. It answers PRD-010 Q1 with option (a).

## 10. Tests
| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-050-1 | integration | R-050-1 | all four | Hash every vault file before and after an injection, an opened event and a fold: equal. No note has a `utility` key. The table exists in `state/humona.db`. |
| T-050-2 | unit | R-050-2 | all four | Seeded random sequence of 500 events folded in batches equals a replay from an empty table: every row equal. |
| T-050-3 | unit | R-050-3 | all four | Folding the same journal twice changes no row. A duplicate line with the same id is ignored. |
| T-050-4 | unit | R-050-4 | all four | One event of each kind gives the exact delta. A second `opened` in the same session adds 0. `ignored` is not written when `opened` exists. Values clamp at 0.5 and 1.5. |
| T-050-5 | unit | R-050-5 | all four | Multiplier fixtures for n in {0, 4, 5, 20} and u in {0.5, 0.95, 1.0, 1.5} equal the expected m, including the floor for n < 5. |
| T-050-6 | golden | R-050-5 | all four | Replay: note A opened in five sessions, note B with the same text score injected five times and never opened, same prompt. A ranks first. Equal-score notes with no history keep path order. |
| T-050-7 | golden | R-050-6 | all four | With no outcome events, the hint output for the PRD-002 fixtures equals the PRD-002 snapshot. A note with utility 1.5 and no text match is not injected. |
| T-050-8 | unit | R-050-7 | all four | Fixed clock: after 60 days the distance from 1.0 halves. A negative day count is treated as 0. A read leaves the state database byte-identical. |
| T-050-9 | integration | R-050-8 | all four | Inject then `humona recall <path>`: one `opened` event keyed by the injection timestamp. A recall with no injection in 24 h records nothing. The MCP recall call behaves the same. |
| T-050-10 | golden | R-050-9 | all four | `humona utility <note> --json` equals its snapshot. An unknown note exits 1. A usage error exits 2. Human output equals its snapshot. |
| T-050-11 | security | R-050-10 | all four | A marker string in a prompt appears in no file under the state directory and none under the vault after an injection and a fold. Every journal line has only the allowed fields. |
| T-050-12 | integration | R-050-11 | all four | `humona mv` moves the rows and events. An archived note keeps its row and is absent from ranking. `humona forget` removes only its rows. |
| T-050-13 | integration | R-050-12 | all four | With `HUMONA_UTILITY=0` the ranking equals the no-utility ranking, and the event count equals the count of the run with utility on. |
| T-050-14 | eval | R-050-13 | all four | `humona eval` with utility on and off on `utility-history-v1`: precision@k difference is at least 0.02, and `--compare` between the two exits 0 with each metric printed with its denominator. |
| T-050-15 | integration | R-050-14 | all four | The hook runs with `state/humona.db` made read-only: exit 0, one journal line appended, and the next CLI call folds it exactly once. |
| T-050-16 | unit | R-050-15 | all four | A session without an end event is finalized once at the next start. A second finalization adds no `ignored` event. |
| T-050-17 | unit | R-050-16 | all four | A `corrected` event followed by its `retracted` event leaves utility equal to the state without both. |
| T-050-18 | security | R-050-17 | all four | The full utility path runs with a stub model adapter and sockets patched to fail: zero model calls, zero socket opens. |
| T-050-19 | golden | R-050-18 | all four | `humona utility --list --limit 3 --json` equals its snapshot, with ties broken by path. |
| T-050-20 | perf | R-050-14 | all four | Hint p95 with utility on is at most 5% above the PRD-002 baseline on the 507-file fixture (section 11). |
| T-050-21 | migration | R-050-12 | all four | A 4.0-beta state database is created on a copy of a 3.x vault: vault hash unchanged. Setting `utility` to false restores the snapshot ranking exactly. |

Failure and edge cases:
- T-050-22 (unit): a journal with a truncated last line folds the complete lines and reports one ignored line.
- T-050-23 (unit): u at the bounds with decay applied never exceeds [0.5, 1.5].
- T-050-24 (unit): an event for a note that no longer exists is stored and reported as `unknown_note` by the CLI without
  changing other rows.

Coverage:
- R-050-1: T-050-1
- R-050-2: T-050-2
- R-050-3: T-050-3
- R-050-4: T-050-4
- R-050-5: T-050-5, T-050-6
- R-050-6: T-050-7
- R-050-7: T-050-8
- R-050-8: T-050-9
- R-050-9: T-050-10
- R-050-10: T-050-11
- R-050-11: T-050-12
- R-050-12: T-050-13, T-050-21
- R-050-13: T-050-14
- R-050-14: T-050-15, T-050-20
- R-050-15: T-050-16
- R-050-16: T-050-17
- R-050-17: T-050-18
- R-050-18: T-050-19

## 11. Performance budget
Budgets are proposals until measured on the four platforms (PRD-000 R-000-13).

| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| Hint p95 with utility on | at most 5% above PRD-002 baseline, and below 30 ms | `tools/bench.py` hint row, 50 warm runs, 507-file fixture | not measured (no 4.0 build yet) |
| Added cost of the hook path for outcome logging | below 1 ms (one append) | 200 warm runs, p95 | not measured |
| `humona utility <note>` | p95 below 50 ms warm | 50 warm runs | not measured |
| Fold of 100,000 journal lines | below 2 s | one run, median of 5 | not measured |
| Ablation eval run on utility-history-v1 | below 60 s | one run on the synthetic set | not measured |

## 12. Security and privacy
- Threat: prompt text or note bodies stored in the outcome journal or in SQLite. Mitigation: the field list of section 8
  is fixed and checked by a schema test; the journal is machine-local. Test: T-050-11.
- Threat: utility gamed by repeating prompts in one session. Mitigation: once per (session, note) for every delta,
  and the clamp to [0.5, 1.5]. Test: T-050-4, T-050-23.
- Threat: a recalled note tells the model what to score. Mitigation: utility is arithmetic over events; no model reads
  or writes it. Test: T-050-18.
- Threat: unintended write to the vault through the utility path. Mitigation: the vault is never a write target of
  this PRD (R-050-1). Test: T-050-1.
- Threat: network use by the feature. Mitigation: no network call on any path (R-050-17). Test: T-050-18.
- Stored: `outcome_events` and `utility` in `state/humona.db`, and `state/outcomes.jsonl`. Kept as long as the note exists;
  `humona forget` removes a note's rows (R-050-11). Nothing secret is stored.

## 13. Rollout and migration
- Default: events are recorded from the first 4.0-beta run, and ranking is off (`utility: false`) until R-050-13 passes.
  Recording first means the history exists when the switch is turned on.
- Switching on: a config change in `state/config.json`, which the user makes or approves in chat (it is a persistent
  setting). It is recorded in the CHANGELOG.
- Existing vaults: no migration of notes. Utility starts neutral at 1.0.
- Rollback: set `utility` to false. Ranking returns to the snapshot exactly (T-050-21). Tables are not dropped
  automatically; removing them needs the user's approval. No `settings.json` or hook entry changes in this PRD.

## 14. Audit checklist
- [ ] PASS  [ ] FAIL  Every requirement in section 6 has at least one passing test in section 10.
- [ ] PASS  [ ] FAIL  Every test in section 10 is named after a requirement it proves (no orphan tests).
- [ ] PASS  [ ] FAIL  Tests fail when the feature is removed (mutation check on the key paths named below).
- [ ] PASS  [ ] FAIL  No behaviour outside section 1 and section 6 was added (scope check against the diff).
- [ ] PASS  [ ] FAIL  docs/spec, CLI/JSON reference, MCP reference and skill text match the behaviour.
- [ ] PASS  [ ] FAIL  Section 11 budgets measured on all four platforms and met.
- [ ] PASS  [ ] FAIL  Section 12 security cases all have passing tests.
- [ ] PASS  [ ] FAIL  Migration tests still green (tests/migration/) and rollback verified (T-050-21).
- [ ] PASS  [ ] FAIL  Full suite green on all four platforms; no regression against the last release.
- [ ] PASS  [ ] FAIL  CHANGELOG entry written; ADR 0043 exists for every decision in section 9; the ablation result (R-050-13) is recorded in the phase audit.
- Key mutation paths for this PRD: (1) the floor `max(u, 1.0)` for n < 5 in the multiplier; (2) the once-per-pair guard on `opened`; (3) the hook path writing only the journal; (4) the default-off gate in config; (5) the `retracted` reversal.

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| The ablation shows no gain on the synthetic set, so the feature stays off | med | med | The feature stays recorded; the real history (Q1) decides later. The PRD is not audited with a default that the proof does not support. |
| Utility favours popular notes and buries new ones | med | med | Exploration floor and explore term (R-050-5); T-050-6 checks it. |
| Ignored penalty punishes notes for tasks that did not need them | med | low | Penalty is small (-0.01) and applies only when no use or verification exists. |
| Corrections misdetected (PRD-051) push good notes down | med | med | Retraction on rejection (R-050-16); the penalty is capped at one per pair. |
| PRD is larger than phase P5 allows | med | med | Ranking and fold are the core; `--list` (R-050-18) is SHOULD and can move. |

## 16. Open questions
- Q1: Is 30 days of PRD-002 recall-stats on the real vault enough to judge the ablation, or should the default wait for the real eval set (PRD-055 R-055-11, at least 30 real prompts)? Options: (a) judge on the synthetic history set alone; (b) wait for real data before the default changes. Decided by: Mesut.
- Q2: Extend PRD-055 with history replay for cases and a utility on/off configuration axis? Options: (a) yes, as a PRD-055 changelog entry (proposed here); (b) a separate command for the ablation. Decided by: Mesut, with the PRD-055 owner. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q3: Is utility machine-local or synced? Options: (a) machine-local (proposed); (b) included in PRD-040 backup snapshots only; (c) synced with the vault. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q4: The constants (explore C = 0.3, explore threshold n = 5, deltas, clamp bounds, half-life 60 days) are proposals. Decided by: Mesut after the first eval run. Changes go in ADR 0043 or a PRD changelog entry.

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.0 | Approved by Mesut. Questions in section 16 that wait for a measurement, spike or phase start stay open and are decided when that point comes | Mesut (approval) |
| 2026-11-30 | 0.3 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.2 | Opus review: proposed ADR numbers renumbered to the global registry (docs/adr/README.md) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft | Claude (Haiku), review pending |
