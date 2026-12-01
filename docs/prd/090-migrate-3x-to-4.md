---
id: "090"
title: "Migrate 3.x to 4.0"
status: approved
version: "4.0-alpha"
phase: "P2"
owner: Mesut
created: 2026-11-27
updated: 2026-12-01
depends_on: ["000", "010", "011", "021", "022", "023", "024", "055"]
adrs: ["0028", "0029"]
---

# PRD-090: Migrate 3.x to 4.0

## 1. Summary
PRD-090 adds `humona migrate [--dry-run] [--rollback]`, the one command that moves an existing 3.x
installation to the 4.0 binary. It snapshots the vault metadata and the engine state, imports the
state into SQLite, rebuilds the indexes beside the vault, verifies the result on a copy of the vault
(doctor, golden suite, eval parity with 3.x), and only then swaps the hook commands and the `humona`
name on PATH. The vault notes are never rewritten. The Python engine stays installed until the user
removes it (ADR 0029), and `--rollback` restores `settings.json` byte for byte. Success is measured by the migration
tests on all four platforms, by an eval output equal to 3.x (PRD-055) on a copy of the real vault,
and by `humona doctor` reporting no failure after the migration.

## 2. Problem
Observed on 2026-11-27 (measured or read from the code):

- A 3.x install writes hook commands that run the Python engine by absolute path into
  `~/.claude/settings.json` (`setup/install.py:75-111`, seven entries). A 4.0 binary cannot take over
  those entries without an explicit step, and a manual edit is what this PRD replaces.
- The 3.x engine keeps machine-local state in the state directory (`engine/humona.py:55-76`,
  `_state_dir()`: `humona`, with the legacy `brain` name read when only that exists): `config.json`,
  per-session ledgers `injected-<sid>.json` with a 2-day TTL (`engine/humona.py:2674-2692`), and the
  recall log of PRD-002. Nothing today moves that state into a typed store.
- The 3.x `humona migrate` (`engine/humona.py:3743`) brings the vault schema forward. It does not
  cover the engine, the hooks or the state, so the name `migrate` is already used for a smaller job.
- Measured 2026-11-27 (design section 2): `humona hint` 0.20-0.27 s warm, doctor 27/27, 507 markdown
  files, 312 searchable. These are the 3.x baseline the 4.0 verification compares with.
- There is no rollback path. A failed hook swap today means a manual edit of `settings.json`.

Evidence source: the 3.0.1 working tree, `setup/install.py` and `engine/humona.py` as cited, and the
design document section 13 (2026-11-27). A migration dry run on a copy of the real vault has not yet
been done; it is the first open measurement (Q5).

## 3. Goals
- G1: One command moves a 3.x install to 4.0 with a dry run that writes nothing.
- G2: A failure at any step before the commit point leaves the 3.x install working, unchanged.
- G3: Rollback restores `settings.json` to the bytes it had before the migration.
- G4: The vault is never rewritten, and its schema stays 1 (PRD-010, VERSIONING.md).
- G5: Eval output after migration equals eval output before it (PRD-055), on a copy of the real vault.

## 4. Non-goals
- New installs with no 3.x present: PRD-024 (`humona setup`) and PRD-091 (packages).
- Vault format change or a schema bump: none in 4.0-alpha (PRD-010 R-010-5, R-010-11).
- Removing the Python engine: it stays until the user removes it (ADR 0029). Automatic removal is out of scope.
- Migrating between machines or syncing snapshots: PRD-042 (remote machines), and snapshots are never
  synced (state is machine-local).
- Migrating the sync providers' configuration: PRD-040. Only the local backup record is read here.
- A MCP tool for migration: none (section 7.2).

## 5. Users and real scenarios
Users: Mesut as the first user (us first); any 3.0.x user who installed the engine from the public
repository; a support reader who needs to know what changed on a machine.

- Given a 3.0.1 install with 507 notes, when the user runs `humona migrate --dry-run`, then the output
  lists the steps and the paths it would write, the SHA-256 manifest of the vault, `settings.json` and
  the PATH shims is unchanged after the run, and the exit code is 0.
- Given the same install, when the user runs `humona migrate` and the verification on the copy fails
  on the golden suite, then the run stops before the commit point, the hooks and the PATH shims are
  byte-identical to before, `humona` still runs the 3.x engine, and the exit code is 1.
