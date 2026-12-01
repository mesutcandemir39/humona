---
id: "040"
title: "Sync and backup hub"
status: approved
version: "4.0-beta"
phase: "P4"
owner: "Mesut"
created: 2026-11-27
updated: 2026-12-01
depends_on: ["000", "010", "011", "022", "041", "070", "071"]
adrs: ["0011", "0004"]
---

# PRD-040: Sync and backup hub

## 1. Summary
PRD-040 replaces the single git sync path of humona 3.x with a sync and backup hub. One provider
trait covers local folders and USB drives, git (the 3.x behaviour, kept unchanged), S3-compatible
storage, SFTP and WebDAV in 4.0-beta, and later Google Drive, OneDrive, Dropbox and a LAN peer. A fresh
install gets an automatic local backup (ADR 0011). Users add remotes with `humona sync add`, schedule
versioned snapshots with retention, restore with `humona backup restore`, and merge Markdown conflicts
with a three-way merge that falls back to a conflict copy. Everything that leaves the machine is
encrypted by PRD-041, and `private/` is never published. The CLI, MCP and skill surfaces change in
4.0-beta. The result is measured by the 18 tests in section 10, the monthly restore test passing on a
fixture remote, and the 3.x git golden scenarios passing unchanged.

## 2. Problem
Observed on 2026-11-27 in the 3.0.1 engine (`engine/humona.py`):

- Sync is git only. `sync_pull()` (line 3098) and `sync_push()` (line 3128) run `git pull` and
  `git push` against the vault's `origin`. `cmd_sync()` (line 3151) prints `synced` and the last three
  log lines. A user with no git host has no sync and no backup.
- A fresh install has no backup at all. `has_remote()` (line 3023) is false, so `sync_push()` returns
  after the local commit (line 3139). The local git history is the only copy, and it lives in the same
  folder as the vault.
- Private notes are excluded only by a `.gitignore` written once at install (`setup/install.py:198`,
  pattern `memory/private/`). `sync_push()` runs `git add -A` (line 3133) and trusts that file. If the
  file is deleted or the vault was created by hand, private notes are staged and pushed. Nothing in
  the engine checks this.
- Conflicts are resolved by aborting the rebase or merge (`repair_repo()`, line 3051). The user's
  local edit is not preserved as a readable file.
- There is no restore command, no snapshot history outside git, and no check that a backup can be
  read back.
- Evidence of the git path working is the 3.0.1 `humona doctor` output (line 3464 to 3474: remote
  present, remote reachable). The number of users who sync is not measured. The evidence that is
  missing is a restore test, which has never been run.

## 3. Goals
- G1: One `SyncProvider` trait; every provider, including git, implements it.
- G2: The 3.x git sync behaves as before: same commands, same output lines, same repair steps.
- G3: A new install is backed up locally with no network access.
- G4: `private/` cannot be published by any provider, even when `.gitignore` is missing.
- G5: Snapshots are versioned, retained and restorable, and a restore is always a revertible change.
- G6: Conflicts keep both versions, and no edit is lost silently.
- G7: A backup is proven restorable each month without touching the live vault.

## 4. Non-goals
- Encryption, key handling and the vault lock. Owned by PRD-041.
- Connecting to another machine's humonad or running commands remotely. Owned by PRD-042.
- Permission modes and the audit log. Owned by PRD-071. This PRD only states which actions need approval.
- Version history, diff and rewind of individual notes. Owned by PRD-070. This PRD uses PRD-070's
  revert to undo a restore.
- Team vaults with several writers and roles. Planned for 4.x.
- Mail as a sync transport. Excluded by design (section 6, R-040-10). Mail carries only an encrypted
  file that the user attaches by hand.
- The paid cloud tier and its billing. Outside the engine.
- LAN peer sync. Deferred to 4.x (open question Q2).

