---
status: accepted
date: 2026-11-30
deciders: [Mesut]
---

# 0017: Per-OS state and vault directories kept at 3.x locations

## Context and Problem Statement

The 3.x engine stores its state directory and its default vault directory at fixed per-OS locations, and
honours environment overrides (`HUMONA_STATE`, `HUMONA_VAULT`, the `BRAIN_*` fallbacks) and a `brain`
directory fallback. The Rust core needs base directories on four targets. The `directories` crate offers
platform defaults for a named project, which would move those locations on macOS and Windows. PRD-020
(Rust core) must decide whether the 4.0 core uses its own conventional locations or the 3.x locations,
because moving them would strand existing state and force a migration of user data that is not
needed for the 4.0 alpha.

## Decision Drivers

* Existing 3.x users keep their vault and state without copying (PRD-020 R-020-13, PRD-090).
* The vault is user-owned data, so a location change is a data migration with its own risk.
* The same paths must be resolved on macOS x64, macOS arm64, Windows x64 and Linux x64 (PRD-021 R-021-21).
* Environment overrides and `config.json` keep their 3.x meaning (PRD-021 R-021-15).
* The state directory must never sit inside the vault and must not be synced by default (PRD-040).

## Considered Options

* Option 1: Resolve the 3.x locations per OS, taking the base directory from the `directories` crate and
  naming the application subdirectory explicitly.
* Option 2: Use the `directories` crate project defaults for each OS.
* Option 3: Use XDG-style locations on every OS, including macOS and Windows.

## Decision Outcome

Chosen option: "Option 1: 3.x locations, base directory from the crate, subdirectory named explicitly",
because it keeps every existing 3.x state directory and vault usable without copying (driver 1), and the
crate supplies only the base directory so that its project-naming default cannot change the path. Option 2
changes the locations on macOS and Windows, which would strand 3.x state. Option 3 has the same problem
on two of the four targets and gives no benefit that the 4.0 alpha needs.

### Consequences

* Good: a 3.x state directory named `brain` with `config.json` is found and used without copying
  (T-020-19).
* Good: the 3.x and 4.0 engines see the same vault and the same configuration, which supports coexistence
  (ADR 0019).
* Good: no location migration is needed in the alpha; PRD-090 handles the full migration.
* Bad: the paths are less conventional on macOS and Windows than the platform defaults, so the resolution
  table must be kept in tests on each OS (T-020-18).
* Bad: a future change of location is a migration with its own rollback, and this ADR must be superseded
  to make it.

### Confirmation

* Checked by: T-020-18 (directory resolution table with injected environment and home, including
  `HUMONA_STATE`, `BRAIN_STATE`, per-OS default, `brain` fallback, `HUMONA_VAULT`, `config.json`), T-020-19
  (3.x state directory fixture found and used without copying), T-021-15 (environment cases resolve to the
  golden paths).

## Pros and Cons of the Options

### Option 1: 3.x locations, base directory from the crate

* Good, because existing users need no copy and no migration for the alpha.
* Good, because the same resolution table is tested against the 3.x engine.
* Bad, because the paths are not the platform conventions and need explicit test rows.

### Option 2: `directories` crate project defaults

* Good, because the paths follow each platform's convention.
* Bad, because macOS and Windows locations change, so existing state is stranded without a migration.

### Option 3: XDG-style locations on every OS

* Good, because one layout is easy to document.
* Bad, because it moves the state on macOS and Windows and is unfamiliar on those platforms.

## More Information

* Related: PRD-020 (R-020-13, section 9.5 and section 9.7 for 3.x line references `engine/humona.py:55-76`
  and `:125`), PRD-021 (R-021-15), PRD-040 (sync defaults), PRD-090 (migration).
* Revisit: at PRD-090, when the migration is designed; a change requires superseding this ADR.
