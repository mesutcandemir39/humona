---
status: proposed
date: 2026-11-27
deciders: [Mesut]
---

# 0045: Dream on a vault branch with eval gate; model work in session or deferred

## Context and Problem Statement

PRD-052 adds `humona dream`, a maintenance run that fixes dead paths, refreshes the board cache, promotes
notes, writes an episode, and reports duplicates and contradictions. Some steps need a language model.
The run changes the user's vault, so a bad change must be easy to refuse and easy to revert, and private
notes must never reach a model. Design section 17 (answer 8) lets safe changes run automatically, and it
puts merges behind approval. This ADR decides where a run writes, what gates a merge to main, and how
model-bound steps run.

## Decision Drivers

* A bad automatic change must not reach main; one point must be able to refuse a run (R-052-7).
* Every change is a commit that can be reverted with its bytes restored (R-052-8, T-052-8).
* Private notes never reach a model input (R-052-12); no model runs that the user did not attach or set.
* Model-free maintenance still runs when no AI session is open (R-052-9, ADR 0012).

## Considered Options

* Option 1: Direct writes to main with an undo log.
* Option 2: A branch per run, a merge gate from the eval, and model steps through the attached session or deferred (chosen).
* Option 3: A background model run without a session, scheduled by humonad.

## Decision Outcome

Chosen option: "Option 2: branch, eval gate, session or deferred model work", because the branch and the gate
give one place that refuses a bad run (driver 1), each change is its own revertible commit (driver 2), and the
session-or-defer rule keeps private notes out of model inputs and needs no implicit provider (driver 3). Deferral
keeps model-free steps running (driver 4). Option 1 has no refusal point. Option 3 sends note content to a model
without a session the user opened, which ADR 0012 rules out for the default install; a model the user configures
is the explicit path that remains.

### Consequences

* Good: the main working tree is unchanged during a run (T-052-2); a failed gate keeps the branch and exits 3 with main unchanged (T-052-7).
* Good: `humona dream revert` restores every note to its pre-run bytes, and history keeps the revert commits (T-052-8).
* Good: with no session attached, the duplicate job is `deferred`, model-free steps are `done`, and the queue keeps the job (T-052-9).
* Good: a note edited on main during a run is skipped and reported, not overwritten (T-052-16).
* Bad: the gate is only as good as the eval set. A small set can refuse good runs or pass bad ones; PRD-052 section 15 rates this high impact.
* Bad: deferred model jobs accumulate when the user rarely opens a session. They are reported by `humona doctor` after 7 days (T-052-17).
* Bad: a crash leaves a lock file, and the next start waits for the user to clear it (T-052-20).

### Confirmation

* Checked by: T-052-2 (main unchanged during the run), T-052-7 (planted regression fails the gate with exit 3),
  T-052-8 (revert restores bytes), T-052-9 (no session: deferred job, model-free steps done), T-052-12 (a `private/`
  note is absent from every recorded model input and no socket is opened), T-052-5 (duplicate merge needs approval),
  T-052-18 (schedule needs approval).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. Questions still open keep this ADR proposed.

* PRD-052 Q6: decided: (a) automatic merge after the eval gate; every commit revertible; note merges still need approval (Q1).
* PRD-052 Q1: decided: the option PRD-052 proposes (see its section 16).
* PRD-052 Q2: decided: the option PRD-052 proposes (see its section 16).
* PRD-052 Q4: still open (waits for a measurement, a spike or a phase start).
* PRD-052 Q5: decided: the option PRD-052 proposes (see its section 16).

## Pros and Cons of the Options

### Option 1: Direct writes to main with an undo log

* Good, because it is the simplest write path and has no branch to manage.
* Bad, because there is no point that refuses a bad run before it reaches the user's history.

### Option 2: Branch, eval gate, session or deferred model work (chosen)

* Good, because a failed gate leaves main unchanged, and each change can be reverted alone.
* Good, because model steps run only through an attached session or a model the user set.
* Bad, because the gate needs a maintained eval set and the runs need a lock.

### Option 3: Background model run without a session

* Good, because model steps finish without the user opening a session.
* Bad, because note content goes to a model the user did not attach in that moment, against ADR 0012.

## More Information

* Related: PRD-052 (dream cycle), PRD-055 (eval gate), PRD-022 (humonad scheduler), PRD-070 (versioning), PRD-071 (permissions).
* Related ADRs: 0011 (automatic local backup), 0012 (the internal model is the user's session).
* Design sections 17 (answer 8) and 9 of PRD-052 (run flow, model-bound steps).
* Revisit: after the dry run on a copy of the real vault (PRD-052 Q4), and if the eval gate refuses runs that the user judges correct.
