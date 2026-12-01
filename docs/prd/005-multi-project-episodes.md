---
id: "005"
title: "Multi-project episodes"
status: approved
version: "3.1"
phase: "3.1"
owner: Mesut
created: 2026-11-27
updated: 2026-12-01
depends_on: []
adrs: []
---

# PRD-005: Multi-project episodes

## 1. Summary
An episode, the automatic summary of a session, is filed under the project of the session's working
directory. A session that starts in the workspace root and then edits files in four repositories is
filed under the workspace root, and the other three repositories never see it. This PRD attributes each
file edit to the repository that owns the file, writes one episode per session under the dominant project,
and lists the other projects in a new optional frontmatter key `projects`. Project-filtered reads include
the episode for every listed project. Success is measured by a simulated two-project session producing one
episode whose `project` is the one with most events and whose `projects` lists both, and by the 3.0.1
single-project output staying byte-identical.

## 2. Problem
Source: `memory/projects/humona/plan-2026-11-27-real-use-fixes.md`, item 5, observed on 2026-11-27. The
session started in the workspace root (project `general`). Work touched four projects: a theme repository,
a document-checking project, a personal project and a German-client project. The automatic episode stayed
`general`, so `humona context -p <project>` for each of the four did not show the work.

Cause, from the code:
- `cmd_sense()` tags every sensory line with `project_of(cwd)`, the project of the session's current
  directory. An edit to a file in another repository is recorded as `general` if the shell stayed in
  `general`. The file path is recorded relative to `project_root(cwd)`, or absolute when it lies outside
  it (`cmd_sense`, `PostToolUse` branch).
- `cmd_consolidate()` groups events by `(project, session)` and writes one episode per group. The
  transcript digest is attached only to the dominant group (`main[sid]`). A session whose events are all
  tagged with the cwd project gets one episode under that project, whatever the files were.
- `project_of()` runs a `git` subprocess with a two-second timeout. Calling it for every edited file in a
  `PostToolUse` hook would add latency to every edit, so the design must not call it per event as is.

Measurement to confirm the gap after the change: the number of sessions in the real sensory trace whose
edited files span more than one project, and the number of episodes filed under the workspace root that
contain file edits (both counted before and after; Q4).

## 3. Goals
- G1: Work in a repository is recorded under that repository's project, whatever the shell's directory.
- G2: One session is one episode, filed under the project where most of the work happened, and listed
  under every project it touched.
- G3: Project-filtered reads find the episode for each listed project.
- G4: Single-project sessions produce the same files as 3.0.1.
- G5: The hook path does not gain a subprocess or a block.

## 4. Non-goals
- Changing the bash attribution: commands stay with the cwd project (R-005-2). Commands that `cd` into
  another repository are an open question (Q2).
- A per-project summary text. One summary per session; the summary text is not split (Q3).
- Any change to the sensory line format (R-005-7).
- The schema version. Stated in section 8: it stays 1.
- The dream cycle and utility learning (plan phase 2).

## 5. Users and real scenarios
- Given a session that starts in the workspace root, edits three files in project A and one in project B,
  when the session ends, then one episode is written under A, its `projects` lists `[A, B]`, and
  `humona context -p B` shows the episode.
- Given a session in project A that never leaves A, when the session ends, then the episode is byte-
  identical to the 3.0.1 output for the same events, with no `projects` key.
- Given a session where an edit fails inside the attribution helper, when the hook runs, then the event is
  recorded under the cwd project, the hook exits 0, and no subprocess is started.
- Given `humona episode` run in the workspace root for a session that edited two projects, when no `-p`
  is given, then the episode is filed under the dominant project.

## 6. Requirements
- R-005-1 (MUST): An edit, write, multi-edit or notebook-edit event that carries a file path is attributed
  to the project that owns that file: the project id `project_of` would return for the file's directory.
  A file outside every project root is attributed to the cwd project.
