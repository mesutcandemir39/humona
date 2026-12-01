---
id: "054"
title: "Hebbian links and usage-based decay"
status: approved
version: "4.0-beta"
phase: "P5"
owner: Mesut
created: 2026-11-27
updated: 2026-12-01
depends_on: ["000", "002", "003", "010", "011", "020", "022", "050", "055"]
adrs: ["0003", "0004"]
---

# PRD-054: Hebbian links and usage-based decay

## 1. Summary
Two notes that are recalled in the same session gain a weighted association, stored in SQLite and never in
the note files. Each note also gets a review state (stability and last review), and the decay of short-term
episodes follows an FSRS-style retrievability curve driven by real recall events instead of a fixed age.
Associations can be shown as suggested `[[links]]`, which are written only after approval. Archive still
never deletes. The change is in phase P5 (4.0-beta). The measurable result: on the eval set of PRD-055, the
usage-based ranking does not lower precision@k or recall@k against the 3.0.1 baseline, and the migration
archives the same episodes as 3.x on the migration day.

## 2. Problem
Observed on 2026-11-27 in the maintainer's vault (`memory/`, counted with `find` and `grep`):

- 480 notes carry a `recall_count` frontmatter key. 429 of them are 0 and 51 are 1 or more. The counter is
  written only by `bump()` (`engine/humona.py:531`), which runs only from an explicit `humona recall`
  (`cmd_recall`, `engine/humona.py:1616`). Auto-recall injection (`cmd_hint`, `engine/humona.py:2719`) never
  bumps, so the counter measures explicit lookups only, and nothing records when a recall happened.
- `decay_short()` (`engine/humona.py:1003-1020`) archives a short-term episode when its age since `created`
  exceeds `SHORT_TTL * (1 + recall_count)` (14 days times one plus the count). An episode recalled yesterday
  but created 20 days ago with one recall is still archived at day 28 regardless of when it was last used. The
  rule is age-based; it has no notion of how fast a memory is forgotten.
- No association between notes exists anywhere. The only links are the `[[wikilinks]]` written by people or
  the AI. Two notes that are always recalled together (the common case for one project) are never suggested
  as linked.
- The stale rule (`STALE_DAYS = 120`, `engine/humona.py:160`, used at lines 1757, 1780 and 2196) counts age
  from `created`, so a note that is used every week is flagged as unverified.

There is no measurement of decay quality. The eval baseline (PRD-055) is the first number.

## 3. Goals
- G1: Co-recalled notes gain a weight that reflects how often they were recalled together, with no change to
  the note files.
- G2: Decay of short-term episodes follows real review events (explicit recall or explicit use), not only age.
- G3: No automatic change to a note body. Suggested links are proposals until the user approves them.
- G4: Archive never deletes. The only deletion path stays `humona forget` (3.x rule).
- G5: The migration from 3.x reproduces the 3.x archive decisions on the migration day, and the change can be
  turned off without losing knowledge.

## 4. Non-goals
- Utility scores from outcomes (whether a note helped). Owned by PRD-050. This PRD owns usage and review state only.
- Correction capture. Owned by PRD-051.
- Changing the promotion rule (`PROMOTE_AT = 3`, `engine/humona.py:164`). It stays as in 3.x in this PRD (Q6).
- Sync of usage tables between machines. Owned by PRD-040; this PRD only defines the export file (R-054-14).
- Renaming notes. Owned by PRD-003; this PRD requires that renames carry association keys (section 9).
- Writing `[[links]]` without approval, including "safe" links (design section 17, answer 8 lists links as safe
  automatic; this PRD asks for approval for body edits, see Q1).

## 5. Users and real scenarios
Users: the maintainer; any user whose memory has repeated project context; the AI through MCP and the skills.

- Given two notes recalled in the same session on three different days, when `humona suggest-links` runs, then
  the pair is listed with weight at or above 0.5 and co-count 3, and neither note file changed.
- Given an approved suggestion, when `humona link A B --yes` runs, then a `[[B]]` link is written in note A's
  body as a new revision (PRD-070), and the association row stays.
