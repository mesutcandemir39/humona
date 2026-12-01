---
status: proposed
date: 2026-11-27
deciders: [Mesut]
---

# 0056: Distribution channels and their order

## Context and Problem Statement

PRD-091 must deliver humona 4.0 through several channels: GitHub release archives, install scripts, a Homebrew
tap, npm and PyPI wrappers that carry the Rust binary, winget, and Linux packages. Each channel adds a trust
boundary and a maintenance cost, and each has its own open question (a token for the Homebrew tap, cargo-dist
coverage of npm and PyPI, accepted installer types for winget, and whether .deb and .rpm ship in 4.0). The
order in which channels go live decides which ones are tested and supported at GA. The unsigned-build decision
of ADR 0009 applies to every channel, and the 3.x packages on npm and PyPI remain in use.

## Decision Drivers

* Every channel must be testable on its own, with the installed binary's SHA-256 equal to the release artifact (T-091-28).
* No package is published from a bare directory, and no stored publish token is used where trusted publishing exists (PRD-091 section 9.3, section 12).
* A user can install without a package manager, so the GitHub archive and install script must exist before any registry channel.
* Maintenance load at GA must fit the team; a channel that cannot be kept green is not shipped at GA.
* The 3.x packages and their names must keep working for 3.x users (PRD-091 section 9.3, PRD-090 Q8).

## Considered Options

* Option 1: Staged order. GitHub archives and install scripts first, then Homebrew, then npm and PyPI wrappers, then winget, then Linux packages, each gated by its own tests.
* Option 2: All channels at GA, published together from one release workflow.
* Option 3: Archives and install scripts only at 4.0, with every package manager deferred to 4.x.

## Decision Outcome

Chosen option: "Option 1: Staged order", because it gives users a working install path at the first release, lets
each channel's tests (T-091-3 to T-091-10) gate that channel alone, and limits the number of stored or delegated
credentials that exist at once. The order is proposed, not accepted, because the mechanisms of three channels are
still open: the Homebrew token (PRD-091 Q1), cargo-dist coverage of npm and PyPI (Q2, which decides whether the
`packaging/` build scripts are kept for those two) and winget installer types (Q3). The Linux package and glibc
questions (Q4, Q12) are also open and do not change the order of the first two channels.

### Consequences

* Good: the GitHub archive and install script give a working install path before any registry channel is live (T-091-1, T-091-3).
* Good: each channel is verified against the same release SHA-256, so a mismatch in one channel is caught before announcement (T-091-28).
* Good: trusted publishing is used for npm and PyPI, so no registry token is stored (PRD-091 section 12; T-091-8).
* Bad: the Homebrew tap needs a token or an app with write access to the tap repository, an exception to the no-stored-token rule until PRD-091 Q1 is decided (T-091-6 and the token lint owned by ADR 0014).
* Bad: the 4.0 npm and PyPI packages reuse the 3.x names, so the 3.x and 4.0 lines must be separated by PRD-090 Q8 before GA; until then the names are not final.
* Bad: winget may refuse an unsigned installer, so the portable archive may be the only winget route at GA (PRD-091 Q3; T-091-9).
* Bad: staging means that some channels arrive after GA, so the release notes must say which channels are live.

### Confirmation

* Checked by: T-091-3 (install script, no hook, no sudo), T-091-5 (PowerShell, PATH unchanged without the switch),
  T-091-6 (Homebrew install, upgrade, uninstall), T-091-7 (npm, no lifecycle script), T-091-8 (PyPI wheel and
  `PACKAGED` marker), T-091-9 (winget validator), T-091-10 (.deb and .rpm, if Q12 includes them), and T-091-28
  (every channel's binary SHA-256 equals the release artifact).
* The channel order is checked in the release audit at each release (PRD-091 section 14).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. Questions still open keep this ADR proposed.

* PRD-091 Q1: decided: a GitHub App scoped to the tap repository (no long-lived token).
* PRD-091 Q2: still open (waits for a measurement, a spike or a phase start).
* PRD-091 Q3: still open (waits for a measurement, a spike or a phase start).
* PRD-091 Q4: still open (waits for a measurement, a spike or a phase start).
* PRD-091 Q12: decided: .deb, .rpm and AppImage are deferred to 4.x; 4.0 ships the Linux archive and the install routes.

## Pros and Cons of the Options

### Option 1: Staged order

* Good, because the first release has a working channel that needs no registry account.
* Good, because a failing channel delays only itself.
* Bad, because the release process has to track which channels are live for each version.

### Option 2: All channels at GA

* Good, because every channel is announced at once, with one set of release notes.
* Bad, because every registry, tap and index must be ready on the same day, and one failure blocks all of them.
* Bad, because all stored credentials and publishing paths are exercised at the riskiest moment.

### Option 3: Archives and install scripts only at 4.0

* Good, because it has the smallest trust surface and the lowest maintenance cost.
* Bad, because users who rely on npm or PyPI for 3.x have no 4.0 route until 4.x.
* Bad, because the package-manager channels that PRD-091 lists as goals (section 3) are deferred without a reason recorded there.

## More Information

* Related: PRD-091 (sections 9.1 to 9.4, 9.10, 12, 16 Q1 to Q4 and Q12); PRD-090 (Q8, names for 3 versus 4); ADR 0009
  (unsigned builds); ADR 0014 (CI and release supply chain, reserved); ADR 0057 (update and rollback model).
* Revisit: when PRD-091 Q1 and Q2 are decided at P7 start; revisit if a registry changes its trusted-publishing rules.
