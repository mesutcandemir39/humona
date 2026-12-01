---
id: "070"
title: "Versioning: history, diff, restore, blame, fork, merge, rewind"
status: approved
version: "4.0-beta"
phase: "P5"
owner: Mesut
created: 2026-11-27
updated: 2026-12-01
depends_on: ["000", "003", "010", "020", "022", "040", "062", "071"]
adrs: ["0004", "0007"]
---

# PRD-070: Versioning

## 1. Summary
This PRD gives the vault a history that a person can read and act on. It adds `humona history`, `diff`,
`restore`, `blame`, `fork`, `merge`, `discard` and `rewind <session>`, and it makes every automatic change one
recorded revision with a reason and provenance (session, agent, model, date). The history works in two layers:
a local journal that is always written before a file changes, and the vault's git history when git is present.
Without git, the journal alone gives the same commands. Changes reach phase P5 (4.0-beta). The measurable result:
on a fixture vault, every write produces exactly one revision with a reason, and `rewind <session>` restores the
notes that one session changed, with no change to any other note, on both the git and the no-git backend.

## 2. Problem
Observed on 2026-11-27 in the maintainer's vault (`memory/`, a git repository, measured with `git log`):

- The vault has 144 commits. 91 of them have the generic subject `humona: <host> <date>` written by `sync_push`
  (`engine/humona.py:3138`), which runs `git add -A` and commits everything in one batch. One commit mixes changes
  from several sessions and agents, so the history cannot say who wrote a line.
- The 3.x engine has no `history`, `diff`, `restore` or `blame` command. Undoing one bad edit means working in git
  by hand, and the user has to know which commit holds it.
- Without git, `sync_push` returns at once (`engine/humona.py:3128-3131`, when there is no `.git`). A vault without
  git has no revision history at all; `humona backup` (tar.gz) is the only copy.
- A session that writes wrong notes cannot be undone as a unit. `rewind` does not exist; the design (section 10)
  names it as a required safety feature.

## 3. Goals
- G1: Every automatic change is one revision with a non-empty reason and provenance (session, agent, model, command).
- G2: The user can read, compare, restore and attribute the history of any note with one command each.
- G3: Parallel work is isolated: an agent or a fork writes to its own branch, and merging is explicit.
- G4: One session's changes can be reverted as a unit, and the revert is itself revertible.
- G5: Everything works without git, and nothing is rewritten: history is append-only.

## 4. Non-goals
- Rewriting history to remove a secret that was committed. Git history is append-only by rule (R-070-15). Secrets are
  stopped before they are written (R-070-13) and the remote is protected by PRD-040 and PRD-041.
- Sync transport, remotes and encryption. Owned by PRD-040 and PRD-041. This PRD changes only how sync commits
  (R-070-14) and says what sync must call.
- Permission modes and the audit log format. Owned by PRD-071. This PRD names the approval rules it needs.
- Agent worktrees and runtime. Owned by PRD-062. This PRD defines `fork --agent` as a branch, nothing more.
- Note-level diff in a GUI or a timeline view. Owned by PRD-080 (control panel).
- Undo of non-note files (`settings.json`, hook files). Owned by PRD-090 (migration snapshots).

## 5. Users and real scenarios
Users: the maintainer; any user who edits notes with the AI; an agent that writes to memory in its own branch.

- Given a note the AI rewrote wrongly yesterday, when the user runs `humona history <note>` and then
  `humona restore <note> <rev>`, then the note returns to that content and a new revision records the restore.
- Given a session that wrote six notes in the wrong project, when the user runs `humona rewind <session>` (dry run
  shows the six notes), then after `--yes` those notes are back to their content before that session, and a second
  `rewind` of the same session reports nothing to do.
- Given an agent that must not touch the main memory, when `humona fork <name> --agent <agent>` runs, then the agent
  writes to the fork, the main vault hash is unchanged, and `humona merge <name>` (dry run first) applies the notes that
  merge cleanly.
- Given a machine without git, when the user runs `humona blame <note>`, then each line shows the session, agent,
  model and date of the revision that introduced it, the same as on a machine with git (golden test).

