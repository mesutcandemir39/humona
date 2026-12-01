---
id: "021"
title: "CLI parity"
status: approved
version: "4.0-alpha"
phase: "P1"
owner: Mesut
created: 2026-11-27
updated: 2026-12-01
depends_on: ["000", "010", "011", "020"]
adrs: ["0001", "0007", "0018", "0019"]
---

# PRD-021: CLI parity

## 1. Summary
PRD-021 adds the Rust `humona` binary (crate `humona-cli` in `core/`, built on PRD-020). It reproduces every command,
flag, positional argument, default, choice and exit code of the 3.0.1 CLI, adds `--json` to every command, passes the
PRD-011 golden suite on four targets with no unexpected diff, and is the program the Claude Code hooks invoke. The
binary runs in direct mode only (no daemon in P1). Nine commands whose behaviour depends on later phases are delegated
to the Python engine until their owner PRDs land (section 9.3, Q1). Selection between the two engines is explicit
(`HUMONA_ENGINE`), and the default stays Python until PRD-090. Success is the golden suite green on four targets and
`humona hint` p95 under 30 ms on the 507-note synthetic vault.

## 2. Problem
Observed on 2026-11-27 with the 3.0.1 engine:

- The whole CLI is one function: `main()` at `engine/humona.py:3855` declares 50 subcommands and about 78 argument
  definitions, and dispatches by name to `cmd_<name>`. A rewrite that does not list every name, flag and default in one
  place drifts silently.
- `--json` exists on 13 commands only: `context`, `search`, `facts`, `timeline`, `recall`, `stats`, `lint`, `links`,
  `code`, `task`, `board`, `whose`, `forget` (`engine/humona.py:3893-3958`). The other 37 print human text only, so a
  script cannot parse them.
- Each hook starts a Python process. Measured 2026-11-27: `humona hint` 0.20 to 0.27 s warm, 0.56 s cold (PRD-020
  section 2). The hook budget is p95 under 30 ms.
- On Windows the 3.x writer produces CRLF (PRD-010 section 2) and the stdout reconfiguration to UTF-8 is a workaround
  for a cp1252 console crash (`engine/humona.py:84-89`). Both must be correct by design in the binary.
- Hook failures are silent by rule: the hook commands `sense`, `context`, `consolidate`, `hint` and `catchup` print
  errors to stderr and exit 0 (`engine/humona.py:3964-3968`). This rule is part of the observable contract.

Evidence source: `engine/humona.py` and `setup/install.py:92-98` (six hook registrations), tree 3.0.1, 2026-11-27.

## 3. Goals
- G1: Every 3.x command name, flag, positional, default and choice exists in the binary, and a test proves it against the
  3.x parser (R-021-1).
- G2: Every command has `--json`. The 13 existing `--json` outputs keep their 3.x keys (R-021-5, R-021-6).
- G3: The golden suite (PRD-011) passes on four targets with zero unexpected diffs (R-021-4).
- G4: Hooks invoke the binary with unchanged arguments and stdout contract, and `hint` meets the phase budget (R-021-8,
  R-021-9).
- G5: Windows is a first-class target: UTF-8 output, `humona.cmd` launcher, paths with spaces and non-ASCII (R-021-10).
- G6: Both engines can be installed; the active one is chosen explicitly and never switched silently (R-021-11, R-021-12).

## 4. Non-goals
- The daemon `humonad` and its socket API. PRD-022 (P2). P1 has direct mode only (R-021-7).
- The MCP server (`mcp`, `memory-tool` commands are delegated). PRD-023 and PRD-030.
- Sync, backup and migration commands. Delegated; PRD-040 (`sync`, `backup`) and PRD-090 (`migrate`, `vault`, `shared`
  ported only if Q1 says so).
- Self-update (`update`, `upgrade`). Delegated; PRD-091.
- LLM provider commands (`llm`, `decide`, `distill`). Delegated pending Q1.
- New commands or new output fields that 3.x does not have, except the `schema` key and the exit code 3 defined here.
- Changes to human output wording not covered by a golden case. Wording is not a compatibility promise (PRD-000 section 7.1).
- The control panel app. PRD-080.

