---
status: proposed               # proposed | accepted | rejected | deprecated | superseded by ADR-NNNN
date: YYYY-MM-DD               # date the status last changed
deciders: []                   # people who decided (MADR 4.0 calls this key decision-makers)
---
<!--
HOW TO USE THIS TEMPLATE (MADR 4.0 structure)
- Copy to docs/adr/NNNN-<decision>.md, NNNN = four digits, never reused. Numbers follow the order
  of the decision list in design section 18 first, then new ones in the order they are written.
- One decision per file. If a decision changes, write a new ADR and set the old one to
  "superseded by ADR-NNNN"; never rewrite an accepted decision.
- Keep it short: a reader should understand the decision in two minutes.
-->

# NNNN: <short title of the decision>

## Context and Problem Statement
<!--
Two to five sentences: the forces at play and the question to answer. Link the PRD(s) that need
the decision, using their ids (e.g. PRD-020). Include the observed facts that constrain it.
-->

## Decision Drivers
<!--
Bulleted list of the criteria that matter most, in priority order. Each driver should be something
that can be checked (a budget, a platform, a licence, a privacy rule), not a preference.
-->
- ...

## Considered Options
<!--
Every option that was seriously considered, by a short name. At least two, or the ADR says why
only one was possible.
-->
- Option 1: ...
- Option 2: ...

## Decision Outcome
<!--
State the chosen option on one line, then the reason in one or two sentences that refers to the
drivers above.
-->
Chosen option: "...", because ...

### Consequences
<!--
Good and bad consequences are both required. A decision with no bad consequence has not been
thought through. Each consequence names the PRD or test that will show it.
-->
- Good: ...
- Good: ...
- Bad: ...

### Confirmation
<!--
How compliance is checked: the test id or audit criterion that would fail if the decision were
ignored, for example a golden test, a conformance test, a deny.toml rule, or a docs-lint check.
-->
- Checked by: T-NNN-n, or audit criterion in docs/audit/

## Pros and Cons of the Options
<!--
One subsection per option from Considered Options. Repeat every option, including the chosen one.
-->
### Option 1: ...
- Good, because ...
- Neutral, because ...
- Bad, because ...

### Option 2: ...
- Good, because ...
- Bad, because ...

## More Information
<!--
Links to the PRDs, the design document section, vendor documentation, benchmarks, and the date
and evidence behind any measured number. Put the revisit trigger here if there is one, e.g.
"Revisit before P7" or "Revisit when GitHub changes runner pricing".
-->
- Related: PRD-NNN, design section NN
- Revisit: ...
