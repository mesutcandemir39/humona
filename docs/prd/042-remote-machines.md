---
id: "042"
title: "Remote machines"
status: approved
version: "4.0-beta"
phase: "P4"
owner: "Mesut"
created: 2026-11-27
updated: 2026-12-01
depends_on: ["000", "022", "040", "041", "071"]
adrs: []
---

# PRD-042: Remote machines

## 1. Summary
PRD-042 lets one humona installation manage the humona installations on other machines the user owns.
`humona machine add|list|status|remove` registers a machine over SSH. From one place the user can read a
remote's status, run a sync or backup there, read its logs, and run its eval. The only transport is SSH:
no humona port is opened on either side. The remote's humonad socket is reached through an SSH forward, or,
for one-shot commands, the remote `humona` CLI runs over SSH with a fixed command allowlist. Host keys are
verified and pinned in a humona-owned file. Each remote decides which actions a calling machine may perform.
The result is measured by the 12 tests in section 10: the host key check, the no-open-port check, the grant
check on the remote, and the allowlist check all pass on all four platforms.

## 2. Problem
Observed on 2026-11-27 in the 3.0.1 engine: there is no multi-machine control. The only multi-machine path is
git sync (`engine/humona.py:3098` to `:3151`), which moves notes and says nothing about the state of the other
machine. A user with a laptop and a desktop cannot see from one terminal whether the desktop's last sync failed,
whether its backup is old, or what its log says. The user must log in to each machine.
Evidence to produce: the number of users with more than one machine is not measured. The design (section 11)
names remote brains as a use case, and this PRD is the only place that defines it.

## 3. Goals
- G1: One command from one machine shows the status of each registered remote.
- G2: Sync, backup, logs and eval can run on a remote without a new network service on either machine.
- G3: A remote accepts only the actions it has granted, and a caller cannot grant itself more.
- G4: A changed host key is never accepted silently.

## 4. Non-goals
- Sync providers and snapshot formats. Owned by PRD-040.
- Encryption of the traffic beyond SSH, and keys for objects. Owned by PRD-041 for objects; SSH provides the
  transport encryption here.
- Editing notes on a remote, or any file transfer of note content outside the sync providers. Notes move only
  through PRD-040.
- A general remote shell. Not offered, and not a goal (R-042-6).
- Team access to someone else's machine. Planned for 4.x with the team vault.
- The Tauri control panel view of remote machines. Owned by PRD-080; it uses this PRD's JSON.
- Permission modes for agents inside one machine. Owned by PRD-071; this PRD covers only machine-to-machine grants.

## 5. Users and real scenarios
Users: Mesut, with a laptop and a home server; a user with one desktop and a laptop who wants to see both; a
user on Windows whose second machine runs Linux.

- S1: Given a desktop with humona and SSH access is set up, when the user runs `humona machine add desk user@desk.example`,
  then the fingerprint is shown, the user confirms, the fingerprint is pinned in humona's own known-hosts file, and
  `humona machine status desk` returns the desktop's sync and backup state.
- S2: Given the desktop's last backup is 10 days old, when the user runs `humona machine backup desk now`, then the
  desktop takes a snapshot, and only if the desktop granted the `backup` action to this machine.
- S3: Given the desktop's host key changed, when the user runs `humona machine status desk`, then the command exits 3
  with the old and new fingerprints and makes no connection beyond the handshake.
- S4: Given the desktop has no grant for `logs` from this machine, when the user runs `humona machine logs desk`, then
  the command exits 3, and the message says which grant is missing and on which machine it must be added.

## 6. Requirements
- R-042-1 (MUST): `machine add` shows the remote's host key fingerprint and requires the user to confirm it. A
  changed host key for a pinned machine is refused, and the command never accepts a new key without an explicit
  `machine add --replace-host-key` run by the user.
- R-042-2 (MUST): The transport is SSH only. No humona listening port is opened on the caller or the remote. The
  remote humonad socket is reached through an SSH forward of a Unix socket, or the one-shot allowlisted CLI runs over
  SSH. The remote socket file is readable and writable only by the owning user.