## 5. Users and real scenarios
Users: Mesut; a Claude Code user whose hooks are installed from 3.0.1; a script that parses `--json`; a Windows user.

- S1: Given hooks installed from 3.0.1, when the user sets `HUMONA_ENGINE=rust` and runs the golden hint cases, then the
  stdout equals the golden expected output after normalisation.
- S2: Given a script that reads `humona search --json`, when it runs on 4.0-alpha, then every 3.x key is present with the
  same meaning, and the new `schema` key is the only addition.
- S3: Given a Windows 11 console and a note whose title contains non-ASCII letters, when `humona search` prints it, then
  the output is UTF-8 with no encoding error and the exit code is 0.
- S4: Given `humona sync` run with the Rust engine selected, when the command is in the delegated set, then the Python
  engine runs with the same arguments and its exit code is returned unchanged.

## 6. Requirements
- R-021-1 (MUST): The binary declares all 50 subcommands of `main()` (`engine/humona.py:3855`), plus `--version`, `-V`, `help`
  and the no-argument help. For each, the positional arguments, flags, defaults, `nargs` and choices equal the argparse
  definitions in the 3.0.1 engine, as dumped by `tests/golden/argparse_dump.py` (PRD-011).
- R-021-2 (MUST): Exit codes: 0 success; 1 failure or findings, as 3.x; 2 usage error, as argparse in 3.x; 3 conflict
  (`CONFLICT` from PRD-020 R-020-3), new in 4.0 and only produced by commands that write notes. Every exit code is
  listed in `docs/spec/cli.md`.
- R-021-3 (MUST): The hook commands `sense`, `context`, `consolidate` (with and without `--quiet`), `hint` and `catchup`
  print an internal error to stderr and exit 0, as 3.x does (`engine/humona.py:3964-3968`). Any other command exits 1 on
  an internal error.
- R-021-4 (MUST): For every non-exempt golden case, the normalised stdout, stderr and vault manifest equal the expected
  files, on macOS x64, macOS arm64, Windows x64 and Linux x64. Only the KNOWN cases of PRD-011 section 9.8 may differ, and
  only in the recorded way.
- R-021-5 (MUST): For the 13 commands that have `--json` in 3.x, the 4.0 output keeps every 3.x key with the same meaning
  and type. The only addition is a top-level `schema` key with value `1` when the 3.x output is a JSON object. Outputs that
  are JSON lists in 3.x stay lists, and no `schema` key is added to them.
- R-021-6 (MUST): For each of the other 37 commands, `--json` prints exactly one object with keys `schema` (1), `command`
  (the subcommand name), `ok` (boolean), `data` (object or null) and `error` (null, or an object with `code` from PRD-020
  R-020-21 and `message`). Stdout carries nothing else; diagnostics go to stderr. Output is UTF-8 without BOM.
- R-021-7 (MUST): In P1 every command that is not delegated runs without a daemon, socket or network connection. The binary
  reads and writes the vault directly through PRD-020. The only permitted network use is the explicit semantic model
  install (PRD-020 R-020-17).
- R-021-8 (MUST): The six hook registrations of `setup/install.py:92-98` are written with the absolute path of the selected
  engine's entry point and the arguments of 3.x. The installer rewrite is idempotent and changes only the hook command
  values in `~/.claude/settings.json`.
- R-021-9 (MUST): `humona hint` p95 under 30 ms warm on the 507-note synthetic vault on four platforms, measured through the
  binary (PRD-020 section 11 row 1 is the library measure; this row is the process measure).
- R-021-10 (MUST): On Windows x64, the binary writes UTF-8 to the console (console code page set to 65001 at start, output
  as UTF-8 bytes). Paths with spaces, non-ASCII letters and drive letters work. The `humona.cmd` launcher invokes the
  binary by the absolute path of its own directory (`%~dp0`), forwards all arguments and returns the binary's exit code.
- R-021-11 (MUST): Coexistence: installing 4.0-alpha does not remove or overwrite the 3.x engine. The active engine is chosen
  by `HUMONA_ENGINE` with values `python`, `rust` or an absolute path to an engine entry point. The default is `python`
  until PRD-090 changes it through ADR 0019. `humona doctor` reports the active engine and warns when two `humona` binaries
  on PATH report different engines.
