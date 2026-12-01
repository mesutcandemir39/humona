---
status: proposed
date: 2026-11-27
deciders: [Mesut]
---

# 0057: Update and rollback model

## Context and Problem Statement

humona 4.0 ships a Rust binary (`humona`, with `humonad` as the daemon) and a vault whose schema can change between
versions. Users need to upgrade without losing their memory and to roll back when an upgrade breaks a working setup.
PRD-091 section 9.5 describes a manual upgrade with a health check and a restore, and PRD-091 section 9.9 rejects
silent automatic updates. The update path touches the user's binary, `settings.json` and the vault, so its rules
must be fixed before `humona upgrade` and `humona rollback` are written. Two questions are still open: whether
`humonad` is stopped during the swap on Windows (PRD-091 Q6, with PRD-022), and whether an opt-in automatic apply
exists (Q5, default off).

## Decision Drivers

* The user's vault and `settings.json` are never changed by an upgrade or a rollback, except by restoring a byte copy taken before the upgrade (T-091-14).
* No binary is replaced without the user asking for it (design principle 6; PRD-091 section 9.9; T-091-16).
* A download is accepted only if its SHA-256 matches the release manifest, and a yanked version is refused (T-091-13).
* A rollback must not open a vault written by a newer schema than the restored binary can read (T-091-15).
* The update check reveals nothing about the user beyond the version and the target (T-091-29).
* Windows locks a running executable, so the swap must work with a running daemon (PRD-091 section 9.5).

## Considered Options

* Option 1: Manual reinstall only. No upgrade command; the user downloads and replaces the binary.
* Option 2: Explicit upgrade with a kept previous binary, a health check and a restore (`humona upgrade --yes`, `humona rollback`).
* Option 3: Automatic apply by default on a schedule.
* Option 4: Opt-in automatic apply, off by default (PRD-091 Q5).

## Decision Outcome

Chosen option: "Option 2: Explicit upgrade with a kept previous binary, a health check and a restore", because it is
the only option that gives a verified, reversible change that the user asks for, and it fits the rule that a silent
change of the binary is forbidden (PRD-091 section 9.9). The decision is proposed, not accepted, because two details
depend on open questions: whether `humonad` is stopped during the Windows swap (PRD-091 Q6, decided with PRD-022), and
the exact flag set after the 3.x-to-4.0 change (Q7, with PRD-090). Option 4 is not chosen now; if PRD-091 Q5 adds an
opt-in key later, that is a separate decision that keeps Option 2's checks as the only path.

The model, as PRD-091 section 9.5 describes it:

* `humona upgrade --check` reads the release manifest and compares versions; it changes nothing.
* `humona upgrade --yes` fetches the archive, verifies SHA-256, refuses yanked versions, keeps the current binary as
  `humona.prev`, swaps, and runs `humona doctor` on the new binary.
* If doctor fails, the previous binary is restored automatically, the reason is reported, and the command exits non-zero.
* `humona rollback` restores `humona.prev`, but refuses when the vault schema is newer than the restored binary (R-091-14).

### Consequences

* Good: a failed upgrade leaves the previous binary and an unchanged `settings.json` (T-091-14).
* Good: a rollback that would damage the vault is refused, and every file hash is kept (T-091-15).
* Good: a yanked or wrong-checksum version cannot install (T-091-13).
* Good: an update check sends only version and target, and nothing when checks are off (T-091-29).
* Bad: binaries are unsigned in 4.0 (ADR 0009), so integrity rests on the SHA-256 in the manifest and on provenance verified at release (T-091-18); a compromised release host is not caught by the client.
* Bad: the user must run the upgrade command; users who never run it stay on an old version, and security fixes depend on them running it.
* Bad: on Windows the new binary takes effect at the next `humonad` start unless Q6 chooses a stop-and-restart, so the user may see the old version until restart.

### Confirmation

* Checked by: T-091-13 (wrong checksum and yanked refused; valid version installs), T-091-14 (doctor failure restores
  the previous binary; `settings.json` byte-identical; `humona rollback` restores on request), T-091-15 (schema refusal
  with unchanged hashes), T-091-16 (`upgrade` without `--yes` only reports; hash unchanged), and T-091-29 (update-check
  payload contains only version and target).
* The Windows swap is checked by T-091-14 on W-x64, as PRD-091 section 10 describes.

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. Questions still open keep this ADR proposed.

* PRD-091 Q5: decided: an opt-in key for automatic apply; default off (R-091-15).
* PRD-091 Q6: decided: stop and restart `humonad` around the swap.
* PRD-091 Q7: still open (waits for a measurement, a spike or a phase start).

## Pros and Cons of the Options

### Option 1: Manual reinstall only

* Good, because there is no update code to write, test or secure.
* Bad, because a user cannot roll back, and the upgrade is not checked by any health step.
* Bad, because it conflicts with the 4.0 goal of a restorable upgrade (PRD-091 section 9.5).

### Option 2: Explicit upgrade with kept binary and restore

* Good, because each step is checked and reversible, and the user chooses when the change happens.
* Good, because the schema refusal protects the vault from a rollback to an older binary.
* Bad, because it needs a manifest, a health check and a restore path to be tested on three platforms.

### Option 3: Automatic apply by default

* Good, because users get fixes without an action.
* Bad, because a silent change of the binary is what the design forbids (principle 6, section 17 answer 8 of the design).
* Bad, because a bad release reaches every user before anyone can react.

### Option 4: Opt-in automatic apply, off by default

* Good, because users who want automatic updates can have them.
* Neutral, because it reuses the same checks as Option 2 and only changes when they run.
* Bad, because a scheduled task that replaces a binary needs its own permission and audit rules, which PRD-091 does not yet write.

## More Information

* Related: PRD-091 (sections 9.5, 9.9, 10, 12, 16 Q5 to Q7); PRD-090 (3.x-to-4.0 migration, rollback of the vault);
  PRD-022 (`humonad` lifecycle, Q6); ADR 0009 (unsigned builds); ADR 0056 (distribution channels, which carry the same
  manifest).
* Revisit: when PRD-091 Q5 and Q6 are decided; revisit if the update check has to change its payload or the schema
  marker changes format.
