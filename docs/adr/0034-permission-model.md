---
status: accepted
date: 2026-11-30
deciders: [Mesut]
---

# 0034: Permission model: principals, modes, operation classes, secret rule

## Context and Problem Statement

In 4.0 several surfaces can read and write the vault: the CLI, the MCP server (PRD-023), the memory
proxy (PRD-031), the hook adapters (PRD-030), subagents (PRD-061, PRD-062), sync (PRD-040) and the
instruction-file renderer (PRD-032). Each of them acts for a different caller and is exposed to
different risks, for example prompt injection from recalled notes or a malicious MCP client. The
3.x engine has one trust level: whatever runs as the user can do everything. PRD-071 needs one
decision function that every boundary calls, with a defined set of principals, permission modes and
operation classes, and a rule for content that must never leave the machine. The model must be fixed
before the policy format (ADR 0036) and the audit log (ADR 0035) can be designed, and before the MCP
tool list (PRD-023) is written.

## Decision Drivers

* A principal's rights come from a policy outside the notes, so note text cannot grant itself rights (PRD-071 TH-1, R-071-22).
* Every boundary (MCP, proxy, hooks, agents, sync, renderer, CLI) must reach the same decision (R-071-10).
* Safe defaults: a vault with no policy file must be usable and must not widen access (R-071-12).
* Content classes (`public`, `project`, `private`, `secret`) are checkable by a detector, not by a preference.
* Decision cost: one decision in process under 1 ms, so the hook path stays in the 30 ms budget (R-071-29).

## Considered Options

* Option 1: Principals x scope x mode, with three operation classes and a hard secret rule (PRD-071 section 9.1).
* Option 2: Permission stored in note frontmatter, per note.
* Option 3: One global mode for all clients (for example `read` or `write` for the whole vault).
* Option 4: Allow `secret` content with a grant for a trusted local model, as a configurable exception.

## Decision Outcome

Chosen option: "Option 1: principals x scope x mode, with three operation classes and a hard secret
rule", because it is the only option that separates the user, each registered client, each agent and
the daemon, keeps the decision outside the notes, and keeps `secret` content out of every sink with no
configuration that can widen it. Option 2 lets any note grant itself rights. Option 3 cannot express the
difference between a `read` for the session's project and a `write` for the maintainer. Option 4 is
rejected because a mistaken grant costs more than the feature is worth.

The decision function is the one in PRD-071 section 9.1: approval-only operations become proposals; then
the target root check, the secret rule, the private rule, the scope check, the mode check, and the audit
write, in that order. Modes are `read`, `write` (write-safe class only) and `propose`. Operation classes
are `read`, `write-safe` and `approval-only`. An `approval-only` operation is never performed by a mode;
the policy rejects a `write` grant on it.

### Consequences

* Good: one decision function, called at each boundary, gives one place to test and one place to audit (R-071-10, T-071-10).
* Good: `secret` content is excluded from sync, proxy, MCP output, subagents and rendered files by rule, not by configuration (R-071-6, T-071-6).
* Good: a client's default rights are `read` on its own project and `propose` for remember, so a new client cannot write by default (R-071-12, T-071-12).
* Good: the principal model is shared with PRD-061 (agents) and PRD-062 (subagent grants are a subset of the parent, R-071-25, T-071-25).
* Bad: every surface needs the decision call before any change, which adds code to each adapter.
* Bad: `propose` mode adds a review step for the user; the proposal queue has a limit of 50 per principal (R-071-21, T-071-21) and is a usability cost.
* Bad: `private` content can be withheld from a model the user trusts, until the grant with `allow_private` is written (R-071-7, T-071-7).

### Confirmation

* Checked by: T-071-4 (scope comes from the registration, not the request), T-071-6 (a secret note with
  every grant at maximum reaches no sink), T-071-10 (CLI direct mode and the daemon decide the same at all
  six boundaries), T-071-12 (a fresh vault's effective policy equals the default golden file) and
  T-071-25 (subagent grants are a subset of the parent; `secret` is always denied).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. All questions this ADR depends on are decided; Mesut accepted it on 2026-11-30.

* PRD-071 Q1: decided: the option PRD-071 proposes (see its section 16).
* PRD-071 Q2: decided: the option PRD-071 proposes (see its section 16).

## Pros and Cons of the Options

### Option 1: Principals x scope x mode, with operation classes and a secret rule

* Good, because each caller gets a separate grant and the scope comes from the registration, not from the request (R-071-4, T-071-4).
* Good, because a non-user principal fails closed when the policy cannot be read (R-071-28, T-071-28).
* Neutral, because the model has more concepts (principal, scope, mode, class, destination) than a single flag.
* Bad, because every new operation must be assigned to a class before it ships.

### Option 2: Permission in note frontmatter

* Good, because it is simple to read and sits next to the note.
* Bad, because any note can grant itself write or `allow_private`; a prompt injected from a web result could do the same (PRD-071 section 9.3, TH-1).

### Option 3: One global mode for all clients

* Good, because there is one setting to understand.
* Bad, because a `read` for one project and a `write` for the maintainer cannot both be expressed; the set of safe defaults for each client cannot be stated (PRD-071 section 9.3).

### Option 4: Allow `secret` with a grant for a trusted local model

* Good, because a local model could then use the user's credentials in context for a task.
* Bad, because one mistaken grant sends secrets to a model or a log; the PRD rejects it, and it is open question Q2 only to be revisited through an ADR.

## More Information

* Related: PRD-071 (sections 6, 9.1, 9.3, 12.2 TH-1, TH-2, TH-10; open questions Q1, Q2); PRD-023, PRD-030, PRD-031, PRD-032, PRD-040, PRD-061, PRD-062; ADR 0035 (audit log), ADR 0036 (policy file).
* Measured: none. The one-decision budget (p95 under 1 ms) is a target, measured by T-071-29 on all four platforms, not yet measured.
* Revisit: when open question Q1 or Q2 of PRD-071 is decided by Mesut; a change to the `secret` rule always needs a new ADR.