- R-042-3 (MUST): `machine status|sync|backup|logs|eval` print the same JSON schema as the local command, with an
  added `machine` field naming the remote.
- R-042-4 (MUST): Every action that writes on a remote (`sync`, `backup now`, `backup restore`, `eval run` when it
  writes results) requires a grant that the remote owner created on the remote. A missing grant exits 3, and no
  action runs.
- R-042-5 (MUST): `machine logs` is read-only and returns redacted lines only: the redaction rules of PRD-071 apply,
  and content from `private/` and `<private>` spans never appears.
- R-042-6 (MUST): A remote accepts only the fixed allowlist of humona subcommands in section 7.1. Arguments are validated
  against a schema. Shell metacharacters and unknown arguments are refused before any process starts. No command string
  is passed to a shell.
- R-042-7 (MUST): `machine remove` deletes only the caller's configuration and the pinned host key for that machine. It
  does not connect to the remote and does not change the remote's grants. The output tells the user to revoke the grant
  on the remote if the remote should no longer accept this machine.
- R-042-8 (SHOULD): Authentication uses the user's existing SSH setup (`~/.ssh/config`, ssh-agent, the user's keys).
  humona stores no SSH private key and no SSH password.
- R-042-9 (MUST): humona keeps its own known-hosts file in the state directory and passes it to ssh explicitly. The
  user's `~/.ssh/known_hosts` is never read for pinning and never written.
- R-042-10 (SHOULD): `machine status` over a reused SSH connection meets the budget in section 11.
- R-042-11 (MUST): Before any action, the caller reads the remote's `humona version --json` (`protocol`, `min_protocol`).
  An incompatible pair exits 3 with both versions named.
- R-042-12 (MAY): `machine eval` returns only metrics (precision, counts, date). It never returns prompts or note content.

## 7. Surfaces
### 7.1 CLI command and JSON output
```text
humona machine add <name> <ssh-target> [--port N] [--replace-host-key] [--json]
humona machine list [--json]
humona machine status [<name> | --all] [--json]
humona machine sync <name> [--json]           # requires grant `sync`
humona machine backup <name> now|list [--json] # `now` requires grant `backup`
humona machine logs <name> [--lines N] [--json]   # requires grant `logs`
humona machine eval <name> [--json]           # requires grant `eval`
humona machine remove <name> [--json]
humona access grant <caller-machine> <action>... [--json]    # run ON the remote; actions: status, sync, backup, logs, eval
humona access revoke <caller-machine> [<action>...] [--json] # run ON the remote
humona access list [--json]                    # run ON the remote
humona version --json                          # used for protocol negotiation (R-042-11)
```
Exit codes: 0 success; 1 remote operation failed; 2 usage error; 3 refused (host key, missing grant, protocol
mismatch, validation); 5 SSH could not connect (timeout, DNS, auth). The exit codes are documented here and do
not change within 4.0.

Example:
```json
{ "schema": 1, "machine": "desk", "protocol": 1, "last_sync": "2026-11-27T08:10:00Z",
  "last_backup": "2026-11-17T03:00:00Z", "sync_error": null, "grants": ["status", "sync", "backup"] }
```

### 7.2 MCP tool
- name: `machine_status`; read-only: yes; input: `name?`; output: the `machine status` JSON.
- name: `machine_list`; read-only: yes; input: none; output: registered machine names and last contact.
- name: `machine_logs`; read-only: yes; input: `name`, `lines?`; output: redacted lines.
- name: `machine_sync`; read-only: no; input: `name`; output: the `machine sync` JSON. Needs the remote grant
  and an approval under PRD-071 for the caller.
- No MCP tool adds, removes or re-keys a machine, and no MCP tool changes grants. Those are CLI-only, because they
  involve host key confirmation in a terminal. The reference entry in `docs/spec/mcp-tools.md` says so.

### 7.3 Skill and slash command
- skill: `sync` (PRD-024), extended with a "machines" view; slash command: none of its own; calls: `machine_status`,
  `machine_list`, `machine_logs`. The skill never adds a machine, confirms a host key or changes a grant.

