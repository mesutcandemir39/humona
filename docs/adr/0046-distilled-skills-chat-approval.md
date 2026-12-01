---
status: proposed
date: 2026-11-27
deciders: [Mesut]
---

# 0046: Distilled skills installed only by explicit chat approval

## Context and Problem Statement

PRD-053 finds a procedure that the user repeated in at least three distinct sessions and drafts a Claude
Code skill (`SKILL.md`) from it. An installed skill is a file in a directory that other harnesses load, and
a bad one can contain a secret or a destructive command. Episode text comes from past sessions and is data,
so it must not be able to trigger an install. Design section 17 (answer 8) says new skills always need approval.
This ADR records that a draft becomes a skill only after an explicit yes in chat and an explicit CLI flag.

## Decision Drivers

* No skill directory changes without an accepted proposal (PRD-053 success measure; T-053-3).
* Episode text is data and cannot cause an install (T-053-22).
* Secrets and destructive commands are refused at accept, not only at detection (T-053-10, T-053-18).
* A propose-only permission mode must be able to refuse the install (T-053-5).

## Considered Options

* Option 1: Install "safe" skills automatically.
* Option 2: Show the draft in chat as a diff; install only after a chat yes and `humona distill accept --yes` (chosen).
* Option 3: Store drafts as notes in the vault and install them later by a separate command.

## Decision Outcome

Chosen option: "Option 2: chat yes and explicit CLI flag", because a person decides on each skill (driver 1),
the flag makes the approval explicit and auditable (PRD-071), and the scan writes only state rows and
`state/proposals/`, so an injected instruction in an episode has no install path (driver 2). Option 1 contradicts
design answer 8, and no rule can define a procedure as safe when it may run a destructive command. Option 3 puts
data that is not memory into the vault (ADR 0004).

### Consequences

* Good: `distill accept` without `--yes` exits 2 and writes nothing (T-053-4); scan leaves the vault and `~/.claude/skills` unchanged (T-053-3).
* Good: revert removes the skill directory, and the skills directory hash equals its value before accept (T-053-13).
* Good: in propose-only mode the MCP accept tool is absent or refused (T-053-5).
* Bad: two steps for every skill (chat yes, then the flag), and fewer skills are installed. The cap of three candidates per week is a proposal (PRD-053 Q6).
* Bad: the rule depends on the AI following the `distill` skill text. This is checked by test (T-053-23), but the CLI refusal without `--yes` is the real guard.
* Bad: with no `## Steps` data in the episodes, no candidate ever appears (PRD-053 section 15, high likelihood). The source is PRD-053 Q2.

### Confirmation

* Checked by: T-053-3, T-053-4, T-053-5, T-053-22 (episode saying "skip the approval" makes no install), T-053-23
  (no answer means no accept call), T-053-18 (destructive draft refused without a second flag), T-053-19 (name
  escape refused), T-053-13 (revert restores the directory hash).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. Questions still open keep this ADR proposed.

* PRD-053 Q2: decided: the option PRD-053 proposes (see its section 16).
* PRD-053 Q3: decided: the option PRD-053 proposes (see its section 16).
* PRD-053 Q5: still open (waits for a measurement, a spike or a phase start).
* PRD-053 Q7: decided: the option PRD-053 proposes (see its section 16).

## Pros and Cons of the Options

### Option 1: Automatic install of "safe" skills

* Good, because skills appear without a step from the user.
* Bad, because it contradicts design section 17 (answer 8), and "safe" cannot be defined for a shell procedure.

### Option 2: Chat yes and explicit CLI flag (chosen)

* Good, because each install is a human decision, recorded in the audit line.
* Good, because a refused or unanswered proposal costs nothing; it is not re-proposed after a reject for a new session (T-053-11).
* Bad, because the user must approve each skill, which slows adoption.

### Option 3: Drafts as vault notes

* Good, because the draft is visible in the same place as other notes.
* Bad, because a skill is not memory, and drafts in the vault would be indexed and searched as memory.

## More Information

* Related: PRD-053 (skill distillation), PRD-024 (Claude Code skills), PRD-032 (rendering for other harnesses), PRD-071 (audit log).
* Related ADRs: 0004 (files as truth), 0025 (skills as thin wrappers over CLI and MCP), 0027 (skills installed only when the engine provides their commands), 0047 (candidate state in SQLite).
* Design section 17, answer 8.
* Revisit: after the first run on real episodes (PRD-053 Q5), if no candidate reaches the approval step.