## 5. Users and real scenarios
Users: a Claude Code or other AI user who wants the memory kept safe on one or more machines; the
maintainer, who uses git today; a user on Windows with a USB drive and no account; an administrator of
a self-hosted SFTP or Nextcloud server.

- S1: Given a fresh install with no remote configured, when the install finishes, then one local
  snapshot exists in the state directory, the install output says that a second disk or a remote is
  needed for protection against disk loss, and no network connection was made.
- S2: Given a vault with an `origin` git remote from 3.x, when the user runs `humona sync` (no
  arguments), then the output is the 3.x output: `synced` and the last three log lines.
- S3: Given two machines edited the same note while offline, when both sync, then non-overlapping
  edits are merged, and overlapping edits leave the merged note plus a `.conflict` copy the user can
  open.
- S4: Given a snapshot taken last week, when the user runs `humona backup restore <id> --dry-run`,
  then the output lists the files that would change and the vault is unchanged; without `--dry-run`
  the restore first takes a pre-restore snapshot.
- S5: Given the monthly restore test is due, when it runs, then the latest snapshot is restored into a
  temporary directory, the manifest hashes match, and `humona doctor` shows the date of the last pass.

## 6. Requirements
- R-040-1 (MUST): All providers implement one `SyncProvider` trait with put, get, list, delete (snapshot
  retention only) and capability queries. The core calls no provider-specific function.
- R-040-2 (MUST): The git provider keeps the 3.x behaviour: `humona sync` with no arguments runs pull,
  then push, with the commit message format `humona: <host> <date>`, the stale `index.lock` removal after
  120 s, the abort of interrupted rebases and merges, and the 3.x output lines.
- R-040-3 (MUST): A fresh install creates one local snapshot in the machine-local state directory and
  makes no network connection (ADR 0011).
- R-040-4 (MUST): No provider publishes a file under `private/`. The exclusion is a path filter in the
  core, active whether or not `.gitignore` exists. If a private file is already tracked by git, publish
  refuses and names the path, never the content.
- R-040-5 (MUST): Scheduled snapshots are versioned and kept by the retention set in section 9.3
  (proposal: 24 hourly, 14 daily, 8 weekly, 12 monthly). Pruning never deletes or changes a live note.
- R-040-6 (MUST): `humona backup restore <id> --dry-run` writes nothing. A real restore first writes a
  pre-restore snapshot, and the restore can be undone with PRD-070's revert.
- R-040-7 (MUST): On conflict, Markdown files are merged by a three-way merge with the last common
  snapshot as base. A non-clean merge, or any frontmatter conflict, writes a `<name>.conflict-<host>-<date>.md`
  copy and keeps both versions. No conflict drops an edit silently.
- R-040-8 (MUST): The monthly restore test restores the latest snapshot into a temporary directory and
  checks every manifest hash. Its result (date, pass or fail, object name on failure) is shown by
  `humona doctor`.
- R-040-9 (MUST): Each object handed to a provider is age-encrypted by PRD-041. Object names are derived
  from a keyed hash and contain no note title, path or project id.
- R-040-10 (MUST): No provider implements a mail transport. `humona backup export --to <file>` writes an
  age-encrypted snapshot file that the user may attach to mail by hand.
- R-040-11 (SHOULD): The providers shipped in 4.0-beta are exactly the set in section 9.4, and
  `docs/spec/sync-providers.md` lists each registered provider with its phase.
- R-040-12 (MUST): A provider that is slow or unreachable never blocks a session start. Sync runs in a
  child process with a timeout, and the child process group is killed on timeout (the 3.x `git()`
  mechanism).
- R-040-13 (SHOULD): `humona sync add` runs a connectivity check and a write, read and delete round
  trip on a canary object before it saves the configuration. A failed check writes no configuration.
- R-040-14 (MUST): A provider that needs a vendor app registration (Google Drive, OneDrive, Dropbox) is
  compiled in only when its verification flag in `docs/security.md` is `passed`.
