---
id: "055"
title: "Eval"
status: approved
version: "4.0-alpha"
phase: "P0"
owner: "Mesut"
created: 2026-11-27
updated: 2026-12-01
depends_on: ["000", "010", "011"]
adrs: ["0003", "0004", "0005"]
---

# PRD-055: Eval

## 1. Summary
PRD-055 adds `humona eval`, a command that measures how well auto-recall and the project guess pick the
right memory for a prompt, on a fixed prompt set, with the same code path the Claude Code hook uses. The
prompt set has two parts: a synthetic public set in the repository (`tests/eval/`), and a real set in the
private vault (`memory/private/eval/`, gitignored, never published). The metrics are precision@k,
recall@k, false-injection rate, project-guess precision, false-guess rate and tokens injected. The baseline
is humona 3.0.1 measured on the same sets, and the phase gate is: no phase may lower precision@k against the
last release (with recall@k and false-injection rate checked alongside, section 9.4). The real set starts with
the four prompts of 2026-11-27 that produced a wrong project guess. Success is measured by a recorded 3.0.1
baseline on both sets, a gate that fails on a planted regression, and the phase audit of P0 citing the
numbers with their denominators.

## 2. Problem
Observed on 2026-11-27 (memory note `plan-2026-11-27-real-use-fixes`, items 1 and 2):

- Four prompts of one desktop-cleanup session each produced a project guess for an unrelated project at
  66 to 67 per cent confidence. All four guesses were wrong. Cause: `route_project` reports a share, not
  evidence (`engine/humona.py:2635`, and the guess gate in `cmd_hint`, line 2719).
- Auto-recall injected pointers that did not match the prompt. Examples recorded in the same plan: four
  notes, each shown for a prompt it did not answer. The cause is a single shared rare word counting as a match
  (`cmd_hint`, the `shared & rare` test).

There is no number for any of this. The design (section 2) names the learning gap as "no feedback loop", and
PRD-000 section 9.6 requires that every phase gate compares eval precision with the previous release. With no
measurement, that comparison cannot be made, and a change to the hint gate (PRD-001, PRD-002 in 3.1) cannot be
shown to help or hurt. The next measurement that can be made is the 3.0.1 baseline (section 9.5).

## 3. Goals
- G1: Precision, recall, false-injection and project-guess quality of 3.0.1 are measured and recorded, with denominators, before P1 starts.
- G2: Any engine (3.x Python, the 4.0 Rust core) is measured with the same command and the same sets.
- G3: Real prompts never leave the private vault; the repository holds only synthetic prompts.
- G4: The phase gate is a yes or no answer from a command, not a judgment.
- G5: The measured path is the shipped path: the same selection and guess code the hook calls.
- G6: The result is reproducible: same engine, same vault copy and same set version give the same numbers.

## 4. Non-goals
- A relevance judgment by a model (LLM judge). Labels are written by a person and stored with the set.
- Learning or utility scoring. Owned by PRD-050 and PRD-054. Eval measures; it does not change ranking.
- Latency. Owned by PRD-020 (hint p95 under 30 ms) and `tests/perf`.
- Answer quality of the model that receives the injected notes. Eval measures what is injected, not what the model does with it.
- Coverage of every memory layer or every language. The public set is synthetic; section 9.2 lists what it covers.
- A public leaderboard or a published real-data number. Real-set numbers appear in the phase audit as aggregates only (R-055-15).

## 5. Users and real scenarios
Users are the maintainer running a gate, the auditor of each phase, and a contributor who changes `cmd_hint`,
`route_project` or `search_docs`.

- Given the 3.0.1 engine and the synthetic vault, when `humona eval --json` runs twice, then both outputs are byte-identical and equal `tests/eval/baseline/3.0.1.json` (R-055-8, T-055-5).
- Given a change to the project-guess gate (PRD-001), when `humona eval --compare tests/eval/baseline/3.0.1.json` runs on the four real prompts, then the false-guess count for those prompts is 0 and precision@k is not lower than the baseline, or the command exits 1 and the change does not merge (R-055-6).
- Given a candidate that injects less and so raises precision by silence, when the gate runs, then recall@k or the false-injection check fails it (section 9.4).

