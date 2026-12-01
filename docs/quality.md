# Quality system

This is the summary of the quality gates, targets and rules for humona 4.0. The full text is PRD-000
(`docs/prd/000-quality-system.md`); this page points to it and must not contradict it.

Status: draft (content from PRD-000, approved 2026-11-27). docs-lint (`tools/docs_lint.py`) and its tests
(`tests/unit/test_docs_lint.py`, T-000-1 to T-000-21) exist since 2026-12-01.
Owner: PRD-000.

## Definition of Done (per PRD)

A PRD is `done` when all of these are true. The author ticks them in the PRD changelog; the auditor
checks each one (audit checklist).

1. Every requirement test in the PRD passes on all four platforms (CI on the public repository, and a
   local run before the push).
2. The docs are updated: `docs/spec/`, the CLI/JSON, MCP and skill references where the PRD changes
   them, the `docs/README.md` index, and `CHANGELOG.md` under Unreleased.
3. An ADR with status `accepted` exists for every decision listed in section 9 of the PRD.
4. The performance budgets of the PRD are measured and met.
5. The author's private memory is updated. This is a process step in the private vault and is not a
   repository file.
6. The PRD is marked `done`. Only the audit file can mark it `audited`.

## Status lifecycles

* PRD: `draft` -> `approved` (Mesut only) -> `in-progress` (first test written) -> `done` (author ticks
  the Definition of Done) -> `audited` (audit file says PASS). A FAIL audit returns the PRD to
  `in-progress`. Re-audits go to `docs/audit/<id>-audit-2.md`, `-3.md` and so on; an audit file is never
  overwritten (Q13).
* ADR: `proposed` -> `accepted` (Mesut) or `rejected`. `accepted` -> `superseded by ADR-NNNN` or
  `deprecated`. An accepted ADR is not edited except for links and typos.
* Phase (ROADMAP): `planned` -> `docs` -> `in-progress` -> `audit` -> `done` (audit PASS and sign-off).

## Gates

* PRD gate: a fresh subagent with no build context audits the PRD against `docs/templates/audit.md`,
  with the PRD, the template and the repository at a named commit as its only inputs. The result goes to
  `docs/audit/<id>-audit.md`. Then Mesut signs. Review uses the strongest available model, recorded as
  `auditor_model` in the audit frontmatter (Q10).
* Phase gate: the same reviewer audits `docs/audit/phase-<n>.md` with the phase-only checks. The next
  phase starts only on PASS and Mesut's sign-off. ROADMAP changes only then (R-000-7).
* A FAIL with a blocker or major finding keeps the PRD or phase `in-progress`. Each fix is verified by a
  test or command named in the findings table.

## Rules and their enforcers

Every rule names the test ID or docs-lint rule that enforces it, or the audit line that checks it by
hand (R-000-14). "Audit" means a line in the audit file of the named PRD or phase.

| Rule | Enforced by |
|---|---|
| The document set of PRD-000 section 9.1 exists and `docs/README.md` links every file under `docs/` | R-000-1: T-000-10 |
| PRD frontmatter and the 17 section headings of the PRD template | R-000-2: T-000-1, T-000-11 |
| Every requirement has a test; every test names an existing requirement | R-000-3: T-000-2, T-000-3 |
| Test IDs are unique; IDs of `in-progress` PRDs exist in the test sources | R-000-4: T-000-4, T-000-5 |
| ADR headings, allowed status, date, deciders; unique numbers | R-000-5: T-000-6, T-000-11 |
| A PRD is `audited` only with a PASS audit file and both sign-off lines | R-000-6: T-000-7, T-000-8 |
| A phase is `in-progress` only after the previous phase audit is PASS | R-000-7: T-000-9 |
| The eight test directories exist; test files lie in them (3.x allowlist) | R-000-8: T-000-12 |
| CI runs on four platforms in the public repository; no workflow in the private tree | R-000-9: T-000-13 |
| An undecided audit checklist line counts as FAIL | R-000-10: T-000-19 |
| The release steps of `docs/release.md` are complete and in order | R-000-11: T-000-20 |
| docs-lint runs before every push and in the suite; it stays inside its time budget | R-000-12: T-000-18; the push step is an audit line in the phase audit |
| Coverage and mutation numbers are marked as proposals | R-000-13: T-000-21 |
| Every rule in this file names an enforcer | R-000-14: T-000-17; this file's own check, audit line in PRD-000 section 14 |
| `docs/audit/README.md` has one row per audit file, with matching status | R-000-15: T-000-16 |
| Secret-shaped strings in `docs/` and fixtures are reported by position, never by value | R-000-16: T-000-15 |
| The public export has no `memory/`, no `private/` and no eval file built from real prompts | R-000-17: T-000-14 |
| The lint never follows a symlink out of the repository | PRD-000 section 12: fixture in T-000-12 |
| The Definition of Done is checked for every PRD | audit line: PRD audit checklist, section 2.1 of `docs/templates/audit.md` |

## Targets (proposals, not confirmed)

These numbers are proposals under R-000-13. Each becomes a target only when Mesut confirms it in an ADR
or a PRD changelog entry. None has a measured baseline yet.

PROPOSAL, not confirmed (Q8):
* Rust line coverage: 80% for the workspace; 90% for vault I/O, path containment, permission checks and
  secret redaction.
* cargo-mutants on the same four module groups: at least 80% of mutants killed. Every surviving mutant
  is listed in the audit mutation table with a reason.
* Python 3.x: no coverage target. The mutation check at audit is manual (remove the feature, see tests
  fail).
* Eval: precision not below the last release, on the same prompt set. The first 4.0 baseline is the 3.0.1
  measurement (Q11).

Performance budgets that are already decided:
* docs-lint wall time on this repository: under 2 s (10 runs, p95, each platform) (PRD-000 section 11).
* Hook p95 under 30 ms and `humona hint` p95 under 30 ms at P1 (design section 14).

## Tooling

See `docs/testing.md` for the stage-by-stage tool list and the platform matrix. Tooling is dev-only; the
engine shipped to users is the Rust binary (4.0) and stdlib-only Python (3.x).