- R-040-15 (MUST): `humona doctor --json` has one entry per configured provider with `last_success`,
  `last_error` and `last_restore_test`.
- R-040-16 (MUST): Every command in section 7.1 prints valid JSON with `"schema": 1` under `--json` and
  uses the exit codes in section 7.1.
- R-040-17 (MUST): The MCP tools in section 7.2 exist. `backup_restore` defaults to `dry_run: true` and
  needs an approval, under PRD-071, before a real restore.

## 7. Surfaces
### 7.1 CLI command and JSON output
```text
humona sync                              # 3.x compatible: same as `humona sync now`
humona sync add <provider> --name <n> [--path P | --url U | --host H] [--json]
humona sync remove <name> [--json]       # removes configuration only, never remote data
humona sync status [--json]
humona sync now [--json]                 # pull + merge + push for all providers, or --name N
humona backup now [--name N] [--json]
humona backup list [--name N] [--json]
humona backup restore <id> [--dry-run] [--to DIR] [--yes] [--json]
humona backup export --to FILE [--snapshot ID] [--json]
humona backup test [--json]              # the monthly restore test, on demand
```
Exit codes: 0 success; 1 operation failed (provider error, merge conflict copy written); 2 usage
error; 3 refused by a safety rule (private path tracked, unverified recovery key, unknown provider,
restore without `--yes` on a non-terminal); 4 approval required (PRD-071).

Human output wording may change. JSON keys are stable within 4.0. Example:
```json
{ "schema": 1, "providers": [ { "name": "backup-disk", "kind": "folder", "last_success": "2026-11-27T09:00:00Z",
                                "last_error": null, "last_restore_test": "2026-11-01T03:00:00Z" } ] }
```
Any change to a `--json` shape after 4.0 is a MAJOR change under `VERSIONING.md`, unless the field is new
and additive.

### 7.2 MCP tool
- name: `sync_status`; read-only: yes; input: none; output: the `sync status` JSON.
- name: `sync_now`; read-only: no; input: `name?`; output: the `sync now` JSON. Automatic (safe change).
- name: `backup_now`; read-only: no; input: `name?`; output: snapshot id. Automatic.
- name: `backup_list`; read-only: yes; input: `name?`; output: list of snapshots with ids, times, sizes.
- name: `backup_restore`; read-only: no; input: `id`, `dry_run` (default true), `to?`; output: the file
  change list. A real restore needs approval (PRD-071).
- name: `sync_add` and `sync_remove`; read-only: no; input: provider fields; output: the `sync` JSON.
  Need approval (changes persistent configuration).

The reference entries are in `docs/spec/mcp-tools.md` (PRD-023) and `docs/spec/cli-json.md` (PRD-021).

### 7.3 Skill and slash command
- skill: `sync`; slash command: `/sync`; calls: `sync_status`, `sync_now`, `backup_now`, `backup_list`,
  `backup_restore` (dry run first, then a proposal in chat that the user approves). The skill never
  edits snapshots or provider data files directly.

## 8. Data and spec changes
- Vault schema: none. `SCHEMA` stays 1. Vault notes are unchanged.
- Machine-local state (not in the vault): provider configuration (`sync.toml` in the state directory),
  the snapshot index (`backups.sqlite`), and the sync status file (`sync.json`, which already exists in
  3.x). Provider credentials are never in these files; they are in the OS keychain (PRD-041).
- Snapshot format: a manifest (path, size, BLAKE3 hash, modified time per file) plus the file objects,
  all in one age-encrypted archive per snapshot. The manifest is part of the Memory Spec v1 layout
  notes (PRD-010) as an optional, non-vault file.
- Memory Spec v1: no change to note format. `docs/spec/sync-providers.md` is new.
- Migration: a 3.x vault with an `origin` remote becomes a `git` provider named `origin`, in plaintext mode
  (R-041-9) until the user runs the encryption migration. No commit is rewritten.

## 9. Design notes

