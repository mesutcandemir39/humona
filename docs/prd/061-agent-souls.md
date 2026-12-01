---
id: "061"
title: "Agent souls and sync"
status: approved
version: "4.0-beta"
phase: "P5"
owner: "Mesut"
created: 2026-11-27
updated: 2026-12-01
depends_on: ["000", "010", "030", "032", "060", "071"]
adrs: ["0005", "0010", "0049"]
---

# PRD-061: Agent souls and sync

## 1. Summary
PRD-061 gives each subagent its own identity file, `0-Soul/agents/<name>.md`. The file has a
frontmatter (role, scope, model, tools, tone, memory permission) and a body that is the agent's
character. `humona agent new|list|show|sync|fork|remove` manages these files, and `humona agent sync`
writes the harness's own agent files: `~/.claude/agents/<name>.md` for global agents and
`<repo>/.claude/agents/<name>.md` for project agents, plus other harnesses through the PRD-032 adapters.
`0-Soul/agents/README.md` lists every agent and every place it is installed, and `humona doctor` reports
any drift between a soul file and its installed copy. The orchestrator Soul (PRD-060) names the agents
and says when to delegate to which one. Success is measured by `humona agent new test --scope
project:humona` creating the soul file and the repository agent file in one run, and by `humona doctor`
turning FAIL when either file is edited or removed by hand.

## 2. Problem
Observed on 2026-11-27 (memory note `plan-2026-11-27-real-use-fixes`, phase 3, item 14; design section 9):

- Subagents are defined by hand in `~/.claude/agents/` and in project `.claude/agents/`. Their
  instructions, tone and tool lists are not versioned with the vault, and they drift from one another
  without a record.
- The same agent character is needed in more than one harness (Claude Code now, others later), and each
  copy is written by hand.
- Nothing states which agent should take which kind of work. The orchestrator has no list to delegate
  from, so delegation decisions are made from memory each session.

## 3. Goals
- G1: Every subagent has one source file in the vault, in English, that Mesut can edit and fork.
- G2: One command writes the harness files from that source, and the write is all-or-nothing.
- G3: Drift between a source and an installed file is visible in `humona doctor` with exit code 1.
- G4: Writes outside the vault happen only through `humona agent sync`, never through an MCP write
  without approval.
- G5: The orchestrator Soul references agents that exist.

## 4. Non-goals
- The orchestrator Soul and its injection. Owned by PRD-060.
- Running agents, worktrees, run state and merges. Owned by PRD-062.
- The rendering engine for other harnesses' formats. Owned by PRD-032; this PRD calls its adapters.
- Harness plugins and marketplaces. Owned by PRD-024 and PRD-091.
- Enforcement of tool permissions inside a harness. Owned by the harness; PRD-071 owns humona's own
  memory permissions.
- Agent identity for harnesses that cannot send one (section 16, Q2).

## 5. Users and real scenarios
Users: Mesut (creates and edits agents), the orchestrator (reads the list and delegates), a contributor
who writes a new adapter (PRD-032).

- S1: Given no agent named `test`, when Mesut runs `humona agent new test --scope project:humona --role
  "Reviews diffs for correctness"`, then `0-Soul/agents/test.md` and `<repo>/.claude/agents/test.md`
  exist, `0-Soul/agents/README.md` lists `test` with both paths, and the command exits 0.
- S2: Given Mesut edited `<repo>/.claude/agents/test.md` by hand, when `humona doctor` runs, then one
  line reports `agent test: installed file differs from source` with exit code 1.
- S3: Given an agent `reviewer` with memory `propose`, when the agent calls a note-write tool with its
  identity, then the write is refused and a proposal is created instead (PRD-071).
- S4: Given Mesut runs `humona agent remove reviewer` while its installed global file was edited, then
  the source moves to `Archive/agents/`, the edited installed file is reported and left in place, and
  nothing is deleted.

## 6. Requirements
- R-061-1 (MUST): Frontmatter has the keys `name`, `role`, `scope`, `model`, `tools`, `tone`, `memory`.
  `name` matches `^[a-z][a-z0-9-]{1,39}$` and equals the file stem. `scope` is `global` or
  `project:<id>` with a non-empty id. `memory` is one of `read`, `read-write`, `propose`. `tools` is a
  non-empty list of tokens matching `^[A-Za-z][A-Za-z0-9_:*-]{0,63}$`. An unknown tool name is a warning,
  not an error. Any violation is an error and the file is not written.
