---
status: accepted
date: 2026-11-27
deciders: [Mesut]
---

# 0003: tantivy for BM25 and SQLite for state, vectors and provenance

## Context and Problem Statement

humonad needs a ranked search over the vault (BM25), a store for utility scores, the recall log,
events and provenance, and a vector index for multilingual embeddings. The 3.x engine already
indexes every script: non-spaced scripts are indexed as character bigrams and Unicode folding is
used (3.x `ROADMAP.md`, item "Every script is searchable now", 2026-10-21). The 4.0 index must keep that behaviour, must run without a
server, and must be rebuildable from the files (design principle 2). The choice affects PRD-020 (Rust
core), PRD-022 (humonad) and PRD-050 (utility learning).

## Decision Drivers

* No server process for search or storage (design principles 4 and 5, offline first).
* The index can be deleted and rebuilt from the Markdown files with the same results.
* Tokenisation for scripts written without spaces (bigrams) and Unicode folding, as in 3.x.
* Ranking control: BM25 parameters and a tokeniser that can be replaced without changing the vault.

## Considered Options

* Option 1: tantivy (BM25 index) plus SQLite via rusqlite with sqlite-vec for vectors and state.
* Option 2: SQLite FTS5 only, for search, state and vectors in one file.
* Option 3: An external vector database (a separate server or a hosted service) for the vectors,
  with the rest in SQLite.

## Decision Outcome

Chosen option: "Option 1: tantivy plus SQLite", because it keeps everything local with no server,
gives control over the tokeniser that the 3.x multilingual fix needs, and keeps state and provenance
in one relational store. Option 2 has BM25 built in, but the tokeniser for non-spaced scripts would
be custom work inside FTS5; this is a judgment and has not been measured. Option 3 violates the
offline-first principle.

### Consequences

* Good: no server; the whole index is files in the user's state directory.
* Good: both indexes are derived from the Markdown files and are rebuilt by a single command.
* Good: the tokeniser can change without a vault change (the vault is the source of truth, ADR 0004).
* Bad: two index stores must be kept consistent on every write, and a crash between them needs a
  rebuild path.
* Bad: the tantivy index adds disk use and a second format to test.

### Confirmation

* Checked by: a PRD-020 test that deletes both indexes, rebuilds them from the vault and compares
  the top 10 results for every prompt of the synthetic eval set (PRD-055); a PRD-020 test that the
  search path opens no network socket (`tests/security`). Test IDs are assigned in PRD-020.

## Pros and Cons of the Options

### Option 1: tantivy plus SQLite

* Good, because BM25 ranking, tokenisation and state are each handled by a suitable component.
* Good, because everything stays local and rebuildable.
* Bad, because two stores must be kept consistent.

### Option 2: SQLite FTS5 only

* Good, because one file and one store.
* Good, because FTS5 provides BM25 ranking.
* Bad, because a tokeniser for non-spaced scripts must be built on top of FTS5, and that work is
  not yet estimated.

### Option 3: External vector database

* Good, because it is a mature vector search product.
* Bad, because it needs a server or a hosted account, which contradicts design principle 5.
* Bad, because it duplicates data that is already in the Markdown files and the SQLite store.

## More Information

* Related: PRD-020, PRD-022, PRD-050, PRD-055; design sections 5 and 14; 3.x `ROADMAP.md`, item
  "Every script is searchable now" (2026-10-21).
* Versions of tantivy, rusqlite and sqlite-vec are pinned at P1 start in ADR 0013.
* Revisit: if a measured index rebuild or query budget in PRD-020 cannot be met with two stores.
