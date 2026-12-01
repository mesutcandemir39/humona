---
id: "052"
title: "Dream cycle"
status: approved
version: "4.0-beta"
phase: "P5"
owner: "Mesut"
created: 2026-11-27
updated: 2026-12-01
depends_on: ["002", "003", "004", "010", "022", "050", "051", "055", "070", "071"]
adrs: ["0004", "0012"]
---

# PRD-052: Dream cycle

## 1. Summary
PRD-052 adds `humona dream`, the maintenance run of the memory. It fixes dead paths, refreshes the board, promotes
short-term notes that meet the promotion rule, writes a short "what I learned" episode, and reports near-duplicates
and, from 4.x, contradictions as proposals (Q3). The run happens on a git branch of the vault, and the branch merges to main only if
the PRD-055 eval does not lower precision@k and does not worsen recall, false injection or false guesses. Every change
is its own revertible commit. Steps that need a language model run through the user's current AI session (ADR 0012);
when no session is open they are deferred to the next session, and the model-free steps still run. Success is measured
by the seeded-fixture golden test and the eval gate, both passing on four platforms.

## 2. Problem
Observed on 2026-11-27:

- Nightly maintenance is manual. The desktop-cleanup session needed a manual lint and a manual `sed` to fix note paths
  after files had moved (plan item 3). 3.x has `humona lint` and `humona promote`, but nothing runs them on a schedule.
- The baseline of 2026-11-27 has one broken link, 43 orphan long-term notes and 121 unpromoted short-term notes
  (design section 2). These accumulate because nothing reviews them.
- 3.x has no record of what maintenance changed. A dead-path fix made by hand is not visible in the history.
- No dream run exists yet, so no measurement exists for run time or for how many proposals a real vault produces. The
  first run on a copy of the real vault gives those numbers (open question Q4).
- Plan item 8 asks for merges of near-duplicates. The design (section 17, answer 8) requires approval for merges. This
  PRD follows the design, and the conflict is recorded in open question Q1.

## 3. Goals
- G1: One command runs maintenance, with every step and its evidence in the run report (R-052-1, R-052-14).
- G2: Safe changes are automatic and revertible; merges, deletions and new skills are never automatic (R-052-4, R-052-5, R-052-8).
- G3: A run never lowers retrieval quality on main (R-052-7).
- G4: Model work uses the user's session by default, and a run without a session still does its safe work (R-052-9).
- G5: A run never corrupts or overwrites a note edited during the run (R-052-11, R-052-16).

## 4. Non-goals
- Merging, deleting or archiving notes automatically. Merges are proposals applied with approval (R-052-5). Owner: this PRD for proposals; the approval flow is PRD-024.
- Editing Soul or creating skills. Owners: PRD-060 and PRD-053.
- Hebbian links and link decay. Owner: PRD-054.
- Utility updates. Owner: PRD-050 (the dream reads utility; it does not write it).
- Syncing the dream branch to a remote. Owner: PRD-040 (sync hub). The branch is local in 4.0-beta.
- Running a configured API or local model implicitly. Only an explicit setting enables one (R-052-9), and it is off by default.
- A graphical run view. Owner: PRD-080.

## 5. Users and real scenarios
Users: the maintainer; a Claude Code user at session start or session end; a script that parses `humona dream --json`; an
operator who reviews proposals.

- S1: Given a vault where a note points to a path that moved with `humona mv`, when the dream runs, then the path is fixed in
  its own commit, the run report names the commit, and the eval gate passes before merge (R-052-3, R-052-4, R-052-7).
- S2: Given two notes with overlapping titles and bodies, when the dream runs, then a merge proposal is listed, neither note
  changes, and `humona dream apply P-1` performs the merge as its own revertible commit (R-052-5, R-052-8).
- S3: Given no AI session is open and the nightly schedule fires, when the run reaches the duplicate-text step, then that step
  is recorded as deferred, the model-free steps complete, and the deferred job runs at the next session start (R-052-9).
- S4: Given a run whose eval precision drops, when the gate runs, then the branch is kept, main is unchanged, and the report says
  which metric failed (R-052-7).

## 6. Requirements
- R-052-1 (MUST): `humona dream` runs these steps in this fixed order: `deadpaths`, `board`, `promote`, `duplicates`,
  `contradictions`, `episode`, `eval`. `--steps LIST` runs a subset for debugging and prints a warning. `--dry-run` writes nothing
  and prints the plan with each step's expected changes.
