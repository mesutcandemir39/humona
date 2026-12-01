---
id: "011"
title: "Golden tests"
status: approved
version: "4.0-alpha"
phase: "P0"
owner: "Mesut"
created: 2026-11-27
updated: 2026-12-01
depends_on: ["000", "010"]
adrs: ["0001", "0005", "0007"]
---

# PRD-011: Golden tests

## 1. Summary
PRD-011 freezes the observable behaviour of humona 3.0.1 as golden tests, so that the Rust core
(P1, PRD-020 and PRD-021) can prove parity before it adds anything. It defines which commands and hooks
are covered (all 50 subcommands and the seven hook registrations, with explicit exemptions), a synthetic
fixture vault and fixture workspace with no real data, the normalisation of non-deterministic output
(dates, times, paths, durations, version), the storage format of expected results, one case set that
runs unchanged against the Python engine now and the Rust binary later, and the mapping of the 121
existing 3.x tests to IDs. It answers PRD-000 Q6 and Q7 with proposals. Success is measured by the
Python 3.0.1 engine passing every non-exempt golden case on Linux x64 and macOS arm64 with zero
unexpected diffs, and by the runner reporting the three known 3.x deviations as known, not hidden
(section 9.8).

## 2. Problem
Observed on 2026-11-27 in the 3.0.1 working tree:

- The behaviour that a rewrite must keep is not written down. The test suite
  (`tests/test_humona.py`, 121 test functions in 31 classes, about 95 s) asserts many behaviours, but
  not the output of most commands. For example, `humona lint --json` (`cmd_lint`, `engine/humona.py:2169`)
  and `humona hint` (`cmd_hint`, line 2719) have no stored expected output, so a Rust port could change
  their wording, order or counts without a failing test.
- Ranking order is observable behaviour that users feel (`search_docs`, line 1436). VERSIONING.md says
  ranking is not a compatibility promise; PRD-011 treats it as a parity requirement inside the project,
  because the Rust core must not change which notes are recalled (design principle 7).
- Time makes outputs non-deterministic. `now()` returns `dt.datetime.now()` (line 175), and other reads of
  the clock are made directly: `time.time()` in `cmd_catchup` (line 922), in the spawn wait (line 1321) and
  the lock check (line 1343), in `age_days` for notes without dates (line 1498), in `reindex` timing
  (line 1528), in the injection TTL (line 2693), and `dt.datetime.now()` in the lock and status checks (lines
  3034 and 3067). A clock stub that patches only `now()` would miss four of them.
- The 3.x engine has no stored golden output for any command, so PRD-000 Q7 (how the 121 tests map to IDs)
  has no answer yet.
- Measured on 2026-11-27: `python3 tests/test_humona.py` runs 121 tests in about 95 s (CLAUDE.md, design
  section 2). The suite runs the real CLI in a throwaway vault (`BrainCase.brain`, `tests/test_humona.py:24-39`),
  which the golden runner reuses.

## 3. Goals
- G1: Every 3.x command and hook registration is covered by at least one golden case, or is listed as an
  exemption with a reason and an owner PRD.
- G2: The same case files run against any engine. The Python 3.0.1 engine passes them now; the Rust binary
  passes them in P1 without case edits.
- G3: Outputs are deterministic: running the golden set twice on one platform gives identical results.
- G4: Every non-deterministic value is normalised by one published rule set, and only by that rule set.
- G5: No real note, path, secret or identity appears in any fixture or expected output.
- G6: The 121 existing 3.x tests carry stable IDs and keep their names, so they remain the regression suite
  and stay greppable.

## 4. Non-goals
- Golden tests for new behaviour. New behaviour in 3.1 (PRD-001 to PRD-005) and 4.0 is tested by its own PRD.
  A 3.1 change that alters a golden result is a deliberate update under R-011-9.
- Performance measurement. Owned by PRD-020 and PRD-021 (`tests/perf`). The golden run has one time budget (R-011-12), and nothing more.
- Proving the spec. Owned by PRD-010 (`tests/conformance`). Golden cases may cite a spec clause, but PRD-011 does not decide the spec.
- The MCP reference text and the CLI and JSON reference text. Owners PRD-023 and PRD-021. Golden cases check
  the output the reference describes, not the reference itself.
- Testing `update`, `upgrade` and `semantic install` against the network. Exempt (section 9.5).
- The migration of a real vault. Owned by PRD-090 (`tests/migration`).

## 5. Users and real scenarios
Users are the author of the Rust core, the auditor of PRD-020 and PRD-021, and any contributor who changes
the Python engine during 3.1.

- Given the Rust binary built in P1, when `run.py --engine target/release/humona` runs the golden set, then
  every non-exempt case reports PASS or a named diff, and the known-deviation cases report as known.
