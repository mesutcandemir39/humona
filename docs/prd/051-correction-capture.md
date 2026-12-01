---
id: "051"
title: "Correction capture"
status: approved
version: "4.0-beta"
phase: "P5"
owner: "Mesut"
created: 2026-11-27
updated: 2026-12-01
depends_on: ["010", "020", "022", "024", "004", "050", "071"]
adrs: ["0004", "0012"]
---

# PRD-051: Correction capture

## 1. Summary
PRD-051 detects when the user corrects the assistant right after an action, using signals that do not depend on
one language: restatement of the previous request, emphasis, and an extensible per-language lexicon of
negation and "I said" phrases. Each detection creates a correction candidate, which is shown at session end.
A candidate never becomes a feedback note without the user's approval (`humona corrections accept`), and it
never changes a vault file on its own. Detection also sends a `corrected` outcome to PRD-050. Success is
measured on a labelled set in five languages (detection precision at least 0.80 and recall at least 0.70 per
language, proposal), and by the golden test that a neutral session yields no candidate.

## 2. Problem
Observed on 2026-11-27:

- The desktop-cleanup session (plan items 1, 2 and 5) contained several user corrections of the assistant's
  actions: a wrong project guess was rejected, an unrelated recall pointer was contradicted, and a note was written
  to the wrong project. The user corrected each one by hand. 3.x stores none of them (`cmd_remember` and the hooks
  have no correction path).
- The same session produced one feedback loop that the design calls missing: "no feedback loop" (design section 2).
- Feedback notes exist in the vault only when the user writes them by hand. Design section 8 asks for corrections to
  become feedback notes, and Soul proposals (PRD-060) depend on that stream (design section 17, answer 9).
- No count of corrections exists for the vault. The measurement that produces it is the candidate log of this PRD
  after the first 30 days of use (open question Q3).

## 3. Goals
- G1: A correction right after an action creates one candidate, with at most a 80-character quote (R-051-3, R-051-9).
- G2: Detection works in any language the user writes in; adding a language is a data file, not a code change
  (R-051-2, R-051-4).
- G3: Nothing reaches the vault without approval, and rejected candidates stop coming back (R-051-6, R-051-7).
- G4: Candidates feed PRD-050 utility, and a wrong candidate can be reversed (R-051-8).

## 4. Non-goals
- Classifying corrections with a language model during the hook. Owner: none; ADR 0012 and the hook budget rule it out.
  An optional session-model confirmation at session end is open question Q2.
- Writing the rule text. The user writes or approves it. Owner: the approval flow of PRD-024 (skill).
- Feedback-note format and search. Owner: PRD-010 (Memory Spec) and PRD-002 (search).
- Soul edits from feedback. Owner: PRD-060.
- Duplicate checking against notes beyond the dedupe rule of R-051-5. The similar-note warning is PRD-004.
- Detecting praise, agreement or neutral follow-ups as signals. Only corrections are captured in 4.0-beta.

## 5. Users and real scenarios
Users: the maintainer; a Claude Code user who corrects the assistant during work; a user of another harness whose prompt
hook calls the same detector; the session-end skill.

- S1: Given the assistant has just written a note to a project the user did not name, when the user answers "no, that
  project is wrong, it belongs to the other one", then one candidate is recorded, shown at session end, and the note is
  unchanged until the user accepts (R-051-1, R-051-6).
- S2: Given a neutral follow-up such as a new request with no restatement and no negation, when the hook runs, then no
  candidate is recorded (R-051-1, golden T-051-3).
- S3: Given the user has already rejected a candidate with the same rule, when the same correction appears again, then no
  new candidate is shown, and the rejected record is used to suppress it for 30 days (R-051-7).
- S4: Given a prompt wrapped in `<private>` tags contains a correction, when the hook runs, then no candidate and no quote
  are stored (R-051-9).

## 6. Requirements
- R-051-1 (MUST): The detector runs in the UserPromptSubmit hook. It creates a candidate only when all of these hold: the
  session has a prior assistant action since the last user prompt (a recorded Stop or PostToolUse event), and the score of
  section 9.2 is at least 3.