- R-061-2 (MUST): `sync` writes the body of the source file byte-identical to the harness file, after the
  harness frontmatter and a source-marker line. The body is not rewritten, reformatted or translated.
- R-061-3 (MUST): `humona agent new` writes the source file and the installed file in one run. If the
  second write fails, the first is removed (or never created), and the command exits 1 with no partial
  state.
- R-061-4 (MUST): Global agents install to `~/.claude/agents/<name>.md`. Project agents install to
  `<repo>/.claude/agents/<name>.md`, where `<repo>` is the working copy registered for the project id. An
  unknown project id exits 1 and writes nothing.
- R-061-5 (MUST): Each installed file carries a source marker with the SHA-256 of the source at sync
  time. `sync` overwrites only a file that has a marker, or no file at the target. A file at the target
  without a marker is never overwritten: the command reports a conflict and exits 1.
- R-061-6 (MUST): Each harness other than Claude Code is written through a PRD-032 adapter that declares
  its target path and mapping. A harness without an adapter appears in `README.md` as `not installed: no
  adapter`. It is never skipped silently.
- R-061-7 (MUST): `0-Soul/agents/README.md` lists every agent with its scope, source path, every
  installed path and its state (`in sync`, `drift`, `missing`, `not installed`). The file is generated and
  byte-identical across two consecutive runs with no change.
- R-061-8 (MUST): `humona doctor` reports drift as FAIL lines: an installed file whose content differs from
  its source hash, a source whose installed file is missing, and an installed file whose marker names a
  source that no longer exists. Any FAIL gives exit code 1.
- R-061-9 (MUST): For an identified agent run (identity from PRD-062), a `propose` agent cannot write a
  note. Its write becomes a proposal. A `read` agent cannot write at all. Enforcement is in humona, not in
  the harness.
- R-061-10 (MUST): `humona agent remove <name>` moves the source to `Archive/agents/<name>.md`. It removes
  an installed file only when its content still matches the marker hash. A changed installed file is
  reported and left in place. The command never deletes a file.
- R-061-11 (SHOULD): `humona agent fork <name> <new>` copies frontmatter and body to a new source, sets
  `forked_from: <name>` and applies the `--scope` given. The fork is not installed until `sync` runs.
- R-061-12 (MUST): `humona doctor` reports a FAIL line for every agent name that appears in the
  orchestrator Soul's "Planning and delegation" section and has no source file.
- R-061-13 (MUST): The MCP tool `agent_sync` without `approval: true` returns `approval_required` and writes
  nothing. Writes outside the vault need approval (PRD-071) in every surface.
- R-061-14 (MUST): Agent source files and the generated README are in English. The check is the rule of
  PRD-060 R-060-1, applied to the body and the frontmatter values that are prose (`role`, `tone`).

## 7. Surfaces
### 7.1 CLI command and JSON output
```text
humona agent new <name> --scope global|project:<id> --role "<text>" [--model <id>] [--tools <a,b>]
                        [--tone "<text>"] [--memory read|read-write|propose] [--dry-run] [--approve]
humona agent list [--json]
humona agent show <name> [--json]
humona agent sync [<name>] [--dry-run] [--approve]     # --approve is required for writes outside the vault
humona agent fork <name> <new> --scope global|project:<id>
humona agent remove <name> [--approve]                  # moves the source to Archive; never deletes
# exit 0 ok; 1 validation, conflict, drift or missing project; 2 usage; 5 approval missing
```
`humona agent list --json`:
```json
{ "schema": 1, "agents": [ { "name": "test", "role": "Reviews diffs for correctness", "scope": "project:humona",
  "model": "<model-id>", "tools": ["Read", "Grep"], "memory": "read", "installed": [
  { "harness": "claude-code", "path": "<repo>/.claude/agents/test.md", "state": "in sync" } ] } ] }
```
Paths in JSON output are shown relative to the vault or the repository, never with a user home prefix
except when the file is global. Human output wording may change; JSON keys are stable within 4.0.

