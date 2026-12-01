---
id: "062"
title: "Agent runtime and worktrees"
status: approved
version: "4.0-beta"
phase: "P5"
owner: "Mesut"
created: 2026-11-27
updated: 2026-12-01
depends_on: ["000", "010", "021", "022", "023", "061", "070", "071"]
adrs: ["0003", "0005", "0050"]
---

# PRD-062: Agent runtime and worktrees

## 1. Summary
PRD-062 adds the runtime side of subagents. humonad tracks each agent run as `working`, `blocked`, `done`
or `idle`, shows the state on `humona board`, and lets a caller block until a state is reached with
`humona agent wait <name> --until done|blocked`. Each subagent run works in its own git worktree of the
code repository, on its own branch, and writes its memory to its own memory branch and worktree of the vault.
Merging a run brings the code and the memory back together in one operation, or neither. Run permissions
follow PRD-061 and PRD-071, and paths are contained to the run's worktree. Herdr, the terminal runtime
that inspired the state model, is supported through MCP and a plugin; humona does not implement a terminal
multiplexer. Success is measured by a merge test in which a conflicting code change leaves both the code
branch and the memory branch unchanged, and by `humona agent wait` returning within 500 ms (p95, proposal)
of a state change.

## 2. Problem
Observed on 2026-11-27 (design section 9, "From herdr"; plan item 14 of the real-use plan):

- Subagents run in the same working copy as the orchestrator. Two agents editing the same repository
  collide, and there is no record of which agent changed which file.
- The orchestrator cannot tell whether a subagent is still working, is waiting for a permission answer, or
  has finished. It polls the terminal by hand.
- Memory written by a subagent lands in the orchestrator's memory with no separation, so a bad run cannot be
  reverted on its own.
- Herdr already shows agent state across terminal panes. Re-implementing a terminal multiplexer would
  duplicate it, so the question is only how humona reads and reports that state.

Evidence to collect in P5 (not yet measured): number of runs per week in which the orchestrator polled more
than 5 times, and the number of memory writes from a subagent that were reverted by hand.

## 3. Goals
- G1: Every subagent run has a state that humona can report at any time: `working`, `blocked`, `done` or `idle`.
- G2: A caller can wait for `done` or `blocked` without polling by hand.
- G3: Each run has its own code worktree and its own memory worktree, and a merge brings both back atomically.
- G4: A run cannot write outside its worktrees or past its memory permission.
- G5: Herdr and other runtimes connect through MCP or a plugin; humona contains no terminal multiplexer code.

## 4. Non-goals
- A terminal multiplexer, pseudo-terminal handling, pane rendering or input injection into terminals. Owned by
  the runtime that runs the agents (herdr or the harness); humona reads state, it does not host sessions.
- Agent definitions, sources and installation. Owned by PRD-061.
- The orchestrator Soul. Owned by PRD-060.
- Remote runs on other machines. Owned by PRD-042.
- Automatic conflict resolution between code branches. A conflict stops the merge and is shown to the user.
- Versioning UI (history, diff, fork, rewind). Owned by PRD-070; this PRD uses its branch primitives.

## 5. Users and real scenarios
Users: Mesut (starts runs, approves merges), the orchestrator (waits and merges), the herdr plugin author
(reads state through MCP).

- S1: Given the agent `reviewer` runs in a worktree and asks for a permission answer, when the orchestrator runs
  `humona agent wait reviewer --until blocked --timeout 600`, then the command returns exit 0 within 500 ms of
  the state change and prints `blocked` with the run id.
- S2: Given two runs of `coder` on the same repository, when both finish with no conflicting files, then
  `humona agent merge <run-id>` merges both the code branch and the memory branch into the base branch in one
  operation, and `humona board` shows both runs as `done` then merged.
- S3: Given a run whose code branch conflicts with the base, when Mesut runs `humona agent merge <run-id>`,
  then the command exits 1, neither the code branch nor the memory branch changed, and the conflicting files are
  listed.
