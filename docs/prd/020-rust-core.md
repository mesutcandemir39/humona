---
id: "020"
title: "Rust core"
status: approved
version: "4.0-alpha"
phase: "P1"
owner: Mesut
created: 2026-11-27
updated: 2026-12-01
depends_on: ["000", "010", "011"]
adrs: ["0001", "0003", "0004", "0007", "0015", "0016", "0017"]
---

# PRD-020: Rust core

## 1. Summary
PRD-020 creates `humona-core`, the Rust library in `core/` that owns vault I/O, frontmatter parsing and
writing, the wikilink graph, the BM25 search index (tantivy), the SQLite state store, the file watcher, path
containment and the per-OS state directories for humona 4.0. The library has no user-facing surface of its
own; its behaviour reaches users through the CLI of PRD-021 and, later, humonad (PRD-022) and MCP (PRD-023).
It belongs to phase P1. Success is measured by the hint query p95 under 30 ms on a 507-note synthetic vault
and on a 10k-note synthetic vault, and by the core passing the PRD-010 conformance fixtures on four platforms.

## 2. Problem
Observed on 2026-11-27 with the 3.0.1 engine (design section 2, `engine/humona.py`):

- `humona hint` takes 0.20 to 0.27 s warm and 0.56 s cold on the 507-file vault (312 searchable notes). The
  cost is the re-scan of every note on each prompt, not the language. A hook that runs on every prompt needs
  a persistent index and a p95 under 30 ms (design section 14, phase P1 check).
- The 3.x search and ranking path keeps its term cache in memory per process (`engine/humona.py:1376`, keyed by
  mtime and size). Every hook process starts empty, so the cache does not survive between prompts.
- Note replacement is atomic in 3.x (`engine/humona.py:381-382` writes a temporary file and calls `os.replace`),
  but there is no check that the note was unchanged since it was read. A note edited in another editor between
  the read and the write is overwritten silently. Design section 8 and section 10 require a conflict copy instead.
- The 3.x frontmatter reader is line-based and reads with universal newlines (PRD-010 section 2). Its writer
  writes CRLF on Windows (PRD-010 section 2, deviation `g-remember-09` in PRD-011 section 9.8). The 4.0 core must
  write LF and must not rewrite header lines it does not change.
- Path containment exists only as `inside()` (`engine/humona.py:480`). It is called at the sites that take a
  path from the model, and it is not applied uniformly to every read path. The core must apply one containment
  function to every vault access.
- The 3.x state directory rules (`engine/humona.py:55-76`, `envvar()` at line 44) are the only place that tells
  an install where its state and vault are. A rewrite that changes these paths strands existing configuration
  (`config.json` in the state directory records the vault location).

Evidence source for every number above: `engine/humona.py` in this repository, the 3.0.1 tree, measured
2026-11-27. No 4.0 measurement exists yet; section 11 lists the measurements that will produce it.

## 3. Goals
- G1: One library owns every vault read and write, so containment, atomic replacement, conflict detection and
  frontmatter rules are enforced in one place (maps to R-020-1 to R-020-6).
- G2: Search and link queries run from a persistent, rebuildable index, with a hint p95 under 30 ms (R-020-9,
  R-020-10, R-020-24).
- G3: The state that cannot be rebuilt (recall log, utility, events, provenance) lives in SQLite under the state
  directory and survives index rebuilds (R-020-12).
- G4: Vault files on disk stay in the format PRD-010 defines; a 4.0 write changes only the bytes it must
  (R-020-5, R-020-6).
- G5: Optional semantic search is compiled in only with a feature flag and never loads on the hint path
  (R-020-15, R-020-17).

## 4. Non-goals
- The CLI binary, command parsing and output formatting. Owned by PRD-021.
- The daemon, its scheduler and its socket API. Owned by PRD-022 (phase P2).
- The MCP server and the memory proxy. Owned by PRD-023 and PRD-031.
- Sync, backup, encryption and key handling. Owned by PRD-040 and PRD-041. The core only marks which store
  tables are state (R-020-12) so that those PRDs know what to back up.
- Computing utility, Hebbian links or decay. Owned by PRD-050 and PRD-054. The core stores the values; it does
  not decide them.
- Dream cycle, skill distillation and Soul. Owned by PRD-052, PRD-053, PRD-060.
- Default-on embeddings. Not in 4.0-alpha. The feature flag is the only way to enable them (R-020-17).
- A stable public Rust API. The crate is `publish = false` in P1. Semantic versioning of the library is
  decided with PRD-091 (Q5).
- Any change to the vault format. The format is PRD-010; this PRD implements it.