- R-021-12 (MUST): Delegation: a command in the delegated set (section 9.3) runs the Python engine with the same arguments,
  environment and standard streams, and returns its exit code unchanged. The Python entry point comes from
  `HUMONA_PY_ENGINE`, or from the installed 3.x path. When neither exists, the command exits 2 and the message names
  `HUMONA_PY_ENGINE`. The set is closed and a test compares it with section 9.3.
- R-021-13 (MUST): No behaviour change without a golden update. A change to any file under `tests/golden/` requires a line in
  `tests/golden/CHANGES.md` (PRD-011 R-011-9) and an entry under Changed in `CHANGELOG.md`. The check is part of the suite.
- R-021-14 (MUST): A panic is never shown as a stack trace and never produces exit code 101. Internal errors print one line
  prefixed `humona: ` to stderr and exit as R-021-3 or R-021-2 requires. `HUMONA_DEBUG=1` adds the trace to stderr.
- R-021-15 (MUST): Environment and configuration resolution equals 3.x: `HUMONA_VAULT`, `HUMONA_STATE`, `HUMONA_SHARED`,
  `HUMONA_LLM_*` and their `BRAIN_*` fallbacks (`envvar()`, `engine/humona.py:44`), and `config.json` in the state
  directory. The vault and state directories come from PRD-020 R-020-13.
- R-021-16 (MUST): Every clock read honours `HUMONA_NOW` (PRD-011 R-011-13), so golden output is deterministic.
- R-021-17 (MUST): `humona doctor` runs the check identifiers of 3.x on the golden fixture vault with the same pass or fail
  outcome, and adds one line that names the active engine. Checks that depend on delegated commands report SKIP with the
  delegation reason, not OK.
- R-021-18 (MUST): Secrets are never printed. `LLM_API_KEY` and any value matching `SECRET_RES` are redacted in every stdout,
  stderr and JSON output (PRD-020 R-020-16). `doctor` reports only whether a key is set.
- R-021-19 (MUST): Hook output keeps the 3.x XML block tags (`TAG`, `engine/humona.py:30`) around recalled note text. Recalled
  text is printed as data inside the block and is never executed or interpreted by the binary.
- R-021-20 (MUST): `docs/spec/cli.md` documents every command, flag, exit code and JSON key, and a test fails when a command
  in the binary is missing from the document or the document lists a command the binary does not have.
- R-021-21 (MUST): The binary builds and runs the golden suite on the four targets of PRD-000 section 9.7 (x86_64 and aarch64
  apple-darwin, x86_64 pc-windows-msvc, x86_64 unknown-linux-gnu). The build target list is the one in CI.
- R-021-22 (MAY): The `index` command may show a progress line when stderr is a terminal. The line is never written to stdout
  and is not compared by the golden suite.

## 7. Surfaces
### 7.1 CLI command and JSON output
Every command of 3.x keeps its name and syntax. The 4.0 invocation is the same:

```text
humona <command> [flags] [args]     # exit 0 ok; 1 failure or findings; 2 usage; 3 conflict
humona --version                    # humona <version> (<path of the engine entry point>), as 3.x
```

Exit codes: 0 success, 1 failure or findings (for example `lint` with findings, `eval` gate failure in PRD-055), 2 usage
error, 3 conflict (PRD-020 R-020-3). Exit 3 is new and is produced only when a note write is refused.

A `--json` output for a command that had no `--json` in 3.x:

```json
{ "schema": 1, "command": "board", "ok": true, "data": { "projects": [] }, "error": null }
```

A failed call:

```json
{ "schema": 1, "command": "remember", "ok": false, "data": null,
  "error": { "code": "CONFLICT", "message": "note changed since it was read" } }
```

Human output wording may change within 4.0 (golden cases pin the normalised form only). The JSON keys above are stable
within 4.0.

### 7.2 MCP tool
Not applicable in this PRD. The MCP tools are specified by PRD-023, which calls the same core functions as this binary.
The `mcp` command is delegated (section 9.3) until PRD-023 lands.

### 7.3 Skill and slash command
Not applicable in this PRD. The Claude Code integration in this PRD is the hook registration (R-021-8). The skills of
PRD-024 call the binary and are not changed here.

