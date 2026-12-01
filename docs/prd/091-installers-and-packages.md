---
id: "091"
title: "Installers and packages"
status: approved
version: "4.0"
phase: "P7"
owner: "Mesut"
created: 2026-11-27
updated: 2026-12-01
depends_on: ["000", "021", "022", "023", "080", "090"]
adrs: ["0009", "0014", "0056", "0057"]
---

# PRD-091: Installers and packages

## 1. Summary
PRD-091 defines how humona 4.0 reaches users on macOS x64 and arm64, Windows x64 and Linux x64: release
artifacts built by cargo-dist, an install script for POSIX shells and one for PowerShell, Homebrew, npm and
PyPI wrappers, winget, optional Linux packages, and the control panel installers from PRD-080. It also
defines updates with rollback, the supply-chain outputs (CycloneDX SBOM, SLSA provenance, OpenSSF
Scorecard), and the user documentation in the Diataxis structure. All builds are unsigned for 4.0
(ADR 0009), and each user gets first-run guidance for their OS. Uninstall never touches the vault. The
measurable result: the same binary bytes, with the same SHA-256, come from every channel, and an install,
an upgrade, a rollback and an uninstall pass on all four platforms.

## 2. Problem
Observed in the 3.x repository (packaging numbers as recorded in `packaging/README.md`, measured 2026-10-21):

- Two registries exist today: PyPI and npm. Both carry the Python engine with a staged mini-checkout
  (`packaging/payload.py`, `packaging/README.md`). The packages are reserved names at version `0.0.1`
  and the working release is 3.0.1 (`release.json`, `latest`). They measured 33 files on PyPI and 24 files,
  102 KB on npm, and `humona doctor` passed 22/22 after install (`packaging/README.md`, measured 2026-10-21).
- The payload approach exists because the 3.x engine is one Python file that needs a checkout around it
  (`CODE = parents[1]`). The 4.0 engine is a Rust binary (ADR 0001), so the payload is not needed for the
  binary. The `PACKAGED` marker is still needed for `humona upgrade` and the vault fallback
  (`packaging/README.md`), so the 4.0 wrappers must keep that marker's meaning.
- There is no binary release process, no install script, no Homebrew formula, no winget manifest and no
  SBOM or provenance today. The release checklist (PRD-000 section 9.10) names these steps, and no file in
  the repository implements them yet. `.github/workflows/release.yml` publishes the two registries by
  trusted publishing (`packaging/README.md`).
- `humona doctor` in 3.x has no JSON output (`engine/humona.py:3863`). The install verification step
  therefore cannot compare machine-readable results until PRD-021 adds it.
- Unsigned builds raise OS warnings on first launch. No guidance exists, so a first-time user has no path
  forward on macOS or Windows.

No user has installed 4.0 yet, so there is no install-failure evidence. The evidence that exists is the
packaging measurement above and the release checklist. The measurements that will produce more evidence are
the clean-machine install tests in section 10 at P7.

## 3. Goals
- G1: Four platforms, one binary per target, built on the four runners of PRD-000 section 9.7 and published
  as release artifacts with SHA-256 checksums.
- G2: Each channel (GitHub release, install script, Homebrew, npm, PyPI, winget, Linux packages, panel
  installers) installs the same bytes, checked by SHA-256.
- G3: Install, upgrade, rollback and uninstall work on each platform and each channel, and uninstall leaves
  the vault untouched.
- G4: Updates verify the release manifest and checksums, never apply silently by default, and roll back when
  the new version fails its health check.
- G5: Every release ships an SBOM, SLSA provenance and a recorded Scorecard result.
- G6: User documentation exists in the Diataxis structure, and its commands are executed in CI.

## 4. Non-goals
- Code signing and Apple notarisation for 4.0. Deferred by ADR 0009; the decision is recorded before GA
  (R-091-24) and may be deferred again with a reason.
- Mac App Store, Microsoft Store, Flatpak and Snap distribution. Not in the design; a future PRD would own them.
- A system-wide Linux package repository (apt or dnf repository hosting). The `.deb` and `.rpm` files are
  release artifacts only.
- Telemetry and crash reporting. Not in the design (design section 12).
- The control panel's own features, screens and accessibility. Owned by PRD-080. This PRD owns its packaging
  and update.
- Migration from 3.x. Owned by PRD-090. This PRD covers the binary and the wrappers only.
- Team vault installers, and the 4.x paid cloud tier. Out of 4.0.
- Hosting a package index for third parties. The registries and winget are the only public indexes.

## 5. Users and real scenarios
Users: a new user on any of the four platforms; a user who already has Homebrew or Node.js and prefers their
package manager; a Python user who uses pip; a Windows user who uses winget; a user who must verify what they
installed; a support engineer who asks the user for install details; Mesut as release manager.