- Given a migrated install, when the user runs `humona migrate --rollback` after a Claude Code session
  that did not change `settings.json`, then `settings.json` equals the snapshot bytes (SHA-256 equal),
  and `humona` runs the 3.x engine again.
- Given a migrated install where the user edited `settings.json` after the migration, when the user
  runs `humona migrate --rollback`, then the command refuses, writes the current file to
  `settings.json.pre-rollback`, and changes nothing until `--force` is given.
- Given a crash (power loss) after the 4.0 binary was installed but before the commit point, when the
  next `humona migrate` runs, then it first rolls back the unfinished run and then reports the state.

## 6. Requirements
- R-090-1 (MUST): `humona migrate --dry-run` reads the 3.x install and writes nothing. A SHA-256
  manifest of the vault, the state directory, `settings.json` and the PATH shims is equal before and
  after the run.
- R-090-2 (MUST): Before the first write, a snapshot is created under `<state>/migrations/<run-id>/`:
  the original bytes of `settings.json`, `config.json`, every `injected-*.json` ledger, a manifest of
  every note with its SHA-256 and `recall_count`, the inventory of the state directory, and the
  readlink or content of each PATH shim. Each copied file is verified against its source hash, and the
  snapshot manifest records the 3.0.1 version string. The snapshot files are readable by the user only
  (mode 0600 on POSIX, user-only ACL on Windows).
- R-090-3 (MUST): The migration never writes to the vault: after a run that reaches the commit point,
  the SHA-256 of every file under `memory/` is equal to its value before the run. No note is
  rewritten, and the schema marker `memory/.humona-schema.json` is neither created nor changed.
- R-090-4 (MUST): The 3.x state (the content of `config.json`, the ledgers still inside their TTL and
  the recall log when present) is imported into the 4.0 SQLite database under `<state>/4.0/`. Expired
  ledgers are counted and not imported. The 3.x files are copied, not moved, and their SHA-256 is
  unchanged after the run.
- R-090-5 (MUST): The indexes (tantivy and SQLite tables of PRD-020) are built under `<state>/4.0/`,
  never inside the vault. Two rebuilds from the same vault give the same document count and the same
  per-note hash table.
- R-090-6 (MUST): Before the commit point the run verifies, against a copy of the vault with a
  separate state directory: (a) `humona doctor` of 4.0 exits 0 with no FAIL line; (b) the eval of 4.0
  and of the 3.0.1 engine on the same copy produce equal metric values and equal per-case `ok` values
  (fields `humona` and `engine` excluded); (c) the golden suite of PRD-011 passes on the 4.0 binary.
  Any failure starts the rollback path (R-090-10).
- R-090-7 (MUST): The commit point replaces only the hook groups whose command runs the 3.x engine or
  a humona binary (the form written by `setup/install.py`). Every other key and group in
  `settings.json` is kept. The file is written atomically after the original bytes are in the
  snapshot.
- R-090-8 (MUST): After the commit point, `humona` and the `brain` alias on PATH run the 4.0 binary,
  and the 3.0.1 engine files stay in place at their recorded location, reachable as `humona-3`
  (SHOULD for the alias, MUST for the files).
- R-090-9 (MUST): `humona migrate --rollback` restores `settings.json` to the snapshot bytes; the
  SHA-256 after rollback equals the value recorded in the snapshot manifest. It restores the PATH shim
  targets to the 3.x values. It leaves the vault and the 3.x state files unchanged. When
  `settings.json` differs from the bytes the migration wrote, the command refuses, copies the current
  file to `settings.json.pre-rollback`, and proceeds only with `--force`.
- R-090-10 (MUST): A failure at any step before the commit point leaves the 3.x install working: the
  hooks, the PATH shims and the 3.x state files are byte-identical to their state before the run, and
  the 3.x golden suite passes. A failure at or after the commit point triggers the rollback in the
  same run.
- R-090-11 (MUST): A run that was interrupted (its `status.json` in the snapshot directory still says
  `in-progress`) is rolled back by the next `humona migrate` or `humona migrate --rollback` before any
  other step runs.
- R-090-12 (MUST): On an install that is already migrated, `humona migrate` prints `already migrated`,
  exits 0 and writes nothing.
- R-090-13 (MUST): The migration finds the state directory and the vault with the same rules as the 3.x
  engine (`HUMONA_STATE` and `HUMONA_VAULT` first, then the platform default, then the legacy `brain`
  name when only it exists). Paths written into `settings.json` use forward slashes and are quoted, and
  a path containing a space is handled on all four targets.
