---
id: "001"
title: "Project guess gate"
status: in-progress
version: "3.1"
phase: "3.1"
owner: Mesut
created: 2026-11-27
updated: 2026-12-01
depends_on: []
adrs: ["0058"]
---

# PRD-001: Project guess gate

## 1. Summary
The auto-recall hook (`humona hint`) adds a `humona-project-guess` block when it believes the prompt
belongs to another project. Today that block fires on prompts with no project content, because its
confidence is a share of summed scores, not evidence. This PRD gates the guess on a name or alias hit,
or on an absolute score floor plus a 2x margin over the second project, and suppresses it when the
working directory's project already scores close to the top. It changes the `humona hint` hook output
for those prompts only, and it adds one config key (`guess_min`) and one flag on `humona autorecall`.
Success is measured by zero wrong guess blocks on the four observed prompts and a correct guess on the
name-hit case, with hint latency within the section 11 budget.

## 2. Problem
Source: `memory/projects/humona/plan-2026-11-27-real-use-fixes.md`, item 1, observed in one desktop
cleanup session on 2026-11-27. The project ids are anonymised here (`project X`); the real ids and
prompts are in the plan file and are not repeated in this repository.

- Four prompts (a personal folder, the desktop, an Astro component file, a folder layout question)
  each produced `This prompt looks like project X` at 66-67% confidence. All four were wrong. The
  cwd project was correct in each case, so the block only added noise to the context.
- Cause in `route_project()`: `confidence = score / sum(scores)`. The value is the share of the
  summed scores, not a measure of evidence. When only one or two projects score at all, one of them
  gets 60% or more from almost nothing. A name hit adds 8.0 to the score (`route_project`, name loop),
  but weak BM25 sums from body text add to the same pool, so a single weak hit is enough.
- Cause in `cmd_hint()`: the guess is emitted whenever `top["confidence"] >= 0.6` and
  `top["project"] != here`. Nothing checks the absolute score, the margin, or whether the prompt
  contains the project's name.
- Each wrong block is injected into the model context as a system reminder and costs tokens and
  attention on every prompt that matches.

Measurement that will confirm the fix is listed under Open questions (Q3): the four observed prompts,
re-run as synthetic fixtures, and a count of guess blocks over the real vault for one week after the
change.

## 3. Goals
- G1: No guess block on prompts that contain no project name and do not clearly favour another
  project (the four observed cases).
- G2: A prompt that names another project, or that clearly favours one, still gets the guess.
- G3: The gate is explainable: the block states why it fired, and the threshold is a config value.
- G4: No measurable change to hint latency or to the `humona-recall` block.

## 4. Non-goals
- Changing how projects are scored or routed for `humona whose`. Its ranking and its JSON shape stay
  as they are. (Owned by no PRD; `whose` is 3.x behaviour.)
- Filtering the `humona-recall` pointers. That is PRD-002.
- Utility learning or a learned router (plan phase 2, items 6 and 11).
- Changing the hook contract (event names, the element name `humona-project-guess`, the attribute set
  other than the removal of the share attribute described in R-001-3).

## 5. Users and real scenarios
Users: the maintainer, and any Claude Code user with several projects in one workspace. Consumers of
the hook output: the model, through `additionalContext`.

- Given the cwd is the workspace root (project `general`) and the prompt is a short Turkish folder
  question with no project name, when `humona hint` runs, then no `humona-project-guess` block is
  emitted.
- Given the cwd is `general` and the prompt contains the name of project X, when `humona hint` runs,
  then the block names project X and gives its card path.
- Given the cwd is project Y and the prompt scores strongly for Y and weakly for X, when `humona hint`
  runs, then no guess is emitted, because the cwd project is the top or within 50% of it.
- Given a vault with one project only, when the prompt matches that project's notes, then no guess is
  emitted, because there is no other project to guess.

## 6. Requirements
- R-001-1 (MUST): `cmd_hint` emits a `humona-project-guess` block only when the top routed project P
  satisfies (a) the name or an alias of P appears as a word in the prompt, or (b) the absolute score of
  P is at least `guess_min` and P's score is at least twice the score of the second-ranked project
  (a missing second project counts as zero).
- R-001-2 (MUST): No guess is emitted when the score of the cwd project is at least 50% of the top
  routed score, unless rule (a) of R-001-1 holds for the top project.
- R-001-3 (MUST): The guess block does not present a share of summed scores as its reason. It states
  the gate that fired (name hit, or score and margin) and it contains no percentage.
- R-001-4 (SHOULD): The floor is the config key `guess_min` in `state/config.json`, default set from
  the measurement in Q3. `humona autorecall --guess-min N` writes it and prints the current value.
