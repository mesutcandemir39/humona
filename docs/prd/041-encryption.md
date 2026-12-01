---
id: "041"
title: "Encryption"
status: approved
version: "4.0-beta"
phase: "P4"
owner: "Mesut"
created: 2026-11-27
updated: 2026-12-01
depends_on: ["000", "010", "071"]
adrs: ["0011", "0004"]
---

# PRD-041: Encryption

## 1. Summary
PRD-041 defines how humona protects memory that leaves the machine and, optionally, memory stored on
the machine. Every object handed to a sync provider or written to an export file is encrypted with age
(X25519 recipients) before it leaves the process. The device identity is generated at the first cloud
setup and kept in the OS keychain. A recovery identity is shown once and must be re-entered before any
upload. An optional vault lock encrypts notes at rest, with a stated cost: editors and search tools
outside humona cannot read locked files. Keys can be rotated, and a new machine is set up with the
recovery key. The result is measured by the 13 tests in section 10: no plaintext byte reaches a fake
provider, no key appears in the vault or logs, and a restore on a clean home directory reproduces the
tree.

## 2. Problem
Observed on 2026-11-27 in the 3.0.1 engine:

- There is no encryption. The git remote receives every note in plaintext. `sync_push()` in
  `engine/humona.py:3128` pushes the vault's git history as it is; nothing is encrypted before `git push`.
- The only protection is a `.gitignore` that excludes `memory/private/` (`setup/install.py:198`). That
  protects private notes from git, not from a remote, and it does not protect any other note.
- The design (section 10) asks for an optional vault lock and the design (section 11) asks for age encryption
  and a key in the keychain. Neither exists in the 3.x code. Grep for `age`, `keyring` and `keychain` in
  `engine/humona.py` returns no key-handling code.
- Evidence to produce: the first encrypted round trip on the 4.0 build (PRD-040 T-040-9). No measurement
  exists yet, so the problem is stated from the code, not from a measured leak.

## 3. Goals
- G1: Nothing leaves the machine unencrypted, except a git plaintext remote that the user opted into knowingly.
- G2: The key never sits in the vault, in a state file, or in a log.
- G3: A user cannot lose all access by losing one device, provided the recovery key was verified.
- G4: The vault lock is a clear, optional choice with its trade-offs written down.
- G5: Key rotation does not require re-uploading every object at once.

## 4. Non-goals
- Sync providers and snapshot logic. Owned by PRD-040.
- Remote control over SSH and host keys for other machines. Owned by PRD-042 (host key verification).
- Permission modes for which agent may read which note. Owned by PRD-071.
- Signing of release binaries. Deferred by design decision 12 (unsigned builds).
- Encryption of the local index files for an unlocked vault. The index is rebuildable (design principle 2);
  its at-rest protection is covered only for locked vaults (R-041-13).
- Team key sharing between several users. Planned for 4.x with the team vault.

## 5. Users and real scenarios
Users: Mesut as the maintainer and the first user; an individual user with one laptop and a desktop; a user
on a shared computer who wants the memory locked when they step away; an administrator who must not be able
to read a team member's memory on a shared server.

- S1: Given a user runs the first cloud setup, when the setup starts, then a device identity is created in
  the OS keychain, a recovery key is printed once, the user types it back, and only then the first upload runs.
- S2: Given a user has a recovery key and a new laptop, when the user runs `humona restore-key` on the new
  laptop and enters the recovery key, then the vault tree on the new laptop equals the tree of the last snapshot.
- S3: Given the user enables the vault lock, when another program opens a note file under `memory/`, then it
  reads encrypted bytes, and humona commands still work after the user unlocks through the keychain.
- S4: Given a provider account is compromised, when an attacker downloads every object, then each object is
  age ciphertext, and no note title or body is readable.

## 6. Requirements
- R-041-1 (MUST): Every object handed to a sync provider or written by `backup export` is age-encrypted in
  the process before the handoff. The only exception is the git plaintext mode in R-041-9.
- R-041-2 (MUST): The device identity (age X25519 secret key) is stored only in the OS keychain (macOS Keychain,
  Windows Credential Manager, Linux Secret Service). It is never written to the vault, the state directory,
  a log, a fixture or a snapshot.
- R-041-3 (MUST): The recovery identity is displayed once. Setup then asks the user to type it back, and setup
  cannot complete without a match.
