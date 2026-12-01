---
status: accepted
date: 2026-11-30
deciders: [Mesut]
---

# 0052: One commit or journal entry per logical operation with provenance

## Context and Problem Statement

The 3.x sync writes one catch-all commit per run: `sync_push` runs `git add -A` and commits everything with the subject
`humona: <host> <date>` (`engine/humona.py:3138`). In the maintainer's vault, 91 of 144 commits have this generic subject,
and a single commit can mix changes from several sessions and agents, so the history cannot say who wrote a line
(PRD-070 section 2). A session cannot be rewound or attributed when its changes are in a batch. PRD-070 requires one
revision per logical operation with a reason and the provenance trailers `Humona-Session`, `Humona-Agent`,
`Humona-Model` and `Humona-Command` (R-070-2), and it must keep old commits readable (R-070-15).

## Decision Drivers

* Each automatic change is attributable to one session, agent and model (goal G1).
* A session's changes can be restored as a unit (goal G4; `rewind` in R-070-11).
* Reasons must not leak secrets or note text: they are short, generated and scanned (R-070-13).
* History is append-only; no command rewrites or deletes a commit (R-070-15).
* Unknown provenance is written as `unknown`, never omitted, so every revision has the same shape (R-070-2).

## Considered Options

* Option 1: Keep the batch commit at sync (3.x behaviour): one commit per sync run, subject `humona: <host> <date>`.
* Option 2: One commit per file write, with no grouping of the files a single operation changes.
* Option 3: One commit or journal entry per logical operation (for example `remember`, `archive`, `rewind`, `merge`), with the reason and the four trailers; a batch operation such as consolidate lists every path in the body.

## Decision Outcome

Chosen option: "Option 3: One commit or journal entry per logical operation", because only it gives one attributable
revision per operation (driver 1) that `rewind` can revert as a unit (driver 2). Option 1 is the cause of the attribution
problem recorded in PRD-070 section 2. Option 2 gives attribution per file but splits a batch operation such as
consolidate into many commits, so a session cannot be restored as one revision.

Changes that no command recorded, such as edits made in an editor, are committed at sync as `user edit (found at sync)`
with `Humona-Agent: user` and the list of paths (R-070-14). This is the only catch-all commit that remains, and it has a
reason that names its origin.

Two details were decided on 2026-11-30: user-edit commits are one per sync (PRD-070 Q4), and the revision identifier
is the git short id plus the journal sequence (PRD-070 Q1); neither changes the one-operation rule.

### Consequences

* Good: each `history` line names one session, agent, model and command, and `rewind <session>` can find the notes of one session (T-070-2, T-070-11).
* Good: restoring a rewind is itself one revision that `restore` can revert (R-070-11).
* Good: the sync commit no longer hides who wrote a line; old 3.x commits are shown with session `unknown` (T-070-15).
* Bad: git history becomes much longer, one commit per operation; accepted by design, with `git gc` as in 3.x (PRD-070 section 15).
* Bad: every writing command must build a reason and trailers, and the secret scan runs on each (T-070-13). A missed call site writes a revision without provenance.
* Bad: `sync_push` changes from one `git add -A` to a per-operation commit path, which touches the sync code that PRD-040 owns (coordination required).

### Confirmation

* Checked by: T-070-2 (each writing command yields exactly one commit and one journal entry with the four trailers),
  T-070-14 (user edits committed at sync with the path list and `Humona-Agent: user`), T-070-21 (unknown values written as
  `unknown`), T-070-13 (reason secret scan and 200-character cap), T-070-17 (default and given `--reason`).
* Mutation check: restoring the batch `git add -A` must fail T-070-2 and T-070-14 (PRD-070 section 14).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. All questions this ADR depends on are decided; Mesut accepted it on 2026-11-30.

* PRD-070 Q4: decided: the option PRD-070 proposes (see its section 16).
* PRD-070 Q1: decided: the option PRD-070 proposes (see its section 16).

## Pros and Cons of the Options

### Option 1: Batch commit at sync (3.x)

* Good, because it is one commit per run and simple to write.
* Bad, because it mixes sessions and agents in one commit, so attribution and rewind are impossible (PRD-070 section 2).
* Bad, because its subject carries no reason, so a reader cannot tell what changed.

### Option 2: One commit per file write

* Good, because each file has its own attributable history.
* Bad, because a batch operation (consolidate, merge) is split across many commits, so `rewind` cannot treat it as one revision.

### Option 3: One commit or journal entry per logical operation

* Good, because one operation is one revision with a reason and provenance.
* Good, because the same unit serves `history`, `blame`, `restore` and `rewind`.
* Bad, because it needs a call-site discipline in every writing command, enforced by tests.

## More Information

* Related: PRD-070 (sections 2, 6, 9, 16), PRD-040 (sync commit step), PRD-071 (audit line for the same operations), ADR 0051, ADR 0053.
* Source PRD: `docs/prd/070-versioning.md`, section 9 "Needed ADRs"; questions Q1 and Q4 in section 16.
* Code locations named in PRD-070 section 9: `engine/humona.py:3128-3152` (`sync_push`, `cmd_sync`) and `:3136` (the batch `git add -A`).
* Revisit: after the answer to Q4 (user-edit commit granularity, decided with PRD-040), or if provenance is missing on any revision found by the T-070-21 fixture.