- R-051-2 (MUST): Detection does not depend on a language word list. Features F3 (restatement) and F4 (emphasis) of
  section 9.2 work with no lexicon. The lexicon (F1, F2, F5) is data in `corrections/lexicon/<lang>.json`; adding a language
  requires no code change.
- R-051-3 (MUST): A candidate stores at most 80 characters of the user's text, taken from the first matched cue, with
  secret-shaped strings masked (the masking rule of PRD-011 and PRD-071). The full prompt and all assistant text are never
  stored.
- R-051-4 (MUST): The lexicon files for `en`, `tr`, `de`, `bg` and `ro` ship with 4.0-beta. Each ships with its own labelled
  test cases. Per-language recall is reported, so a language with weak coverage is visible.
- R-051-5 (MUST): Dedupe: a new candidate whose rule-token set has Jaccard similarity of at least 0.5 with a pending
  candidate increments that candidate's `count` and creates no new one. Similarity with an existing feedback note (PRD-004
  search) is recorded as `known` with the note path, and no candidate is shown.
- R-051-6 (MUST): A candidate is written to the vault only by `humona corrections accept`, which requires `--rule` text.
  The CLI exits 2 without it. The rule text is supplied by the user, or approved by the user when drafted by the skill. The
  feedback note is a semantic note with `kind: feedback`.
- R-051-7 (MUST): A rejected candidate is kept for 30 days with its rule hash. A matching correction within those 30 days creates
  no new candidate. Rejection is reversible by `humona corrections restore ID` within the same 30 days.
- R-051-8 (MUST): Each candidate that is created writes one `corrected` event for the note injected in the previous turn of the
  same session (PRD-050, key (session, note)). Rejecting the candidate writes the `retracted` event. Accepting it writes nothing
  further.
- R-051-9 (MUST): Text inside `<private>` tags is excluded before any feature is computed. A prompt that is entirely private
  produces no candidate, and no quote is stored.
- R-051-10 (MUST): At most 5 candidates are created per session. Further detections in that session are counted in the
  session summary but not stored.
- R-051-11 (MUST): Candidates are listed at session end (SessionEnd or the `humona-brain` skill at session end) and on demand by
  `humona corrections list`. Listing never writes to the vault.
- R-051-12 (MUST): The hook adds no output to the prompt and no stderr output on success. Detection adds at most 2 ms per prompt
  (section 11), and a failure to write the candidate store does not change the hook exit code (exit 0).
- R-051-13 (SHOULD): The detector reports its per-language precision and recall on the labelled set with denominators, in
  `humona corrections eval`, so the lexicon can be tuned without guessing.
- R-051-14 (MUST): Candidate records live under the state directory and never under the vault. Rejected records older than
  30 days are deleted from the state store; the deletion is logged in the session summary.

## 7. Surfaces
### 7.1 CLI command and JSON output
```text
humona corrections [list] [--session|--all] [--json]          # exit 0; 2 usage
humona corrections accept ID --rule "TEXT" [--into PATH | --new] [-p PROJECT]   # exit 0; 1 not found; 2 no --rule
humona corrections reject ID                                  # exit 0; 1 not found
humona corrections restore ID                                 # exit 0; 1 not found or older than 30 days
humona corrections eval [--json]                              # R-051-13
```
```json
{ "schema": 1,
  "candidates": [
    { "id": "c-7f3a", "status": "candidate", "ts": "2026-11-27T10:02:11Z",
      "session": "a1b2c3d4", "project": "project-alpha", "score": 4,
      "features": ["F1", "F3"], "count": 1,
      "quote": "no, that belongs to the other project" } ] }
```
The `quote` field is the stored minimum (R-051-3). `features` lists feature names only.

### 7.2 MCP tool
- name: `humona_corrections_list`; read-only: yes; input: `{ "scope": "session" | "all" }`; output: the `--json` object above.
- name: `humona_corrections_accept`; read-only: no; input: `{ "id": string, "rule": string, "into": string | null, "approved": true }`.
  `approved` must be `true`, and the skill sets it only after the user says yes in chat. The call is audited (PRD-071).
- name: `humona_corrections_reject`; read-only: no; input: `{ "id": string }`; reversible by restore within 30 days.