- R-090-14 (MUST): When the vault schema marker is greater than the 4.0 `SCHEMA`, the migration exits 1
  and writes nothing (the guard of PRD-010 R-010-6).
- R-090-15 (SHOULD): On a synthetic vault of 507 notes, `--dry-run` finishes in under 2 s and a full
  migration including verification finishes in under 120 s on the reference machine (section 11).
- R-090-16 (MUST): The migration deletes no file. Snapshots are kept until the user removes them.
- R-090-17 (MUST): The eval parity output of R-090-6 contains no prompt text and no note stem from the
  private set (PRD-055 R-055-7). The real-vault rehearsal writes only aggregate counts into the phase
  audit.
- R-090-18 (MAY): Every sub-mode accepts `--json`, with the shape of section 7.1.
- R-090-19 (MUST): The migration records the 4.0 version and the run id in `<state>/migrations/<run-id>/
  status.json`, not in the vault. The vault schema stays 1.

## 7. Surfaces
### 7.1 CLI command and JSON output
```text
humona migrate [--dry-run] [--rollback] [--force] [--json] [--from PATH]
# exit 0: planned (dry run), committed, already migrated, or rolled back
# exit 1: refused, or failed and rolled back (3.x working)
# exit 2: usage
# exit 3: rollback failed; the command prints the manual steps and the path of the snapshot
```
```json
{ "humona": "4.0.0-alpha.1", "command": "migrate", "mode": "migrate", "status": "committed",
  "run_id": "20261127-120000-a1b2", "from": "3.0.1",
  "steps": [ { "name": "snapshot", "status": "ok" }, { "name": "import", "status": "ok" },
             { "name": "index", "status": "ok" }, { "name": "verify", "status": "ok" },
             { "name": "commit", "status": "ok" } ],
  "snapshot": { "path": "<state>/migrations/20261127-120000-a1b2", "files": 0 },
  "verify": { "doctor": "pass", "eval_parity": "pass", "golden": "pass" }, "warnings": [] }
```
`mode` is `dry-run`, `migrate` or `rollback`. `status` is one of `planned`, `committed`,
`already_migrated`, `rolled_back`, `refused`, `failed`. Adding a field is additive; renaming or
removing one is a MAJOR change (VERSIONING.md). Human output wording is not a compatibility promise.

### 7.2 MCP tool
Not applicable. Reason: migration replaces the binary that MCP clients connect to and edits the
hook file of the harness. Exposing it to a model over MCP would let a model change the install it
runs in, and no MCP client needs it. The MCP reference (PRD-023) lists no migrate tool.

### 7.3 Skill and slash command
- skill: `migrate` (PRD-024): runs `humona migrate --dry-run --json`, shows the step list in chat,
  asks one question, and runs `humona migrate` or `humona migrate --rollback` only after a yes in
  chat (permission for a system setting change, the safety rule of the session).
- slash command: none. Reason: a one-off operation; the skill is enough.

## 8. Data and spec changes
- Vault schema: none. Schema stays 1 and the marker is not written (R-090-3, R-090-19).
- New state directory layout (machine-local, never synced): `<state>/migrations/<run-id>/` (snapshot,
  `status.json`, `manifest.json`) and `<state>/4.0/` (SQLite database, index directory). Created only
  by a migration run.
- SQLite import (PRD-020): tables for the recall counts, ledgers and config values imported from 3.x.
  The schema is defined in PRD-020; this PRD adds no table.
- Spec: none. The vault format is unchanged (PRD-010).
- `settings.json`: only the hook commands of R-090-7 change.

## 9. Design notes
### 9.1 Pipeline and fault points
```text
0 preflight   read-only: find 3.x state and vault, schema guard, disk space, write permission   (F0)
1 snapshot    copy settings.json, config.json, ledgers, note manifest, shim targets; verify     (F1)
2 import      write <state>/4.0/humona.db from the snapshot copies                              (F2)
3 index       build <state>/4.0/index/ from the vault (read only on the vault)                  (F3)
4 install     place the 4.0 binary at <share>/4.0/bin/humona (not on PATH yet)                 (F4)
5 verify      doctor, golden, eval parity against a vault COPY with a temp state dir           (F5)
6 commit      write settings.json hook commands (atomic), swap PATH shims (atomic), status=committed   (F6)
```
Steps 0 to 5 change only `<state>/migrations/`, `<state>/4.0/` and `<share>/4.0/`. Hooks and shims
still point to 3.x, so an error there leaves 3.x working (R-090-10). Step 6 is the commit point. A
failure inside step 6 rolls back in the same run. Each step writes `status.json` before it starts, so
an interruption is recognised (R-090-11).

