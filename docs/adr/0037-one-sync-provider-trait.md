---
status: accepted
date: 2026-11-30
deciders: [Mesut]
---

# 0037: One sync provider trait; git is a provider

## Context and Problem Statement

humona 3.x syncs through git only. `sync_pull()` and `sync_push()` in `engine/humona.py` run `git pull`
and `git push` against `origin`, and a vault with no git host has no sync and no backup. PRD-040 must add
local folders, USB drives, S3-compatible storage, SFTP and WebDAV in 4.0-beta, with Google Drive, OneDrive,
Dropbox and a LAN peer later. The question is how the core talks to these providers: through one common
trait that git also implements, or through git as a special case beside new providers. The 3.x git
behaviour (same commands, output lines and repair steps) must survive the change (PRD-040 R-040-2).

## Decision Drivers

* The core calls no provider-specific function, so a new provider never changes sync logic (PRD-040 R-040-1).
* The 3.x git scenarios pass unchanged before any new provider ships (design principle 7, T-040-2).
* A provider cannot publish `private/` or plaintext objects, so every provider goes through the same
  encryption and path filter (PRD-040 R-040-4, R-040-9; PRD-041 R-041-1).
* Vendor providers that need an app registration are compiled in only when verified (R-040-14).
* Adding a provider is a bounded change that a contributor can make without touching the core.

## Considered Options

* Option 1: One `SyncProvider` trait (put, get, list, delete, check, capability queries); git implements it.
* Option 2: Git stays a special code path; every new provider is added beside it behind its own functions.
* Option 3: Delegate sync to an external tool (rclone or Syncthing) that the user runs.

## Decision Outcome

Chosen option: "Option 1: One `SyncProvider` trait, with git as one of its implementations", because it is the
only option where the core stays provider-agnostic and the encryption boundary and the private-path filter sit
in one place that humona can test. Option 2 keeps git special, so the rules would be written twice and drift.
Option 3 moves the merge rules and the encryption boundary outside humona, where the private-data rule cannot
be checked by humona's own tests.

### Consequences

* Good: the core has one sync code path; the conformance suite (T-040-1) runs the same checks on every provider.
* Good: the git provider keeps the 3.x commands and output, which T-040-2 and T-040-17 check against the golden snapshots.
* Good: the provider set for 4.0-beta is an explicit list (PRD-040 section 9.7), checked by T-040-11.
* Bad: git must be mapped onto a put and get model (each snapshot is a commit), which is an awkward fit and needs its own tests.
* Bad: the trait is a stable interface; a later change to its shape is a breaking change for every provider.
* Bad: the provider phasing (WebDAV in 4.0-beta or 4.x, Q1) and the folder-over-vendor-folder choice (Q8) were decided on 2026-11-30 with the options PRD-040 proposes (see "Decision status" below).

### Confirmation

* Checked by: T-040-1 (every registered provider passes the shared conformance suite, and a grep finds no
  provider-specific call in the core), T-040-2 (3.x git golden scenarios), T-040-11 (provider list equals
  PRD-040 section 9.7), T-040-14 (vendor provider without a `passed` verification flag is absent from the build),
  and T-040-17 (3.x vault migrates to the git provider with history unchanged).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. All questions this ADR depends on are decided; Mesut accepted it on 2026-11-30.

* PRD-040 Q1: decided: the option PRD-040 proposes (see its section 16).
* PRD-040 Q8: decided: the option PRD-040 proposes (see its section 16).

## Pros and Cons of the Options

### Option 1: One `SyncProvider` trait, git as a provider

* Good, because the core is provider-agnostic and every provider shares the encryption and path rules.
* Good, because the conformance suite gives one definition of a correct provider.
* Bad, because git needs an adapter that maps commits onto object puts and gets.

### Option 2: Git as a special case, new providers beside it

* Good, because the 3.x code path is untouched and nothing new must be designed first.
* Bad, because every new provider repeats the encryption, retention and error handling, and the rules drift apart.
* Bad, because the private-data filter would need to be checked in each path separately.

### Option 3: External sync tool run by the user

* Good, because it adds no sync code to humona and existing tools are mature.
* Bad, because humona cannot verify that a tool never publishes `private/` or plaintext, which breaks the core privacy rule.
* Bad, because merge and restore semantics would be outside humona's control and tests.

## More Information

* Related: PRD-040 (sections 9.1, 9.7, 9.9, 9.10), PRD-041 (R-041-1), ADR 0011 (local backup at install), ADR 0007 (core location), ADR 0004 (files are the truth).
* Revisit: when the first vendor provider is due (4.x), or if the trait needs a breaking change after 4.0-beta.