### 7.3 Skill and slash command
- skill: `humona-brain` (PRD-024), at session end: lists the candidates, drafts a rule sentence for each one from the quote,
  shows it, and asks yes or no per candidate. Only a yes runs `accept`; a no runs `reject`.
- slash command: `/corrections` lists the current session's candidates (`humona corrections list --session`).

## 8. Data and spec changes
- Vault schema: none. Accepted candidates become semantic notes with `kind: feedback` (an existing kind value; the kind list of
  PRD-010 gets this value documented if it is not already listed; open question Q4).
- Machine-local state: `state/corrections.db` (SQLite, ADR 0003) with table `candidates(id, status, ts, session, project,
  score, features, count, quote, rule_hash, target, rejected_ts)`. Status is one of `candidate`, `accepted`, `rejected`,
  `known`.
- Lexicon data: `corrections/lexicon/<lang>.json` in the program data directory, user-extensible in `state/corrections/lexicon/`.
- Outcome events: `corrected` and `retracted` lines in `state/outcomes.jsonl` (PRD-050 section 8).
- Memory Spec v1: no change, provided the `feedback` kind is documented (see section 8, first bullet).

## 9. Design notes
### 9.1 Pipeline
```text
prompt ──> strip <private> ──> preconditions (assistant action since last prompt?) ──no──> stop
                                   │yes
                                   v
              features F1..F5 ──> score ──< 3 ──> stop
                                   │>= 3
                                   v
           quote (<= 80 chars, masked) ──> dedupe (pending / known / rejected) ──> candidate row
                                   │
                                   v
              outcomes.jsonl: corrected(note injected in previous turn)
```

### 9.2 Features and score
| Feature | Signal | Language-dependent | Weight |
|---|---|---|---|
| F1 | prompt starts with a lexicon negation or refusal phrase | yes (lexicon) | 2 |
| F2 | a lexicon negation particle in the first sentence | yes (lexicon) | 1 |
| F3 | character 3-gram Jaccard with the previous user prompt >= 0.5, and the prompt is not a copy of it | no | 2 |
| F4 | emphasis: `!!`, `??`, or more than 60% of letters capitalised in words of 3 or more letters | no | 1 |
| F5 | lexicon undo or revert verb | yes (lexicon) | 2 |

Threshold 3. Examples: a short restatement with a leading negation (F1+F3) passes; a long new request with a single particle
(F2) does not; a restatement with emphasis (F3+F4) passes without any lexicon, so a language without lexicon still produces
candidates, with lower recall (reported by R-051-13). Weights are proposals tuned on the labelled set.

### 9.3 Why not a word list only
A word list fails on inflected languages, on other scripts, and on every language the user adds later. Features F3 and F4
work on any script because they use character n-grams and letter case. The lexicon adds precision where it exists.

### 9.4 Lifecycle of a candidate
`candidate` -> `accepted` (writes a feedback note, `corrected` stays) | `rejected` (writes `retracted`; kept 30 days) |
`known` (similar note exists; no event). `count` grows when a duplicate is detected. Rejected records are deleted after 30 days
(R-051-14).

### 9.5 Alternatives rejected
- Writing candidates straight into the vault as drafts: rejected. The autonomy rule is that a new memory needs approval, and a
  draft in the vault would be seen by search.
- Model classification in the hook: rejected for the hook budget and by ADR 0012. An optional confirmation at session end is Q2.
- Storing the whole prompt for review: rejected by the minimum-quote rule (R-051-3).

### 9.6 Code locations
- 3.x reference: no correction path exists. The prompt hook is `cmd_hint` (`engine/humona.py` around line 2722), which this PRD
  does not change.
- 4.0 planned: `core/src/corrections.rs` (features, score, dedupe), `core/src/hooks.rs` (UserPromptSubmit call), `corrections/lexicon/`
  (data). Paths are planned and move with PRD-020.

### 9.7 Decisions and ADRs
- ADR 0044 (proposed, to be written on approval): correction candidates are never saved without approval; detection is
  language-independent by feature, with an extensible lexicon.