- Given a short-term episode last recalled 10 days ago with stability 14 days, when decay runs, then it stays in
  `1-ShortTerm` (retrievability above 0.9) and the usage command shows its retrievability.
- Given a 3.x vault copy on the migration day with no events, when the first 4.0 consolidate runs, then the set of
  archived episodes equals the set 3.x would archive that day.

## 6. Requirements
- R-054-1 (MUST): When two or more notes receive a `recall` or `used` event in the same session within 30 minutes
  (window is a proposal, Q2), every unordered pair is recorded once per event group. Events of different sessions
  never form a pair.
- R-054-2 (MUST): Association weight `w` starts at 0 and on each co-recall becomes `w + eta * (1 - w)` with
  `eta = 0.1` (proposal, Q2). When read, `w` is multiplied by `exp(-dt / tau)` with `dt` in days since the last
  co-recall and `tau = 60` days (proposal).
- R-054-3 (MUST): No association is written into a note file. A suggestion is listed by `suggest-links` only when
  `w >= 0.5`, the co-count is at least 3, and neither note links to the other. Writing a link needs
  `humona link <a> <b> --yes`. Without `--yes` it exits 2 and changes nothing.
- R-054-4 (MUST): Each note has a review state in SQLite: stability `S` in days, `last_review`, `reps`, `lapses`.
  The migration sets `S = SHORT_TTL * (1 + recall_count)` (14 days times one plus the 3.x counter), `last_review`
  to `last_recalled` if present, else `created`.
- R-054-5 (MUST): Retrievability is `R(t) = (1 + (19/81) * t / S) ^ -0.5` with `t` in days since `last_review`
  (FSRS-4.5 curve, public reference). `R(S) = 0.9`. A `recall` or `used` event is a review: `S` is updated by the
  FSRS-4.5 stability rule with default parameters (proposal; the parameters are fitted only if eval shows a gain,
  Q3). An `injected` event is not a review.
- R-054-6 (MUST): Automatic archive applies to short-term episodes only. An episode moves to `Archive/` when
  `R < 0.9`, which is the same as `t > S`. A long-term note is never moved by decay: decay changes its ranking weight
  only (R-054-9).
- R-054-7 (MUST): Migration equivalence: on a copy of a 3.x vault with no usage events, the first 4.0 consolidate
  archives exactly the episodes that 3.x `decay_short()` archives on the same day, compared by path.
- R-054-8 (MUST): No code path in decay, consolidate or association updates removes a file. The only deletion
  is `humona forget` (3.x rule, `engine/humona.py:1946`). Proven by a source check and a runtime hash check.
- R-054-9 (MUST): The usage-based weight is computed in `shadow` mode in 4.0-beta: it is logged and reported but
  ranking uses the 3.x formula `1 + 0.15 * log1p(recall_count)` (`engine/humona.py:1459`). Mode `on` is enabled only
  after the eval gate of PRD-055 passes for it (Q4).
- R-054-10 (MUST): During 4.0-beta, `bump()` still writes `recall_count` and `last_recalled` into the note
  frontmatter, so 3.x readers keep working. These two keys are documented in PRD-010 as derived mirrors of the
  usage tables; they are never read back as the source of review state after migration.
- R-054-11 (SHOULD): On the synthetic co-recall fixture (PRD-055), at least 0.7 of the suggested pairs are labelled
  as related. The report gives the numerator and denominator.
- R-054-12 (MUST): `humona usage <note> [--json]` shows retrievability, stability, last review, reps, lapses and the
  association partners with weights. It is read-only.
- R-054-13 (MUST): The stale rule measures age from `last_review` instead of `created`. A note reviewed after its
  creation is not flagged as stale. Lint still fixes nothing automatically.
- R-054-14 (MUST): The association and review tables are not rebuildable from note files. `humona usage export`
  writes them to `state/usage-export.jsonl`, and `humona usage import` reads that file back. Deleting the tables
  leaves every note and link intact, and the next consolidate rebuilds review state from frontmatter (migration
  rule of R-054-4), so the archive decisions are the 3.x ones again.