### 9.1 The provider trait
```rust
pub trait SyncProvider: Send + Sync {
    fn kind(&self) -> ProviderKind;                 // folder | git | s3 | sftp | webdav | gdrive | onedrive | dropbox | lan
    fn caps(&self) -> Caps;                         // atomic_put, conditional_put, server_history, listing
    fn check(&self) -> Result<Health, ProviderError>;   // canary round trip, no side effects on the vault
    fn put(&self, key: &ObjectKey, bytes: &[u8], pre: Precondition) -> Result<Etag, ProviderError>;
    fn get(&self, key: &ObjectKey) -> Result<Vec<u8>, ProviderError>;
    fn list(&self, prefix: &ObjectPrefix) -> Result<Vec<ObjectMeta>, ProviderError>;
    fn delete(&self, key: &ObjectKey) -> Result<(), ProviderError>;  // used by retention only
}
```
The git provider maps the trait onto a git repository: each snapshot is a commit of the encrypted tree
and `put` is a commit plus push. Its merge is git's own, plus the rules in 9.4. Other providers store
encrypted objects. `ObjectKey` is the keyed hash from PRD-041 (R-040-9).

### 9.2 Automatic local backup at install
At install the engine creates a folder provider named `local` in the state directory and takes the first
snapshot (ADR 0011). It makes no network call, and the install output says that this copy is on the same
disk. Users add a second folder, USB drive or remote with `sync add`. The local provider cannot be removed,
only paused, so a user always has one restorable copy.

### 9.3 Snapshots and retention
A snapshot is taken by the humonad scheduler (PRD-022) every hour when the vault changed, and at
`backup now`. Retention keeps 24 hourly, 14 daily, 8 weekly and 12 monthly snapshots per provider
(proposal, open question Q4). Pruning deletes snapshot archives only. A snapshot archive is never
modified after it is written, so a restore is always from a fixed state.

### 9.4 Merge rules
- Base: the last snapshot that both sides have (git merge base for git; manifest chain for others).
- Non-overlapping hunks in a Markdown body: merged.
- Overlapping hunks, or a frontmatter key changed on both sides: not merged. The local version stays at
  the original path, and the remote version is written beside it as `<name>.conflict-<host>-<date>.md`.
- Binary and unknown files: never merged; the copy rule applies.
- A conflict copy is a regular Markdown file, kept out of the note index until it is resolved.
  `humona doctor` lists open conflict copies, and the user resolves them (a merge proposal in chat, PRD-024).

### 9.5 Restore
`backup restore <id>` reads the snapshot manifest, computes the change list against the live vault and
prints it. With `--dry-run` it stops there. Without it, the engine writes a pre-restore snapshot, applies
the changes with atomic writes (temp file and rename, the mtime check from design section 5), and records
the change set so PRD-070 can revert it. Restores into a new directory (`--to DIR`) never touch the vault.

### 9.6 Monthly restore test
The scheduler restores the latest snapshot of each provider into a temporary directory in the state
directory, checks every manifest hash, and deletes the directory. It never reads or writes the live vault.
The result goes to `sync.json` and to `doctor`.

### 9.7 Providers and phasing (proposal, Q1)
| Provider | Phase | Reason |
|---|---|---|
| folder and USB | 4.0-beta (P4) | works offline; the local backup uses the same code |
| git | 4.0-beta (P4) | 3.x behaviour, kept |
| S3-compatible | 4.0-beta (P4) | one protocol covers many hosts; no vendor app registration |
| SFTP | 4.0-beta (P4) | covers an own server; SSH keys stay in the user's ssh setup |
| WebDAV (Nextcloud) | 4.0-beta (P4) proposed; open question Q1 | a standard protocol with no vendor app registration |
| Google Drive | 4.x | vendor OAuth verification for a public app (R-040-14, Q3) |
| OneDrive | 4.x | vendor app registration (R-040-14) |
| Dropbox | 4.x | vendor app registration (R-040-14) |
| LAN peer | 4.x | needs discovery, pairing and a second running daemon; PRD-042 is the first step |