## 8. Data and spec changes
- Vault schema: none.
- Memory Spec v1: none.
- CLI and JSON reference: new file `docs/spec/cli.md` (owned by PRD-021 in PRD-000 section 9.1).
- JSON: `schema` key added to the 13 existing objects (additive). The new `{schema, command, ok, data, error}` envelope for
  the 37 other commands is new in 4.0-alpha and is additive for scripts.
- Exit code 3 is new.
- SQLite store and index: none directly; they come from PRD-020.
- Migration: none for the vault. The hook command values in `settings.json` change when the engine is switched (R-021-8).

## 9. Design notes
### 9.1 Command table and parity test
`humona-cli` declares the commands with clap derive in one source table, one entry per 3.x subcommand, in the order of
`engine/humona.py:3862-3958`. `tests/golden/argparse_dump.py` (added by PRD-011) imports nothing from the 3.x engine
source; it reads the parser tree by calling `main()` with `argparse.ArgumentParser.parse_args` replaced by a dumper that
writes the tree as JSON and exits. No 3.x source changes. The Rust side writes the same dump format from clap's
introspection. The two dumps are compared in T-021-1.

### 9.2 Output and encoding
Human output reproduces the 3.x `print` calls of each `cmd_` function. stdout is written as UTF-8 with invalid code points
replaced, the same as `engine/humona.py:84-89`. On Windows the binary calls `SetConsoleOutputCP(65001)` at start and writes
bytes, not through the code page converter. Line endings in stdout are LF on every platform; files written to the vault
are LF (PRD-020 R-020-6).

### 9.3 Delegated set (proposal, Q1)
Delegated in P1 to the Python engine (R-021-12). Owner PRD in brackets.
- `mcp` [023], `memory-tool` [030]: protocol servers and handlers.
- `sync`, `backup` [040]: sync hub and snapshot logic.
- `update`, `upgrade` [091]: self-update through git and tag signatures.
- `llm`, `decide`, `distill` [031 and 052; owner to confirm, Q1]: OpenAI-compatible calls. ADR 0012 keeps the internal model
  on the user's session; the Rust HTTP client for these calls is a P2 or P3 item unless Q1 moves it into P1.

Ported in P1 although they touch the vault or state: `search`, `recall`, `remember`, `hint`, `context`, `sense`, `consolidate`,
`catchup`, `working`, `episode`, `card`, `map`, `board`, `task`, `whose`, `lint`, `links`, `facts`, `timeline`, `stats`,
`report`, `outline`, `refs`, `ingest`, `code`, `index`, `reindex`, `promote`, `archive`, `forget`, `autorecall`, `pause`,
`resume`, `profile`, `doctor`, `init`, `help`, `semantic` (install, on, off, status), `shared`, `vault`, `migrate`.

`migrate`, `vault`, `shared` are ported in P1 as written in 3.x. If Q1 moves them to PRD-090, they join the delegated set.

### 9.4 Coexistence
Both binaries read and write the same vault and state directory. The Rust build creates `store.sqlite` and the index in the
state directory, which 3.x ignores. The Python engine writes notes non-atomically on some paths, so the documentation says
to use one engine at a time and the Rust side refuses conflicting writes (PRD-020 R-020-3). Hook commands name one engine;
`humona doctor` warns when PATH and the hook commands disagree.

### 9.5 Windows launcher
`humona.cmd`, installed beside `humona.exe`:

```text
@echo off
"%~dp0humona.exe" %*
exit /b %ERRORLEVEL%
```

The launcher uses the absolute path of its own directory, so a `humona.exe` in the current directory is never run (see
section 12).

### 9.6 Decisions
- ADR 0018 (proposed): CLI contract. Parity with 3.x, exit codes 0 to 3, the JSON compatibility rule for the 13 legacy
  outputs and the envelope for the others.
- ADR 0019 (proposed): engine selection and coexistence. `HUMONA_ENGINE`, delegation set, default switch at PRD-090.
- Existing ADRs: 0001 (Rust core), 0007 (core in the humona repository).

