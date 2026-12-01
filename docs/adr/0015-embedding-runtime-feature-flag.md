---
status: proposed
date: 2026-11-27
deciders: [Mesut]
---

# 0015: Embedding runtime and model behind a feature flag

## Context and Problem Statement

Semantic search needs a multilingual embedding model and a runtime to run it. Both add a large dependency
and a model download, and the hint path has a p95 budget under 30 ms. PRD-020 (Rust core) must decide
whether embeddings are compiled in and enabled by default, and which runtime and model back them. The
runtime and model choice is open (PRD-020 Q2) and is to be decided by Mesut in this ADR. PRD-020 Q2 is still open
(decided on a P1 spike); the feature gate is the part that is decided here.

## Decision Drivers

* The hint and search paths must not load a model or open a socket (R-020-15).
* The default binary stays small and has no embedding runtime linked (PRD-021 section 11, row 5).
* Multilingual text: the vault contains Turkish, German, Polish, Bulgarian and other languages.
* Every model file is pinned by SHA-256 and fetched only by an explicit install command (R-020-17).
* Dependencies must pass `cargo deny` and `cargo audit` on the committed lockfile (R-020-19).

## Considered Options

* Option 1: Embeddings behind the Cargo feature `semantic`, off by default; runtime and model pending.
* Option 2: Embeddings compiled in and on by default.
* Option 3: No embeddings in 4.0; keyword search (tantivy BM25) only.

## Decision Outcome

Chosen option: "Option 1: Embeddings behind the Cargo feature `semantic`, off by default", because it
keeps the default build and the hint path free of the model and runtime (driver 1 and 2) while still
allowing semantic search for users who opt in. Option 2 breaks the hint budget and the binary size budget
on every platform. Option 3 drops a capability named in the design (multilingual embeddings) and removes
the only route to recall that does not depend on shared words.

The runtime (fastembed-rs or candle) and the model (multilingual-e5-small or a smaller alternative) are
not yet chosen. They are to be decided by Mesut in this ADR (PRD-020 Q2) after a measured spike. Until then
this ADR is proposed and no runtime version is pinned.

### Consequences

* Good: the default build links no embedding runtime (checked with `cargo tree`), so the hint path stays
  within its budget (PRD-020 R-020-15, PRD-021 R-021-9).
* Good: the model is fetched only by `humona semantic install`, and a SHA-256 mismatch is refused before
  the file is loaded (PRD-020 R-020-17).
* Good: the feature can be removed or changed without a vault format change (PRD-010 is unaffected).
* Bad: users who want semantic search must build or install the feature build and run the install step.
* Bad: the feature build adds an ONNX or candle dependency tree that must stay green under `cargo deny`
  and `cargo audit`.
* Bad: until the runtime and model are chosen, the semantic path is not implementable, so PRD-020 R-020-17
  is a SHOULD that may slip past P1.

### Confirmation

* Checked by: T-020-21 (zero model loads and zero socket opens on hint and search with the setting off),
  T-020-23 (default build has no `fastembed`, `ort` or `candle` crate in `cargo tree`; feature build returns
  the expected top-3), T-020-24 (SHA-256 mismatch refused), T-020-26 (`cargo deny` and `cargo audit`).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. Questions still open keep this ADR proposed.

* PRD-020 Q2: still open (waits for a measurement, a spike or a phase start).

## Pros and Cons of the Options

### Option 1: Embeddings behind the Cargo feature `semantic`, off by default

* Good, because the default binary and hint path carry no model cost.
* Good, because the runtime and model can be swapped behind one feature without touching the vault.
* Bad, because semantic search is opt-in and needs a second build or install step.

### Option 2: Embeddings compiled in and on by default

* Good, because every user gets semantic recall with no extra step.
* Bad, because the model download and runtime break the first-run experience and the hint budget.
* Bad, because the binary grows on every target, against PRD-021 section 11 row 5.

### Option 3: No embeddings in 4.0

* Good, because it is the smallest dependency set and the simplest audit.
* Bad, because the multilingual recall named in the design is lost for 4.0 and is then a larger change later.

## More Information

* Related: PRD-020 (R-020-15, R-020-17, section 9.5, Q2), PRD-021 (section 11), design section 5.
* Revisit: before the first semantic spike is merged, when the runtime and model are decided (PRD-020 Q2).