### 9.8 Alternatives rejected
- A separate sync tool (rclone or Syncthing) run by the user. Rejected: the merge rules and the encryption
  boundary must be in humona, or the private-data rule could be broken by a tool humona cannot check.
- Mail as a transport. Rejected by Mesut's requirement (no mail sync); mail is attachment-only.
- Syncing plaintext for every provider. Rejected by principle 5 and ADR 0011.

### 9.9 Code locations
Existing 3.x code to keep and wrap: `engine/humona.py:2992` (`git()` with process-group timeout),
`:3023` (`has_remote`), `:3029` (`SyncLock`), `:3051` (`repair_repo`), `:3098` (`sync_pull`),
`:3128` (`sync_push`), `:3151` (`cmd_sync`), `:3464` to `:3474` (`doctor` remote checks), `setup/install.py:198`
(`.gitignore` with `memory/private/`, which R-040-4 makes non-essential). New code: a Rust crate module
`core/src/sync/` (per ADR 0007), not yet written.

### 9.10 Decisions that need an ADR
- ADR 0037 (proposed): one sync provider trait; git is a provider, not a special case; the provider phasing in 9.7.
- ADR 0038 (proposed): snapshot format, retention set and the pre-restore snapshot rule (9.3, 9.5).
- ADR 0039 (proposed): Markdown three-way merge and conflict-copy rule, and that frontmatter never auto-merges (9.4).
- ADR 0011 (accepted): automatic local backup at install. Used as is.

## 10. Tests
Every requirement in section 6 has at least one test. Test ids are unique across the repository.

| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-040-1 | conformance | R-040-1 | all four | every registered provider passes the shared suite: put, get, list, delete round trip, idempotent put, missing-object error; a grep test finds no provider-specific call in the core |
| T-040-2 | golden | R-040-2 | all four | 3.x git scenarios (clean pull and push, offline, stale `index.lock`, interrupted rebase, rejected push) give the same output lines and `sync.json` fields as the 3.x golden snapshots (PRD-011) |
| T-040-3 | integration | R-040-3 | all four | a fresh install in a throwaway home creates one snapshot under the state directory; a network mock records zero connections |
| T-040-4 | security | R-040-4 | all four | a vault with `private/` notes and no `.gitignore`: publish omits every private file; a private file tracked in the git index makes publish refuse, with the path and no content in the message |
| T-040-5 | integration | R-040-5 | all four | 60 simulated days of scheduled snapshots keep the section 9.3 set; the live note tree hash is unchanged after every prune |
| T-040-6 | integration | R-040-6 | all four | `backup restore --dry-run` leaves the tree hash unchanged; a real restore writes a pre-restore snapshot first; PRD-070 revert returns the original tree |
| T-040-7 | unit | R-040-7 | all four | merge fixtures: disjoint edits merge clean; overlapping edits write a `.conflict` copy and keep both versions byte for byte; a frontmatter conflict is never auto-merged |
| T-040-8 | integration | R-040-8 | all four | the monthly restore test passes on a fixture remote; a corrupted object makes `doctor` print FAIL with the object name |
| T-040-9 | security | R-040-9 | all four | a recording fake provider: no plaintext note title or body substring in any uploaded byte; object names contain no title, path or project id |
| T-040-10 | conformance | R-040-10 | all four | no registered provider implements a mail transport; `backup export` output starts with the age header |
| T-040-11 | conformance | R-040-11 | all four | `docs/spec/sync-providers.md` lists each registered provider with its phase, and the 4.0-beta set equals section 9.7 |
| T-040-12 | perf | R-040-12 | all four | session start with a black-holed provider host completes within the hook budget; a sync child process is killed at its timeout |
| T-040-13 | integration | R-040-13 | all four | `sync add` with a failing canary write exits 3 and writes no configuration |
| T-040-14 | conformance | R-040-14 | all four | a vendor provider whose verification flag is not `passed` is absent from the build's registry |
| T-040-15 | integration | R-040-15 | all four | `doctor --json` has one entry per configured provider with `last_success`, `last_error` and `last_restore_test` |
| T-040-16 | integration | R-040-16 | all four | every command in section 7.1 prints valid JSON with `"schema": 1` and exits with a documented code |
| T-040-17 | migration | R-040-2 | all four | a 3.x vault with an `origin` remote migrates to 4.0-beta: same remote, plaintext git mode, commit history unchanged |
| T-040-18 | conformance | R-040-17 | all four | MCP tool schema snapshot matches section 7.2; `backup_restore` defaults to `dry_run: true` |