## 5. Users and real scenarios
Users: Mesut (maintainer); the CLI (PRD-021) and, later, humonad (PRD-022) and the MCP server (PRD-023) as the
only callers; a contributor writing a test against the library.

- S1: Given a warm index over a 10k-note synthetic vault, when the hint query runs 200 times, then the p95 is
  under 30 ms on each of the four platforms.
- S2: Given a note that another editor changed after the core read it, when the core writes that note, then the
  write is refused, the note is byte-identical to the other editor's version, and the intended content is in
  `<stem>.conflict-<UTC timestamp>.md` beside it.
- S3: Given the index directory was deleted, when the index is opened, then it is rebuilt from the vault, and the
  ranked results for the golden query set equal the results before the deletion, path for path.
- S4: Given a path taken from a prompt of the form `../` plus a file outside the vault, when the core is asked to
  read it, then the call returns `PATH_OUTSIDE_VAULT`, and no byte of the file is read.
- S5: Given one note among 507 was edited, when an incremental index run starts, then exactly one note is
  re-tokenised and the run writes one document to the index.

## 6. Requirements
- R-020-1 (MUST): Every read and write of a vault note goes through one containment function. It resolves
  symlinks and `..` segments, then accepts the path only when the result is the vault root or below it. A refusal
  returns `PATH_OUTSIDE_VAULT` and performs no read or write. The function ports `inside()` (`engine/humona.py:480`)
  and adds the symlink rule of PRD-000 section 12.
- R-020-2 (MUST): A note write writes the new content to a temporary file in the same directory, flushes it to
  disk, and renames it over the target. A failure before the rename leaves the target byte-identical (PRD-010
  R-010-10).
- R-020-3 (MUST): Before a write is applied, the core compares the target's mtime (nanoseconds) and size with the
  values recorded when the note was read. When they differ, the write is not applied; the intended content is
  written to `<stem>.conflict-<YYYYMMDDTHHMMSSZ>.md` beside the note, the note is left as it was, and the call
  returns `CONFLICT`. The check runs after the temporary file is written and immediately before the rename.
- R-020-4 (MUST): The header is the block between a first line `---` and the next line `---`, with LF or CRLF
  endings. The header is parsed as YAML 1.2 core schema. Reserved words and YAML tags are rejected as PRD-010
  R-010-3 states. A note without a header is valid.
- R-020-5 (MUST): A header write changes only the lines of the keys it sets. Every other header line, including
  unknown keys and nested blocks, stays byte-identical. The body stays byte-identical except trailing whitespace
  (PRD-010 R-010-8 and R-010-12).
- R-020-6 (MUST): A written value is quoted exactly when PRD-010 R-010-9 requires it, and quoting is idempotent.
  Written files use LF line endings on every platform. Read accepts CRLF (PRD-010 R-010-13).
- R-020-7 (MUST): Wikilinks are extracted by the rule of PRD-010 section 9.2: the target is the last path segment
  without `.md`, matched exactly against file stems; alias and heading parts are ignored; links inside code spans
  and fenced code blocks produce no edge.
- R-020-8 (MUST): The link graph returns, for the vault, each note's outgoing links, its incoming links (backlinks,
  derived and never stored), the set of broken links and the set of orphan notes. Sets are returned sorted by path.
- R-020-9 (MUST): The search index is a tantivy index in the state directory, never in the vault. It is derived:
  deleting it and rebuilding from the vault gives the same document set and the same ranked result list for the
  golden query set. Equal scores are ordered by path.
- R-020-10 (MUST): Indexing is incremental. A manifest table in SQLite records, per note, path, size, mtime
  (nanoseconds) and a BLAKE3 content hash. A note whose size and mtime are unchanged is not read. A note whose
  mtime changed but whose hash is unchanged is not re-tokenised. An index run with no changes writes no document.
- R-020-11 (MUST): The tokenizer applies the folding rule of `fold()` (`engine/humona.py:194`): Unicode NFKD
  decomposition, removal of combining marks, lowercasing. Scripts written without spaces (Han, Hiragana, Katakana,
  Thai) produce overlapping character n-grams so that they are searchable. The fold of every string in the
  conformance corpus equals the 3.x fold output, except where the corpus row is marked as a recorded deviation.
- R-020-12 (MUST): The SQLite store is `store.sqlite` in the state directory. It holds the tables `recall_log`,
  `utility`, `events`, `provenance` and `index_manifest`, opens in WAL mode, and has an integer schema version
  with forward migrations. A store whose version is newer than the core's refuses read-write opens. Rebuilding the
  index never deletes or changes the store.