- R-041-4 (MUST): No provider upload runs before the recovery identity has been verified. A non-interactive
  attempt to activate a remote without verification exits 3 and uploads nothing.
- R-041-5 (MUST): Key rotation creates a new device identity. New snapshots use the new recipient set. The old
  identity stays in the keychain until the user confirms. `humona key rotate --reencrypt` re-encrypts the retained
  snapshots, and the old identity is removed only after that finishes.
- R-041-6 (MUST): On a new machine, `humona restore-key` accepts the recovery identity, and a keychain transfer
  is possible from an existing device. Without any identity, the command refuses with exit code 3 and a message
  that names what is missing. humona holds no escrow copy of any key.
- R-041-7 (MUST): The vault lock is off by default. When on, every note file under `memory/` is stored encrypted
  at rest, and unlocking uses the device identity from the keychain.
- R-041-8 (MUST): Enabling the vault lock is refused while any git remote is configured in plaintext mode (R-041-9).
- R-041-9 (MUST): The git provider's plaintext mode is opt-in. Enabling it requires `--accept-plaintext-remote`, and
  the command prints the remote host and states that repository history will be readable by that host. New setups
  default to encrypted git mode (Q1).
- R-041-10 (MUST): The encrypted envelope has a version header. A wrong identity is reported as `E_WRONG_KEY`, a
  damaged object as `E_CORRUPT`. A decryption failure is never skipped silently.
- R-041-11 (SHOULD): Key bytes are held in a zeroizing buffer and cleared after use.
- R-041-12 (MAY): A passphrase identity (age scrypt recipient) can unlock a headless machine that has no keychain.
- R-041-13 (MUST): While a vault is locked, no plaintext copy of a locked note body remains on disk after the
  daemon stops. Indexes of locked notes are dropped or encrypted.

## 7. Surfaces
### 7.1 CLI command and JSON output
```text
humona key status [--json]                       # device identity present, recovery verified, lock state
humona key rotate [--reencrypt] [--json]         # R-041-5
humona key recovery-check [--json]               # asks the user to type the recovery identity back
humona restore-key [--json]                      # new machine: prompts for the recovery identity
humona vault lock [--json]                       # R-041-7, R-041-8
humona vault unlock [--json]                     # keychain or passphrase (R-041-12)
humona sync encrypt [--name N] [--json]          # moves a plaintext git remote to encrypted mode (R-041-9)
humona sync add git --name N --url U --accept-plaintext-remote   # explicit plaintext mode
```
Exit codes: 0 success; 1 failure; 2 usage error; 3 refused by a safety rule (unverified recovery, plaintext
remote with lock, missing identity); 4 approval required (PRD-071).

Human output wording may change. The JSON keys above are stable within 4.0. Example:
```json
{ "schema": 1, "device_identity": "present", "recovery_verified": true, "lock": "off", "plaintext_remotes": [] }
```
The JSON never contains key material, not even a fingerprint of the secret key. A public recipient string is
allowed in `key status`.

### 7.2 MCP tool
- name: `key_status`; read-only: yes; input: none; output: the `key status` JSON.
- name: `vault_lock_status`; read-only: yes; input: none; output: lock state only.
- name: `vault_lock`; read-only: no; input: `on` (bool); output: the new state. Needs approval (PRD-071).
- No MCP tool performs recovery entry, key rotation or identity import. Those are CLI-only, because they
  take secret input from a terminal. The reference entry in `docs/spec/mcp-tools.md` says so.

### 7.3 Skill and slash command
- skill: `sync` (PRD-024) reports key and lock status and explains the trade-offs in chat; slash command: none
  of its own. The skill never asks for the recovery key or any key material in chat. It tells the user to run
  `humona key recovery-check` in a terminal.

## 8. Data and spec changes
- Vault schema: none. The vault's `.humona-schema.json` is unchanged.
- Memory Spec v1: a locked note is stored as an age-encrypted file with the same base name and `.age` suffix. The
  format of an unlocked note is unchanged (PRD-010 unchanged).
- Machine-local state: public recipient strings and key status only, in the state directory. No secret key.
- Envelope: age format with a humona header line (`humona-env: 1`) inside the encrypted stream so the version is
  checked after decryption. (Open question Q5 on whether the header should be outside the ciphertext.)
- Migration: none for unlocked 3.x vaults. A 3.x vault stays unlocked and plaintext until the user enables encryption.