Failure and edge cases:
- T-040-4: a symlink from `private/` to a path outside the vault is not followed (path filter).
- T-040-7: CRLF files on Windows checkouts merge like LF files.
- T-040-8: an empty vault snapshot still produces a manifest and passes the restore test.
- T-040-12: DNS failure and TLS failure are both treated as unreachable.

Coverage of requirements: R-040-1 T-040-1; R-040-2 T-040-2, T-040-17; R-040-3 T-040-3; R-040-4 T-040-4;
R-040-5 T-040-5; R-040-6 T-040-6; R-040-7 T-040-7; R-040-8 T-040-8; R-040-9 T-040-9; R-040-10 T-040-10;
R-040-11 T-040-11; R-040-12 T-040-12; R-040-13 T-040-13; R-040-14 T-040-14; R-040-15 T-040-15;
R-040-16 T-040-16; R-040-17 T-040-18.

## 11. Performance budget
Proposals, not yet measured. Each number becomes a budget when Mesut confirms it (Q5). Measured on a
reference vault of 500 notes and about 10 MB, 10 runs, p95, on all four platforms, in `tests/perf/`.

| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| First local snapshot (install) | < 5 s | cold, 10 runs, p95 | not yet measured |
| Incremental snapshot, 10 changed files | < 1 s | warm, 10 runs, p95 | not yet measured |
| `sync now`, git, no changes, local bare remote | < 2 s | warm, 10 runs, p95 | not yet measured |
| `backup restore --dry-run` | < 3 s | warm, 10 runs, p95 | not yet measured |
| Monthly restore test | < 60 s | once per run, 3 runs | not yet measured |
| Session-start cost with an unreachable provider | < 30 ms added | 200 warm runs, p95 (T-040-12) | not yet measured |

## 12. Security and privacy
- Threat: a private note is published when `.gitignore` is missing or edited. Mitigation: the path
  filter in the core and the tracked-file refusal (R-040-4). Test: T-040-4.
- Threat: a provider or its operator reads note content. Mitigation: age encryption before upload
  (PRD-041, R-040-9). Test: T-040-9.
- Threat: object names or sizes reveal note titles. Mitigation: keyed-hash names (R-040-9); sizes and
  object counts stay visible to the provider and are listed as residual metadata in `docs/security.md`.
  Test: T-040-9.
- Threat: data sent to the wrong remote because the user typed the wrong URL. Mitigation: `sync add`
  shows the host and asks for confirmation; the canary round trip runs first (R-040-13). Test: T-040-13.
- Threat: a restore overwrites newer local edits. Mitigation: pre-restore snapshot and dry-run first
  (R-040-6). Test: T-040-6.
- Threat: a merge drops one side silently. Mitigation: conflict copies (R-040-7). Test: T-040-7.
- Threat: a slow or hostile provider blocks a session. Mitigation: out-of-process sync with timeout
  (R-040-12). Test: T-040-12.
- Threat: a vendor app with excess scopes is shipped. Mitigation: verification gate (R-040-14). Test: T-040-14.
- What is stored and where: encrypted snapshot archives in each provider and in `local`; configuration in
  the state directory; no credential in any file. Retention per section 9.3.