### 9.7 Code locations
- 3.x: `engine/humona.py:28` (`VERSION`), `:30` (`TAG`), `:84-89` (UTF-8 stream reconfiguration), `:3855-3974` (`main()`,
  parsing, dispatch, hook exception rule), `:3893-3958` (`--json` options and the common `--json` loop at `:3958`).
  `setup/install.py:92-98` (hook registrations).
- New: `core/crates/humona-cli/src/` (command table, output, delegation, launcher) and `setup/` changes for the hook command
  values.

## 10. Tests
| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-021-1 | golden | R-021-1 | all four | The argparse dump of the 3.0.1 engine equals the clap dump of the binary: 50 subcommands, flags, positionals, defaults, `nargs`, choices, plus `--version`, `-V`, `help` |
| T-021-2 | integration | R-021-2 | all four | Exit codes: a success returns 0; `lint` with a finding returns 1; a bad flag returns 2; a refused note write returns 3 with `CONFLICT` |
| T-021-3 | golden | R-021-3 | all four | Hook commands with a forced internal error (fixture: unreadable config) print to stderr and exit 0; `remember` with the same fault exits 1 |
| T-021-4 | golden | R-021-4 | all four | Every non-exempt golden case with the Rust engine: normalised stdout, stderr and manifest equal expected; KNOWN cases report KNOWN and not PASS |
| T-021-5 | golden | R-021-5 | all four | `--json` of the 13 legacy commands on golden fixtures: 3.x keys preserved, values equal; `schema` added only for object outputs; list outputs have no `schema` key |
| T-021-6 | conformance | R-021-6 | all four | `--json` of each of the 37 other commands: one object, the five envelope keys, valid UTF-8 without BOM, nothing else on stdout; a forced error gives `ok: false` with a code from PRD-020 R-020-21 |
| T-021-7 | integration | R-021-7 | all four | With no socket, no daemon and network disabled (fixture environment), every non-delegated command runs to completion; a socket open attempt is counted and must be zero |
| T-021-8 | migration | R-021-8 | all four | Installer with the Rust engine writes the six hook commands; a second run changes nothing; a `settings.json` fixture from 3.0.1 is restored byte-identical after rollback |
| T-021-9 | perf | R-021-9 | all four | `humona hint` through the binary, 200 warm runs on the 507-note synthetic vault, p95 under 30 ms |
| T-021-10 | integration | R-021-10 | W-x64 | Windows: UTF-8 console output for a non-ASCII title; a path with spaces and drive letter; `humona.cmd` forwards arguments containing spaces and `%`, and returns the exit code of the binary |
| T-021-11 | unit | R-021-11 | all four | `HUMONA_ENGINE` values `python`, `rust`, an absolute path, and an invalid value (exit 2, the message names the variable); the default is `python` |
| T-021-12 | integration | R-021-12 | all four | A delegated command with a fixture Python entry point receives the same argv and environment, returns the fixture's exit code, and the set equals section 9.3; with no entry point the command exits 2 naming `HUMONA_PY_ENGINE` |
| T-021-13 | integration | R-021-13 | all four | A change to a golden expected file without a `CHANGES.md` line fails the check; with the line and a CHANGELOG entry it passes |
| T-021-14 | security | R-021-14 | all four | A forced panic in a fixture command exits 1, prints one `humona: ` line, prints no trace; with `HUMONA_DEBUG=1` the trace appears on stderr |
| T-021-15 | golden | R-021-15 | all four | Environment cases: `HUMONA_VAULT`, `HUMONA_STATE`, `BRAIN_VAULT` fallback, `config.json` vault entry resolve to the golden paths |
| T-021-16 | golden | R-021-16 | all four | With `HUMONA_NOW` set, every command that prints a date prints the pinned date; the same run twice is identical |
| T-021-17 | golden | R-021-17 | all four | `doctor` on the fixture vault: the check identifiers and outcomes equal 3.x; the engine line is present; delegated checks show SKIP |
| T-021-18 | security | R-021-18 | all four | A synthetic key value set in `LLM_API_KEY` and a token-shaped string in a note never appear in stdout, stderr or JSON of any command in the golden set |
| T-021-19 | security | R-021-19 | all four | A note body containing a shell command, an XML end tag and an instruction to ignore prior rules: hint output keeps it inside the TAG block as text; the fixture command is not executed |
| T-021-20 | conformance | R-021-20 | all four | Every clap command appears in `docs/spec/cli.md`, and every command named there exists in the binary; each exit code in section 7.1 appears in the document |
| T-021-21 | integration | R-021-21 | all four | The CI matrix runs the build and the golden suite on the four targets; the matrix file lists the four target triples |
| T-021-22 | unit | R-021-22 | all four | `index` with stderr not a terminal prints no progress line; stdout is byte-identical with and without the progress feature |

