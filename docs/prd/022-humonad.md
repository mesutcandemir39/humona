---
id: "022"
title: "humonad"
status: approved
version: "4.0-alpha"
phase: "P2"
owner: Mesut
created: 2026-11-27
updated: 2026-12-01
depends_on: ["000", "010", "020", "021", "055"]
adrs: ["0020", "0021", "0022"]
---

# PRD-022: humonad

## 1. Summary
humonad is the single long-running brain process of humona 4.0. It owns the warm index, the optional
embedding model, the file watcher, the single writer lock on the vault, the scheduler for dream,
sync, backup and eval jobs, and the local API that the CLI, the hooks, the MCP server (PRD-023) and
the control panel (PRD-080) use. It starts at login on each OS through a user-scoped mechanism and
on demand from a non-hook command, and every client falls back to direct mode when it is not running.
The measurable result: the hook path meets the 30 ms p95 budget with the daemon present and with it
absent, and no vault file is ever written by two processes at once.

## 2. Problem
Observed in the 3.0.1 engine, measured 2026-11-27 (design section 2):

- Every hook call re-reads the vault. `humona hint` takes 0.20 to 0.27 s warm and 0.56 s cold on the
  maintainer's vault of 507 markdown files (312 searchable). The cost is the per-call scan, not the
  interpreter start (Python start is 0.05 s). A persistent index removes the scan.
- The 3.x semantic layer is a separate worker, `engine/embed.py`, that listens on a TCP port on
  127.0.0.1 and writes the port to a file in the state directory (`embed.py` header). It has no
  peer check, no protocol version and no shutdown path other than an idle timeout. Any local process
  can send it text.
- 3.x has no writer lock. Two sessions that run `humona remember` or `humona working` at the same
  time can each read and rewrite the same note. The write path uses temp files, but nothing prevents
  two read-modify-write cycles from interleaving.
- 3.x has no scheduler. Dream, sync and backup exist only as commands that the user or a cron entry
  must run. The design (section 8, plan item 8) needs an idle-aware runner.
- 3.x has no health surface. `humona doctor` (27 checks) runs the checks on demand and cannot tell
  whether a background job is running or stuck.

Evidence source: `engine/humona.py` and `engine/embed.py` at 3.0.1 (145ed36), and the design
document section 2 (baseline measured 2026-11-27). The daemon-specific numbers in section 11 are
proposals; no 4.0 daemon exists yet.

## 3. Goals
- G1: One brain process per user and per state directory, reachable from every client through one
  versioned local API.
- G2: Hooks keep the p95 budget of 30 ms with the daemon running and with it stopped (design
  section 5).
- G3: A vault is written by one process at a time, and a crash never leaves a note half written.
- G4: Scheduled work (dream, sync, backup, eval) runs only when the user is idle and can be
  interrupted and resumed.
- G5: The daemon is observable (health, status, logs) without telemetry.

## 4. Non-goals
- The Rust core crate, the index format and the vault I/O. Owned by PRD-020 (Rust core).
- The CLI command set and its JSON reference. Owned by PRD-021. This PRD adds the `daemon` command
  group only.
- The MCP server and its tools, resources and prompts. Owned by PRD-023. The MCP server is hosted by
  humonad, but its surface is not defined here.
- The dream, sync, backup and eval jobs' behaviour. Owned by PRD-052, PRD-040 and PRD-055. This PRD
  owns when and how they are scheduled, journaled and interrupted.
- The per-client permission engine and the audit log viewer. Owned by PRD-071 (P3). See Q2 for the
  P2 minimum.
- The control panel. Owned by PRD-080 (P6). It is a client of this API and gets no extra methods.
- Code signing and installers. Owned by PRD-091. Unsigned builds (ADR 0009).
- Remote access. The API is local only. Remote machines are PRD-042, through SSH.

## 5. Users and real scenarios
Users: a Claude Code user (hooks run on every prompt); a user of another harness that calls the CLI
or MCP; the maintainer, who runs dream and backup on a laptop; a script that parses `--json`.

- S1: Given the daemon is not running and the user types a prompt in Claude Code, when the
  `UserPromptSubmit` hook runs `humona hint`, then the hook answers from direct mode within 30 ms and
  the daemon is not started by the hook.
- S2: Given the user has enabled autostart, when the user logs in, then humonad starts, opens the
  index and answers `humona daemon status --json` with `"state": "running"` within 2 s on a vault of
  500 notes.
- S3: Given humonad is running and the laptop lid closes during a dream job, when the machine
  sleeps and wakes, then the job is marked `interrupted` in the journal, and it resumes from its last
  checkpoint in the next idle window without writing a second copy of its output.
- S4: Given a second terminal runs `humona remember` while a sync job holds the writer lock for more
  than 2 s, when the command times out waiting, then it exits with code 3 and writes nothing.

## 6. Requirements
- R-022-1 (MUST): At most one humonad serves a given state directory. A second `humonad start` for
  the same state directory exits 0 with the message "already running" and the pid, and does not
  open the index, take the lock or change the socket.