- Given PRD-001 changes the project-guess gate in 3.1, when the golden `hint` case for an unrelated prompt
  changes, then the run fails with the case id and a diff; the change is accepted only by
  `run.py --update --prd 001`, which writes a line in `tests/golden/CHANGES.md` (R-011-9).
- Given a contributor edits `fixtures/vault-synthetic-v1/` by hand, when the runner starts, then it fails on
  the SHA-256 manifest before running any case (R-011-8).
- Given the Python engine on Windows writes a note with CRLF, when case `g-remember-02` runs, then the diff
  shows the CRLF bytes and the case is reported as the known deviation T-010-15, not as a new failure.

## 6. Requirements
- R-011-1 (MUST): Every subcommand of the 3.0.1 CLI (50 names, section 9.2) has at least one golden case, or an exemption row in section 9.5 that gives a reason and an owner PRD.
- R-011-2 (MUST): Each of the seven hook registrations written by `setup/install.py` (section 9.3) has at least one golden case whose stdin payload is stored in the case file.
- R-011-3 (MUST): The Python 3.0.1 engine passes every non-exempt golden case with zero unexpected diffs after normalisation, and the 121 existing 3.x tests pass. This is the baseline for every later phase.
- R-011-4 (MUST): Two consecutive runs of the golden set on one platform produce identical normalised outputs and identical vault manifests.
- R-011-5 (MUST): The same case files run against any engine given on the command line (`--engine python` or a binary path), with no case edit; the runner reports PASS, FAIL or KNOWN per case id.
- R-011-6 (MUST): After each case, the runner compares the set of files under `memory/` and the normalised bytes of each. A missing, extra or changed file is a diff. Files under the state directory are not compared.
- R-011-7 (MUST): Non-deterministic values are normalised only by rules N1 to N8 (section 9.4). `tests/golden/normalise.py` contains exactly those rules, and a test compares its rule list with section 9.4.
- R-011-8 (MUST): Fixtures contain synthetic data only. Every fixture file is listed with its SHA-256 in a manifest; the runner refuses to start when a fixture does not match. No e-mail address, no token that matches `SECRET_RES` (`engine/humona.py:150`) and no absolute path under a user home directory appears in a fixture or an expected output.
- R-011-9 (MUST): Expected outputs change only through `run.py --update --prd NNN`. The command refuses to run without `--prd`, and every update adds a line to `tests/golden/CHANGES.md` with the date, the case ids, the PRD id and the reason.
- R-011-10 (MUST): Each of the 121 existing 3.x test functions has a comment `# T-011-n` directly above its `def` line, where n is the number in section 9.6. Test names are unchanged.
- R-011-11 (MUST): A case whose known deviation is recorded (section 9.8) reports KNOWN and not PASS. The run exits 0 when every non-known case passes and exits non-zero on any unexpected diff, including a diff in a KNOWN case that is not the recorded one.
- R-011-12 (SHOULD): The full golden run (all non-exempt cases, Python engine, Linux x64) finishes in under 60 s. Written reason if it does not: the case count is above 100 and the decision is made in PRD-011 itself.
- R-011-13 (MUST): The Python run pins every clock read listed in section 9.7 (`now()`, `time.time()`, and the `datetime.now()` calls) to the fixed instant 2026-11-27 12:00:00 local. The Rust core must honour `HUMONA_NOW` for the same effect (added in PRD-020). A test fails if the list of direct clock reads in `engine/humona.py` differs from section 9.7.
- R-011-14 (MUST): Expected files are UTF-8 with LF line endings. The runner rejects an expected file that contains a CR byte, except files under `cases/*/expected/vault/` for the CRLF cases, which keep the bytes the engine wrote.
- R-011-15 (MUST): Every case records the exit code as observed on 3.x. A different exit code is a diff.
- R-011-16 (SHOULD): The runner prints a coverage report: commands covered and exempt, hook registrations covered, and the share of the 20 keys of PRD-010 section 9.3 that some case writes.
- R-011-17 (MAY): `--engine` accepts a directory containing an older engine (for example a copy of 3.0.1), so PRD-055 can produce the baseline from the same case set.

## 7. Surfaces
### 7.1 CLI command and JSON output
PRD-011 adds no product command. It adds a developer runner:

```text
python3 tests/golden/run.py [--engine python|<path>] [--case <id>] [--json]     # exit 0: no unexpected diff
python3 tests/golden/run.py --update --prd 011 [--case <id>]                       # refuses without --prd
```
With `--json`, the runner prints one object per case:
```json
{ "runner": "golden", "engine": "python", "cases": [{ "id": "g-search-01", "result": "PASS", "exit": 0 }], "unexpected": 0, "known": 3 }
```
The runner is stdlib-only, like the 3.x suite.