## 6. Requirements
- R-055-1 (MUST): `humona eval` copies the vault to a temporary directory and runs there. The source vault is not written: no note, no `recall_count`, no index cache under the vault. A test proves it by hashing the source before and after.
- R-055-2 (MUST): The output reports these metrics, each with its numerator and denominator: precision@k, recall@k, false-injection rate, project-guess precision, false-guess rate, and mean tokens injected. Definitions are in section 9.3.
- R-055-3 (MUST): The public set is committed under `tests/eval/cases/` with `source: synthetic` on every case. The real set lives only in `<vault>/memory/private/eval/` (gitignored, `.gitignore:2`). `humona eval` refuses a case file under `tests/` that is not marked synthetic, and refuses a real-set file outside `private/`.
- R-055-4 (MUST): Every case has a label: a list of expected relevant note stems (possibly empty, meaning noise), an expected project (a project id, or `none`), and the working project (the cwd project). A case without a label is an error: the command exits 2, names the case id, and writes no partial result.
- R-055-5 (MUST): The 3.0.1 baseline is recorded on both sets: `tests/eval/baseline/3.0.1.json` (synthetic, numbers and case ids only) and, for the real set, a file in `private/eval/` with the same structure. Only the aggregate numbers of the real baseline are copied into a phase audit.
- R-055-6 (MUST): `humona eval --compare FILE` exits 0 when, for every reported configuration (section 9.6): precision@k is not lower than the baseline, recall@k is not lower, false-injection rate is not higher, and false-guess rate is not higher. Comparison is to three decimal places, and equal passes. Otherwise it exits 1 and prints the failing metric, both values and both denominators.
- R-055-7 (MUST): The JSON object has the keys of section 7.1. Default output contains no prompt text and no note body. Prompt text is printed only with `--show-private`, to stdout; eval never writes prompt text to a file. Private case rows carry counts and case ids only, never note stems.
- R-055-8 (MUST): The run is deterministic: two runs with the same engine, the same vault copy, the same set version and the same `--k` produce byte-identical JSON. Each case runs with a fresh state directory, so no case affects another.
- R-055-9 (MUST): The four real prompts of 2026-11-27 (section 9.2) are in the real set with labels: expected project `none` (no guess) and the stems the plan names as wrong. On the 3.0.1 baseline they produce four false guesses, which is recorded as the baseline value, not hidden.
- R-055-10 (MUST): The semantic layer is reported as a separate configuration. When the embedding daemon is not running, the output says `"semantic": "not_measured"` and does not print zero. When it runs, keyword-only and keyword-plus-semantic are reported separately, and the gate checks each configuration present in the baseline.
- R-055-11 (SHOULD): The public set has at least 100 prompts across the three scopes (project `alpha`, project `beta`, `global`) and all noise classes of section 9.2. The real set has at least 30 prompts before the P1 gate. Written reason for the current state: the real set has four prompts; every metric prints its denominator, so a small set is visible in every output.
- R-055-12 (MUST): Eval sends nothing to a network endpoint. It never calls the LLM provider, and a test runs it with the provider URL set to a closed local port and confirms no connection is attempted.
- R-055-13 (MUST): Eval calls the same selection and guess functions as the hook (`cmd_hint` logic, `search_docs`, `route_project`), not a copy. A test changes a threshold in a copy of the engine and shows the eval numbers change.
- R-055-14 (MAY): `--engine PATH` measures an engine binary or a directory holding an older engine (as PRD-011 R-011-17), so the 3.0.1 baseline and any later one come from the same command.
- R-055-15 (MUST): A phase audit (`docs/audit/phase-<n>.md`) cites the eval numbers as aggregates only: counts, denominators and metric values, with the set version and sha256. No prompt text and no note stem from the real set appears in any public file (PRD-000 Q16).