- R-054-15 (MAY): `eta`, `tau`, the window and the suggestion thresholds are set in `state/config.json` under the
  key `usage`. An invalid value exits 2 and names the key.
- R-054-16 (MUST): `humona hint` does not write usage events and does not read the association table on the hook
  path. Co-recall and review writes happen in `recall`, `used` and `consolidate`.

## 7. Surfaces

### 7.1 CLI command and JSON output
```text
humona usage <note> [--json]                  # retrievability, stability, last review, partners
humona usage export | import                  # state/usage-export.jsonl (backup, not synced)
humona suggest-links [--json] [-n N]          # suggested pairs; read-only
humona link <a> <b> --yes                     # writes [[b]] into a's body as a new revision (PRD-070)
humona used <note>                            # records a used event (review credit)
humona recall <note>                          # existing command: now also records a recall event
```
Exit codes: 0 success; 2 refused (missing `--yes`, unknown note, invalid config value); 3 lock held.

```json
{ "schema": 1, "command": "usage", "note": "[[alpha-retry-policy]]",
  "retrievability": 0.86, "stability_days": 14.0, "last_review": "2026-11-20",
  "reps": 3, "lapses": 0,
  "partners": [ { "note": "[[alpha-timeouts]]", "weight": 0.41, "co_count": 2 } ] }
```

### 7.2 MCP tool
- name: `usage_show`; read-only: yes; input: `{ "note": string }`; output: the object above.
- name: `suggest_links`; read-only: yes; input: `{ "limit": int }`; output: `{ "pairs": [{ "a", "b", "weight", "co_count" }] }`.
- name: `mark_used`; read-only: no; input: `{ "note": string }`; output: `{ "recorded": true }`.
- name: `link_notes`; read-only: no; input: `{ "a": string, "b": string, "confirm": "yes" }`; output: `{ "revision": string }`.
  Offered only when the permission mode allows note edits (PRD-071). The chat yes is the authorization; `confirm` only guards against accidents.
- Reference entry: `docs/spec/mcp.md` (PRD-023).

### 7.3 Skill and slash command
- skill: `recall` (calls `mark_used` when the AI cites a note in an answer) and `humona-brain` (end-of-session
  suggestions shown in chat); slash command: `/links`.
- calls: `suggest_links`, `usage_show`, `link_notes` after the chat yes, `mark_used`.
- The skill never writes a `[[link]]` without the chat yes and never edits note bodies directly.

## 8. Data and spec changes
- Vault schema (`memory/.humona-schema.json`): none.
- Memory Spec v1 (PRD-010): clarification only. `recall_count` and `last_recalled` are documented as derived mirrors
  (R-054-10). No new frontmatter key is added. Q5 asks whether a later spec version should drop them.
- State store (PRD-022, SQLite, ADR 0003):
  - `assoc(a, b, weight, co_count, last_co, PRIMARY KEY(a, b))` with `a < b`, keys are vault-relative stems.
  - `review_state(note PRIMARY KEY, stability, last_review, reps, lapses)`.
  - `usage_event(id, ts, session8, note, kind in {recall, used, injected}, weight)`. Kept 180 days (proposal), then
    folded into `review_state` and deleted from the event table. The event table never stores prompt text (PRD-002 R-002-3).
- Renames: PRD-003 `humona mv` rewrites the keys of `assoc`, `review_state` and `usage_event` in the same transaction.
- Export file: `state/usage-export.jsonl` (machine-local, not in the vault, not synced).
- Migration: 3.x vault has no usage rows. The first 4.0 run creates rows from frontmatter (R-054-4). Tests in
  `tests/migration/`.

## 9. Design notes
Model:

```text
recall / used event -> usage_event row
  -> review_state: S' = FSRS-4.5 update, last_review = today
  -> assoc: for every other note with an event in the same session within 30 min, w += eta * (1 - w)
consolidate -> R(t) for each short-term episode -> archive if R < 0.9 (move, never delete)
hint -> reads nothing from these tables (R-054-16)
```