### 7.2 MCP tool
Not applicable as a product surface. Golden cases exercise the 3.x MCP server by stdin JSON-RPC (`cmd_mcp`,
`engine/humona.py:3311`): one case sends `initialize` and `tools/list`, one calls `search`, one calls
`remember`, one sends garbage. The tool reference itself is PRD-023's.

### 7.3 Skill and slash command
Not applicable. The golden runner is developer tooling. Skills and slash commands are not part of the
golden contract; the hook registrations in section 9.3 are.

## 8. Data and spec changes
- Schema: none. `SCHEMA` stays 1. The golden set reads and writes vaults in the PRD-010 layout.
- Files added (when PRD-011 is implemented, not by this document): `tests/golden/run.py`,
  `tests/golden/clock_shim.py`, `tests/golden/normalise.py`, `tests/golden/CHANGES.md`,
  `tests/golden/fixtures/vault-synthetic-v1/`, `tests/golden/fixtures/ws-synthetic-v1/`,
  `tests/golden/fixtures/cc-synthetic-v1/`, `tests/golden/fixtures/MANIFEST.sha256`, and `tests/golden/cases/<id>/`.
- Comments added to `tests/test_humona.py`: one `# T-011-n` line above each of the 121 functions. No
  behaviour change, no rename.
- Spec and reference changes: none.
- Migration: none.

## 9. Design notes
### 9.1 Layout
```text
tests/golden/
  run.py                      runner; --engine, --case, --json, --update --prd
  clock_shim.py               pins the clock for the Python engine (section 9.7)
  normalise.py                rules N1 to N8 only (section 9.4)
  CHANGES.md                  golden update log (R-011-9)
  fixtures/
    vault-synthetic-v1/memory/    synthetic memory tree (section 9.2)
    ws-synthetic-v1/              synthetic workspace: git repo with remote alpha, small code files for code, map, outline
    cc-synthetic-v1/              one synthetic Claude Code session log for catchup
    MANIFEST.sha256
  cases/<case-id>/
    case.json                 argv, stdin, env overrides, steps, expected exit, known deviation or null
    expected/stdout.txt       normalised stdout
    expected/stderr.txt       normalised stderr
    expected/vault.manifest   one line per file under memory/ after the case: relative path, SHA-256 of normalised bytes
    expected/vault/...        normalised copies of memory files the case created or changed
```
Case ids: `g-<command>-<nn>` for command cases, `h-<hook>-<nn>` for hook cases.

### 9.2 Fixture vault (synthetic, `vault-synthetic-v1`)
The fixture is hand-written and committed. It contains about 30 notes, each with a fictional title and
content, and covers every 3.x path that a golden case needs:

- long-term notes in Semantic, Episodic, Procedural and Core (Core includes one Claude Code style note with a
  nested `metadata:` block and `name`/`description` keys);
- a title with a colon (quoting), a note with `private: "true"` under `private/semantic/`, one archived note in `Archive/`;
- a supersede pair (`supersedes`, `superseded_by`, `superseded`);
- a note with `valid_until` in the past and one with `valid_from` in the future (validity cases);
- two project cards and maps (`alpha`, `beta`), one working-memory file (`2-Working/alpha.md`), one episode in `1-ShortTerm/`;
- a knowledge corpus `knowledge/synthetic-docs/` of three chunks;
- a broken link, two orphan long-term notes, one duplicate title (lint cases);
- one note of about 40 words of Turkish function words under `3-LongTerm/Semantic/` (so `not_in_english`
  behaviour is frozen). Content is invented for the fixture; it is not a real note.

The fixture does not contain any note from the real vault, and no real project name (the projects are `alpha` and `beta`).

### 9.3 Hook registrations (from `setup/install.py`, lines 92 to 98)
| Event | Matcher | Command | Golden cases |
|---|---|---|---|
| SessionStart | none | `context` | `h-context-01`, `h-context-02` (plain and budget) |
| UserPromptSubmit | none | `hint` | `h-hint-01` (matching prompt), `h-hint-02` (unrelated), `h-hint-03` (short prompt, ignored) |
| UserPromptSubmit | none | `sense` | `h-sense-01` |
| PostToolUse | `Edit\|Write\|MultiEdit\|NotebookEdit\|Bash` | `sense` | `h-sense-02` (Edit payload), `h-sense-03` (Bash payload) |
| PostToolUseFailure | `.*` | `sense` | `h-sense-04` |
| PreCompact | none | `consolidate --quiet` | `h-consolidate-01` |
| SessionEnd | none | `consolidate --quiet` | `h-consolidate-02` |

Each hook case stores the JSON payload in `case.json` (R-011-2). `hint` and `context` also store the injected
block as expected stdout.

