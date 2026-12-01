---
status: accepted
date: 2026-11-30
deciders: [Mesut]
---

# 0036: Policy file format (TOML) and approved-copy enforcement

## Context and Problem Statement

The permission model of ADR 0034 needs a policy file that the user can read and edit, that lives in the
vault so it syncs with the notes, and that an agent cannot silently change. PRD-071 section 9.2 sketches
the file, and R-071-11 to R-071-14 require a schema version, a local narrowing file, fail-closed parsing,
an approved copy in the state directory and a terminal-only `policy set`. The threat model (TH-10) says a
harness's own file tools can write `memory/.humona/policy.toml` directly, so a change in the vault file
alone must not change any decision. The format and the enforcement rule have to be fixed together.

## Decision Drivers

* Human-editable, with comments, and a parser that is stable in the Rust core (ADR 0001).
* No parser hazards that could run code or create objects from a tag (PRD-010 R-010-3 rejects YAML tags).
* A vault file that changes outside `humona policy set` must not change enforcement (TH-10, R-071-13).
* A parse error must fail closed for every non-`user` principal (R-071-11, R-071-28).
* A new machine with no approved text must start from the safe default, not from an unreviewed file (R-071-13).

## Considered Options

* Option 1: TOML file `memory/.humona/policy.toml` with `schema = 1`, enforced from an approved copy in the state directory, with the SHA-256 of the approved text recorded.
* Option 2: YAML file in the same location, with the same approved-copy rule.
* Option 3: TOML file enforced directly from the vault file, with no approved copy.

## Decision Outcome

Chosen option: "Option 1: TOML with an approved copy", because TOML has comments and no tag syntax, its
parser is stable in the Rust core, and the approved copy makes a change outside `humona policy set`
visible and inert until the user approves it (`policy approve`). Option 2 is rejected because YAML tags
are the hazard PRD-010 R-010-3 already excludes from the vault. Option 3 is rejected because any harness
file tool that can write the vault could change the policy, which is the escalation of TH-10.

Enforcement uses the approved text. When the vault file differs, the approved text stays in force, an
`out_of_band` row is written (R-071-17), and `humona policy show` reports the diff. `policy.local.toml` is
git-ignored, never synced, and may only narrow grants (R-071-11). The harness permission rules of PRD-024
and PRD-030 are recommended to deny writes to `memory/.humona/`, and the installer states this.

### Consequences

* Good: a harness file write to the policy cannot escalate rights; the change is an audit row and a diff, not an effect (TH-10, T-071-13).
* Good: rolling back the vault file restores the approved hash without a new approval (T-071-33).
* Good: a malformed file leaves every non-`user` principal at `none` and `policy show` names the error (T-071-11).
* Good: the default policy is a golden fixture, so the safe defaults cannot drift silently (T-071-12).
* Bad: the policy exists in two copies (vault and approved copy). A user who edits the vault file by hand sees no effect until `policy approve`, which can surprise them.
* Bad: the approved text lives in the state directory, so a new machine needs an explicit approval before the user's own policy applies.
* Bad: TOML is less familiar to some users than YAML.

### Confirmation

* Checked by: T-071-11 (a malformed `policy.toml` leaves non-`user` principals at `none`;
  `policy.local.toml` cannot widen a grant), T-071-12 (default policy golden file), T-071-13 (an
  out-of-band edit changes no decision until `policy approve`) and T-071-14 (`policy set` only from the
  terminal, with one audit row; no MCP, proxy or hook path can change the policy).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. All questions this ADR depends on are decided; Mesut accepted it on 2026-11-30.

* PRD-071 Q3: decided: the option PRD-071 proposes (see its section 16).

## Pros and Cons of the Options

### Option 1: TOML with an approved copy

* Good, because comments and a flat table layout suit the principal and destination sections of PRD-071 section 9.2.
* Good, because the approved copy is the only thing enforcement reads, so a vault edit is inert until approved.
* Bad, because two copies must be kept consistent by the CLI, and that logic must be tested (T-071-13, T-071-33).

### Option 2: YAML with an approved copy

* Good, because many users know YAML.
* Bad, because YAML tags and implicit type rules are the hazard that PRD-010 R-010-3 excludes.
* Bad, because the parser choice in the Rust core is less settled than TOML's.

### Option 3: TOML enforced from the vault file

* Good, because there is one copy and no approval step.
* Bad, because any agent or tool with file write access can change the policy and take effect at once (PRD-071 TH-10).

## More Information

* Related: PRD-071 (sections 6 R-071-11 to R-071-14, 9.2, 12.2 TH-10, 10 T-071-11 to T-071-14, T-071-33); ADR 0034 (the model the file expresses); ADR 0035 (policy changes are audit rows); PRD-010 R-010-3 (no YAML tags); PRD-024 and PRD-030 (harness rules that deny writes to `memory/.humona/`).
* Measured: none. The policy file is not yet written; the default file is a golden fixture to be produced at P3.
* Revisit: when open question Q3 of PRD-071 changes the approved-copy location, or if a second approval channel is added that is not the terminal.