### 7.2 MCP tool
- name: `agent_list`; read-only: yes; input: `{}`; output: as `agent list --json`.
- name: `agent_show`; read-only: yes; input: `{ "name" }`; output: one agent object.
- name: `agent_sync`; read-only: no; input: `{ "name"?, "approval": boolean }`; output: `{ "written": [], "conflicts": [] }`;
  without `approval: true`, output is `{ "error": "approval_required" }` and nothing is written (R-061-13).
- Reference entries go to `docs/spec/mcp.md`. `agent new` and `agent remove` are CLI only in 4.0 and are
  not exposed over MCP, because they create or move source files that a harness then runs.

### 7.3 Skill and slash command
- skill: not applicable. The orchestrator reads the agent list through `agent_list` and the Soul (PRD-060).
- slash command: none in this PRD.

## 8. Data and spec changes
- Vault: new optional directory `0-Soul/agents/` with `<name>.md` sources and `README.md` (generated), and
  the archive path `Archive/agents/`. Absence is valid (PRD-010 R-010-15). `SCHEMA` stays 1.
- Source frontmatter keys added: `name`, `role`, `scope`, `model`, `tools`, `tone`, `memory`, and the optional
  `forked_from`. All are flat YAML keys, values as strings or lists of strings.
- Installed file marker: first body line of the harness file, `<!-- humona-agent source=0-Soul/agents/<name>.md sha256=<hex> -->`.
- SQLite: none. The list of installed paths is derived from the marker scan (files are the truth, ADR 0004).
- Memory Spec v1: optional `0-Soul/agents/` described in `docs/spec/memory-spec-v1.md`.
- Migration: none for vaults. Harness files that exist before the first sync without a marker are reported
  as conflicts (R-061-5), not converted.

## 9. Design notes
### 9.1 Source file
```text
---
name: reviewer
role: Reviews a diff for correctness before merge
scope: project:humona
model: <model-id>
tools: [Read, Grep, Glob]
tone: direct, short sentences
memory: read
---
# Reviewer
<the character: how the agent reasons, what it checks first, what it never does>
```
The body is the character. The frontmatter is the contract that humona checks.

### 9.2 Sync
```text
source (0-Soul/agents/x.md) -- validate (R-061-1, R-061-14) --> render per harness
   claude-code: frontmatter(name, description=role, tools, model) + marker + body (byte-identical, R-061-2)
   other harness: PRD-032 adapter (path + mapping)
   -> write only if target absent or marker present (R-061-5); all targets of one agent or none (R-061-3)
   -> regenerate 0-Soul/agents/README.md (deterministic, R-061-7)
```
Claude Code reads its own agent frontmatter fields (`name`, `description`, `tools`, `model`). `scope`,
`memory` and `tone` are humona fields. Because the source is authoritative, the marker is the only humona-added line in the installed file;
humona does not add or rewrite body text.

### 9.3 Scope and paths
`global` installs to the user agent directory. `project:<id>` resolves `<id>` through the project registry
(the project id is the git remote name, per the workspace rules); no registered working copy means exit 1.
Names are validated before any path is built, so `../` and absolute paths never reach a file system call
(R-061-1, T-061-1).

### 9.4 Memory permission
`read`: the agent's calls can read notes. `read-write`: it can write notes, as the orchestrator does.
`propose`: its writes become proposals (PRD-060 style, `0-Soul/proposals/`). Enforcement is in humona and
requires an identity (PRD-062 sets it per run). Calls without identity run with the orchestrator's
permission and are logged as such.

### 9.5 Alternatives rejected
- Edit the installed files directly and skip the source. Rejected: the source must be the one place to edit
  and fork.
- Sync automatically on every session start. Rejected: it writes outside the vault, so it needs approval
  (PRD-071); sync is explicit.
- Store the agent registry in SQLite. Rejected: files are the truth (ADR 0004).

Decision record: ADR 0049 (proposed, not yet written) fixes the marker format, the overwrite rule and the
harness-adapter contract. ADR 0005 (MCP surface) and ADR 0010 (English) apply unchanged.

### 9.6 Code locations
None in 3.x. Engine locations are set when the Rust core exists (PRD-020, PRD-021).

