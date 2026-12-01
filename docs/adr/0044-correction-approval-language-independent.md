---
status: proposed
date: 2026-11-27
deciders: [Mesut]
---

# 0044: Correction candidates never saved without approval; language-independent detection

## Context and Problem Statement

PRD-051 detects when the user corrects the assistant right after an action, and it must work across
languages. A word list fails on inflected languages and on scripts without spaces, and it needs a new list
for every language the user adds. A detected correction could also become a memory: a feedback note in the
vault that the search index would then see. The autonomy rule of design section 17 (answer 8) says new memories
and new skills always need approval. This ADR records two linked choices: detection uses features that do not
depend on a language, with an extensible lexicon for extra precision, and a candidate is saved only after the
user approves it.

## Decision Drivers

* A new memory needs the user's approval (design section 17, answer 8; R-051-6).
* Hook budget: detection adds at most 2 ms p95 to the prompt hook (T-051-14).
* Detection works in languages without a lexicon, including scripts with no spaces (F3, F4; T-051-2, T-051-18).
* Privacy: at most 80 characters of quote, masked secrets, no assistant text read by the detector (R-051-3, PRD-051 section 12).

## Considered Options

* Option 1: Write candidates straight into the vault as draft feedback notes.
* Option 2: Detection by a per-language word list only.
* Option 3: Model classification inside the prompt hook.
* Option 4: Feature-based detection with an extensible lexicon; candidates kept in the state store and saved only after approval (chosen).

## Decision Outcome

Chosen option: "Option 4: feature-based detection, approval before save", because it meets the approval rule
(driver 1), works without a lexicon at lower recall that is reported per language (driver 3), and stays inside
the hook budget (driver 2). Option 1 lets drafts reach the search index before anyone has approved them. Option 2
fails on the languages the driver names. Option 3 breaks the hook budget and implies a model call the user did
not configure (ADR 0012).

### Consequences

* Good: no feedback note exists without `humona corrections accept --rule`; the vault diff of an accept is exactly one file (T-051-8).
* Good: a new language is a data file under `corrections/lexicon/`, with no code change (T-051-4).
* Good: a neutral session of 40 prompts yields zero candidates (T-051-3), so the detector does not flood review.
* Bad: recall is lower in languages without a lexicon. This is the highest-likelihood risk in PRD-051 section 15, and it is reported per language (R-051-13).
* Bad: the candidate queue is a review task for the user. It is capped at five candidates per session and deduplicated (T-051-12).
* Bad: the weights and the threshold of 3 are proposals until the labelled set tunes them (PRD-051 section 9.2).

### Confirmation

* Checked by: T-051-3 (neutral session, zero candidates), T-051-8 (accept without `--rule` exits 2; accept with it
  changes one vault file), T-051-2 (lexicon removed, F3 and F4 cases still produce candidates), T-051-4 (lexicon file
  adds a language without code change), T-051-16 (candidate rows and lexicon overrides never appear under the vault),
  T-051-19 (no prior assistant action gives no candidate; the detector reads only user prompts).
* Per-language precision and recall with denominators: T-051-5.

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. Questions still open keep this ADR proposed.

* PRD-051 Q1: decided: the option PRD-051 proposes (see its section 16).
* PRD-051 Q2: decided: (a) lexicon and features only in 4.0-beta.
* PRD-051 Q3: still open (waits for a measurement, a spike or a phase start).
* PRD-051 Q4: decided: (a) `feedback` is documented as a kind value in PRD-010.

## Pros and Cons of the Options

### Option 1: Draft feedback notes in the vault

* Good, because the user sees the candidate in the place the memory will live.
* Bad, because drafts are visible to search before approval, and approval is the autonomy rule.

### Option 2: Word list only

* Good, because it is simple and precise where the list covers a language.
* Bad, because it fails on inflected languages and on scripts without spaces, and it needs a list for each new language.

### Option 3: Model classification in the hook

* Good, because a model can judge meaning in any language.
* Bad, because it breaks the 2 ms hook budget and ADR 0012 (no implicit model), and it sends prompt text to a model.

### Option 4: Feature-based detection, approval before save (chosen)

* Good, because features F3 and F4 work on any script, and the lexicon adds precision where it exists.
* Good, because nothing is saved before approval.
* Bad, because recall depends on the lexicon for some languages, and the review step costs the user a few seconds.

## More Information

* Related: PRD-051 (correction capture), PRD-050 (utility; `corrected` events), PRD-071 (audit of accept), ADR 0012.
* Design section 17, answer 8.
* Revisit: after 30 days of real use (PRD-051 Q3), if candidate volume or recall per language needs a threshold change.