- R-052-2 (MUST): Each run works on a git branch `dream/<run-id>` created from the current main commit. The main working tree is not
  modified while the run is in progress.
- R-052-3 (MUST): Each change is its own commit. The commit message names the step, the rule id, each affected path, and the evidence
  (for example the `humona mv` log entry that moved the file). A commit contains one rule only.
- R-052-4 (MUST): Automatic changes are limited to: fixing a dead path when its target is unique by the rule of PRD-003 or recorded by
  `humona mv`; refreshing the board, which is a derived state cache and not a vault change; promoting a short-term note that meets the
  promotion rule of 3.x `humona promote`; and writing the run episode. No other vault change is automatic.
- R-052-5 (MUST): Near-duplicates (title-token overlap of at least half the title tokens, or a similarity at or above the PRD-004 threshold)
  are written as proposals to `state/dream/<run-id>/proposals.md` and to `humona dream proposals --json`. A proposal changes no note.
  `humona dream apply PROPOSAL_ID` performs one approved merge as its own commit, and requires the user's yes in chat.
- R-052-6 (MAY, deferred to 4.x by Q3; not part of the 4.0-beta gate): Contradictions (two notes with the same subject key, meaning the same title stem, and conflicting statements under the
  rule set of section 9.3) are written as proposals. The step never edits either note.
- R-052-7 (MUST): After the steps, `humona eval --compare` (PRD-055) runs on the branch against the main baseline. The branch merges to main
  only if precision@k is not lower and recall@k, false-injection rate and false-guess rate are not worse (PRD-055 R-055-6). Otherwise main is
  unchanged, the branch is kept, and the report names each failing metric.
- R-052-8 (MUST): A merged run is reverted by `humona dream revert RUN_ID`, which adds revert commits; history is kept. After a revert, every
  note in the vault is byte-identical to its state before the run, except for the commits that the revert records.
- R-052-9 (MUST): A step that needs a model (`duplicates` text, `contradictions` judgement, `episode` summary) runs only through the session
  adapter of the open AI session (ADR 0012). With no session attached, the job is recorded as `deferred` in the run report and in the
  job queue `state/dream/queue.jsonl`, and the model-free steps still run. Deferred jobs run at the next session start. A configured model is
  used only when `dream.model` is set by the user, and never implicitly.
- R-052-10 (MUST): Scheduling: humonad starts a run nightly at the configured local time (default 03:00) when the machine is idle (no hook event
  for 30 minutes) and the last run is more than 20 hours old. In direct mode (humonad not running), the session-start check of the
  `humona-brain` skill starts a run when the last run is more than 24 hours old. A run never starts while `state/dream.lock` is held.
- R-052-11 (MUST): Atomicity: an error in any step aborts the run. The branch is left for inspection, main is unchanged, and no partial result
  is merged.
- R-052-12 (MUST): Notes under `private/` are never sent to a model. A run itself makes no network connection. The session adapter is the
  user's own tool and is the only model path.
- R-052-13 (MUST): Idempotency: a second run on an unchanged vault makes no commits and writes no proposal that duplicates an open one.
- R-052-14 (MUST): `humona dream --json` (schema 1) reports for each step: status (`done`, `skipped`, `deferred`, `failed`), counts, commit ids,
  and the eval result. The run episode is written through the normal note write path (PRD-010 write rules).
- R-052-15 (SHOULD): The model-free steps on a 500-note vault finish in under 60 seconds warm (section 11).
- R-052-16 (MUST): If a note changed on main during the run (hash or mtime differs from the start of the run), the step skips that note, reports it,
  and does not overwrite it. A dream never creates a `.conflict` copy.
- R-052-17 (MUST): `humona dream status [--json]` reports the last run, the schedule state, the lock state, and the number of deferred jobs and
  open proposals. A deferred job older than 7 days is reported by `humona doctor`.
- R-052-18 (MUST): A schedule is created or changed only after the user's approval in chat, because it is a persistent setting (PRD-071).