- S4: Given humonad crashed while a run was `working`, when humonad restarts, then the run is `working` again if
  its worktree still exists, or `idle` with reason `worktree missing` if it does not. It is never reset to `done`.

## 6. Requirements
- R-062-1 (MUST): A run's state is one of `working`, `blocked`, `done`, `idle`. Allowed transitions: `idle` ->
  `working` (start); `working` -> `blocked` (harness reports a wait for input or permission); `blocked` ->
  `working` (answer given); `working` -> `done` (run finished, exit code recorded); `working` or `blocked` ->
  `idle` with reason (stale, crash, cancelled). `done` is terminal for the run; a new run starts from `idle`.
  Any other transition is refused and logged.
- R-062-2 (MUST): The current state of each agent and run is shown by `humona board`, grouped by project, and by
  `humona agent status [--json]`. The JSON shows `name`, `run_id`, `state`, `since`, `reason`, `worktree`,
  `memory_branch`.
- R-062-3 (MUST): `humona agent wait <name> --until done|blocked [--timeout SECONDS]` exits 0 when the agent's
  current run reaches the state, prints the state and run id, and exits 124 on timeout. An unknown agent exits 2.
  The command waits on a daemon event and does not busy-poll faster than every 250 ms.
- R-062-4 (MUST): `humona agent run <name> --task "<text>"` creates a git worktree of the project's code repository
  on a new branch `agent/<name>/<run-id>`, under the project's worktree directory. It refuses a repository with
  no commits and a target path that already exists. Run ids are unique, even for two runs started in the same
  second.
- R-062-5 (MUST): Each run has its own memory worktree of the vault on the branch `memory/agent/<name>/<run-id>`.
  Writes by the run land on that branch. While the run is `working`, the orchestrator's memory branch hash is
  unchanged by the run.
- R-062-6 (MUST): `humona agent merge <run-id>` merges the code branch and the memory branch into their base
  branches as one operation. If either merge conflicts, neither branch is merged and both stay as they were.
  The command needs the `merge` approval (PRD-071) and exits 1 on conflict, 5 without approval.
- R-062-7 (MUST): `humona agent discard <run-id>` removes the run's worktrees. It refuses when a worktree has
  uncommitted changes unless `--approve` is given, and it never deletes a branch or a commit. Discarded runs keep
  their branches until the user deletes them outside humona.
- R-062-8 (MUST): A run's writes are contained: a path that resolves outside its code worktree or its memory
  worktree (including through a symlink) is refused. A run whose memory permission is `propose` writes only
  proposals (PRD-061 R-061-9). Every model-chosen path goes through the containment check of the engine.
- R-062-9 (MUST): State reports from hooks never block the harness. When humonad is not running, the report falls
  back to the direct mode (writes the run state file under the vault state directory) and exits 0. A state report
  takes p95 < 30 ms (section 11).
- R-062-10 (MUST): Runtimes such as herdr connect through MCP (`agent_status` and `agent_wait`) or through a
  plugin that reads the same state. The humona source tree contains no pseudo-terminal, multiplexer or pane code;
  a static check of the dependency list enforces it.
- R-062-11 (SHOULD): A run with no state report for longer than `stale_after` (proposal: 30 minutes) moves to
  `idle` with reason `stale`, and the board marks it.
- R-062-12 (MUST): When humonad restarts, runs that were `working` or `blocked` are reconciled from the run
  registry and the worktree presence (S4). No run is reset to `done` without a recorded exit code.
- R-062-13 (MAY): `humona board --runs` adds the run ids to the board output.

## 7. Surfaces
### 7.1 CLI command and JSON output
```text
humona agent run <name> --task "<text>" [--json]          # create worktrees, state idle -> working
humona agent status [<name>] [--json]                     # current run state of each agent
humona agent wait <name> --until done|blocked [--timeout SECONDS]
humona agent merge <run-id> [--approve]                   # code and memory together, or neither
humona agent discard <run-id> [--approve]                 # removes worktrees; keeps branches
humona board [--runs]                                     # per-project board (PRD-021 board, extended)
# exit 0 ok; 1 conflict or refusal; 2 usage or unknown agent; 5 approval missing; 124 wait timeout
```
`humona agent status --json`:
```json
{ "schema": 1, "agents": [ { "name": "coder", "run_id": "r-20261127-0932-a1", "state": "working",
  "since": "2026-11-27T09:32:10Z", "reason": "", "worktree": "<repo>/.worktrees/coder-r-20261127-0932-a1",
  "memory_branch": "memory/agent/coder/r-20261127-0932-a1" } ] }
```
Run ids have the form `r-<yyyymmdd>-<hhmm>-<4 hex>`. Human output wording may change; JSON keys are stable
within 4.0.

