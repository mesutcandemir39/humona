---
status: accepted
date: 2026-11-27
deciders: [Mesut]
---

# 0005: MCP as the universal surface next to the CLI and skills

## Context and Problem Statement

humona must work with Claude Code, Codex CLI, Gemini CLI, Cursor, VS Code, herdr and plain APIs
(design section 1). Each harness has its own hook or plugin API, and those change without notice
(design section 16). The design needs one surface that any client can call. The choice affects
PRD-023 (MCP server), PRD-024 (Claude Code skills and slash commands), PRD-030 (harness adapters) and
PRD-032 (instruction-file rendering).

## Decision Drivers

* Any MCP client can use the memory without a harness-specific adapter (design principle 1).
* Every feature has three equal surfaces: CLI command, MCP tool and skill (design section 6).
* A registered MCP server costs tool-definition tokens in every request. In 3.x the MCP server is
  therefore not registered by default (ROADMAP, "What stays out").
* The server stays local: stdio and a local HTTP port only.

## Considered Options

* Option 1: An MCP server inside `humonad`, next to the CLI and the skills.
* Option 2: A separate plugin per harness, with no shared protocol.
* Option 3: A proprietary local HTTP API only.

## Decision Outcome

Chosen option: "Option 1: MCP server next to the CLI and skills", because it is the one protocol that
the clients in scope already speak, so one implementation reaches all of them. Option 2 multiplies the
work per harness and breaks when a harness changes. Option 3 is open but needs every client to learn a
new protocol. Hooks stay the fast path for Claude Code; MCP is the fallback and the portable surface.

### Consequences

* Good: a second MCP client gets the same recall results as the Claude Code hooks (conformance test).
* Good: adapters stay thin; a harness change breaks an adapter, not the memory.
* Bad: each registered MCP server adds tool definitions to every request, so the tool list must stay
  small. PRD-023 sets the size budget; the number is not yet chosen.
* Bad: MCP specification revisions must be tracked (ADR 0013 pins the SDK version).

### Confirmation

* Checked by: PRD-023 conformance test: the same eval prompts give the same recalled notes through the
  Claude Code hooks, a second MCP client and the memory proxy (design section 7, verify line),
  `tests/conformance`. Test IDs are assigned in PRD-023.

## Pros and Cons of the Options

### Option 1: MCP server next to the CLI and skills

* Good, because one protocol covers every MCP-capable client.
* Good, because the CLI costs nothing until it is called, and MCP is registered only when chosen.
* Bad, because registered tools cost tokens in every request.

### Option 2: Plugin per harness

* Good, because each plugin can use the harness's richest API.
* Bad, because the work and the breakage are multiplied by the number of harnesses.

### Option 3: Proprietary HTTP API only

* Good, because it is simple to version and document.
* Bad, because no existing client speaks it, so each one needs an adapter.

## More Information

* Related: PRD-023, PRD-024, PRD-030, PRD-032; design principle 1 and sections 6, 7, 16.
* Revisit: if the tool-list size or token cost measured in PRD-023 is too high for the default.