## 8. Data and spec changes
- Vault schema: none.
- Machine-local state: the list of machines (name, ssh target, port, last contact, protocol version), the pinned host
  keys (`machines_known_hosts` in the state directory), and the caller's machine id. None of it is in the vault.
- Remote grants: `access` table in the remote's state directory, keyed by the caller's machine id and its SSH key
  fingerprint.
- Protocol: the JSON of section 7.1 with `protocol: 1`. A later protocol version bumps `protocol`, and
  `min_protocol` says which older callers are still served.
- Memory Spec v1: none.
- Migration: none. A 3.x install has no machines.

## 9. Design notes

### 9.1 Two paths over SSH
```text
caller humona                      SSH (only port 22 or the user's port)             remote humona
  |  machine status desk  ------>  ssh -a0 -x -o ControlPersist ... host  <----->  humona version --json
  |                                 forward: local socket -> remote humond socket     humonad (socket 0600)
  |  machine logs desk    ------>  ssh host "humona logs --json" (allowlisted)     humona CLI
```
When the remote humonad is running, status and other read calls use the socket forward. When it is not, the
one-shot CLI over SSH is used. Windows remotes may not support Unix socket forwarding in OpenSSH; for those, only
the one-shot path is used (open question Q1).

### 9.2 SSH options
Passed explicitly on every call: `-a` (agent forwarding is always off), `-x` (no X11), `-T` for command mode,
no `-R` or `-D` forwards (only the socket forward), `-o UserKnownHostsFile=<humona file>`,
`-o StrictHostKeyChecking=yes`, `-o ControlPersist=60s` with a control socket in the state directory. The user's
`ProxyCommand` from `~/.ssh/config` is honoured (R-042-8); humona does not add one.

### 9.3 Host keys
`machine add` runs one handshake with `StrictHostKeyChecking=no` into a temporary known-hosts file, prints the
fingerprint, and asks the user to confirm. Only the confirmed key is written to humona's known-hosts file. Every
later call uses `StrictHostKeyChecking=yes`. A mismatch is an SSH error with exit 3, not a prompt.

### 9.4 Grants and who decides
The remote owner creates grants on the remote (`humona access grant`). A caller cannot create or extend its own grant,
because the grant table is written only by a local CLI run on the remote, not by any remote command. This keeps the
permission decision on the machine that is controlled, which is the point of PRD-071's per-machine permissions.

### 9.5 Allowlist
Commands the remote accepts from a caller: `version`, `status`, `sync now`, `backup now`, `backup list`,
`backup restore --dry-run` (the real restore is not allowed remotely in 4.0-beta; open question Q2), `logs`,
`eval run --metrics-only`. Each has an argument schema. Anything else exits 3 before a process starts.

### 9.6 Alternatives rejected
- A listening HTTP or gRPC port per machine. Rejected: principle 5 and the no-open-ports requirement.
- A relay server run by humona. Rejected: a service the user does not run, against the offline-first principle
  and the no-account rule (design section 12).
- Storing SSH keys inside humona. Rejected by R-042-8.
- Trust on first use without a confirmation step. Rejected by R-042-1.

### 9.7 Code locations
None in 3.x. New code in the Rust core (`core/src/machine/`, per ADR 0007) and the CLI command group in the same
crate. The `humona` CLI on the remote is the same binary (PRD-021); the allowlist is enforced in the CLI dispatch.

### 9.8 Decisions that need an ADR
- ADR 0042 (proposed): remote machines are managed over SSH only, with no humona listening port, grants owned by the
  remote, and a fixed allowlist. This PRD cites it in section 9.