### 7.2 MCP tool
- name: `agent_status`; read-only: yes; input: `{ "name"? }`; output: as `agent status --json`.
- name: `agent_wait`; read-only: yes; input: `{ "name", "until": "done" | "blocked", "timeout_s"?: number }`;
  output: `{ "state", "run_id" }` or `{ "error": "timeout" }`.
- name: `agent_report`; read-only: no; input: `{ "run_id", "state", "reason"? }`; output: `{ "ok": true }`. Used
  by harness hooks and by herdr plugins to report state (R-062-10). Transitions outside R-062-1 are refused.
- `agent run`, `agent merge` and `agent discard` are CLI only in 4.0. They create or remove worktrees and merge
  branches, and each needs the user's approval in the terminal.
- Reference entries go to `docs/spec/mcp.md`.

### 7.3 Skill and slash command
- skill: not applicable as a new skill. The orchestrator uses `agent_status`, `agent_wait` and the CLI above.
- slash command: none in this PRD.

## 8. Data and spec changes
- Vault: no new note fields. Run worktrees are git worktrees of the vault on `memory/agent/...` branches; the
  registry is runtime state, not notes.
- SQLite (state directory, ADR 0003): table `agent_runs` (`run_id` primary key, `agent`, `project`, `state`,
  `reason`, `since`, `exit_code`, `worktree`, `memory_branch`, `base_branch`) and table `agent_events`
  (append-only transitions). Both are runtime state and are rebuilt from git and worktree presence when lost
  (R-062-12).
- Memory Spec v1: none. The run branches are git branches and do not change note format.
- Migration: none. A vault with no runs has no `agent_runs` rows.

## 9. Design notes
### 9.1 State model
```text
idle --start--> working --wait for input--> blocked --answer--> working
                  |  \
                  |   +--stale / crash / cancel--> idle (reason)
                  +--finished (exit code)--> done   (terminal for the run)
```
The harness or the runtime reports transitions through `agent_report` or the state file (R-062-9). humonad is the
only writer of the registry; a report that is not allowed by R-062-1 is refused and written to `agent_events` with
the refusal.

### 9.2 Worktrees and memory branches
```text
<repo>                          base branch (main)            code
<repo>/.worktrees/coder-<run>   agent/coder/<run>             code worktree (run writes here only)
<vault>/.worktrees/<run>        memory/agent/coder/<run>      memory worktree of the vault
```
The run's code and memory are two branches with the same run id. Merge (R-062-6) runs both merges in one
transaction: first a dry-run merge of both, then both real merges. If either dry run conflicts, nothing is merged.

### 9.3 Waiting
`agent wait` subscribes to the daemon's event stream for the agent. If the daemon is not running it polls the
state file at 250 ms intervals. The wake latency budget (section 11) is measured on the event path.

### 9.4 Herdr
Herdr keeps its own pane state. The herdr plugin reads the agent state from humona (`agent_status`) and reports
harness events back (`agent_report`). The plugin is an adapter, so it is owned by PRD-030 (adapters) and listed
here only as the MCP contract. Humona does not start, attach to or draw panes.

### 9.5 Alternatives rejected
- Run agents in the same working copy with file locks. Rejected: locks do not show which agent changed what, and
  they do not isolate a bad run.
- Merge code and memory separately. Rejected: a code merge without its memory merge (or the reverse) leaves the
  brain and the code describing different states.
- Implement a terminal multiplexer. Rejected: a non-goal, owned by herdr and the harnesses.

