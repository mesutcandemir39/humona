---
status: accepted
date: 2026-11-30
deciders: [Mesut]
---

# 0049: Agent file source marker, overwrite rule, adapter contract

## Context and Problem Statement

PRD-061 gives each subagent one source file in the vault (`0-Soul/agents/<name>.md`) and installs it into
harness directories outside the vault, such as `~/.claude/agents/`. The installed file is a copy that a
person may also edit by hand, and a harness file with the same name may already exist and belong to the user.
The sync must therefore decide when it may overwrite a file, how a reader can tell that a file came from humona,
and how each harness other than Claude Code is written. The project-install approval rule (PRD-061 Q1:
`--approve` for both `agent new` and `agent sync`) and the subagent identity (Q2: launcher environment, else a
per-agent MCP server entry) were decided on 2026-11-30.

## Decision Drivers

* Never overwrite a file that humona did not write (a hand-written agent file is user data).
* Drift between the source and the installed copy must be detectable by `humona doctor` (PRD-061 R-061-8).
* The body of the agent is the character and must reach the harness byte-identical (PRD-061 R-061-2).
* Writes outside the vault need approval (PRD-071), and a failed write must not leave a partial state.
* Adding a harness must not change the core: each harness is a separate adapter (PRD-032, PRD-030).

## Considered Options

* Option 1: Source of record in the vault, one marker line in each installed file carrying the source name and the
  SHA-256 of the source at sync time. Sync overwrites only a file with a marker, or no file. Each harness is an adapter.
* Option 2: Overwrite the installed file on every sync, with no marker.
* Option 3: Keep the installed file as the source and copy changes back into the vault.
* Option 4: Install agents as symbolic links to the source in the vault.

## Decision Outcome

Chosen option: "Option 1: source in the vault with a marker and an adapter per harness", because it is the only option
that protects hand-written files, gives `doctor` an exact hash to compare, and keeps the body unchanged. The source stays
the single place to edit and fork (PRD-061 section 9.5).

The rules are these. The source file is authoritative and the marker is the only line humona adds to the installed file.
`sync` writes a file only when the target is absent or carries a marker; a target without a marker is a conflict, reported
with exit 1, and it is never overwritten. An agent's targets are all written or none are (PRD-061 R-061-3). Each harness other
than Claude Code declares its target path and mapping in an adapter (PRD-032). A harness without an adapter is listed in the
README as `not installed: no adapter`; it is never skipped silently. Every target path is built only after the name has been
validated and the containment check has passed.

### Consequences

* Good: a hand-written agent file with the same name is never lost; the conflict is reported (T-061-5).
* Good: `humona doctor` detects a hand-edited installed file, a missing installed file and a marker of a removed source (T-061-8).
* Good: the body is byte-identical in every harness that has an adapter (T-061-2, T-061-6).
* Good: a failed second write removes the first, so a sync never leaves one target without the other (T-061-3).
* Bad: a hand-edited installed file that still carries the marker is overwritten by the next sync, so the edit is lost unless
  it is moved into the source; the README must say so.
* Bad: each new harness needs its own adapter and golden file, which is maintenance work per harness.
* Bad: the exact marker syntax is not fixed here; it must be written into the adapter contract before P5 starts (PRD-061 Q2 may
  also change what identity line the body carries).

### Confirmation

* Checked by: T-061-5 (marker rule, conflict exit 1), T-061-2 and T-061-6 (byte-identical body, adapter goldens), T-061-3
  (all-or-nothing writes), T-061-8 (doctor drift FAIL lines), T-061-4 and T-061-15 (path containment and install paths),
  and T-061-13 (approval for `agent_sync` over MCP).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. All questions this ADR depends on are decided; Mesut accepted it on 2026-11-30.

* PRD-061 Q1: decided: yes, `--approve` for both.
* PRD-061 Q2: decided: layered: the launcher environment where possible (PRD-062), else a per-agent MCP server entry (PRD-023); an identity line in the body is never trusted for writes.
* PRD-061 Q3: decided: the option PRD-061 proposes (see its section 16).

## Pros and Cons of the Options

### Option 1: Source in the vault, marker, adapter per harness

* Good, because it protects user files and detects drift exactly.
* Good, because the source is the one place to edit and fork.
* Bad, because the marker is one extra line in every installed file.

### Option 2: Overwrite the installed file on every sync

* Good, because it is the simplest rule and needs no marker.
* Bad, because it destroys a hand-written agent file with the same name.
* Bad, because `doctor` cannot tell a stale copy from a user edit.

### Option 3: Copy installed edits back into the vault

* Good, because edits made in the harness are kept.
* Bad, because two sources of truth exist and the vault can be changed by a file the harness wrote, which breaks ADR 0004.
* Bad, because a body edited in the harness could carry an instruction into the vault without review.

### Option 4: Symbolic links to the source

* Good, because there is no copy to drift.
* Bad, because some harnesses do not read symbolic links, and on Windows creating them needs elevated rights or developer mode.
* Bad, because the frontmatter that the harness needs cannot be added without changing the source.

## More Information

* Related: PRD-061 (source), PRD-060 (secret and English rules), PRD-062 (run identity), PRD-071 (approval), PRD-032
  (adapter model), PRD-030 (harness adapters); ADR 0004 (files as truth), ADR 0005 (MCP surface), ADR 0010 (English).
* Open, which makes this ADR proposed: PRD-061 Q1 (does a project-scope install need `--approve`), Q2 (how a subagent
  identifies itself to humona when the harness cannot set environment variables per agent), Q3 (`tone` as free text or a
  closed list). Decided by Mesut.
* Revisit: before P5 starts, once PRD-032 fixes the rendering contract and PRD-061 Q1 and Q2 are decided.
