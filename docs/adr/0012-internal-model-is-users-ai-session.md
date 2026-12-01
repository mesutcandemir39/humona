---
status: accepted
date: 2026-11-27
deciders: [Mesut]
---

# 0012: The internal model is the user's current AI session by default

## Context and Problem Statement

Some internal jobs need a language model: episode summaries, dream merges, skill distillation and eval
judgement (PRD-050 to PRD-055). The design allows any model and any harness (design section 1). The
question is which model runs these jobs when the user has not configured one. The answer decides
whether a default install spends money, and where prompts go.

## Decision Drivers

* Any model and any harness, without lock-in (design principle 1).
* No extra model bill by default (design section 17, answer 7).
* Keys, when a provider is configured, are stored in the OS keychain and never logged (design section 7).
* Intel Macs without a usable GPU must still work, with a small CPU model as an option (design section 5).

## Considered Options

* Option 1: The user's current AI session (Claude Code, Codex and others) by default; a local or hosted
  model optional.
* Option 2: A local model (llama.cpp or Ollama) by default.
* Option 3: A hosted API provider, with a key set by the user, by default.

## Decision Outcome

Chosen option: "Option 1: the user's current AI session by default", because the user already pays for
that session, no second key or download is needed for a default install, and a local or hosted model
can be set later. Option 2 needs a large download and a capable machine. Option 3 adds a second bill
and a second key on day one.

### Consequences

* Good: a default install needs no extra key, download or bill.
* Good: the same adapter contract serves every harness (ADR 0005).
* Bad: internal jobs that need a model wait until a session or a configured provider is available;
  this is a design implication to be stated in PRD-050 and PRD-052.
* Bad: quality of internal jobs depends on the session's model, which the user chooses.

### Confirmation

* Checked by: PRD-050 and PRD-052 tests that with no provider configured, internal jobs call only the
  session adapter, and a `tests/security` test that the core makes no model request outside the
  configured provider. Test IDs are assigned in those PRDs.

## Pros and Cons of the Options

### Option 1: User's AI session by default

* Good, because no extra cost or key.
* Bad, because jobs wait for a session.

### Option 2: Local model by default

* Good, because prompts never leave the machine.
* Bad, because the download and hardware requirements exclude many machines.

### Option 3: Hosted API by default

* Good, because it works without a session.
* Bad, because it needs a key and a bill from the first day.

## More Information

* Related: PRD-030, PRD-050, PRD-052, PRD-055; design sections 5, 7 and 17 (answer 7).
* Note: design section 7 still says "cheapest capable by default" for the internal provider. Answer 7
  in design section 17 supersedes it. The design text should be corrected when the design is next
  edited.
* Revisit: when a local model is measured on the eval set in PRD-055.