### 9.4 Normalisation rules (exactly these, R-011-7)
- N1 Paths: the vault root, state directory, workspace root and the checkout path are replaced by `<VAULT>`, `<STATE>`, `<WS>` and `<CODE>`. Backslashes in path-like tokens are replaced by `/` (for Windows runs).
- N2 Dates and times: the frozen date `2026-11-27` is replaced by `<TODAY>`; the frozen time `12:00` by `<NOW>`; a `YYYY-MM-DD HH:MM` value with the frozen date is replaced by `<NOW>` as a whole.
- N3 Durations: a decimal number followed by `s` (for example `0.56 s`) is replaced by `<T>s`.
- N4 Version: the engine version string (`3.0.1`, or `4.0.0-alpha` for the Rust binary) is replaced by `<VERSION>` in the `humona` field of JSON and in `--version` output.
- N5 Console line endings: CRLF is replaced by LF in stdout and stderr only. Vault files are not touched by N5, so the CRLF deviation stays visible.
- N6 Temporary suffixes: a random suffix of a test temp directory (`humona-test-<random>`) is replaced by `<TMP>`.
- N7 Floats: a JSON number with more than 3 decimals is compared with absolute tolerance 0.0005 (Python prints scores with one or two decimals; the Rust core must print the same digits, and this tolerance only absorbs representation).
- N8 Process noise: a line that starts with `warning: ` from the Python interpreter itself is removed.

No other rule may be added. Ranking order, line order, key order, quoting, whitespace, and the wording of
messages are compared exactly. They are part of the parity contract, not a wording promise.

### 9.5 Coverage and exemptions
The 50 subcommands (`main()`, `engine/humona.py:3855`): `archive`, `autorecall`, `backup`, `board`,
`card`, `catchup`, `code`, `consolidate`, `context`, `decide`, `distill`, `doctor`, `episode`, `facts`,
`forget`, `help`, `hint`, `index`, `ingest`, `init`, `links`, `llm`, `lint`, `map`, `mcp`, `memory-tool`,
`migrate`, `outline`, `pause`, `profile`, `promote`, `recall`, `refs`, `reindex`, `remember`, `report`,
`resume`, `search`, `semantic`, `sense`, `shared`, `stats`, `sync`, `task`, `timeline`, `update`,
`upgrade`, `vault`, `whose`, `working`.

| Command | Planned cases (minimum) | Notes |
|---|---|---|
| archive | 1 | moves a note to `Archive/` |
| autorecall | 2 | on, status |
| backup | 2 | `--into` (archive bytes not compared, only its restore), `--restore` |
| board | 2 | plain, `--json` |
| card | 2 | create, `--show` |
| catchup | 1 | recovers the killed session in `cc-synthetic-v1` |
| code | 2 | query; `-t docs` |
| consolidate | 2 | `--quiet` after episodes; episode promotion candidates |
| context | 2 | plain; `--json` |
| decide | 2 | no provider (null answer); stub provider on a local port |
| distill | 2 | no provider; `--write` with stub provider |
| doctor | 2 | plain (installation FAIL lines recorded); `--fix` on an unquoted header |
| episode | 2 | plain; with `-s` |
| facts | 2 | plain; `--json`; `--stale` |
| forget | 3 | dry run; refused without `--yes`; `--yes` on archived notes |
| help | 1 | full help text |
| hint | 3 | matching; unrelated; short prompt (also `h-hint-*`) |
| index | 1 | writes `index.md` and per-layer `MEMORY.md` |
| ingest | 1 | `ws-synthetic-v1/docs` |
| init | 1 | with HOME overridden; the hook install is covered by parity tests |
| links | 2 | plain; `--json` |
| llm | 2 | status without config; test against a local stub HTTP server |
| lint | 2 | plain; `--json` |
| map | 1 | project `alpha` |
| mcp | 3 | initialize and tools/list; search; remember; garbage input |
| memory-tool | 3 | view; create; str_replace |
| migrate | 1 | `--dry-run` only (the real migration is PRD-090) |
| outline | 1 | one file in `ws-synthetic-v1` |
| pause | 1 | pause then resume are in one case; `resume` has its own case |
| profile | 1 | `profile normal` |
| promote | 1 | marks a note promoted |
| recall | 2 | existing note (bump); archived or superseded note |
| refs | 1 | one symbol in `ws-synthetic-v1` |
| reindex | 1 | rebuild from scratch |
| remember | 5 | add; SIMILAR EXISTS; `--into`; `--supersedes`; `--private` and quoting |
| report | 1 | 15 most recent entries |
| resume | 1 | after pause |
| search | 3 | text; `-t`; `--json` |
| semantic | 1 | `status` only. `install` and `on` are exempt: they download a model |
| sense | 4 | the four `h-sense-*` cases of 9.3 |
| shared | 2 | show; set to fixture; `--off` |
| stats | 2 | plain; `--json` |
| sync | 1 | status with `HUMONA_NO_SYNC=1` and no remote |
| task | 3 | add; start; done without `--verify` (refused) |
| timeline | 2 | plain; `--json` |
| update | 0 | exempt: needs the network (see exemptions below) |
| upgrade | 0 | exempt: needs the network, git tags and a signed release (see below) |
| vault | 2 | show; set |
| whose | 2 | routes to `alpha`; no route |
| working | 3 | show; `--add`; `-` from stdin |

