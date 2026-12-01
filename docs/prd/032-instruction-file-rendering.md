---
id: "032"
title: "Instruction-file rendering"
status: approved
version: "4.0-beta"
phase: "P3"
owner: "Mesut"
created: 2026-11-27
updated: 2026-12-01
depends_on: ["000", "010", "022", "024", "030", "060", "061", "071"]
adrs: ["0033"]
---

# PRD-032: Instruction-file rendering

## 1. Summary
humona 4.0 renders one set of sources (the Soul summary, the memory rules and a project card
pointer) into each harness's native instruction file: `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, and a
Cursor rule file, with other harnesses added through templates. Each render writes only a delimited
managed block and leaves every byte outside it unchanged. Agent souls from PRD-061 are rendered into
each harness's agent file format where one exists. The user-visible result is `humona render`, which
reports or writes the files, and `humona render --check`, which exits non-zero when a rendered file is
stale, so CI can enforce it. Success is measured by the 22 requirements of section 6 and the tests of
section 10, in particular byte-identical content outside the block on all four platforms, and
idempotent re-renders.

## 2. Problem
Observed on 2026-11-27 in the 3.0.1 working tree (the maintainer's private engine checkout):

- The memory rules reach Claude Code through one block written by `install_claude_md()` in
  `setup/install.py:149-160`. The block is the content of `setup/CLAUDE.md` (4,511 bytes measured
  2026-11-27) between `<!-- humona:start -->` and `<!-- humona:end -->` (`setup/install.py:43`). The
  same rules are not written to any other harness. A Codex, Gemini CLI or Cursor user gets nothing.
- The 3.x writer replaces the block only on install. Nothing checks whether the block is still
  current, so a changed `setup/CLAUDE.md` silently leaves old rules in place on every machine.
- The 3.x writer finds the block with exact string search (`setup/install.py:153`). A second, hand
  edited copy of the markers, or a start marker without an end marker, is handled by falling through
  to an append. This creates duplicate rules. No test covers this case in `tests/test_humona.py`.
- There is no size budget. `setup/CLAUDE.md` is about 1,130 tokens (estimate: bytes / 4) and is
  loaded into every session of every project, so each addition to it costs every session.
- Agent definitions (`memory/0-Soul/agents/`, planned in PRD-061) have no rendering path at all.

Measurement to be taken in P3 (see section 16, Q4): the token cost of the managed block per session,
measured with the harness usage counters on the maintainer's machine.

## 3. Goals
- G1: One source produces every harness file. Changing a source changes the rendered files on the
  next `humona render`, and nothing else changes them.
- G2: A user's content outside the managed block is never modified, including its line endings.
- G3: Re-rendering unchanged sources is a no-op, and `humona render --check` is usable in CI.
- G4: Each file stays inside a token budget, and the rendering fails loudly rather than truncating.
- G5: Project and public-repository files never contain global Soul text, private content or secrets.

## 4. Non-goals
- Writing the Soul itself, its proposal and approval flow. Owned by PRD-060.
- The agent model, agent sync semantics and `humona agent sync`. Owned by PRD-061. This PRD only
  defines how an agent source is turned into a harness file.
- Harness detection and the `humona connect` capability matrix. Owned by PRD-030.
- Permission rules that decide what a harness or agent may read or write. Owned by PRD-071. This PRD
  consumes those rules and never grants anything.
- Hook injection of recalled notes at prompt time. Owned by PRD-022 and PRD-024.
- Rendering memory content (notes, episodes, cards) into instruction files. Notes are retrieved at
  runtime through recall, never copied into static files.
- Editing a harness's settings files (`settings.json`). Owned by PRD-024 and PRD-030.

## 5. Users and real scenarios
Users: Mesut (maintainer and first user); a Claude Code user who wants the rules current; a Codex or
Gemini CLI user who wants the same rules without copying them by hand; a repository maintainer who
runs `humona render --check` in CI; a user with an existing 3.x `CLAUDE.md`.

- S1: Given `setup/CLAUDE.md` was edited after the last install, when Mesut runs `humona render`, then
  the managed block of `~/.claude/CLAUDE.md` is replaced, the text above and below it is byte-identical
  to before, and a second `humona render` reports `unchanged`.
- S2: Given a user has a hand-written `AGENTS.md` with its own content and no block, when they run
  `humona render --scope project` in that repository, then the block is appended after one blank line
  and the existing text is unchanged.
- S3: Given a repository's CI runs `humona render --check`, when someone edits `0-Soul/rules.md` and
  does not render, then the check exits 1 and names the stale file, and no file is written.
- S4: Given a 3.x `CLAUDE.md` with the `<!-- humona:start -->` block from `setup/install.py`, when the
  first 4.0 render runs, then the block is replaced in place, and its content equals the 4.0 template
  output for the same source.
- S5: Given a `project` target in a repository flagged public and a private note is referenced by a
  rule by mistake, when the render runs, then it exits 6, writes nothing, and names the rule and the
  source file, not the private text.

## 6. Requirements
- R-032-1 (MUST): The renderer's only inputs are the sources listed in section 8 (`memory/0-Soul/rules.md`,
  `memory/0-Soul/SOUL.md` summary, `memory/0-Soul/agents/<name>.md`, the project id and the
  template set). Changing any other vault file leaves every rendered byte identical.