## 6. Requirements
- R-070-1 (MUST): Every write to a note goes through one vault write function. It appends a journal entry and stores the
  new content before the file is replaced. An interrupted write leaves either the old file or the new file, never a
  partial one, and the journal agrees with the file (test: kill during write).
- R-070-2 (MUST): Each logical operation makes one revision: one git commit when git is present, and always one journal
  entry. The commit or entry has a non-empty reason and the trailers `Humona-Session`, `Humona-Agent`, `Humona-Model`
  and `Humona-Command`. A value that is not known is written as `unknown`, never omitted.
- R-070-3 (MUST): `humona history <note>` lists the revisions of the note, newest first, with revision id, time,
  session, agent, model and reason. `--json` follows the envelope of PRD-021.
- R-070-4 (MUST): `humona diff <note> [rev]` prints a unified diff between `rev` (default: the last revision) and the
  current file. It exits 0 in both cases; `--check` exits 1 when the two differ.
- R-070-5 (MUST): `humona restore <note> <rev>` writes the content of `rev` as a new revision with reason
  `restore <note> to <rev>`. Restoring that revision returns the previous content.
- R-070-6 (MUST): `humona blame <note>` attributes each line to the revision that introduced it, showing session, agent,
  model and date. With git it uses `git blame` plus the trailers; without git it replays the journal. Both backends give
  the same output on the same fixture (golden).
- R-070-7 (MUST): Without git every R-070-1 to R-070-6 behaviour holds, `sync` reports `no git: local history only` and
  exits 0, and `humona doctor` shows the same line as a result.
- R-070-8 (MUST): `humona fork <name> [--agent NAME]` creates an isolated branch of the vault: a git branch `fork/<name>`
  when git is present, or a copy under `state/forks/<name>/` without git. The main vault is unchanged by writes in the
  fork (hash test). Writes in a fork carry the fork name in their trailer.
- R-070-9 (MUST): `humona merge <name>` is a dry run unless `--yes` is given. It merges note by note with a 3-way merge
  (base, fork, main). A note that conflicts is left unchanged on both sides and listed. No conflict marker is written
  into any note.
- R-070-10 (MUST): `humona discard <name> --yes` moves the fork to `state/forks/.trash/`, where it stays for 30 days
  (proposal, Q3). `humona fork restore <name>` brings it back during that time. Removal after 30 days is done only by an
  explicit purge command.
- R-070-11 (MUST): `humona rewind <session> [--yes]` is a dry run unless `--yes` is given. For each note the session changed,
  it restores the content before the session's first change to that note, using a 3-way merge when later revisions by
  other sessions exist. Notes that conflict are left unchanged and listed. The rewind is one revision and can be reverted
  with `restore`.
- R-070-12 (MUST): `restore` and `rewind` write only inside the vault (or the fork). A path that resolves outside the vault
  is refused (exit 2) before any write, and every model-chosen path goes through `inside()` (project rule).
- R-070-13 (MUST): Reasons and trailers are built from the command name and a short generated text, capped at 200
  characters, and are secret-scanned with the PRD-053 pattern set before they are written. A reason never contains prompt
  text or note body text.
- R-070-14 (SHOULD): `sync` does not make a catch-all commit with a generic subject. Changes that no command recorded (edits
  made in an editor) are committed as `user edit (found at sync)` with the list of paths and `Humona-Agent: user`.
- R-070-15 (MUST): History is append-only. No command rewrites a commit, deletes a commit or force-pushes. Old 3.x commits
  (`humona: <host> <date>`) are shown as revisions with session `unknown` and the commit date.
- R-070-16 (MUST): Journal entries are kept 90 days (proposal, Q2). A content object is removed only when no journal entry
  and no git commit refers to it. The test runs a garbage collection on a fixture and checks every remaining revision still
  restores.
- R-070-17 (MUST): Every writing command accepts `--reason TEXT`. Without it the reason is the command name with its main
  argument.
- R-070-18 (SHOULD): MCP exposes `history`, `diff` and `blame` as read-only tools and `restore`, `fork`, `merge`, `discard`
  and `rewind` as write tools. `merge`, `discard` and `rewind` require the chat approval rule of PRD-071 in propose-only mode.