Exemptions, each with an owner PRD and a reason:
- `update`: fetches the checkout over the network. Owner: PRD-091. No parity test covers it; PRD-091 adds one for the offline refusal path.
- `upgrade`: needs the network, git tags and signature verification (`--verify-tags`). Owner: PRD-091. Covered in parity by T-011-94 to T-011-96 (`TestReleaseSafety`).
- `semantic install` and `semantic on`: download an embedding model. Owner: PRD-050 and PRD-020. `status` is covered.

Total planned golden cases: about 100, including the 11 hook cases of section 9.3. The exact count is printed by
the coverage report (R-011-16).

### 9.6 Mapping of the 121 existing 3.x tests (answers PRD-000 Q7)
The IDs follow source order in `tests/test_humona.py`. The ranges below are verified against the file on
2026-11-27: 31 test classes, 121 test functions. Class names do not always describe content. For example,
`TestWrittenInEnglish` (tests 78 to 82) also holds the version, plugin and engine-map checks; the owner
column is set per test where that matters.

| IDs | Class (line) | Tests in the class | Owner PRD (proposal) |
|---|---|---|---|
| T-011-1 to T-011-5 | TestLongTermMemory (51) | remember, supersede, private, facts | 004 (gate), 021 |
| T-011-6 to T-011-8 | TestSearch (91) | keyword, typo, archive hidden | 020 |
| T-011-9 | TestDemoTool (111) | long-line folding | 021 |
| T-011-10 to T-011-15 | TestForget (126) | decay, forget confirm, anywhere, dry run, bulk, older-than | 021 |
| T-011-16 to T-011-18 | TestInjectedContext (186) | plain for humans, note cannot close tags, stdin never blocks | 022, 010 |
| T-011-19 to T-011-22 | TestAutoRecall (214) | pointer, unrelated, too short, switch off | 002 |
| T-011-23 to T-011-25 | TestEpisodes (240) | manual episode, catchup, working memory round trip | 021 |
| T-011-26 to T-011-29 | TestFrontmatter (266) | colon quoting, idempotent quoting, nested block survives, doctor fix | 010 |
| T-011-30 to T-011-31 | TestJsonSurface (309) | every read command valid JSON; context carries layers | 021 |
| T-011-32 to T-011-40 | TestProvider (328) | episode summary, provider, broken provider, decide schema, llm test, remember decide skip and update, distill | 021 |
| T-011-41 to T-011-46 | TestWikiLayer (449) | index catalogue, links, lint broken and orphan, superseded still linked, pages wanted, provenance | 021, 003 |
| T-011-47 to T-011-49 | TestRankingCache (506) | edits outside the CLI, reindex, sharded cache | 020 |
| T-011-50 to T-011-52 | TestContextBudget (536) | pointer not injected twice, session start claims, bodies never None | 022, 002 |
| T-011-53 to T-011-55 | TestTaskList (570) | done needs verification, open tasks at session start, JSON per project | 021 |
| T-011-56 to T-011-61 | TestBoardAndRouting (595) | board stages, board written into vault, whose routes, cross-project flag, interrupted session | 001, 021 |
| T-011-62 to T-011-67 | TestMemoryTool (660) | view, create/replace/insert/delete/rename, error strings, root protected, traversal refused, view range | 023, 071 |
| T-011-68 | TestConfinement (735) | recall cannot read or write outside the vault | 071 |
| T-011-69 to T-011-70 | TestCaptureControl (746) | pause and resume, failures captured | 021 |
| T-011-71 to T-011-74 | TestSafety (768) | secrets masked, private prompt text not stored, non-UTF-8 console, doctor without machine | 071, 021 |
| T-011-75 to T-011-77 | TestBackwardCompatibility (803) | old env names, old schema marker name, element prefix | 010, 024 |
| T-011-78 to T-011-82 | TestWrittenInEnglish (836) | no foreign prose; version everywhere (79: 091); plugin hooks (80: 024); engine map (81: 021); rules block (82: 024) | 010 (78), per test as shown |
| T-011-83 to T-011-86 | TestExactResolution (908) | bare file name, short-term by file name, ranked guess flagged, `--into` refuses a guess | 003, 021 |
| T-011-87 to T-011-90 | TestValidity (948) | expired note leaves index, lint lists expired, future validity, cache rebuilt when meta keys change | 010 (87 to 89), 020 (90) |
| T-011-91 to T-011-93 | TestCodeSearch (986) | defining file and line, type filter, vault not searched as code | 021 |
| T-011-94 to T-011-96 | TestReleaseSafety (1022) | failing health check rolls back, yanked version refused, failing suite stops upgrade | 091 |
| T-011-97 to T-011-99 | TestVaultSafety (1096) | older engine refuses newer vault (97: 010), backup round trip (98: 040), restore refuses to overwrite (99: 040) | 010, 040 |
| T-011-100 to T-011-103 | TestMcpServer (1125) | handshake and list, remember through MCP, unknown tool and method, garbage on the wire | 023 |
| T-011-104 to T-011-108 | TestSharedVault (1171) | shared searchable with prefix, read without write, writes refused (106), maintenance never reaches shared, set and off | 040 |
| T-011-109 to T-011-110 | TestFolderIndexes (1229) | MEMORY.md per layer leaves Core alone; session start reports cap use | 021, 022 |
| T-011-111 to T-011-118 | TestInstallLayout (1246) | code and memory apart; vault location; vault move; vault move refuses overwrite; upgrade without checkout; bench; install passes doctor; upgrade never runs git in vault | 091, 024 |
| T-011-119 to T-011-121 | TestPackagedInstall (1346) | upgrade names its registry; checkout upgrades with git; vault never defaults into site-packages | 091 |