- R-032-2 (MUST): The managed block starts with `<!-- humona:start -->` and ends with `<!-- humona:end -->`,
  exactly the strings in `setup/install.py:43`. The legacy pair `<!-- brain:start -->` and
  `<!-- brain:end -->` (`setup/install.py:44`) is read and replaced once, and is never written.
- R-032-3 (MUST): Bytes before the start marker and after the end marker are unchanged. This holds for
  files with CRLF line endings, a UTF-8 BOM, trailing spaces, non-ASCII text and no final newline.
- R-032-4 (MUST): A file without a block gets the block appended after exactly one blank line, and its
  existing text is not reformatted. A missing file is created containing only the block. The bytes of
  the block for the default rules equal the bytes `setup/install.py` writes for the same text, except
  for the header line of R-032-22.
- R-032-5 (MUST): A file with a start marker and no end marker, an end marker and no start marker, two
  or more blocks, or a marker string in the text outside the block is reported as `malformed`. Such a
  file is not written, and the command exits 3.
- R-032-6 (MUST): Rendering the same sources twice writes each file once. The second run reports
  `unchanged` for every target, and file bytes and mtime are unchanged.
- R-032-7 (MUST): `humona render --check` writes no file, creates no directory and writes no audit row
  other than the single check summary of PRD-071. It exits 0 when every target is current and 1 when
  any target would change.
- R-032-8 (MUST): Each managed block's token estimate (ceiling of UTF-8 bytes divided by 4) is at most
  the budget of its scope in section 11. A block over budget makes the command exit 4 and writes no
  file in that run. Nothing is truncated silently.
- R-032-9 (MUST): Scope hierarchy is global > area > project > directory. Each scope renders only the
  sections it owns (section 9.3). Soul text appears only in global-scope targets and in agent files.
  A rule present at two scopes is reported as `duplicate`.
- R-032-10 (MUST): A target inside a repository flagged `public` in config contains only pointers and
  public-class text. If a source would place private or secret-class content into a repository file,
  the render exits 6 and writes nothing for that scope. The message names the source file and rule,
  never the matched text.
- R-032-11 (MUST): Each harness is a template file in `core/render/templates/` that declares the harness
  id, the documented instruction file name and location pattern, the block mode (`block` or
  `whole-file`), the harness documentation version it was checked against, and the agent format if any.
  A template that does not validate is rejected at load with exit 2 and a message naming the key.
- R-032-12 (MUST): A `whole-file` target is overwritten only when its first line after any frontmatter
  is the humona generated marker. A file without the marker is reported as `conflict` and exits 5. The
  only way to take over such a file is `humona render --adopt PATH`, which requires `--yes` or an
  interactive confirmation, and is an approval-only operation under PRD-071.
- R-032-13 (MUST): Writes are atomic: the new content goes to a temporary file in the same directory
  and is renamed over the target. A failure before the rename leaves the previous file intact. A
  target that is a symlink, or whose resolved path leaves the allowed target roots, is not written and
  reports `path_denied`.