## 9. Design notes

### 9.1 Recipients and keys
Every encrypted object is encrypted to a recipient set: the device recipient (keychain) and the recovery recipient
(shown once). Losing one device does not lose the data, provided the recovery identity was verified. Rotation changes
the recipient set (R-041-5).

```text
device identity  (X25519, OS keychain)  --+
                                           +-->  age recipients  -->  object  -->  provider
recovery identity (X25519, shown once) --+
```

Passphrase identity (R-041-12) is a third possible recipient for headless machines.

### 9.2 Object names
Object names are `HMAC-SHA256(key_name_secret, logical_name)` truncated to 128 bits, base32. The HMAC secret is
derived from the device identity and stored with it. A provider never sees a title or path (PRD-040 R-040-9).

### 9.3 Vault lock
Locked notes are stored as `<name>.md.age` under `memory/`. Trade-offs, written here for the user:

| Effect | Who is affected | Mitigation |
|---|---|---|
| Obsidian, VS Code, Typora and `grep` cannot open a locked note | every editor user | unlock first; the lock is per vault, not per note |
| `git diff` shows binary changes | users of git history | the encrypted git mode (R-041-9) is required for a lock |
| Hooks decrypt in the daemon; the hook budget (PRD-022) may grow | every prompt | decryption cache in memory while unlocked; measured in PRD-040 section 11 |
| Losing the keychain entry without the recovery key loses the locked vault | every locked user | recovery verified before lock is allowed (R-041-4 applies to lock too) |
| Index files of locked notes are dropped or encrypted | search speed after unlock | rebuilt on unlock (R-041-13) |

### 9.4 Threat model
| Actor | Capability | What holds | Residual risk |
|---|---|---|---|
| Sync provider operator | reads all stored objects | age ciphertext, keyed names | object sizes and counts are visible |
| Attacker with the provider account | downloads and deletes objects | ciphertext; no delete beyond retention by humona | deletion of all copies (mitigated by the local copy, PRD-040) |
| Thief with a locked laptop | reads disk | keychain requires login; lock encrypts notes at rest | an unlocked laptop with a logged-in session |
| Malware running as the user | reads keychain after prompt | none beyond the OS keychain's own prompt | out of scope for humona |
| Person at the screen | reads the recovery key when shown | shown once, never copied to the clipboard by humona | a visible screen during setup |
| Developer or maintainer of humona | none; no escrow | no key material held | losing both device and recovery key loses the data |

### 9.5 Alternatives rejected
- Server-side encryption by the provider. Rejected: the provider holds the keys; principle 5 needs client-side encryption.
- A humona-hosted key escrow. Rejected: no account, no telemetry by default (design section 12), and no operator
  who could read the data.
- One key stored in the vault. Rejected: the key would sync with the data.
- Encrypting every file in the vault always. Rejected: it breaks editors and grep for everyone who does not need it;
  the lock is opt-in.

### 9.6 Code locations
None in 3.x (no key code exists). New code in the Rust core (`core/src/crypto/`, per ADR 0007) and the
keychain access in `core/src/keychain.rs`. Crates to be pinned in ADR 0013 at P1 start, with the age crate and a
keyring crate that the design names (`keyring`).

### 9.7 Decisions that need an ADR
- ADR 0040 (proposed): age X25519 recipients, device identity in the OS keychain, recovery identity shown once,
  verification before upload (9.1, R-041-2 to R-041-4).
- ADR 0041 (proposed): the vault lock is opt-in encryption at rest, with the trade-offs in 9.3 (R-041-7, R-041-8, R-041-13).
- ADR 0004 (accepted): files are the truth. The encrypted locked note is still a file, so the decision holds.