- R-005-2 (MUST): Bash events and events without a file path keep the cwd project attribution.
- R-005-3 (MUST): At session end, at catch-up, and for `humona episode` without `-p`, one episode is
  written per session under the dominant project: the project with the most attributed events. A tie goes
  to the cwd project if it is one of the tied projects, otherwise to the alphabetically first project id.
- R-005-4 (MUST): When more than one project has events, the episode frontmatter has `projects: [...]`
  listing the dominant project first and the others by descending event count. A single-project episode
  has no `projects` key and its bytes equal the 3.0.1 output for the same input.
- R-005-5 (MUST): For each project in `projects`, project-filtered reads (`humona context -p`,
  `humona timeline -p`, and search with a project filter) include the episode.
- R-005-6 (MUST): The transcript digest and the optional LLM gist are produced once per session and written
  once, in the one episode; no text is repeated in another episode.
- R-005-7 (MUST): The sensory line format (the `LINE_RE` pattern) is unchanged, and 3.0.1 sensory lines
  parse with the 3.1 engine.
- R-005-8 (MUST): The episode body shows an edited file's path relative to its own project root, prefixed
  with the project id when the project is not the episode's dominant project. A path outside every project
  is written in `~/` form. No absolute path beginning with the user's home directory is written to a
  vault note.
- R-005-9 (MUST): Consolidation is idempotent: a second run over the same sensory input writes byte-identical
  episode files.
- R-005-10 (SHOULD): The project id for a file is derived without a subprocess: the repository root is found
  by walking up for `.git`, and the id is read from the origin URL in its config file, falling back to the
  folder name. For every fixture repository the id equals `project_of()` for the same directory.
- R-005-11 (MUST): `SCHEMA` stays 1. The engine keeps frontmatter keys it does not write when it rewrites a
  note (`merge_header`), so a 3.0.1 engine rewriting a 3.1 episode keeps the `projects` key.
- R-005-12 (MUST): On the first consolidation after the upgrade, split episodes written by 3.0.1 for the
  same session id are moved to the archive folder, not deleted, and replaced by the merged episode. A
  `## Summary` from a moved episode is kept in the merged episode, under a heading naming its project when
  it is not the dominant one.
- R-005-13 (MUST): Attribution in the `PostToolUse` hook never blocks and never raises out of the hook: when
  the helper fails, the event is recorded with the cwd project and the hook exits 0.

## 7. Surfaces

### 7.1 CLI command and JSON output
```text
humona episode ["summary"] [-p PROJECT] [--session SID]   # without -p: dominant project of the session
humona consolidate                                         # SessionEnd; output unchanged
humona catchup                                              # unchanged command; applies R-005-3
humona context -p PROJECT [--json]                          # includes episodes listing PROJECT in projects
humona timeline -p PROJECT [--json]                         # same
```
Output of `humona episode` is unchanged (`episode → PATH`). The JSON shapes of `context` and `timeline`
are unchanged; an episode in them keeps its `project` and gains `projects` only when it has more than one.
Adding a key to episode JSON is additive and is MINOR under VERSIONING.md.

### 7.2 MCP tool
Not applicable in 3.1 (no MCP surface; PRD-023). When PRD-023 lands, the episode read tools return
`projects` as an array field.

### 7.3 Skill and slash command
Not applicable: no skill or slash command changes in 3.1. The session-end and memory skill text is reviewed
in the audit for any statement that an episode is filed under the cwd project; if one exists, it is changed
in the same release.

## 8. Data and spec changes
- Vault schema: `SCHEMA` stays 1. Justification: the only vault change is one optional key `projects` on
  short-term notes. A 3.0.1 engine reads the note without the key, and its rewrite keeps unknown keys
  (`merge_header` keeps every line it does not know), so no data is dropped. VERSIONING.md reserves a schema
  bump for layouts an older engine cannot read; this is not one. R-005-11 and the migration test T-005-7
  check it.
- Frontmatter: new optional key `projects` on short-term episodes, a YAML-like list of project ids. Not
  added to `META_KEYS`: the project filter reads the frontmatter directly. If it is ever added to
  `META_KEYS`, `META_SIG` must change in the same commit so cached shards rebuild (the engine's own comment
  on `META_SIG` describes this failure).