- Why retrievability and not age: the 3.x rule gives the same archive day to a note used daily and to one never
  used. With `S` updated by real reviews, a used note keeps a high `R`. With the migration threshold of 0.9
  (`R(S) = 0.9`), an unreviewed episode is archived exactly when its age passes `S = 14 * (1 + recall_count)`,
  which is the 3.x rule. That is why R-054-7 holds.
- Why not "forget the weights on archive": archived notes keep their association rows; `suggest-links` ignores archived
  notes.
- Interaction with 3.x behaviour (migration table):

| Behaviour today | Location | 4.0-beta behaviour | Requirement |
|---|---|---|---|
| `bump()` on explicit recall | `engine/humona.py:531`, `:1616` | still writes the mirror keys; also writes a usage event | R-054-10 |
| Hint injection does not bump | `engine/humona.py:2719` | unchanged; writes an `injected` event only in the state store | R-054-16 |
| Archive by age `14 * (1 + r)` | `engine/humona.py:1003-1020` | archive by `R < 0.9`, same result on migration day | R-054-6, R-054-7 |
| Ranking boost `1 + 0.15 log1p(r)` | `engine/humona.py:1459` | shadow in 4.0-beta, usage-based only when eval passes | R-054-9 |
| Stale flag from `created`, 120 days | `engine/humona.py:160`, `:1757`, `:1780`, `:2196` | measured from `last_review` | R-054-13 |
| Archive never deletes | `engine/humona.py:1946` (forget only) | unchanged | R-054-8 |
| Promotion at 3 recalls | `engine/humona.py:164`, `:1008` | unchanged in this PRD (Q6) | section 4 |

- Alternatives rejected:
  - Weights in note frontmatter: rejected; it would rewrite notes on every co-recall and break the files-as-truth rule
    of ADR 0004. SQLite holds derived state, as ADR 0003 already states.
  - Fixed age with a longer TTL: rejected; it does not react to use and was the 3.x problem.
  - Automatic `[[link]]` writes: rejected for this PRD (approval rule, Q1).
- Needed ADRs (to be written, not yet in `docs/adr/`): ADR 0047 (usage and review state live in SQLite and are not
  rebuildable from files; deleting them resets learning, not knowledge). Shared with PRD-053.
- Code locations: `engine/humona.py:531` (bump), `:1003-1020` (decay_short), `:1459` (ranking), `:1616` (cmd_recall),
  `:1757`, `:1780`, `:2196` (stale), `:2719` (cmd_hint).

## 10. Tests
| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-054-1 | unit | R-054-1 | all four | Two recalls in one session within 30 minutes form one pair; the same two in two sessions form none; note body unchanged. |
| T-054-2 | unit | R-054-2 | all four | Weight after 1, 2 and 3 co-recalls equals the hand-computed values; after 60 days without co-recall it equals `w * exp(-1)` within 1e-9. |
| T-054-3 | integration | R-054-3 | all four | Pair at weight 0.6 and co-count 3 is listed by `suggest-links`; no note file hash changes; `link` without `--yes` exits 2; with `--yes` the body gains one `[[link]]`. |
| T-054-4 | unit | R-054-4 | all four | Migration on a fixture: note with `recall_count: 2` gets `S = 42`; `last_review` equals `last_recalled` when present, else `created`. |
| T-054-5 | unit | R-054-5 | all four | `R(S) = 0.9` within 1e-9; a `recall` event raises `S`; an `injected` event leaves `S` and `last_review` unchanged. |
| T-054-6 | golden | R-054-5 | all four | A fixed event list produces the stability sequence in `tests/golden/usage/stability.json` byte for byte. |
| T-054-7 | migration | R-054-7 | all four | On a copy of a frozen 3.0.1 vault and a simulated day D, the 4.0 archived set equals the 3.x `decay_short()` set by path. Repeated on a copy of the maintainer's vault in the private eval directory (aggregate result only). |
| T-054-8 | security | R-054-8 | all four | Source check: no `unlink`, `remove` or `rmtree` in the decay, consolidate and association modules outside the `forget` path; runtime: 500 notes through consolidate, every file hash still present. |
| T-054-9 | eval | R-054-9 | all four | With `usage` mode `on` and `shadow`, PRD-055 reports precision@k and recall@k on the synthetic and real sets; `on` is not enabled unless both are not lower than the 3.0.1 baseline. |
| T-054-10 | migration | R-054-10 | all four | After 4.0 recalls a note, the 3.x engine reads and rewrites the note and keeps `recall_count` and `last_recalled`. |
| T-054-11 | eval | R-054-11 | all four | Synthetic co-recall fixture: at least 0.7 of suggested pairs are labelled related; report shows numerator and denominator. |
| T-054-12 | unit | R-054-12 | all four | `usage <note> --json` output equals `tests/golden/usage/note.json`. |
| T-054-13 | integration | R-054-13 | all four | A note created 200 days ago and recalled 10 days ago is not flagged stale; `lint` writes no file. |
| T-054-14 | migration | R-054-14 | all four | Delete the state tables, run consolidate on the copy: all note hashes equal; the archived set equals T-054-7's set; `usage export` then `import` restores identical rows. |
| T-054-15 | unit | R-054-15 | all four | Default values are applied when the `usage` key is absent; `eta = 2` exits 2 and names the key. |
| T-054-16 | perf | R-054-16 | all four | `humona hint` p95 with 20,000 notes is under 30 ms (PRD-001 method); a `recall` write costs under 5 ms p95. |
| T-054-17 | security | R-054-3 | all four | Threat case: a note recalled 50 times by hostile repetition produces no file change and no link without `--yes`. |
| T-054-18 | unit | R-054-6 | all four | Short-term episode with `t > S` moves to `Archive/`; a long-term note with `t` much larger than `S` stays where it is. |