Decision record: ADR 0050 (proposed, not yet written) fixes the worktree-per-run model, the run branch names and
the atomic merge rule. ADR 0003 (SQLite for runtime state) and ADR 0005 (MCP as the surface) apply unchanged.

### 9.6 Code locations
None in 3.x. Engine locations are set when humonad exists (PRD-022).

## 10. Tests
| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-062-1 | unit | R-062-1 | all four | transition table: each allowed transition accepted; `done` -> `working` refused and written to `agent_events` as refused |
| T-062-2 | golden | R-062-2 | all four | `agent status --json` and `board` output for a fixture with three runs match golden files |
| T-062-3 | integration | R-062-3 | all four | wait returns 0 on `blocked` within the timeout; timeout exits 124; unknown agent exits 2; the daemon-down path polls at 250 ms or slower |
| T-062-4 | integration | R-062-4 | all four | `agent run` creates a worktree on `agent/<name>/<run-id>`, including a repository path with spaces, non-ASCII characters or a Windows drive letter; a repository with no commits is refused; an existing target path is refused |
| T-062-5 | integration | R-062-5 | all four | a run writes a note: the write is on `memory/agent/<name>/<run-id>`; the orchestrator memory branch hash is unchanged during the run |
| T-062-6 | integration | R-062-6 | all four | clean code and memory -> one merge operation, both branches merged; code conflict -> exit 1, both branch heads unchanged; no approval -> exit 5 |
| T-062-7 | security | R-062-7 | all four | `discard` with uncommitted changes refused without `--approve`; after discard the run branch still exists and its commits are reachable |
| T-062-8 | security | R-062-8 | all four | a write whose path resolves outside the worktree (`../` and a symlink) is refused; a `propose` run writes a proposal and no note |
| T-062-9 | integration | R-062-9 | all four | humonad down: `agent_report` falls back to the state file, the hook exits 0, and the state file shows the new state |
| T-062-10 | conformance | R-062-10 | all four | MCP tool list contains `agent_status`, `agent_wait` and `agent_report`; the dependency list and source tree contain no pseudo-terminal or multiplexer crate or module |
| T-062-11 | integration | R-062-11 | all four | a run with no report for longer than `stale_after` (fixture clock) moves to `idle` with reason `stale`; the board shows it |
| T-062-12 | integration | R-062-12 | all four | kill humonad during a `working` run; restart: worktree present -> `working`; worktree removed -> `idle` with reason `worktree missing`; never `done` |
| T-062-13 | golden | R-062-13 | all four | `board --runs` output matches golden with run ids |
| T-062-14 | perf | R-062-3 | all four | wake latency from a state change to `agent wait` return: p95 < 500 ms over 200 runs (section 11) |
| T-062-15 | perf | R-062-9 | all four | `agent_report` p95 < 30 ms over 200 warm runs (section 11) |
| T-062-16 | integration | R-062-4 | all four | two `agent run` calls for the same agent in the same second get distinct run ids and distinct worktrees |

Failure and edge cases (each is checked inside the test named in brackets):
- A merge where the code branch merges and the memory branch conflicts: neither is merged [T-062-6].
- A worktree directory on a path with spaces and non-ASCII characters, and on Windows with a drive letter [T-062-4].

Coverage of requirements: R-062-1 T-062-1; R-062-2 T-062-2; R-062-3 T-062-3, T-062-14; R-062-4 T-062-4, T-062-16;
R-062-5 T-062-5; R-062-6 T-062-6; R-062-7 T-062-7; R-062-8 T-062-8; R-062-9 T-062-9, T-062-15; R-062-10 T-062-10;
R-062-11 T-062-11; R-062-12 T-062-12; R-062-13 T-062-13.

## 11. Performance budget
| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| `agent_report` (state update) | p95 < 30 ms (hook budget, PRD-020) | 200 warm runs, T-062-15 | not yet measured |
| Wake latency `agent wait` | p95 < 500 ms (proposal) | 200 runs, T-062-14 | not yet measured |
| `humona agent status --json` with 20 agents | p95 < 50 ms (proposal) | 200 warm runs | not yet measured |
| `agent run` worktree creation, 10,000-file repository | < 5 s (proposal) | 5 runs, `tests/perf`, each platform | not yet measured |