Verification (step 5) runs the 4.0 binary with `HUMONA_VAULT` set to the copy and `HUMONA_STATE` set to
a temporary directory, so the real vault and the real state are not touched. The eval copies the vault
itself (PRD-055 R-055-1).

### 9.2 Platform differences
| Item | macOS | Linux | Windows |
|---|---|---|---|
| State directory (3.x default) | `~/Library/Application Support/humona` | `$XDG_STATE_HOME/humona` (default `~/.local/state/humona`) | `%LOCALAPPDATA%\humona` |
| Legacy name read | `.../brain` when only it exists | same | same |
| PATH shim (3.x) | symlink `~/.local/bin/humona` and `brain` | same | `.cmd` shim and sh shim in `~/.local/bin`, user PATH |
| 4.0 binary location | `<share>/4.0/bin/humona` (symlink target) | same | `humona.exe` in the same folder |
| Hook command form | quoted absolute path, forward slashes | same | quoted absolute path, forward slashes |
| Atomic replace | `rename` over the target | same | `os.replace` (target not held open) |
| Snapshot file mode | 0600 | 0600 | user-only ACL |

The `<share>` folder is the path the 4.0 installer records (PRD-091); the migration reads it and does
not choose it.

### 9.3 Why copy, verify, commit
Copying the state and building the index beside the 3.x files costs disk space and time, but the 3.x
install is never in an unknown state. The verification on a copy catches an engine that differs from
3.x before any user-facing file changes. The commit is two atomic writes that can each be undone from
the snapshot.

### 9.4 Keeping the Python engine
The 3.0.1 engine files are never deleted by a migration. They are reachable as `humona-3`, so a rollback
and a comparison run (`humona-3 eval`) both work. It stays until the user removes it (ADR 0029).

### 9.5 Alternatives rejected
- In-place upgrade of `engine/humona.py` into the 4.0 binary: rejected. There is no in-place upgrade
  path between Python and Rust; the old engine would stop working halfway.
- Rewriting vault notes to add 4.0 keys during migration: rejected. Optional keys are optional (PRD-010
  R-010-15), and a rewrite would break the byte-level rollback story and the 3.x golden tests.
- A single `setup` run that both installs and migrates: rejected. Migration is opt-in and reversible;
  a fresh install is not (PRD-024).
- Renaming the state directory to `4.0`: rejected. The legacy name resolution would have to change,
  and the 3.x engine would lose its state on rollback.

### 9.6 Code locations
- `engine/humona.py:3743-3764` (`cmd_migrate`, the 3.x vault schema path, kept for the schema steps)
- `engine/humona.py:55-76` (`_state_dir`), `engine/humona.py:125-133` (vault and schema paths)
- `setup/install.py:75-111` (hook entries replaced at commit), `setup/install.py:48-70` (PATH shims)
- New in 4.0: `core/` module `migrate`, `core/` module `snapshot`, the status file format of section 8.