## 10. Tests
| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-042-1 | security | R-042-1 | all four | a fake SSH server with a changed host key: `machine status` exits 3 and prints both fingerprints; `machine add` without the replace flag never writes the new key |
| T-042-2 | integration | R-042-2 | all four | during a status call, the caller and the fake remote open no TCP listening socket (socket table check); the remote socket file mode is 0600; the SSH argument builder always includes `-a` and `-x` and never includes `-R`, `-D` or a `-L` other than the socket forward |
| T-042-3 | integration | R-042-3 | all four | each of `status`, `sync`, `backup`, `logs`, `eval` prints JSON that validates against the local schema plus `machine` |
| T-042-4 | security | R-042-4 | all four | a write action without a remote grant exits 3 and the fake remote records zero action executions; with the grant it runs once |
| T-042-5 | security | R-042-5 | all four | the logs fixture contains a private-note phrase and a `<private>` span and an API-key-shaped string; the returned lines contain none of them |
| T-042-6 | security | R-042-6 | all four | a fuzz list of arguments with `;`, `$(...)`, backticks, newlines, `..` and unknown flags exits 3 before any process starts (process spawn count is 0) |
| T-042-7 | integration | R-042-7 | all four | `machine remove` deletes the local entry and pinned key, makes zero SSH connections, and leaves the remote grant table byte-identical |
| T-042-8 | integration | R-042-8 | all four | after setup and several calls, the vault, state directory and logs contain no PEM or OpenSSH private-key header and no password string |
| T-042-9 | integration | R-042-9 | all four | the user's `~/.ssh/known_hosts` file is unchanged (hash) after add, status and remove |
| T-042-10 | perf | R-042-10 | all four | `machine status` over a reused connection to the fake remote meets the section 11 budget |
| T-042-11 | conformance | R-042-11 | all four | protocol 1 caller against protocol 2 remote with `min_protocol: 2` exits 3 naming both versions; a compatible pair proceeds |
| T-042-12 | integration | R-042-12 | all four | `machine eval` output contains metrics keys only; no prompt text appears in the output |

Failure and edge cases:
- T-042-1: a host key that is added on a second machine with the same name is refused at `add`.
- T-042-2: a dropped SSH connection during a forward leaves no stale socket file on the caller.
- T-042-4: a grant revoked between two calls is honoured on the second call.
- T-042-6: a machine name containing spaces or `/` is refused at `add`.
- T-042-10: a remote that answers slowly reports `exit 5` after the timeout, not a hang.

Coverage of requirements: R-042-1 T-042-1; R-042-2 T-042-2; R-042-3 T-042-3; R-042-4 T-042-4; R-042-5 T-042-5;
R-042-6 T-042-6; R-042-7 T-042-7; R-042-8 T-042-8; R-042-9 T-042-9; R-042-10 T-042-10; R-042-11 T-042-11;
R-042-12 T-042-12.

## 11. Performance budget
Proposals, not yet measured (Q4). Measured against a fake SSH remote on localhost and on a LAN host, 10 runs,
p95, on all four platforms, in `tests/perf/`.

| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| `machine status` on a reused connection, LAN | < 1.5 s | warm, 10 runs, p95 | not yet measured |
| `machine status` first connection, LAN | < 3 s | cold, 10 runs, p95 | not yet measured |
| `machine list` (no network) | < 50 ms | warm, 10 runs, p95 | not yet measured |
| Timeout before exit 5 | 10 s default | fake remote that never answers | not yet measured |

## 12. Security and privacy
- Threat: a man-in-the-middle presents its own host key on first contact. Mitigation: fingerprint confirmation (R-042-1).
  Test: T-042-1.
- Threat: a remote's key changes and the caller silently accepts it. Mitigation: refusal with exit 3 (R-042-1). Test: T-042-1.
- Threat: a caller escalates its own grants. Mitigation: grants written only by a local CLI on the remote (9.4). Test: T-042-4.
- Threat: command injection through machine names or arguments. Mitigation: allowlist and argument schema, no shell
  (R-042-6). Test: T-042-6.
- Threat: remote logs expose private notes or secrets. Mitigation: PRD-071 redaction and `private/` exclusion (R-042-5).
  Test: T-042-5.
- Threat: the SSH agent is forwarded to the remote, and a compromised remote uses it. Mitigation: `-a` is always passed
  (9.2). Test: T-042-2 checks the SSH argument builder output.
- Threat: a port is opened for the socket forward and reachable from the network. Mitigation: SSH forward of a Unix socket
  only, and the remote socket is 0600 (R-042-2). Test: T-042-2.
