---
status: accepted
date: 2026-11-27
deciders: [Mesut]
---

# 0008: The desktop app is built after the chat path is complete

## Context and Problem Statement

The design gives humona three surfaces: the CLI, the MCP server and skills for an AI chat, and an
optional desktop control panel. The order in which the app and the chat path are built decides what
users can do first and what the phases depend on. The first milestone is "full use from chat" (design
section 17, answer 14), and the app is phase P6 (PRD-080).

## Decision Drivers

* The app is optional; everything works from a terminal or an AI chat (design principle 3).
* The app never has a feature that the CLI or MCP lacks (design principle 3).
* The first milestone is P2, full use from chat (design section 17, answer 14).
* Quality before date: no release date is set (design section 17, answer 14).

## Considered Options

* Option 1: Build the app in P6, after the CLI, MCP and skills are complete in P2 and the later phases.
* Option 2: Build the app first, then the CLI and MCP on top of it.
* Option 3: Never build an app.

## Decision Outcome

Chosen option: "Option 1: app in P6, after the chat path", because it keeps every feature testable
headless first, matches the stated first milestone, and prevents the app from becoming the only place
a feature exists. Option 2 would make the app the owner of the logic. Option 3 drops a goal the design
states (approvals, diffs and the Soul editor in a GUI).

### Consequences

* Good: every feature has a CLI and MCP test before any GUI exists.
* Good: the parity rule can be audited: each app action maps to an API call that the CLI or MCP also
  exposes.
* Bad: users who want a GUI wait until P6 (phase P6 starts only after P5 is audited PASS).
* Bad: the app's parity list must be kept current in every later PRD that adds a feature.

### Confirmation

* Checked by: PRD-080 acceptance criteria (parity table, each app action linked to its CLI or MCP
  command) and the phase 6 audit (`docs/audit/phase-6.md`), which checks the parity table line by line.

## Pros and Cons of the Options

### Option 1: App after the chat path

* Good, because the logic is tested before the GUI depends on it.
* Good, because the first milestone is reached sooner.
* Bad, because GUI users wait longer.

### Option 2: App first

* Good, because users see something early.
* Bad, because features tend to live in the app, which breaks principle 3.

### Option 3: No app

* Good, because nothing extra is built, signed or audited.
* Bad, because approvals, diffs and the Soul editor are stated goals.

## More Information

* Related: PRD-080, PRD-022, PRD-023, PRD-024; design principle 3, sections 5, 14, 17 (answer 11).
* Revisit: before P6 starts, if the chat path is complete and a GUI need is measured.