Each parity test T-011-n proves R-011-3 (the Python 3.0.1 baseline keeps passing) for its behaviour. R-011-10 is
proven by T-011-131 (the comments exist and the names are unchanged). The IDs are assigned in source order
when PRD-011 is implemented; the proposal is that the comment, not the name, carries the ID (see section 16, Q7).

### 9.7 Clock pinning
The Python run starts through `clock_shim.py`, which imports `engine/humona.py` by path, sets `humona.now` to a
function returning 2026-11-27 12:00:00 local, replaces `time.time` with a function returning the matching epoch
value, and replaces `humona.dt.datetime.now` through a wrapper. It then calls `humona.main()` and exits with its
return code. The direct clock reads that must be pinned, verified by T-011-134 against the file, are:

| Line (2026-11-27) | Read | Use |
|---|---|---|
| 175 | `dt.datetime.now()` in `now()` | date of every note |
| 922 | `time.time()` | catch-up cutoff |
| 1321, 1343 | `time.time()` | spawn wait and deadline |
| 1498 | `time.time()` and `os.path.getmtime` | age of a note without a date |
| 1528, 1530 | `time.time()` | reindex timing, normalised by N3 |
| 2693 | `time.time()` | injection TTL |
| 3034, 3067 | `dt.datetime.now().timestamp()` | lock and status staleness (120 s) |

Golden cases do not depend on wall-clock staleness except through these reads. The Rust core reads `HUMONA_NOW`
(RFC 3339 or `YYYY-MM-DD HH:MM:SS`) for every read in this table (PRD-020).

### 9.8 Known deviations
These are recorded as KNOWN cases (R-011-11). Each has a PRD-010 test that states the spec-correct result.

| Case | 3.x result (expected in the golden file) | Spec-correct result | PRD-010 test | Platforms |
|---|---|---|---|---|
| `g-remember-09` (Windows write) | file written with CRLF | LF | T-010-15 | W-x64 (inferred) |
| `g-doctor-09` (non-integer marker) | writes proceed as schema 1 | writes refused | T-010-6 | all four |

The first two are inferred from the code (no newline argument, `startswith("---\n")`) and must be measured on W-x64
before the expected files are written. If the measurement shows no deviation, the case becomes a plain PASS and the
row is removed from this table through `CHANGES.md`.

### 9.9 Alternatives rejected
- Snapshot the output of the 3.x engine by hand, command by command: rejected. Expected files are generated by the
  runner (`--update --prd`), so the review is of the diff, and the diff is the audit trail (R-011-9).
- Make the Python engine print a clock override variable: rejected for 3.x, because it changes the code under test.
  The shim does the same without changing `engine/humona.py`. Rust gets `HUMONA_NOW`, which is an explicit product
  feature in PRD-020 and not a test-only switch.
- Compare outputs with a fuzzy matcher: rejected. Exact comparison after N1 to N8 makes parity a yes or no answer.
- Write one test per golden case (about 100 new IDs): rejected for now. The runner is one test (T-011-124) and
  each case is data. The coverage report (R-011-16) makes gaps visible, which is the job the IDs would do.

### 9.10 Code locations
- `engine/humona.py:3855` `main()` (the subcommand table), `:3311` `cmd_mcp`, `:2719` `cmd_hint`, `:2169` `cmd_lint`,
  `:1436` `search_docs`.
- `setup/install.py:88-108`: hook registrations.
- `tests/test_humona.py:24-39`: `BrainCase`, the throwaway vault and environment that the golden runner copies.

## 10. Tests
Parity tests (the 121 existing 3.x functions) are listed as ranges. Each row names the requirement it proves.

| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-011-1 to T-011-121 | unit, integration (existing) | R-011-3 | all four | The 3.x suite as it stands, per the table in section 9.6 |
| T-011-122 | integration | R-011-1 | all four | The subcommand table in 9.5 equals `main()`'s subparser names (50), and each row has a case or an exemption |
| T-011-123 | integration | R-011-2 | all four | Each hook row in 9.3 equals an entry in `setup/install.py`, and each has a case whose stdin is stored |
| T-011-124 | golden | R-011-3 | all four | Runner over every non-exempt case with `--engine python`: zero unexpected diffs |
| T-011-125 | golden | R-011-4 | all four | Two runs in a row give identical normalised output and manifests |
| T-011-126 | unit | R-011-5 | all four | A stub engine that prints fixed text fails by case id; the same cases pass with `--engine python` without edits |
| T-011-127 | unit | R-011-6 | all four | Planted changes (one deleted note, one extra file, one changed byte) each produce a named diff |
| T-011-128 | unit | R-011-7 | all four | The rule list in `normalise.py` equals the rules in section 9.4, compared as text |
| T-011-129 | security | R-011-8 | all four | Fixture manifest hashes match; a scan finds no e-mail address, no `SECRET_RES` match, no path under a home directory |
| T-011-130 | unit | R-011-9 | all four | `--update` without `--prd` refuses; with `--prd 011` it writes one line to `CHANGES.md` |
| T-011-131 | unit | R-011-10 | all four | Each of the 121 functions has the comment `# T-011-n` and its original name |
| T-011-132 | unit | R-011-11 | all four | A recorded KNOWN case reports KNOWN and exit 0; a different diff in the same case is an unexpected diff and exit non-zero |
| T-011-133 | perf | R-011-12 | Linux x64 (budget), others measured | The full non-exempt golden run takes under 60 s; warm run, one run, wall clock |
| T-011-134 | unit | R-011-13 | all four | The clock shim pins `today()`, `time.time()` and the `datetime` calls; the list of direct reads in `engine/humona.py` equals section 9.7 |
| T-011-135 | unit | R-011-14 | all four | The runner rejects an expected text file that contains a CR byte; vault expected files keep CRLF bytes where the case says so |
| T-011-136 | unit | R-011-15 | all four | A changed exit code is reported as a diff |
| T-011-137 | unit | R-011-16 | all four | The coverage report lists 50 commands, 6 hook registrations and the share of the 20 keys |
| T-011-138 | unit | R-011-17 | all four | `--engine <dir>` accepts a directory holding an older engine copy |

Coverage (requirement to tests):
- R-011-1: T-011-122
- R-011-2: T-011-123
- R-011-3: T-011-1 to T-011-121, T-011-124
- R-011-4: T-011-125
- R-011-5: T-011-126
- R-011-6: T-011-127
- R-011-7: T-011-128
- R-011-8: T-011-129
- R-011-9: T-011-130
- R-011-10: T-011-131
- R-011-11: T-011-132
- R-011-12: T-011-133
- R-011-13: T-011-134
- R-011-14: T-011-135
- R-011-15: T-011-136
- R-011-16: T-011-137
- R-011-17: T-011-138

Failure and edge cases:
- T-011-127 (planted changes), T-011-132 (known deviation versus new diff), T-011-130 (refusal without PRD id),
  T-011-129 (secret and path scan), T-011-135 (CR bytes in text output).
- Golden cases that expect a failure (for example `g-forget-02`, refused without `--yes`; `g-task-03`, done without
  verification) are PASS when the failure matches.

## 11. Performance budget
| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| Full golden run, non-exempt cases, Python engine | under 60 s on Linux x64 | one warm run after the first, wall clock | not measured; no runner exists yet |
| Full 3.x suite, `tests/test_humona.py` | not changed by this PRD; recorded | one run | about 95 s (CLAUDE.md, 2026-11-27) |

The 60 s budget (R-011-12) is a SHOULD with a written decision path: if the budget is missed, PRD-011 records the
cases responsible and proposes a split into fast and full sets. It does not drop cases.

## 12. Security and privacy
- Threat: a real note, name, path or secret enters a fixture or an expected output through a copy from the real
  vault. Mitigation: fixtures are hand-written; a manifest check (R-011-8) and a content scan (T-011-129) run
  before every golden run. Test: T-011-129.
- Threat: an expected output records a machine path or a user name (`/Users/<name>/...`). Mitigation: N1 replaces
  every machine path; `HOME` is set to the temporary directory in every case. Test: T-011-129 scans the outputs.
- Threat: an update silently rewrites expected outputs to match a regression. Mitigation: `--update` needs a PRD id and
  writes `CHANGES.md` (R-011-9). Test: T-011-130.
