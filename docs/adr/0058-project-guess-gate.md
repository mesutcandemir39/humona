---
status: proposed
date: 2026-12-01
deciders: [Mesut]
---

# 0058: Project-guess gate: name hit, or absolute floor plus 2x margin

## Context and Problem Statement
The auto-recall hook adds a `humona-project-guess` block when it thinks a prompt belongs to another
project. In 3.0.1 it fired when the top project's share of the summed scores was 60% or more. On
2026-11-27 four prompts with no project content each got a wrong guess at 66-67%, because a share of a
weak total is high when nothing is known (PRD-001, section 2). Which rule should decide that a guess is
worth injecting into the model's context?

## Decision Drivers
- No guess block on prompts that name no project and do not clearly favour one (PRD-001 G1).
- A prompt that names another project still gets the guess (G2).
- The reason is explainable and the threshold is a config value (G3).
- No new import and no measurable hint latency (R-001-8, section 11).

## Considered Options
- Option 1: Name hit, or absolute score floor plus a 2x margin; suppressed when the cwd project scores at
  least half the top.
- Option 2: Raise the share threshold above 0.6.
- Option 3: Drop the guess block.

## Decision Outcome
Chosen option: "Option 1", because it is the only one that uses evidence (a name, or an absolute score
with a clear margin) instead of a share, and it keeps the correct name-hit case.

### Consequences
- Good: the four observed prompt shapes get no guess on the real vault (measured 2026-12-01).
- Good: the block says which rule fired (`gate="name"` or `gate="score"`) and carries no percentage.
- Bad: BM25 scores grow with vault size, so the floor (`guess_min`, default 60) is vault-dependent; a
  small vault effectively uses the name rule only. Revisit with utility learning (PRD-050).
- Bad: the `confidence` attribute leaves the hook output (a MINOR change listed in CHANGELOG).

### Confirmation
- Checked by: T-001-1 to T-001-14 in `tests/test_humona.py`.

## Pros and Cons of the Options
### Option 1: Name hit, or floor plus margin
- Good, because each rule rests on evidence a reader can check.
- Bad, because the floor needs measuring per vault size.

### Option 2: Higher share threshold
- Good, because it is a one-line change.
- Bad, because a weak score divided by a weak total can still be high.

### Option 3: No guess
- Good, because it removes all noise.
- Bad, because the name-hit case, which the user asked for, is lost.

## More Information
- Related: PRD-001 section 9 and Q1 (the default of `guess_min`).
- Revisit: when PRD-050 (utility learning) can replace the fixed floor.
