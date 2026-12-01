---
id: "000"
title: "Quality system"
status: in-progress
version: "4.0 pre-work (no release)"
phase: "pre-P0 (docs first)"
owner: Mesut
created: 2026-11-27
updated: 2026-12-01
depends_on: []
adrs: []
---

# PRD-000: Quality system

## 1. Summary
PRD-000 defines how every later PRD, ADR and audit is written, tested, audited and released for
humona 4.0. It sets the document set and where each document lives, the PRD, ADR and audit
lifecycles, the numbering, the test layout and ID convention, the Definition of Done, the two audit
gates (per PRD and per phase), the CI matrix on the public repository, the tooling per stage,
coverage and mutation targets, and the release checklist. It adds a small stdlib docs-lint script
that enforces the mechanical rules. Success is measured by the lint and its 21 tests passing on
four platforms, and by this PRD itself receiving a PASS audit from a fresh reviewer before any
other PRD is started.

## 2. Problem
Observed on 2026-11-27 in the 3.0.1 working tree (the maintainer's private engine checkout):

- The test suite is one file, `tests/test_humona.py`, with 121 test functions. It is run by hand
  (`python3 tests/test_humona.py`, about 95 s according to `memory/projects/humona/_card.md`). The
  private repository has no CI. Nothing enforces a run before a push except the maintainer.
- The working docs disagree with the code. `CLAUDE.md` says "49 stdlib tests, ~30 s", while the
  suite has 121 test functions. `VERSIONING.md` shows examples at 2.x, while `engine/humona.py:28`
  says `VERSION = "3.0.1"`.
- The vault schema file is named inconsistently. `design-2026-11-27-rust-app.md` (section 4) and
  `VERSIONING.md` say `memory/.brain-schema.json`. The engine writes `memory/.humona-schema.json`
  (`engine/humona.py:132`) and reads the legacy name only (`engine/humona.py:133`).
- Health baseline (design section 2, measured 2026-11-27): `humona doctor` 27/27, 1 broken link,
  43 orphan long-term notes (27% never recalled), 121 unpromoted short-term notes, 195 archived.
  These are real memory-quality problems, and they need the same discipline as the code.
- The 4.0 plan (design section 18) has 32 planned PRDs and 12 ADRs, and each one needs an audit
  (design section 19). No template, lint, audit record or CI rule exists yet, so the first PRDs
  would each invent their own format.

## 3. Goals
- G1: One PRD template, one ADR template and one audit template are used by every document in
  the 4.0 plan, and the docs-lint script checks them.
- G2: Every requirement has at least one test, and every test traces back to a requirement.
- G3: A phase starts only after its audit is PASS and Mesut has signed off.
- G4: The test layout, CI matrix, tooling, coverage and mutation targets, and release steps are
  written down once (`docs/quality.md`, `docs/testing.md`, `docs/release.md`), and the repository
  matches them.

## 4. Non-goals
- Product behaviour of any feature. Owned by PRD-001 to PRD-091.
- Rewriting the 3.x tests. Owned by PRD-011 (golden tests). Moving `tests/test_humona.py` into the
  new layout is an open question (Q6).
- Code signing and notarisation. Deferred by design decision 12 (unsigned builds for now); revisit
  before PRD-091.
- CI for the private repository. Explicitly none (design section 19 and `CLAUDE.md`).
- The user-facing documentation structure (Diataxis). No PRD owns it yet (Q15).
- Replacing human review. The audit is an additional gate, and Mesut's sign-off is still required.

## 5. Users and real scenarios
Users: Mesut (maintainer and final signer); the independent reviewer (a fresh subagent with no build
context); contributors on the public repository; evaluators who read `docs/quality.md` before trusting
a release.

- S1: Given PRD-021 is drafted, when its author runs `python3 tools/docs_lint.py`, then a missing
  section, a requirement without a test id, or a test id with no requirement is reported with file
  and line before any review starts.
- S2: Given PRD-021 is marked `done`, when the reviewer audits it, then `docs/audit/021-audit.md`
  is written, and the PRD status becomes `audited` only if that file says `PASS`.
- S3: Given a contributor opens a pull request on the public repository, when CI runs, then the
  suite runs on macOS x64, macOS arm64, Windows x64 and Linux x64, and the result is visible on the
  pull request.
- S4: Given every PRD in phase P1 is audited and the phase audit is PASS, when Mesut signs off, then
  ROADMAP may mark P1 done and P2 in progress. Before that, lint rejects a P2 start.

## 6. Requirements
- R-000-1 (MUST): The document set in section 9.1 exists at the listed paths, and `docs/README.md`
  links every file under `docs/`.
- R-000-2 (MUST): Every file in `docs/prd/` has the frontmatter keys of `docs/templates/prd.md` with
  allowed values, and all 17 section headings of that template in the same order.
- R-000-3 (MUST): Every requirement `R-<id>-<n>` declared in a PRD appears in that PRD's section 10
  through at least one test ID, and every test ID in section 10 names a requirement that exists in
  the same PRD.
- R-000-4 (MUST): Test IDs `T-<id>-<n>` are unique across all PRDs. For a PRD with status
  `in-progress` or later, every listed test ID is found as `T_<id>_<n>` or `T-<id>-<n>` in the test
  sources.
- R-000-5 (MUST): Every file in `docs/adr/` has the MADR 4.0 headings of `docs/templates/adr.md`, a
  status from the allowed list, a date and deciders. ADR numbers are unique.
- R-000-6 (MUST): A PRD has status `audited` if and only if `docs/audit/<id>-audit.md` exists with
  `result: PASS` and both sign-off lines are filled.
- R-000-7 (MUST): A phase is marked `in-progress` in ROADMAP only after the previous phase's audit
  file (`docs/audit/phase-<n>.md`) has `result: PASS` and Mesut's sign-off is filled.
- R-000-8 (MUST): The test directories `tests/unit`, `tests/integration`, `tests/golden`,
  `tests/conformance`, `tests/eval`, `tests/perf`, `tests/security` and `tests/migration` exist, and
  every test file lies in one of them, except the files on the allowlist in section 9.4 (the 3.x
  suite, until PRD-011 moves it).
- R-000-9 (MUST): The public repository's CI workflow runs the suite on macOS x64, macOS arm64,
  Windows x64 and Linux x64. The private repository contains no `.github/workflows/` directory.
- R-000-10 (MUST): Every audit file lists every line of its checklist as PASS or FAIL. An undecided
  line counts as FAIL. The Definition of Done (section 9.5) is the list that the PRD audit checks.
- R-000-11 (MUST): `docs/release.md` contains the release steps of section 9.10 in order, including
  SemVer, Keep a Changelog, SBOM (CycloneDX), SLSA provenance, OpenSSF Scorecard, the unsigned-build
  statement and the release.json update.
- R-000-12 (SHOULD): docs-lint runs before every push (documented in `docs/contributing-dev.md`) and
  as part of the test suite, and it stays inside the budget in section 11.
- R-000-13 (SHOULD): Coverage and mutation targets in `docs/quality.md` are marked as proposals until
  Mesut confirms them in an ADR or a PRD changelog entry.
- R-000-14 (MUST): Every rule in `docs/quality.md` names either the test ID or the docs-lint rule
  that enforces it, or the audit line that checks it by hand.
- R-000-15 (MUST): `docs/audit/README.md` has one row for every audit file, and the status in each row
  matches the status of the PRD or phase it audits.
- R-000-16 (SHOULD): docs-lint reports secret-shaped strings in `docs/` and in test fixtures, and it
  never prints the matched value, only its position.
- R-000-17 (MUST): The public export made by `setup/export_public.py` contains no `memory/` tree, no
  `private/` tree and no eval file built from real prompts.

## 7. Surfaces
### 7.1 CLI command and JSON output
This PRD adds no user-facing command. Developer command, run from the repository root:

```text
python3 tools/docs_lint.py [--json]     # exit 0: no findings; 1: findings; 2: usage error
```

`--json` output (rule ids are the requirement ids of this PRD, so a finding points at the requirement
it breaks):

```json
{ "ok": false,
  "findings": [ { "rule": "R-000-2", "path": "docs/prd/021-example.md", "line": 1,
                  "message": "missing section 11 'Performance budget'" } ] }
```

Human output wording may change. The JSON keys above are stable within 4.0.

### 7.2 MCP tool
Not applicable. Developer tooling only; the MCP surface does not expose the docs lint.

### 7.3 Skill and slash command
Not applicable. No skill in this PRD. A later skill for the audit could be proposed under PRD-024
after its approval.

## 8. Data and spec changes
- Vault schema: none. `SCHEMA` stays 1, and `memory/.humona-schema.json` is unchanged.
- Memory Spec v1: none (PRD-010 owns it).
- Repository: new files `docs/` tree (section 9.1), `tools/docs_lint.py`, `tests/unit/test_docs_lint.py`
  with its fixtures under `tests/unit/fixtures/docs_lint/`, and the CI workflow under
  `setup/github/` (shipped to the public repository by the export).
- Existing root files (`README.md`, `ROADMAP.md`, `CHANGELOG.md`, `VERSIONING.md`, `SECURITY.md`) are
  not changed by this PRD. Stale statements in them are listed in section 16 (Q1, Q2).

## 9. Design notes

### 9.1 Document set
| Path | Purpose | Written by |
|---|---|---|
| `docs/README.md` | index of all docs and how they relate | PRD-000 (before the ADRs) |
| `ROADMAP.md` (root, existing) | versions and phases; each phase lists its PRDs, status and audit | PRD-000 adds 4.0 sections (Q2) |
| `docs/prd/NNN-<name>.md` | one PRD per feature or part | the author of each PRD, from `docs/templates/prd.md` |
| `docs/adr/NNNN-<decision>.md` | one ADR per decision, MADR 4.0 | the author, from `docs/templates/adr.md` |
| `docs/spec/` | Memory Spec v1, MCP tool reference, CLI/JSON reference, proxy API | PRD-010, 023, 021, 031 |
| `docs/architecture.md` | diagram and components | stub in PRD-000; content by PRD-020 |
| `docs/testing.md` | test layout, IDs, platform matrix, eval, perf | PRD-000 (this section and 9.4 to 9.9) |
| `docs/security.md` | threat model, secrets, encryption | stub in PRD-000; content by PRD-011 and PRD-041 |
| `docs/release.md` | release checklist (section 9.10) | PRD-000 |
| `docs/contributing-dev.md` | how to develop and run the suite locally | stub in PRD-000; content by PRD-011 |
| `docs/quality.md` | summary of the gates, targets and rules | PRD-000 |
| `docs/audit/` | one audit file per PRD and per phase, plus `README.md` index | the auditor; index by PRD-000 |
| `docs/templates/` | `prd.md`, `adr.md`, `audit.md` | PRD-000 |
| `CHANGELOG.md` (root, existing) | Keep a Changelog, one section per version | every PRD adds its entry under Unreleased |
| `SECURITY.md` (root, existing) | how to report a vulnerability | unchanged; `docs/security.md` is the threat model, not the reporting process |

Stub files are created with their headings and an owner line, so the doc-set rule (R-000-1) can be
checked from the first day.

### 9.2 Lifecycles

PRD status: `draft` -> `approved` (Mesut only) -> `in-progress` (first test written) -> `done` (author
ticks the Definition of Done) -> `audited` (audit file says PASS). A FAIL audit sends the PRD back to
`in-progress`. Re-audits go into `docs/audit/<id>-audit-2.md`, `-3.md` and so on; an audit file is
never overwritten (Q13).

ADR status: `proposed` -> `accepted` (Mesut) or `rejected`. `accepted` -> `superseded by ADR-NNNN` or
`deprecated`. An accepted ADR is not edited, except for links and typos; a change of decision is a new
ADR.

Phase status (ROADMAP): `planned` -> `docs` (PRDs drafted and approved) -> `in-progress` -> `audit`
(phase audit running) -> `done` (audit PASS and sign-off). A phase is `in-progress` only after the
previous phase is `done` (R-000-7).

### 9.3 Numbering
- PRD ids: the list in design section 18. This PRD is 000. Ids are three digits and are never
  reused. Planned ids: 001-005, 010-011, 020-024, 030-032, 040-042, 050-055, 060-062, 070-071, 080,
  090-091.
- ADR numbers: four digits. Proposed mapping: 0001 Rust core, 0002 Tauri, 0003 tantivy + SQLite,
  0004 files as truth, 0005 MCP as the universal surface, 0006 Apache-2.0, 0007 core/ in the humona
  repository, 0008 app after the chat path, 0009 unsigned builds, 0010 English Soul files, 0011 default
  sync is a local backup, 0012 internal model is the user's AI session. New ADRs take the next free
  number. Proposed additions: 0013 test and quality tooling, 0014 public CI matrix and release supply
  chain (Q14).
- Requirement ids `R-<id>-<n>` and test ids `T-<id>-<n>` count from 1 inside each PRD.

### 9.4 Test layout
| Directory | Contents | Tool | Used from |
|---|---|---|---|
| `tests/unit` | pure functions; docs-lint tests | stdlib runner (3.x); cargo unit tests stay in their crate (Q6) | PRD-011 onward |
| `tests/integration` | CLI against a throwaway vault (`HUMONA_VAULT`, `HUMONA_STATE`, `BRAIN_CC_PROJECTS`, as the 3.x suite does) | stdlib runner; `assert_cmd`-style tests in Rust | PRD-021 |
| `tests/golden` | 3.x behaviour snapshots; insta snapshots in Rust | stdlib runner; insta | PRD-011 |
| `tests/conformance` | Memory Spec v1 and every harness adapter; same eval prompts give the same recalled notes | stdlib runner; Rust test binary | PRD-010, 030 |
| `tests/eval` | recall precision on prompts; real prompts stay private (section 12) | stdlib runner | PRD-055 |
| `tests/perf` | budgets in section 11 | criterion (Rust); timed scripts (3.x) | PRD-020, 021 |
| `tests/security` | secrets never leave, path escape refused, permission modes | stdlib runner; proptest in Rust | PRD-071 and every PRD with a security case |
| `tests/migration` | 3.x -> 4.0 on a vault copy, rollback | stdlib runner | PRD-090 |

Allowlist for R-000-8 until PRD-011: `tests/test_humona.py`.

Test ID convention: each test carries its ID in its name and its comment. Python:
`def test_T000_7_audited_needs_pass(...)` with a comment `# T-000-7`. Rust: `fn t021_4_...` with
`// T-021-4`. docs-lint finds IDs by the pattern `T[-_]<id>[-_]<n>` in test sources (R-000-4).

### 9.5 Definition of Done (per PRD)
A PRD is `done` when all of these are true. The author ticks them in the PRD changelog. The auditor
checks each one (audit section 2.1).
1. Every requirement test in section 10 passes on all four platforms (CI on the public repository,
   and a local run on the maintainer's machine before the push).
2. The docs are updated: `docs/spec/` and the CLI/JSON, MCP and skill references where the PRD
   changes them, `docs/README.md` index, `CHANGELOG.md` under Unreleased.
3. An ADR, status `accepted`, exists for every decision listed in section 9 of the PRD.
4. Section 11 budgets are measured and met.
5. The author's private memory is updated (`humona working`, `humona episode`). This is a process
   step in the private vault and is not a repository file.
6. The PRD is marked `done`. Only the audit file can mark it `audited`.

### 9.6 Audit gates
- PRD gate: a fresh subagent with no build context reviews the PRD against `docs/templates/audit.md`.
  Its inputs are the PRD, the audit template, and the repository at a named commit. It does not
  receive the author's session, chat, or private memory. The result goes to `docs/audit/<id>-audit.md`.
  Then Mesut signs. Drafting may use a cheaper model (Haiku); review and audit always use the
  strongest available model (Opus 5.5 at the time of writing), recorded as `auditor_model` in the
  audit frontmatter.
- Phase gate: the same reviewer audits `docs/audit/phase-<n>.md` with the phase-only checks. Next phase
  starts only on PASS and Mesut's sign-off. ROADMAP changes only then (R-000-7).
- A FAIL with a blocker or major finding means the PRD or phase stays `in-progress`. Fixes are
  verified by a test or command named in the Findings table.

### 9.7 CI matrix (public repository only)
| Platform | Runner | Runs |
|---|---|---|
| macOS x64 (Intel) | GitHub-hosted Intel macOS runner (label to confirm, Q3) | full suite |
| macOS arm64 | GitHub-hosted Apple silicon runner | full suite |
| Windows x64 | GitHub-hosted Windows runner | full suite |
| Linux x64 | GitHub-hosted Ubuntu runner | full suite, docs-lint, cargo-deny, cargo-audit, clippy, rustfmt |

The private repository has no CI (cost and design decision, `CLAUDE.md`). The maintainer runs the
suite locally before every push, on the platforms the maintainer has. The 4-platform result for a release comes
from the public repository's CI run, and the audit cites that run's link. Self-hosted runners are not
used on the public repository (Q3).

### 9.8 Tooling by stage
| Stage | Tools | Status |
|---|---|---|
| Python 3.x (now) | `python3 tests/test_humona.py`; docs-lint (stdlib only) | current suite; docs-lint new |
| Rust (from P1) | cargo-nextest, insta, proptest, cargo-mutants, criterion, clippy, rustfmt, cargo-deny, cargo-audit | from card; exact versions pinned in ADR 0013 at P1 start |
| Release | CycloneDX SBOM generator, SLSA provenance generator, OpenSSF Scorecard | to confirm (Q9) |
| Coverage | cargo-llvm-cov | not in the list in the card; proposed, to confirm (Q8) |

Tooling is dev-only. The engine shipped to users stays stdlib-only in 3.x, and in 4.0 it is the Rust
binary and nothing else.

### 9.9 Coverage and mutation targets (proposals, not confirmed)
Marked as proposals under R-000-13. Each becomes a target only when Mesut confirms it.
- Rust line coverage: 80% for the workspace; 90% for vault I/O, path containment, permission checks
  and secret redaction.
- cargo-mutants on the same four module groups: at least 80% of mutants killed. Every surviving mutant
  is listed in the audit mutation table with a reason.
- Python 3.x: no coverage target. Mutation check at audit is manual (remove the feature, see tests
  fail).
- Eval: precision not below the last release, on the same prompt set (section 9.4). The first 4.0
  baseline is the 3.0.1 measurement (Q11).

### 9.10 Release checklist (`docs/release.md`, in order)
1. Every phase in the release is audited PASS, with its sign-off. Release audit written as
   `docs/audit/release-<version>.md`.
2. Full suite green on the four platforms. The public CI run link is recorded in the audit.
3. SemVer decision per `VERSIONING.md` (MAJOR for anything that breaks a documented contract, such as
   a `--json` shape change or a vault schema older engines cannot read).
4. `CHANGELOG.md`: Keep a Changelog sections Added, Changed, Deprecated, Removed, Fixed, Security. A
   deprecation names the release that removes it (at least two minor releases later, `VERSIONING.md`).
5. `release.json`: `latest`, `min_supported` and `yanked` updated.
6. SBOM in CycloneDX format generated and attached.
7. SLSA provenance generated and attached, and verified by the verifier before the release is announced.
8. OpenSSF Scorecard run on the public repository; the score and the failing checks are recorded.
9. cargo-deny and cargo-audit clean, or each exception written down with a reason.
10. Binaries are unsigned for now. The release notes say so, and SHA-256 checksums are published with
    each artifact.
11. Tag as in `VERSIONING.md` step 6 (`git tag -s`; see Q4 on whether tags stay signed).
12. Distribution channels per PRD-091 (Homebrew, npm, pip, winget, install script).
13. After release: watch the issue tracker. A bad release goes into `yanked` and a fix ships.

## 10. Tests
Every requirement in section 6 has at least one test. Test IDs are unique. The tests are specified
here and implemented after this PRD is approved. Unless a row says otherwise, each test runs on all
four platforms, and fixtures are synthetic.

| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-000-1 | unit | R-000-2 | all four | fixture PRD without section 11 -> lint reports R-000-2 with the missing heading |
| T-000-2 | unit | R-000-3 | all four | fixture requirement R-x-2 with no test row -> lint reports R-000-3 |
| T-000-3 | unit | R-000-3 | all four | fixture test row naming R-x-9 (not declared) -> lint reports an orphan test |
| T-000-4 | unit | R-000-4 | all four | the same test id in two fixture PRDs -> lint reports a duplicate |
| T-000-5 | unit | R-000-4 | all four | fixture PRD `in-progress` whose test id is not in any test source -> lint reports it; the same PRD as `approved` -> no finding |
| T-000-6 | unit | R-000-5 | all four | fixture ADR without "Decision Outcome", with status `maybe`, and two ADRs numbered 0002 -> three findings |
| T-000-7 | unit | R-000-6 | all four | fixture PRD `audited` with no `docs/audit/<id>-audit.md` -> lint reports it (the case the design calls out) |
| T-000-8 | unit | R-000-6 | all four | audit file `result: PASS` with blank sign-off lines, or PRD `audited` with `result: FAIL` -> lint reports each |
| T-000-9 | unit | R-000-7 | all four | ROADMAP fixture with P2 `in-progress` and no `phase-1.md` PASS -> lint reports the gate |
| T-000-10 | integration | R-000-1 | all four | every path in section 9.1 exists; a file added under `docs/` and not linked from `docs/README.md` -> finding |
| T-000-11 | conformance | R-000-2, R-000-3, R-000-5 | all four | docs-lint passes on the repository's `docs/prd/000-quality-system.md` and on every ADR and audit file that exists |
| T-000-12 | integration | R-000-8 | all four | the eight directories exist; a test file outside them is reported, except the allowlisted 3.x file |
| T-000-13 | integration | R-000-9 | all four | the export contains `.github/workflows/*.yml` with the four runner labels; the private tree has no `.github/workflows/` |
| T-000-14 | security | R-000-17 | all four | export of the repository contains no `memory/`, no `private/`, and no file under `tests/eval/` marked as real prompts |
| T-000-15 | security | R-000-16 | all four | a fixture with a fake token-shaped string -> lint reports its position; the output does not contain the value |
| T-000-16 | unit | R-000-15 | all four | an audit file with no row in `docs/audit/README.md` -> finding; a row whose status differs from the PRD -> finding |
| T-000-17 | unit | R-000-14 | all four | a rule in `docs/quality.md` with neither a test id nor an audit line -> finding |
| T-000-18 | integration | R-000-12 | all four | `python3 tools/docs_lint.py` on this repository completes within the budget in section 11 (10 runs, p95) |
| T-000-19 | unit | R-000-10 | all four | an audit file with an undecided checklist line -> lint reports it, and the line counts as FAIL |
| T-000-20 | conformance | R-000-11 | all four | `docs/release.md` with the SBOM step removed -> lint reports the missing step; the complete file passes |
| T-000-21 | unit | R-000-13 | all four | a coverage or mutation number in `docs/quality.md` without the "proposal" marker -> finding |

Failure and edge cases: a PRD with no requirements (R-000-3 passes trivially, but lint warns); a
requirement id typed with a different PRD id (orphan); CRLF line endings in Windows checkouts
(headings must still match, T-000-1 runs with CRLF fixtures); a missing `docs/` directory (exit 1,
not a traceback).

Coverage of requirements: R-000-1 T-000-10; R-000-2 T-000-1, T-000-11; R-000-3 T-000-2, T-000-3,
T-000-11; R-000-4 T-000-4, T-000-5; R-000-5 T-000-6, T-000-11; R-000-6 T-000-7, T-000-8; R-000-7
T-000-9; R-000-8 T-000-12; R-000-9 T-000-13; R-000-10 T-000-19; R-000-11 T-000-20; R-000-12
T-000-18; R-000-13 T-000-21; R-000-14 T-000-17; R-000-15 T-000-16; R-000-16 T-000-15; R-000-17
T-000-14.

## 11. Performance budget
| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| docs-lint wall time on this repository | < 2 s | 10 runs, p95, each platform | not yet measured |
| docs-lint import cost | stdlib only, no third-party import | static check in T-000-1 fixtures | n/a |

Export time (`setup/export_public.py`) is not budgeted: it runs at release only.

## 12. Security and privacy
- Threat: a secret written into a PRD, ADR, audit or fixture reaches the public repository.
  Mitigation: docs-lint secret-shape scan prints positions, never values (R-000-16). Test T-000-15.
- Threat: the public export ships the private vault (`memory/`), the private area (`private/`) or real
  prompts used by the eval set. Mitigation: export excludes them, and the export test checks it
  (R-000-17). Test T-000-14. Real prompts stay in the private vault; the public eval set is synthetic
  (Q17).
- Threat: docs-lint follows a symlink out of the repository and reads or prints files outside it.
  Mitigation: the lint reads only files inside the repository root and does not follow symlinks.
  Covered by a fixture in T-000-12 (a symlink to a path outside the root is reported, not read).
- Threat: audit files contain private vault details (note titles, machine paths). Mitigation: audit
  files are written in the public-safe form, and public export follows the same rule (Q16).
- No network access in docs-lint or in its tests.

## 13. Rollout and migration
- Order: (1) write PRD-000, its templates and the stubs; (2) Mesut approves; (3) build docs-lint and
  its tests; (4) the reviewer audits PRD-000 and writes `docs/audit/000-audit.md`; (5) Mesut signs;
  (6) the first ADRs and PRDs start.
- Existing 3.x docs are not linted, because the lint covers `docs/prd/`, `docs/adr/` and
  `docs/audit/` only. The 3.x suite stays where it is until PRD-011 (allowlist, R-000-8).
- No release and no user-visible change. Rollback: delete `docs/`, `tools/docs_lint.py` and the new
  test files. Nothing in the engine or the vault depends on them.

## 14. Audit checklist
- [ ] PASS  [ ] FAIL  Every requirement R-000-1 to R-000-17 has a passing test listed in section 10
  (coverage list in section 10 matches the table).
- [ ] PASS  [ ] FAIL  Every test T-000-1 to T-000-21 names the requirement it proves, and each test
  exists in `tests/unit`, `tests/integration`, `tests/conformance` or `tests/security`.
- [ ] PASS  [ ] FAIL  Tests fail when the feature is removed: mutation check on (a) the section check
  in the PRD rule, (b) the audited-needs-PASS coupling, (c) the test-id traceability check and (d) the
  export exclusion. Each mutant is killed by its named test.
- [ ] PASS  [ ] FAIL  Templates in `docs/templates/` contain every section that design section 19
  requires (PRD: Tests and Audit checklist; audit: the three checklist groups; ADR: MADR 4.0 headings).
- [ ] PASS  [ ] FAIL  Every rule in `docs/quality.md` is enforced by a test ID, a docs-lint rule, or an
  audit line (R-000-14).
- [ ] PASS  [ ] FAIL  Section 9.1 paths exist (stubs created) and `docs/README.md` links them all.
- [ ] PASS  [ ] FAIL  No scope outside this PRD: no product code, no engine change, no vault change.
- [ ] PASS  [ ] FAIL  Docs match behaviour: the CLI section (7.1) matches the implemented exit codes and
  JSON keys.
- [ ] PASS  [ ] FAIL  Section 11 budget measured on four platforms and met.
- [ ] PASS  [ ] FAIL  Security cases T-000-14, T-000-15 and the symlink fixture pass.
- [ ] PASS  [ ] FAIL  Migration: not applicable (no vault change); 3.x suite still green.
- [ ] PASS  [ ] FAIL  Full suite green on four platforms with no regression.
- [ ] PASS  [ ] FAIL  Open questions Q1 to Q17 each have an answer recorded or a decision owner.
- Key mutation paths: section check (R-000-2); audited coupling (R-000-6); test-id traceability
  (R-000-3); export exclusion (R-000-17).

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| The gate grows until P0 never starts | med | high | this PRD covers templates and one lint script; anything else goes to the PRD that needs it |
| Rules in `docs/quality.md` and the lint drift apart | med | med | R-000-14 and T-000-17 check every rule has an enforcer |
| The "independent" reviewer shares the author's blind spots | high | med | fresh context with only the permitted inputs (section 9.6); Mesut signs; model used recorded in the audit frontmatter (Q10) |
| Coverage and mutation numbers are chosen without data | med | low | marked as proposals (R-000-13); confirmed after a baseline at P1 (Q8) |
| No private CI, so a platform bug reaches the public repository first | med | med | local run before push; public CI gate before any tag; no tag without the CI link in the audit |
| Stale statements in working docs (CLAUDE.md test count, VERSIONING examples, schema file name) | high | low | recorded in Q1; the phase audit re-reads the docs against the code |
| Tool versions drift between now and P1 | med | low | exact versions pinned in ADR 0013 at P1 start |
| The lint itself has a bug that passes bad docs | med | med | T-000-1 to T-000-8 each use a fixture that must fail; the conformance test (T-000-11) runs on real docs |

## 16. Open questions
- Q1: Stale statements in working files. `CLAUDE.md` says 49 tests and ~30 s; the suite has 121 test
  functions. `VERSIONING.md` examples use 2.x while the engine is 3.0.1. Design section 4 and
  `VERSIONING.md` name `memory/.brain-schema.json`; the engine writes `memory/.humona-schema.json`.
  Resolved 2026-11-27 (Opus review): CLAUDE.md test count and the design's schema file name were
  fixed in the same docs pass; VERSIONING.md examples are left for PRD-001 to PRD-005 (3.1). **Decided 2026-11-30 (Mesut): confirmed as resolved by the 2026-11-27 Opus review.**
- Q2: ROADMAP. The root `ROADMAP.md` is the 3.x roadmap written 2026-10-21. Design section 18 wants
  4.0 phases in the same file. Confirm that the 3.x content stays as its own section and is not
  removed. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the 3.x roadmap stays as its own section in ROADMAP.md.**
- Q3: GitHub-hosted x64 macOS runner. Availability of the Intel macOS runner label at P1 start is not
  verified. Fallback options: an Intel self-hosted runner (not recommended on a public repository, since
  it runs pull-request code), or dropping macOS x64 from CI and recording it as a gap. Decided by: Mesut,
  at P1 start.
- Q4: Signed tags versus unsigned builds. Design decision 12 says unsigned builds, while
  `VERSIONING.md` step 6 uses `git tag -s`. Signing tags does not need a paid certificate. Keep signed
  tags? Decided by: Mesut. **Decided 2026-11-30 (Mesut): keep signed tags (SSH or GPG signing needs no paid certificate).**
- Q5: Licence. Design decision 6 says Apache-2.0 for 4.0. `LICENSE` and `pyproject.toml` say MIT for
  3.0.1. Confirm the 4.0 licence, whether it needs its own ADR (0006), and that 3.x stays MIT. Decided by:
  Mesut. Recommended (Opus review): 3.x stays MIT; 4.0 is Apache-2.0 via ADR 0006 (sole copyright
  holder can relicense). **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q6: Test layout and Rust. Move `tests/test_humona.py` into `tests/unit` and the other directories
  in PRD-011, or earlier? Keep Rust unit tests in each crate (`#[cfg(test)]`) and use `tests/` only for
  cross-component tests? Decided by: Mesut, at PRD-011. **Decided 2026-11-30 (Mesut): move the tests at PRD-011 (P1); Rust unit tests stay in each crate, `tests/` holds cross-component tests.**
- Q7: Mapping the 121 existing 3.x tests to IDs. Give them T-011-n, or map each one to the PRD that owns
  its behaviour? Decided by: Mesut, at PRD-011. **Decided 2026-11-30 (Mesut): IDs T-011-1 to T-011-121 by comment, owners shown per class (same as PRD-011 Q7).**
- Q8: Coverage tool and numbers. cargo-llvm-cov is not in the agreed list. The numbers in section 9.9
  are proposals with no measured baseline. Confirm after a P1 baseline. Decided by: Mesut.
- Q9: SLSA level target and generator, SBOM generator, and Scorecard threshold. Not verified against
  current documentation. Confirm before PRD-091. Decided by: Mesut.
- Q10: Auditor model and inputs. Which model runs the reviewer subagent, whether it may run the mutation
  tools itself, and the exact input list. Recommended (Opus review): Opus 5.5 audits; it may run tests and mutation tools; inputs as in
  section 9.6. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q11: Eval baseline. The phase audit requires eval precision not below the last release. No 4.0 release
  exists yet, so the baseline is 3.0.1 measured on the same prompts. Who builds that set, and when (P0 or
  with PRD-055)? Decided by: Mesut.
- Q12: Withdrawn items. Some planned PRDs or ADRs may be dropped. The status enums have no `withdrawn`.
  Add it, and keep the file with its reason? Recommended (Opus review): yes. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q13: Re-audit file names. Proposed `<id>-audit-2.md`, and audit files are never overwritten. Confirm.
  Recommended (Opus review): confirm. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q14: ADR numbering. Proposed mapping in section 9.3 follows the design section 18 order. Confirm, and
  confirm that ADR 0013 (test tooling) and 0014 (CI and release supply chain) should exist. Decided by:
  Mesut. **Decided 2026-11-30 (Mesut): mapping confirmed; ADR 0013 (test tooling) and 0014 (CI and release supply chain) exist as reserved numbers.**
- Q15: Owner of user-facing documentation (Diataxis structure, install guide, support docs). Design
  section 12 requires support as first-class, but no PRD in the design list owns it. Candidate: PRD-091, or
  a new PRD. Decided by: Mesut. **Decided 2026-11-30 (Mesut): PRD-091 owns user documentation (same as PRD-091 Q10).**
- Q16: Public export of `docs/`. Audit files may name private vault details. Decide which doc folders
  ship publicly (`docs/templates/` and `docs/prd/` probably do; `docs/audit/` may need a redaction pass).
  Decided by: Mesut. **Decided 2026-11-30 (Mesut): templates, PRDs, ADRs and specs ship publicly; audit files ship only after a redaction pass.**
- Q17: Eval prompts. Real prompts stay private, and the public repository gets a synthetic set. Confirm
  before PRD-055. Decided by: Mesut. **Decided 2026-11-30 (Mesut): confirmed: real prompts stay private; the public repository gets a synthetic set.**

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.2 | In progress: `tools/docs_lint.py` and T-000-1 to T-000-21 in `tests/unit/test_docs_lint.py` (29 tests, green on macOS arm64). Eight test directories created; docs index lists every ADR; audit index has a status column; public CI matrix adds `macos-15-intel` (Q3 still confirms it at P1 start). Mutation check: section check, audited coupling, traceability and export exclusion each fail a test when removed | Claude Opus 5.5 (build) |
| 2026-11-30 | 1.1 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-27 | 1.0 | Approved by Mesut. The Opus-review recommendations on Q5, Q10, Q12 and Q13 are accepted with it; Q2 default: keep the 3.x roadmap as its own section and add 4.0 above it. Other questions are decided at the PRD that owns them | Mesut (approval) |
| 2026-11-27 | 0.2 | Opus review: auditor model rule (9.6), Q1 resolved, recommendations on Q5, Q10, Q12, Q13; wording fix in 9.7 | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft, written with `docs/templates/prd.md`; drafted by Claude, review pending | Claude (draft), Mesut (review pending) |