## 10. Tests
| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-041-1 | security | R-041-1 | all four | a recording fake provider receives only age ciphertext for every object; a plaintext injection test (a debug flag that skips encryption) makes the test fail |
| T-041-2 | security | R-041-2 | all four | after setup, the vault, state directory, log files and fixtures contain no `AGE-SECRET-KEY` string; the keychain mock holds exactly one device identity |
| T-041-3 | integration | R-041-3 | all four | `key recovery-check` with a wrong typed value exits 3 and retries; with the right value it succeeds; the recovery string is printed once |
| T-041-4 | integration | R-041-4 | all four | activating a remote before recovery verification exits 3 with zero uploads (fake provider call count is 0) |
| T-041-5 | migration | R-041-5 | all four | after `key rotate --reencrypt`, every retained snapshot decrypts with the new identity; the old identity is removed only after the re-encryption completes |
| T-041-6 | integration | R-041-6 | all four | on a clean home directory, `restore-key` with the recovery identity yields a tree equal to the last snapshot; with no identity it exits 3 and writes nothing |
| T-041-7 | integration | R-041-7 | all four | lock off by default; with lock on, raw bytes of every note under `memory/` are not valid UTF-8 Markdown; unlock restores the original bytes |
| T-041-8 | integration | R-041-8 | all four | `vault lock` with a plaintext git remote configured exits 3 and changes no file |
| T-041-9 | integration | R-041-9 | all four | `sync add git` without `--accept-plaintext-remote` creates encrypted mode; with the flag, the output names the host and the files exposed |
| T-041-10 | unit | R-041-10 | all four | wrong identity gives `E_WRONG_KEY`; one flipped byte gives `E_CORRUPT`; no code path returns success for an undecryptable object |
| T-041-11 | unit | R-041-11 | all four | the key type implements a zeroize-on-drop check; the buffer is zero after the use function returns |
| T-041-12 | integration | R-041-12 | all four | a passphrase identity unlocks a fixture vault on a machine with the keychain mocked as absent |
| T-041-13 | security | R-041-13 | all four | with the lock on, after the daemon stops, a scan of the state directory finds no plaintext of a locked note body (fixture phrase) |

Failure and edge cases:
- T-041-1: an object of zero bytes is still encrypted (a header is present).
- T-041-2: a keychain that is locked or denies access leads to a clear message and no fallback to a file.
- T-041-5: rotation interrupted halfway leaves both identities in place and reports the state.
- T-041-6: a recovery identity from a different vault is refused with `E_WRONG_KEY`, not applied.
- T-041-10: a truncated envelope gives `E_CORRUPT`.

Coverage of requirements: R-041-1 T-041-1; R-041-2 T-041-2; R-041-3 T-041-3; R-041-4 T-041-4;
R-041-5 T-041-5; R-041-6 T-041-6; R-041-7 T-041-7; R-041-8 T-041-8; R-041-9 T-041-9; R-041-10 T-041-10;
R-041-11 T-041-11; R-041-12 T-041-12; R-041-13 T-041-13.

## 11. Performance budget
Proposals, not yet measured (Q6). Measured on a reference vault of 500 notes and about 10 MB, 10 runs, p95,
on all four platforms, in `tests/perf/`.

| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| Encrypt throughput for the reference vault | < 2 s total | warm, 10 runs, p95 | not yet measured |
| Decrypt on unlock (lock on, reference vault) | < 3 s | warm, 10 runs, p95 | not yet measured |
| Hook decrypt overhead per prompt with lock on | < 5 ms added | 200 warm runs, p95 | not yet measured |
| Key status (`key status --json`) | < 100 ms | warm, 10 runs, p95 | not yet measured |

## 12. Security and privacy
- Threat: plaintext reaches a provider through a code path that skips encryption. Mitigation: the handoff takes
  only the `Encrypted` type (a compile-time guard in Rust), and T-041-1 runs a recording fake. Test: T-041-1.
- Threat: the key lands in a log, a snapshot or a fixture. Mitigation: R-041-2 and a scan in T-041-2.
- Threat: recovery key shown on screen is photographed. Mitigation: shown once, never copied by humona, the user
  is told to store it offline. Residual risk stated in section 9.4.
- Threat: a lost recovery key and a lost device make the data unreadable. Mitigation: verification before any
  upload (R-041-4). The data cannot be recovered by humona; this is stated in setup and in `docs/security.md`.
- Threat: a plaintext git remote exposes history. Mitigation: opt-in with a warning (R-041-9), and the lock is
  refused with it (R-041-8). Test: T-041-8, T-041-9.
- Threat: a locked vault leaves plaintext in indexes or caches. Mitigation: R-041-13. Test: T-041-13.
- Stored where: device identity in the OS keychain; recovery identity nowhere (shown once); encrypted objects at
  each provider and in `local`; lock state in the state directory.

## 13. Rollout and migration
- Default: no encryption for an existing 3.x vault until the user runs `key` setup. For a new install, encryption
  is set up at the first remote, not at install (local backup stays on the same disk, PRD-040 ADR 0011).