## 7. Surfaces
### 7.1 CLI command and JSON output
```text
humona dream [--dry-run] [--steps LIST] [--json]        # exit 0 done; 1 step failed (branch kept); 2 usage; 3 eval gate failed (main unchanged)
humona dream proposals [--json]
humona dream apply PROPOSAL_ID                            # requires the user's yes in chat
humona dream revert RUN_ID                                # exit 0; 1 unknown run
humona dream status [--json]
```
```json
{ "schema": 1,
  "run": "2026-11-27T03-00-00Z",
  "branch": "dream/2026-11-27T03-00-00Z",
  "merged": true,
  "steps": [
    { "name": "deadpaths", "status": "done", "changed": 2, "commits": ["3f1a9c2"] },
    { "name": "duplicates", "status": "deferred", "reason": "no session attached" } ],
  "eval": { "precision_at_k": { "value": 0.71, "num": 50, "den": 70 }, "gate": "pass" },
  "proposals_open": 3 }
```

### 7.2 MCP tool
- name: `dream_status`; read-only: yes; input: `{}`; output: the `dream status --json` object.
- name: `dream_run`; read-only: no; input: `{ "dry_run": boolean }`; output: the `--json` run object. It makes only the automatic changes of
  R-052-4; it never merges a proposal.
- name: `dream_apply`; read-only: no; input: `{ "proposal": string, "approved": true }`; `approved` is set only after the user's yes in chat;
  audited (PRD-071).
- name: `dream_revert`; read-only: no; input: `{ "run": string, "approved": true }`; audited (PRD-071).

### 7.3 Skill and slash command
- skill: `humona-brain` (PRD-024). At session start it checks whether a run is due and whether jobs are deferred. When a session is open it runs
  the deferred model steps itself and reports them. At session end it shows the run report and open proposals, and asks yes or no per proposal.
- slash command: `/dream` runs `humona dream --dry-run`, shows the plan, and then runs `humona dream` only after the user says yes.

## 8. Data and spec changes
- Vault schema: none. The dream writes no new frontmatter key. The run episode uses the existing episodic type (PRD-010).
- Machine-local state: `state/dream/<run-id>/` (report, proposals), `state/dream/queue.jsonl` (deferred jobs), `state/dream.lock`,
  `state/dream/config` values in `state/config.json` (`dream.schedule`, `dream.model`, default unset).
- Git: branches `dream/<run-id>` in the vault repository; commits follow R-052-3.
- Read-only inputs: PRD-002 recall log, PRD-050 utility, PRD-003 move log, PRD-055 eval.
- Memory Spec v1: no change.

## 9. Design notes
### 9.1 Run flow
```text
humona dream
  ├─ lock (state/dream.lock)           R-052-10
  ├─ create branch dream/<run-id>      R-052-2
  ├─ deadpaths  -> commit per fix      R-052-3, R-052-4
  ├─ board      -> state cache only    R-052-4
  ├─ promote    -> commit per note     R-052-4
  ├─ duplicates -> proposals; model job (session) or deferred   R-052-5, R-052-9
  ├─ contradictions -> proposals; model job or deferred         R-052-6, R-052-9
  ├─ episode    -> one commit          R-052-14
  ├─ eval (branch vs main baseline)    R-052-7
  └─ pass: merge to main  |  fail: keep branch, main unchanged, exit 3
```

### 9.2 Model-bound steps and the session
ADR 0012 makes the user's session the default model. The session-start hook records an attached session with a heartbeat in `state/sessions/`.
When a job needs a model:

1. An attached session exists: humonad writes the job to the queue; the session's skill runs `humona dream --job ID`, which returns the
   proposal text to the run. Only the job's input (the two note bodies, or the note's frontmatter and first paragraph) is given to the session.
2. No session is attached: the job is `deferred`. The model-free steps still run and commit. The `episode` writes the deterministic template
   (counts and links); a model summary is added later as a second commit, if a session runs the job.
3. A configured model (`dream.model`, local or API): used only if the user set it. It is never chosen implicitly, and its key is in the OS keychain
   (design section 7). Private notes are excluded from it (R-052-12).

Deferral never blocks maintenance. Deferred jobs older than 7 days are reported by `humona doctor` (R-052-17).

### 9.3 Duplicate and contradiction rules
- Duplicate candidate: title-token overlap of at least half of the title tokens, or PRD-004 similarity at or above its threshold. The model
  (session) only writes the merge text of a proposal; the proposal itself is the text plus the two paths, and it stays a proposal.
