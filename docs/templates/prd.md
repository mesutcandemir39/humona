---
id: "NNN"                      # three digits, quoted so YAML keeps the leading zero; from the list in design section 18
title: ""                      # short noun phrase, e.g. "Recall relevance and recall log"
status: draft                  # draft | approved | in-progress | done | audited
version: ""                    # target release, e.g. "3.1.0" or "4.0.0-alpha.1"
phase: ""                      # ROADMAP phase, e.g. "3.1", "P0", "P2"
owner: ""                      # the person accountable for the PRD
created: YYYY-MM-DD
updated: YYYY-MM-DD
depends_on: []                 # PRD ids this one needs first, e.g. ["010", "011"]
adrs: []                       # ADR numbers that record decisions made here, e.g. ["0001", "0006"]
---
<!--
HOW TO USE THIS TEMPLATE
- Copy this file to docs/prd/NNN-<name>.md. Do not edit the template itself.
- Keep every heading, in this order, even when a section says "Not applicable" (write why).
- Requirement ids: R-<id>-<n>. Test ids: T-<id>-<n>. <id> is the PRD id, e.g. R-021-4, T-021-4.
- Keywords MUST, SHOULD, MAY follow RFC 2119. MUST = release blocker. SHOULD = needs a written
  reason to skip. MAY = optional.
- Status moves draft -> approved (Mesut) -> in-progress -> done (author claims it) -> audited
  (the audit file says PASS). "Done" is a claim until the audit passes; never set audited yourself.
- No code before the PRD is approved (design section 18).
-->

# PRD-NNN: <title>

## 1. Summary
<!--
Three to five sentences. What changes for the user, which surfaces change, which phase it belongs
to, and the one measurable result that means it worked. No marketing language.
-->

## 2. Problem
<!--
What is wrong today, with real observed evidence: a command output, a measured number, a file
path with line, a note id, an issue, a failed scenario from the real vault. Name the evidence
source and the date measured. "Users would like" is not evidence. If there is no evidence yet,
say so and list the measurement that will produce it under Open questions.
-->

## 3. Goals
<!--
Numbered outcomes that can be checked. Each goal should map to at least one requirement.
- G1: ...
-->

## 4. Non-goals
<!--
Things a reader could reasonably expect that this PRD deliberately does not do. Name the PRD
that owns each one, if any. This is the main guard against scope creep at audit time.
-->

## 5. Users and real scenarios
<!--
Who uses it: the maintainer, a Claude Code user, a user of another harness, an MCP client, a
script that parses --json. Then 2-4 concrete scenarios written as "Given <state>, when <action>,
then <observable result>", taken from real use where possible.
-->

## 6. Requirements
<!--
One line per requirement. Numbered R-<id>-<n>. Keep each requirement testable: a reviewer must
be able to say pass or fail without asking the author. Every MUST and SHOULD needs at least one
test in section 10.
-->
- R-NNN-1 (MUST): ...
- R-NNN-2 (SHOULD): ...
- R-NNN-3 (MAY): ...

## 7. Surfaces
<!--
Every feature has three equal surfaces (design section 6). Fill all three, or write "Not
applicable" with the reason. The app is optional, so no surface may exist only in the app.
-->
### 7.1 CLI command and JSON output
<!--
Command, flags, exit codes, human output (wording is not a compatibility promise), and the
--json shape. Any change to --json shape is a MAJOR change under VERSIONING.md unless the
field is new and additive.
-->
```text
humona <command> [flags]        # exit 0 on success, documented non-zero codes otherwise
```
```json
{ "schema": 1, "...": "..." }
```

### 7.2 MCP tool
<!--
Tool name, input schema, output schema, error shape, and whether it is read-only. Name the
docs/spec/ reference entry that will document it.
-->
- name: `<tool_name>`; read-only: yes | no; input: ...; output: ...

### 7.3 Skill and slash command
<!--
Skill name (installed to ~/.claude/skills and rendered for other harnesses), slash command, and
what the AI does through the CLI or MCP. The skill never does work the CLI or MCP cannot do.
-->
- skill: `<skill-name>`; slash command: `/<name>`; calls: ...

## 8. Data and spec changes
<!--
Vault schema impact (SCHEMA in the engine, memory/.humona-schema.json), new or changed
frontmatter fields, index or SQLite table changes, Memory Spec v1 clauses added or changed
(docs/spec/), and the migration that goes with them. "None" is an acceptable answer and must be
stated explicitly.
-->

## 9. Design notes
<!--
The chosen approach in prose and short diagrams, the alternatives rejected and why (link the ADR
for anything that is a decision), and the code locations it touches (path:line). Keep it short.
-->

## 10. Tests
<!--
Every requirement in section 6 appears in at least one row. Every row names a requirement.
Test ids are T-<id>-<n> and must be unique across the repo, so `grep T-<id>-` finds the whole
PRD. Types: unit | integration | golden | conformance | eval | perf | security | migration.
Platforms: M-x64, M-arm64, W-x64, L-x64 (all four unless the row says why not).
Also add tests for failure and edge cases, and for every security case in section 12.
-->
| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-NNN-1 | unit | R-NNN-1 | all four | ... |
| T-NNN-2 | integration | R-NNN-2 | all four | ... |
| T-NNN-3 | golden | R-NNN-1 | all four | ... |

Failure and edge cases:
- T-NNN-n: ...

## 11. Performance budget
<!--
Numbers, not adjectives. Measure what the user feels. Name the benchmark file (tests/perf/) and
the measurement method (warm or cold, number of runs, percentile). Budgets are checked by the
audit on all four platforms. If a budget is not met, the PRD is not done.
-->
| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| e.g. hook p95 | < 30 ms | 200 warm runs, p95 | ... |

## 12. Security and privacy
<!--
Threats this feature touches: secret leakage into notes or logs, path escape out of the vault,
permission modes, sync sending private data, prompt injection through recalled notes. For each:
the mitigation and the test id that proves it (tests/security/ or tests/conformance/). Name what
is stored, where, and for how long. Secrets never go into the vault.
-->
- Threat: ... Mitigation: ... Test: T-NNN-n

## 13. Rollout and migration
<!--
How it reaches users: default on or off, feature flag or config key, release channel, what an
existing vault sees on first run, rollback path, and the migration step (tests/migration/).
Rollback must restore settings.json byte-identical where hooks change (design section 13).
-->

## 14. Audit checklist
<!--
Filled in by the auditor, not the author. The author leaves the boxes empty. The full set of
generic criteria is in docs/templates/audit.md; this section adds the criteria specific to this
PRD. A FAIL on any line means the PRD is not audited.
-->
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
- Key mutation paths for this PRD: ...

## 15. Risks
<!--
Risk, likelihood (low/med/high), impact (low/med/high), and mitigation. Include the risk that the
PRD is larger than its phase allows.
-->
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| ... | ... | ... | ... |

## 16. Open questions
<!--
Anything not decided. Do not invent answers here: write the question, the options, and who
decides. Close a question by moving the answer into the body and recording it in section 17.
-->
- Q1: ... Options: ... Decided by: ...

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| YYYY-MM-DD | 0.1 | First draft | ... |
