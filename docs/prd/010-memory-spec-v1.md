---
id: "010"
title: "Memory Spec v1"
status: approved
version: "4.0-alpha"
phase: "P0"
owner: "Mesut"
created: 2026-11-27
updated: 2026-12-01
depends_on: ["000"]
adrs: ["0004", "0003", "0001", "0007"]
---

# PRD-010: Memory Spec v1

## 1. Summary
PRD-010 turns the vault layout that humona 3.x writes today into a written, versioned open standard
("Humona Memory Spec" v1). It documents the directory layout, every frontmatter key the 3.x engine
writes (20 keys, with type, writer and optionality), the wikilink syntax and its resolution rule, the
body conventions, the schema marker file and the versioning rule that ties the spec to the engine's
`SCHEMA` constant. It also defines a JSON Schema 2020-12 for frontmatter, a valid and an invalid
fixture vault, and conformance tests that any implementation (the 3.x Python engine now, the Rust core
in P1) must pass. Four optional keys and one directory proposed for 4.0 are listed as optional so that
every 3.x vault stays valid. Success is measured by 18 tests (section 10; conformance, unit, integration and
security types) passing against the 3.x engine on Linux x64 and macOS arm64, except three recorded known deviations
(T-010-6, T-010-15; section 2), and by the Rust core passing the full suite in P1 without changing a fixture. This PRD changes no engine behaviour; it documents and tests the format.

