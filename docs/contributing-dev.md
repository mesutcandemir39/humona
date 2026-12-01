# Contributing: developing and running the suite locally

This document will explain how to develop humona, run its tests on your own machine, and prepare a
change for review. It is the developer guide; the user guide is not yet owned by any PRD (Q15).

Status: stub
Owner: PRD-011 (3.x suite and golden tests) and later PRDs for their own commands; this stub is written by PRD-000.

## Headings this document will contain

1. Requirements (Python 3.8 or newer for 3.x; the Rust toolchain from P1)
2. Getting the code and the layout of the repository (`engine/`, `setup/`, `tests/`, `docs/`, `core/` from P1)
3. Running the 3.x suite: `python3 tests/test_humona.py` (about 95 s; no network; a throwaway vault)
4. Running docs-lint before every push: `python3 tools/docs_lint.py` (exit 0 = clean, `--json` for
   machine output) and its tests: `python3 -m unittest discover -s tests/unit` (about 10 s)
5. Running the Rust suite from P1 (cargo-nextest; exact versions in ADR 0013)
6. Checks before a push: suite green on your platform, `humona doctor` with every line OK, `humona lint`
7. Writing a PRD, an ADR or an audit (templates in `docs/templates/`)
8. Commit and pull request conventions (to be set by PRD-011)