- R-001-5 (MUST): Rule (a) of R-001-1 holds from any cwd, including `general`, so an explicit name in
  the prompt is never suppressed by the cwd rule.
- R-001-6 (MUST): The `humona-recall` block emitted for the same prompt is byte-identical before and
  after this PRD. This PRD changes only the guess block.
- R-001-7 (MUST): `humona whose` output and its `--json` shape are unchanged. The `confidence` field
  stays in `whose --json` because it is additive history and scripts may read it; it is not used by
  the hint gate.
- R-001-8 (MUST): The hint path imports no module that `engine/humona.py` did not import before this
  PRD. The gate uses only functions and data already loaded on that path.
- R-001-9 (MUST): `humona autorecall --guess off` turns every guess block off, the name rule included;
  `--guess on` restores it. The value is stored as `guess` (`on` or `off`, default `on`) in
  `state/config.json` and reported by `autorecall --json`. Recall itself is not affected (Q2).

## 7. Surfaces

### 7.1 CLI command and JSON output
```text
humona hint                          # hook; unchanged contract, guess gate applies
humona autorecall [on|off] [--min X] [--sem X] [--guess-min N] [--guess on|off] [--json]
humona whose "<request>" [--json]    # unchanged
```
Exit codes: 0 on success; 1 on an unknown config value (existing behaviour of `autorecall`).

`humona autorecall --json` (new, additive):
```json
{ "schema": 1, "autorecall": true, "keyword_floor": 0.3, "cosine_floor": 0.3, "guess_min": 0.0, "guess": "on", "layers": ["core","semantic","procedural","episodic"] }
```
The `guess_min` default value is a placeholder until Q3 is closed.

Hook output (`hookSpecificOutput.additionalContext`) is unchanged in shape. The guess block keeps its
element name and gains the attribute `gate="name"` or `gate="score"`, replacing the attribute
`confidence="NN%"`. Attribute removal is the one change in a documented hook output; it is listed in
the CHANGELOG under Changed and is MINOR, because the element name and body contract do not change.

### 7.2 MCP tool
Not applicable in 3.1. The 3.x engine has no MCP surface; the MCP server is PRD-023 (P2). When PRD-023
lands, `whose` and `autorecall` are candidates for the tool reference, and this PRD adds no tool.

### 7.3 Skill and slash command
Not applicable: no skill or slash command changes in 3.1. The installed skill text does not describe
the guess block, and the audit checks that it still does not.

## 8. Data and spec changes
- Vault schema: none. `SCHEMA` stays 1. No frontmatter key is added.
- Config: one new optional key `guess_min` in `state/config.json` (machine-local state, not the vault).
- Spec: the hook output attribute change above. `docs/spec/` does not exist yet, so it is recorded here
  and in the CHANGELOG; PRD-010 and PRD-021 inherit it.
- Migration: none.

## 9. Design notes
Approach, in prose: keep `route_project()` ranking as it is and move the decision to a separate
function that takes the ranked list plus the cwd project and returns the gate that fired or nothing.
`cmd_hint()` calls it only when it is about to emit the guess. The function is pure and is unit tested
with synthetic score lists.

```text
route_project(prompt, k=3) -> [(project, score)]          unchanged, runs only when a guess is possible
guess_gate(ranked, here, name_hits, guess_min) -> gate | None
  name_hits:  projects whose name or alias is a word in the prompt
  gate "name"  if top in name_hits                          (R-001-1 a, R-001-5)
  gate "score" if top.score >= guess_min
                  and top.score >= 2 * second.score          (R-001-1 b)
  None if here.score >= 0.5 * top.score and top not in name_hits   (R-001-2)
```

Locations touched: `route_project` (`engine/humona.py`, function of that name), `cmd_hint` (guess
block construction after the `humona-recall` payload is built), `cmd_autorecall` (new flag, config
write), `cmd_whose` (unchanged).

Rejected alternatives:
- Raising the existing 0.6 share threshold. Rejected: it still divides a weak score by a weak total, so
  the share can be high when nothing is known.
- Dropping the guess entirely. Rejected: the guess is correct for the name-hit case, which is the
  case the user asked for.
- A learned threshold. Deferred to phase 2 (utility learning); not needed to fix the four cases.

Decision that needs an ADR before the PRD is done: the gate rule itself (section 9 is the record for
now). Proposed ADR number: next free number after the reserved 0013 and 0014 (see docs/README.md).

## 10. Tests
Tests live in `tests/test_humona.py` until PRD-011 creates the directory layout; each is named
`test_T001_<n>_...` and carries a `# T-001-<n>` comment. All tests run in a throwaway vault
(`HUMONA_VAULT`, `HUMONA_STATE`, `BRAIN_CC_PROJECTS`). Fixture prompts are synthetic text with the same
shape as the observed prompts; no real prompt is stored in the repository.

| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-001-1 | unit | R-001-1, R-001-2 | all four | Four synthetic prompts shaped like the observed cases, cwd project `general` or another project, produce no `humona-project-guess` block. |
| T-001-2 | unit | R-001-1 | all four | A prompt containing the name of project X, cwd `general`, produces a guess block naming X with `gate="name"`. |
| T-001-3 | unit | R-001-2 | all four | cwd project Y scores at least 50% of the top, top is X without a name hit: no guess block. |
| T-001-4 | unit | R-001-3 | all four | A guess block contains no `%` character and has a `gate` attribute with value `name` or `score`. |
| T-001-5 | unit | R-001-4 | all four | `humona autorecall --guess-min 3` writes the value to `state/config.json`, prints it, and `autorecall --json` reports it. |
| T-001-6 | unit | R-001-5 | all four | Name hit with cwd `general` and a top score below `guess_min`: guess block still emitted (name rule wins). |
| T-001-7 | golden | R-001-6 | all four | For a fixed fixture vault and prompt set, the `humona-recall` block text equals the snapshot taken before the change. |
| T-001-8 | golden | R-001-7 | all four | `humona whose --json` output for a fixture equals the snapshot, including `confidence`. |
| T-001-9 | integration | R-001-8 | all four | `python3 -X importtime` on `humona hint` lists no module outside the snapshot taken before the change. |
| T-001-14 | unit | R-001-9 | all four | With `--guess off`, a prompt that names another project emits no guess block while the `humona-recall` block is unchanged; `--guess on` restores the guess. |
| T-001-10 | unit | R-001-1 | all four | Single-project vault: the score rule with no second project passes on the floor alone; the name rule is unchanged. |

Failure and edge cases:
- T-001-11 (unit, R-001-1): score exactly equal to `guess_min` and exactly twice the second score: guess emitted (boundary inclusive).
- T-001-12 (unit, R-001-2): cwd project absent from the ranked list (score zero): rule does not suppress.
- T-001-13 (unit, R-001-4): invalid `--guess-min` (negative, non-number): exit 1, config unchanged.

Coverage (every requirement and the tests that prove it):
- R-001-1: T-001-1, T-001-2, T-001-10, T-001-11
- R-001-2: T-001-1, T-001-3, T-001-12
- R-001-3: T-001-4
- R-001-4: T-001-5, T-001-13
- R-001-5: T-001-2, T-001-6
- R-001-6: T-001-7
- R-001-7: T-001-8
- R-001-8: T-001-9
- R-001-9: T-001-14

## 11. Performance budget
| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| `humona hint` p50 and p95, warm, 507 files (312 searchable) | no regression above 5% against the baseline | `tools/bench.py` hint row, 50 warm runs, p50 and p95 | 0.20-0.27 s warm, 0.56 s cold, measured 2026-11-27 (design section 2). Re-measured before and after the change in the audit. |
| Extra work of the guess gate per prompt | < 5 ms beyond the existing `route_project` call | timed in T-001-9 harness, 200 runs | not measured yet |
| `humona autorecall --json` | < 100 ms | 20 runs | not measured yet |

The budget is "no regression", not an absolute target. The 4.0 target of hook p95 under 30 ms is
owned by PRD-020 and is not claimed here.

## 12. Security and privacy
- Threat: the guess block injects another project's name and its card path into the model context,
  which can expose the existence of a project the user did not ask about. Mitigation: the block
  already carries only the project id and a vault-relative card path; this PRD does not add content.
  Test: T-001-4 (no extra fields); T-001-2 (name only).
- Threat: a crafted prompt containing a project name forces a guess. Mitigation: the guess is advisory
  text, marked "not instructions" by the existing hook footer; no tool call follows from it. Test:
  T-001-2 checks the footer is unchanged (covered by T-001-7 snapshot).
- Stored data: `guess_min` in machine-local `state/config.json`. No prompt text is stored.

## 13. Rollout and migration
- Default on. The gate replaces the current guess. To disable guesses entirely, including the name
  rule, the user runs `humona autorecall --guess off` (R-001-9, Q2).
- Existing vaults see no change on first run; the new config key is read with a default.
- Rollback: install the 3.0.1 engine. No hook is added or removed, so `~/.claude/settings.json` is not
  touched by this PRD and does not need restoring.
- Migration: none (tests/migration/ not needed).