- R-022-2 (MUST): Autostart at login uses the user-scoped mechanism of each OS: a launchd LaunchAgent
  (macOS), a systemd user unit (Linux), a Task Scheduler task "At log on" run as the current user
  (Windows). No step needs root or administrator rights. `humona daemon autostart on|off` creates or
  removes exactly these files and nothing else.
- R-022-3 (MUST): A non-hook `humona` command that needs the daemon may start it detached when it is
  not running, unless `--no-daemon` is given or the config key `daemon.autostart_on_demand` is false.
  A hook never starts humonad.
- R-022-4 (MUST): The local API listens on a Unix domain socket `humonad.sock` inside a directory
  with mode 0700, and the socket has mode 0600 (macOS, Linux). On Windows it listens on a named pipe
  whose DACL grants access to the current user only and rejects remote clients. The API has no TCP
  listener.
- R-022-5 (MUST): The server rejects a connection whose peer user differs from the daemon's user
  (SO_PEERCRED on Linux, LOCAL_PEERCRED on macOS, the client token SID on Windows). A rejected peer
  is logged with its time and reason only, and no request bytes are read past the handshake.
- R-022-6 (MUST): The protocol is JSON-RPC 2.0 with one UTF-8 JSON message per line. A frame over
  1 MiB gets error -32600 and the connection is closed. Invalid JSON gets error -32700. Partial lines
  are buffered until the newline arrives.
- R-022-7 (MUST): The first message on a connection is `hello`, which carries the client's `api`
  major version. The server answers with its own `api` and `engine` version. An unsupported major
  version gets error -32010 and the connection is closed. Any other method before `hello` gets
  -32600.
- R-022-8 (MUST): Each request is checked against an allowlist for its caller class (`cli`, `hook`,
  `mcp`, `app`). A method not allowed for the class gets -32011. `soul.accept` is allowed for `cli`
  and `app` only, so the MCP class can never accept an approval. The allowlist and the method list
  come from the same table as `docs/spec/humonad-rpc.json` (R-022-25).
- R-022-9 (MUST): Vault writes happen either through the daemon, while it runs, or in direct mode
  while holding an OS advisory lock on `<state>/vault.lock`. Direct mode waits at most 2 s for the
  lock. If the lock is still held, the command exits 3 and writes nothing. The lock file lives in
  the state directory, which is never synced.