## 10. Tests
| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-090-1 | integration | R-090-1 | all four | `--dry-run` on a synthetic 3.0.1 install: SHA-256 manifest of vault, state, settings and shims equal before and after; exit 0. |
| T-090-2 | unit | R-090-1 | all four | Dry-run exit codes: 0 planned, 1 when a precondition fails (no 3.x install found), 2 for a usage error. |
| T-090-3 | migration | R-090-2 | all four | Snapshot holds every listed item; each file's SHA-256 equals its source; the manifest records 3.0.1; a copy fault (injected) aborts with status `failed` before any write. |
| T-090-4 | migration | R-090-3 | all four | After a full run on the synthetic vault, SHA-256 of every file under `memory/` is equal to the pre-run value; the marker is not created. |
| T-090-5 | migration | R-090-4 | all four | `config.json`, the ledgers within TTL and the recall log are imported; expired ledgers are counted; 3.x state files keep their SHA-256. |
| T-090-6 | unit | R-090-4 | all four | Import mapping for ledger TTL: a ledger 2 days + 1 s old is not imported; one 1 day old is. |
| T-090-7 | integration | R-090-5 | all four | Two index rebuilds give equal document counts and an equal per-note hash table; no file is created under `memory/`. |
| T-090-8 | eval | R-090-6 | all four | Eval of 4.0 and of 3.0.1 on the same fixture copy: `precision_at_k`, `recall_at_k`, `false_injection_rate`, `project_guess_precision`, `false_guess_rate` and per-case `ok` equal (PRD-055). |
| T-090-9 | integration | R-090-6 | all four | `humona doctor` of 4.0 against the copy exits 0 and prints no FAIL line. |
| T-090-10 | golden | R-090-6 | all four | The golden suite of PRD-011 passes on the 4.0 binary with `--engine <path>` (R-011-5). |
| T-090-11 | integration | R-090-7 | all four | Diff of `settings.json` before and after commit: only hook command strings change; a user hook group and user keys are byte-equal. Mutation: a broken filter that replaces the user group must fail. |
| T-090-12 | integration | R-090-8 | all four | After commit the `humona` shim targets the 4.0 binary and `humona-3 --version` reports 3.0.1; the 3.0.1 files are present with their SHA-256. |
| T-090-13 | migration | R-090-9 | all four | After rollback, `settings.json` SHA-256 equals the snapshot manifest value; shims point to 3.x; vault and 3.x state are unchanged. |
| T-090-14 | migration | R-090-9 | all four | Rollback after a manual edit of `settings.json` refuses with exit 1, writes `settings.json.pre-rollback`, and changes nothing; with `--force` it proceeds. |
| T-090-15 | migration | R-090-10 | all four | Fault injection at F0 to F6, one run each: before F6 the hooks, shims and 3.x state are byte-identical to the start; at each fault the 3.x golden subset (T-090-10 cases marked `core`) passes. |
| T-090-16 | migration | R-090-10 | all four | A fault injected inside F6 after the `settings.json` write triggers rollback in the same run; the final state equals the start state. |
| T-090-17 | migration | R-090-11 | all four | A process kill (SIGKILL or `TerminateProcess`) at F4 leaves `status.json` `in-progress`; the next `humona migrate` rolls back first and then reports the result. |
| T-090-18 | migration | R-090-12 | all four | Second `humona migrate` on a migrated install: output `already migrated`, exit 0, SHA-256 manifest unchanged. |
| T-090-19 | unit | R-090-13 | all four | State and vault resolution table: each combination of `HUMONA_STATE`, `HUMONA_VAULT`, platform default and legacy `brain` directory resolves to the same path as the 3.x engine (`_state_dir`, `_vault_dir`). |
| T-090-20 | integration | R-090-13 | all four | Install with a space in the binary path: the hook command is quoted, uses forward slashes, and runs the 4.0 binary (`--json` output). |
| T-090-21 | unit | R-090-14 | all four | Marker with schema 2 on a copy: exit 1, no file written under the state or vault. |
| T-090-22 | perf | R-090-15 | all four | `--dry-run` and full migration on the 507-note synthetic vault: wall time, 5 runs each, median and max (section 11). |
| T-090-23 | migration | R-090-16 | all four | Path manifest of the 3.x install before and after a committed run and after rollback: no path removed (only additions under `<state>/4.0` and `<state>/migrations`). |
| T-090-24 | security | R-090-17 | all four | Eval parity output (`--json` and human) on a fixture containing a private set: no prompt text and no note stem from the private set appears (grep for planted values). |
| T-090-25 | conformance | R-090-18 | all four | `migrate --json` output of every mode validates against the shape of section 7.1 (field names and types). |
| T-090-26 | migration | R-090-19 | all four | After commit the marker bytes are unchanged and `status.json` holds the 4.0 version and run id; no vault file mentions the run id. |

Failure and edge cases:
- T-090-27 (migration, all four): a vault with a note that has no frontmatter and one with CRLF line endings migrates with no change to any note (SHA-256 equal). Proves R-090-3.
- T-090-28 (integration, all four): `settings.json` absent (3.x hooks never written): the migration refuses with exit 1 and a message naming the missing file; no write. Proves R-090-1.
- T-090-29 (integration, all four): disk full injected at F2: the 3.x install is unchanged and the status is `failed`. Proves R-090-10.