## 10. Tests
| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-061-1 | unit | R-061-1 | all four | valid fixture passes; name `../x` refused; `scope: project:` refused; tool token `rm -rf` refused; unknown tool `Frobnicate` -> warning only; a body with a token-shaped string refused without printing the value |
| T-061-2 | golden | R-061-2 | all four | body of three fixture agents (LF and CRLF sources) appears byte-identical in the rendered Claude Code file |
| T-061-3 | integration | R-061-3 | all four | `agent new` with an injected failure on the second write -> no file left, exit 1; without failure -> both files exist |
| T-061-4 | integration | R-061-4 | all four | global path under a fixture HOME; `project:<id>` resolves to the fixture repository; unknown id -> exit 1, no file written |
| T-061-5 | security | R-061-5 | all four | target file without marker -> sync reports conflict, file byte-identical, exit 1; target with a marker of an older hash -> overwritten |
| T-061-6 | conformance | R-061-6 | all four | each adapter render matches its golden file; a harness without adapter is listed `not installed: no adapter` in README |
| T-061-7 | golden | R-061-7 | all four | README for three fixture agents matches golden; two consecutive syncs give identical bytes |
| T-061-8 | integration | R-061-8 | all four | hand-edited installed file -> doctor FAIL and exit 1; deleted installed file -> FAIL; marker of a removed source -> FAIL |
| T-061-9 | integration | R-061-9 | all four | identified `propose` agent calls the note-write tool -> refused, one proposal created; identified `read` agent -> refused, no proposal |
| T-061-10 | security | R-061-10 | all four | `remove` with an edited installed file -> file kept and reported; before/after file-tree diff shows only moves into Archive, no deletion |
| T-061-11 | unit | R-061-11 | all four | fork copies body byte-identical, sets `forked_from`, applies the new scope; the fork has no installed file before sync |
| T-061-12 | integration | R-061-12 | all four | orchestrator Soul names `ghost-agent` with no source -> doctor FAIL line naming it |
| T-061-13 | security | R-061-13 | all four | MCP `agent_sync` without `approval: true` -> `approval_required`; SHA-256 of the home agent directory and the repository agent directory unchanged |
| T-061-14 | unit | R-061-14 | all four | source with a Turkish `role` value -> refused at `new` with the English-only message; the same role in English passes |
| T-061-15 | integration | R-061-4 | all four | repository path with spaces and non-ASCII characters; on Windows, a path with a drive letter; installs to the correct path on each |
| T-061-16 | migration | R-061-8 | all four | a 3.x vault with no `0-Soul/` directory: `humona doctor` reports the agent checks as OK, exit 0, and the SHA-256 of every file under `memory/` is unchanged |

Failure and edge cases (each is checked inside the test named in brackets):
- A harness file at the target with no marker, which is a name collision with a hand-written file [T-061-5].
- A `project:<id>` whose working copy was moved: exit 1 with the registered path shown, no write [T-061-4].

Coverage of requirements: R-061-1 T-061-1; R-061-2 T-061-2; R-061-3 T-061-3; R-061-4 T-061-4, T-061-15;
R-061-5 T-061-5; R-061-6 T-061-6; R-061-7 T-061-7; R-061-8 T-061-8, T-061-16; R-061-9 T-061-9; R-061-10 T-061-10;
R-061-11 T-061-11; R-061-12 T-061-12; R-061-13 T-061-13; R-061-14 T-061-14.

## 11. Performance budget
| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| `humona agent sync` for 20 agents, 2 harnesses | < 1 s (proposal) | 10 warm runs, `tests/perf` | not yet measured |
| `humona agent list --json` | p95 < 50 ms (proposal) | 200 warm runs | not yet measured |
| `humona doctor` agent checks added | < 100 ms (proposal) | 10 runs with 20 agents | not yet measured |

All budgets are proposals until Mesut confirms them.

## 12. Security and privacy
- Threat: path traversal through an agent name or a project id. Mitigation: name validation before any path
  is built (R-061-1), and every target path goes through the `inside()` check (CLAUDE.md rule for the
  engine). Test: T-061-1, T-061-4.
- Threat: sync overwrites a hand-written agent file in the harness directory. Mitigation: marker rule
  (R-061-5). Test: T-061-5.
- Threat: an MCP caller writes outside the vault without the user. Mitigation: approval flag and no
  `agent new` or `agent remove` over MCP (R-061-13, section 7.2). Test: T-061-13.