- R-070-19 (MUST): `fork`, `merge`, `discard`, `rewind` and `restore` each write one line to the audit log of PRD-071.
- R-070-20 (MAY): `humona history --since DATE` and `--session SID` filter the listing.

## 7. Surfaces

### 7.1 CLI command and JSON output
```text
humona history <note> [-n N] [--since DATE] [--session SID] [--json]
humona diff <note> [rev] [--check] [--json]
humona restore <note> <rev> [--reason TEXT]
humona blame <note> [--json]
humona fork <name> [--agent NAME]
humona fork restore <name>
humona merge <name> [--yes] [--json]              # dry run without --yes
humona discard <name> --yes
humona rewind <session> [--yes] [--json]          # dry run without --yes
humona sync                                        # existing; R-070-14 applies
```
Revision ids: the short git commit id when git is present, `j<seq>` (journal sequence) when not. A repository that has both
shows both in `history --json` (field `ids`).
Exit codes: 0 success; 1 unresolved conflicts (the other notes are applied); 2 refused (missing `--yes`, unknown note or
revision, path outside the vault, invalid fork name); 3 lock held by another process.

```json
{ "schema": 1, "command": "history", "note": "[[alpha-retry-policy]]", "revisions": [
  { "id": "j1042", "ts": "2026-11-26T18:02:11Z", "session": "3fff666a", "agent": "main",
    "model": "claude-haiku-5-5", "reason": "remember: retry policy", "unknown_fields": [] } ] }
```

```json
{ "schema": 1, "command": "rewind", "session": "3fff666a", "dry_run": true,
  "notes": [ { "note": "[[alpha-retry-policy]]", "action": "restore", "conflict": false } ],
  "conflicts": [] }
```

Human output wording is not a compatibility promise. Any change to the JSON shape is a MAJOR change under VERSIONING.md unless
the field is new and additive.

### 7.2 MCP tool
- name: `history`; read-only: yes; input: `{ "note": string, "limit": int }`; output: the `revisions` array.
- name: `diff`; read-only: yes; input: `{ "note": string, "rev": string }`; output: `{ "diff": string }`.
- name: `blame`; read-only: yes; input: `{ "note": string }`; output: `{ "lines": [{ "line", "rev", "session", "agent", "model", "date" }] }`.
- name: `restore`; read-only: no; input: `{ "note": string, "rev": string, "confirm": "yes" }`; output: `{ "revision": string }`.
- name: `rewind`; read-only: no; input: `{ "session": string, "confirm": "yes" }`; output: the rewind object above. `confirm` is required and the
  dry run is the default; the chat yes is the authorization.
- name: `fork`, `merge`, `discard`; read-only: no; same confirm rule for `merge` and `discard`.
- Errors: `{ "error": { "code": "refused" | "conflict" | "not_found" | "locked", "message": string } }`.
- Reference entry: `docs/spec/mcp.md` (PRD-023).

### 7.3 Skill and slash command
- skill: `history` (listed in the design, section 6); slash command: `/history`.
- calls: `history`, `diff`, `blame` freely; `restore`, `fork`, `merge`, `discard`, `rewind` only after the user's yes in chat,
  and `rewind` is always shown first as a dry run.
- The skill never passes `--yes` or `confirm` without that chat yes.

## 8. Data and spec changes
- Vault schema (`memory/.humona-schema.json`): none. No note or frontmatter key changes.
- Memory Spec v1 (PRD-010): none. Commit trailers and journal fields are a history format, documented in `docs/spec/history.md`
  (written with this PRD), not in the note spec.
- Journal (local, not in the vault, not synced): `state/history/journal.jsonl`, one object per line with `seq`, `ts`, `op`
  (`write`, `delete`, `restore`, `fork`, `merge`, `discard`, `rewind`), `path`, `before` and `after` (sha256 of content),
  `session`, `agent`, `model`, `command`, `reason`, `fork` (or null).