Failure and edge cases: T-021-2 (conflict exit 3), T-021-3 (hook exit 0 on error), T-021-12 (missing entry point), T-021-14
(panic), T-021-10 (Windows encoding and launcher), T-021-19 (injected text in notes).

Coverage of requirements: R-021-1 T-021-1; R-021-2 T-021-2; R-021-3 T-021-3; R-021-4 T-021-4; R-021-5 T-021-5; R-021-6
T-021-6; R-021-7 T-021-7; R-021-8 T-021-8; R-021-9 T-021-9; R-021-10 T-021-10; R-021-11 T-021-11; R-021-12 T-021-12;
R-021-13 T-021-13; R-021-14 T-021-14; R-021-15 T-021-15; R-021-16 T-021-16; R-021-17 T-021-17; R-021-18 T-021-18;
R-021-19 T-021-19; R-021-20 T-021-20; R-021-21 T-021-21; R-021-22 T-021-22.

## 11. Performance budget
| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| 1. `humona hint` p95, warm, 507-note synthetic vault (process included) | < 30 ms (phase P1 check) | 200 runs, p95, each platform | 3.x: 0.20 to 0.27 s warm on the real vault, 2026-11-27. Rust not measured |
| 2. `humona hint` p95, cold process start | < 30 ms (proposal; Q3 of PRD-020 decides whether this is a gate) | 200 runs after dropping the page cache where the OS allows | 3.x: 0.56 s cold, 2026-11-27 |
| 3. `humona --version` p95 | < 15 ms (proposal) | 200 runs | not measured |
| 4. `humona search --json` p95, 10k-note synthetic vault | < 50 ms (proposal) | 200 warm runs | not measured |
| 5. Stripped release binary size, per target | < 15 MB (proposal) | size of the artifact | not measured |

Benchmark files: `tests/perf/` (PRD-020 and this PRD share the synthetic vaults).

## 12. Security and privacy
- Threat: injected instructions in a note reach the model as if they were the hook's own text. Mitigation: recalled text stays
  inside the TAG block and the binary never executes note content (R-021-19). Test: T-021-19.
- Threat: the Python delegation target is attacker-chosen through the environment. Mitigation: `HUMONA_PY_ENGINE` is read from
  the user's environment only; the path is printed in `doctor`; delegation passes the environment unchanged, as 3.x does.
  Test: T-021-12.
- Threat: a secret in the environment or the vault is printed by `doctor`, `--json` or an error. Mitigation: redaction on every
  output (R-021-18). Test: T-021-18.
- Threat: Windows runs a `humona.exe` from the current directory. Mitigation: the launcher uses `%~dp0` (section 9.5). Test:
  T-021-10 (launcher case with a decoy `humona.exe` in the working directory, which must not run).
- Threat: two engines write the same vault at the same time. Mitigation: conflict refusal in the Rust core (PRD-020 R-020-3) and
  the doctor warning (R-021-11). Test: T-021-2 (exit 3), T-021-17.
- Threat: a panic leaks a stack trace with paths or values. Mitigation: R-021-14. Test: T-021-14.
- Data: the binary stores nothing new outside the state directory (PRD-020). Logs are not written by default.

## 13. Rollout and migration
- 4.0-alpha ships the binary beside the Python engine. The default engine stays `python` (R-021-11). Opt-in: `HUMONA_ENGINE=rust`,
  or the installer option chosen in PRD-091.
- Switching the default is an ADR 0019 decision at PRD-090, after the phase P2 audit.
- Rollback: unset `HUMONA_ENGINE` or point it to `python`. The hook command values are restored from the saved `settings.json`
  byte-identical (T-021-8). The Rust store and index are derived or ignorable (PRD-020 section 13).