Failure and edge cases:
- T-054-19 (unit): a rename via `mv` moves the association and review rows to the new stem in one transaction; an interrupted rename rolls back.
- T-054-20 (unit): a note in `Archive/` stays in `assoc` but is excluded from `suggest-links`.

Coverage (R to T):
- R-054-1: T-054-1
- R-054-2: T-054-2
- R-054-3: T-054-3, T-054-17
- R-054-4: T-054-4
- R-054-5: T-054-5, T-054-6
- R-054-6: T-054-18
- R-054-7: T-054-7
- R-054-8: T-054-8
- R-054-9: T-054-9
- R-054-10: T-054-10
- R-054-11: T-054-11
- R-054-12: T-054-12
- R-054-13: T-054-13
- R-054-14: T-054-14
- R-054-15: T-054-15
- R-054-16: T-054-16

## 11. Performance budget
| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| `humona hint` p95, 20,000 notes | < 30 ms (PRD-001 target) | 200 warm runs, p95, `tests/perf/hint.py` | not measured |
| `recall` write (event + review + pairs) | < 5 ms p95 (proposal) | 500 runs, p95 | not measured |
| `consolidate` decay, 20,000 notes | < 5 s (proposal) | 5 runs, median | not measured |
| `usage <note>` | < 50 ms (proposal) | 200 runs, p95 | not measured |

## 12. Security and privacy
- Threat: co-recall pairs reveal which topics a person works on together. Mitigation: the tables are machine-local,
  excluded from the vault and from sync, and the export file is in the state directory. Test: T-054-14 and PRD-040 sync tests.
- Threat: prompt text leaks into events. Mitigation: `usage_event` has no prompt column (PRD-002 R-002-3). Test: schema test in T-054-14.
- Threat: a hostile note or a looping script inflates weights to force suggestions. Mitigation: suggestions are not written
  without approval (R-054-3); the review credit needs an explicit `recall` or `used`, not an injection. Test: T-054-17.
- Threat: decay archives something the user needs. Mitigation: archive moves, never deletes (R-054-8); the archive stays
  searchable with `search --all`. Test: T-054-8.
- Retention: event rows 180 days (proposal), then folded into review state. Association rows until the notes are forgotten.