- R-020-13 (MUST): The state directory and vault directory resolve to the same paths as the 3.x engine on each OS
  (`engine/humona.py:55-76` and `:125`), including `HUMONA_STATE`, `HUMONA_VAULT`, the `BRAIN_*` fallbacks, the
  `brain` directory fallback and `config.json`. The `directories` crate supplies only the base directories. The
  application subdirectory is named explicitly, never taken from the crate's default project naming.
- R-020-14 (MUST): The file watcher (crate `notify`) reports create, modify and delete events for `.md` files under
  the vault. Events are debounced (default 300 ms, tunable by PRD-022) and coalesced per path. Files written by
  R-020-2 (temporary names) and `*.conflict-*.md` files are ignored. The watcher never writes. When the OS watch
  limit is reached, the core reports `WATCH_DEGRADED` and falls back to a manifest scan; it does not panic.
- R-020-15 (MUST): The hint and search paths do not load the embedding model, do not open a network connection,
  and do not start a thread pool beyond the index reader. A test counts model loads and socket opens on those paths.
- R-020-16 (MUST): Text written to the events table, the recall log, an error message or a log line passes the
  secret redaction of `SECRET_RES` (`engine/humona.py:150`), ported as one function that every sink calls.
  Redaction never prints the matched value.
- R-020-17 (SHOULD): With the Cargo feature `semantic` enabled, the core embeds notes with a multilingual model
  through the runtime chosen in ADR 0015, stores vectors in a `sqlite-vec` table in the store, and answers
  nearest-neighbour queries. The default build does not link the embedding runtime. A model file is fetched only
  by an explicit install command, and its SHA-256 must equal the value pinned in the crate before it is used.
- R-020-18 (MUST): `humona-core` declares `#![forbid(unsafe_code)]`. `cargo clippy -- -D warnings` and
  `cargo fmt --check` pass on all four targets.
- R-020-19 (MUST): `cargo deny check` and `cargo audit` pass on the committed lockfile. A licence outside the
  allow-list in `deny.toml` or an advisory without a written exception fails the check (PRD-000 section 9.8).
- R-020-20 (SHOULD): Every public item has rustdoc. `cargo doc` with `RUSTDOCFLAGS=-D warnings` passes.
- R-020-21 (MUST): Every public error variant has a stable code string (for example `PATH_OUTSIDE_VAULT`,
  `CONFLICT`, `SCHEMA_TOO_NEW`, `HEADER_INVALID`, `WATCH_DEGRADED`). The codes are listed in `docs/spec/`
  and PRD-021 maps them to exit codes and JSON.
- R-020-22 (MUST): The core reads the vault marker with the fallback rule of PRD-010 R-010-5. When the stamped
  schema is higher than the core's `SCHEMA`, every write is refused with `SCHEMA_TOO_NEW` and no file under
  `memory/` changes (PRD-010 R-010-6).
- R-020-23 (MAY): The index build may use several worker threads. Results must not depend on the thread count
  (R-020-9 holds for 1 and for N workers).
- R-020-24 (MUST): The budgets in section 11 are met on the four platforms, and each budget has a benchmark file
  under `tests/perf/`.

## 7. Surfaces
### 7.1 CLI command and JSON output
Not applicable. The core is a library crate and adds no command. Developer commands:

```text
cargo nextest run -p humona-core          # unit, integration, conformance, security tests
cargo bench -p humona-core                # criterion benchmarks, the input of section 11
```

The JSON shapes that expose core results are defined in PRD-021 (7.1). Adding a field there is additive; changing
a field is a MAJOR change under VERSIONING.md.

### 7.2 MCP tool
Not applicable in this PRD. The MCP tools that wrap the core (recall, search, remember, working, board, links,
history) are specified by PRD-023, and each calls one core function named in section 9.

### 7.3 Skill and slash command
Not applicable. No skill and no slash command depend on the library directly. The skills in PRD-024 call the
CLI or MCP, never the crate.

## 8. Data and spec changes
- Vault schema: none. The vault format is PRD-010. The core reads and writes it and changes nothing in it.
- Memory Spec v1: none. The core implements PRD-010 sections 9.2 and 9.7.
- SQLite store (new, state directory, not in the vault), tables with proposed columns:
  - `schema_meta(key TEXT PRIMARY KEY, value TEXT)`: holds `version`.
  - `index_manifest(path TEXT PRIMARY KEY, size INTEGER, mtime_ns INTEGER, blake3 TEXT, indexed_at TEXT)`.
  - `recall_log(id INTEGER PRIMARY KEY, ts TEXT, session TEXT, project TEXT, prompt_redacted TEXT, note_path TEXT, injected INTEGER, opened INTEGER)`.
  - `utility(note_path TEXT PRIMARY KEY, score REAL, updated_at TEXT)`.
  - `events(id INTEGER PRIMARY KEY, ts TEXT, kind TEXT, payload_redacted TEXT)`.
  - `provenance(note_path TEXT, session TEXT, agent TEXT, model TEXT, source TEXT, ts TEXT)`.
  The column sets are proposals. PRD-002 owns the recall log semantics and PRD-050 owns utility semantics; they
  confirm or change these columns before their own P1 or P5 work starts.