- S1: Given a macOS arm64 machine with no humona, when the user runs the install script from the release page
  and then `humona init` (PRD-021), then the binary is in a user directory, its SHA-256 matches the release, no
  hook was written before `init`, and `humona doctor --json` reports the install.
- S2: Given a Windows x64 machine, when the user runs the PowerShell installer, then the binary is installed
  without administrator rights, the PATH change is printed and not made unless the user passes the flag, and a
  first-run message explains "Windows protected your PC".
- S3: Given a user on Homebrew, when they run `brew upgrade humona` after a release, then the same binary bytes
  as the release are installed and the previous version is kept until the new one passes `humona doctor`.
- S4: Given a release with a bad health check, when `humona upgrade` applies it, then the previous binary is
  restored automatically, `settings.json` is byte-identical to its state before the upgrade, and the user sees
  the reason.
- S5: Given a user who wants to remove humona, when they run `humona uninstall`, then the binaries and the hook
  block are removed, and the vault tree is byte-identical to its state before the command.

## 6. Requirements
- R-091-1 (MUST): cargo-dist builds the CLI and `humonad` for four targets (`aarch64-apple-darwin`,
  `x86_64-apple-darwin`, `x86_64-pc-windows-msvc`, `x86_64-unknown-linux-gnu`) on the four runners of PRD-000
  section 9.7, and publishes each archive with a SHA-256 checksum file.
- R-091-2 (MUST): The Linux binary is built on a stated glibc baseline (proposal: the oldest Ubuntu LTS still
  supported at release, Q4) and runs in a clean container of that distribution.
- R-091-3 (MUST): The POSIX install script (`sh`) detects the target, downloads the archive from the release,
  verifies its SHA-256, installs into a user-writable directory without sudo, is idempotent, prints the PATH
  line to add, and never writes hooks or settings.
- R-091-4 (MUST): The PowerShell install script gives the same guarantees on Windows x64, runs without
  administrator rights, and changes the user PATH only when the user passes an explicit flag.
- R-091-5 (MUST): A Homebrew formula installs the CLI on macOS x64, macOS arm64 and Linux x64, and `brew upgrade`
  and `brew uninstall` work. The formula's SHA-256 values equal the release's.
- R-091-6 (MUST): The npm package installs the platform binary through per-platform optional dependencies. It
  has no `postinstall` script, downloads nothing and compiles nothing at install time (the rule in
  `packaging/README.md`).
- R-091-7 (MUST): PyPI platform wheels contain the binary and a console script. No source distribution is
  published for 4.0. The `PACKAGED` marker keeps its meaning, so `humona upgrade` names the registry and the vault
  fallback works as `packaging/README.md` describes.
- R-091-8 (MUST): A winget manifest for the Windows x64 artifact passes winget's manifest validation, and its
  SHA-256 equals the release's. Whether winget accepts an unsigned installer type is Q3.
- R-091-9 (SHOULD): `.deb` and `.rpm` packages for the CLI are built for Linux x64 and install the same binary.
- R-091-10 (MUST): The control panel (PRD-080) has an installer for each platform built by the Tauri bundler:
  a disk image for macOS (x64 and arm64), an installer for Windows x64, and an AppImage or `.deb` for Linux x64.
  All are unsigned.
- R-091-11 (MUST): Every release note and every install page states that the binaries are unsigned, gives the
  SHA-256 check command, and gives the first-run steps for each OS. The text is generated from one source
  file, so the release notes and the docs match.
- R-091-12 (MUST): `humona upgrade` reads the release manifest (`release.json` at the release tag, schema in
  `docs/release.md`), downloads the archive, verifies its SHA-256, and refuses any version listed in `yanked`.
- R-091-13 (MUST): Before the swap, the previous binary is kept. After the swap, the new binary runs
  `humona doctor`. If the check fails, the previous binary is restored automatically and the reason is shown.
  `humona rollback` restores the previous binary on request. The rollback leaves `settings.json` byte-identical
  to its state before the upgrade (design section 13).
- R-091-14 (MUST): Rollback refuses when the vault schema on disk is newer than the restored binary supports,
  and it names the backup to restore (PRD-040). The refusal does not change any file.
- R-091-15 (MUST): By default, `humona upgrade` only checks and reports. It replaces the binary only when the
  user runs the upgrade command with `--yes`, or when the user has turned on automatic apply in config (a
  MAY-level option, Q5). No release is applied silently.
- R-091-16 (MUST): Each release has a CycloneDX JSON SBOM that lists every Rust crate in `Cargo.lock` and every
  npm dependency of the panel build. It validates against the CycloneDX JSON schema in CI.
- R-091-17 (MUST): Each artifact has SLSA provenance. The release job verifies it with the verifier before the
  announcement step, and the release fails if verification fails.