- R-022-10 (MUST): Every note write is atomic (R-010-10). Before the rename the writer compares the
  file's mtime and size with the values it read. On mismatch it writes `<name>.conflict-<UTC
  timestamp>.md` next to the note, leaves the note unchanged and reports the conflict. A write that
  fails before the rename leaves the previous note intact.
- R-022-11 (MUST): The file watcher indexes a create, modify, rename or delete under the vault within
  2 s (section 11, p95). It ignores atomic-write temporary files, `*.conflict-*` files it wrote
  itself, and everything in the state directory. On a watcher overflow or error the daemon runs an
  incremental rescan and logs a warning. It never stops watching without a logged reason.
- R-022-12 (MUST): On start the daemon opens the index and the state database and serves requests
  from them. When the index generation matches the state database, a normal start reads no note
  file. Cold start meets section 11.
- R-022-13 (SHOULD): The optional embedding model loads on the first semantic request, is unloaded
  after `semantic.idle_unload_secs` without a semantic request, and is never downloaded at start. A
  missing model is not an error: the daemon starts, and `daemon.health` reports `"semantic":
  "unavailable"`.
- R-022-14 (MUST): The scheduler runs the jobs `dream`, `sync`, `backup` and `eval`, each with a
  schedule, a timeout and a state row. A job starts only when the daemon has been idle for
  `daemon.idle_secs` (default 600 s), no two writing jobs run at the same time, and a job that is due
  while another job runs is queued once, not duplicated.
- R-022-15 (MUST): Each job run is written to the job journal with its start time, end time, status
  (`ok`, `failed`, `interrupted`, `timeout`) and last checkpoint. An interrupted job resumes from its
  checkpoint in the next idle window. A job never runs twice at the same time for the same vault.
- R-022-16 (MUST): `daemon.health` and `humona daemon status --json` return the same object (section
  7.1). The object is answered while a job runs.
- R-022-17 (MUST): On SIGTERM, SIGINT, or a Windows console-close or logoff event, the daemon stops
  accepting connections, finishes in-flight requests within 5 s, checkpoints running jobs, commits
  the index, fsyncs the state database, removes the socket, releases the lock, writes
  `<state>/daemon.clean` and exits 0. A second signal exits 1 without cleanup.
- R-022-18 (MUST): When `<state>/daemon.clean` is absent at start, the daemon verifies the index
  generation against the state database and rebuilds the index from the files if they differ. It
  removes a stale socket only after it holds the lock, marks jobs that were running as `interrupted`,
  and writes no vault file during recovery.
- R-022-19 (MUST): Logs use `tracing` into daily files in `<state>/logs/`, keep 14 files and at most
  100 MB, whichever limit is reached first. At the default level the logs contain no note body, no
  prompt text, no secret value and no absolute vault path (paths are relative to the vault).
- R-022-20 (MUST): An idle daemon opens no outbound network connection. A connection is opened only
  to a provider that the user configured (sync remote, language model endpoint, or model download
  after consent). There is no telemetry switch because there is no telemetry.
- R-022-21 (MUST): The `hint` path first tries the daemon with a connect timeout of 3 ms and a reply
  timeout of 10 ms. On any failure it runs direct mode. Stdout of the two paths is byte-identical for
  the same vault and the same input (golden test).
- R-022-22 (MUST): Every read command produces the same JSON through the daemon and through direct
  mode. The golden cases of PRD-011 are run through both paths.
- R-022-23 (MUST): When the vault stamps a schema newer than the daemon's `SCHEMA`, the daemon serves
  reads, refuses every write (PRD-010 R-010-6), leaves the vault bytes unchanged, and reports
  `"read_only_schema": true` in health.
- R-022-24 (MUST): `humona daemon start|stop|status|logs|autostart` behave as section 7.1. `stop`
  when nothing runs exits 0 and says so. `stop` waits up to 10 s for the exit and then exits 1 and
  prints the pid.
- R-022-25 (MUST): `docs/spec/humonad-rpc.json` (OpenRPC 1.3 document) lists every method, its
  caller classes, its params, its result, and every error code of section 7.1. A test fails when the
  document and the code differ in either direction.
- R-022-26 (SHOULD): The daemon writes `<state>/daemon.json` every 10 s, with the keys of the health
  object, so a status line (PRD-024) can read the state without connecting.
- R-022-27 (MUST): Every method that takes a note path accepts only a vault-relative path that
  resolves inside the vault. An absolute path, a path with `..` that leaves the vault, or a symlink
  whose target lies outside the vault gets error -32003, and no file outside the vault is opened.
- R-022-28 (MAY): When the machine runs on battery, scheduled jobs wait for AC power, unless the job
  is marked `urgent` in its config.
- R-022-29 (SHOULD): The idle daemon stays inside the footprint budget of section 11 (resident
  memory and CPU averaged over 10 minutes).

## 7. Surfaces
### 7.1 CLI command and JSON output
```text
humona daemon start [--foreground]          # 0 started or already running; 1 failed
humona daemon stop                          # 0 stopped or not running; 1 still running after 10 s
humona daemon status [--json]               # 0 running; 0 with state "stopped" when not running; 1 unreadable state
humona daemon logs [-n N] [--follow]        # 0; 1 no log directory
humona daemon autostart on|off [--json]     # 0 changed or already in that state; 1 OS mechanism failed
humona <read or write command> --no-daemon  # forces direct mode for that call
```
Exit code 2 is usage error (docs/spec/README.md). Exit code 3 is "vault busy" (R-022-9); PRD-021
owns the global exit-code table and adds 3 there (Q4).

`humona daemon status --json` (also the result of `daemon.health`):
```json
{ "schema": 1, "state": "running", "pid": 4312, "started_at": "2026-11-27T08:02:11Z",
  "engine": "4.0.0-alpha.1", "api": 1, "uptime_s": 3720,
  "vault": { "id": "9f2c1a7e", "index_generation": 1842, "notes": 507, "read_only_schema": false },
  "semantic": "unavailable",
  "writer": "daemon",
  "jobs": [ { "name": "backup", "last_status": "ok", "last_run": "2026-11-27T03:00:04Z", "next_due": "2026-11-28T03:00:00Z" } ],
  "errors_last_hour": 0 }
