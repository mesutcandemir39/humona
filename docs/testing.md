# Testing

This document is the test plan for humona 4.0: where tests live, how they are named, which platforms
run them, and which tools are used at each stage. It states the rules of PRD-000 (sections 9.4, 9.7
and 9.8). Lint rules that enforce these layout rules are listed in `docs/quality.md`.

Status: draft (content from PRD-000, approved 2026-11-27; enforced by docs-lint since 2026-12-01: `python3 tools/docs_lint.py`).
Owner: PRD-000 (this document); PRD-011 owns the golden tests and the 3.x suite move; PRD-020 and PRD-021
add the Rust and integration tests.

## Layout

| Directory | Contents | Tool | Used from |
|---|---|---|---|
| `tests/unit` | pure functions; docs-lint tests | stdlib runner (3.x); cargo unit tests stay in their crate (Q6) | PRD-011 onward |
| `tests/integration` | CLI against a throwaway vault (`HUMONA_VAULT`, `HUMONA_STATE`, `BRAIN_CC_PROJECTS`, as the 3.x suite does) | stdlib runner; `assert_cmd`-style tests in Rust | PRD-021 |
| `tests/golden` | 3.x behaviour snapshots; insta snapshots in Rust | stdlib runner; insta | PRD-011 |
| `tests/conformance` | Memory Spec v1 and every harness adapter; same eval prompts give the same recalled notes | stdlib runner; Rust test binary | PRD-010, 030 |
| `tests/eval` | recall precision on prompts; real prompts stay private | stdlib runner | PRD-055 |
| `tests/perf` | performance budgets (see `docs/quality.md`) | criterion (Rust); timed scripts (3.x) | PRD-020, 021 |
| `tests/security` | secrets never leave, path escape refused, permission modes | stdlib runner; proptest in Rust | PRD-071 and every PRD with a security case |
| `tests/migration` | 3.x to 4.0 on a vault copy, rollback | stdlib runner | PRD-090 |

Allowlist for R-000-8 until PRD-011: `tests/test_humona.py` (the 3.x suite, which stays where it is).

Rust unit tests stay in each crate (`#[cfg(test)]`); the question of moving the 3.x suite into the
layout is open (Q6, decided at PRD-011).

## Test IDs

Each test carries its ID in its name and in a comment, so a PRD's coverage can be found with grep.

* Requirement IDs: `R-<id>-<n>`. Test IDs: `T-<id>-<n>`. Both count from 1 inside each PRD.
* Test IDs are unique across all PRDs (R-000-4).
* Python: `def test_T000_7_audited_needs_pass(...)` with a comment `# T-000-7`.
* Rust: `fn t021_4_...` with a comment `// T-021-4`.
* docs-lint finds IDs by the pattern `T[-_]<id>[-_]<n>` in test sources. A PRD marked `in-progress`
  or later must have every listed test ID found in the sources.

## Platform matrix

Every test runs on all four platforms unless its row in the PRD says otherwise. Fixtures are synthetic.

| Platform | Runner | Runs |
|---|---|---|
| macOS x64 (Intel) | GitHub-hosted Intel macOS runner (label to confirm, Q3) | full suite |
| macOS arm64 | GitHub-hosted Apple silicon runner | full suite |
| Windows x64 | GitHub-hosted Windows runner | full suite |
| Linux x64 | GitHub-hosted Ubuntu runner | full suite, docs-lint, cargo-deny, cargo-audit, clippy, rustfmt |

The public repository runs this matrix in CI. The private repository has no CI. The maintainer runs
the suite locally before every push, on the platforms the maintainer has. The four-platform result for
a release comes from the public repository's CI run, and the release audit cites that run's link. Self-hosted
runners are not used on the public repository (Q3).

## Tooling by stage

| Stage | Tools | Status |
|---|---|---|
| Python 3.x (now) | `python3 tests/test_humona.py`; docs-lint (stdlib only) | current suite; docs-lint new |
| Rust (from P1) | cargo-nextest, insta, proptest, cargo-mutants, criterion, clippy, rustfmt, cargo-deny, cargo-audit | from the project card; exact versions pinned in ADR 0013 at P1 start |
| Coverage | cargo-llvm-cov | not in the agreed list; proposed, to confirm (Q8) |

Tooling is dev-only. The engine shipped to users stays stdlib-only in 3.x, and in 4.0 it is the Rust
binary and nothing else.

## Mutation check

The audit runs a manual mutation check on key paths: remove the feature and see the named test fail.
The PRD-000 key paths are the section check (R-000-2), the audited coupling (R-000-6), the test-id
traceability (R-000-3) and the export exclusion (R-000-17). From P1, cargo-mutants runs on the module
groups in `docs/quality.md`; the numbers there are proposals.

## Performance and eval

* Performance budgets and their measurement method are in PRD-000 section 11 and in each PRD's
  performance section. The P1 hook budget is hook p95 under 30 ms.
* Eval precision is measured on a synthetic public prompt set; real prompts stay in the private vault
  (Q17). The first 4.0 baseline is the 3.0.1 measurement on the same prompts (Q11).

## Related

* `docs/quality.md` for the gates and the rule-to-enforcer table.
* `docs/contributing-dev.md` for how to run the suite locally.
* `docs/audit/README.md` for the audit index.