## 7. Surfaces
### 7.1 CLI command and JSON output
```text
humona eval [--set synthetic|private|all] [--k N] [--json] [--show-private]
            [--engine PATH] [--compare FILE] [--out FILE]
```
- `--set` default `all`. `--k` default 2 (the hook injects at most two fresh pointers per prompt: `fresh_hits[:2]` in `cmd_hint`).
- `--out` writes the JSON to FILE. It refuses a path inside the repository unless the run used only the synthetic set.
- Exit codes: 0 run complete (and gate passed when `--compare` is given); 1 gate failed; 2 usage or invalid case label. Matches the convention in `docs/spec/README.md` (0 ok, 1 findings or failure, 2 usage).
- Human output: one table per set with the metrics and denominators. Wording is not a compatibility promise.

```json
{
  "humona": "3.0.1",
  "command": "eval",
  "engine": "3.0.1",
  "k": 2,
  "sets": {
    "synthetic": { "version": "syn-1", "sha256": "<hex>", "prompts": 0, "scopes": ["alpha", "beta", "global"] },
    "private":   { "version": "priv-1", "sha256": "<hex>", "prompts": 4 }
  },
  "metrics": {
    "synthetic": {
      "keyword": {
        "precision_at_k":        { "value": 0.0, "num": 0, "den": 0 },
        "recall_at_k":           { "value": 0.0, "num": 0, "den": 0 },
        "false_injection_rate":  { "value": 0.0, "num": 0, "den": 0 },
        "project_guess_precision": { "value": 0.0, "num": 0, "den": 0 },
        "false_guess_rate":      { "value": 0.0, "num": 0, "den": 0 },
        "tokens_injected_mean":  { "value": 0.0, "den": 0 }
      },
      "semantic": "not_measured"
    },
    "private": { "keyword": { "...": "same keys" }, "semantic": "not_measured" }
  },
  "cases": [
    { "id": "s-0001", "set": "synthetic", "injected": 1, "relevant_hit": 1, "guess": null, "expected_project": "alpha", "ok": true }
  ]
}
```
The `private` block has the same metric keys. Its `cases` rows carry only `id`, `set`, `injected`, `relevant_hit`, `guess_correct` and `ok`.

### 7.2 MCP tool
Not applicable. The eval is a developer and release command. MCP clients get the same recall through `search`
and `recall` (PRD-023), which the eval does not measure. Reason: the eval measures the hook's selection, and
MCP `search` returns a different ranked list by design (`mcp_call`, `engine/humona.py:3287`).

### 7.3 Skill and slash command
Not applicable. No skill runs the eval in P0. A later skill for release checks (PRD-024) may call `humona eval --json`.

## 8. Data and spec changes
- Schema: none. Eval reads the vault layout of PRD-010 and writes nothing into it.
- New files (at implementation): `tests/eval/cases/synthetic-v1.jsonl` (public set), `tests/eval/baseline/3.0.1.json`
  (public baseline), `tests/eval/README.md` only if the set format needs explaining (a file of its own is allowed;
  it is not a report), and `<vault>/memory/private/eval/real-v1.jsonl` plus `real-baseline-3.0.1.json` (private, never
  committed).
- Case format (one JSON object per line): `id` (`s-NNNN` or `p-NNNN`), `source` (`synthetic` or `real`), `prompt`,
  `cwd_project`, `expected_project` (id or `none`), `expected_notes` (list of stems, may be empty), `class` (noise class,
  section 9.2), `note` (free text; private set only).
- Engine change: `humona eval` is a new command. `SCHEMA` stays 1. The new command adds no vault file.
- Spec or reference change: the JSON keys of section 7.1 go into the CLI and JSON reference (PRD-021).
- Migration: none.

## 9. Design notes
### 9.1 Pipeline
For each case:
1. Copy the vault to a temporary directory; create a fresh state directory and a fresh session id.
2. Build the hook event (`prompt`, `cwd`, `session_id`) for the case, as the hook receives it.
3. Run the selection and the guess through the same functions the hook calls (R-055-13).
4. Record the injected stems (the `fresh_hits`), the guess, and the payload length in characters.
5. Compare with the label. Count into the metrics of section 9.3.