- R-091-18 (MUST): The OpenSSF Scorecard is run on the public repository for each release. The score and the
  failing checks are recorded in the release audit (`docs/audit/release-<version>.md`).
- R-091-19 (MUST): `humona uninstall` removes the installed binaries, the hook block that `humona init` wrote
  (restoring the pre-install `settings.json` content), and the PATH line only when the install script added it.
  It never touches the vault (`memory/` and the configured vault location). Keychain entries stay unless the
  user passes `--purge-keys`.
- R-091-20 (MUST): User documentation lives in `docs/user/` in four Diataxis quadrants: `tutorials/`,
  `how-to/`, `reference/`, `explanation/`. Support material lives in `docs/user/support.md`. `docs/README.md`
  links each page.
- R-091-21 (MUST): The reference pages for commands, flags, exit codes and configuration keys are generated from
  the CLI registry. A committed reference that differs from the generated one fails the build.
- R-091-22 (MUST): Every command shown in a tutorial or a how-to is run by the documentation test job on the four
  platforms. A command that fails fails the build.
- R-091-23 (SHOULD): The support page names only commands that exist in the reference. It states that humona
  sends no telemetry and lists the diagnostics a user may attach (`humona doctor --json`, the version, the OS).
- R-091-24 (MUST): Before the 4.0 GA tag, an ADR records the decision on Apple notarisation and Windows signing:
  either a signing plan with a date, or a deferral with a reason. ADR 0009 is superseded or confirmed at that
  point.
- R-091-25 (MUST): The release workflow implements the steps of PRD-000 section 9.10 in order, and a lint on the
  workflow file checks the order.
- R-091-26 (MUST): The binary inside each channel has the same SHA-256 as the GitHub release artifact for the same
  target. A test compares them for every channel.
- R-091-27 (MUST): The update check sends only the current version and the target triple. It sends no user
  identifier, no cookie and no vault information, and it sends nothing when the user has turned checks off.

## 7. Surfaces
### 7.1 CLI command and JSON output
The command set this PRD depends on is owned by PRD-021 and PRD-022. This PRD adds the install-time and
update-time commands below. Each one has a `--json` form.

```text
humona upgrade [--check] [--yes] [--json]        # exit 0 ok or up to date; 1 failed or refused; 3 yanked or not allowed
humona rollback [--json]                          # exit 0 restored; 1 refused (schema newer) or failed
humona uninstall [--purge-keys] [--dry-run] [--json]  # exit 0 removed; 1 failed; never touches the vault
humona version --json                             # binary version, target, build commit, channel
```

```json
{ "schema": 1, "ok": true, "action": "upgrade",
  "from": "4.0.0", "to": "4.0.1", "target": "aarch64-apple-darwin",
  "sha256_verified": true, "rolled_back": false,
  "reason": null }
```

`humona upgrade` and `humona version` are new in 4.0. The 3.x `upgrade` (git- or registry-based, with
`--check`, `--yes`, `--skip-tests`, `--verify-tags`) is replaced; its flags are kept where they still apply,
and the change is a MAJOR change under VERSIONING.md. The exact flag set is confirmed in PRD-090 (Q7).

### 7.2 MCP tool
Not applicable. Installing, upgrading and uninstalling are machine-level operations that an AI session should
not do unprompted. Read-only status is available through `humona version --json`, which PRD-023 may expose
later as a read-only MCP tool.

### 7.3 Skill and slash command
Not applicable. No skill installs or updates the binary. The `humona-brain` skill may tell the user that an
update is available (from `humona upgrade --check --json`), and it does not apply one.

## 8. Data and spec changes
- Vault schema: none. The vault is not touched by install, upgrade or uninstall except through rollback
  refusal logic (R-091-14), which reads the schema marker only.
- Memory Spec v1: none.
- Installed paths (new, documented in `docs/user/reference/install-paths.md`):
  - macOS and Linux: binaries in `~/.local/bin` (install script default) or the Homebrew prefix.
  - Windows: binaries in `%LOCALAPPDATA%\Programs\humona`.
  - Previous binary kept as `humona.prev` beside the current one until the new version passes `humona doctor`.
- Config: `update.check` (default on, checks only) and `update.apply` (default off, MAY), in the same config file
  as the other keys (PRD-021).
- Release metadata: `release.json` gains no new key in this PRD; the keys `latest`, `min_supported` and
  `yanked` are used as written in `release.json` today.
- Repository: `packaging/` gets cargo-dist configuration and the install scripts; `docs/user/` is new; the release
  workflow `.github/workflows/release.yml` is extended in the public repository only (the private repository has
  no `.github/workflows/`, PRD-000 R-000-9).