Coverage (every MUST and SHOULD requirement has at least one row above):
- R-090-1: T-090-1, T-090-2, T-090-28
- R-090-2: T-090-3
- R-090-3: T-090-4, T-090-27
- R-090-4: T-090-5, T-090-6
- R-090-5: T-090-7
- R-090-6: T-090-8, T-090-9, T-090-10
- R-090-7: T-090-11
- R-090-8: T-090-12
- R-090-9: T-090-13, T-090-14
- R-090-10: T-090-15, T-090-16, T-090-29
- R-090-11: T-090-17
- R-090-12: T-090-18
- R-090-13: T-090-19, T-090-20
- R-090-14: T-090-21
- R-090-15: T-090-22
- R-090-16: T-090-23
- R-090-17: T-090-24
- R-090-18: T-090-25
- R-090-19: T-090-26

## 11. Performance budget
| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| `humona migrate --dry-run` on 507 notes (proposal) | < 2 s | 5 runs, median and max, synthetic vault of 507 notes, Linux x64 and M-arm64 (`tests/perf/migrate.*`) | not measured |
| Full `humona migrate` incl. verify on 507 notes (proposal) | < 120 s | 5 runs, median and max, same vault | not measured |
| Hook `hint` p95 after commit | < 30 ms | 200 warm runs (PRD-022) | 3.x: 0.20-0.27 s warm, 2026-11-27 (design section 2) |
| Snapshot size for 507 notes (proposal) | < 20 MB excluding ledgers | sum of snapshot files | not measured |

Budgets are checked on all four platforms. A missed budget is a finding in the audit, not a reason to
skip the migration.

## 12. Security and privacy
- Threat: the snapshot holds a secret (for example an API key in `config.json`). Mitigation: snapshot
  files are user-only (R-090-2); the snapshot is under the state directory, which is never synced
  (ADR 0011); `SECRET_RES` detection (engine line 150) is run on the snapshot manifest and the findings
  are printed as counts. Test: T-090-3 (mode check), T-090-24.
- Threat: a path escape writes outside the state directory or the PATH folder. Mitigation: every write
  path is resolved and must lie under `<state>` or `<share>` or the PATH folder recorded in the
  snapshot; the vault is read-only for the migration (R-090-3). Test: T-090-4, T-090-23.
- Threat: a shim replacement overwrites a file the user owns (for example a real `humona` script).
  Mitigation: the migration replaces a shim only when it is a symlink or a file carrying the humona
  marker; otherwise it refuses (exit 1). Test: T-090-2 extended by a fixture with a foreign file in the
  PATH folder (T-090-12 family).
- Threat: a half-written `settings.json` breaks every Claude Code session. Mitigation: atomic write
  (R-090-7), the snapshot of the original bytes (R-090-2), rollback (R-090-9). Test: T-090-11, T-090-15.
- Threat: a rollback silently discards edits made after the migration. Mitigation: refusal and the
  `.pre-rollback` copy (R-090-9). Test: T-090-14.
- Threat: eval parity output leaks private prompts into a file of the public repository. Mitigation:
  R-090-17 and PRD-055 R-055-7; the real-vault rehearsal writes aggregate counts only. Test: T-090-24.
- Threat: a migration run triggered by text in a note or a fetched page. Mitigation: the migration is
  never run by a hook or by MCP (section 7.2); the skill asks the user first (section 7.3).

## 13. Rollout and migration
- Default: opt-in. Users run `humona migrate --dry-run` first and `humona migrate` only after reading
  the step list. Nothing migrates on upgrade.
- Order of trial (us first): (1) synthetic vault in CI-equivalent local runs on all four platforms;
  (2) a copy of the real vault, with the real private eval set kept in the copy's `private/` folder and
  aggregate results only written to the phase audit; (3) the real vault, after Mesut signs off the
  phase P2 audit.
- Rollback path: `humona migrate --rollback` (R-090-9). If that fails, exit 3 names the snapshot and the
  manual steps (restore `settings.json` from the snapshot file, point the shim back to the 3.x engine).
- Schema: unchanged; no vault migration step runs (R-090-3).
- Packaging: 4.0-alpha is installed from a checkout of the 4.0 branch until PRD-091. The 3.x Python
  engine keeps its install path, which the migration records.