- R-032-14 (MUST): Target paths come only from the template and from config keys `render.roots`. They
  never come from note content, prompts, agent sources, or MCP input. A path that tries to set a target
  through any of those inputs has no effect and is reported.
- R-032-15 (MUST): An agent source `0-Soul/agents/<name>.md` renders to each harness whose template
  declares an agent format. For Claude Code that is `~/.claude/agents/<name>.md` for global agents and
  `<repo>/.claude/agents/<name>.md` for project agents. The frontmatter keys `name`, `description`,
  `model` and `tools` are taken from the source through the template's key map. Harnesses without an
  agent format are listed in the output as `skipped` with the reason.
- R-032-16 (MUST): An agent source's requested memory permission is never written into the rendered
  file. The rendered file contains no permission mode. The requested value is reported as `requested`
  and is granted only by policy (PRD-071).
- R-032-17 (MUST): Every write made by `humona render` is recorded in the audit log of PRD-071 with the
  target path, scope, previous and new status, and the source hashes. The rendered body is never written
  to the audit log.
- R-032-18 (MUST): Before an existing block is replaced, its previous bytes are stored in the render
  history (section 8). `humona render --revert PATH` restores the stored block. It refuses when the
  text outside the block changed after the stored render, and it writes an audit row.
- R-032-19 (SHOULD): The same sources give byte-identical rendered output on macOS x64, macOS arm64,
  Windows x64 and Linux x64. Block bytes use LF; the file's existing newline style is kept outside the
  block. The written reason for the Windows-only exception, if one is needed, is recorded in
  PRD-032 section 17.
- R-032-20 (SHOULD): `humona doctor` (PRD-021) lists the status of every target in the template set,
  using the same code as `render --check`.
- R-032-21 (MAY): `humona render --diff` prints the unified diff of each managed block that would change,
  and writes nothing.
- R-032-22 (MUST): The first line inside each block is a generated header naming the source files and
  the schema version, for example `<!-- humona: generated from memory/0-Soul/rules.md; schema 1; edit the source, not this block -->`.
  The header contains no timestamp, host name or absolute path.
- R-032-23 (SHOULD): `humona render` and `humona render --check` stay inside the time budgets of
  section 11 on all four platforms. The budgets are proposals until measured (PRD-000 R-000-13).

## 7. Surfaces
### 7.1 CLI command and JSON output
```text
humona render [--check] [--diff] [--scope global|area|project|directory|agent]
              [--path PATH] [--revert PATH] [--adopt PATH] [--yes] [--json]
                                   # exit 0 ok or applied; 1 stale (--check only); 2 usage or bad template;
                                   # 3 malformed block; 4 over budget; 5 ownership conflict; 6 policy or path denied
```

`--json` output (keys are stable within schema 1; human output wording may change):

```json
{ "schema": 1,
  "ok": false,
  "targets": [
    { "path": "~/.claude/CLAUDE.md", "harness": "claude-code", "scope": "global",
      "mode": "block", "status": "updated", "tokens": 1412, "budget": 2000 },
    { "path": "<repo>/AGENTS.md", "harness": "codex", "scope": "project",
      "mode": "block", "status": "stale", "tokens": 388, "budget": 600 },
    { "path": "<repo>/.claude/agents/reviewer.md", "harness": "claude-code", "scope": "agent",
      "mode": "whole-file", "status": "skipped", "reason": "no agent format for harness gemini-cli" }
  ],
  "duplicates": [ { "rule": "rules.md#3", "scopes": ["global", "project"] } ] }
```

Allowed `status` values: `created`, `updated`, `unchanged`, `stale` (check mode), `malformed`,
`over_budget`, `conflict`, `path_denied`, `skipped`, `reverted`.

The JSON never contains rendered body text. A `rule` value is a source file and a rule index, never
the text.

### 7.2 MCP tool
- name: `render_check`; read-only: yes; input: `{ "scope"?: "global|area|project|directory|agent", "path"?: string }`;
  output: the `targets` array of 7.1 without `reason` text beyond the status; error shape: `{ "error": { "code", "message" } }`.
- name: `render_apply`; read-only: no; input: `{ "scope"?: ..., "path"?: string }`; output: the same
  shape as `humona render --json`; applies only the automatic writes of R-032-6, never `--adopt`,
  `--revert` or a write to a path outside the registered roots. Requires the `write` mode for the
  calling principal on the scope (PRD-071).
