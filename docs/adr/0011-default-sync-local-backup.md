---
status: accepted
date: 2026-11-27
deciders: [Mesut]
---

# 0011: The default sync is an automatic local backup

## Context and Problem Statement

The sync and backup hub (phase P4, PRD-040) supports many providers: git, a folder or USB drive,
S3-compatible storage, WebDAV, Google Drive, OneDrive, Dropbox, SFTP and LAN peers (design section 11).
The question is what a fresh install does by default: send data somewhere, or only protect it
locally until the user chooses a remote. The answer decides what leaves the machine by default.

## Decision Drivers

* Offline first; cloud only as an encrypted backup target (design principle 5).
* Secrets never leave the machine (design principle 5).
* No account and no telemetry by default (design section 12).
* A user with no remote configured still has a restorable copy of the memory.

## Considered Options

* Option 1: An automatic local backup at install; remote providers are added by the user later.
* Option 2: No backup until the user configures a remote.
* Option 3: Cloud sync enabled by default with a generated account.

## Decision Outcome

Chosen option: "Option 1: automatic local backup", because it protects the memory with no account and no
network traffic, and every remote remains an explicit user choice. Option 2 leaves a new user with no
protection. Option 3 sends data off the machine by default, which contradicts principle 5.

### Consequences

* Good: a fresh install is backed up and restorable without a network connection.
* Good: nothing leaves the machine until the user adds a provider.
* Bad: a backup on the same disk does not protect against disk loss; the user must add a remote for
  that. The install output must say so.
* Bad: the local backup uses disk space that grows with the vault; retention rules are part of PRD-040.

### Confirmation

* Checked by: PRD-040 test that a fresh install creates a local snapshot and makes no network request
  (`tests/security`), and PRD-040 restore test (monthly restore test in design section 11). Test IDs
  are assigned in PRD-040.

## Pros and Cons of the Options

### Option 1: Automatic local backup

* Good, because data is protected with no account and no network.
* Bad, because a local backup does not protect against loss of the disk.

### Option 2: No default backup

* Good, because nothing is written beyond the vault.
* Bad, because a new user has no protection until they configure something.

### Option 3: Cloud sync by default

* Good, because it protects against disk loss from the first day.
* Bad, because it sends data off the machine and needs an account, against principles 5 and section 12.

## More Information

* Related: PRD-040, PRD-041, PRD-042; design sections 5, 11, 12 and 17 (answers 2 and 6).
* Revisit: if user research shows that a default remote is needed for the team tier (4.x).