All budgets are proposals until Mesut confirms them.

## 12. Security and privacy
- Threat: a run writes outside its worktree, including through a symlink or a `../` path. Mitigation: the engine's
  containment check on every path, and symlink refusal (R-062-8). Test: T-062-8.
- Threat: a subagent writes to the orchestrator's memory. Mitigation: separate memory branch and worktree
  (R-062-5). Test: T-062-5.
- Threat: a merge changes the base branch without the user. Mitigation: `merge` needs approval and is atomic
  (R-062-6). Test: T-062-6, T-062-7.
- Threat: a discard loses uncommitted work. Mitigation: refusal without approval (R-062-7). Test: T-062-7.
- Threat: a state report forges another run's state. Mitigation: reports carry the run id and are checked against
  R-062-1 transitions; the registry writer is humonad only (section 9.1). Test: T-062-1.
- Threat: a runtime plugin reads run contents. Mitigation: MCP reads return state and ids only, never note content
  or prompts. Test: T-062-2 (golden output has no note text).
- Stored: run registry (state directory, local), worktrees under the repository and the vault. Not stored: prompts
  or task text beyond the run's `--task` value, which is kept only in the run registry and never in notes.

## 13. Rollout and migration
- Default: runs are off until `humona agent run` is used. The registry is created on first use.
- Existing working copies are not changed. Worktrees are created only by `agent run`.
- Rollback: `humona agent discard` for each run (keeps branches), then delete the registry tables. No note or
  hook changes need rollback, because hooks only report state and fall back to direct mode (R-062-9).
- Migration tests: none needed (no schema change to notes). T-062-12 covers restart reconciliation.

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
- [ ] PASS  [ ] FAIL  Section 9.4 and the dependency check show no terminal multiplexer code (R-062-10 non-goal).
- Key mutation paths for this PRD: (a) state transition table (R-062-1, T-062-1); (b) atomic merge (R-062-6,
  T-062-6); (c) containment check on worktree writes (R-062-8, T-062-8); (d) restart reconciliation never sets
  `done` (R-062-12, T-062-12).

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Harnesses do not report `blocked` or `done` reliably | high | med | `stale_after` (R-062-11) and the exit code; herdr plugin as a second source |
| Worktrees use a lot of disk for large repositories | med | med | Budget in section 11; discard removes worktrees; branches are kept |
| Atomic merge of two repositories (code and vault) is hard to make crash-safe | med | high | Dry-run first, transaction log, T-062-6 and T-062-12 |
| Scope creep into a terminal runtime | med | high | Non-goal section 4; static dependency check (R-062-10) |

## 16. Open questions
- Q1: Is the stale timeout 30 minutes (this PRD) and is it configurable? Options: fixed 30 minutes; a key in
  config. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q2: Should `agent merge` merge the memory branch into the vault's `main` or into a review branch that the user
  merges later? Options: merge now with approval (this PRD); review branch. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q3: Which runtime identifies a run to humona when the harness cannot set environment variables per run? See
  PRD-061 Q2; the worktree launcher sets the run id in the environment where it can. Decided by: Mesut, with PRD-061. **Decided 2026-11-30 (Mesut): same as PRD-061 Q2: launcher environment first, else a per-agent MCP server entry.**
- Q4: Do discarded runs' branches expire after a period, or are they kept until the user removes them? This PRD
  keeps them (R-062-7). Decided by: Mesut. **Decided 2026-11-30 (Mesut): kept until the user removes them (R-062-7).**

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.0 | Approved by Mesut. Questions in section 16 that wait for a measurement, spike or phase start stay open and are decided when that point comes | Mesut (approval) |
| 2026-11-30 | 0.3 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.2 | Opus review: proposed ADR numbers renumbered to the global registry (docs/adr/README.md) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft by Claude (Haiku), review pending | Claude (Haiku) for Mesut |