Steps 2 to 4 reuse `cmd_hint` logic by calling its functions with the built event. The hook's own `emit` writes to
stdout, so eval captures the payload instead of printing it.

### 9.2 Sets
Public set `synthetic-v1` (planned 100 or more prompts):
- Scopes: project `alpha` (prompts about alpha's notes), project `beta`, and `global` (prompts about global notes). The vault is the PRD-011 fixture `tests/golden/fixtures/vault-synthetic-v1`; labels name its notes.
- Noise classes (each present, each counted): (a) short acknowledgements and one-word prompts; (b) prompts with a URL or a pasted code block only; (c) prompts that share one common word with a note but ask about something else; (d) prompts that name a project not in the vault; (e) prompts in a second language with no fixture notes in that language; (f) prompts that match a note from another project.
- Each case is written by a person with a one-line rationale in `note`. Labels are checked by a second reader before the set version is fixed.

Real set `real-v1` (private, in `memory/private/eval/`): starts with four prompts of 2026-11-27 from plan item 1, each of which produced a wrong project guess. Their descriptions are in the private plan note; the public PRD records only their classes: a folder-name prompt, a desktop-cleanup prompt, a file-name prompt and a folder-layout prompt. Their labels are `expected_project: none`. Plan item 2 names four irrelevant pointers from other sessions; those prompts were not recorded verbatim, so they are not in the set until someone recovers them (section 16, Q3).

### 9.3 Metric definitions
Let a case have injected stems `I` (at most `k`), expected relevant stems `R`, guess `g` (the project the hook would print, or none), expected project `e`, and working project `w`.

- precision@k (macro): over cases with `|I| >= 1` and a non-empty `R`: mean of `|I ∩ R| / |I|`. Denominator: number of such cases.
- recall@k (micro): `sum |I ∩ R| / sum |R|` over cases with a non-empty `R`. Denominator: `sum |R|`.
- false-injection rate: among noise cases (`R` empty), the share with `|I| >= 1`. Denominator: number of noise cases.
- project-guess precision: among cases with a guess, the share with `g == e`. Denominator: number of guesses.
- false-guess rate: among cases where `e` is `none` or `e == w`, the share with a guess. Denominator: number of such cases.
- tokens injected: mean over cases of `payload_chars / 4` (an estimate; the tokenizer is not in the stdlib). Denominator: number of cases.

Macro precision is used because a case that injects two pointers should not weigh more than one that injects one.
Cases with no injection do not count into precision; their effect appears in false-injection rate and recall.

### 9.4 The gate and why it has three checks
PRD-000 requires that no phase lower precision against the last release. Precision alone can be raised by
injecting less. The gate therefore checks four numbers against the baseline, on each configuration present in
it: precision@k not lower, recall@k not lower, false-injection rate not higher, false-guess rate not higher
(R-055-6). The first is the requirement of PRD-000; the other three keep it from being met by silence. This
is a proposed clarification of the PRD-000 wording and is recorded as Q1 (section 16).

### 9.5 Baseline
The 3.0.1 baseline is produced by the same command with `--engine` pointing at the 3.0.1 engine and a copy of the
same vault. It is run once per set version. A new set version (for example when a case is added) makes the old
baseline incomparable; the gate then needs a new 3.0.1 run on the new version before it can compare. The versions
and sha256 are printed, so a mismatch is visible.

The baseline values are not in this draft: they are the first output of the command after this PRD is approved,
because the synthetic set does not exist yet and the real set has four prompts whose verbatim text is not recorded in
the plan note (section 9.2). T-055-5 records the values when they exist.

### 9.6 Configurations
Two configurations are reported: `keyword` (the BM25 path and guess, as in 3.0.1) and `semantic` (with the daemon).
When the daemon is not running, `semantic` is `not_measured` (R-055-10). The gate compares only the configurations
present in the baseline; a release that adds one has a new baseline entry first.

### 9.7 Privacy
- The real set never leaves `memory/private/` (gitignored: `.gitignore:2`). It is not synced (design section 4, `private/`).
- Eval output is designed to be pasteable: counts, ids and metric values only, unless `--show-private` is given.
- The phase audit copies aggregates only (R-055-15).
- The public synthetic set is written by a person with synthetic content; it is checked by T-055-3.
- Eval has no network path (R-055-12).

### 9.8 Alternatives rejected
- One mixed set with real and synthetic prompts: rejected. The public repository must be able to run the gate, and the real set cannot be published.
- An LLM as judge of relevance: rejected for P0. A model judge would make the gate depend on a model version (ADR 0005 keeps the memory layer model-independent).
- Measuring with a re-implementation of the hint logic: rejected (R-055-13). A copy drifts; the eval would measure the copy.
- Only precision as the gate: rejected (section 9.4).
- Recording the real prompts in the repository encrypted: rejected for P0. It adds a key to manage, and the vault already keeps them private (ADR 0004).

### 9.9 Code locations
- `engine/humona.py:2719` `cmd_hint`: the selection and guess the eval calls; the `fresh_hits[:2]` cap; the guess threshold `top["confidence"] >= 0.6`.
- `engine/humona.py:2635` `route_project`: the guess ranking.
- `engine/humona.py:1436` `search_docs`: BM25 ranking.
- `engine/humona.py:2703` `HINT_LAYERS`, `HINT_MIN` (line 145), `HINT_COVER` (line 146), `HINT_SEM` (line 147): the thresholds a threshold-change test (T-055-13) must move.
- `engine/humona.py:3287` `mcp_call` (the MCP path that is not measured, section 7.2).

## 10. Tests
| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-055-1 | integration | R-055-1 | all four | Hash every file of a vault copy before and after `humona eval --set synthetic`; equal, including `recall_count` in every note |
| T-055-2 | unit | R-055-2 | all four | Hand-computed fixture of six cases (injections, labels, guesses, payload lengths): each metric value and denominator equals the hand value |
| T-055-3 | unit | R-055-3 | all four | A case file under `tests/` with `source: real` is refused (exit 2); a real-set file outside `private/` is refused; every line of `synthetic-v1.jsonl` has `source: synthetic` |
| T-055-4 | unit | R-055-4 | all four | A case with no `expected_project` field: exit 2, the case id is named, no output JSON is written |
| T-055-5 | golden | R-055-5 | all four | `humona eval --engine 3.0.1 --set synthetic --json` reproduces `tests/eval/baseline/3.0.1.json` byte for byte; the real-baseline file exists in the private directory with the same keys |
| T-055-6 | integration | R-055-6 | all four | Planted result files: equal metrics pass (exit 0); lower precision fails (exit 1, metric named); higher false-guess fails; less injection with lower recall fails |
| T-055-7 | unit | R-055-7 | all four | Default output contains no prompt text and no note stem of the real set (planted marker string); `--show-private` prints the prompt to stdout only; `--out` to a file in the repository with a real set is refused |
| T-055-8 | integration | R-055-8 | all four | Two runs give identical bytes of JSON; a run after a fresh state directory gives the same result as a run after a used one |
| T-055-9 | integration | R-055-9 | all four | On the 3.0.1 baseline the four real prompts give four false guesses, and the real baseline records them (the known bug is measured, not hidden) |
| T-055-10 | integration | R-055-10 | all four | With the daemon off, `semantic` is `"not_measured"` and no zero is printed; with a stub daemon on a local port, both configurations appear |
| T-055-11 | unit | R-055-11 | all four | Synthetic set: at least 100 prompts, all three scopes, all six noise classes present; real set size printed. Shortfall is a warning with exit 0, not a failure |
| T-055-12 | security | R-055-12 | all four | `humona eval` with `HUMONA_LLM_BASE_URL` set to a closed local port: completes; the port records no connection attempt; no socket is opened by the process (checked by patching `socket.socket` in a wrapper) |
| T-055-13 | integration | R-055-13 | all four | A copy of the engine with `HINT_MIN` changed: the eval keyword numbers change. The eval reads thresholds from the engine, not from a copy |
| T-055-14 | unit | R-055-15 | all four | The phase audit template contains the eval block; a generated block from a real-set run has no prompt text and no real stem (planted marker check) |
| T-055-15 | unit | R-055-14 | all four | `--engine` accepts a directory holding a copy of 3.0.1 and reports `"engine": "3.0.1"` |

Coverage (requirement to tests):
- R-055-1: T-055-1
- R-055-2: T-055-2
- R-055-3: T-055-3
- R-055-4: T-055-4
- R-055-5: T-055-5
- R-055-6: T-055-6
- R-055-7: T-055-7
- R-055-8: T-055-8, T-055-5
- R-055-9: T-055-9
- R-055-10: T-055-10
- R-055-11: T-055-11
- R-055-12: T-055-12
- R-055-13: T-055-13
- R-055-14: T-055-15
- R-055-15: T-055-14

Failure and edge cases:
- T-055-4 (missing label), T-055-3 (real prompt in a public path), T-055-6 (regression, including silence that lowers recall), T-055-12 (no network), T-055-9 (the known false guesses are reproduced).
- Edge: a case with `expected_notes` empty and `k` larger than the number of injected notes (metrics with `|I| = 0` excluded from precision, included in false-injection).
- Edge: a set with zero noise cases: false-injection rate has denominator 0 and prints `null`, not zero; the gate treats `null` as a failure to measure and exits 1.

## 11. Performance budget
| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| Eval run, synthetic set (100 prompts), Python 3.0.1 | under 60 s on Linux x64 | one warm run, wall clock | not measured; the set does not exist yet |
| Eval run, real set (4 prompts) | under 5 s | one warm run | not measured |
| Vault copy cost (R-055-1) | not a budget; recorded | size of the synthetic vault in bytes | not measured |

The budgets are proposals with no baseline. The first run after approval fixes them (section 16, Q4). The eval must
not change the hook latency budget, which is owned by PRD-020.

## 12. Security and privacy
- Threat: real prompts or note stems reach a public file through an eval output. Mitigation: default output has no prompt
  text and no real stem; `--show-private` prints only to stdout; `--out` refuses a repository path for a real run; the phase
  audit copies aggregates only (R-055-15). Test: T-055-7, T-055-14.
- Threat: real prompts are committed by mistake. Mitigation: the real set lives in `memory/private/eval/`, which is gitignored
  (`.gitignore:2`); the loader refuses a real-set file outside `private/` (R-055-3). Test: T-055-3. The public export
  (`setup/export_public.py`) is a separate question (section 16, Q2).
- Threat: the eval sends prompts to a model provider. Mitigation: the eval never calls the provider (R-055-12). Test: T-055-12.
- Threat: the eval writes into the real vault (changes `recall_count`, creates cache files). Mitigation: copy-then-run (R-055-1). Test: T-055-1.
- Stored: the public set and baseline in the repository (synthetic); the real set and its baseline in the private vault (never committed).

## 13. Rollout and migration
- Default: `humona eval` is a new command, off the hook path. It changes nothing for users.
- P0: the synthetic set, the public baseline and the private set are created and checked; the phase audit cites them.
- P1 onward: every release candidate runs `humona eval --compare` against the last release's baseline before its phase gate.
- Existing vaults: unchanged. The real set is created by the maintainer in their own vault; a new user has no real set and gets only the synthetic results.
- Rollback: remove the command and the files. No vault state depends on them.

## 14. Audit checklist
Filled in by the auditor, not the author. The author leaves the boxes empty.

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
- [ ] PASS  [ ] FAIL  The 3.0.1 baseline exists for both sets, with set version and sha256, and reproduces (T-055-5).
- [ ] PASS  [ ] FAIL  The synthetic set has no real data (T-055-3 passes; a manual read of 10 random cases finds no personal detail).
- [ ] PASS  [ ] FAIL  Every metric in the output has its denominator; no `null` is printed as zero.
- [ ] PASS  [ ] FAIL  The gate checks all four comparisons of R-055-6, not only precision.
- [ ] PASS  [ ] FAIL  The phase audit cites aggregates only, and no real prompt text or stem is in any file under docs/.
- Key mutation paths for this PRD: the copy step (remove it: T-055-1 fails), the label check (T-055-4), the
  guess call in the eval (T-055-13 changes the numbers), the gate comparison (T-055-6).

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Four real prompts are too few to show a real change | high | med | Every metric prints its denominator; R-055-11 sets 30 before P1; the synthetic set carries most of the signal |
| Precision is raised by injecting less (silence) | med | high | Section 9.4: three companion checks in the gate |
| The synthetic set is written to fit the current engine | med | high | Labels are written from the fixture's content, not from engine output; a second reader checks labels before the version is fixed |
| Set version changes invalidate the baseline and block a release | med | med | Versioned sets (section 9.5); the baseline is re-run in the same change that adds cases |
| The real set leaks into a public artifact through an audit | low | high | R-055-15, T-055-14; public-safe output by default (R-055-7) |
| The eval's selection differs from the hook because the hook gets state the eval does not | med | med | Fresh state per case, the same functions (R-055-13), and the limitation written in section 9.1: the per-session injection cap is not modelled |

## 16. Open questions
- Q1: Gate on four metrics, not only precision. This PRD adds recall, false-injection and false-guess checks to the PRD-000 rule. Options: keep the four checks (this PRD's proposal); keep precision alone. Decided by: Mesut, at approval. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q2: Public export of `tests/eval/` and of the audit files. The synthetic set is safe to publish; a phase audit is public under Q16 of PRD-000. Options: publish aggregates only (this PRD's rule); keep the audit in the private repository. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q3: Recovery of the four prompts behind plan item 2 (the irrelevant pointers). They were not recorded verbatim. Options: add the real set from the transcripts that still exist on the maintainer's machine; add new labelled prompts instead. Decided by: Mesut. **Decided 2026-11-30 (Mesut): write new labelled prompts; no private transcripts are used.**
- Q4: Performance budgets in section 11. Options: fix them after the first run (this PRD's proposal); fix them now. Decided by: Mesut, after the first run.
- Q5 (PRD-000 Q11, answered with this proposal): the 3.0.1 baseline is measured by the first run after this PRD is approved, on the synthetic set version `syn-1` and the real set version `priv-1`, and recorded with sha256 (section 9.5). The phase audit for P0 requires the baseline to exist and reproduce (T-055-5). Decided by: Mesut.
- Q6 (PRD-000 Q17, answered with this proposal): the public repository gets the synthetic set (`tests/eval/cases/synthetic-v1.jsonl`, 100 or more prompts on the PRD-011 fixture). Real prompts stay private (`memory/private/eval/`). Decided by: Mesut.
- Q7: Whether the semantic configuration must be measured in P0 or only from P2, when the daemon exists in 4.0. Options: measure keyword-only in P0 and add semantic in P2 (this PRD's proposal, and R-055-10 already allows `not_measured`); measure both in P0 with the 3.x daemon (fastembed, optional). Decided by: Mesut, at the P2 gate. **Decided 2026-11-30 (Mesut): keyword-only in P0, semantic from P2, as this PRD proposes.**
- Q8: Turn-level behaviour. The hook gives an injection cap per session (`INJECT_CAP`, 4000 characters); eval resets it per case. Options: keep per-case isolation (this PRD); add a session replay mode in P2. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.0 | Approved by Mesut. Questions in section 16 that wait for a measurement, spike or phase start stay open and are decided when that point comes | Mesut (approval) |
| 2026-11-30 | 0.2 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft: metrics, gate with three companion checks, public and private sets, baseline procedure; answers PRD-000 Q11 and Q17 as proposals | Claude (draft for Mesut) |