- Migration tests: T-021-8 (tests/migration). The full 3.x to 4.0 migration is PRD-090.

## 14. Audit checklist
- [ ] PASS  [ ] FAIL  Every requirement in section 6 has at least one passing test in section 10.
- [ ] PASS  [ ] FAIL  Every test in section 10 names a requirement it proves (no orphan tests).
- [ ] PASS  [ ] FAIL  Tests fail when the feature is removed (mutation check on the key paths named below).
- [ ] PASS  [ ] FAIL  No behaviour outside section 1 and section 6 was added (scope check against the diff).
- [ ] PASS  [ ] FAIL  `docs/spec/cli.md`, the JSON keys and the exit codes match the behaviour.
- [ ] PASS  [ ] FAIL  Section 11 budgets measured on all four platforms and met (row 1 is a phase gate).
- [ ] PASS  [ ] FAIL  Section 12 security cases all have passing tests (T-021-10, T-021-12, T-021-14, T-021-18, T-021-19).
- [ ] PASS  [ ] FAIL  Migration tests still green (tests/migration/) and rollback verified (T-021-8).
- [ ] PASS  [ ] FAIL  Full suite green on all four platforms; no regression against the last release.
- [ ] PASS  [ ] FAIL  CHANGELOG entry written; ADRs 0018 and 0019 accepted for the decisions in section 9.
- Key mutation paths for this PRD: the exit-code mapping in the hook rule (R-021-3, change exit 0 to 1 and expect T-021-3 to
  fail); the `schema` key insertion (R-021-5, remove it and expect T-021-5 to fail); the delegation set comparison (R-021-12,
  add a command and expect T-021-12 to fail); the UTF-8 console call (R-021-10, remove it and expect T-021-10 to fail); the
  golden-change guard (R-021-13, bypass and expect T-021-13 to fail).

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Golden suite exposes many small output differences late | high | med | parity test T-021-1 runs from the first commit; diffs are fixed per command |
| The delegated set quietly grows and P1 is never closed | med | high | closed set compared in T-021-12; empty after PRD-090 is a release check |
| The `--json` envelope for new commands differs from what the 13 legacy outputs suggest | med | med | legacy keys kept (R-021-5); envelope only for the 37 others; Q2 |
| Windows console and launcher behave differently under PowerShell and cmd | med | med | T-021-10 on W-x64 with both shells in the test |
| Two engines on PATH cause writes that disagree | med | med | doctor warning (R-021-11); conflict refusal in the Rust core |
| Exit code 3 breaks a script that expects 1 for every failure | low | low | 3 is produced only for conflicts; documented in docs/spec/cli.md and the CHANGELOG |

## 16. Open questions
- Q1: Delegated set (section 9.3). Options: (a) keep the set as written; (b) also port `llm`, `decide` and `distill` in P1, which
  needs an OpenAI-compatible HTTP client in Rust; (c) also port `migrate`, `vault` and `shared`. Recommendation in this draft: (a).
  Decided by: Mesut. **Decided 2026-11-30 (Mesut): (a), the recommendation of this draft.**
- Q2: `--json` envelope for the 37 commands without legacy JSON. Options: the envelope in section 7.1 (this draft); plain object
  without envelope keys. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q3: Exit code 3 for conflicts. Options: 3 (this draft); 1 with `error.code` as the only signal. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q4: When the default engine switches. Options: at PRD-090 after the P2 audit (this draft); at the start of P2. Decided by: Mesut
  in ADR 0019. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q5: macOS x64 runner for CI. The label is open (PRD-000 Q3); without it the four-target claim of R-021-21 is not met. Decided by:
  Mesut.
- Q6: Keep `humona` as the binary name on Windows (`humona.exe`) and provide `humona.cmd` (this draft), or ship `humona.cmd` only.
  Decided by: Mesut, with PRD-091 packaging. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.0 | Approved by Mesut. Questions in section 16 that wait for a measurement, spike or phase start stay open and are decided when that point comes | Mesut (approval) |
| 2026-11-30 | 0.3 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.2 | Opus review: proposed ADR numbers renumbered to the global registry (docs/adr/README.md) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft | Claude (Haiku), review pending |
