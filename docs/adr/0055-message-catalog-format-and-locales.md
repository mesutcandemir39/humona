---
status: accepted
date: 2026-11-30
deciders: [Mesut]
---

# 0055: Message catalog format and locales

## Context and Problem Statement

PRD-080 ships an English and Turkish control panel first (PRD-080 section 9.5, Q3), with English as the source
language and room for more languages later by the same rules. The panel shows plurals (counts of approvals,
lint errors and notes), parameters (names, paths, dates) and a diff summary that must read correctly in
either language. Turkish casing and word order differ from English, and the layout must hold at 30 per cent
text expansion. The catalog format, the plural and parameter syntax and the locale selection rule must be
fixed before the panel strings are written. The UI language never changes persisted content: the Soul, agent
files and the vault stay English (ADR 0010).

## Decision Drivers

* Each string is keyed by id, so translators and tests can find it without reading code (T-080-18).
* Plurals and parameters must be correct in Turkish and English without string concatenation (PRD-080 section 9.5, lint in T-080-18).
* Dates and numbers use the platform's Intl formatting, not a fixed format (PRD-080 section 9.5).
* A missing key in a non-source locale must fail a test, not show a raw id to the user (T-080-18).
* The format must be readable by a plain-text diff, so review of translations is practical.

## Considered Options

* Option 1: Keyed JSON catalogs per locale, with ICU MessageFormat for plurals and parameters.
* Option 2: Keyed JSON catalogs per locale, with plural and parameter handling written in code.
* Option 3: gettext PO files, compiled per locale.

## Decision Outcome

Chosen option: "Option 1: Keyed JSON catalogs with ICU MessageFormat", because it gives correct plural and
parameter rules for Turkish and English from one syntax, keeps every string in a plain-text file a test can
read (T-080-18), and does not need a custom plural engine. The decision is proposed, not accepted, because the
language set at 4.0 is open (PRD-080 Q3, decided by Mesut). If Q3 adds a language with plural forms that ICU
does not cover, this ADR is revisited.

Locale selection starts from the platform locale (PRD-080 scenario S5), and the panel settings file holds the
locale choice (PRD-080 section 8). The precedence rules and the pseudo-locale mechanism are not fixed here
and remain open in PRD-080 section 9.8 (ADR 0055 proposal).

### Consequences

* Good: one syntax covers plurals and parameters for both launch languages, with no concatenation (T-080-18).
* Good: a missing key fails the catalog test, so an untranslated string cannot reach a release (T-080-18).
* Good: Turkish casing is tested separately, so search and sort do not silently fail on dotted and dotless i (T-080-19).
* Good: the pseudo-locale with 30 per cent expansion catches truncation before a translator is involved (T-080-18).
* Bad: ICU syntax is less familiar to some contributors than plain keys, and a malformed message is a runtime error unless it is linted.
* Bad: the panel's settings file gains a locale key, which must remain free of secrets (PRD-080 section 12).
* Bad: adding a language later means a new catalog and a new layout check, not only a translation.

### Confirmation

* Checked by: T-080-18 (every key in `en.json` exists in `tr.json`; a fixture missing key fails; no sentence built
  by concatenation; pseudo-locale with 30 per cent expansion does not truncate), and T-080-19 (Turkish casing
  vectors for search and sort).
* Language set confirmed by PRD-080 Q3 before the Turkish catalog is merged.

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. All questions this ADR depends on are decided; Mesut accepted it on 2026-11-30.

* PRD-080 Q3: decided: the option PRD-080 proposes (see its section 16).

## Pros and Cons of the Options

### Option 1: Keyed JSON catalogs with ICU MessageFormat

* Good, because plural and parameter rules are standard and already known to translators of other products.
* Good, because the same catalog works for the tests in T-080-18 without custom parsing.
* Bad, because the ICU syntax must be validated, and a validator is an added check.

### Option 2: Keyed JSON catalogs with code-level plural handling

* Good, because there is no message syntax to learn.
* Bad, because plural rules for Turkish and English are written and tested by hand, and they differ in form.
* Bad, because each new language adds plural code, not only data.

### Option 3: gettext PO files

* Good, because the tooling and translator workflow are mature.
* Bad, because the compile step and the .po format add a build dependency to the frontend, against the single lockfile
  rule of ADR 0054.
* Bad, because the key-by-id model of PRD-080 fits less naturally with gettext's source-string keys.

## More Information

* Related: PRD-080 (sections 6, 9.5, 9.6, 16 Q3, test T-080-18 and T-080-19); ADR 0010 (persisted content is English);
  ADR 0054 (frontend stack that loads the catalogs).
* Revisit: when Q3 is decided, and before any third language is added.