## 9. Design notes
### 9.1 Build and artifact flow
```text
tag vX.Y.Z (public repo)
  -> cargo-dist: CLI + humonad archives for 4 targets, sha256 files, install.sh, install.ps1, Homebrew formula
  -> panel bundles (PRD-080): dmg (x64, arm64), installer (win x64), AppImage / deb (linux x64)
  -> wrappers: npm (per-platform optional deps), PyPI (platform wheels), winget manifest, deb and rpm
  -> SBOM (CycloneDX) for each artifact set
  -> SLSA provenance for every artifact; verified before announce
  -> Scorecard run on the public repo; result recorded in docs/audit/release-<version>.md
  -> channels: GitHub release, install scripts, Homebrew tap, npm, PyPI, winget (PR to the community index)
```

### 9.2 Why cargo-dist
cargo-dist builds the four targets, the archives, the checksums, the shell and PowerShell installers and the
Homebrew formula from one configuration, and it runs in the release workflow. Its npm and PyPI support is not
relied on until verified (Q2): the wrappers are built by `packaging/` scripts that follow the existing rule
that no package is published from a bare directory.

### 9.3 npm and PyPI wrappers without payload
The 3.x wrappers carry the Python engine and a mini-checkout (`packaging/payload.py`). The 4.0 wrappers carry the
Rust binary, so the payload is not needed for the binary. What stays:
- The build script for each registry (`packaging/npm/build.py`, `packaging/pypi/build.py`), so a bare publish
  from a directory is still impossible.
- The `PACKAGED` marker with the same name and meaning, so `humona upgrade` names the registry and the vault
  fallback works.
- The rule that the version comes from the engine (`release.json` and `humona version`), so the registries cannot
  drift apart.
- The trusted publishing path (`.github/workflows/release.yml`).
The 3.x packages stay published for 3.x users; the 4.0 packages publish under the same names and a new major
version, and PRD-090 decides how `npm install -g humona@3` and `pip install humona==3.*` keep working (Q8).

### 9.4 Install scripts
- POSIX: `install.sh` fetches the archive for the detected target from the release, checks SHA-256, unpacks to a
  temporary directory, moves the binaries into place, and prints the PATH line. It runs no privileged command. It
  does not run `humona init`. Piping `curl` into `sh` is documented with the alternative of downloading and
  reading the script first.
- PowerShell: `install.ps1` does the same for Windows x64, with `-AddToPath` as the only path-changing switch.
- Both scripts are themselves release artifacts with checksums.

### 9.5 Update and rollback
```text
humona upgrade --check    -> read release.json from the tag, compare versions, no change
humona upgrade --yes      -> fetch archive, verify SHA-256, refuse yanked
                          -> keep current as humona.prev, swap, run humona doctor on new
                          -> doctor ok: remove nothing yet; report
                          -> doctor failed: restore humona.prev, report reason, exit 1
humona rollback           -> refuse if vault schema > binary schema (R-091-14); else restore humona.prev
```
Windows locks a running executable, so the swap renames files and the new binary takes effect at the next
start of `humonad` (Q6 asks whether `humonad` is stopped during swap). Rollback does not change `settings.json`
except to restore a byte copy taken before the upgrade.

### 9.6 Unsigned builds and first run
ADR 0009 stands for 4.0. The first-run text is one source file, rendered into the release notes, the install
page and the panel's first-launch guide (PRD-080, R-080-19). Per OS, as verified on clean machines before GA
(Q9):
- macOS: the app or the binary is blocked as from an unidentified developer. The user opens System Settings,
  then Privacy and Security, and allows the item. Control-click Open is not relied on, because it no longer
  bypasses the check on recent macOS versions (to verify). The command-line route for the binary is a
  quarantine-attribute removal, documented as an advanced step with its warning.
- Windows: SmartScreen shows "Windows protected your PC". The user chooses More info, then Run anyway.
- Linux: no OS prompt for the archive; AppImage needs the executable bit.
Every page gives the SHA-256 check command, so a user can verify the file they downloaded.

### 9.7 Supply chain
- SBOM: CycloneDX JSON, generated per artifact set. The generators are proposals (Q9 in PRD-000 and Q1 here).
- Provenance: SLSA build provenance from the release workflow, verified with the verifier before announcement.
  The target SLSA level and generator are proposals; the decision is recorded in ADR 0014.
- Scorecard: run on the public repository; the threshold (proposal: at least 7 out of 10 before GA) is Q8 in
  PRD-000, to confirm.
- Dependencies: `cargo-deny` and `cargo-audit` clean or each exception recorded (PRD-000 release step 9).
- Secrets: no token is stored for PyPI or npm (trusted publishing). Homebrew needs a token or an app to write the
  tap repository, which is an exception to that rule and is Q1.

