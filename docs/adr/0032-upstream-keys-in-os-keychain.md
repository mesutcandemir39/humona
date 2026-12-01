---
status: accepted
date: 2026-11-30
deciders: [Mesut]
---

# 0032: Upstream API keys live in the OS keychain only

## Context and Problem Statement

The memory proxy (ADR 0031, PRD-031) forwards each request to an upstream model provider with that provider's
API key. humona must hold the key so that it can make the request, but a key stored in a file is copied by
backups, read by any process with the same user rights, and synced by the sync hub if the file sits in the
vault. PRD-031 section 9.4 and requirement R-031-9 need one storage rule for upstream keys before the proxy is
built. Source: PRD-031 sections 9.4, 9.7 and 12.

## Decision Drivers

* A key never appears in a file, a log line, an error body, a capture row or a status output (T-031-9, T-031-23).
* A key is not copied by the vault backup or the sync hub, which work on files (ADR 0011, ADR 0004).
* A client never sees a key; only humona reads it (PRD-031 section 9.4).
* A missing key fails the one request with a clear error and writes nothing (R-031-9).
* The key is entered on standard input, never on the command line, so it does not reach shell history or the process list.

## Considered Options

* Option 1: The OS keychain as the only store for upstream keys.
* Option 2: A configuration file with restricted permissions (mode 0600).
* Option 3: An environment variable read at each start.
* Option 4: A plain-text fallback on Linux when no Secret Service is available.

## Decision Outcome

Chosen option: "Option 1: The OS keychain as the only store", because it is the only option that keeps the key
out of the vault, the backups and the sync hub (driver 2) while staying readable only by the user's own
session (driver 1). Option 2 is rejected because the file is copied and synced, and a restrictive mode does
not survive every backup tool (PRD-031 section 9.7). Option 3 leaves the key in the shell environment and in
process listings. Option 4 is rejected for the same reason as Option 2.

### Consequences

* Good: the key is not in any file under the state directory, in the log, or in a capture row (T-031-9, T-031-15).
* Good: `key set` reads the value from standard input; a value on the command line is not accepted (T-031-9).
* Good: a missing or unavailable keychain gives a 502 with `key_unavailable`, and no key is written anywhere (R-031-9).
* Bad: on Linux without a Secret Service (for example a bare server or a minimal desktop), the proxy cannot store keys until the user provides one; the decision on an encrypted key file is open (PRD-031 Q4).
* Bad: the keychain API differs by operating system, so each target needs its own tests before release (PRD-091 targets).
* Bad: a key rotated outside humona must be set again with `key set`; humona does not read the provider's console.

### Confirmation

* Checked by: T-031-9 (canary key set through stdin appears in no file, log, error body or capture row; value on argv refused), T-031-15 (log holds none of the canary values), T-031-23 (`proxy status` and MCP output contain no key), T-031-17 (no MCP tool creates a token or reads a key).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. All questions this ADR depends on are decided; Mesut accepted it on 2026-11-30.

* PRD-031 Q4: decided: the option PRD-031 proposes (see its section 16).

## Pros and Cons of the Options

### Option 1: OS keychain only

* Good, because the key is outside the vault, the backups and the sync hub.
* Good, because the operating system controls access to the entry.
* Bad, because Linux without a Secret Service has no store until PRD-031 Q4 is decided.

### Option 2: Restricted configuration file

* Good, because it works on every operating system with no dependency.
* Bad, because backups and the sync hub copy the file, which the PRD rejects (section 9.7).

### Option 3: Environment variable

* Good, because it is simple and standard for scripts.
* Bad, because the value is visible to child processes and can leak through process listings and shell history.

### Option 4: Plain-text fallback

* Good, because it works on every Linux machine.
* Bad, because it stores the key in plain text under a path that backups copy; rejected in PRD-031 section 9.7.

## More Information

* Source PRD: PRD-031 (memory proxy), sections 9.4, 9.7 and 12. Related: ADR 0031 (proxy), ADR 0011 (default sync is a local backup), ADR 0004 (files as truth), PRD-041 (encryption), PRD-071 (permissions and audit).
* Revisit: when PRD-041 is written, if the Linux refusal blocks a target platform.