- Not exposed over MCP: `--adopt`, `--revert`, `--yes`. These are approval-only.
- The reference entries are added to `docs/spec/` (MCP reference) when this PRD is built.

### 7.3 Skill and slash command
- skill: `humona-brain` (PRD-024); at session start it calls `render_check` and, when a target is
  stale, reports which file and offers `render_apply`. It does not write instruction files on its own.
- slash command: none. Reason: rendering is maintenance that the user does through the skill or the
  CLI; a slash command for it would add a surface without a new capability.

## 8. Data and spec changes
- Sources (new, English per ADR 0010):
  - `memory/0-Soul/rules.md`: the memory rules. Initial content is the text of `setup/CLAUDE.md`
    at install time. After install it belongs to the user and is edited through the normal note flow
    (a change is an approval-only Soul-class edit under PRD-060).
  - `memory/0-Soul/SOUL.md` and `memory/0-Soul/agents/<name>.md`: owned by PRD-060 and PRD-061.
- Spec change to Memory Spec v1 (PRD-010): `rules.md` is listed as an optional file of the optional
  directory `0-Soul/` (extends R-010-15). The schema number stays 1. A 3.x engine ignores the file.
- Templates: `core/render/templates/<harness>.toml` (one file per harness; keys listed in 9.2).
- Config (`state/config.json`, PRD-021): `render.roots` (list of allowed target roots, default: the
  user's home harness directories and the registered workspace), `render.public_repos` (list of
  repository paths flagged public), `render.dirs` (directory targets opted in by the user).
- State tables (SQLite, state directory, not in the vault and not in frontmatter):
  - `render_targets(path PRIMARY KEY, harness, scope, mode, last_hash, last_status, updated_at)`
  - `render_history(id INTEGER PRIMARY KEY, path, prior_block BLOB, new_block_sha256, created_at)`
    with the retention rule of PRD-071 (never deleted automatically).
- Frontmatter: none added. Vault schema: none. `SCHEMA` stays 1.
- Migration: 3.x blocks are replaced on the first 4.0 render (R-032-2). No vault migration step.

## 9. Design notes
### 9.1 Approach
Each target is described by a template and a scope. The renderer builds the block text from the
sources, computes its token estimate, and compares it with the current file. Only the text between the
markers is replaced. The file is split into three byte ranges (before, block, after), the block is
replaced, and the result is written atomically. Check mode runs the same build and compares the result
with the file bytes without writing.

```text
sources ──► build block(scope, harness template) ──► budget check ──► compare with file bytes
                                                                   │ differs & mode=apply
                                                                   ▼
                                       before | <block> | after  ──► temp file ──► rename
```

### 9.2 Template keys
`id`, `doc_version`, `file` (path pattern), `mode` (`block` or `whole-file`), `scope_support`
(subset of global, area, project, directory), `agent_format` (optional: `path` pattern, `key_map`),
`budget` overrides (not larger than the defaults of section 11 without a written reason).

### 9.3 Scope content
- global: Soul summary (cap 1,500 characters, design section 9) and `rules.md`. Target: the harness
  user-level file (for Claude Code, `~/.claude/CLAUDE.md`).
- area: the area rules pointer only (area name and the command to read its card). Target: the area
  directory of the workspace (`<workspace>/projects/<area>/CLAUDE.md`), read by Claude Code for every
  repository below it. The conformance test checks this behaviour against the harness documentation
  version in the template.
