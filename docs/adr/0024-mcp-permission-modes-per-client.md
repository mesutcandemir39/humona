---
status: accepted
date: 2026-11-30
deciders: [Mesut]
---

# 0024: MCP permission modes per client (P2 minimal)

## Context and Problem Statement

The 3.x MCP `remember` tool has no permission level. Any client that can call it can write any note, and
there is no per-client mode, no audit row and no secret check on that path (PRD-023 section 2, `mcp_call`).
In 4.0 several clients (Claude Code, Codex CLI, Gemini CLI, Cursor, VS Code and others) can connect through
the MCP server (PRD-023). Some are trusted to write, some should only read, and some should only propose
changes that the user accepts. The permission has to belong to the client profile set by the user, not to
the call, and the modes have to be enforced in P2, while the full permission model (PRD-071) is in P3. The
minimum enforced in P2 is therefore decided here; Mesut confirmed it on 2026-11-30 (PRD-023 Q1).

## Decision Drivers

* A client with read access must not write a note, and a client in propose mode must not write directly (PRD-023 section 12).
* The mode is set by the user in configuration, so a client cannot raise its own permission by a request flag (PRD-023 section 9.6).
* An unknown client gets the least permission (`read`).
* Operations that approve, merge, delete, install or change configuration are never callable through MCP (PRD-023 R-023-12).
* The P2 minimum must be enforceable without the full audit viewer, which is P3 (PRD-071).

## Considered Options

* Option 1: Three modes per client profile, `read`, `write` and `propose`, checked in the tool registry before
  each call, with a minimal proposal queue in P2.
* Option 2: Permission per call, as a flag in each request.
* Option 3: `read` mode only in P2, with write and propose deferred to P3.

## Decision Outcome

Chosen option: "Option 1: three modes per client profile, checked in the registry", because the client cannot
choose its own mode, the least-privilege default covers unknown clients, and the propose mode gives a useful
write path for clients the user does not fully trust. Option 2 lets the client pick its permission, which is
the flaw the profile model removes. Option 3 is the fallback if the P2 mode engine cannot be moved from
PRD-071 (PRD-023 Q1 option b); it is not the proposed path, because the propose path is what makes write
useful to MCP clients in P2.

The minimal proposal queue in P2 (write tools become proposals that the CLI accepts) and the moved mode engine
were confirmed by Mesut on 2026-11-30 (PRD-023 Q1, PRD-022 Q2). The audit viewer and the full policy stay in PRD-071 (P3).

### Consequences

* Good: a read client calling `remember` gets `permission_denied` and no file changes (T-023-11).
* Good: propose mode writes no vault file; the note exists only after the user accepts the proposal (T-023-12, T-023-29).
* Good: approval-only operations are absent from the registry in every mode, so a bug in the mode check cannot expose them (T-023-13).
* Good: an unknown client is `read` by default (T-023-11).
* Bad: the mode engine and a proposal queue move into P2 from PRD-071, which enlarges P2 (PRD-023 Q1, PRD-022 Q2).
* Bad: the propose mode relies on the user accepting proposals; a proposal left unreviewed stays in the state directory for 30 days (PRD-023 section 12).
* Bad: a model may still follow text in note data even with the mode check; the residual risk is recorded in PRD-023 section 15 and is not removed by this ADR.

### Confirmation

* Checked by: T-023-11 (read client denied, unknown client is read), T-023-12 (propose mode returns `proposed`
  and leaves vault hashes unchanged), T-023-13 (`soul accept`, `forget`, `merge`, skill install and config change
  absent from `tools/list` in every mode and give -32601 by name), T-023-29 (a stale proposal is not applied on accept),
  T-023-33 (propose-mode `remember` latency budget).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. All questions this ADR depends on are decided; Mesut accepted it on 2026-11-30.

* PRD-023 Q1: decided: (a) the mode engine and a minimal proposal queue ship in P2; the full policy file and audit viewer stay in PRD-071.
* PRD-022 Q2: decided: (a) the mode engine moves into P2; the audit log and viewer stay in P3 (PRD-071).

## Pros and Cons of the Options

### Option 1: Three modes per client profile

* Good, because the user sets the mode in configuration, not the client.
* Good, because the least-privilege default and the absent-operations rule limit the damage of a bug.
* Bad, because the mode engine and proposal queue must be built in P2, before the full permission model.

### Option 2: Permission per call

* Good, because each request is explicit about what it does.
* Bad, because the client sets the flag, so a client can always ask for more than it should have.

### Option 3: Read mode only in P2

* Good, because it is the smallest P2 change and has no write path to secure.
* Bad, because no MCP client can save a note in P2, which removes the main use of the server for clients without hooks.

## More Information

* Related: PRD-023 (sections 9.3, 12, 15, Q1), PRD-022 (Q2, R-022-8), PRD-071 (permissions and audit, P3), ADR 0034 and ADR 0036 (proposed, full permission model), ADR 0023.
* Revisit: when PRD-023 Q1 and PRD-022 Q2 are decided; revisit before PRD-071 is drafted.
