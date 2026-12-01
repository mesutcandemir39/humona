---
status: proposed
date: 2026-11-27
deciders: [Mesut]
---

# 0042: Remote machines over SSH only, no listening port

## Context and Problem Statement

A user with a laptop and a desktop, or a home server, wants one humona installation to read the status,
backup state and logs of the others, and to run sync, backup or eval there (PRD-042 S1 to S4). In 3.x
the only multi-machine path is git sync, which says nothing about the other machine's state. Any remote
control design must decide the transport, who is trusted to act on a remote, how host keys are trusted,
and what a remote accepts. A listening port on either machine would be a new network service on each
user machine, which conflicts with the offline-first and no-account rules of the design. The decision is
needed before the `machine` command group (PRD-042 section 9.7) is written in the Rust core.

## Decision Drivers

* No new network service on either machine: no listening port (principle 5 of the design; R-042-2).
* A caller must not be able to grant itself more than the remote owner allows (R-042-4, section 9.4).
* Host keys are verified and pinned; a changed key is never accepted silently (R-042-1).
* Command injection is impossible: no shell, a fixed allowlist, validated arguments (R-042-6).
* The user's existing SSH setup is reused; humona stores no SSH key or password (R-042-8, R-042-9).

## Considered Options

* Option 1: SSH only, with a socket forward or a one-shot allowlisted CLI over SSH, grants owned by the remote, and a fixed allowlist.
* Option 2: A listening HTTP or gRPC port per machine, with a humona token.
* Option 3: A relay server run by humona, to which each machine connects.
* Option 4: Trust on first use, with no fingerprint confirmation step.

## Decision Outcome

Chosen option: "Option 1: SSH only, grants owned by the remote, fixed allowlist", because it is the only
option that opens no humona port, reuses the user's SSH trust and keys, and keeps the grant decision on the
machine that is controlled. Option 2 is rejected by the no-open-port rule and by principle 5. Option 3 is
a service the user does not run, which is against the offline-first principle and the no-account rule
(design section 12). Option 4 is rejected by R-042-1; a first contact is confirmed by the user once.

The remote's humonad socket is reached through an SSH forward of a Unix socket, which is 0600 and owned
by the user; for one-shot commands the remote CLI runs over SSH with the allowlist in PRD-042 section 9.5.
Every SSH call passes `-a` (no agent forwarding), `-x`, and humona's own known-hosts file, with
`StrictHostKeyChecking=yes` after the one confirmed handshake. Grants are written only by a local CLI run
on the remote (`humona access grant`).

### Consequences

* Good: nothing listens on a port on either machine; the socket-table check is part of the test (R-042-2, T-042-2).
* Good: a caller cannot widen its own grant, because no remote command writes the grant table (section 9.4, T-042-4).
* Good: a changed host key exits 3 with both fingerprints and requires `machine add --replace-host-key` run by the user (T-042-1).
* Good: an unknown or injected argument is refused before any process starts, so the spawn count is zero (T-042-6).
* Bad: Windows remotes may not forward Unix sockets with OpenSSH; they fall back to the one-shot path only. PRD-042 Q1 decided on 2026-11-30: one-shot path only for Windows remotes in 4.0-beta.
* Bad: the allowlist must grow by review. Any new remote command needs this ADR to be revised and a test to be added (PRD-042 section 15).
* Bad: a remote that is out of date needs the protocol check (R-042-11, T-042-11) before any action; a mismatch exits 3.

### Confirmation

* Checked by: T-042-1 (a changed host key stops the call and is never written without the replace flag),
  T-042-2 (no TCP listening socket on either side; socket file mode 0600), T-042-4 (a write action without
  a remote grant runs zero times), T-042-6 (injection and unknown-flag arguments exit before any process
  starts), T-042-11 (protocol version mismatch exits 3) and T-042-12 (`machine eval` returns metrics only,
  no prompt text).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. Questions still open keep this ADR proposed.

* PRD-042 Q1: decided: the option PRD-042 proposes (see its section 16).
* PRD-042 Q2: decided: the option PRD-042 proposes (see its section 16).
* PRD-042 Q4: still open (waits for a measurement, a spike or a phase start).
* PRD-042 Q5: decided: the option PRD-042 proposes (see its section 16).

## Pros and Cons of the Options

### Option 1: SSH only, remote-owned grants, fixed allowlist

* Good, because it reuses `~/.ssh/config`, ssh-agent and the user's keys, and stores none of them (R-042-8).
* Good, because the trust decision for a write is taken on the remote (R-042-4, T-042-4).
* Neutral, because the status view depends on the SSH connection; `last_contact` and `as_of` fields mark staleness (PRD-042 section 15).
* Bad, because Windows socket forwarding is not guaranteed and needs the one-shot fallback (Q1).

### Option 2: Listening port with a humona token

* Good, because it is a familiar service model and works without SSH.
* Bad, because it opens a port on each machine, which the no-open-port rule (R-042-2) forbids, and it adds token storage and rotation to each machine.

### Option 3: Relay server run by humona

* Good, because machines behind NAT could reach each other through one point.
* Bad, because it is a service the user must run or trust, which the offline-first principle and the no-account rule forbid (design section 12).

### Option 4: Trust on first use with no confirmation

* Good, because `machine add` is one step.
* Bad, because a man-in-the-middle on first contact is accepted silently (PRD-042 section 12, R-042-1).

## More Information

* Related: PRD-042 (sections 1, 6 R-042-1 to R-042-12, 7.1, 9.1 to 9.8, 10 T-042-1 to T-042-12, 12, 16 Q1, Q2, Q5); PRD-040 (sync and backup commands run on the remote); PRD-071 (per-machine permissions; logs are redacted by PRD-071 rules, R-042-5); PRD-022 (humonad socket); ADR 0007 (code location in `core/`); design section 12.
* Measured: none. The budgets in PRD-042 section 11 are proposals and are not yet measured (Q4 of PRD-042).
* Revisit: when open question Q1 (Windows socket forward) or Q2 (real restore) of PRD-042 is decided; before any command is added to the section 9.5 allowlist.