## 10. Tests
| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-051-1 | golden | R-051-1 | all four | Fixture transcript with one correction right after an assistant edit yields exactly one candidate; the same prompt with no prior assistant action yields none. |
| T-051-2 | golden | R-051-2 | all four | Labelled set with the lexicons removed: F3+F4 cases still produce candidates; the set is scored and the result is equal to its snapshot. |
| T-051-3 | golden | R-051-1 | all four | A neutral session of 40 prompts (new requests, thanks, follow-ups, no restatement, no negation) yields zero candidates. |
| T-051-4 | unit | R-051-2, R-051-4 | all four | Adding a file `corrections/lexicon/xx.json` with a new language changes detection with no code change. The five shipped lexicons load and validate. |
| T-051-5 | golden | R-051-4, R-051-13 | all four | `humona corrections eval --json` per language: precision and recall with denominators equal the snapshot. Labelled set: at least 60 prompts per language (synthetic). |
| T-051-6 | unit | R-051-3 | all four | A correction 200 characters long yields a quote of at most 80 characters, starting at the first cue, with a masked secret-shaped string. |
| T-051-7 | integration | R-051-5 | all four | Two near-identical corrections in one session: one candidate, `count` 2. A correction matching an existing feedback note yields status `known`. |
| T-051-8 | integration | R-051-6 | all four | `accept` without `--rule` exits 2. `accept --rule` creates one semantic note with `kind: feedback`, and the vault diff is exactly that file. |
| T-051-9 | integration | R-051-7 | all four | Reject, then the same correction within 30 days: no candidate. `restore` brings the candidate back. After 31 days (fixed clock) the record is deleted. |
| T-051-10 | integration | R-051-8 | all four | A candidate writes one `corrected` event for the note injected in the previous turn. Reject writes `retracted`. The PRD-050 utility equals the state before the candidate. |
| T-051-11 | security | R-051-9 | all four | A prompt with `<private>` text containing a correction: no candidate; a marker string in the private text appears in no file under the state or vault directories. |
| T-051-12 | unit | R-051-10 | all four | Seven corrections in one session: five candidates stored, the session summary reports two more detections not stored. |
| T-051-13 | integration | R-051-11 | all four | At session end the listing shows the candidates; `humona corrections list` and the listing leave the vault byte-identical. |
| T-051-14 | perf | R-051-12 | all four | Detection adds at most 2 ms p95 to the hook (200 warm runs, prompts of 50 to 400 characters). |
| T-051-15 | integration | R-051-12 | all four | With the candidate store read-only, the hook prints the same output (none) and exits 0; the failure is printed to stderr only when run by hand. |
| T-051-16 | security | R-051-14 | all four | Candidate rows and lexicon overrides never appear under the vault directory after a full cycle (create, accept, reject, prune). |

Failure and edge cases:
- T-051-17 (unit): a prompt that is only punctuation or an emoji yields no candidate and no error.
- T-051-18 (unit): a prompt in a script with no spaces (for example Bulgarian in Cyrillic, Chinese) is scored with character 3-grams and does not crash.
- T-051-19 (unit): a correction with no prior assistant action in the session yields no candidate and no `corrected` event.

Coverage:
- R-051-1: T-051-1, T-051-3
- R-051-2: T-051-2, T-051-4
- R-051-3: T-051-6
- R-051-4: T-051-4, T-051-5
- R-051-5: T-051-7
- R-051-6: T-051-8
- R-051-7: T-051-9
- R-051-8: T-051-10
- R-051-9: T-051-11
- R-051-10: T-051-12
- R-051-11: T-051-13
- R-051-12: T-051-14, T-051-15
- R-051-13: T-051-5
- R-051-14: T-051-16

## 11. Performance budget
Budgets are proposals until measured on the four platforms (PRD-000 R-000-13).

| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| Added hook time per prompt | at most 2 ms p95 | 200 warm runs, prompts of 50 to 400 characters | not measured |
| Hint p95 (whole hook) | below 30 ms, unchanged by this PRD | `tools/bench.py` hint row | not measured |
| Session-end listing | below 100 ms for 50 candidates | 20 warm runs | not measured |
| Labelled-set detection, per language | precision at least 0.80, recall at least 0.70 | `humona corrections eval`, 60 prompts per language | not measured (no labelled set yet) |

## 12. Security and privacy
- Threat: a full prompt or assistant text stored in candidates. Mitigation: 80-character quote from the first cue only; no assistant
  text is read by the detector. Test: T-051-6.