- Files moved: 3.0.1 split episodes move to the archive folder (R-005-12). None is deleted.
- Not touched by this PRD: the schema file name. The design and VERSIONING.md name `.brain-schema.json`; the
  engine writes `.humona-schema.json` and reads the legacy name. That discrepancy is recorded in the
  design document and is not changed here.
- Spec: the episode frontmatter entry in `docs/spec/` when that folder exists (PRD-010 Memory Spec v1).
- Migration: R-005-12, tested by T-005-12.

## 9. Design notes
Attribution happens when the event is written, not when the episode is written, so the session end does not
need to re-derive paths. The helper that maps a path to a project id reads the repository config directly
(R-005-10) and is used by `cmd_sense`. The grouping step in `cmd_consolidate` changes from `(project, session)`
to `session` with a per-project count; the dominant project and the `projects` list are derived from the
counts.

```text
cmd_sense (PostToolUse):  file event -> project_id_for_path(file)  (no subprocess; on error -> cwd id)
cmd_consolidate:          group by session -> counts per project -> dominant, others (R-005-3, R-005-4)
                          one write_episode(day, dominant, sid, all events, projects=[...])
write_episode:            body paths via display_path(path, dominant)                        (R-005-8)
```

Trade-offs:
- One episode per session, rather than one per project. This loses the per-project episode file, and gains a
  single summary and a single digest, which is what the session was. The project filter is kept by R-005-5.
- Attribution by file is wrong for a session that edits files in one repository and runs its tests in another.
  The tests run under the cwd project. That is accepted for 3.1 (Q2).
- The per-file subprocess was rejected because a `PostToolUse` hook runs on every edit, and `git` costs up to
  two seconds per call when it stalls.

Rejected alternatives: keep one episode per project (the observed failure would remain for the dominant-
project question), a new sensory field for the file's project (changes LINE_RE, violates R-005-7), a schema
bump (not needed, section 8).

Decision that needs an ADR before the PRD is done: the one-episode-per-session rule and the `projects` key
(section 9 is the record for now).

## 10. Tests
Tests live in `tests/test_humona.py`, named `test_T005_<n>_...` with a `# T-005-<n>` comment. Fixtures create
two or three git repositories with synthetic origin URLs under a temporary home directory; the real home and
the real sensory trace are never read (`HUMONA_VAULT`, `HUMONA_STATE`, `BRAIN_CC_PROJECTS`).

| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-005-1 | unit | R-005-1, R-005-10 | all four | A PostToolUse edit in repository B, cwd `general`: the sensory line is tagged B. For three fixture repositories the id from the config reader equals `project_of()` for the same directory. |
| T-005-2 | integration | R-005-3 | all four | Session log: cwd `general`, three edits in A, one in B: one episode, filed under A, file name carries A. |
| T-005-3 | golden | R-005-4 | all four | The two-project episode frontmatter has `projects: [A, B]`; a single-project episode equals the 3.0.1 golden bytes. |
| T-005-4 | integration | R-005-5 | all four | `context -p B` and `timeline -p B` include the episode; a project-filtered search for B finds it. |
| T-005-5 | unit | R-005-6 | all four | The transcript digest appears once in the episode; with the LLM gist switched on (stub) it is called once per session, not once per project. |
| T-005-6 | security | R-005-8 | all four | After consolidate, the vault contains no occurrence of the fixture home directory string; an out-of-root file appears as `~/...`. |
| T-005-7 | migration | R-005-7, R-005-11 | all four | 3.0.1 sensory lines parse with the 3.1 engine (golden); a 3.1 episode with `projects` rewritten by the 3.0.1 engine (kept in `tests/migration/fixtures/humona-3.0.1.py`) still has the key. |
| T-005-8 | integration | R-005-9 | all four | Two consolidation runs over the same input produce byte-identical episode files. |
| T-005-9 | unit | R-005-3 | all four | `humona episode` without `-p` files under the dominant project; with `-p B` it files under B and still lists the others. |
| T-005-10 | unit | R-005-2 | all four | A Bash event in a session with cwd A stays tagged A even when its text names a file in B. |
| T-005-11 | unit | R-005-3 | all four | Tie between A and B with cwd B: episode under B. Tie with cwd elsewhere: alphabetically first. All events outside every project: `general`. |
| T-005-12 | migration | R-005-12 | all four | Two 3.0.1 split episodes for one session: both are in the archive folder afterwards, none deleted; one merged episode exists; the dominant split episode's summary is kept. |
| T-005-13 | unit | R-005-13 | all four | Attribution helper raises: the event is recorded under the cwd project, exit 0; `subprocess.run` is patched to fail and is never called. |
| T-005-14 | perf | R-005-13 | all four | `tools/bench.py` sense row, PostToolUse p95 over 200 edit events: no more than 5% above the baseline recorded before the change. |