- Content objects: `state/history/objects/<sha256>` (plain UTF-8 markdown; deduplicated).
- Forks without git: `state/forks/<name>/` (a vault copy), `state/forks/.trash/`.
- Git: the vault's own `.git`. New commit subject: `humona: <reason>`. Trailers as in R-070-2.
- State store (PRD-022): not used. The journal is a file for simplicity and crash safety (append plus fsync), and it is not
  a second source of truth: notes stay the truth (ADR 0004).
- Migration: no conversion of old commits (R-070-15). The journal starts at the first 4.0 write. The 3.x sync subject stays readable.

## 9. Design notes
Two layers:

```text
write op -> journal entry + object (always, local)  -> file replaced
          -> commit (only when .git exists): one per op, trailers, reason
history / blame / restore / rewind: read git when present, else the journal
fork: git branch fork/<name>  |  state/forks/<name>/ copy (no git)
merge: 3-way per note (base = common revision, fork, main); conflicts listed, never marked
```

- Why a journal and not only git: without git there would be no history at all (section 2). The journal is cheap,
  local and works offline.
- Why git and not only the journal: git is already the sync transport (PRD-040) and gives the remote copy. The
  journal is not synced.
- Why one commit per operation: a batch commit cannot be attributed or rewound (section 2). A batch operation such as
  consolidate names every path in the commit body.
- Rejected alternatives:
  - SQLite as the history store: rejected, because content would become a second truth beside the files (ADR 0004).
  - Conflict markers in notes on merge: rejected, because a marker in a note is a broken note that the AI may read as content.
  - Automatic merge of forks: rejected, because merge changes the main memory and needs approval (design section 17, answer 8).
- Needed ADRs (to be written, not yet in `docs/adr/`):
  - ADR 0051: versioning uses the vault's git as shared history and a local journal as the always-on history.
  - ADR 0052: one commit or journal entry per logical operation with provenance trailers; replaces the batch sync commit.
  - ADR 0053: forks are git branches, or state copies without git; merge is per-note 3-way and never writes conflict markers.
- Code locations: `engine/humona.py:3128-3152` (`sync_push`, `cmd_sync`, batch `git add -A` at `:3136`), `:2992` (`git()` wrapper
  with its timeout and lock, reused), `:3028` (`SyncLock`), `:3052` (repair), `:1865` (`cmd_archive`, a write path that gains a revision),
  `:1946` (`cmd_forget`, the only deletion path, which records an audit line but still deletes).
- Coordination with PRD-040: sync keeps its transport; only the commit step in `sync_push` changes (R-070-14).

