---
status: accepted
date: 2026-11-27
deciders: [Mesut]
---

# 0006: Apache-2.0 for humona 4.0; 3.x stays MIT

## Context and Problem Statement

humona 3.0.1 is released under MIT (`LICENSE`, `pyproject.toml`). The 4.0 design is an open-source
core with a paid encrypted cloud and team tier later (design section 17, answers 2 and 3). The licence
of the 4.0 code must be chosen before the first 4.0 code is written. The current copyright holder is
Mesut alone, so Mesut can choose the licence of new code and can relicense the existing code.

## Decision Drivers

* Open core with a paid hosted tier later (design section 17, answer 2).
* An explicit patent grant for users and companies that depend on the core.
* Existing 3.x releases remain MIT; a licence change does not reach already published code.
* Mesut is the sole copyright holder today, which keeps relicensing possible.

## Considered Options

* Option 1: Apache-2.0 for 4.0; 3.x stays MIT.
* Option 2: MIT for 4.0 as well.
* Option 3: AGPL-3.0 for 4.0.

## Decision Outcome

Chosen option: "Option 1: Apache-2.0 for 4.0, 3.x stays MIT", because it is permissive for users and
companies, includes an explicit patent grant that MIT lacks, and does not stop a paid hosted tier.
Option 2 is the simplest but gives no patent grant. Option 3 keeps the code open to hosted
competitors only under copyleft, which the open-core plan does not need. The decision of 2026-11-27
is recorded in design section 17 (answer 3) and in PRD-000 Q5.

### Consequences

* Good: explicit patent grant and a permissive licence for the core.
* Good: the 3.x MIT releases stay as they are, and the 4.0 tree carries its own `LICENSE`.
* Bad: once an outside contribution is merged, Mesut is no longer the sole copyright holder, and a
  later relicensing needs the contributor's consent. A contribution policy (a CLA or a DCO) must be
  decided before the first external merge. That decision is not made by this ADR.
* Bad: two licences are in the public repository history (MIT for 3.x, Apache-2.0 for 4.0), which
  must be explained in the README and the release notes.

### Confirmation

* Checked by: the phase 7 audit (`docs/audit/phase-7.md`) checks that the 4.0 tree's `LICENSE` is
  the Apache-2.0 text and that the 3.x tag keeps its MIT `LICENSE`. The release checklist
  (`docs/release.md`, step 4 and the release audit) records the licence in the changelog.

## Pros and Cons of the Options

### Option 1: Apache-2.0 for 4.0

* Good, because it adds an explicit patent grant and is permissive.
* Good, because it does not restrict a paid hosted tier.
* Bad, because the contribution policy must be decided before external contributions.

### Option 2: MIT for 4.0

* Good, because it is short and already used for 3.x.
* Bad, because it has no explicit patent grant.

### Option 3: AGPL-3.0 for 4.0

* Good, because it keeps hosted modifications open.
* Bad, because it does not fit an open-core model with a paid hosted tier and deters some companies.

## More Information

* Related: PRD-091 (distribution), PRD-090 (migration); design section 17 answers 2 and 3; PRD-000 Q5.
* Revisit: before the first external contribution is merged (contribution policy).
