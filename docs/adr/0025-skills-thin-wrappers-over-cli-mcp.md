---
status: accepted
date: 2026-11-30
deciders: [Mesut]
---

# 0025: Skills and slash commands are thin wrappers over CLI/MCP

## Context and Problem Statement

humona 4.0 ships Claude Code skills (`skills/`) and slash commands (`commands/`) so that the AI can
run the brain from a chat (PRD-024). A skill is written as prose, and the question is where the
behaviour lives: in the procedure text, in scripts shipped beside the skill, or in the CLI and MCP
tools that the skill calls. The choice decides whether behaviour can be tested without a model and
whether the same behaviour is available in every harness. The same rule must hold for the three
surfaces of design section 6 (CLI, MCP tool, skill), which must stay equal.

## Decision Drivers

* Behaviour must be testable with the fixture vault and no model (PRD-024 T-024-19, T-024-20).
* The same behaviour must be reachable from the CLI, MCP and every harness (design principle 3 and
  section 6: three equal surfaces).
* Every skill and command must be listable from `humona commands --json` so that the install set can
  be checked (PRD-024 R-024-5, T-024-23).
* Tool definitions cost tokens in every request, so the skill layer must stay small (PRD-024 9.7).
* Skills must not carry executable code that a note or a fetched page could influence.

## Considered Options

* Option 1: Thin skills. A skill is a prose procedure with the exact `humona` command lines it runs;
  the CLI or MCP tool does the work and returns JSON.
* Option 2: Fat skills. Logic lives in Python or shell files under `skills/` and the procedure calls
  them.
* Option 3: MCP server registered in every session, with the skills calling its tools.

## Decision Outcome

Chosen option: "Option 1: Thin skills", because it keeps all behaviour in the engine where the test
suite can run it without a model, gives every harness the same behaviour through the same commands,
and keeps the skill files free of executable code (PRD-024 9.1, 9.7).

### Consequences

* Good: behaviour is tested by running the command on a fixture vault (T-024-19, T-024-20); the
  skill text is checked by a lint (T-024-2, T-024-3).
* Good: a skill that is not present in one harness does not change the behaviour of the command.
* Good: no executable file is shipped under `skills/` or `commands/`, which removes a class of
  injection and portability problems (T-024-3, T-024-4).
* Bad: the procedure text and the CLI must be kept in step; a renamed command breaks a skill until
  the lint catches it (T-024-7, T-024-23).
* Bad: a skill can only do what a command exposes, so a new workflow needs a command first.

### Confirmation

* Checked by: T-024-3 (skill files hold only `humona` command lines and JSON, no executables),
  T-024-4 (mutation: an added `helper.py` fails the lint), T-024-7 (every install-set skill maps to
  commands of the P2 binary), T-024-23 (every command named in a skill appears in `docs/spec/cli.md`
  and in `humona commands --json`).

## Pros and Cons of the Options

### Option 1: Thin skills

* Good, because behaviour is testable without a model and identical across harnesses.
* Good, because skills stay short and carry no code.
* Bad, because every new workflow needs a command in the engine before a skill can use it.

### Option 2: Fat skills

* Good, because a skill can be changed without a new binary.
* Bad, because behaviour cannot be tested without a model, and it differs between harnesses (PRD-024
  9.7).
* Bad, because it ships executable files inside a directory that notes and fetched content can steer
  the assistant towards.

### Option 3: MCP server registered in every session

* Good, because one protocol serves every MCP client.
* Bad, because tool definitions are sent with every request, which costs tokens while idle (PRD-024
  9.7, the 3.x `cmd_mcp` rationale).
* Bad, because the CLI covers the same commands with no idle cost. MCP remains a separate surface
  (ADR 0005), not a dependency of the skills.

## More Information

* Related: PRD-024 (sections 9.1, 9.7, 10); PRD-023 (MCP surface); design sections 3 and 6.
* Revisit: if a harness can only run skills and not the CLI, reconsider the MCP option for that
  harness only.