- Contradiction candidate: same title stem and a statement pair flagged by the session as conflicting, with both paths shown. The rule set is
  a proposal and is revisable.

### 9.4 Dead-path fix rule
A dead path is fixed only when one of these holds: `humona mv` recorded the move (PRD-003 move log), or the path's basename matches exactly one
existing file in the vault. Otherwise it is reported and left alone. This is the design rule "dead-path fixes are automatic" limited to cases with
one answer.

### 9.5 Promotion rule
Promotion uses the 3.x `humona promote` rule as it stands. Whether dream may promote without a user step is open question Q2; until Q2 is decided the
dream promotes only notes that the 3.x rule already marks as ready.

### 9.6 Revert and history
Each change is a commit. `humona dream revert` creates revert commits, so history is kept, and PRD-070 (versioning) shows them. The revert
of a merged run is the only way main changes back.

### 9.7 Alternatives rejected
- Dream writes directly to main with an undo log: rejected. A branch and an eval gate give a single point that can refuse a bad run.
- Automatic merges of duplicates (plan item 8 text): rejected by the design (section 17, answer 8); open question Q1.
- Running the model in the background without a session: rejected by ADR 0012 for the default install. A configured model is the explicit path.
- Scheduling only in humonad: rejected. Direct mode needs the session-start check (R-052-10).

### 9.8 Code locations
- 3.x reference: `humona lint` and `humona promote` (`engine/humona.py`), reused by the steps. No dream exists in 3.x.
- 4.0 planned: `core/src/dream.rs` (steps, branch, eval gate), `core/src/dream_queue.rs` (deferred jobs), humonad scheduler (PRD-022),
  `skills/humona-brain/` (PRD-024). Paths are planned and move with PRD-020.

### 9.9 Decisions and ADRs
- ADR 0045 (proposed, to be written on approval): the dream runs on a vault git branch and merges only through the eval gate; model-bound steps
  run in the user's session or are deferred, never implicitly sent to a provider.

## 10. Tests
| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-052-1 | golden | R-052-1 | all four | `humona dream --dry-run --json` on the fixture vault equals its snapshot, with the steps in the fixed order. `--steps` prints a warning. |
| T-052-2 | integration | R-052-2 | all four | During a run (paused by a test hook) the main working tree hash is unchanged; the run branch exists and starts at the main commit. |
| T-052-3 | integration | R-052-3 | all four | Fixture vault with one dead path and one moved file: each fix is its own commit; each message names the step, the rule, the path and the evidence. |
| T-052-4 | golden | R-052-4 | all four | Fixture vault: automatic changes are exactly the dead-path fix, the promoted note and the episode. The board cache is written outside the vault. |
| T-052-5 | integration | R-052-5 | all four | Fixture with two duplicate notes: one proposal; both notes are byte-identical; `dream apply` without approval refuses; with approval it creates one merge commit. |
| T-052-6 | integration | R-052-6 | all four | Fixture with a contradiction pair: a proposal is written; both notes are byte-identical after the run. |
| T-052-7 | integration | R-052-7 | all four | Planted regression (a fixture change that lowers precision): the gate fails with exit 3, main is unchanged, the branch is kept, and the report names precision. An equal result passes and merges. |
| T-052-8 | integration | R-052-8 | all four | `dream revert` of a merged run: every note equals its pre-run bytes; history contains the revert commits. |
| T-052-9 | security | R-052-9 | all four | No session attached: the duplicate job is `deferred`, model-free steps are `done`, the queue holds the job. Stub session adapter attached at next start: the job runs once. No provider is called when `dream.model` is unset (socket patched to fail). |
| T-052-10 | integration | R-052-10 | all four | Fake clock: humonad fires at 03:00 when idle and the last run is over 20 hours old; a held lock prevents a second start; direct mode checks at session start with a 24-hour threshold. |
| T-052-11 | integration | R-052-11 | all four | A step error (injected fault in `promote`) leaves main unchanged, keeps the branch, and reports `failed` with exit 1. |
| T-052-12 | security | R-052-12 | all four | A note under `private/` in the fixture is absent from every model input recorded by the stub adapter; the run opens no socket. |
| T-052-13 | integration | R-052-13 | all four | Two runs on an unchanged vault: the second makes no commit and no duplicate proposal. |
| T-052-14 | golden | R-052-14 | all four | `humona dream --json` after a run equals its snapshot for a fixed clock; the episode file is written through the note write path (atomic write test from PRD-010). |
| T-052-15 | perf | R-052-15 | all four | Model-free steps on a 500-note fixture: under 60 seconds warm, median of 3 runs. |
| T-052-16 | integration | R-052-16 | all four | A note edited on main during the run is skipped, reported, not overwritten; no `.conflict` file is created. |
| T-052-17 | integration | R-052-17 | all four | `dream status --json` equals its snapshot; a deferred job older than 7 days appears in `humona doctor` output. |
| T-052-18 | integration | R-052-18 | all four | Enabling the schedule without `approved` in the call refuses; with approval it writes the schedule and `doctor` reports it. |

