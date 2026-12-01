---
status: proposed
date: 2026-11-27
deciders: [Mesut]
---

# 0023: MCP default toolset and byte budget

## Context and Problem Statement

The 3.x MCP server exposes four tools (`search`, `recall`, `facts`, `remember`) over stdio and is not
registered by default, because every registered tool definition is sent in every request (PRD-023
section 2, ADR 0005). Without a default registration, no MCP client has memory unless the user wires it by
hand. The 4.0 server (PRD-023, hosted by humonad) must give a client without hooks enough to find, read,
write and recall, while keeping the `tools/list` cost small. The default toolset and its size limit are
decided here. The size limit is measured in bytes of the serialized `tools/list` result, because bytes are
deterministic in CI and need no tokenizer.

## Decision Drivers

* The default `tools/list` must stay under a fixed byte budget so that registering it is cheap for every request.
* A client without hooks needs find, read, write and a recall for a prompt.
* The budget must be checkable in CI with no tokenizer dependency (PRD-023 section 9.2, T-023-8).
* Each tool must be in the single registry that also produces `docs/spec/mcp.md` and the golden snapshot (T-023-7, T-023-24).
* Operations that approve or delete must not appear in any toolset (PRD-023 R-023-12, ADR 0024).

## Considered Options

* Option 1: A five-tool default (`search`, `recall`, `remember`, `working`, `context`) and an extended set of
  six tools, with a 6,000-byte default budget and a 16,000-byte extended budget.
* Option 2: Register every tool by default.
* Option 3: One tool per CLI command (40-plus tools).

## Decision Outcome

Chosen option: "Option 1: five-tool default with an extended set and a byte budget", because it gives a
client without hooks the four capabilities it needs, keeps the default `tools/list` within 6,000 bytes,
and leaves the other needs (board, soul, agents, history, episode) to an opt-in extended set. The 3.x
`facts` tool becomes a resource. Option 2 is the reason 3.x kept MCP off. Option 3 is far over budget,
and most CLI commands are not useful to a model.

The 6,000-byte figure is a proposal; its mapping to tokens (about 1,500 tokens) is checked once at P1
with a tokenizer. Whether `humona mcp tools` also reports a token count (PRD-023 Q3) is still open, and the
extended toolset contents (PRD-023 Q5) were decided as proposed on 2026-11-30.

### Consequences

* Good: a client without hooks gets find, read, write and recall with one registration (PRD-023 section 9.2).
* Good: the byte budget is a test, so a description that grows past the limit fails CI (T-023-8).
* Good: the golden snapshot of both toolsets makes any tool change explicit (T-023-7, `--update --prd 023`).
* Good: `context` calls the same `select` function as `humona hint`, so the MCP client and the hook recall the same notes (T-023-17).
* Bad: a client that needs board, soul or agent operations must enable the extended set, which costs its larger budget.
* Bad: bytes are not tokens; the 1,500-token mapping is a proposal until the P1 tokenizer check.
* Bad: the 60-word limit on each description (T-023-8) may force shorter tool descriptions than some clients want.

### Confirmation

* Checked by: T-023-6 (default names are exactly the five tools; `facts` only in extended), T-023-7 (golden
  snapshot of both toolsets), T-023-8 (serialized default and extended sizes against 6,000 and 16,000 bytes;
  description over 60 words fails), T-023-9 (every tool has schemas and four annotations), T-023-17 and
  T-023-18 (recall parity of `context` and `search` with the CLI).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. Questions still open keep this ADR proposed.

* PRD-023 Q3: still open (waits for a measurement, a spike or a phase start).
* PRD-023 Q5: decided: the proposed extended toolset.

## Pros and Cons of the Options

### Option 1: Five-tool default, extended set, byte budget

* Good, because the default is small enough to register.
* Good, because one registry produces the list, the budget check, the CLI listing and the spec document.
* Bad, because two toolsets are a second thing to document and test.

### Option 2: Register every tool

* Good, because every capability is always visible to the client.
* Bad, because every request carries every schema, which is why 3.x kept MCP off.

### Option 3: One tool per CLI command

* Good, because the mapping to the CLI is direct.
* Bad, because 40-plus tools exceed the budget several times over, and most commands are not useful to a model.

## More Information

* Related: PRD-023 (sections 9.2, 9.4, 10, Q3, Q5), ADR 0005, ADR 0013 (tokenizer), ADR 0024.
* Revisit: after the P1 tokenizer check of the 6,000-byte mapping, and before P2 starts (PRD-023 Q5).