- The first cloud setup is the only point where key creation is offered. It can be skipped only by choosing no remote.
- Rollback: `humona sync encrypt --decrypt-to-plaintext` is not offered. Rollback of encryption means decrypting all
  retained snapshots to a new directory with `backup export` and removing the remote. Locked vaults are unlocked
  before any rollback step.
- Migration tests: T-041-5 (tests/migration).

## 14. Audit checklist
- [ ] PASS  [ ] FAIL  Every requirement in section 6 has at least one passing test in section 10.
- [ ] PASS  [ ] FAIL  Every test in section 10 is named after a requirement it proves (no orphan tests).
- [ ] PASS  [ ] FAIL  Tests fail when the feature is removed (mutation check on the key paths named below).
- [ ] PASS  [ ] FAIL  No behaviour outside section 1 and section 6 was added (scope check against the diff).
- [ ] PASS  [ ] FAIL  docs/spec, CLI/JSON reference, MCP reference and skill text match the behaviour.
- [ ] PASS  [ ] FAIL  Section 11 budgets measured on all four platforms and met, or Mesut has confirmed a new number.
- [ ] PASS  [ ] FAIL  Section 12 security cases all have passing tests.
- [ ] PASS  [ ] FAIL  Migration tests still green (tests/migration/) and rollback verified.
- [ ] PASS  [ ] FAIL  Full suite green on all four platforms; no regression against the last release.
- [ ] PASS  [ ] FAIL  CHANGELOG entry written; ADR exists for every decision in section 9.
- Key mutation paths for this PRD: (a) the encryption step before the provider handoff (R-041-1, killed by
  T-041-1); (b) the recovery-verification gate before upload (R-041-4, killed by T-041-4); (c) the plaintext-remote
  refusal in the lock command (R-041-8, killed by T-041-8); (d) the wrong-key versus corrupt distinction
  (R-041-10, killed by T-041-10).

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Users lose data with both device and recovery key | med | high | verification gate (R-041-4); clear warning in setup and docs |
| Vault lock is enabled by users who do not expect editors to break | med | med | opt-in; the trade-off table in 9.3 shown before enabling |
| Keychain APIs differ across Linux desktops without a Secret Service | med | med | clear error; passphrase identity as the fallback (R-041-12) |
| The age and keyring crates change API before P4 | med | low | pinned in ADR 0013 at P1 start |
| This PRD is larger than phase P4 allows | med | med | the vault lock can move to a later phase if P4 is at risk (Q3) |

## 16. Open questions
- Q1: Default git mode for new setups: encrypted (proposed, R-041-9) or plaintext to match 3.x. Decided by: Mesut. **Decided 2026-11-30 (Mesut): encrypted by default for new setups (R-041-9); plaintext only as an explicit choice.**
- Q2: Is the recovery identity shown as a single age secret string, or as a short passphrase-protected file? Options:
  string (proposed), file. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q3: Whether the vault lock ships in 4.0-beta or in a later step of P4. Options: P4 (proposed), 4.x. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q4: Passphrase identity in 4.0-beta (R-041-12 is MAY). Decided by: Mesut. **Decided 2026-11-30 (Mesut): no passphrase identity in 4.0-beta; keychain identity plus recovery string only.**
- Q5: Envelope header inside or outside the ciphertext. Inside (proposed) hides the version from observers; outside
  allows a reader to choose the code path without decrypting. Decided by: Mesut, at P4 start.
- Q6: Confirm the section 11 budgets after a P4 baseline. Decided by: Mesut.
- Q7: Key rotation cadence: never automatic (proposed), or a reminder every year. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q8: Team keys (4.x) need a separate PRD; confirm that this PRD defines only single-user keys. Decided by: Mesut. **Decided 2026-11-30 (Mesut): confirmed: single-user keys only; team keys get their own PRD.**

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.0 | Approved by Mesut. Questions in section 16 that wait for a measurement, spike or phase start stay open and are decided when that point comes | Mesut (approval) |
| 2026-11-30 | 0.3 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.2 | Opus review: proposed ADR numbers renumbered to the global registry (docs/adr/README.md) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft written with `docs/templates/prd.md`; drafted by Claude (Haiku), review pending | Claude (draft), Mesut (review pending) |