- Threat: a `propose` agent writes notes directly. Mitigation: enforcement in humona (R-061-9). Test: T-061-9.
- Threat: an agent body contains a secret. Mitigation: the PRD-060 secret-shape check runs on source files
  at `new` and `sync` (same function). Test: T-061-1 (fixture with a token-shaped string refused).
- Stored: source files in the vault; installed copies in the harness directories, which are outside the vault
  and are the only writes outside it. Not stored: credentials, machine paths beyond the registered working copy.

## 13. Rollout and migration
- Default off: no `0-Soul/agents/` means no agent files are written. Existing harness agent files are left
  alone until a source with the same name is created, and then they are conflicts (R-061-5).
- Rollback: `humona agent remove` for each agent (archives sources, removes unchanged installed files);
  or delete the installed files that carry a marker. Harness files without a marker are never touched.
- Migration: a 3.x vault without `0-Soul/` is checked by T-061-16 (`tests/migration`): doctor reports the agent
  line as OK and nothing is written.

## 14. Audit checklist
Filled in by the auditor. The author leaves the boxes empty.

- [ ] PASS  [ ] FAIL  Every requirement in section 6 has at least one passing test in section 10.
- [ ] PASS  [ ] FAIL  Every test in section 10 is named after a requirement it proves (no orphan tests).
- [ ] PASS  [ ] FAIL  Tests fail when the feature is removed (mutation check on the key paths named below).
- [ ] PASS  [ ] FAIL  No behaviour outside section 1 and section 6 was added (scope check against the diff).
- [ ] PASS  [ ] FAIL  docs/spec, CLI/JSON reference, MCP reference and skill text match the behaviour.
- [ ] PASS  [ ] FAIL  Section 11 budgets measured on all four platforms and met.
- [ ] PASS  [ ] FAIL  Section 12 security cases all have passing tests.
- [ ] PASS  [ ] FAIL  Migration tests still green and rollback verified.
- [ ] PASS  [ ] FAIL  Full suite green on all four platforms; no regression against the last release.
- [ ] PASS  [ ] FAIL  CHANGELOG entry written; ADR exists for every decision in section 9.
- Key mutation paths for this PRD: (a) marker check before overwrite (R-061-5, T-061-5); (b) all-or-nothing
  write (R-061-3, T-061-3); (c) doctor drift FAIL (R-061-8, T-061-8); (d) approval gate on `agent_sync`
  (R-061-13, T-061-13).

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Claude Code changes its agent frontmatter fields | med | med | Adapter isolates the mapping (PRD-032); the marker and body rule still hold |
| Agent identity is not available in every harness, so `propose` cannot be enforced there | high | med | Section 16 Q2; the default is orchestrator permission with a log line |
| Many agents make the README and doctor slow | low | low | Budgets in section 11 |
| The PRD is larger than P5 allows | med | med | P5 scope is source, sync to Claude Code, doctor drift and the list; other adapters follow PRD-032 |

## 16. Open questions
- Q1: Does `agent new` need `--approve` for the harness-file write, as `agent sync` does? This PRD says yes for
  both, because both write outside the vault. Option: project-scope installs without `--approve`, since they stay
  inside a repository the user already works in. Decided by: Mesut. **Decided 2026-11-30 (Mesut): yes, `--approve` for both.**
- Q2: How does a subagent send its identity to humona when the harness cannot set environment variables per
  agent? Options: an identity line in the installed body that the agent passes on every call (weak); a
  per-agent MCP server entry (PRD-023, stronger); worktree launcher env (PRD-062, strongest where it applies).
  Decided by: Mesut, with PRD-062. **Decided 2026-11-30 (Mesut): layered: the launcher environment where possible (PRD-062), else a per-agent MCP server entry (PRD-023); an identity line in the body is never trusted for writes.**
- Q3: Are `tone` values free text or a closed list? Options: free text (this PRD); closed list. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.0 | Approved by Mesut. Questions in section 16 that wait for a measurement, spike or phase start stay open and are decided when that point comes | Mesut (approval) |
| 2026-11-30 | 0.3 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.2 | Opus review: proposed ADR numbers renumbered to the global registry (docs/adr/README.md) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft by Claude (Haiku), review pending | Claude (Haiku) for Mesut |