### 9.8 User documentation (proposal for PRD-000 Q15)
PRD-091 owns user documentation: install, upgrade, uninstall, first run, support and reference. The structure:
```text
docs/user/
  tutorials/   first memory in ten minutes; first approval in the panel
  how-to/      install on macOS / Windows / Linux; upgrade; roll back; uninstall; first run unsigned;
               add a remote backup (PRD-040); move the vault (PRD-021)
  reference/   CLI (generated), config keys (generated), exit codes (generated), install paths, JSON schema
  explanation/ what the vault is and where it lives; what is sent and where (nothing by default);
               why builds are unsigned; the local backup default (ADR 0011)
  support.md   what to attach to a support request; the known failure modes and their fixes
```
Decision: Q10 (ownership alternative: a new PRD for documentation).

### 9.9 Alternatives rejected
- A hosted package index of our own: needs a server and a second trust root; the public registries and winget are
  enough for 4.0.
- Installing hooks from the install script or `postinstall`: rejected, as in 3.x (`packaging/README.md`), because
  it changes the user's settings without asking.
- Auto-apply updates by default: rejected for 4.0, because a silent change of the binary is what the design
  forbids (principle 6, section 17 answer 8).
- Signing now (ADR 0009, Option 2): costs money every year with no revenue (design section 16).

### 9.10 Decisions this PRD needs
- ADR 0014 (reserved in PRD-000, written here): CI and release supply chain (SBOM, provenance, Scorecard, action
  pinning).
- ADR 0056 (proposed): distribution channels and their order (cargo-dist, install scripts, Homebrew, npm, PyPI,
  winget, Linux packages).
- ADR 0057 (proposed): update and rollback model (manifest, checksum, health check, schema refusal).
- ADR 0009 (accepted): unsigned builds, reviewed before GA (R-091-24).

### 9.11 Code locations
No release code exists yet. Planned paths: `packaging/` (cargo-dist configuration, install scripts, winget
template), `.github/workflows/release.yml` (public repository), `core/` for the `humona upgrade` and rollback code
(ADR 0007). The 3.x `upgrade` command in `engine/humona.py:3946` is replaced in 4.0 and its flags are listed in
section 7.1.

## 10. Tests
Every requirement in section 6 has at least one test. Unless a row says otherwise, each test runs on all four
platforms. Clean-machine tests use fresh VMs or runners with no prior humona install. Install tests run in
throwaway home directories, never on a maintainer's real vault. The Intel macOS runner label is Q3 in PRD-000
and applies here: if the label is unavailable, macOS x64 is recorded as a gap in the release audit, not silently
dropped.

| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-091-1 | integration | R-091-1 | all four | Release job produces one archive and one `.sha256` per target; the checksum of each matches a fresh download |
| T-091-2 | integration | R-091-2 | L-x64 | The Linux binary runs in a clean container of the stated baseline; `ldd` lists no glibc symbol newer than the baseline |
| T-091-3 | integration | R-091-3 | M-x64, M-arm64, L-x64 | `install.sh` into a throwaway home: binary present, `humona version --json` ok, second run idempotent, no hook file written, no `sudo` invoked |
| T-091-4 | security | R-091-3 | M-x64, M-arm64, L-x64 | A fixture archive with a wrong checksum: the script aborts, leaves no partial install, exits non-zero |
| T-091-5 | integration | R-091-4 | W-x64 | `install.ps1` into a throwaway profile: binary present, no admin prompt, PATH unchanged without `-AddToPath`, PATH changed with it |
| T-091-6 | integration | R-091-5 | M-x64, M-arm64, L-x64 | `brew install`, `brew upgrade` from the previous fixture tap formula, and `brew uninstall` on a clean runner; formula SHA-256 equals the release |
| T-091-7 | integration | R-091-6 | all four | `npm install -g` from the built tarballs; `package.json` has no lifecycle script; the installed binary's SHA-256 equals the release |
| T-091-8 | integration | R-091-7 | all four | `pip install` of the platform wheel into a clean venv; the `PACKAGED` marker is present and `humona upgrade --check --json` names the registry |
| T-091-9 | conformance | R-091-8 | W-x64 | winget manifest passes the validator; the installer SHA-256 equals the release |
| T-091-10 | integration | R-091-9 | L-x64 | `.deb` and `.rpm` install into a clean container; `humona version --json` ok; SHA-256 equals the release |
| T-091-11 | integration | R-091-10 | all four | Each panel bundle is produced, its metadata carries the unsigned flag, and it launches to the first-run guide (native smoke test from PRD-080) |
| T-091-12 | conformance | R-091-11 | all four | The release-notes template and each install how-to contain the unsigned statement, the SHA-256 command and the per-OS first-run steps; text generated from one source file matches both |
| T-091-13 | integration | R-091-12 | all four | `humona upgrade --yes` against a fixture manifest: a wrong checksum is refused; a version in `yanked` is refused; a valid version installs |
| T-091-14 | integration | R-091-13 | all four | A fixture release whose `humona doctor` fails: the previous binary is restored automatically; `settings.json` is byte-identical to its pre-upgrade copy; `humona rollback` restores on request |
| T-091-15 | migration | R-091-14 | all four | A vault with a newer schema marker than the restored binary: rollback refuses, names the backup, and every file hash is unchanged |
| T-091-16 | integration | R-091-15 | all four | `humona upgrade` with no `--yes` only reports; the binary hash is unchanged; with `--yes` it replaces the binary |
| T-091-17 | conformance | R-091-16 | all four | The SBOM validates against the CycloneDX JSON schema; it lists every `Cargo.lock` crate and every panel npm dependency |
| T-091-18 | security | R-091-17 | L-x64 | Release job with a tampered fixture artifact: provenance verification fails and the announcement step does not run |
| T-091-19 | conformance | R-091-18 | L-x64 | The release audit contains the Scorecard score and the list of failing checks; the lint fails when either is missing |
| T-091-20 | integration | R-091-19 | all four | `humona uninstall` on an installed fixture: binaries and hook block removed; the vault tree hash is identical before and after |
| T-091-21 | security | R-091-19 | all four | Uninstall deletes nothing outside the install directories and the hook block; a planted file next to the vault is untouched; keychain entries stay without `--purge-keys` |
| T-091-22 | conformance | R-091-20 | L-x64 | `docs/user/` has the four quadrant directories with at least one page each; `docs/README.md` links every page |
| T-091-23 | conformance | R-091-21 | L-x64 | The generated reference matches the CLI registry; a stale committed reference fails the build |
| T-091-24 | integration | R-091-22 | all four | The documentation job runs every tutorial and how-to command; a failing fixture command fails the job |
| T-091-25 | conformance | R-091-23 | L-x64 | Every command named in `support.md` exists in the reference; the page states that no telemetry is sent |
| T-091-26 | unit | R-091-24 | L-x64 | Before a GA tag, the ADR index has a signing decision with status accepted or deferred-with-reason; a fixture without it fails |
| T-091-27 | conformance | R-091-25 | L-x64 | The release workflow contains the PRD-000 section 9.10 steps in order; a fixture with a step removed fails |
| T-091-28 | integration | R-091-26 | all four | For every channel, the installed binary's SHA-256 equals the GitHub release artifact's for the same target |
| T-091-29 | security | R-091-27 | all four | Captured update-check request: only version and target in the payload; no user identifier or cookie; no request when checks are off |

Failure and edge cases:
- A partial download is interrupted: the script or `humona upgrade` leaves the previous binary and reports the
  failure (covered by T-091-4 and T-091-13).
- Disk full during the swap: the previous binary is still in place (T-091-14 fixture).
- Windows with a running `humonad`: the swap uses rename, and the new binary starts at the next daemon start.
  Covered by T-091-14 on W-x64.
- Offline: `humona upgrade --check` fails within 2 seconds and reports "offline", not a stack trace.
- A user runs the install script twice, or on a machine with a 3.x `humona` on PATH: the script reports both and
  installs nothing over the 3.x engine without `--force`.

Coverage of requirements: R-091-1 T-091-1; R-091-2 T-091-2; R-091-3 T-091-3, T-091-4; R-091-4 T-091-5; R-091-5
T-091-6; R-091-6 T-091-7; R-091-7 T-091-8; R-091-8 T-091-9; R-091-9 T-091-10; R-091-10 T-091-11; R-091-11
T-091-12; R-091-12 T-091-13; R-091-13 T-091-14; R-091-14 T-091-15; R-091-15 T-091-16; R-091-16 T-091-17;
R-091-17 T-091-18; R-091-18 T-091-19; R-091-19 T-091-20, T-091-21; R-091-20 T-091-22; R-091-21 T-091-23;
R-091-22 T-091-24; R-091-23 T-091-25; R-091-24 T-091-26; R-091-25 T-091-27; R-091-26 T-091-28; R-091-27
T-091-29.

## 11. Performance budget
Proposals, not measured. Checked on the four platforms at P7.

| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| CLI archive size, compressed, per target | < 10 MB | size of the release archive | not yet measured |
| `install.sh` end to end on a 50 Mbit/s link, excluding the first `humona init` | < 30 s | 10 runs per platform, median | not yet measured |
| `humona upgrade --check` with network | < 3 s | 10 runs, p95 | not yet measured |
| `humona upgrade --check` offline | fails in < 2 s | 10 runs with network disabled, p95 | not yet measured |
| `humona rollback` | < 5 s | 10 runs, p95, binary already on disk | not yet measured |
| Uninstall | < 5 s | 10 runs, p95 | not yet measured |

Benchmarks and timed scripts live in `tests/perf/` (PRD-000 section 9.4).