- Tantivy index (new, state directory, derived): fields `path` (stored, raw), `title` (boosted), `body`,
  `tags`, `type`, `project`. The exact schema is versioned; a version change triggers a rebuild, never a migration.
- Migration: none for the vault. The store and index are created by the first Rust run. The 3.x
  `state/recall-log.jsonl` import belongs to PRD-090.

## 9. Design notes
### 9.1 Crate layout
```text
core/
  Cargo.toml                     # workspace; members: crates/humona-core (this PRD), crates/humona-cli (PRD-021)
  deny.toml
  crates/humona-core/src/
    lib.rs                       # re-exports, #![forbid(unsafe_code)]
    paths.rs                     # containment (R-020-1), vault and state directory resolution (R-020-13)
    vault.rs                     # read, atomic write, mtime check, conflict copy (R-020-2, R-020-3, R-020-22)
    frontmatter.rs               # header parse, line-preserving rewrite, quoting (R-020-4 to R-020-6)
    links.rs                     # wikilink extraction and graph (R-020-7, R-020-8)
    fold.rs                      # tokenizer folding and n-grams (R-020-11)
    index.rs                     # tantivy index, manifest, incremental run (R-020-9, R-020-10, R-020-23)
    store.rs                     # SQLite store, migrations (R-020-12)
    redact.rs                    # SECRET_RES port (R-020-16)
    watch.rs                     # notify watcher (R-020-14)
    embed.rs                     # feature "semantic" only (R-020-17)
    error.rs                     # error codes (R-020-21)
```
Features: `default = []`; `semantic` adds the embedding runtime and `sqlite-vec`. Tool versions are pinned in ADR
0013 (reserved) before P1 starts (PRD-000 section 9.8).

### 9.2 Write path
```text
caller -> paths::contain(p)            refuse: PATH_OUTSIDE_VAULT
       -> vault::read(p)               record (mtime_ns, size)
       -> frontmatter edit (lines only)
       -> write tmp in same dir, fsync
       -> stat(target) == recorded ?   no: write <stem>.conflict-<ts>.md, delete tmp, return CONFLICT
       -> rename(tmp, target)          failure before here leaves target intact
       -> index/store update (after commit, never before)
```
The window between the stat and the rename cannot be closed without an OS lock. Advisory locks are not honoured by
the editors that the vault is designed for (Obsidian, VS Code), so no lock is taken. The window is measured in
section 11 and listed in section 12.

### 9.3 Header rewrite
Header edits are line edits, not a parse-and-serialise round trip. The parser records the byte span of each
top-level key. A write replaces the span of the keys it sets and inserts new keys before the closing fence. Unknown
keys and nested blocks keep their bytes (R-020-5). A YAML serialiser would reorder keys and change quoting, so it is
used for reading values only.

### 9.4 Index
Tantivy holds the BM25 postings. The SQLite manifest decides what to change: a run compares the stat of each file
with the manifest, hashes only the candidates, and then updates the tantivy writer and commits once per run. A rebuild
deletes the tantivy directory and the manifest rows and indexes the whole vault. Because the index is derived, a corrupt
index is a rebuild, not a repair.

### 9.5 Alternatives rejected
- Full YAML round trip for writes (rejected: reorders keys and changes quoting, which breaks R-010-8 and R-020-5).
- An OS file lock around writes (rejected for P1: not honoured by the editors the vault is used with; the mtime check
  is the chosen mechanism, see ADR 0016).
- SQLite FTS5 as the only search engine (rejected: ADR 0003 chose tantivy for BM25 and SQLite for state).
- Embeddings on by default (rejected: binary size, first-run model download, and the hint budget; see ADR 0015).
- The default project directory of the `directories` crate (rejected: it changes the 3.x state and config locations on
  macOS and Windows; see ADR 0017).
- Watching in the CLI process (rejected: the CLI is short-lived. Watching belongs to humonad, PRD-022.)

### 9.6 Decisions
- ADR 0015 (proposed): embedding runtime (fastembed-rs or candle), model (multilingual-e5-small), vector table (sqlite-vec),
  feature flag `semantic`.