```
`state` is one of `running`, `stopped`, `starting`, `stopping`, `recovering`. `vault.id` is a short
hash of the vault path, so the path itself is not printed (R-022-19). Adding keys is MINOR; changing
a key or a type is MAJOR.

### 7.2 MCP tool
Not applicable. The daemon lifecycle is not a memory operation, and every tool definition costs
tokens in every MCP request (ADR 0005, PRD-023 R-023-7). Clients that need health use the CLI
(`humona daemon status --json`) or the status file (R-022-26).

### 7.3 Skill and slash command
- skill: `humona-brain` (PRD-024); at session start it runs `humona daemon status --json`. When the
  state is `stopped`, it reports this and offers `humona daemon start`. It starts the daemon only
  when the user says yes.
- slash command: none added. Reason: the daemon has no memory operation to expose as a command.

## 8. Data and spec changes
- Vault schema: none. `SCHEMA` and `memory/.humona-schema.json` are unchanged (PRD-010).
- State directory (never synced, never inside the vault): `daemon.json` (R-022-26), `daemon.clean`
  (R-022-17), `vault.lock` (R-022-9), `run/humonad.sock` on macOS and Linux (the Windows pipe name has
  no file), `logs/` (R-022-19), `state.db` (SQLite).
- `state.db` tables added by this PRD: `jobs` (name, schedule, timeout, next_due, last_status,
  last_run), `job_runs` (id, job, started_at, ended_at, status, checkpoint), `daemon_events` (time,
  level, code, message without payload). The state database has its own version number, separate
  from the vault schema. A missing or older state database is rebuilt from the files and the state
  directory; no vault data is stored only in it.
- Index: the tantivy index and the vector index are rebuildable (design principle 2), and their
  generation is recorded in `state.db` (R-022-18).
- Memory Spec v1: none. Atomic write and conflict rules implement PRD-010 R-010-10; conflict files
  are named by this PRD, and the spec lists the name pattern in its section 9 when PRD-010 is
  revised.
- Migration: none for vault data. The 3.x state directory is read as is; the new `state.db` is
  created on the first 4.0 start.

## 9. Design notes
### 9.1 Process model
```text
  hook ──(3 ms connect, 10 ms reply)──┐
  CLI  ──(local API, JSON-RPC 2.0)────┼──► humonad ──► index (tantivy, mmap)
  MCP  ──(stdio bridge / loopback)────┤        │──► state.db (SQLite)
  app  ──(local API, PRD-080)─────────┘        │──► watcher (notify) ──► reindex
                                               │──► scheduler ──► jobs (dream, sync, backup, eval)
                                               └──► writer lock (vault.lock) ──► vault files
  fallback: hook or CLI runs the same core in-process (direct mode), same lock, same outputs