## 14. Audit checklist
- [ ] PASS  [ ] FAIL  Every requirement in section 6 has at least one passing test in section 10.
- [ ] PASS  [ ] FAIL  Every test in section 10 is named after a requirement it proves (no orphan tests).
- [ ] PASS  [ ] FAIL  Tests fail when the feature is removed (mutation check on the key paths named below).
- [ ] PASS  [ ] FAIL  No behaviour outside section 1 and section 6 was added (scope check against the diff).
- [ ] PASS  [ ] FAIL  docs/spec, CLI/JSON reference and skill text (`migrate`) match the behaviour.
- [ ] PASS  [ ] FAIL  Section 11 budgets measured on all four platforms and met.
- [ ] PASS  [ ] FAIL  Section 12 security cases all have passing tests.
- [ ] PASS  [ ] FAIL  Migration tests still green (tests/migration/) and rollback verified on all four platforms.
- [ ] PASS  [ ] FAIL  Full suite green on all four platforms; no regression against the last release.
- [ ] PASS  [ ] FAIL  CHANGELOG entry written; ADR 0028 and 0029 exist for every decision in section 9.
- [ ] PASS  [ ] FAIL  Real-vault rehearsal (section 13 step 2) recorded in the phase audit with aggregate counts only, and eval parity equal to 3.x.
- [ ] PASS  [ ] FAIL  Vault byte check (R-090-3) passed on the real-vault rehearsal copy.
- Key mutation paths for this PRD: the commit ordering in `migrate` (moving the hook swap before
  verify must fail T-090-15); the snapshot hash check (must fail T-090-3); the vault write guard (any
  write under `memory/` must fail T-090-4); the byte-identical rollback (must fail T-090-13); the
  foreign-file refusal for shims (must fail the shim test in section 12).

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| The 4.0 core does not reproduce 3.x eval results exactly, and the gate blocks the migration | med | high | The gate is the point: a mismatch stops the run before commit; differences are fixed in PRD-021 or recorded as known deviations with a reason. |
| Windows file locks prevent the shim swap or the binary replacement | med | med | `os.replace` with retry and a clear failure before commit; Windows tests on W-x64 in every step. |
| The real vault is large and the verification copy doubles disk use | low | med | Disk preflight in F0 (R-090-1); the copy is removed after verify only when the user asks (R-090-16 forbids deletion by the migration). |
| The PRD is larger than its phase allows (snapshot, import, index, verify, commit, rollback, fault tests) | high | med | The fault-point tests are the contract; the import and index steps may ship behind the same command in P2 with the eval gate as the blocker. |
| Users mix two engines (the Python path still on PATH elsewhere) | med | med | `doctor` checks the PATH and the hook command form (PRD-021); the migration names the other path it found. |

## 16. Open questions
- Q1: Where does the 4.0 binary live (`<share>/4.0/bin`) and who chooses `<share>`? Options: (a) a
  folder under the state directory; (b) a platform application folder; (c) the PRD-091 installer
  decides. Decided by: Mesut. **Decided 2026-11-30 (Mesut): (c) the PRD-091 installer decides; the default is the platform application folder.**
- Q2: How long is `humona-3` kept? Options: (a) all of 4.x (one major, as ADR 0029 states); (b) until
  4.1; (c) until the user removes it. VERSIONING.md requires at least two minor releases of warnings
  before removal. Decided by: Mesut. **Decided 2026-11-30 (Mesut): (c) kept until the user removes it (ADR 0029 updated).**
- Q3: Snapshot retention. Options: (a) keep forever until the user removes them; (b) keep 30 days and
  print the list; (c) a `--prune-snapshots` flag. Decided by: Mesut. **Decided 2026-11-30 (Mesut): (a) kept until the user removes them, plus (c) `humona migrate --prune-snapshots`.**
- Q4: Does `humona migrate` replace `setup/install.py` for users who installed from packages (pip,
  npm, Homebrew)? Options: (a) yes, the package post-install calls `humona migrate --dry-run`; (b) no,
  the user always runs the command by hand. Decided by: Mesut, with PRD-091. **Decided 2026-11-30 (Mesut): (b) the user runs `humona migrate` by hand; packages print a one-line hint after install.**
- Q5: The first dry run on a copy of the real vault has not been done, so the timing and the count of
  ledgers and recall rows are unknown. The measurement is the dry-run output of step 1 in section 13;
  its aggregate numbers go into the phase audit. Decided by: Mesut (who runs the rehearsal).

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.0 | Approved by Mesut. Questions in section 16 that wait for a measurement, spike or phase start stay open and are decided when that point comes | Mesut (approval) |
| 2026-11-30 | 0.3 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.2 | Opus review: proposed ADR numbers renumbered to the global registry (docs/adr/README.md) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft by Claude (Haiku), review pending | Claude (Haiku) |