## 14. Audit checklist
- [ ] PASS  [ ] FAIL  Every requirement in section 6 has at least one passing test in section 10.
- [ ] PASS  [ ] FAIL  Every test in section 10 is named after a requirement it proves (no orphan tests).
- [ ] PASS  [ ] FAIL  Tests fail when the feature is removed (mutation check on the key paths named below).
- [ ] PASS  [ ] FAIL  No behaviour outside section 1 and section 6 was added (scope check against the diff).
- [ ] PASS  [ ] FAIL  docs/spec, CLI/JSON reference, MCP reference and skill text match the behaviour.
- [ ] PASS  [ ] FAIL  Section 11 budgets measured on all four platforms and met: `tools/bench.py` hint p95 within 5% of the 2026-11-27 baseline, recorded in the audit file.
- [ ] PASS  [ ] FAIL  Section 12 security cases all have passing tests (T-001-2, T-001-4, T-001-7).
- [ ] PASS  [ ] FAIL  Migration tests still green (tests/migration/) and rollback verified. (Not applicable: no migration; rollback by reinstalling 3.0.1 verified by `humona doctor` on the old engine.)
- [ ] PASS  [ ] FAIL  Full suite green on all four platforms (`python3 tests/test_humona.py` plus the public CI run); no regression against the last release.
- [ ] PASS  [ ] FAIL  CHANGELOG entry written under Changed (attribute `confidence` replaced by `gate`); ADR exists for the gate rule in section 9.
- [ ] PASS  [ ] FAIL  The four observed prompts, reproduced as the synthetic fixtures of T-001-1, produce no guess block.
- [ ] PASS  [ ] FAIL  `humona whose --json` snapshot unchanged (T-001-8).
- Key mutation paths for this PRD: the 2x margin comparison in the score rule; the 50% cwd suppression; the name rule return value; the `guess_min` read in `cmd_hint`.

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| `guess_min` default too high: real guesses are lost | med | med | Set from measurement (Q3); name rule keeps explicit guesses; `autorecall --guess-min` tunes it without a release. |
| `guess_min` default too low: noise returns | med | low | Four observed prompts are in T-001-1; the audit re-runs them. |
| Attribute change breaks a reader of the hook output | low | low | Documented under Changed; element name and body contract unchanged; no reader found in the repository (audit greps for `confidence=`). |
| Hint latency regresses from the extra call | low | med | No second search: the gate reuses the ranked list; budget in section 11. |
| PRD larger than phase 3.1 allows | low | low | Scope is one function and one config key. |

## 16. Open questions
- Q1: Default value of `guess_min`. Options: a fixed number taken from the score distribution on the
  real vault (proposed: the value that rejects all four observed prompts and keeps the name-hit case),
  or a relative value. Decided by: Mesut, after the measurement in Q3. Measured 2026-12-01 on the real
  vault (about 500 notes) with synthetic prompts of the observed shapes: name-free prompts that clear the
  2x margin scored at most 49.5; prompts about a project scored 108 to 131. Proposed default: 60
  (`GUESS_MIN`), shipped as the default until Mesut confirms it.
- Q2: Full disable of guesses. Options: (a) accept the name rule as always on, (b) add `guess off`
  under `autorecall`. Decided by: Mesut. **Decided 2026-11-30 (Mesut): (b) add `guess off` under `autorecall`.**
- Q3: How the four observed prompts are reproduced without storing the real prompts. Options: (a)
  synthetic prompts of the same shape (proposed, in this PRD), (b) anonymised pairs in the eval set of
  PRD-055. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q4: Should `route_project` also match aliases from the project card? The card format has no alias
  field today. Options: add an `aliases` line to `_card.md` (schema-visible, needs a decision in
  PRD-005 or PRD-010), or match names only. Decided by: Mesut. **Decided 2026-11-30 (Mesut): match names only; aliases need a PRD-010 field first.**

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.2 | The T-001-7 snapshot passed against the pre-PRD-001 recall output, then was re-taken after PRD-002, which changes recall pointers by design (two fixture prompts lose one pointer each); `whose` output is unchanged | Claude Opus 5.5 (build) |
| 2026-12-01 | 1.1 | In progress: gate built (`project_scores`, `guess_gate`, `autorecall --guess-min/--guess/--json`), T-001-1 to T-001-14 green on macOS arm64; golden snapshots in `tests/golden/001/` taken before the change; ADR 0058 proposed; Q1 measured, default 60 proposed. T-001-9 compares the engine's static import set with the snapshot and checks that a real hint run loads only standard-library modules, because `-X importtime` lists differ between Python versions and platforms. Hint p50 warm on a 500-note copy: 0.195 s before and after | Claude Opus 5.5 (build) |
| 2026-12-01 | 1.0 | Approved by Mesut. Questions in section 16 that wait for a measurement, spike or phase start stay open and are decided when that point comes | Mesut (approval) |
| 2026-11-30 | 0.2 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft from plan item 1 | Claude (drafted for Mesut) |