Failure and edge cases:
- T-005-15 (unit, R-005-1): a file path that does not exist (deleted after the edit): attributed by path, not
  by existence; no error.
- T-005-16 (unit, R-005-8): a file name containing spaces and non-ASCII letters is shown unchanged in the body.
- T-005-17 (unit, R-005-4): three projects: `projects` lists all three in count order.

Coverage (every requirement and the tests that prove it):
- R-005-1: T-005-1, T-005-15
- R-005-2: T-005-10
- R-005-3: T-005-2, T-005-9, T-005-11
- R-005-4: T-005-3, T-005-17
- R-005-5: T-005-4
- R-005-6: T-005-5
- R-005-7: T-005-7
- R-005-8: T-005-6, T-005-16
- R-005-9: T-005-8
- R-005-10: T-005-1
- R-005-11: T-005-7
- R-005-12: T-005-12
- R-005-13: T-005-13, T-005-14

## 11. Performance budget
| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| `PostToolUse` sense hook p95 | no more than 5% above baseline | `tools/bench.py` sense row, 200 edit events | not measured yet; baseline taken before the change |
| Attribution helper per file | < 2 ms p95, no subprocess | T-005-14 harness | not measured yet |
| `humona consolidate` on 507 files and one day of sensory input | < 2 s | `tools/bench.py` consolidate row | not measured yet |
| `humona hint` | no change | `tools/bench.py` hint row | 0.20-0.27 s warm, 2026-11-27 |

## 12. Security and privacy
- Threat: an episode in the synced vault exposes home-directory paths or the names of repositories the user
  did not intend to sync. Mitigation: R-005-8 writes `~/` form and project-relative paths only; the existing
  `redact()` still runs on sensory lines. Test: T-005-6.
- Threat: attribution starts a subprocess or blocks in the `PostToolUse` hook. Mitigation: R-005-10 and R-005-13.
  Test: T-005-13, T-005-14.
- Threat: reading `.git/config` from a repository the model edits. Mitigation: only the origin URL line is
  parsed; no command is executed; the file is read with a size limit. Test: T-005-1 (fixture with a hostile
  config value is parsed as text; no code runs).
- Threat: the archive move (R-005-12) loses a summary. Mitigation: summary kept in the merged episode; nothing
  is deleted. Test: T-005-12.
- Stored data: episodes (existing kind), with `projects` listing project ids. No new personal data.

## 13. Rollout and migration
- Default on. The new rule applies to sessions consolidated from the release onward, and to older sessions on
  their first consolidation (R-005-12), while their sensory events are still held (SENSORY_TTL days). Older
  sessions whose sensory events were already deleted keep their 3.0.1 episodes unchanged.
- Existing vaults: the first consolidation moves 3.0.1 split episodes of recent sessions to the archive
  (R-005-12). A dry-run path is provided by `humona migrate --dry-run` only if the migration is run through
  it; this PRD adds no separate command (Q5).
- Rollback: reinstall 3.0.1. Episodes written by 3.1 remain and are read by 3.0.1; the `projects` key is
  ignored by 3.0.1 and kept on rewrite (R-005-11). Archived split episodes stay archived and can be moved back
  by hand. No hook is added or removed, so `settings.json` is not touched.
