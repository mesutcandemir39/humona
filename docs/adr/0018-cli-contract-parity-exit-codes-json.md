---
status: accepted
date: 2026-11-30
deciders: [Mesut]
---

# 0018: CLI contract: 3.x parity, exit codes, JSON compatibility

## Context and Problem Statement

The humona CLI is a public interface: hooks, skills and user scripts call it by subcommand, flags, exit
code and JSON keys. PRD-021 (CLI parity) rebuilds it in Rust and must decide what the 4.0 contract is:
which commands and flags are kept, which exit codes exist, and how `--json` output changes. The 3.x engine
has 50 subcommands, 13 of which have legacy `--json` output and 37 of which do not. A new exit code for
conflicts (PRD-020 R-020-3) and the JSON shape for the 37 commands without legacy output are open
questions (PRD-021 Q2 and Q3, to be decided by Mesut in this ADR's review).

## Decision Drivers

* Hooks and scripts written for 3.x keep working without edits (design principle 7, parity first).
* Every exit code is documented and tested, so a script can branch on it.
* JSON keys that exist in 3.x keep their meaning and type (R-021-5).
* New JSON output must be parseable with one shape so that tools do not special-case each command.
* Secrets never appear in stdout, stderr or JSON (R-021-18).

## Considered Options

* Option 1: Full 3.x parity; exit codes 0 to 3, with 3 reserved for `CONFLICT`; legacy JSON keys kept and
  a `schema` key added to object outputs; a five-key envelope for the 37 commands without legacy JSON.
* Option 2: Full parity; exit 1 for every failure, with `error.code` as the only conflict signal.
* Option 3: A new 4.0 JSON contract for every command, with no legacy compatibility.

## Decision Outcome

Chosen option: "Option 1: full 3.x parity, exit 3 for conflicts, legacy JSON kept with a `schema` key,
envelope for the rest", because it keeps every script working (driver 1), gives a distinct exit code for
the one new failure that matters to writers (driver 2), and gives the 37 new JSON outputs one shape
(driver 3). Option 2 keeps exit codes unchanged but makes conflicts indistinguishable from other failures
without parsing JSON. Option 3 breaks the 13 legacy outputs that hooks and users already read.

The envelope for the 37 commands and exit code 3 are the proposed choices of PRD-021 (Q2 and Q3). Mesut
confirmed them on 2026-11-30.

### Consequences

* Good: 3.x scripts and hooks keep working; the hook rule (internal errors exit 0 for `sense`, `context`,
  `consolidate`, `hint`, `catchup`) is kept (R-021-3).
* Good: a writer can detect a conflict by exit code 3 without parsing output.
* Good: the envelope gives one parse path for the 37 new outputs.
* Bad: the 13 legacy outputs and the 37 envelope outputs have different shapes, which callers must know.
* Bad: a script that treats any non-zero exit as "failed" now also sees exit 3 for conflicts, as recorded in
  PRD-021 section 15.
* Bad: the CLI contract is now a compatibility promise; every change needs a golden update (R-021-13).

### Confirmation

* Checked by: T-021-1 (argparse dump equals clap dump for all 50 subcommands), T-021-2 (exit codes 0, 1, 2
  and 3), T-021-5 (legacy `--json` keys and types kept, `schema` added only to objects), T-021-6 (envelope
  for the 37 others), T-021-20 (`docs/spec/cli.md` lists every command and exit code).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. All questions this ADR depends on are decided; Mesut accepted it on 2026-11-30.

* PRD-021 Q2: decided: the option PRD-021 proposes (see its section 16).
* PRD-021 Q3: decided: the option PRD-021 proposes (see its section 16).

## Pros and Cons of the Options

### Option 1: Full parity, exit 3 for conflicts, legacy JSON kept, envelope for the rest

* Good, because existing callers keep working and the new failure is distinguishable.
* Good, because one envelope shape covers all new JSON.
* Bad, because two JSON shapes exist side by side for a time.

### Option 2: Exit 1 for every failure

* Good, because no new exit code is documented or learned.
* Bad, because a writer must parse `error.code` to tell a conflict from any other failure.

### Option 3: New JSON contract for every command

* Good, because one contract everywhere from the start.
* Bad, because the 13 legacy outputs that hooks and users read would change.

## More Information

* Related: PRD-021 (R-021-1 to R-021-6, section 7.1, section 9.1, Q2, Q3), PRD-020 (R-020-3, R-020-21),
  PRD-011 (golden tests), design principle 7.
* Revisit: after the P1 golden run, if the envelope or exit 3 causes a documented break in a real script.