- Threat: secrets in the quote. Mitigation: masking of secret-shaped strings before storage (PRD-011 and PRD-071 rule). Test: T-051-6.
- Threat: private text stored. Mitigation: `<private>` text removed before any feature (R-051-9). Test: T-051-11.
- Threat: prompt injection through a recalled note telling the assistant to "correct" itself. Mitigation: the detector reads only
  user prompts from the hook, never assistant or note text, so a note cannot create a candidate. Test: T-051-19 and T-051-1 (no prior
  action case).
- Threat: a flood of candidates that buries real ones. Mitigation: at most 5 per session, dedupe, 30-day suppression. Test: T-051-7, T-051-12.
- Threat: a wrong candidate writes a memory. Mitigation: accept needs the user's approval and `--rule` (R-051-6, audited by PRD-071). Test: T-051-8.
- Stored: `state/corrections.db` candidate rows (at most 80-character quotes, pruned after 30 days if rejected), lexicon files, `corrected`
  and `retracted` events. None under the vault except accepted feedback notes.

## 13. Rollout and migration
- Default: detection on, candidates only. `corrections: false` in `state/config.json` turns detection off. The config change is a persistent
  setting, so the user makes or approves it in chat.
- Existing vaults: no migration. No candidates exist before the first 4.0-beta run.
- Rollback: `corrections: false` stops new candidates; existing rows stay in the state store and nothing in the vault changes. Accepted feedback
  notes are ordinary notes and are kept unless the user asks to forget them (PRD-000 forget rule).
- Hooks: the detector is called from the existing UserPromptSubmit entry, so no `settings.json` entry is added. Rollback leaves `settings.json`
  byte-identical.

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
- [ ] PASS  [ ] FAIL  CHANGELOG entry written; ADR 0044 exists for every decision in section 9; the labelled set and its per-language numbers are cited in the phase audit with denominators.
- Key mutation paths for this PRD: (1) the threshold 3 in the score; (2) the `<private>` strip before feature computation; (3) the accept gate that refuses a missing `--rule`; (4) the precondition that a prior assistant action exists; (5) the 80-character quote cap.

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Low recall in languages without lexicon | high | med | F3 and F4 work without lexicon; per-language numbers (R-051-13); lexicon is data. |
| False candidates from strong emphasis or repeated words | med | low | Approval step; rejection writes `retracted`. |
| Quotes contain personal data | med | med | 80-character cap, masking, `<private>` exclusion, `--no-quote` option for accepted notes (open question Q1). |
| Candidate noise trains the wrong rule | med | med | Nothing is learned automatically; Soul proposals (PRD-060) need approval again. |
| PRD is larger than phase P5 allows | med | med | Lexicon data for the five languages can ship in two steps; the detector and approval are the core. |

## 16. Open questions
- Q1: Should accepted feedback notes keep the 80-character quote by default, or only the user-approved rule? Options: (a) quote kept, `--no-quote` to drop it (proposed); (b) rule only by default. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q2: Should an optional model confirm candidates at session end, through the session adapter only? Options: (a) no, lexicon and features only in 4.0-beta; (b) yes, optional, session adapter only (ADR 0012). Decided by: Mesut. **Decided 2026-11-30 (Mesut): (a) lexicon and features only in 4.0-beta.**
- Q3: How many corrections per week does real use produce? Measurement: candidate log after 30 days of use; decides whether the thresholds need tuning before P6. Decided by: Mesut.
- Q4: Is `feedback` an existing kind in the PRD-010 kind list, or does PRD-010 get a new documented value? Options: (a) document it as a kind value in PRD-010; (b) use a tag instead of a kind. Decided by: Mesut, with the PRD-010 owner. **Decided 2026-11-30 (Mesut): (a) `feedback` is documented as a kind value in PRD-010.**

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.0 | Approved by Mesut. Questions in section 16 that wait for a measurement, spike or phase start stay open and are decided when that point comes | Mesut (approval) |
| 2026-11-30 | 0.3 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.2 | Opus review: proposed ADR numbers renumbered to the global registry (docs/adr/README.md) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft | Claude (Haiku), review pending |