## 13. Rollout and migration
- Default: local backup on for every install (ADR 0011). Remote providers off until added.
- Existing 3.x vault: the `origin` remote is registered as a git provider in plaintext mode, so the
  behaviour a 3.x user sees does not change. The encrypted git mode is opt-in (PRD-041, R-041-9).
- First run on an existing vault: the first snapshot is taken; no note is rewritten.
- Rollback: `humona sync remove` for each remote, and the 3.x `sync` command keeps working because it is
  the git provider. Snapshot archives are kept; deleting them is a separate, explicit user action
  (`backup prune --all`, which PRD-070 owns for its history).
- Migration tests: T-040-17 (tests/migration). The vault copy is taken before the migration and restored
  byte-identical on rollback.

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
- Key mutation paths for this PRD: (a) the `private/` path filter in the publish step (R-040-4, killed by
  T-040-4 when the filter is removed); (b) the pre-restore snapshot before a real restore (R-040-6, killed
  by T-040-6); (c) the conflict-copy branch in the merge (R-040-7, killed by T-040-7); (d) the `--dry-run`
  default in the MCP tool (R-040-17, killed by T-040-18).

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Google Drive, OneDrive or Dropbox app verification takes months or is refused for a public app | high | med | they are 4.x, not 4.0-beta (section 9.7); scope classification checked before the choice (Q3) |
| The merge produces a wrong result that looks clean | med | high | conflict copies on any doubt; frontmatter never auto-merged; golden fixtures (T-040-7) |
| The git provider's plaintext mode is used by default by mistake | med | high | new setups default to encrypted mode (R-041-9); migration keeps plaintext only for existing remotes |
| Restore tests pass on a fixture but fail on real vaults | med | med | monthly restore test on the user's own vault copy; measured results in `doctor` |
| This PRD is larger than phase P4 allows | high | high | the 4.0-beta set in section 9.7 is the cut line; Google Drive, OneDrive, Dropbox and LAN move to 4.x |
| Retention set is too small, and a user loses an older state | low | med | the set is configurable within bounds; defaults in Q4 |

## 16. Open questions
- Q1: Is WebDAV (Nextcloud) in 4.0-beta or 4.x? Options: 4.0-beta (proposed, no vendor registration) or
  4.x. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q2: LAN peer provider: 4.x, or a later step of PRD-042? Options: 4.x (proposed), or in P4. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q3: Google Drive OAuth verification for a public app. Scope classification is not verified in this
  draft; the scope needed (app-private folder or the user's visible files) decides whether verification is
  a simple review or a security assessment. Check current Google policy before the 4.x choice. Decided by: Mesut.
- Q4: Retention defaults (section 9.3) and whether they are configurable. Options: fixed defaults
  (proposed), or user-set within bounds. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q5: Confirm the section 11 budgets as budgets, after a P4 baseline. Decided by: Mesut.
- Q6: Git plaintext mode for existing remotes: keep it silently, or prompt once after the upgrade?
  Recommended: prompt once, with the exact files that a plaintext remote exposes. Decided by: Mesut
  (with PRD-041, Q1). **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q7: Whether `backup prune --all` belongs to PRD-040 or PRD-070. Decided by: Mesut, at PRD-070. **Decided 2026-11-30 (Mesut): PRD-040 owns `backup prune --all`.**
- Q8: Google Drive and Dropbox both support folder sync natively; does humona use the vendor's sync
  client's folder instead of an API? Options: API provider (this PRD) or a folder provider over the
  vendor's synced folder (no OAuth). Recommended: folder provider first. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.0 | Approved by Mesut. Questions in section 16 that wait for a measurement, spike or phase start stay open and are decided when that point comes | Mesut (approval) |
| 2026-11-30 | 0.3 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.2 | Opus review: proposed ADR numbers renumbered to the global registry (docs/adr/README.md) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft written with `docs/templates/prd.md`; drafted by Claude (Haiku), review pending | Claude (draft), Mesut (review pending) |