## 12. Security and privacy
- Threat: a tampered archive or script. Mitigation: SHA-256 checks in every channel, SLSA provenance verified before
  announcement, and the scripts shipped with their own checksums. Test: T-091-4, T-091-18, T-091-28.
- Threat: the `curl | sh` install pattern runs unreviewed code. Mitigation: the documented route is to download,
  read and run the script; the script runs no privileged command and writes nothing outside its directories. Test:
  T-091-3 (no sudo, no hook), T-091-4.
- Threat: a PATH hijack through a directory the installer writes to. Mitigation: the script writes only to a
  user-owned directory, and it prints the PATH change rather than making it. Test: T-091-5.
- Threat: a typosquatted or squatted package name on npm, PyPI or winget. Mitigation: the packages publish under the
  verified names already reserved (`packaging/README.md`), and winget is submitted by the release process. Test:
  T-091-7, T-091-8, T-091-9.
- Threat: a stored publish token leaks. Mitigation: trusted publishing for PyPI and npm; the Homebrew token exception
  (Q1) is scoped to the tap repository and rotated. Test: a lint for stored tokens in the release workflow; owned by
  ADR 0014.
- Threat: rollback or upgrade to a vulnerable or yanked version. Mitigation: `yanked` is refused, `min_supported` is
  reported, and the user sees the reason. Test: T-091-13.
- Threat: uninstall deletes the user's memory. Mitigation: the vault is excluded from every delete path and the
  test compares tree hashes. Test: T-091-20, T-091-21.
- Threat: the update check reveals the user. Mitigation: the request carries the version and the target only, and
  nothing is sent when checks are off. Test: T-091-29.
- Threat: unsigned binaries are mistaken for signed ones. Mitigation: the statement in every note and page, the
  SHA-256 check, and the About screen (PRD-080). Test: T-091-12.
- Threat: a dependency vulnerability in a release. Mitigation: `cargo-deny`, `cargo-audit` and the SBOM for each
  release (PRD-000 release steps 6 and 9). Test: T-091-17, and the release audit check.
- No telemetry and no account is required to install or update.

## 13. Rollout and migration
- 4.0 ships at phase P7, after P6 is audited PASS and Mesut signs off. Before that, GitHub prereleases may carry the
  binaries for the early adopters, with the same statement.
- The stable channel is the only channel for 4.0 GA. A beta channel is a MAY and is decided later.
- From 3.x: the user runs `humona migrate` (PRD-090), then installs 4.0 through any channel. The 3.x engine stays
  available through its own registry line until the user removes it (ADR 0029, PRD-090 Q2).
- Rollback path for a user: `humona rollback` restores the previous binary. The vault is not changed by a binary
  rollback except through the schema refusal logic (R-091-14).
- Existing 3.x installs: no change happens without the user's command, because updates default to check-only.
- Gate: the 4.0 release audit (`docs/audit/release-4.0.0.md`) cites the four-platform run, the SBOM, the provenance
  verification and the Scorecard result, as PRD-000 section 9.10 requires.

## 14. Audit checklist
Filled in by the auditor, not the author. The author leaves the boxes empty.