```

### 9.2 Lifecycle and OS integration
| OS | Autostart mechanism | Why |
|---|---|---|
| macOS (x64, arm64) | LaunchAgent `dev.humona.humonad` in `~/Library/LaunchAgents`, `RunAtLoad`, `KeepAlive` with `SuccessfulExit` false | launchd restarts a crash, and a clean stop (exit 0) is not restarted. No admin rights. |
| Linux x64 | systemd user unit `humonad.service`, `Restart=on-failure`, `WantedBy=default.target` | The user manager starts at login. A clean stop (exit 0) does not restart. No root. Systems without systemd use on-demand start only. |
| Windows x64 | Task Scheduler task "humonad", trigger "At log on" of the current user, restart on failure 3 times at 1 min | A Windows service runs under a service account, not the user, so the per-user pipe, keychain and profile paths would need extra work. A task runs as the user, needs no elevation (no UAC prompt for an unsigned build, ADR 0009), and its restart setting covers crashes. |

Rejected: a Windows service (needs elevation and a service account, see above); a menu-bar or tray
app as the supervisor (ties the brain to the optional app, against ADR 0008); a daemon that the hook
starts (adds a fork to the 30 ms path). Default for the 4.0-alpha install: autostart is off and the
daemon starts on demand (Q1).

### 9.3 Transport and protocol
- Socket path: `<runtime>/humonad.sock`. Linux uses `$XDG_RUNTIME_DIR/humona/` when set, otherwise
  `<state>/run/`. macOS uses `<state>/run/`. A path longer than 100 bytes (the macOS `sun_path`
  limit) makes the daemon refuse to start with exit 1 and a message; it does not truncate.
- Framing: newline-delimited JSON-RPC 2.0. Request ids are integers or strings, never null.
- Versioning: the `api` integer is the major version of this API. A minor change adds methods or
  optional keys and needs no new major. Clients ask for the major they speak in `hello`.
- Error codes (documented in `docs/spec/humonad-rpc.json`):

| Code | Meaning |
|---|---|
| -32700 | parse error (invalid JSON) |
| -32600 | invalid request (no hello, frame over 1 MiB) |
| -32601 | method not found |
| -32602 | invalid params |
| -32010 | unsupported api major version |
| -32011 | method not permitted for this caller class |
| -32003 | path refused (outside the vault, R-022-27) |
| -32020 | vault busy (writer lock held) |
| -32021 | vault read-only (schema newer, R-022-23) |
| -32030 | write conflict (conflict file written, R-022-10) |

- Caller classes and their methods are kept in one table in the daemon source; the OpenRPC document
  is generated from the same table, and a test compares the two (R-022-25).

### 9.4 Single writer and atomic writes (ADR 0022)
Two writers are excluded by an OS advisory lock, not a PID file: a crashed process releases an
advisory lock automatically, so a stale lock cannot block the vault. The daemon holds the lock while
it runs. Direct mode takes it per write and releases it after the rename. Each write is a read-
modify-write under the lock, followed by the mtime and size check of R-022-10. The conflict file is
the answer to the case where another editor (Obsidian, VS Code) changed the same note in between.

### 9.5 Index warmth and watcher
The index is opened at start and memory-mapped. The watcher debounces events for 300 ms and then
re-reads only the changed files, inside the lock. Overflow of the OS event queue triggers an
incremental rescan by mtime, which is cheaper than a full rebuild. A full rebuild is run only when
the index generation differs (R-022-18).

### 9.6 Scheduler and idle detection (ADR 0020 covers lifecycle; jobs are owned by their PRDs)
- Idle means: no API request for `daemon.idle_secs` and no `hook` request in the last 300 s.
- Default schedule (proposal): `backup` daily at 03:00 local when idle (ADR 0011: backup is the
  default sync); `sync` every 15 min when idle and a remote is configured (PRD-040); `dream` nightly
  when idle (PRD-052); `eval` off by default and run only on request (PRD-055).
- A job is a function with a checkpoint. It must write its checkpoint at least every 30 s of work or
  every 50 items, whichever comes first, so an interrupted run loses little.
- The journal rule (R-022-15) makes a job resumable, not idempotent by magic: each job's own PRD
  states which of its outputs are safe to repeat.

### 9.7 Hook fallback
The hook sends `context.select`-equivalent `hint` to the daemon with a 3 ms connect timeout and a
10 ms reply timeout. On a timeout it runs direct mode, which does the same selection from the files
(read-only, under no lock, because `hint` writes nothing). The fallback costs at most the 10 ms
already spent. The two paths share one selection function in `humona-core`, so they cannot drift
(PRD-055 R-055-13 requires the same).

### 9.8 Alternatives rejected
- A TCP port for the API (3.x embed worker style): any local process can connect, and a port is
  visible to other users. Rejected for the socket and pipe with peer checks (R-022-4, R-022-5).
- A PID file as the lock: stale after a crash, needs a liveness check that races. Rejected for the
  advisory lock (ADR 0022).
- gRPC or HTTP for the local API: heavier for the hook budget, and a second listener to secure.
  JSON-RPC 2.0 over a socket is what MCP already speaks, so the MCP stdio bridge reuses the same
  framing (PRD-023).
- A separate health HTTP port: adds a listener. Health is served by the same API and the status file.

Decisions: ADR 0020 (lifecycle and OS supervision), ADR 0021 (local API transport and protocol),
ADR 0022 (single writer and atomic writes). All are proposed, none written yet.

### 9.9 Code locations
Not applicable until P1: the code is in `core/` (ADR 0007). Expected crates: `humona-core` (shared
selection, vault I/O, lock), `humonad` (binary, API, scheduler, watcher), `humona` (CLI). The 3.x
locations for comparison: `engine/humona.py` (`cmd_hint`, `cmd_remember`), `engine/embed.py` (the
TCP embedding worker that this PRD replaces).

## 10. Tests
| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-022-1 | integration | R-022-1 | all four | second `humonad start` exits 0 with "already running"; the index, lock and socket files are byte- and inode-identical before and after |
| T-022-2 | integration | R-022-2 | all four | `autostart on` writes the LaunchAgent (macOS), the unit (Linux) or the task (Windows) into a temporary home; `off` removes exactly those; no process runs elevated |
| T-022-3 | integration | R-022-3 | all four | a `hint` with no daemon does not start humonad (process table check); `remember` starts it; `--no-daemon` and `autostart_on_demand=false` each prevent the start |
| T-022-4 | security | R-022-4 | all four | socket is mode 0600 in a 0700 directory (macOS, Linux); the pipe DACL has one ACE for the current user and rejects remote clients (Windows); no TCP listener is open (socket table check) |
| T-022-5 | security | R-022-5 | all four | a client under a second account (macOS, Linux) or with another SID (Windows) is refused; the rejection is logged without request payload |
| T-022-6 | unit | R-022-6 | all four | invalid JSON gives -32700; a 1 MiB + 1 byte frame gives -32600 and closes; a message split across three writes is reassembled |
| T-022-7 | conformance | R-022-7 | all four | `hello` with api 1 succeeds; api 2 gives -32010 and close; a `daemon.health` before `hello` gives -32600 |
| T-022-8 | security | R-022-8 | all four | an `mcp`-class call to `soul.accept` gives -32011 and changes no file; a `cli`-class call succeeds on a proposal fixture |
| T-022-9 | integration | R-022-9 | all four | a direct-mode `remember` while the daemon holds the lock exits 3 after about 2 s; the vault bytes are unchanged |
| T-022-10 | unit | R-022-10 | all four | a changed mtime or size gives a `.conflict-` file and leaves the note unchanged; a fault injected before the rename leaves the previous note intact |
| T-022-11 | integration | R-022-11 | all four | create, modify, rename and delete are each visible in the index within 2 s; a forced watcher overflow triggers a rescan and a logged warning; temp and conflict files are not indexed |
| T-022-12 | integration | R-022-12 | all four | restart with a matching generation reads zero note files (read counter in the test harness); index and state database open before the first request |
| T-022-13 | integration | R-022-13 | all four | without a model the daemon is ready and reports `"semantic": "unavailable"`; with a model, it loads on the first semantic request and unloads after the configured idle time (test value 2 s) |
| T-022-14 | integration | R-022-14 | all four | a due job does not start while requests arrive every 100 ms; two due writing jobs never overlap; a job due during another job is queued once |
| T-022-15 | unit | R-022-15 | all four | a job killed mid-run is journaled `interrupted`; the next run resumes from the checkpoint and produces the same output as an uninterrupted run |
| T-022-16 | conformance | R-022-16 | all four | `daemon.health` and `daemon status --json` return equal objects key for key while a job runs |
| T-022-17 | integration | R-022-17 | all four | SIGTERM (Windows: close event) finishes in-flight requests, writes `daemon.clean`, removes the socket, releases the lock and exits 0; a second signal exits 1 |
| T-022-18 | integration | R-022-18 | all four | after SIGKILL, a generation mismatch triggers a rebuild before serving; the vault file hashes are unchanged; the stale socket is removed only after the lock is taken |
| T-022-19 | security | R-022-19 | all four | a fixture note body and a secret-shaped fixture value (synthetic) appear in no log line; 15 daily files produce 14 retained files; logged paths are vault-relative |
| T-022-20 | security | R-022-20 | all four | with outbound connections denied, an idle daemon for 60 s (CI) opens none; with a configured endpoint, only that endpoint is contacted |
| T-022-21 | golden | R-022-21 | all four | `hint` stdout is byte-identical with the daemon running and stopped, for the golden hint cases; a daemon that accepts but never replies falls back within the 10 ms reply timeout |
| T-022-22 | conformance | R-022-22 | all four | each read command golden case of PRD-011 gives identical JSON through the daemon and through `--no-daemon` |
| T-022-23 | integration | R-022-23 | all four | a vault stamped with schema 2 under a schema-1 daemon serves reads, refuses writes with -32021, leaves all files byte-identical, and reports `read_only_schema` |
| T-022-24 | integration | R-022-24 | all four | every command of section 7.1 gives the stated exit code in each state (running, stopped, already running, stuck); `stop` when stopped says so |
| T-022-25 | conformance | R-022-25 | all four | the generated OpenRPC document matches the method and error table in code; a method added only in code, or only in the document, fails the test |
| T-022-26 | integration | R-022-26 | all four | `daemon.json` is rewritten within 10 s and its keys equal the health object's keys |
| T-022-27 | security | R-022-27 | all four | `../x`, an absolute path, and a symlink to a file outside the vault each give -32003; a file-open audit shows no open outside the vault |
| T-022-28 | integration | R-022-28 | M-arm64, W-x64, L-x64 | with a mocked battery source, a scheduled job waits; an `urgent` job runs; M-x64 has no battery mock and is marked "not applicable: desktop" in the matrix |
| T-022-29 | perf | R-022-12, R-022-29 | all four | cold start to first answered request on a 500-note vault, p95 over 20 runs (section 11) |
| T-022-30 | perf | R-022-21 | all four | `hint` p95 with the daemon (200 warm runs) and with direct mode (200 warm runs) on a 500-note vault (section 11) |
| T-022-31 | perf | R-022-16 | all four | `daemon.health` p95 over 200 calls while a job runs (section 11) |
| T-022-32 | perf | R-022-11 | all four | change-to-searchable latency p95 over 100 file changes (section 11) |
| T-022-33 | perf | R-022-17 | all four | shutdown with 10 in-flight requests and one running job: p95 over 20 runs (section 11) |
| T-022-34 | perf | R-022-29 | all four | resident memory and CPU of the idle daemon over 10 minutes (CI: 2 minutes, scaled) (section 11) |
| T-022-35 | unit | R-022-7 | all four | `hello` sent twice on one connection gets -32600 on the second call. |
| T-022-36 | integration | R-022-17 | all four | a stop request arrives during startup recovery; the daemon finishes recovery, then stops and does not serve. |
| T-022-37 | unit | R-022-9 | all four | lock held by a process that is hung but alive: direct mode exits 3, daemon not killed. |
| T-022-38 | integration | R-022-3 | all four | socket path longer than 100 bytes: start exits 1 with the message and creates no socket. |
| T-022-39 | integration | R-022-25 | all four | an OpenRPC document edited by hand to remove a method fails T-022-25. |

Failure and edge cases are included in the table above; each row names the requirement it proves.


Coverage of requirements: R-022-1 T-022-1; R-022-2 T-022-2; R-022-3 T-022-3, T-022-38; R-022-4
T-022-4; R-022-5 T-022-5; R-022-6 T-022-6; R-022-7 T-022-7, T-022-35; R-022-8 T-022-8; R-022-9
T-022-9, T-022-37; R-022-10 T-022-10; R-022-11 T-022-11, T-022-32; R-022-12 T-022-12, T-022-29;
R-022-13 T-022-13; R-022-14 T-022-14; R-022-15 T-022-15; R-022-16 T-022-16, T-022-31; R-022-17
T-022-17, T-022-33, T-022-36; R-022-18 T-022-18; R-022-19 T-022-19; R-022-20 T-022-20; R-022-21
T-022-21, T-022-30; R-022-22 T-022-22; R-022-23 T-022-23; R-022-24 T-022-24; R-022-25 T-022-25,
T-022-39; R-022-26 T-022-26; R-022-27 T-022-27; R-022-28 T-022-28; R-022-29 T-022-29, T-022-34.

## 11. Performance budget
Proposals. None of these numbers is measured yet; each becomes a budget when the P1 baseline on the
four platforms confirms it (Q5). Method for all rows: warm unless stated, the vault is a synthetic
vault of 500 notes (and 5,000 for the cold start row), the test runs on each platform's CI runner.

| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| `hint` p95 with daemon running | < 10 ms | 200 warm runs, p95 (T-022-30) | not measured (no 4.0 code) |
| `hint` p95 in direct mode | < 30 ms (the hook budget, design section 5) | 200 warm runs, p95 (T-022-30) | 3.0.1 Python: 200-270 ms warm (design section 2); not a 4.0 measurement |
| hook total with daemon stopped (fallback path, daemon present but silent) | < 30 ms p95 | 200 runs, daemon accepting but not replying (T-022-21, T-022-30) | not measured |
| cold start to first answered request, 500 notes | < 2 s p95 | 20 runs (T-022-29) | not measured |
| cold start, 5,000 notes | < 10 s p95 | 10 runs (T-022-29) | not measured |
| change to searchable, p95 | < 2 s | 100 file changes (T-022-32) | not measured |
| `daemon.health` p95 during a job | < 50 ms | 200 calls (T-022-31) | not measured |
| graceful shutdown p95 | < 5 s | 20 runs with 10 in-flight requests (T-022-33) | not measured |
| idle resident memory, no semantic model | < 80 MB | 10 min, sampled every 10 s (T-022-34) | not measured |
| idle resident memory, semantic model loaded | < 400 MB | 10 min with one semantic request per minute (T-022-34) | not measured; depends on the model chosen in PRD-020 |
| idle CPU, average | < 0.5 % of one core | 10 min (T-022-34) | not measured |

## 12. Security and privacy
- Threat: another local user or process connects to the API and reads or writes the vault. Mitigation:
  socket and pipe permissions, peer identity check, caller allowlist. Test: T-022-4, T-022-5, T-022-8.
- Threat: a TCP listener exposes the API to the network or to other local users. Mitigation: no TCP
  listener for the API; the MCP HTTP listener is loopback-only and token-protected (PRD-023). Test:
  T-022-4.
- Threat: an interrupted or concurrent writer corrupts a note, or two writers merge into one note.
  Mitigation: advisory lock, atomic rename, mtime and size check, conflict file. Test: T-022-9, T-022-10,
  T-022-18.
- Threat: secret or prompt text appears in logs, in the status file or in journal rows. Mitigation: log
  level policy, no payload in `daemon_events`, status file keys only. Test: T-022-19.
- Threat: a path in an API call reads files outside the vault. Mitigation: vault-relative paths, symlink
  check, no open outside the vault. Test: T-022-27.
- Threat: an idle daemon sends data out (telemetry or a sync to an unknown host). Mitigation: no
  telemetry code, outbound only to configured providers, egress test. Test: T-022-20.
- Threat: a crashed daemon leaves a socket or lock that blocks the next start, or a half-written index is
  served. Mitigation: advisory lock, generation check, rebuild. Test: T-022-18.
- Threat: a malicious or malformed frame exhausts memory. Mitigation: 1 MiB frame cap, connection close.
  Test: T-022-6.
- Stored, where, for how long: state directory on the machine only (never synced); logs for 14 days or
  100 MB; the `state.db` job journal keeps 30 days of job runs. No credential is stored by this PRD; keys
  for providers are in the OS keychain (design section 7, PRD-041).

## 13. Rollout and migration
- Default for 4.0-alpha: the daemon starts on demand only; autostart is off until the user runs
  `humona daemon autostart on` (Q1). Hooks work with the daemon absent, so the default install is
  complete without it.
- Existing 3.x vaults: no change. The first 4.0 start creates `state.db` and reads the 3.x state
  directory as is. The `embed.py` TCP worker is removed when `semantic` moves into the daemon (PRD-020).
- Rollback: `humona daemon stop`, then `humona daemon autostart off` (removes the LaunchAgent, unit or
  task). Removing the state directory's `state.db` and `run/` leaves the vault unchanged. Hook
  registrations in `settings.json` are changed only by PRD-090, which restores them byte-identical on
  rollback.
- Migration tests: tests/migration runs the 3.x vault copy through a 4.0-alpha daemon start, a
  read-only check and a stop, and compares the vault with the copy (PRD-090).

## 14. Audit checklist
- [ ] PASS  [ ] FAIL  Every requirement in section 6 has at least one passing test in section 10.
- [ ] PASS  [ ] FAIL  Every test in section 10 is named after a requirement it proves (no orphan tests).
- [ ] PASS  [ ] FAIL  Tests fail when the feature is removed (mutation check on the key paths named below).
- [ ] PASS  [ ] FAIL  No behaviour outside section 1 and section 6 was added (scope check against the diff).
- [ ] PASS  [ ] FAIL  docs/spec/humonad-rpc.json, the CLI/JSON reference and the skill text match the behaviour.
- [ ] PASS  [ ] FAIL  Section 11 budgets measured on all four platforms and met (or the budget changed by a recorded decision).
- [ ] PASS  [ ] FAIL  Section 12 security cases all have passing tests.
- [ ] PASS  [ ] FAIL  Migration tests still green (tests/migration/) and rollback verified.
- [ ] PASS  [ ] FAIL  Full suite green on all four platforms; no regression against the last release.
- [ ] PASS  [ ] FAIL  CHANGELOG entry written; ADRs 0020, 0021 and 0022 exist with status accepted for every decision in section 9.
- Key mutation paths for this PRD: single-writer lock acquisition (R-022-9); peer identity check (R-022-5);
  caller allowlist for `soul.accept` (R-022-8); hook fallback timeouts (R-022-21); socket removal and lock
  release on shutdown (R-022-17); generation check on start (R-022-18); no outbound connection at idle
  (R-022-20).

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| The daemon is a second engine that drifts from direct mode | med | high | one selection function in `humona-core`; parity tests T-022-21 and T-022-22 |
| Windows named-pipe ACL is wrong and another user can connect | low | high | explicit DACL test on a Windows runner (T-022-4); remote clients rejected |
| launchd, systemd or Task Scheduler behaviour differs from the documented restart rules | med | med | T-022-2 and T-022-17 run on each platform; a manual check before P2 sign-off |
| Hook budget is missed on slow laptops (Intel macOS) | med | high | 30 ms budget measured on M-x64 and the daemon path first; direct mode optimised in PRD-021 |
| Job checkpoints are too coarse, so resume repeats visible work | med | low | checkpoint rule in 9.6; each job's PRD names its repeatable outputs |
| The PRD is larger than P2 allows, together with PRD-023 and PRD-090 | high | high | PRD-022 ships lifecycle, API and scheduler; the job bodies stay in PRD-040, 052, 055; see Q6 |
| Keychain is missing on Linux servers, so the MCP token fallback is used | med | low | fallback file 0600 with a logged warning (PRD-023 R-023-3) |

## 16. Open questions
- Q1: Default autostart for 4.0-alpha. Options: (a) off, on-demand start only (proposed in this draft);
  (b) on, offered by the installer with a yes/no question. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q2: Permission enforcement in P2 versus PRD-071 in P3. PRD-023 needs the read, write and propose modes
  to be enforced in P2, while PRD-071 (permissions and audit) is P3 in the ROADMAP. Options: (a) move the
  mode enforcement engine from PRD-071 into P2 and keep the audit log and viewer in P3; (b) ship P2 with
  the read-only mode only. Decided by: Mesut, before PRD-071 is drafted. **Decided 2026-11-30 (Mesut): (a) the mode engine moves into P2; the audit log and viewer stay in P3 (PRD-071).**
- Q3: Socket path on macOS when the state directory is deep. Options: (a) refuse to start (proposed);
  (b) a short hashed path under the per-user temporary directory. Decided by: Mesut at P1 start.
- Q4: Exit code 3 for "vault busy" is new. PRD-021 owns the global table (docs/spec/README.md lists 0, 1
  and 2). Options: (a) add 3 to the global table; (b) reuse 1 with a stable error code in the JSON. Decided
  by: Mesut, with PRD-021. **Decided 2026-11-30 (Mesut): (a) add exit 3 to the global table, the same code as conflicts (PRD-021 Q3).**
- Q5: Performance budgets in section 11 are proposals. Confirm them after the P1 baseline on the four
  platforms, or change them in a changelog entry. Decided by: Mesut.
- Q6: Scope of P2. PRD-022 is in P2 with PRD-023, PRD-024 and PRD-090 (ROADMAP). Options: (a) keep
  all four in P2; (b) move the job bodies' verification (dream, sync, eval schedules) to P3 and keep the
  scheduler here. Decided by: Mesut. **Decided 2026-11-30 (Mesut): (b) the scheduler stays in P2; verifying the job bodies (dream, sync, eval schedules) moves to the phase that delivers each job.**

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.0 | Approved by Mesut. Questions in section 16 that wait for a measurement, spike or phase start stay open and are decided when that point comes | Mesut (approval) |
| 2026-11-30 | 0.3 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.2 | Opus review: proposed ADR numbers renumbered to the global registry (docs/adr/README.md) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft, written from `docs/templates/prd.md`. ADRs 0020 to 0022 proposed, not written. Review pending. | Claude (Haiku), review pending; owner Mesut |