- project: the project id, the card path and the project commands. Target: the repository root
  (`CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, the Cursor rule file). No Soul text. No content from the
  project card, only the pointer.
- directory: the directory pointer, only for paths in `render.dirs`.

### 9.4 Alternatives rejected
- Symlinking one master file into each harness location: rejected. Windows needs elevated rights for
  symlinks, harnesses differ in how they follow links, and a symlinked project file would expose the
  vault in a repository.
- A full templating engine: rejected. The block is plain text; a substitution step is enough and adds no
  dependency to the Rust core.
- Include directives (`@file`) inside the harness file: rejected for now, because support differs by
  harness and the static block is easier to audit.
- Rendering a timestamp or the last-session summary into the file: rejected. It breaks R-032-6 and sends
  per-session data into static files that are read every session.

### 9.5 Code locations
- `setup/install.py:43-44` (marker strings), `setup/install.py:149-160` (`install_claude_md`, the
  behaviour this PRD replaces; its append and replace rules are kept, see R-032-4).
- `setup/CLAUDE.md` (source of the default `rules.md`).
- `core/render/` (new, Rust core; crate layout from PRD-020). Block logic in `core/render/block.rs`,
  scope build in `core/render/scope.rs`, budget in `core/render/budget.rs`, templates loaded from
  `core/render/templates/`.

### 9.6 ADR
ADR 0033 (proposed) records the managed block contract, the ownership rule for whole-file targets and
the scope split. It is written when this PRD moves to `approved`.

## 10. Tests
| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-032-1 | golden | R-032-1 | all four | Changing an unrelated note, a log or an index leaves every rendered file byte-identical; changing `rules.md` changes only the global block. |
| T-032-2 | unit | R-032-2 | all four | Written markers equal the 3.x strings; a legacy `brain:` pair is replaced once and not written again. |
| T-032-3 | golden | R-032-3 | all four | Bytes outside the block are identical over fixtures with CRLF, BOM, trailing spaces, non-ASCII text and no final newline. |
| T-032-4 | golden | R-032-4 | all four | Missing file, file without block, and the default rules block equal the bytes `setup/install.py` writes for the same text (except the header of R-032-22). |
| T-032-5 | unit | R-032-5 | all four | Four malformed fixtures (start only, end only, two blocks, marker in body) return `malformed`, exit 3, and leave the file byte-identical. |
| T-032-6 | integration | R-032-6 | all four | Two consecutive renders: the second reports `unchanged` for all targets, with identical bytes and mtime. |
| T-032-7 | integration | R-032-7 | all four | `--check` on stale and current fixtures: no file, directory or audit change other than the summary row; exit 1 and exit 0. |
| T-032-8 | unit | R-032-8 | all four | A block at budget is written; one token over exits 4 and writes no file in the run. |
| T-032-9 | golden | R-032-9 | all four | Global and project outputs: the project output contains no line of the Soul fixture; a rule at two scopes is listed under `duplicates`. |
| T-032-10 | security | R-032-10 | all four | A public-flagged repository with a private fixture rule exits 6; afterwards the repository contains no private fixture text (grep of all files). |
| T-032-11 | conformance | R-032-11 | all four | Each shipped template validates; a template with a missing key or an unknown mode is rejected with exit 2 naming the key. |
| T-032-12 | unit | R-032-12 | all four | A whole-file target without the generated marker is `conflict` (exit 5); with the marker it is overwritten; `--adopt` without approval does nothing. |
| T-032-13 | security | R-032-13 | all four | A symlink target pointing outside the roots is `path_denied`; a crash injected before the rename leaves the old file byte-identical. |
| T-032-14 | security | R-032-14 | all four | A note body, a prompt and an MCP input each containing a target path do not change the set of written targets. |
| T-032-15 | conformance | R-032-15 | all four | An agent fixture renders to a Claude Code agent file whose frontmatter parses and has the mapped keys; `gemini-cli` (without agent format in fixture) is `skipped` with a reason. |
| T-032-16 | security | R-032-16 | all four | An agent source requesting `write` produces a file with no permission key and a `requested` report line; policy decides (PRD-071 fixture). |
| T-032-17 | integration | R-032-17 | all four | Each write creates one audit row with path, scope and status; a fixture secret placed in `rules.md` appears in no audit row. |
| T-032-18 | integration | R-032-18 | all four | Apply, then `--revert` restores the prior bytes; a revert after an edit outside the block is refused. |
| T-032-19 | golden | R-032-19 | all four | The golden set renders to identical bytes on the four platforms (CI matrix, PRD-000). |
| T-032-20 | integration | R-032-20 | all four | `humona doctor` lists each target with the status `render --check` gives for the same state. |
| T-032-21 | unit | R-032-21 | all four | `--diff` prints the block diff and leaves the file byte-identical. |
| T-032-22 | unit | R-032-22 | all four | Two renders at different fake clock values are identical; the header names the source file and schema 1 and contains no absolute path. |
| T-032-23 | migration | R-032-2, R-032-4 | all four | A 3.0.1 `CLAUDE.md` written by `setup/install.py` is replaced on the first 4.0 render; text outside the block is byte-identical to the copy on the real vault snapshot (a copy, never the live vault). |
| T-032-24 | perf | R-032-23 | all four | Render and check budgets of section 11 on the reference fixture (20 targets). |
| T-032-25 | unit | R-032-9 | all four | Global block contains Soul text only when the scope is global; area and directory blocks contain no Soul line (failure case of T-032-9). |

Failure and edge cases:
- T-032-26 (unit, R-032-5): a block with CRLF markers (`<!-- humona:start -->\r\n`) is recognised; a marker split across lines is not.
- T-032-27 (unit, R-032-8): an empty `rules.md` yields a block with the header only and passes the budget.
- T-032-28 (integration, R-032-13): two renders run concurrently on one file; one wins, the other retries, and the file is never a mix of both.

Coverage (every requirement, one line each):
- R-032-1: T-032-1
- R-032-2: T-032-2, T-032-23
- R-032-3: T-032-3
- R-032-4: T-032-4, T-032-23
- R-032-5: T-032-5, T-032-26
- R-032-6: T-032-6
- R-032-7: T-032-7
- R-032-8: T-032-8, T-032-27
- R-032-9: T-032-9, T-032-25
- R-032-10: T-032-10
- R-032-11: T-032-11
- R-032-12: T-032-12
- R-032-13: T-032-13, T-032-28
- R-032-14: T-032-14
- R-032-15: T-032-15
- R-032-16: T-032-16
- R-032-17: T-032-17
- R-032-18: T-032-18
- R-032-19: T-032-19
- R-032-20: T-032-20
- R-032-21: T-032-21
- R-032-22: T-032-22
- R-032-23: T-032-24

## 11. Performance budget
| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| `humona render` (apply, 20 targets, all unchanged) | p95 < 300 ms | 50 warm runs on the reference fixture, p95, Linux x64 and the other three platforms | not measured (proposal) |
| `humona render --check` (20 targets) | p95 < 150 ms | 50 warm runs, p95 | not measured (proposal) |
| Block token budget, global | 2,000 tokens | estimate: ceiling of bytes / 4 (checked by R-032-8) | `setup/CLAUDE.md` 4,511 bytes measured 2026-11-27, about 1,130 tokens (proposal for the budget) |
| Block token budget, area | 500 tokens | same | not measured (proposal) |
| Block token budget, project | 600 tokens | same | not measured (proposal) |
| Block token budget, directory | 300 tokens | same | not measured (proposal) |
| Per-session token cost of the global block | measured in P3 against harness usage counters | section 16, Q4 | not measured |

Budgets are checked by T-032-24 on all four platforms. The estimate is intentionally a bytes/4 proxy,
not a tokenizer, so that the result is the same on every platform (R-032-19).

## 12. Security and privacy
- Threat: Private or secret-class content placed into a repository file, which may be committed and
  published. Mitigation: a scope check that refuses private and secret classes in any repository path
  and in any public-flagged repository (R-032-10). Test: T-032-10.
- Threat: A note, prompt or MCP input sets a target path and makes the renderer write outside the
  allowed roots. Mitigation: targets come from templates and config only (R-032-14), and resolved paths
  are checked against the roots (R-032-13). Test: T-032-13, T-032-14.
- Threat: A symlink in a target directory redirects a write to another file. Mitigation: no write
  through a symlink, and the resolved path is checked before the temporary file is created. Test: T-032-13.
- Threat: Overwriting a user-owned file with the same name as a generated one. Mitigation: whole-file
  ownership marker and the `--adopt` approval rule (R-032-12). Test: T-032-12.
- Threat: An agent source requests memory permissions that the rendered file would appear to grant.
  Mitigation: the renderer never writes a permission (R-032-16); the policy of PRD-071 is the only grant.
  Test: T-032-16.
- Threat: Soul text (personal) placed into a shared or public context through a project file.
  Mitigation: Soul is limited to global targets and agent files (R-032-9). Test: T-032-9, T-032-25.
- Threat: Prompt injection carried by a rule. A rule written into `rules.md` by a note or by an agent
  would be followed in every session. Mitigation: `rules.md` and the Soul are approval-only edits (PRD-060
  and PRD-071); the renderer does not read notes. Test: T-032-1 (only the sources change output).
- Stored data: the render history holds the previous block bytes, which contain only rules and Soul
  text, never secrets (secret-class content is refused by R-032-10 before a block is built). Retention:
  never deleted automatically; `humona forget` does not touch it.

## 13. Rollout and migration
- Default: rendering is off until the user runs `humona render` or `humona connect` (PRD-030) asks to
  render. Harness files are not written during install.
- Install (PRD-091): creates `memory/0-Soul/rules.md` from `setup/CLAUDE.md` if it does not exist.
- Existing 3.x users: the first 4.0 render replaces the 3.x block in place (R-032-2, S4). Test T-032-23
  runs on a copy of the vault snapshot.
- Rollback: `humona render --revert PATH` per file, using the render history (R-032-18). A full rollback
  to 3.x restores each file from its stored prior block; text outside the block is never changed, so
  rollback does not need a settings restore.
- Feature flag: `render.enabled` in config, default `true` only after the P3 audit (PRD-000 gate).

## 14. Audit checklist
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
- Key mutation paths for this PRD: `core/render/block.rs` (marker search and the byte split; mutate
  to replace the first block from the end and T-032-3 and T-032-5 must fail); `core/render/scope.rs`
  (remove the public-repository filter; T-032-10 must fail); `core/render/budget.rs` (compare with
  `>=` instead of `>`; T-032-8 must fail); the ownership check for whole-file targets (remove the
  marker test; T-032-12 must fail).

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| A harness changes its instruction file location or the way it reads blocks | med | med | Templates declare `doc_version`; conformance test per template; `doctor` shows the mismatch (R-032-20). |
| Per-session cost of the global block grows with every rule | med | med | Budget per scope (R-032-8); token cost measured in P3 (Q4). |
| The Windows newline and encoding behaviour differs from the other platforms | med | low | LF in blocks, existing newline style kept outside; T-032-19 on four platforms. |
| The PRD is larger than P3 allows, together with PRD-030, PRD-031 and PRD-071 | med | high | The first slice is Claude Code (CLAUDE.md and agents) only; other harnesses follow after the P3 audit of this slice. |
| A user edits inside the block by hand and loses the change on the next render | med | low | The block header says the source is the place to edit (R-032-22); `--revert` restores the user's previous block. |

## 16. Open questions
- Q1: Where does the memory rules source live: `memory/0-Soul/rules.md` (this PRD) or a separate
  `memory/0-Soul/instructions/` directory. Options: (a) one file, (b) a directory for per-harness
  overrides. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q2: Should the project-level `AGENTS.md` and `CLAUDE.md` be committed to repositories by default, or
  written only to the local working tree and listed in `.gitignore`? Options: (a) commit, (b) local only,
  (c) ask per repository. Decided by: Mesut. **Decided 2026-11-30 (Mesut): (c) ask once per repository at first render and remember the answer.**
- Q3: The exact instruction file locations and agent file formats of Gemini CLI, Cursor and the other
  listed harnesses are verified against their documentation at the time of the P3 build; the template
  `doc_version` records the check. Options: (a) verify in P3 before the templates are written, (b) ship
  Claude Code only first. Decided by: Mesut.
- Q4: Is the 2,000-token global budget right? It is a proposal. It should be replaced by a measured value
  from the harness usage counters on Mesut's machine before the P3 audit. Decided by: Mesut.

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.1 | R-032-23 added for the section 11 time budgets, so T-032-24 proves a requirement (PRD-000 R-000-3, found by docs-lint) | Mesut (decision), Claude Opus 5.5 (edit) |
| 2026-12-01 | 1.0 | Approved by Mesut. Questions in section 16 that wait for a measurement, spike or phase start stay open and are decided when that point comes | Mesut (approval) |
| 2026-11-30 | 0.3 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.2 | Opus review: proposed ADR numbers renumbered to the global registry (docs/adr/README.md) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft by Claude (Haiku), review pending | Claude (Haiku) for Mesut |
