---
status: accepted
date: 2026-11-30
deciders: [Mesut]
---

# 0050: Worktree-per-run model and atomic merge

## Context and Problem Statement

PRD-062 lets a subagent run change code and write memory at the same time. Two runs in one working copy would
overwrite each other, a bad run would affect the orchestrator's files, and a code change merged without its memory
change would leave the brain describing a different state from the code. The model must isolate each run in its
own code worktree and memory worktree, and must merge the two together or not at all. The stale timeout is a fixed
30 minutes (PRD-062 Q1) and a merge goes to `main` with approval (PRD-062 Q2), both decided on 2026-11-30.

## Decision Drivers

* A run must not write outside its own worktrees, including through a symlink or a `../` path (PRD-062 R-062-8).
* The orchestrator's memory must not change while a run is working (PRD-062 R-062-5).
* A merge of code and memory must be all or nothing (PRD-062 R-062-6).
* Discarding a run must not lose committed work (PRD-062 R-062-7).
* The design uses git for code and for the vault, so no separate storage engine is added for runs (ADR 0004, ADR 0053).

## Considered Options

* Option 1: One git worktree per run for code, and one memory worktree of the vault per run, on paired branches
  `agent/<name>/<run-id>` and `memory/agent/<name>/<run-id>`. Merge is a dry run of both, then both real merges.
* Option 2: Runs share one working copy, with file locks.
* Option 3: Merge code and memory separately, each when its run finishes.
* Option 4: Run agents in a terminal multiplexer that owns the panes and the working copies.

## Decision Outcome

Chosen option: "Option 1: worktree per run with paired branches and an atomic merge", because worktrees give each run
its own files and its own branch history, the paired branches keep code and memory tied to one run id, and the dry-run
step lets the merge stop before any base branch moves. Option 2 cannot show which run changed what and cannot isolate a
bad run. Option 3 can leave the brain and the code in different states. Option 4 is a non-goal (PRD-062 section 9.4).

The rules are these. A run creates a code worktree at `<repo>/.worktrees/<name>-<run-id>` on `agent/<name>/<run-id>`, and a
memory worktree at `<vault>/.worktrees/<run-id>` on `memory/agent/<name>/<run-id>`. Run ids are unique even for two runs
in the same second. Merge first performs a dry-run merge of both branches; if either dry run conflicts, nothing is merged
and both base branches keep their heads. Only when both dry runs are clean are both real merges made. Merge needs the
`merge` approval (exit 5 without it). Discard removes worktrees, refuses uncommitted changes without `--approve`, and never
deletes a branch or a commit. Run state moves only along the transitions of PRD-062 R-062-1, and `done` requires a recorded exit code.

### Consequences

* Good: runs cannot change each other's files, and the orchestrator's memory branch hash is unchanged during a run (T-062-5).
* Good: a conflict in either branch leaves both base branches as they were (T-062-6, failure case in PRD-062 section 10).
* Good: discarded work stays reachable through its branches (T-062-7).
* Good: the registry can be rebuilt from worktree presence after a crash without marking a run `done` (T-062-12).
* Bad: a dry run is not a guarantee against a race: a base branch can move between the dry run and the real merge. The
  implementation must hold the vault and repository locks across both merges, and this must be tested before P5.
* Bad: each run creates two worktrees, which costs disk space and needs cleanup; discarded branches are kept until the
  user deletes them (PRD-062 Q4).
* Bad: a merge on Windows with paths that contain spaces or non-ASCII characters needs its own test (T-062-4).

### Confirmation

* Checked by: T-062-4 and T-062-16 (worktree creation and unique run ids), T-062-5 (memory isolation), T-062-6 (atomic
  merge, exit 1 on conflict, exit 5 without approval), T-062-7 (discard refusal and branch retention), T-062-8 (containment
  and symlink refusal), T-062-12 (reconciliation after restart).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. All questions this ADR depends on are decided; Mesut accepted it on 2026-11-30.

* PRD-062 Q1: decided: the option PRD-062 proposes (see its section 16).
* PRD-062 Q2: decided: the option PRD-062 proposes (see its section 16).
* PRD-062 Q3: decided: same as PRD-061 Q2: launcher environment first, else a per-agent MCP server entry.
* PRD-062 Q4: decided: kept until the user removes them (R-062-7).

## Pros and Cons of the Options

### Option 1: Worktree per run, paired branches, atomic merge

* Good, because runs are isolated by the file system and by git.
* Good, because one run id ties the code change and the memory change together.
* Bad, because two worktrees per run need disk space and cleanup.

### Option 2: Shared working copy with file locks

* Good, because there is one copy and no worktree setup.
* Bad, because locks do not show which run changed which file.
* Bad, because a bad run changes the files of every other run.

### Option 3: Merge code and memory separately

* Good, because each merge is a simple, independent git operation.
* Bad, because a code merge without its memory merge, or the reverse, leaves the brain and the code describing different states.

### Option 4: Terminal multiplexer that owns the working copies

* Good, because a multiplexer already shows panes and sessions.
* Bad, because it is outside the scope of humona (PRD-062 non-goal, R-062-10), and it would own state that humona must own.

## More Information

* Related: PRD-062 (source), PRD-061 (run permissions), PRD-071 (approval), PRD-070 (versioning and branches); ADR 0003 (SQLite for runtime state), ADR 0004 (files as truth), ADR 0005 (MCP surface), ADR 0053 (forks as branches).
* Open, which makes this ADR proposed: PRD-062 Q1 (stale timeout of 30 minutes fixed or a config key), Q2 (`agent merge` into
  the vault's `main` now with approval, or into a review branch the user merges later), Q3 (run identity when the harness cannot
  set environment variables per run, see PRD-061 Q2), Q4 (retention of discarded branches). Decided by Mesut. Q2 changes the
  merge target of the atomic merge rule and must be decided before T-062-6 is written.
* Revisit: before P5 starts, and after the merge concurrency test (dry-run then real merge) has been designed.