## 2. Problem
Observed on 2026-11-27 in the 3.0.1 working tree (the maintainer's private engine checkout):

- The format exists only in code. The layout is in the constant `REL_LAYERS` (`engine/humona.py:134-139`),
  the frontmatter is written by at least nine call sites (`new_note` at line 1834, `write_episode` near
  line 907, `cmd_working` at line 1055, `cmd_card` at line 2278, `cmd_map` at line 2324, `ingest` at
  line 2451, `bump` at line 535, `cmd_remember --into` at line 1644, `cmd_promote` at line 1860), and
  nothing states which keys are normative.
- The schema marker name disagrees across documents. `memory/projects/humona/design-2026-11-27-rust-app.md`
  (section 4) and `VERSIONING.md` say `memory/.brain-schema.json`. The engine writes
  `memory/.humona-schema.json` (`engine/humona.py:132`) and reads the legacy name as a fallback
  (`engine/humona.py:133`, `vault_schema` at line 241). The current vault file contains
  `{"schema": 1, "written_by": "3.0.0", "stamped": "2026-11-05"}`.
- The design lists `utility` as a frontmatter key (design section 4). ADR 0003 places utility scores in
  SQLite. The two statements conflict (section 16, Q1).
- The 3.x frontmatter reader is line-based. `read_note` parses only top-level `key: value` lines and
  recognises the fence when the text starts with `---\n`. It reads with `Path.read_text`, which uses
  universal newlines, so CRLF files are converted to LF on read and their frontmatter IS read
  correctly (verified 2026-11-27 by Opus review: a CRLF fixture read back as `---\ntitle:`). The
  writer calls `write_text` without `newline=`, so on Windows it writes CRLF (inferred, measured by
  T-010-15 on W-x64). Reading back is still correct; the deviation is only the bytes on disk (git
  diffs, other tools).
- The invalid-marker path is silent. `vault_schema` returns `SCHEMA` when the marker is not an integer
  (the `except` at lines 247-248), so a corrupt marker never blocks a write. Test T-010-6 records this
  as a known deviation.
- Health baseline, measured 2026-11-27 (design section 2): `humona doctor` 27/27, 1 broken link, 43
  orphan long-term notes. Those are knowledge-graph problems that a spec makes checkable. Lint behaviour is
  defined here only where it depends on the link rule (section 9.2).

## 3. Goals
- G1: One document, `docs/spec/memory-spec-v1.md`, is sufficient to read and write a valid 3.x vault
  without the engine source.
- G2: Every key, directory and link form the 3.x engine writes is listed; nothing listed is unwritten
  without being marked read-only.
- G3: Frontmatter validity is machine-checkable with a JSON Schema 2020-12 and a YAML 1.2 parser.
- G4: The schema number in the marker file and the engine constant `SCHEMA` cannot drift apart without a
  failing test.
- G5: The 4.0 additions are optional, so a 3.x vault is valid under 4.0 and a 4.0 vault with the new
  optional keys is still readable by the 3.x engine without losing those keys.
- G6: The Rust core in P1 can pass the same conformance suite without changing the fixtures.

## 4. Non-goals
- The format of the derived indexes (`idx-*.json` caches, tantivy index, SQLite tables): they are not
  vault content and are rebuildable (ADR 0003, ADR 0004). Owner: PRD-020.
- The state directory (sensory trace, ledger, config, lock). It is machine-local and never synced. Owner: PRD-022.
- The MCP tool surface and the CLI and JSON output reference. Owners: PRD-023 and PRD-021. Spec v1
  defines only the vault.
- Sync, encryption and conflict copies (`.conflict` files, design section 5). Owners: PRD-040, PRD-041.
  Spec v1 says only that the 3.x `*.md merge=union` rule exists (`.gitattributes`).
- The 4.0 directory `0-Soul/` and agent files. Owner: PRD-060, PRD-061. Spec v1 lists them as optional (section 9.6).
- Any change to 3.x behaviour. The 3.x defects found while writing this PRD (section 2) are recorded and
  tested as known deviations; fixing them is owned by PRD-011 (golden set records them) or the 4.0 core (PRD-020).
- Language policy. The rule that the vault is written in English is a user policy enforced by the
  engine (`TestWrittenInEnglish`), not a format rule. Spec v1 does not normatively require English (section 16, Q8).

## 5. Users and real scenarios
Users of this PRD are: the maintainer writing the Rust core (P1); the author of a third-party tool that
reads or writes a vault (an editor plugin, an MCP client, a script); and the auditor of every later PRD
that touches a note.

- Given a vault written by 3.0.1 on macOS, when a tool that follows only the spec reads a note with
  `tags: [semantic, global]` and `recall_count: 0`, then it reads `recall_count` as the integer 0 and the
  tags as two strings.
- Given a vault whose marker says `{"schema": 2}`, when the 3.0.1 engine runs `humona remember`, then the
  command is refused, exits non-zero, and no file under `memory/` changes (byte comparison).
- Given a note edited in Obsidian that adds `aliases: [Deploy]` and a nested `metadata:` block, when
  `humona recall` bumps `recall_count`, then `aliases` and the nested block are byte-identical after the
  rewrite.
- Given a note whose body contains `[[projects/humona/map|map]]` inside a code span, when the link graph is
  built, then no edge is created from that span.

## 6. Requirements
- R-010-1 (MUST): The spec lists every layout directory, frontmatter key, link form and marker field that the 3.x engine writes or reads, with its writer, type and optionality. Keys that are read but never written are marked read-only.
- R-010-2 (MUST): The JSON Schema 2020-12 (`docs/spec/schema/frontmatter.schema.json`) accepts every note of the valid fixture vault and rejects every case of the invalid fixture vault at the JSON pointer named in the fixture table.
- R-010-3 (MUST): Frontmatter is read as YAML 1.2 core schema. Dates and reserved words (`on`, `off`, `yes`, `no`, `true`, `false`, `null`, `~`) are strings unless quoted differently; YAML tags (`!!python/...`, `!local`) are rejected, not constructed.
- R-010-4 (MUST): The directory names in the spec equal the values of `REL_LAYERS` in the engine. A test fails if either side changes without the other.
- R-010-5 (MUST): The marker is `memory/.humona-schema.json`. `memory/.brain-schema.json` is read as a fallback and never written. A vault with no marker is schema 1. The stamped value is a JSON integer.
- R-010-6 (MUST): An engine whose `SCHEMA` is lower than the vault's stamped schema reads the vault, refuses every write, exits non-zero, and leaves every file under `memory/` byte-identical.
- R-010-7 (MUST): Wikilinks resolve by the rule in section 9.2: target is the last path segment without `.md`, matched exactly against file stems; alias (`|x`) and heading (`#x`) parts are ignored; links inside code spans and fenced code blocks create no edge.
- R-010-8 (MUST): Unknown frontmatter keys and nested blocks survive a header rewrite. The lines of the header that the writer does not change are byte-identical before and after.
- R-010-9 (MUST): Writers quote a value when YAML 1.2 would read it differently from the string written: reserved words, a leading indicator character, `": "`, `" #"`, leading or trailing whitespace. Quoting is idempotent: writing a quoted value again does not add quotes.
- R-010-10 (MUST): A write replaces the note atomically: the new content is written to a temporary file in the same directory and then renamed over the note. A failure before the rename leaves the previous note intact.
- R-010-11 (MUST): The spec version and the marker integer move together under the rule in section 9.5. A test fails when the spec's stated schema number differs from the engine's `SCHEMA`.
- R-010-12 (MUST): A header rewrite never changes the body except for trailing whitespace. A note without frontmatter is valid; a read command that bumps a counter may add a header, and the body stays the same.
- R-010-13 (MUST): Readers accept both LF and CRLF line endings for the fences and for every header line.
- R-010-14 (SHOULD): Writers write LF line endings on every platform. Written reason for a partial state: 3.x on Windows is expected to write CRLF (section 2); the 4.0 core must meet this, and the 3.x result is recorded as a known failure in PRD-011.
- R-010-15 (MUST): The proposed 4.0 optional keys (`provenance_session`, `provenance_agent`, `provenance_model`, `confidence`) and the optional directory `0-Soul/` are optional. A vault that uses them validates, and a 3.x engine that reads and rewrites such a note keeps those keys (R-010-8).
- R-010-16 (MUST): The shared vault (`shared/memory/`, read-only to the engine) uses the same layout and rules. Writes into it are refused.
- R-010-17 (MAY): The marker file may carry additional fields (for example `spec`). Readers ignore marker fields they do not know.

## 7. Surfaces
### 7.1 CLI command and JSON output
PRD-010 adds no command and no flag. Spec v1 governs what the existing commands read and write. The
commands that touch the format are: `remember` (`--into`, `--supersedes`, `--private`, `--source`,
`--valid-from`, `--valid-until`), `recall`, `episode`, `working`, `card`, `map`, `ingest`, `promote`,
`archive`, `forget`, `lint`, `links`, `index`, `doctor --fix`, `migrate`. Their exit codes and JSON are
documented in PRD-021 (`docs/spec/cli.md`). The format-level exit requirement is R-010-6 (refusal is
non-zero) and is tested in PRD-011 golden cases.

```text
humona remember -t semantic "Title" "body"      # exit 0 on ADDED / UPDATED / SUPERSEDED / SIMILAR EXISTS (3.x prints and returns)
humona lint --json                               # keys: broken_links, orphans, stale, expired, not_in_english, ...
```
```json
{ "humona": "3.0.1", "command": "lint", "notes": 0, "broken_links": [], "orphans": [] }
```
The `humona` field carries the engine version, as `out_json` writes it. No JSON field is added by PRD-010.

### 7.2 MCP tool
Not applicable to the format. The MCP tools (`search`, `recall`, `facts`, `remember`; `mcp_call` in
`engine/humona.py`) are documented in PRD-023 (`docs/spec/mcp.md`). Spec v1 requires that a note
returned by any tool is a valid v1 note (R-010-2), and nothing more.

### 7.3 Skill and slash command
Not applicable. Skills and slash commands do not change the format. The rules block written into
`CLAUDE.md` (`RULES_START`/`RULES_END`) describes the CLI and is owned by PRD-024.

## 8. Data and spec changes
- Spec files added (by implementation of this PRD, not by this document): `docs/spec/memory-spec-v1.md`,
  `docs/spec/schema/frontmatter.schema.json`, and the spec index entry in `docs/spec/README.md`
  (currently a stub, which this PRD does not edit).
- Fixtures added: `tests/conformance/fixtures/vault-valid-v1/`, `tests/conformance/fixtures/vault-invalid-v1/`
  (each case a separate folder, with `EXPECTED.md` listing the expected JSON pointer per case),
  `tests/conformance/fixtures/vault-crlf-v1/` (R-010-13, valid content with CRLF endings).
- Engine change: none. `SCHEMA` stays 1. `REL_LAYERS`, `vault_schema`, `guard_schema`, `read_note` and
  `write_note` keep their current behaviour; PRD-010 documents them.
- Vault schema impact: none. Existing vaults stay schema 1.
- Frontmatter keys: 3.x writes 20 keys (table in section 9.3). Proposed 4.0 optional keys: 4 (section 9.6).
  No key is removed.
- Migration: none for 3.x. 4.0 migration (PRD-090) reads a 3.x vault unchanged; the conformance suite
  runs on a copy of the real vault there.

## 9. Design notes
### 9.1 Scope and conformance terms
A vault is a directory with a `memory/` subdirectory. A note is a UTF-8 file with the extension `.md`
under a layout directory (section 9.4). Conformance terms: MUST, SHOULD, MAY as in RFC 2119. An
implementation conforms when it passes the conformance suite (`tests/conformance`) and the JSON Schema
check, with no fixture changed.

### 9.2 Wikilinks
A link is `[[` followed by target text, then optionally `|alias` or `#heading`, then `]]`. The target
used for resolution is the text after the last `/`, with a trailing `.md` removed and surrounding space
trimmed (`link_target`, `engine/humona.py:2016`). Resolution matches that target exactly against the file
stems of all notes (`link_graph`, line 2021). Backlinks are derived and never stored. A link inside an
inline code span or a fenced block is ignored (`link_graph`, `engine/humona.py:2021`, the `prose` substitution).

Forms: `[[stem]]`, `[[stem|alias]]`, `[[projects/<id>/_card|<id>]]` (the form the engine writes in
footers), `[[stem#heading]]`.

### 9.3 Frontmatter keys written by 3.x
The 20 keys below are the complete set the 3.x engine writes (derived from the write sites listed in
section 2). Type is the type of the value as it appears in the file. A plain scalar that looks like an
integer is written unquoted and reads as an integer under YAML 1.2.

| Key | Type as written | Written by | Meaning |
|---|---|---|---|
| `title` | string | `new_note`, `ingest` | Human title; falls back to the file stem when absent |
| `type` | string | every writer | Long-term: `semantic`, `episodic`, `procedural`. Others: `short-term`, `working`, `project`, `map`, `knowledge` |
| `project` | string | `new_note`, episodes, working, card, map, ingest | Project id, or `global` |
| `created` | date `YYYY-MM-DD` | `new_note`, episodes, card | Day the note was created |
| `updated` | date `YYYY-MM-DD`, or `YYYY-MM-DD HH:MM` for working memory | `--into`, working, map | Last deliberate write |
| `recall_count` | integer | `new_note` (0), `bump` | Number of times the note was recalled |
| `last_recalled` | date | `bump` | Day of the last recall |
| `tags` | flow sequence of strings, `[a, b]` | `new_note`, episodes, working, card, map, ingest | Kind, project and user tags; `--kind` is stored here, not as a key |
| `private` | string `"true"` (YAML 1.2 boolean `true` is also accepted on read) | `new_note` with `--private` | Note lives under `private/` and is never synced |
| `supersedes` | string, relative path | `new_note` with `--supersedes` | The note this one replaces |
| `superseded_by` | string, relative path | `new_note` (on the old note) | Forward pointer; the note ranks low |
| `superseded` | date | `new_note` (on the old note) | Day it was superseded |
| `source` | string | `--source`, `ingest` | Where the content came from (a path or URL); `ingest` writes an absolute path |
| `valid_from` | date | `--valid-from` | First day the fact is true |
| `valid_until` | date | `--valid-until` | Last day after which the note is not injected |
| `promoted` | string `"true"` | `cmd_promote` | Distillation into long-term memory has been recorded |
| `session` | string (hooks truncate the session id to 8 characters) | episodes | Session the episode came from |
| `path` | string, absolute path | card | Project root on the machine that wrote the card (machine-specific, section 16, Q3) |
| `corpus` | string | `ingest` | Name of the ingested corpus |
| `chunk` | string (integer) | `ingest` | Chunk number within the source file |

Read-only (read by the engine, never written by 3.x):
- `name`, `description`: Claude Code auto-memory notes use them. `description` is the gist when present.
- `gist`: read by `fact_rows` (`engine/humona.py`). No 3.x writer sets it.
- `metadata:` (a nested block, for example `metadata: {type: user}`): preserved on rewrite (R-010-8), not parsed.

### 9.4 Layout
```text
<vault>/memory/
  .humona-schema.json        marker (section 9.5)
  index.md                   generated by `humona index`; not a note
  board.md                   generated by `humona board`; not a note
  1-ShortTerm/               episodes: <YYYY-MM-DD>_<project>_<session>.md
  2-Working/                 working memory: <project>.md
  3-LongTerm/Core/           user and Claude Code notes; `index` writes a MEMORY.md per other layer and does not write into Core
  3-LongTerm/Semantic/       facts
  3-LongTerm/Episodic/       things that happened on a date
  3-LongTerm/Procedural/     repeatable actions
  projects/<project>/        _card.md (project card), map.md (code map)
  knowledge/<corpus>/        ingested chunks; the directory is rebuilt whole by `ingest`
  private/<layer>/           notes with private: "true"; never synced
  Archive/                   archived notes, flat, original file name
```
Layer names map to these paths in `REL_LAYERS` (`engine/humona.py:134-139`): `short`, `working`, `core`,
`semantic`, `episodic`, `procedural`, `projects`, `archive`, `private`, `knowledge`.

State outside the vault is not spec content: sensory trace, ledger, config, lock and `idx-*.json` caches
live in the machine-local state directory (`_state_dir`, line 51).

A shared vault (`HUMONA_SHARED` or the `shared` command) has the same layout under `shared/memory/` and is
read-only to the engine (R-010-16).

File names: `slug(title)` (`engine/humona.py:209`): the title is folded (lowercased, combining marks
removed, `ß` to `ss` and similar, line 194), non-word runs become `-`, `_` becomes `-`, leading and trailing
`-` are removed, the result is cut to 60 characters, and an empty result becomes `note`. A name already
taken gets `-2`, `-3`, and so on.

### 9.5 Schema marker and versioning
The marker is `memory/.humona-schema.json`, a JSON object. Its required field is `schema`, a JSON integer.
The 3.x engine also writes `written_by` and `stamped`; both are informational. The legacy name
`memory/.brain-schema.json` is read if the canonical file is absent (`SCHEMA_FILE_OLD`, line 133).
A vault with no marker is schema 1 (the docstring of `vault_schema`, line 242).

Rule (R-010-11):
- The spec number and the marker integer are equal to the engine constant `SCHEMA` (`engine/humona.py:131`).
  Spec v1 is `schema: 1`.
- `SCHEMA` increases (a MAJOR change under VERSIONING.md) only when an older engine would misread a note or
  drop data it does not understand. A change that only adds optional keys, optional directories or marker
  fields does not increase `SCHEMA`; it is a spec minor version and a CHANGELOG entry (section 17).
- An engine refuses writes when the marker is greater than `SCHEMA` (`guard_schema`, line 262). The spec
  adds that an engine whose marker cannot be parsed as an integer refuses writes. 3.x does not do this
  today (section 2): T-010-6 records the 3.x result as a known deviation.

### 9.6 Optional 4.0 additions
Proposed by the design (section 4) and not written by 3.x. All are optional (R-010-15). A 3.x vault
remains valid without them.
- `provenance_session` (string), `provenance_agent` (string), `provenance_model` (string): flat keys
  instead of a nested `provenance:` block, because the 3.x reader is line-based and must keep round-tripping
  the header (R-010-8).
- `confidence` (number, 0 to 1).
- `0-Soul/` (directory, `SOUL.md`, `agents/`): optional; absence is valid. Soul files are written in English
  (design section 17, answer 10).
- `0-Soul/rules.md` (optional): the single source of the memory rules that PRD-032 renders into each
  harness's instruction file.
- `.humona/` (reserved directory at the vault root): `policy.toml` (PRD-071). Readers ignore unknown files
  in it; writers other than humona must not create files there.
- Not added: `utility`. The design lists it in section 4; ADR 0003 places utility scores in SQLite, and
  design principle 2 keeps derived state out of notes. PRD-050 proposes ADR 0043 with the same answer;
  Q1 in section 16 asks Mesut to confirm.

### 9.7 Writer and reader rules
Writers (3.x as it stands, and the 4.0 core):
- Build the header from the keys above; quote values by the rules of R-010-9 (`yaml_scalar`, line 303;
  `YAML_RESERVED`, line 299).
- Keep every header line the writer does not change (`merge_header`).
- Replace the file atomically (`write_note`, line 368: temporary file `.name.tmp`, then `os.replace`).
- Write LF (SHOULD, R-010-14).

Readers:
- Accept LF and CRLF (MUST, R-010-13).
- Parse the header as YAML 1.2 core schema and reject tags (R-010-3). The 3.x reader is a line-based
  subset that handles only top-level scalars (`read_note`, line 333); the spec does not require it to parse
  more, only to keep what it cannot parse.
- Treat the body as untrusted data. Text from a note can be injected into a model prompt; the hooks wrap
  it in an element and neutralise any text that closes one (`block`, line 438; test
  `test_a_note_cannot_close_our_tags`).

### 9.8 Alternatives rejected
- YAML 1.1 frontmatter: rejected. Its scalar rules read `on`/`off` as booleans and `2026-11-27` as a
  timestamp, which the 3.x engine works around by quoting (line 299).
- Nested frontmatter for the 4.0 keys: rejected for now. The 3.x reader is line-based; flat keys
  round-trip through it (R-010-15).
- JSON frontmatter or a single JSON file per note: rejected. Obsidian, GitHub and every editor read the
  Markdown-with-YAML form (ADR 0004).
- A database as the authoritative store: rejected (ADR 0004).
- Putting `utility` in notes: rejected pending Q1 (ADR 0003).

### 9.9 Code locations
- `engine/humona.py:131-139`: `SCHEMA`, marker paths, `REL_LAYERS`.
- `engine/humona.py:241-249`: `vault_schema` (silent fallback on an unreadable marker).
- `engine/humona.py:262-274`: `guard_schema` (refusal to write a newer vault).
- `engine/humona.py:277-296`: `rel`, `is_shared`.
- `engine/humona.py:299-332`: `YAML_RESERVED`, `KEY_RE`, `yaml_scalar`, `yaml_value`.
- `engine/humona.py:333-346`: `read_note`; `merge_header` directly after it (around line 350).
- `engine/humona.py:368-380`: `write_note`.
- `engine/humona.py:1820-1852`: `new_note` (the long-term writer).
- `engine/humona.py:2012-2034`: `LINK_RE`, `link_target`, `link_graph`.
- `tests/test_humona.py`: `TestFrontmatter` (line 266), `TestWrittenInEnglish` (around line 851),
  `TestBackwardCompatibility`, `TestSharedVault` (line 1186 area).

## 10. Tests
| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-010-1 | conformance | R-010-1 | all four | Run the golden scenario set (PRD-011) against the 3.x engine; the set of keys written equals the 20 keys of section 9.3, and every read-only key is marked read-only in the spec |
| T-010-2 | conformance | R-010-2 | all four | JSON Schema 2020-12 (dev-only validator, pinned) accepts every note of `vault-valid-v1` |
| T-010-3 | conformance | R-010-2 | all four | Each case of `vault-invalid-v1` fails validation, and the error pointer equals the one in `EXPECTED.md` |
| T-010-4 | conformance | R-010-3 | all four | YAML 1.2 core parse of every header in the valid fixture and in golden output: dates and `on`/`off`/`yes`/`no` are strings; `recall_count` is an integer; a fixture with `!!python/object` is rejected |
| T-010-5 | unit | R-010-4 | all four | The `REL_LAYERS` values read from `engine/humona.py` equal the directory names of section 9.4 |
| T-010-6 | unit | R-010-5 | all four | Marker precedence (canonical, then legacy); absent marker is schema 1; `.brain-schema.json` is never written; a non-integer marker is reported as a known 3.x deviation (expected result: `SCHEMA` returned, no refusal) |
| T-010-7 | integration | R-010-6 | all four | A vault stamped `{"schema": 2}`: reads succeed; `remember`, `recall` (with bump), `working`, `card` each exit non-zero; SHA-256 of every file under `memory/` is unchanged |
| T-010-8 | unit | R-010-7 | all four | Table of twelve link forms (`[[a]]`, `[[a|b]]`, `[[p/a|b]]`, `[[a#h]]`, `[[a.md]]`, link in backticks, link in a fenced block, and others) resolves to the expected edges |
| T-010-9 | unit | R-010-8 | all four | A note with `aliases:`, a nested `metadata:` block and a comment line survives `recall`; every header line not changed by the writer is byte-identical |
| T-010-10 | unit | R-010-9 | all four | Quoting table: `on`, `null`, `Deploy: part two`, `#tag`, `- item`, `[x`, leading space; each is quoted; writing the quoted value again adds no quotes |
| T-010-11 | unit | R-010-10 | all four | `os.replace` is patched to raise; the previous note content is unchanged afterwards |
| T-010-12 | unit | R-010-11 | all four | `docs/spec/memory-spec-v1.md` states `schema: 1`; the value equals `SCHEMA`; the CHANGELOG (section 17) has an entry for every value of `SCHEMA` ever released |
| T-010-13 | conformance | R-010-12 | all four | A headerless note with a body of two paragraphs and a trailing blank line: after `recall`, the body equals the original except trailing whitespace; the header contains only `recall_count` and `last_recalled` |
| T-010-14 | conformance | R-010-13 | all four | `vault-crlf-v1` (CRLF endings) parses to the same frontmatter as its LF twin. Expected to pass on 3.x (universal-newline read) and on the 4.0 core |
| T-010-15 | conformance | R-010-14 | W-x64 (critical), all four | A note written by `remember` on the platform contains no byte 0x0D. Expected result on 3.x Windows: failure (section 2, inferred). Recorded, not hidden |
| T-010-16 | conformance | R-010-15 | all four | `vault-valid-v1` includes a note with `provenance_session`, `provenance_agent`, `provenance_model`, `confidence`, and a `0-Soul/SOUL.md` file: the schema accepts them; the 3.x engine reads and rewrites the note and keeps all four keys |
| T-010-17 | conformance | R-010-16 | all four | The shared-vault fixture has the section 9.4 layout under `shared/memory/`; `remember --into` against a shared note is refused with exit non-zero and the file hash is unchanged |
| T-010-18 | unit | R-010-17 | all four | The marker with an extra field `"spec": "1.0"` is read as schema 1 with no warning; the engine does not write the extra field back |

Coverage (requirement to tests; 3.x parity tests in PRD-011 also cover several rows and are listed there):
- R-010-1: T-010-1
- R-010-2: T-010-2, T-010-3
- R-010-3: T-010-4
- R-010-4: T-010-5
- R-010-5: T-010-6
- R-010-6: T-010-7
- R-010-7: T-010-8
- R-010-8: T-010-9, T-010-16
- R-010-9: T-010-10
- R-010-10: T-010-11
- R-010-11: T-010-12
- R-010-12: T-010-13
- R-010-13: T-010-14
- R-010-14: T-010-15
- R-010-15: T-010-16
- R-010-16: T-010-17
- R-010-17: T-010-18

Failure and edge cases:
- Failure cases: T-010-3 (invalid fixture rejected), T-010-4 (YAML tag rejected), T-010-6 (marker
  edge cases), T-010-7 (newer vault refused), T-010-11 (write fault), T-010-14 and T-010-15 (CRLF and
  line-ending deviations), T-010-17 (shared vault write refused).
- Edge cases: T-010-8 (links in code spans and fences), T-010-10 (quoting edge values), T-010-13 (headerless note).
- Security cases of section 12 are T-010-4, T-010-8, T-010-7, and the PRD-011 parity tests named in section 12.

## 11. Performance budget
| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| Conformance suite run time (valid and invalid fixtures, T-010-1 to T-010-18, excluding the golden run) | under 10 s on Linux x64 | one warm run, wall clock | not measured; no code exists yet |
| Frontmatter parse cost of one note | not a budget of this PRD; owned by PRD-020 (hint p95 under 30 ms) | see PRD-020 | 3.x: `hint` 0.2 to 0.27 s warm on 507 files (design section 2, 2026-11-27) |

The format itself has no runtime cost to budget. The parse budget is measured where it is paid (PRD-020).

## 12. Security and privacy
- Threat: a note's body injects instructions into the model through recall. Mitigation: body text is
  data; hooks wrap it in an element and neutralise text that closes that element (`block`, line 438).
  Test: `TestInjectedContext` in PRD-011 parity set (T-011-16 to T-011-18), and T-010-8 for code-span links.
- Threat: a secret written into a note through `source`, `path` or a body. Mitigation: `SECRET_RES`
  redaction before storage (`engine/humona.py:150`); the secret scan of doctor. Test: parity
  `test_secrets_are_masked_before_storage` (T-011-71, PRD-011 parity set), and the
  card `path` value is the only machine path written by default (section 16, Q3).
- Threat: a YAML tag executes or constructs an object in a reader. Mitigation: R-010-3 rejects tags.
  Test: T-010-4.
- Threat: a crafted marker forces a write into a newer vault. Mitigation: `guard_schema` refuses writes
  when the marker is greater than `SCHEMA`. Test: T-010-7. The 3.x silent fallback on a non-integer marker
  (section 2) is recorded and tracked in Q10.
- Threat: a link or a note path escapes `memory/`. Mitigation: model-chosen paths go through `inside()`
  (`engine/humona.py:480`). Test: parity `TestConfinement` (T-011-68) and `TestMemoryTool` (T-011-62 to 67).
- Stored: notes in the vault, for as long as the user keeps them; machine-local state outside the vault
  (not spec content). Secrets never go into the vault.

## 13. Rollout and migration
- Default: the spec is documentation plus tests. No engine default changes. The 3.x engine behaves as it does today.
- Existing 3.x vaults: unchanged. No migration step. The schema stays 1.
- Known 3.x deviations (sections 2 and 10: T-010-6, T-010-15): recorded as known failures in the
  golden set (PRD-011). Fixing them in 3.x is a decision for Mesut (section 16, Q2). The 4.0 core (PRD-020)
  must pass them.
- Rollback: delete the spec files and fixtures; no vault state depends on them.
- 4.0 migration (PRD-090) keeps note files byte-identical (ADR 0004).

## 14. Audit checklist
Filled in by the auditor, not the author. The author leaves the boxes empty.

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
- [ ] PASS  [ ] FAIL  Spec key inventory (section 9.3) equals the keys written by the engine, as T-010-1 reports.
- [ ] PASS  [ ] FAIL  The spec does not list `utility` as a key, or Q1 is decided in the spec's favour with an ADR.
- [ ] PASS  [ ] FAIL  Known deviations (T-010-6, T-010-15) are recorded as known failures, not removed from the suite.
- [ ] PASS  [ ] FAIL  The JSON Schema and the spec agree: every key in section 9.3 has a schema entry, and no schema entry is absent from section 9.3.
- Key mutation paths for this PRD: `REL_LAYERS` (engine line 134), `guard_schema` (line 262), `link_target`
  (line 2016), `yaml_scalar` (line 303), `write_note` (line 368).

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| The spec is written from the 3.x code and freezes its bugs (CRLF write, silent marker fallback) | high | med | Known deviations are named and tested as failures (section 10); 4.0 must pass them |
| The JSON Schema and the YAML reader disagree on dates or booleans | med | med | T-010-4 parses with a YAML 1.2 parser; the reserved-word rule (R-010-9) is tested |
| The 4.0 optional keys drift into required keys | med | high | R-010-15 and T-010-16 test that a 3.x-valid vault stays valid and a 3.x engine keeps the keys |
| `utility` lands in notes and breaks ADR 0003 | med | med | Q1 blocks it until Mesut decides; the audit checks section 14 |
| The spec is larger than P0 allows | low | med | P0 scope is the document, the schema, two fixtures and 18 tests; sync, encryption and Soul are out |

## 16. Open questions
- Q1: `utility` in frontmatter or in SQLite. The design (section 4) lists it as a key; ADR 0003 puts utility in SQLite. Options: (a) keep utility out of notes, as this PRD proposes; (b) add it as an optional key and update ADR 0003. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q2: Fix the 3.x CRLF write deviation (section 2, T-010-15) in a 3.1 patch, or only in the 4.0 core? Options: 3.1 patch (small, applies to Windows users now); 4.0 core only. Decided by: Mesut, before PRD-011 records its golden results. **Decided 2026-11-30 (Mesut): fix CRLF in a 3.1 patch.**
- Q3: The card `path` key (`cmd_card`, line 2278) stores the absolute project root of the machine that wrote it. Options: keep it (sync will carry a machine path); move it to the state directory; mark it private. Decided by: Mesut, at PRD-040. **Decided 2026-11-30 (Mesut): move the card `path` to the state directory, so no machine path is synced.**
- Q4: Project id character set. 3.x does not restrict it (`project_of`, line 413). Options: leave unrestricted; or a SHOULD for new projects: `^[a-z0-9][a-z0-9._-]*$`. Decided by: Mesut. **Decided 2026-11-30 (Mesut): a SHOULD for new project ids: `^[a-z0-9][a-z0-9._-]*$`; existing ids keep working.**
- Q5: Schema bump policy. This PRD proposes that additive optional keys do not bump `SCHEMA` (section 9.5). Confirm, since it sets how often a MAJOR release is needed. Recommended: confirm. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q6: Literal form of `private`. 3.x writes the string `"true"`. Options: keep the string and accept the boolean on read (this PRD); or move to a boolean in 4.0 with a migration. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q7: `$id` of the JSON Schema. A URL needs a domain Mesut controls, which is not yet chosen. Options: a relative `$id` until the domain is chosen. Decided by: Mesut. **Decided 2026-11-30 (Mesut): a relative `$id` until a domain is chosen.**
- Q8: Language. The rule that the vault is English is enforced by the engine (`TestWrittenInEnglish`; `NON_ENGLISH_HINTS` sits beside `FACT_LAYERS` in `engine/humona.py`). It is a policy, not a format rule, so the spec does not require it. Confirm, or make it a SHOULD. Decided by: Mesut. **Decided 2026-11-30 (Mesut): a policy, not a format rule; the spec does not require English, and the default stays English.**
- Q9: `gist` is read by `fact_rows` but no 3.x writer sets it. Options: remove the read, or document it as an optional key. Decided by: Mesut, at PRD-010 implementation.
- Q10: Non-integer marker. 3.x treats it as the current `SCHEMA` and writes (section 2). Options: refuse writes (this PRD's rule, a 3.x behaviour change), or keep 3.x behaviour and record it. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.0 | Approved by Mesut. Questions in section 16 that wait for a measurement, spike or phase start stay open and are decided when that point comes | Mesut (approval) |
| 2026-11-30 | 0.4 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.3 | Opus review: reserved `0-Soul/rules.md` (PRD-032) and `.humona/policy.toml` (PRD-071) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.2 | Opus review: CRLF read deviation removed (read_text uses universal newlines, verified); only the CRLF write deviation stays | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft from the 3.0.1 engine code, the design (sections 4, 13, 17-19), ADRs 0001, 0003, 0004, 0005, 0007 and PRD-000 | Claude (draft for Mesut) |