## 10. Tests
| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-070-1 | integration | R-070-1 | all four | Kill the process at 20 points during a write: after restart the file equals the old or the new content, and the last journal entry's `after` hash matches the file. |
| T-070-2 | integration | R-070-2 | all four | Each writing command (remember, archive, link, restore, rewind, merge) yields exactly one commit (git) and one journal entry, both with a reason and the four trailers. |
| T-070-3 | golden | R-070-3 | all four | `history --json` on the fixture equals `tests/golden/history/history.json`; order is newest first. |
| T-070-4 | unit | R-070-4 | all four | `diff` output equals the golden unified diff; `--check` exit 1 when changed, 0 when equal. |
| T-070-5 | unit | R-070-5 | all four | Restore then restore-of-restore returns the original bytes; both create a revision with the reason text. |
| T-070-6 | golden | R-070-6 | all four | `blame` output on a fixture with three sessions and two agents is identical on the git backend and the no-git backend. |
| T-070-7 | integration | R-070-7 | all four | A vault without `.git`: T-070-2 to T-070-6 pass; `sync` prints `no git: local history only` and exits 0; `doctor` shows the same line. |
| T-070-8 | integration | R-070-8 | all four | Writes in `fork x --agent a` leave the main vault hash unchanged; the fork trailer equals `x`; both on the git and the no-git backend. |
| T-070-9 | integration | R-070-9 | all four | Merge dry run changes nothing; with `--yes`, a clean note merges and a conflicting note is unchanged on both sides and listed; no file contains `<<<<<<<`. |
| T-070-10 | integration | R-070-10 | all four | `discard --yes` moves the fork to `.trash/`; `fork restore` brings it back; a purge request before 30 days is refused. |
| T-070-11 | integration | R-070-11 | all four | Session with six changed notes: dry run lists six; `--yes` restores them; a note later changed by another session is merged, and a conflicting one is listed and unchanged. |
| T-070-12 | security | R-070-12 | all four | `restore` to a note path `../outside.md` and a symlink to outside the vault are refused (exit 2) before any write; outside file hash unchanged. |
| T-070-13 | security | R-070-13 | all four | A reason containing a fixture token is refused by the secret scan; a reason of 500 characters is cut to 200; no reason contains note body text (fixture check). |
| T-070-14 | integration | R-070-14 | all four | An editor edit with no command is committed at sync as `user edit (found at sync)` with the path listed and `Humona-Agent: user`. |
| T-070-15 | migration | R-070-15 | all four | On a copy of the maintainer's vault (91 generic commits): `history` shows them with session `unknown`; the commit count and object ids are unchanged after every command (hash check on `.git`). |
| T-070-16 | integration | R-070-16 | all four | Journal entries older than 90 days are pruned; objects still referenced are kept; after GC every remaining revision restores byte for byte. |
| T-070-17 | unit | R-070-17 | all four | A writing command without `--reason` uses the default reason; with `--reason` it uses the given one; both are capped at 200. |
| T-070-18 | conformance | R-070-18 | all four | MCP tool list: the read-only tools are marked read-only; in propose-only mode `merge`, `discard` and `rewind` are refused until the chat approval flag. |
| T-070-19 | integration | R-070-19 | all four | Each of fork, merge, discard, rewind and restore writes one audit line (PRD-071 format). |
| T-070-20 | unit | R-070-20 | all four | `--since` and `--session` filters return the expected subset of the fixture. |
| T-070-21 | unit | R-070-2 | all four | Unknown session or agent writes `unknown` in the trailer; no trailer is omitted (fixture with an unset environment). |

Failure and edge cases:
- T-070-22 (integration): a rewind whose target content no longer exists in the journal or git refuses the note with a named reason and changes nothing for it.
- T-070-23 (perf): `history` for a note with 500 revisions returns in under 200 ms (see section 11).

Coverage (R to T):
- R-070-1: T-070-1
- R-070-2: T-070-2, T-070-21
- R-070-3: T-070-3
- R-070-4: T-070-4
- R-070-5: T-070-5
- R-070-6: T-070-6
- R-070-7: T-070-7
- R-070-8: T-070-8
- R-070-9: T-070-9
- R-070-10: T-070-10
- R-070-11: T-070-11, T-070-22
- R-070-12: T-070-12
- R-070-13: T-070-13
- R-070-14: T-070-14
- R-070-15: T-070-15
- R-070-16: T-070-16
- R-070-17: T-070-17
- R-070-18: T-070-18
- R-070-19: T-070-19
- R-070-20: T-070-20

## 11. Performance budget
| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| Write overhead (journal + object + commit) | < 15 ms p95 (proposal) | 300 warm writes on a 5,000-note vault, p95, `tests/perf/write.py` | not measured |
| `history <note>` with 500 revisions | < 200 ms (proposal) | 20 warm runs, median | not measured |
| `blame` of a 2,000-line note | < 1 s (proposal) | 10 runs, median, both backends | not measured |
| Journal size per year at 50 writes per day | < 20 MB (proposal) | computed from the fixture | not measured |

## 12. Security and privacy
- Threat: a secret enters a commit or journal entry through a reason or a note body. Mitigation: secret scan before every write
  (R-070-13); the journal is local. Test: T-070-13.
- Threat: a path escape through `restore` or `rewind` writes outside the vault. Mitigation: `inside()` and symlink check
  (R-070-12). Test: T-070-12.
- Threat: an agent in a fork reads or writes outside its scope. Mitigation: fork trailers are checked at merge; the agent's
  write scope comes from PRD-071. Test: T-070-8 and PRD-071 tests.
- Threat: a hostile note causes a mass rewind that deletes content. Mitigation: rewind is a dry run by default, never deletes
  content (restore writes a revision), and is revertible. Test: T-070-11.