- [ ] PASS  [ ] FAIL  Every requirement R-091-1 to R-091-27 has a passing test in section 10.
- [ ] PASS  [ ] FAIL  Every test in section 10 names a requirement it proves (no orphan tests).
- [ ] PASS  [ ] FAIL  Install, upgrade, rollback and uninstall pass on all four platforms on clean machines, with the runs cited.
- [ ] PASS  [ ] FAIL  The same SHA-256 appears in every channel for every target (T-091-28).
- [ ] PASS  [ ] FAIL  The vault tree hash is unchanged by uninstall and by a rollback that does not refuse (T-091-20, T-091-14).
- [ ] PASS  [ ] FAIL  SBOM, SLSA provenance and Scorecard are attached to the release; provenance verification ran before announcement.
- [ ] PASS  [ ] FAIL  Unsigned statement and per-OS first-run steps are present in the release notes, the install pages and the panel (T-091-12, T-080-20).
- [ ] PASS  [ ] FAIL  The docs in `docs/user/` match the behaviour: the reference is generated, and every tutorial and how-to command runs in CI.
- [ ] PASS  [ ] FAIL  ADR for every decision in section 9.10 exists and is accepted; ADR 0009 is confirmed or superseded.
- [ ] PASS  [ ] FAIL  Section 11 budgets measured on all four platforms and met, or each miss recorded with a decision.
- [ ] PASS  [ ] FAIL  Section 12 security cases (T-091-4, T-091-5, T-091-13, T-091-18, T-091-20, T-091-21, T-091-29) all pass.
- [ ] PASS  [ ] FAIL  Migration tests (tests/migration/) green and rollback verified (T-091-15).
- [ ] PASS  [ ] FAIL  Full suite green on all four platforms; no regression against the last release.
- [ ] PASS  [ ] FAIL  CHANGELOG entry written; the signing decision (R-091-24) recorded before the GA tag.
- Key mutation paths for this PRD: the checksum comparison (R-091-3, R-091-12; T-091-4, T-091-13); the rollback
  restore (R-091-13; T-091-14); the vault exclusion in uninstall (R-091-19; T-091-20); the provenance gate
  (R-091-17; T-091-18).

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| cargo-dist does not generate one of the channels in the form needed, so the wrappers need more custom work | med | med | Q2 verifies it at P7 start; the build scripts stay in `packaging/` as the fallback |
| winget rejects an unsigned installer type | med | med | portable archive as the winget target; the rejection is recorded as Q3 and the channel is dropped from 4.0 if unresolved |
| The Homebrew tap needs a stored token, which breaks the no-stored-token rule | high | low | scoped token rotated, or a GitHub App; decided in Q1 |
| Users run an unsigned binary they should not trust | med | high | checksums, provenance, a visible statement, the SHA-256 command in every install page |
| Rollback fails on Windows because the old executable is locked | med | med | rename-based swap; Windows clean-machine test T-091-14 |
| A 4.0 schema change makes rollback impossible | med | high | the refusal rule (R-091-14) plus the PRD-040 backup before upgrade; no silent schema change (PRD-010) |
| The package is larger than phase P7 allows | med | med | optional Linux packages (R-091-9) can move to 4.x without touching the core channels |
| User documentation is written after the code and drifts | high | med | generated reference (R-091-21) and the executed documentation test (R-091-22) |

## 16. Open questions
- Q1: Homebrew tap writes. Options: a fine-grained token scoped to the tap repository, rotated; or a GitHub App with
  the same scope. Both are exceptions to the no-stored-token rule. Decided by: Mesut. **Decided 2026-11-30 (Mesut): a GitHub App scoped to the tap repository (no long-lived token).**
- Q2: cargo-dist coverage of npm and PyPI wrappers. Verify at P7 start; if partial, keep the `packaging/` build
  scripts for those two. Decided by: Mesut, on the verification result.
- Q3: winget and unsigned installers. Verify the accepted installer types before the manifest is written; the
  portable archive is the fallback. Decided by: Mesut.
- Q4: Linux glibc baseline. Proposed: the oldest Ubuntu LTS supported at release. Options: a musl static build
  (larger effort, no glibc dependency). Decided by: Mesut, at P7 start.
- Q5: Automatic apply of updates. Default off (R-091-15). Options: an opt-in key for automatic apply. Decided by: Mesut. **Decided 2026-11-30 (Mesut): an opt-in key for automatic apply; default off (R-091-15).**
- Q6: `humonad` during an upgrade on Windows. Options: stop and restart the daemon around the swap; or swap on the
  next start. Decided by: Mesut, with PRD-022. **Decided 2026-11-30 (Mesut): stop and restart `humonad` around the swap.**
- Q7: Exact flag set of `humona upgrade` after the 3.x-to-4.0 change. Decided by: Mesut, with PRD-090.
- Q8: npm and PyPI names for major 3 versus 4. Options: 3.x line kept on the same names with the 3.x major pinned by
  users; or a new name for 4.0. Decided by: Mesut, with PRD-090. **Decided 2026-11-30 (Mesut): same names on npm and PyPI, major version 4; users who stay on 3.x pin major 3.**
- Q9: First-run wording per OS. Verify on clean machines: the macOS version whose Control-click behaviour changed,
  and the current SmartScreen steps. Decided by: Mesut, verified at P7.
- Q10: Ownership of user documentation (PRD-000 Q15). Proposed here, in PRD-091. Alternative: a new PRD for
  documentation. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q11: Apple notarisation and Windows signing before GA (R-091-24). Options: sign at P7; defer with reason; a
  signing budget decision. Decided by: Mesut, before the GA tag. **Decided 2026-11-30 (Mesut): 4.0 GA ships unsigned with checksums and provenance (ADR 0009); signing is revisited later.**
- Q12: Linux `.deb`, `.rpm` and AppImage in 4.0 or 4.x. Decided by: Mesut. **Decided 2026-11-30 (Mesut): .deb, .rpm and AppImage are deferred to 4.x; 4.0 ships the Linux archive and the install routes.**

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.0 | Approved by Mesut. Questions in section 16 that wait for a measurement, spike or phase start stay open and are decided when that point comes | Mesut (approval) |
| 2026-11-30 | 0.3 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.2 | Opus review: proposed ADR numbers renumbered to the global registry (docs/adr/README.md) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft by Claude (Haiku), review pending | Claude (draft), Mesut (review pending) |