Failure and edge cases:
- T-052-19 (unit): a dead path whose basename matches two files is reported and not changed.
- T-052-20 (integration): a crash during the run (process killed) leaves the lock file; the next start reports a stale lock and does not run until the user clears it.
- T-052-21 (unit): an empty vault runs every step as `skipped` and makes no commit.

Coverage:
- R-052-1: T-052-1
- R-052-2: T-052-2
- R-052-3: T-052-3
- R-052-4: T-052-3, T-052-4
- R-052-5: T-052-5
- R-052-6: T-052-6
- R-052-7: T-052-7
- R-052-8: T-052-8
- R-052-9: T-052-9
- R-052-10: T-052-10, T-052-20
- R-052-11: T-052-11
- R-052-12: T-052-12
- R-052-13: T-052-13
- R-052-14: T-052-14
- R-052-15: T-052-15
- R-052-16: T-052-16
- R-052-17: T-052-17
- R-052-18: T-052-18

## 11. Performance budget
Budgets are proposals until measured on the four platforms (PRD-000 R-000-13).

| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| Model-free run, 500 notes | under 60 s warm | median of 3 runs, `tests/perf/` fixture | not measured |
| Model-free run, 5,000 notes | under 10 min | one run on a generated vault | not measured |
| Eval gate step | under 60 s on the synthetic set | one run | not measured |
| Hook p95 during a run | below 30 ms (a run takes no hook path lock) | 200 warm hook runs while a run is active | not measured |
| Step count and disk growth | at most one commit per changed note per run | git log count on the fixture | not measured |

## 12. Security and privacy
- Threat: a dream run sends private notes to a model. Mitigation: `private/` is excluded from every model input; the only model path is the
  user's session or a model the user set (R-052-9, R-052-12). Test: T-052-9, T-052-12.
- Threat: a poisoned note asks the model to rewrite other notes. Mitigation: model output is parsed into proposals only; no model output is
  applied to a note directly; merges need approval (R-052-5). The job gets read-only inputs and no tool permissions (PRD-071). Test: T-052-5, T-052-9.