- ADR 0016 (proposed): atomic write, mtime and size check, conflict copy, no OS lock.
- ADR 0017 (proposed): per-OS state and vault directories, fixed to the 3.x locations.
- Existing ADRs this PRD implements: 0001 (Rust core), 0003 (tantivy and SQLite), 0004 (files as truth), 0007
  (core in the humona repository).

### 9.7 Code locations
- 3.x source to port: `engine/humona.py:44` (`envvar`), `:55-76` (state directory), `:125` (vault directory), `:131`
  (`SCHEMA`), `:134-140` (`REL_LAYERS`), `:150` (`SECRET_RES`), `:194` (`fold`), `:480` (`inside`), `:381-382` (atomic
  note write), `:1376-1423` (term cache keyed by mtime and size).
- New code: `core/crates/humona-core/src/` (section 9.1).

## 10. Tests
Test ids are unique across the repository (PRD-000 section 9.4). Rust tests carry `// T-020-n` above the `fn`.

| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-020-1 | security | R-020-1 | all four | Proptest over generated paths (`..`, absolute, mixed separators, `\\?\` prefixes, drive letters, case variants): every path whose canonical form leaves the root returns `PATH_OUTSIDE_VAULT`; no path inside the root is refused |
| T-020-2 | security | R-020-1 | all four | Symlink fixtures: a link inside the vault to a file outside is refused; a link inside to a note inside is accepted; a dangling link is refused without an error other than `PATH_OUTSIDE_VAULT` or not-found |
| T-020-3 | integration | R-020-2 | all four | Failpoint before the rename (test-only feature): the target bytes equal the bytes before the call; the temporary file is removed |
| T-020-4 | unit | R-020-2 | all four | The temporary file is created in the target's directory (same filesystem), asserted through the path the writer reports |
| T-020-5 | integration | R-020-3 | all four | A note is changed by a second process after the read and before the write: the write returns `CONFLICT`, the note holds the other process's bytes, the conflict file holds the intended bytes |
| T-020-6 | integration | R-020-3 | all four | No external change: the write applies, no conflict file is created |
| T-020-7 | conformance | R-020-4 | all four | The valid and invalid fixture vaults of PRD-010 R-010-2 and R-010-3: each valid note parses; each invalid case is rejected with `HEADER_INVALID` at the named key |
| T-020-8 | integration | R-020-5 | all four | Proptest: random header with unknown keys and nested blocks; after setting one key, every other line is byte-identical and the body is unchanged except trailing whitespace |
| T-020-9 | unit | R-020-6 | all four | The quoting table of PRD-010 R-010-9 (reserved words, leading indicators, `": "`, `" #"`, edge whitespace); writing a quoted value twice yields the same bytes; a CRLF input is read and written back as LF |
| T-020-10 | conformance | R-020-7 | all four | PRD-010 link fixtures: alias, heading, code span, fenced block, stem collision; the resolved edge set equals the expected file |
| T-020-11 | integration | R-020-8 | all four | Synthetic 507-note fixture with known broken links and orphans: the sets equal the expected sorted lists |
| T-020-12 | integration | R-020-9 | all four | Build the index, record the ranked lists for the golden query set and the manifest hash; delete the index directory, rebuild, compare: equal lists, equal hash |
| T-020-13 | integration | R-020-10 | all four | Run with no change: zero documents written and zero files read (counters); touch one note's mtime without changing content: zero tokenisation; change one note: exactly one document written |
| T-020-14 | conformance | R-020-11 | all four | Corpus of Latin with diacritics, German, Polish, Turkish dotted and dotless i, Cyrillic, Greek, Han, Japanese kana, Thai, Arabic: the folded output equals the output of `fold()` in `engine/humona.py:194`, except rows marked as recorded deviations; Han, kana and Thai rows produce n-grams |
| T-020-15 | migration | R-020-12 | all four | A store file created at schema version 1 (fixture) opens, migrates to the current version, and keeps every row |
| T-020-16 | unit | R-020-12 | all four | WAL mode is on after open; a store with a higher schema version opens read-only and refuses writes with `SCHEMA_TOO_NEW` |
| T-020-17 | integration | R-020-12 | all four | Rebuilding the index leaves every row of `recall_log`, `utility`, `events` and `provenance` unchanged |
| T-020-18 | unit | R-020-13 | all four | Directory resolution table with injected environment and home: `HUMONA_STATE`, `BRAIN_STATE`, default per OS, `humona` versus `brain` directory fallback, `HUMONA_VAULT`, `config.json` vault entry. Each platform runs the rows for its own OS |
| T-020-19 | migration | R-020-13 | all four | A 3.x state directory fixture (named `brain`, with `config.json`) is found and used without copying |
| T-020-20 | integration | R-020-14 | all four | Create, modify and delete events are reported; temporary names and `*.conflict-*.md` files produce no event; ten writes within 300 ms produce one event per path; a simulated watch-limit error sets `WATCH_DEGRADED` and a scan still finds the change |
| T-020-21 | integration | R-020-15 | all four | With the `semantic` feature compiled in and the setting off, the hint and search paths record zero model loads and zero socket opens |
| T-020-22 | security | R-020-16 | all four | Synthetic token-shaped strings from the fixture set written through the events, recall log and error paths: none appears in the stored or printed text; the redacted form is present |
| T-020-23 | integration | R-020-17 | M-arm64, L-x64 | With `semantic` on: the synthetic pairs fixture returns the expected top-3 from the vector table; the default build has no `fastembed`, `ort` or `candle` crate in `cargo tree` |
| T-020-24 | security | R-020-17 | all four | A model file whose SHA-256 differs from the pin is refused before it is loaded and the error names the file, not the bytes |
| T-020-25 | integration | R-020-18 | all four | `cargo clippy -- -D warnings`, `cargo fmt --check`, and a check that `humona-core` contains `forbid(unsafe_code)` in `lib.rs` |
| T-020-26 | security | R-020-19 | all four | `cargo deny check` and `cargo audit` exit 0 on the committed lockfile |
| T-020-27 | integration | R-020-20 | all four | `cargo doc` with warnings denied passes; the crate has `#![deny(missing_docs)]` |
| T-020-28 | conformance | R-020-21 | all four | Every error variant has a code; the codes in `docs/spec/` equal the codes in `error.rs` |
| T-020-29 | conformance | R-020-22 | all four | A vault stamped with schema 2 (fixture): each write call returns `SCHEMA_TOO_NEW`; a hash of every file under `memory/` is unchanged; a non-integer marker is handled as PRD-010 R-010-6 states |
| T-020-30 | integration | R-020-23 | all four | Index built with 1 worker and with 4 workers: equal manifest and equal ranked lists |
| T-020-31 | perf | R-020-24 | all four | Hint query p95 on the 507-note synthetic vault (section 11, row 1) |
| T-020-32 | perf | R-020-24 | all four | Hint query p95 on the 10k-note synthetic vault (section 11, row 2) |
| T-020-33 | perf | R-020-24 | all four | Index rebuild time on the 507-note and 10k-note vaults; incremental one-note run (section 11, rows 4 and 5) |
| T-020-34 | perf | R-020-24 | all four | Resident memory and index size on the 10k-note vault (section 11, rows 6 and 7) |
| T-020-35 | security | R-020-1, R-020-3 | all four | Race test: a symlink swapped in between containment and rename is refused by the post-rename verification, or the rename never follows it (documented outcome in section 12) |
| T-020-36 | security | R-020-16 | all four | Store and index files in the state directory are created with owner-only permissions on POSIX; on Windows the test asserts the inherited ACL is not world-readable |

Failure and edge cases (rows above): T-020-3 (fault before rename), T-020-5 (concurrent edit), T-020-6 (no
conflict on a no-op), T-020-15 (store from an older version), T-020-16 (store from a newer version), T-020-19
(legacy directory), T-020-20 (watch limit), T-020-29 (corrupt schema marker), T-020-35 (symlink race).

Coverage of requirements: R-020-1 T-020-1, T-020-2, T-020-35; R-020-2 T-020-3, T-020-4; R-020-3 T-020-5, T-020-6,
T-020-35; R-020-4 T-020-7; R-020-5 T-020-8; R-020-6 T-020-9; R-020-7 T-020-10; R-020-8 T-020-11; R-020-9 T-020-12;
R-020-10 T-020-13; R-020-11 T-020-14; R-020-12 T-020-15, T-020-16, T-020-17; R-020-13 T-020-18, T-020-19; R-020-14
T-020-20; R-020-15 T-020-21; R-020-16 T-020-22, T-020-36; R-020-17 T-020-23, T-020-24; R-020-18 T-020-25; R-020-19
T-020-26; R-020-20 T-020-27; R-020-21 T-020-28; R-020-22 T-020-29; R-020-23 T-020-30; R-020-24 T-020-31, T-020-32,
T-020-33, T-020-34.

## 11. Performance budget
The synthetic vaults are generated by a seeded script in `tests/perf/` with the same file count, length distribution
and link density as the 507-note vault, and with 312 searchable notes in the 507-note set. Numbers from the maintainer's
real vault are measured locally and are not published. "Proposal" marks a budget that has no measurement yet.

| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| 1. Hint query p95, warm, 507-note synthetic vault | < 30 ms (phase P1 check, design section 14) | 200 warm in-process calls, p95, each platform | 3.x baseline 0.20 to 0.27 s warm, real vault, 2026-11-27 (`humona hint`, process included). Rust value not measured |
| 2. Hint query p95, warm, 10k-note synthetic vault | < 30 ms (proposal) | as row 1 | not measured |
| 3. Search query p95, 10k-note synthetic vault, top 8 | < 50 ms (proposal) | 200 warm calls, p95 | not measured |
| 4. Full index rebuild, 507 notes | < 2 s (proposal) | 5 runs, median and max, cold page cache excluded | not measured |
| 5. Full index rebuild, 10k notes | < 30 s (proposal); incremental run after one changed note < 20 ms (proposal) | 5 runs; incremental: 50 changes, p95 | not measured |
| 6. Resident memory during hint, 10k notes | < 100 MB (proposal) | peak RSS, 200 hint calls | not measured |
| 7. Index size on disk, 10k notes | < 3 times the vault byte size (proposal) | `du` of the index directory | not measured |
| 8. Open of store and index reader, cold process | < 10 ms p95 (proposal) | 200 process starts of a test binary that only opens both | not measured |
| 9. Conflict window (stat to rename) | < 1 ms p99 (proposal), reported, not a pass or fail gate | 10,000 writes on a tmpfs or APFS volume, p99 | not measured |

Every row is measured on all four platforms. Row 1 is the phase P1 budget and must pass before the phase audit.

## 12. Security and privacy
- Threat: a path from a prompt or from a model reads or writes outside the vault. Mitigation: one containment function on
  every access, symlinks resolved, refusal before any I/O (R-020-1). Test: T-020-1, T-020-2.
- Threat: a symlink is swapped in between the containment check and the rename. Mitigation: the rename is to a name in
  the checked directory, and the post-rename check refuses a target that resolves outside the root. The outcome is
  recorded: the window cannot be closed on every platform without OS support. Test: T-020-35.
- Threat: a concurrent editor's change is overwritten. Mitigation: mtime and size check, conflict copy, no silent overwrite
  (R-020-3). Test: T-020-5, T-020-6.
- Threat: secret-shaped text reaches the events table, the recall log, an error message or a log line. Mitigation: one
  redaction function on every sink, which never prints the matched value (R-020-16). Test: T-020-22.
- Threat: the index and store, which contain note text, are readable by other local accounts. Mitigation: owner-only
  permissions on POSIX and the default ACL on Windows, the state directory is never inside the vault and is never synced
  by default (PRD-040). Test: T-020-36.
- Threat: a downloaded embedding model is altered. Mitigation: SHA-256 pinned in the crate, fetched only by the explicit
  install command, refused on mismatch (R-020-17). Test: T-020-24.
- Threat: a vulnerable or unlicensed dependency enters the build. Mitigation: cargo-deny and cargo-audit on the lockfile
  (R-020-19). Test: T-020-26.
- Threat: a 4.0 build with a newer store or vault writes into it. Mitigation: refuse writes (R-020-12, R-020-22). Test:
  T-020-16, T-020-29.
- Data stored, where, and how long: note text and headers are in the vault (user-owned, unchanged). The index and manifest
  are in the state directory and are rebuilt on demand. The store keeps recall, utility and event rows until PRD-050 or
  PRD-070 defines retention. Secrets never enter the vault (PRD-000 section 12, design section 3 principle 5).
- Prompt injection through recalled notes: the core returns note text as data and never interprets it. The hook output
  rules that keep recalled text inside a marked block are in PRD-021 (T-021-19).

## 13. Rollout and migration
- No user-visible change by itself. The library ships inside the 4.0-alpha binary of PRD-021 and is used only when the
  Rust engine is selected (PRD-021 R-021-11).
- The 3.x engine never reads `store.sqlite` or the tantivy directory. Deleting the index directory is a safe reset of
  derived data. Deleting `store.sqlite` loses recall, utility and event history and must be confirmed by the user.
- Rollback: select the Python engine again. Nothing the core wrote is needed by the 3.x engine, and the vault files it
  wrote follow PRD-010, so the 3.x engine reads them.
- Migration tests: T-020-15, T-020-19 (tests/migration).

## 14. Audit checklist
- [ ] PASS  [ ] FAIL  Every requirement in section 6 has at least one passing test in section 10.
- [ ] PASS  [ ] FAIL  Every test in section 10 names a requirement it proves (no orphan tests).
- [ ] PASS  [ ] FAIL  Tests fail when the feature is removed (mutation check on the key paths named below).
- [ ] PASS  [ ] FAIL  No behaviour outside section 1 and section 6 was added (scope check against the diff).
- [ ] PASS  [ ] FAIL  docs/spec error codes and the store and index descriptions match the behaviour.
- [ ] PASS  [ ] FAIL  Section 11 budgets measured on all four platforms and met (row 1 is a phase gate).
- [ ] PASS  [ ] FAIL  Section 12 security cases all have passing tests (T-020-1, T-020-2, T-020-5, T-020-22, T-020-24, T-020-26, T-020-35, T-020-36).
- [ ] PASS  [ ] FAIL  Migration tests still green (tests/migration/) and rollback verified.
- [ ] PASS  [ ] FAIL  Full suite green on all four platforms; no regression against the last release.
- [ ] PASS  [ ] FAIL  CHANGELOG entry written; ADRs 0015, 0016 and 0017 accepted for the decisions in section 9.
- Key mutation paths for this PRD: containment check in `paths.rs` (R-020-1, replace with a prefix test on the raw
  string and expect T-020-1 to fail); mtime check in `vault.rs` (R-020-3, remove and expect T-020-5 to fail); line-only
  header rewrite (R-020-5, replace with a serialiser and expect T-020-8 to fail); manifest-driven incremental index
  (R-020-10, always re-tokenise and expect T-020-13 to fail); redaction on the events sink (R-020-16, bypass and expect
  T-020-22 to fail).

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| CJK search quality with character n-grams is poor for some queries | med | med | n-gram rule is tested on a corpus (T-020-14); dictionary-based tokenizer is Q6 |
| The embedding runtime does not build on macOS x64 or increases binary size beyond budget | med | high | feature flag, off by default; semantic work is SHOULD in this PRD (R-020-17) |
| Windows mtime granularity or antivirus locking makes the conflict check fire falsely | med | med | size and mtime both checked; a false conflict writes a copy and never loses data; measured on W-x64 |
| The YAML crate chosen does not meet PRD-010 R-010-3 for reserved words | med | med | spike against PRD-010 fixtures before ADR; Q1 |
| The P1 phase is larger than its budget allows | high | high | semantic search and watcher are separable (feature and PRD-022); PRD-021 can delegate commands (its Q1) |
| Conflict window allows a lost write on a very busy vault | low | med | window measured (section 11 row 9); no lock is taken by design (ADR 0016) |
| tantivy version changes break the index format | low | low | index is derived; a version change rebuilds it (section 8) |

## 16. Open questions
- Q1: YAML crate for header reads. Options: saphyr, yaml-rust2, serde_yml. Decided by: Mesut, after a spike against
  the PRD-010 fixtures (T-020-7).
- Q2: Embedding runtime and model. Options: fastembed-rs (ONNX runtime) or candle; model multilingual-e5-small or a
  smaller alternative. Decided by: Mesut in ADR 0015.
- Q3: Does the 30 ms hint budget include process start (cold) or only the warm query? Options: warm only (this draft
  measures warm in row 1 and cold open in row 8); warm and cold. Decided by: Mesut. **Decided 2026-11-30 (Mesut): warm only, as this draft measures (row 1 warm, row 8 cold open).**
- Q4: Scoring parity or ranking parity with 3.x. Options: ranking parity on the golden set (this draft) or identical scores.
  Scores differ by construction between tantivy BM25 and the 3.x formula. Decided by: Mesut, with PRD-011 owner. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q5: Retention and cleanup of `*.conflict-*.md` files. Options: keep until the user deletes; delete after 30 days by
  `humona lint`. Decided by: Mesut. **Decided 2026-11-30 (Mesut): keep until the user deletes them; `humona lint` reports conflict copies older than 30 days.**
- Q6: CJK tokenizer. Options: character n-grams (this draft) or a dictionary tokenizer with a size cost. Decided by: Mesut
  after row 3 of section 11 is measured.
- Q7: Store file name and location. Options: `store.sqlite` in the state directory (this draft) or one store per vault.
  Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q8: Accept the conflict window without an OS lock (ADR 0016). Options: accept (this draft); lock files in the vault
  (rejected by editors). Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.0 | Approved by Mesut. Questions in section 16 that wait for a measurement, spike or phase start stay open and are decided when that point comes | Mesut (approval) |
| 2026-11-30 | 0.3 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.2 | Opus review: proposed ADR numbers renumbered to the global registry (docs/adr/README.md) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft | Claude (Haiku), review pending |