## 13. Rollout and migration
- Default: tables created at first 4.0 run; `usage` mode `shadow`; ranking unchanged until PRD-055 passes.
- Config key `usage` in `state/config.json` (R-054-15).
- Migration: frontmatter values seed review state (R-054-4); the first consolidate archives the 3.x set (T-054-7).
- Rollback: set `usage.mode` to `off` (no decay change, archive falls back to the 3.x age rule with the same archived set on
  that day). Tables can be dropped without losing knowledge (R-054-14). Mirror keys keep 3.x readers working (R-054-10).
  `settings.json` is not changed by this PRD.

## 14. Audit checklist
- [ ] PASS  [ ] FAIL  Every requirement in section 6 has at least one passing test in section 10.
- [ ] PASS  [ ] FAIL  Every test in section 10 is named after a requirement it proves (no orphan tests).
- [ ] PASS  [ ] FAIL  Tests fail when the feature is removed (mutation check on the key paths named below).
- [ ] PASS  [ ] FAIL  No behaviour outside section 1 and section 6 was added (scope check against the diff).
- [ ] PASS  [ ] FAIL  docs/spec, CLI/JSON reference, MCP reference and skill text match the behaviour.
- [ ] PASS  [ ] FAIL  Section 11 budgets measured on all four platforms and met.
- [ ] PASS  [ ] FAIL  Section 12 security cases all have passing tests.
- [ ] PASS  [ ] FAIL  Migration tests still green (tests/migration/) and rollback verified.
- [ ] PASS  [ ] FAIL  Full suite green on all four platforms; no regression against the last release.
- [ ] PASS  [ ] FAIL  CHANGELOG entry written; ADR exists for every decision in section 9.
- Key mutation paths for this PRD: the archive threshold `R < 0.9` (change to 0.5 must fail T-054-7); the 30-minute
  window and the same-session rule (remove the session check must fail T-054-1); the `--yes` gate in `link` (must fail
  T-054-3); the `bump()` mirror write (remove it must fail T-054-10); the ranking mode switch (`on` forced must fail T-054-9).

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| The FSRS constants are wrong for short notes and archive too early | med | med | Shadow mode first; migration threshold keeps 3.x behaviour; eval gate (R-054-9) |
| Users never call `recall` or `used`, so review state never grows | high | med | Hint injection stays neutral; `recall-stats` shows the event count; the skill calls `mark_used` |
| Two tables drift from the note files after a rename | med | med | Rename in one transaction (T-054-19); rebuild from frontmatter (R-054-14) |
| The PRD is larger than phase P5 allows | med | med | Ranking switch (R-054-9) and suggestions (R-054-3) can ship after the archive rule |

## 16. Open questions
- Q1: Are suggested links written automatically or only after approval? Design section 17 answer 8 lists links as safe automatic; this PRD asks for approval because the body of a user's note changes. Options: approval (this PRD's proposal); automatic for links between notes of one project. Decided by: Mesut. **Decided 2026-11-30 (Mesut): approval. Link weights in SQLite update automatically; writing a [[link]] into a note body needs approval.**
- Q2: Window (30 minutes), eta (0.1) and tau (60 days). Options: as proposed; fix after the first eval run. Decided by: Mesut, after the first run.
- Q3: Whether the FSRS-4.5 default parameters are fitted on the vault. Options: defaults only (this PRD's proposal); fit after 500 review events. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q4: Gate for switching ranking from `shadow` to `on`. Options: all four PRD-055 checks (this PRD's proposal, the same as PRD-055 Q1); precision only. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q5: Whether `recall_count` and `last_recalled` stay in frontmatter in a later spec version. Options: keep as mirrors (this PRD's proposal); drop in Memory Spec v2. Decided by: Mesut, with PRD-010. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q6: Whether promotion (`PROMOTE_AT = 3`) moves to usage sessions instead of recall calls. Options: unchanged (this PRD's proposal); distinct sessions. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.0 | Approved by Mesut. Questions in section 16 that wait for a measurement, spike or phase start stay open and are decided when that point comes | Mesut (approval) |
| 2026-11-30 | 0.3 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.2 | Opus review: proposed ADR numbers renumbered to the global registry (docs/adr/README.md) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft by Claude (Haiku), review pending | Claude (Haiku) |