- Threat: history is used to reconstruct deleted notes after `forget`. Mitigation: documented behaviour; a forgotten note's
  revisions remain in git until the user rewrites history themselves (non-goal, section 4). The journal is pruned after 90 days.
- What is stored, where, for how long: journal and objects in the state directory (90 days, R-070-16); git commits in the vault
  for as long as the repository exists; fork copies until discarded and purged.

## 13. Rollout and migration
- Default: the journal is on from the first 4.0 write; forks are off until used; sync keeps its transport.
- Migration: no conversion. Old commits stay (R-070-15). The first 4.0 write creates the journal.
- Rollback: a 3.x engine ignores `state/history/` and `state/forks/`; git commits stay readable; 3.x sync writes its old subject.
  Trailers are plain lines and do not stop an older `git log`. `settings.json` is not changed by this PRD.
- Without git (new vaults or a user who removes `.git`): local history only, with the message of R-070-7.

## 14. Audit checklist
- [ ] PASS  [ ] FAIL  Every requirement in section 6 has at least one passing test in section 10.
- [ ] PASS  [ ] FAIL  Every test in section 10 is named after a requirement it proves (no orphan tests).
- [ ] PASS  [ ] FAIL  Tests fail when the feature is removed (mutation check on the key paths named below).
- [ ] PASS  [ ] FAIL  No behaviour outside section 1 and section 6 was added (scope check against the diff).
- [ ] PASS  [ ] FAIL  docs/spec (history format, CLI/JSON reference, MCP reference) and skill text match the behaviour.
- [ ] PASS  [ ] FAIL  Section 11 budgets measured on all four platforms and met.
- [ ] PASS  [ ] FAIL  Section 12 security cases all have passing tests.
- [ ] PASS  [ ] FAIL  Migration tests still green (tests/migration/, including the 91 generic commits) and rollback verified.
- [ ] PASS  [ ] FAIL  Full suite green on all four platforms; no regression against the last release.
- [ ] PASS  [ ] FAIL  CHANGELOG entry written; ADRs 0051 to 0053 exist for the decisions in section 9.
- Key mutation paths for this PRD: the write-then-journal order in the single write function (reverse it must fail T-070-1);
  the `--yes` gate on `merge`, `discard` and `rewind` (remove it must fail T-070-9, T-070-10, T-070-11); the `inside()` check in
  `restore` (remove it must fail T-070-12); the secret scan of reasons (remove it must fail T-070-13); the one-commit-per-operation
  rule in `sync_push` (restore the batch `git add -A` must fail T-070-2 and T-070-14).

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Two backends (git and journal) produce different history | med | high | Golden test on both backends (T-070-6); the journal is written even with git |
| Journal and git disagree after a crash | med | med | Journal first, then file, then commit; reconciliation at next start (T-070-1) |
| Per-operation commits make the git history much longer | high | low | Acceptable by design; `git gc` as in 3.x (`engine/humona.py:990`) |
| Merge logic is wrong for notes with frontmatter | med | med | Frontmatter merged key by key; conflicts left unchanged (T-070-9) |
| The PRD is larger than phase P5 allows | med | med | Forks (R-070-8 to R-070-10) can move to P5 late; history and restore come first |

## 16. Open questions
- Q1: Revision ids. Options: git short id plus journal sequence (this PRD's proposal); journal sequence only. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q2: Journal retention. Options: 90 days (proposal); 365 days; keep forever. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q3: Trash retention for discarded forks. Options: 30 days (proposal); until purged by the user. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q4: Whether sync commits of user edits (R-070-14) are shown as one commit per file or per sync. Options: one per sync (this PRD's proposal); one per file. Decided by: Mesut, with PRD-040. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q5: Whether `history` shows git-only revisions made before the journal existed as separate entries. Options: yes, with session `unknown` (this PRD's proposal); hide them. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.0 | Approved by Mesut. Questions in section 16 that wait for a measurement, spike or phase start stay open and are decided when that point comes | Mesut (approval) |
| 2026-11-30 | 0.3 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.2 | Opus review: proposed ADR numbers renumbered to the global registry (docs/adr/README.md) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft by Claude (Haiku), review pending | Claude (Haiku) |