- Migration tests: `tests/migration/` (T-005-7, T-005-12).

## 14. Audit checklist
- [ ] PASS  [ ] FAIL  Every requirement in section 6 has at least one passing test in section 10.
- [ ] PASS  [ ] FAIL  Every test in section 10 is named after a requirement it proves (no orphan tests).
- [ ] PASS  [ ] FAIL  Tests fail when the feature is removed (mutation check on the key paths named below).
- [ ] PASS  [ ] FAIL  No behaviour outside section 1 and section 6 was added (scope check against the diff).
- [ ] PASS  [ ] FAIL  docs/spec, CLI/JSON reference, MCP reference and skill text match the behaviour (episode `projects` key in the spec).
- [ ] PASS  [ ] FAIL  Section 11 budgets measured on all four platforms and met (sense hook p95 within 5%).
- [ ] PASS  [ ] FAIL  Section 12 security cases all have passing tests (T-005-6, T-005-13, T-005-1).
- [ ] PASS  [ ] FAIL  Migration tests still green (`tests/migration/`, T-005-7, T-005-12) and rollback verified by running the 3.0.1 engine on a 3.1 vault copy.
- [ ] PASS  [ ] FAIL  Full suite green on all four platforms; no regression against the last release (single-project episode golden unchanged).
- [ ] PASS  [ ] FAIL  `SCHEMA` in `engine/humona.py` is still 1, and `docs/prd/005-multi-project-episodes.md` section 8 matches it.
- [ ] PASS  [ ] FAIL  No `subprocess` call is reachable from the attribution helper (grep and T-005-13).
- [ ] PASS  [ ] FAIL  CHANGELOG entry written; ADR exists for the one-episode rule and the `projects` key.
- Key mutation paths for this PRD: the per-event attribution in `cmd_sense`; the dominant-project count in `cmd_consolidate`; the `projects` list write in `write_episode`; the archive move in the first consolidation.

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Dominant project is wrong for a session with a short, important side task | med | med | `projects` lists all; project-filtered reads find it (R-005-5). |
| Migration moves the wrong split episode to the archive | low | med | Archive, not delete; T-005-12; dry-run through `humona migrate` if available (Q5). |
| Reading `.git/config` by hand differs from `git remote get-url` in some setups (includes, worktrees) | med | med | R-005-10 fixture set includes a worktree and an include; fallback is folder name, same as `project_of`. |
| Attribution adds noticeable latency to every edit | low | med | No subprocess; budget T-005-14. |
| Schema decision is wrong for a future reader | low | med | Section 8 states the reasons and tests T-005-7 check them. |
| PRD larger than phase 3.1 allows | med | med | The largest change is the grouping step; the rest is small. |

## 16. Open questions
- Q1: Should a `projects` entry also be written for projects touched only by Bash (`cd` into another
  repository)? Options: (a) no, bash stays cwd (R-005-2, proposed), (b) parse `cd` targets. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q2: Tests run under the cwd project even when they exercise another repository. Options: (a) accept for 3.1
  (proposed), (b) attribute a test command to the repository of the files it names. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q3: One summary per session, or a summary per project? Options: one (proposed), per project (more text, more
  consolidation work). Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q4: Measurement of the gap on the real sensory trace before the change: how many sessions span more than one
  project. Decided by: the audit, which records the number.
- Q5: Should the 3.0.1 split-episode move be part of `humona migrate` with `--dry-run`, or stay inside
  consolidation? Options: (a) inside consolidation (proposed, R-005-12), (b) `humona migrate` step, which
  needs PRD-090 for its framework. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.0 | Approved by Mesut. Questions in section 16 that wait for a measurement, spike or phase start stay open and are decided when that point comes | Mesut (approval) |
| 2026-11-30 | 0.2 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft from plan item 5; schema decision (stays 1) recorded with reasons | Claude (drafted for Mesut) |
