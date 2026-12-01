---
status: proposed
date: 2026-12-01
deciders: [Mesut]
---

# 0059: Recall log: machine-local, bounded, no prompt text or hash

## Context and Problem Statement
Auto-recall thresholds were tuned by guesswork. PRD-002 needs data: which injected pointers are later
opened. A log on the hint path could leak prompts, grow without bound, or slow the hook. What does the
log store, where, and how large may it grow?

## Decision Drivers
- No prompt text leaves the prompt: not in the vault, not in the state directory (PRD-002 R-002-3).
- No new import on the hint path (PRD-001 R-001-8; a keyed hash would need `hmac` or `hashlib`).
- Bounded size and no effect on hook output when writing fails (R-002-4, R-002-8).

## Considered Options
- Option 1: JSON lines in `state/recall-log.jsonl` with note path, score, shared-word count and prompt
  length; rewritten to the last 2,000 lines above 1 MB.
- Option 2: The same, plus a keyed hash of the prompt.
- Option 3: Store the prompt text.

## Decision Outcome
Chosen option: "Option 1", because it answers the tuning question (injected vs. opened, per project)
without storing anything that can be turned back into the prompt.

### Consequences
- Good: the log is machine-local and never synced; a marker string in a prompt appears in no file (T-002-4).
- Good: the log stays under about 1 MB.
- Bad: an injection cannot be joined to its prompt; that join, if ever needed, is done offline from the
  sensory trace on the same machine.
- Bad: "opened" is an estimate: a `recall` of the same note within 24 hours, without a session id.

### Confirmation
- Checked by: T-002-3, T-002-4, T-002-11, T-002-12 in `tests/test_humona.py`.

## Pros and Cons of the Options
### Option 1: Counts and paths only
- Good, because nothing in it is private beyond note paths, which are already in the vault.
- Bad, because the rate is approximate.

### Option 2: Plus a keyed hash
- Good, because repeated prompts could be grouped.
- Bad, because it adds imports to the hint path, and a short prompt hash can be guessed without a key.

### Option 3: Prompt text
- Good, because analysis is easy.
- Bad, because it copies private text into a new file.

## More Information
- Related: PRD-002 section 9, Q2 (threshold changes from 30 days of data), Q4.
