---
status: accepted
date: 2026-11-27
deciders: [Mesut]
---

# 0010: Soul and agent files are always written in English

## Context and Problem Statement

The Soul (`0-Soul/SOUL.md`) and the agent files (`0-Soul/agents/<name>.md`) are instructions that the
engine injects into every session and that agents read. The vault as a whole is persisted in English;
the 3.x rule is "persisted text is English, replies follow the user's language". The question is
whether the Soul and agent files follow the user's language or always English.

## Decision Drivers

* One language keeps search, ranking and lint consistent across the vault (3.x decision on English
  notes, and the `not in English` lint section).
* Soul and agent files are injected into prompts; a single language is simpler to test and cap
  (the Soul injection is capped at about 1,500 characters, design section 9).
* Design decision 10 (design section 17): Soul and agent files are always English.

## Considered Options

* Option 1: Always English for the Soul and agent files.
* Option 2: The user's own language for the Soul and agent files.
* Option 3: Both, with a translation step when the user's language differs.

## Decision Outcome

Chosen option: "Option 1: always English", because one language keeps the injected instructions
testable and consistent with the rest of the vault. Option 2 makes the lint and the search rules depend
on the user's language. Option 3 adds a translation step that can drift from the original.

### Consequences

* Good: the lint can check the Soul and agent files for English, as it already does for notes.
* Good: injected text is predictable in size and wording.
* Bad: a user who writes in another language receives English Soul text; they can still write the
  Soul's content in their language in their own notes, which are not translated.
* Bad: verbatim captured prompts stay in the language they were typed in (3.x decision). This is a
  record, not prose.

### Confirmation

* Checked by: PRD-060 test that the engine writes the Soul and agent files in English, and that the
  `not in English` lint section also covers them. Test IDs are assigned in PRD-060.

## Pros and Cons of the Options

### Option 1: Always English

* Good, because it is consistent and testable.
* Bad, because non-English users get English instructions.

### Option 2: User's language

* Good, because the user reads their own instructions.
* Bad, because search, lint and the size cap depend on the language.

### Option 3: Both with translation

* Good, because each user gets their language.
* Bad, because translations drift and need review.

## More Information

* Related: PRD-060, PRD-061; design sections 9 and 17 (answer 10); 3.x `ROADMAP.md`, "The vault is
  kept in one language".
* Revisit: if the vault gains a per-language index that makes non-English Soul text testable.
