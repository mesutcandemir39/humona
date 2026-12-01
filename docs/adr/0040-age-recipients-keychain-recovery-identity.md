---
status: proposed
date: 2026-11-27
deciders: [Mesut]
---

# 0040: age X25519 recipients, keychain identity, recovery identity

## Context and Problem Statement

humona 3.x has no encryption. `sync_push()` pushes the vault's git history in plaintext, and the only
protection is a `.gitignore` that excludes `memory/private/`, which does not protect any other note from a
remote. PRD-040 sends encrypted objects to every provider, so humona needs an encryption format, a place for
the secret key that is not the vault, and a recovery path so that losing one device does not lose the data.
The design (section 11) names age and a key in the keychain. The question is how keys are created, stored,
recovered and verified before any data leaves the machine.

## Decision Drivers

* The secret key never sits in the vault, a state file, a log or a snapshot (PRD-041 R-041-2).
* A user who loses one device can still read the data, provided the recovery identity was verified (goal G3).
* No upload happens before the recovery identity is verified (R-041-4).
* humona holds no escrow copy of any key (no telemetry, no account; design section 12).
* Libraries exist for the format and the keychain on all four targets (macOS x64 and arm64, Windows x64, Linux x64).

## Considered Options

* Option 1: age X25519 recipients. A device identity in the OS keychain and a recovery identity shown once; every object is encrypted to both; upload is blocked until the recovery identity is typed back.
* Option 2: Server-side encryption by the provider (the provider holds the keys).
* Option 3: One key derived from a user passphrase, with no device identity and no keychain.

## Decision Outcome

Chosen option: "Option 1: age X25519 recipients with a keychain device identity and a verified recovery identity",
because it gives client-side encryption (principle 5), keeps the secret in the OS keychain, and survives the
loss of one device only if the recovery identity was verified before any upload. Option 2 gives the provider
the keys, which breaks principle 5. Option 3 depends on one passphrase for every device and gives no keychain
protection and no per-device revocation.

### Consequences

* Good: every object is ciphertext before it reaches a provider, and T-041-1 checks this with a recording fake.
* Good: the secret key is in the OS keychain only, and T-041-2 checks that no key string appears in vault, state or logs.
* Good: a verification gate before upload means setup cannot finish without the recovery identity matching (T-041-3, T-041-4).
* Good: a new machine restores from the recovery identity alone (T-041-6).
* Bad: if both the device and the recovery identity are lost, the data is unreadable and humona cannot recover it. This must be stated in setup and in `docs/security.md`.
* Bad: keychain behaviour differs across Linux desktops without a Secret Service; the passphrase fallback (R-041-12) is a MAY and is open (PRD-041 Q4).
* Bad: the shape of the recovery identity (Q2) was decided on 2026-11-30 as a single age secret string; whether the envelope header sits inside or outside the ciphertext (Q5) is still open.

### Confirmation

* Checked by: T-041-1 (recording fake sees only ciphertext; a plaintext debug flag makes the test fail), T-041-2
  (no `AGE-SECRET-KEY` string in vault, state, logs or fixtures; one device identity in the keychain mock),
  T-041-3 (recovery check retries on a wrong value and prints the recovery string once), T-041-4 (activation before
  verification exits 3 with zero uploads), T-041-6 (restore on a clean home directory reproduces the tree), T-041-10
  (`E_WRONG_KEY` and `E_CORRUPT` are distinct; no silent skip), and T-041-12 (passphrase identity, if shipped).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. Questions still open keep this ADR proposed.

* PRD-041 Q2: decided: the option PRD-041 proposes (see its section 16).
* PRD-041 Q4: decided: no passphrase identity in 4.0-beta; keychain identity plus recovery string only.
* PRD-041 Q5: still open (waits for a measurement, a spike or a phase start).

## Pros and Cons of the Options

### Option 1: age X25519 recipients, keychain identity, verified recovery identity

* Good, because encryption is client-side and the keys stay on the user's devices and in the user's hands.
* Good, because the verification gate makes the recovery path real before any data leaves.
* Bad, because the recovery identity is shown once and must be stored offline by the user.

### Option 2: Provider-side encryption

* Good, because the provider handles key management and nothing is needed on the device.
* Bad, because the provider can read every note, which breaks principle 5 and the threat model in PRD-041 section 9.4.

### Option 3: One passphrase-derived key

* Good, because one secret is simple to explain and works on headless machines.
* Bad, because the passphrase is the only secret; a weak passphrase exposes every object, and there is no device-level revocation.
* Bad, because no keychain protection applies, so the key is held in the user's memory or a file.

## More Information

* Related: PRD-041 (sections 6, 7.1, 9.1, 9.2, 9.4, 10, 12, 16), PRD-040 (R-040-9, R-040-13, R-040-14), ADR 0011 (local backup, encryption set up at first remote), ADR 0013 (crate versions pinned at P1 start), design section 11.
* Revisit: at P4 start (Q5 is decided there), or if a target has no usable keychain in practice.
