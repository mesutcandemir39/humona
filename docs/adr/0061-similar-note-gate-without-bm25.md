---
status: proposed
date: 2026-12-01
deciders: [Mesut]
---

# 0061: Similar-note gate: title overlap, equal title or warm cosine, never a BM25 score

## Context and Problem Statement
`humona remember` refused new notes with `SIMILAR EXISTS` whenever any search hit scored above 3.0.
BM25 scores grow with the number of notes, so in a 500-note vault unrelated notes blocked each other
(PRD-004, section 2). What should block a write, and what should only be shown?

## Decision Drivers
- The decision must not depend on the size of the vault (R-004-7).
- Exact duplicates stay blocked (R-004-3).
- No model load or daemon start on the write path (R-004-5).
- The existing flags keep their output (R-004-4).

## Considered Options
- Option 1: Block on title overlap of at least half the new title's tokens, an equal normalised title, or
  a warm semantic cosine at or above `remember_sem_block`; show other candidates as `near:` lines.
- Option 2: Raise the BM25 threshold.
- Option 3: Never block, only warn.

## Decision Outcome
Chosen option: "Option 1", because every criterion is independent of vault size and the user still sees
close notes after the write.

### Consequences
- Good: unrelated notes with shared body words are written; up to three `near:` lines point at them.
- Good: an equal title is blocked whatever the scores.
- Bad: a duplicate with a different title and no warm daemon is written; `humona lint` duplicate-title and
  the `near:` lines are the safety net.
- Bad: `remember_sem_block` (default 0.85) is a proposal until measured on real pairs (PRD-004 Q2).

### Confirmation
- Checked by: T-004-1 to T-004-13 in `tests/test_humona.py`.

## Pros and Cons of the Options
### Option 1: Title, equal title, warm cosine
- Good, because each rule is explainable from the two titles or one cosine.
- Bad, because the semantic rule only applies while the daemon is warm.

### Option 2: Higher BM25 threshold
- Good, because it is one constant.
- Bad, because it is wrong again once the vault grows.

### Option 3: Warn only
- Good, because nothing is ever blocked by mistake.
- Bad, because exact duplicates pile up.

## More Information
- Related: PRD-004 section 9, Q2 and Q3.