- Threat: a removed machine stays trusted on the remote. Mitigation: the output of `remove` tells the user to revoke the
  grant on the remote (R-042-7). Residual risk: revocation depends on the user.
- Stored where: machine list and pinned keys in the caller's state directory; grants in the remote's state directory; no
  secret in either.

## 13. Rollout and migration
- Default: off. No machine is registered until the user runs `machine add`.
- Rollout depends on PRD-022 (humonad socket) and PRD-040 (sync and backup commands); the one-shot path needs only the CLI.
- Rollback: `humona machine remove` for each machine; the remote's grants are revoked on the remote. No vault change.
- Migration tests: none needed (no state from 3.x); the protocol version check in T-042-11 covers future bumps.

## 14. Audit checklist
- [ ] PASS  [ ] FAIL  Every requirement in section 6 has at least one passing test in section 10.
- [ ] PASS  [ ] FAIL  Every test in section 10 is named after a requirement it proves (no orphan tests).
- [ ] PASS  [ ] FAIL  Tests fail when the feature is removed (mutation check on the key paths named below).
- [ ] PASS  [ ] FAIL  No behaviour outside section 1 and section 6 was added (scope check against the diff).
- [ ] PASS  [ ] FAIL  docs/spec, CLI/JSON reference, MCP reference and skill text match the behaviour.
- [ ] PASS  [ ] FAIL  Section 11 budgets measured on all four platforms and met, or Mesut has confirmed a new number.
- [ ] PASS  [ ] FAIL  Section 12 security cases all have passing tests.
- [ ] PASS  [ ] FAIL  Migration: not applicable (no state from 3.x); protocol check T-042-11 passes.
- [ ] PASS  [ ] FAIL  Full suite green on all four platforms; no regression against the last release.
- [ ] PASS  [ ] FAIL  CHANGELOG entry written; ADR exists for every decision in section 9.
- Key mutation paths for this PRD: (a) the fingerprint confirmation and changed-key refusal (R-042-1, killed by T-042-1);
  (b) the grant check before a write action (R-042-4, killed by T-042-4); (c) the allowlist argument validation
  (R-042-6, killed by T-042-6); (d) the `-a` and no-port-forward option builder (R-042-2 and 9.2, killed by T-042-2).

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| OpenSSH on Windows does not forward Unix sockets reliably | med | med | one-shot path is the fallback; Q1 decides the 4.0-beta scope for Windows remotes |
| Users run machine commands against a remote running an older humona | med | low | protocol negotiation (R-042-11) |
| The allowlist grows without review and becomes a remote shell | med | high | the allowlist is in the spec; adding a command needs an ADR and a test |
| Users mistake a remote's status for a live view | med | low | `last_contact` and `as_of` fields in the JSON |
| This PRD depends on PRD-022 and PRD-071, which are not yet drafted | high | med | depends_on lists them; no implementation starts before they are approved |

## 16. Open questions
- Q1: Windows remotes in 4.0-beta: one-shot path only (proposed), or Unix socket forward where OpenSSH supports it.
  Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q2: Real restore on a remote (`backup restore` without `--dry-run`): not allowed in 4.0-beta (proposed), or allowed with a
  second, stronger grant. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q3: Whether the grant table is shown and edited in the control panel (PRD-080) or only by CLI. Decided by: Mesut, at PRD-080. **Decided 2026-11-30 (Mesut): grants are edited by CLI only; the control panel shows them read-only.**
- Q4: Confirm the section 11 budgets after a P4 baseline. Decided by: Mesut.
- Q5: Whether `machine` ships with 4.0-beta or with 4.0 (P6 needs it for the panel). Options: 4.0-beta (proposed, as the brief
  asks), or later. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.0 | Approved by Mesut. Questions in section 16 that wait for a measurement, spike or phase start stay open and are decided when that point comes | Mesut (approval) |
| 2026-11-30 | 0.3 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.2 | Opus review: proposed ADR numbers renumbered to the global registry (docs/adr/README.md) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft written with `docs/templates/prd.md`; drafted by Claude (Haiku), review pending | Claude (draft), Mesut (review pending) |