- Threat: a bad automatic change reaches main. Mitigation: branch and eval gate (R-052-7); revert command (R-052-8). Test: T-052-7, T-052-8.
- Threat: a run overwrites an edit the user made during the run. Mitigation: hash check and skip (R-052-16); atomic writes (PRD-010). Test: T-052-16.
- Threat: a scheduled run that the user did not approve. Mitigation: schedule needs approval (R-052-18). Test: T-052-18.
- Threat: concurrent runs corrupt the branch. Mitigation: lock file (R-052-10). Test: T-052-10, T-052-20.
- Stored: run reports and proposals under `state/dream/`; the queue; branch commits in the vault repository (which is the user's own git history).
  No secret is written; model keys stay in the OS keychain.

## 13. Rollout and migration
- Default: the dream is available from 4.0-beta through `humona dream`. The schedule is off on first install. Turning it on is an approved change (R-052-18).
- Existing vaults: the first run creates the dream branch from main; no note is changed unless a rule applies. A copy of the real vault is run first (design section 13).
- Rollback: disable the schedule (remove the scheduler entry, approved), and `humona dream revert RUN_ID` for any run to undo its changes. The
  `settings.json` file is not changed by this PRD; the schedule entry is removed by `humona dream` configuration and is verified byte-identical
  for `settings.json` on rollback.
- Migration tests: tests/migration runs a dream on a copy of a 3.x vault and then reverts it; the vault is byte-identical to the copy before the run.

## 14. Audit checklist
- [ ] PASS  [ ] FAIL  Every requirement in section 6 has at least one passing test in section 10.
- [ ] PASS  [ ] FAIL  Every test in section 10 is named after a requirement it proves (no orphan tests).
- [ ] PASS  [ ] FAIL  Tests fail when the feature is removed (mutation check on the key paths named below).
- [ ] PASS  [ ] FAIL  No behaviour outside section 1 and section 6 was added (scope check against the diff).
- [ ] PASS  [ ] FAIL  docs/spec, CLI/JSON reference, MCP reference and skill text match the behaviour.
- [ ] PASS  [ ] FAIL  Section 11 budgets measured on all four platforms and met.
- [ ] PASS  [ ] FAIL  Section 12 security cases all have passing tests.
- [ ] PASS  [ ] FAIL  Migration tests still green (tests/migration/) and rollback verified (run and revert on a vault copy).
- [ ] PASS  [ ] FAIL  Full suite green on all four platforms; no regression against the last release.
- [ ] PASS  [ ] FAIL  CHANGELOG entry written; ADR 0045 exists for every decision in section 9; the gate result of a real-vault dry run is cited in the phase audit.
- Key mutation paths for this PRD: (1) the eval gate before merge (R-052-7); (2) the `private/` exclusion from model inputs; (3) the approval check in `dream apply`; (4) the deferral branch when no session is attached; (5) the hash check that skips a changed note.

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Deferred model jobs pile up when the user rarely opens a session | med | low | Model-free steps still run; deferred jobs reported after 7 days (R-052-17). |
| Eval set too small to gate a merge reliably | med | high | Gate uses denominators; a planted regression test (T-052-7); the real set grows before P5 audit (PRD-055 R-055-11). |
| Dead-path fix picks the wrong file | low | med | Only unique targets (section 9.4); move log preferred. |
| Dream run is slow on a large vault | med | low | Budgets (section 11); model-free steps only at night. |
| The user loses trust in automatic commits | med | med | Commit per change, one command revert, approvals for everything that is not safe. |
| PRD is larger than phase P5 allows | med | med | The branch, the gate and the safe steps are the core; contradiction detection can move to 4.x (open question Q3). |

## 16. Open questions
- Q1: Plan item 8 says the dream merges near-duplicates into one note; design section 17 (answer 8) says merges need approval. This PRD follows the design and makes merges proposals. Options: (a) proposals with approval (proposed); (b) automatic merge when similarity is very high, with revert. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q2: May the dream promote short-term notes without a user step? Options: (a) yes, when the 3.x promotion rule is met (proposed, reversible by commit); (b) proposal only. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q3: Are contradiction proposals in 4.0-beta, or moved to 4.x? Options: (a) in 4.0-beta with the session judgement; (b) deferred to 4.x. Decided by: Mesut. **Decided 2026-11-30 (Mesut): (b) contradiction proposals are deferred to 4.x.**
- Q4: What does a dry run on a copy of the real vault produce for run time, proposal count and deferred jobs? Measurement: one dry run before the P5 gate. Decided by: Mesut, from the measurement.
- Q5: Should the schedule default to nightly or to session-start only? Options: (a) nightly, with session-start fallback (proposed by the design); (b) session-start only. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q6: Does the dream branch merge into main automatically when the eval gate passes, or is the run shown in chat as one proposal (diff) that the user accepts? Design section 6 lists "dream merge" among chat approvals; design section 8 says the branch is merged only if eval precision holds. Options: (a) automatic merge after the gate, every commit revertible (this PRD as drafted); (b) one chat proposal per run, merged on accept. Note merges (Q1) need approval in both options. Decided by: Mesut. **Decided 2026-11-30 (Mesut): (a) automatic merge after the eval gate; every commit revertible; note merges still need approval (Q1).**

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.0 | Approved by Mesut. Questions in section 16 that wait for a measurement, spike or phase start stay open and are decided when that point comes | Mesut (approval) |
| 2026-11-30 | 0.4 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-30 | 0.3 | Opus review of ADR 0045: added Q6 (automatic vs approved branch merge) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.2 | Opus review: proposed ADR numbers renumbered to the global registry (docs/adr/README.md) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft | Claude (Haiku), review pending |
