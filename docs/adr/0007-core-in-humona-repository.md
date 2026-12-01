---
status: accepted
date: 2026-11-27
deciders: [Mesut]
---

# 0007: The Rust core lives in `core/` inside the humona repository

## Context and Problem Statement

The Python 3.x engine lives in the humona repository, which is exported from the private brain
repository by `setup/export_public.py`. The Rust core for 4.0 must sit beside it during the migration.
The choice decides where the Rust code, its tests and its CI jobs live, and it affects PRD-020, PRD-021
and the export rules of PRD-000 (R-000-17).

## Decision Drivers

* One public repository, one export, one release tag per version (PRD-000 section 9.7).
* Python and Rust must be runnable side by side during the migration (design section 13).
* A contributor finds the whole product, docs and tests in one place.
* Export must still exclude `memory/`, `private/` and real eval prompts (R-000-17).

## Considered Options

* Option 1: `core/` as a Cargo workspace inside the existing humona repository.
* Option 2: A separate repository for the Rust core.
* Option 3: Two public repositories with a shared release process.

## Decision Outcome

Chosen option: "Option 1: `core/` inside the humona repository", because one export, one CI matrix and
one release tag cover the product, and the migration needs both engines in one tree. Option 2 needs
version pinning between two repositories and a second release process. Option 3 multiplies both costs.

### Consequences

* Good: one history, one CI workflow (PRD-000 section 9.7) and one place for `docs/`.
* Good: the migration test in PRD-090 can run the Python and Rust binaries against one vault.
* Bad: every contributor and every CI job needs the Rust toolchain for the whole repository.
* Bad: the export script must include `core/` and keep excluding private trees; this is checked by
  T-000-14 and T-000-13.

### Confirmation

* Checked by: PRD-000 tests T-000-13 (CI matrix in the export) and T-000-14 (export exclusion); the
  PRD-020 layout check that `core/` is a workspace with the crates named in the design.
  Test IDs for the layout check are assigned in PRD-020.

## Pros and Cons of the Options

### Option 1: `core/` in the humona repository

* Good, because one export and one release.
* Bad, because the Rust toolchain is needed for the whole repository.

### Option 2: Separate Rust repository

* Good, because the Rust contributors need only the Rust code.
* Bad, because the spec, the golden tests and the engine must be pinned across two repositories.

### Option 3: Two public repositories

* Good, because each can release on its own schedule.
* Bad, because two release processes and two CI setups are needed for one product.

## More Information

* Related: PRD-000 section 9.7 (CI matrix), PRD-020, PRD-021, PRD-090; design sections 4, 15, 17
  (answer 4).
* Revisit: if the Rust core needs a separate release cadence after P7.