- Threat: the golden runner or a case calls the network (for example `llm` or `update`). Mitigation: the `llm` case
  uses a local stub on `127.0.0.1`; `update` and `upgrade` are exempt; the environment sets `HUMONA_NO_SYNC=1`.
  Test: T-011-126 (the runner runs offline).
- Stored: fixture files in the repository (synthetic); expected outputs in the repository (normalised); no output is
  stored outside the temporary directory during a run.

## 13. Rollout and migration
- Default: the runner is developer tooling. No engine default changes.
- Existing 3.x vaults: unchanged. The runner never opens the real vault: every case uses a temporary vault (R-011-8).
- Rollback: delete `tests/golden/` and the 121 comment lines. The 3.x suite is unchanged in behaviour.
- P1 use: the Rust binary runs the same cases with `--engine`. Any KNOWN case that the Rust core fixes must be moved
  to PASS in the same change with a `CHANGES.md` line, so no deviation is hidden.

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
- [ ] PASS  [ ] FAIL  The subcommand table in 9.5 matches `main()` (50 names), and the exemption list is complete.
- [ ] PASS  [ ] FAIL  The 121 comment IDs in 9.6 match the source order, and the class ranges sum to 121.
- [ ] PASS  [ ] FAIL  The clock read list in 9.7 matches the file at the audit date, and the shim pins every entry.
- [ ] PASS  [ ] FAIL  Each KNOWN case in 9.8 still fails on 3.x for the stated reason, and the spec test still states the spec-correct result.
- [ ] PASS  [ ] FAIL  `CHANGES.md` has an entry for every expected-output change since the last audit.
- Key mutation paths for this PRD: `clock_shim.py` (remove the `time.time` pin: T-011-134 fails), `normalise.py`
  (remove rule N2: T-011-124 fails), the comparison of vault manifests (T-011-127), the KNOWN handling (T-011-132).

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Golden outputs freeze 3.x bugs that the 4.0 design wants to change | high | med | Each bug is a KNOWN case with its spec test (section 9.8); changes need `--prd` and a CHANGES line (R-011-9) |
| The clock pin misses a read and a case becomes date-dependent | med | med | T-011-134 compares the file's clock reads with section 9.7 on every run |
| Ranking ties change order across Python and Rust | med | high | Exact comparison; any tie found is a parity finding for PRD-020, not a normalisation case |
| The run is too slow to use before each push | med | low | R-011-12 and the split path in section 11 |
| The runner is wrongly treated as proof of the Rust core | low | med | Section 10 keeps the runner's own tests separate; the audit of PRD-020 names the golden run as one input |

## 16. Open questions
- Q1: Clock for the Rust core. Options: `HUMONA_NOW` as a documented, supported variable (this PRD's proposal, and
  PRD-020 implements it); or a test-only build flag. Decided by: Mesut, at PRD-020. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q2: Windows measurement before the expected files for `g-recall-09` and `g-remember-09` are written. Options: measure on a W-x64
  runner in the public CI (needs Q3 of PRD-000); measure on a local Windows machine once. Decided by: Mesut.
- Q3: Golden cases that touch the state directory (sensory trace, ledger). This PRD compares only the vault. Options: add a
  separate state comparison in P1; or keep state out of parity. Decided by: Mesut, at PRD-020. **Decided 2026-11-30 (Mesut): vault only, as drafted; state stays out of parity in P1.**
- Q4: The 60 s budget (R-011-12). Options: keep; or measure first and set. Decided by: Mesut.
- Q5: Whether the 3.x suite itself moves to `tests/unit` (PRD-000 Q6). This PRD proposes no move: the comments carry the IDs
  and the path in `TESTING.md` stays allowed (R-000-8 allowlist). Decided by: Mesut, at this PRD's approval. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q6: PRD-000 Q6 answer (proposal): keep `tests/test_humona.py` where it is until P1; from P1, `tests/unit/` holds the
  pure-function tests and the golden runner lives in `tests/golden/`. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q7: PRD-000 Q7 answer (proposal): the 121 tests keep their names and get IDs T-011-1 to T-011-121 by comment (section 9.6).
  Owners are shown per class; the owner PRDs do not take over the tests, they take over the behaviour. Alternative: map each
  test to its owner PRD's ID. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q8: Test runner for golden cases in Rust. Options: the same stdlib runner calls the binary (this PRD's proposal); or a Rust
  harness that reads the same case files. Decided by: Mesut, at PRD-020. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.0 | Approved by Mesut. Questions in section 16 that wait for a measurement, spike or phase start stay open and are decided when that point comes | Mesut (approval) |
| 2026-11-30 | 0.3 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.2 | Opus review: CRLF read deviation removed (read_text uses universal newlines, verified); only the CRLF write deviation stays | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft: command and hook coverage from `main()` and `setup/install.py`; 121-test mapping verified against the file; clock reads from the engine | Claude (draft for Mesut) |
