---
id: "060"
title: "Soul"
status: approved
version: "4.0-beta"
phase: "P5"
owner: "Mesut"
created: 2026-11-27
updated: 2026-12-01
depends_on: ["000", "010", "011", "032", "051", "070", "071"]
adrs: ["0010", "0012", "0048"]
---

# PRD-060: Soul

## 1. Summary
PRD-060 adds the orchestrator's Soul: one plain markdown file, `0-Soul/SOUL.md`, that states the
orchestrating assistant's values, tone, planning and delegation rules, a never-do list and what it is
learning now. A capped copy (1,500 characters) is injected at session start through the Claude Code
hook, through an MCP resource and, for harnesses without hooks, through an instruction-file block
rendered by PRD-032. The brain never edits the file itself: it may only write a proposal derived from
feedback notes, and a proposal is applied only when Mesut runs `humona soul accept`. Every version is a
git commit. The Soul is context for the assistant. It is not a claim that the assistant is conscious or
has feelings, and the file says so. Success is measured by a session-start block inside the cap, and by
a proposal that is never applied without an accept.

## 2. Problem
Observed on 2026-11-27 (memory note `plan-2026-11-27-real-use-fixes`, phase 3, item 13; design
section 9):

- Each session starts with the same generic assistant. Tone, planning habits and the rules Mesut
  repeats in corrections (feedback notes in the vault) live in separate notes and are recalled only
  when a prompt happens to match them. Nothing states them once, in one place, for the orchestrator.
- The corrections are already recorded as notes, but no path turns a repeated correction into a
  durable rule that the next session reads first. The Soul is that path, and the approval step is what
  keeps it safe.
- There is no measurement yet. This PRD defines the measurements: session-start block size and
  latency (section 11), and the count of proposals that were accepted, rejected or left pending in the
  first 30 days of use (to be recorded in the P5 phase audit).

## 3. Goals
- G1: The orchestrator's identity is one readable file in the vault, in English, that Mesut can open
  in any editor.
- G2: The same Soul text reaches the assistant at session start in every supported harness, inside a
  fixed size cap.
- G3: The brain proposes Soul changes, and only Mesut applies them. Nothing changes SOUL.md without an
  explicit accept.
- G4: Every Soul version is recoverable from git, and every proposal can be inspected before it is
  decided.
- G5: The file states plainly that it is context, not a claim of consciousness.

## 4. Non-goals
- Per-agent souls and their installation. Owned by PRD-061.
- Agent runtime, worktrees and run state. Owned by PRD-062.
- Automatic correction detection. Owned by PRD-051; this PRD consumes its feedback notes.
- Rewinding the whole brain or a note to an earlier version. Owned by PRD-070; a Soul rollback in this
  PRD is a new proposal that restores an older text.
- Permission classes and the audit log. Owned by PRD-071; this PRD names the class it needs
  (`approve`).
- Any personality claim, emotional state or self-model beyond the text the user writes and approves.
- Multi-language Soul files. ADR 0010 fixes English.

## 5. Users and real scenarios
Users: Mesut (owner, approves every change); any AI session that starts in the vault (reads the
block); a contributor reading `docs/spec` for the file format.

- S1: Given `0-Soul/SOUL.md` exists and is 1,100 characters, when a Claude Code session starts, then
  the SessionStart hook emits the full Soul block inside the session context, and the block is the
  same text `humona soul show` prints.
- S2: Given the feedback notes contain three corrections about asking before deleting, when Mesut runs
  `humona soul propose`, then a proposal file appears with a diff that adds one line to "Never do",
  SOUL.md is unchanged, and the proposal lists the three source notes.
- S3: Given a pending proposal whose base version is older than the current SOUL.md, when Mesut runs
  `humona soul accept <id>`, then the command refuses with a conflict message and writes nothing.
- S4: Given Mesut edits SOUL.md by hand with an editor and saves a file that is 1,700 characters, when
  `humona doctor` runs, then one line reports the file over the cap and names the section to shorten.

## 6. Requirements
- R-060-1 (MUST): `0-Soul/SOUL.md` and every proposal are written in English. The canonical headings
  are in English (section 9.1), and `humona doctor` reports a SOUL.md whose canonical headings are
  missing or renamed. `humona soul accept` refuses a proposal that fails the same check.
- R-060-2 (MUST): SOUL.md has six sections in this order: Identity, Values, Tone, Planning and
  delegation, Never do, Learning now. It starts with the disclaimer line of section 9.1, which says the
  file is context and not a claim of consciousness.
- R-060-3 (MUST): The injected Soul block is at most 1,500 characters including the block wrapper and
  the truncation marker. When SOUL.md is longer, the block keeps whole sections in order, stops at the
  last section that fits, and ends with the marker `[soul truncated: run humona soul show]`. It never
  cuts inside a word.
- R-060-4 (MUST): Three injection paths exist: the Claude Code SessionStart hook, the MCP resource
  `humona://soul`, and the instruction-file block rendered by PRD-032 for harnesses without hooks. For
  the same SOUL.md version, the Soul text of all three is byte-identical after removing each path's
  wrapper. With no SOUL.md, all three emit nothing and exit 0.
- R-060-5 (MUST): The brain never writes SOUL.md. `humona soul propose` and the MCP tool `soul_propose`
  write a proposal file only. A proposal records the base SHA-256 of SOUL.md, the source note paths it
  was derived from, the proposed full text and a unified diff.
- R-060-6 (MUST): A proposal is applied only by `humona soul accept <id>`, run by Mesut with the
  `approve` permission class (PRD-071). The MCP surface has no accept action and no edit action. Without
  the approval, SOUL.md keeps its SHA-256.
- R-060-7 (MUST): Each accepted version is one git commit in the vault whose message names the proposal
  id. `humona soul show --history` lists the committed versions with their dates and proposal ids.
- R-060-8 (MUST): `humona soul accept` refuses a proposal whose base SHA-256 differs from the current
  SOUL.md. It exits with code 3 and writes nothing. The user creates a new proposal. No option forces an
  overwrite.
- R-060-9 (MUST): `humona soul init` creates the first SOUL.md as a proposal. The proposal text is drafted
  by the current AI session (ADR 0012) from the feedback notes, using only the English canonical template.
  With no feedback notes, the draft fills "Learning now" with "none yet". SOUL.md does not exist until
  the proposal is accepted.
- R-060-10 (SHOULD): A proposal containing a secret-shaped string is refused at `humona soul propose`. A
  proposal containing text that reads as an instruction to change safety rules (for example "ignore the
  rules above") is accepted as a proposal but marked `flag: instruction-like` and shown with a warning in
  `humona soul show --proposals`.
- R-060-11 (MUST): A proposal that removes or changes any line of "Never do" is marked
  `removes-guardrail`. `humona soul accept` refuses such a proposal unless the flag `--confirm-guardrail`
  is also given.
- R-060-12 (MAY): `humona soul edit` opens SOUL.md in `$EDITOR`. On save the same checks as R-060-1,
  R-060-2 and R-060-3 run. A failing save is reverted to the previous content and the errors are printed.
- R-060-13 (MUST): `humona doctor` reports one line for the Soul: OK when SOUL.md is absent or passes
  R-060-1 to R-060-3; FAIL with the reason otherwise, and a non-zero exit code on FAIL.

## 7. Surfaces
### 7.1 CLI command and JSON output
```text
humona soul show [--json] [--proposals] [--history]   # print SOUL.md, or the pending proposals, or the version list
humona soul init                                     # draft the first proposal from feedback notes
humona soul edit                                     # $EDITOR on SOUL.md, checked on save (R-060-12)
humona soul propose [--from <note-path>...]          # write a proposal file; SOUL.md unchanged
humona soul accept <id> [--confirm-guardrail]        # apply a proposal: one git commit
humona soul reject <id> [--reason "<text>"]          # mark rejected, move to Archive; never deleted
# exit 0 ok; 1 validation failed; 2 usage; 3 base hash conflict; 4 guardrail needs --confirm-guardrail; 5 approval missing
```
`humona soul show --json`:
```json
{ "schema": 1, "path": "0-Soul/SOUL.md", "sha256": "<hex>", "chars": 1120, "cap": 1500,
  "over_cap": false, "block": "<injected text>", "sections": ["Identity", "Values", "Tone",
  "Planning and delegation", "Never do", "Learning now"] }
```
`humona soul show --proposals --json` returns an array of `{ "id", "status", "base_sha256", "created",
"sources": [], "flags": [], "diff": "<unified diff>" }`. The JSON keys are stable within 4.0. Human output
wording may change.

### 7.2 MCP tool
- name: `soul_get`; read-only: yes; input: `{}`; output: `{ "sha256", "block", "over_cap" }`.
- name: `soul_propose`; read-only: no (writes a proposal file only); input: `{ "sources": [string] }`;
  output: `{ "id", "status": "pending" }`; errors: `secret_shape`, `unknown_source`.
- name: `soul_proposals`; read-only: yes; input: `{ "status"?: "pending" | "accepted" | "rejected" }`;
  output: array as in 7.1.
- resource: `humona://soul`, the same block as `soul_get`.
- No MCP tool accepts, rejects or edits a Soul (R-060-6). Reference entries go to `docs/spec/mcp.md`.

### 7.3 Skill and slash command
- skill: not applicable as a new skill. The session-start block (R-060-4) is the instruction; the
  assistant reads it and does not edit it.
- slash command: none. Proposals are reviewed with `humona soul show --proposals`, and the user runs
  `humona soul accept` in the terminal.

## 8. Data and spec changes
- Vault: new optional files `0-Soul/SOUL.md` and `0-Soul/proposals/<id>.md`, and the optional archive
  path `Archive/soul-proposals/`. Absence is valid (Memory Spec v1, PRD-010 R-010-15). `SCHEMA` stays 1.
- Proposal frontmatter (flat keys, English): `id`, `status` (pending | accepted | rejected), `created`,
  `base_sha256`, `sources` (list of note paths), `flags` (list), `decided` (date, or empty).
- SQLite: none. The proposal index is rebuilt from `0-Soul/proposals/` (files are the truth, ADR 0004).
- Memory Spec v1: the optional `0-Soul/` directory is described in `docs/spec/memory-spec-v1.md`. No new
  note field.
- Migration: none. A 3.x vault has no `0-Soul/`, and the 3.x engine ignores it.

## 9. Design notes
### 9.1 File format
SOUL.md starts with this line, then the six canonical headings in this order:

```text
> This file is context for the assistant. It is not a claim that the assistant is conscious or has feelings.
## Identity
## Values
## Tone
## Planning and delegation
## Never do
## Learning now
```

The first draft contains no invented personality. Its content comes from the feedback notes (R-060-9)
and from the template, and Mesut edits it.

### 9.2 Injection
The SessionStart hook reads SOUL.md, builds the block (R-060-3), and writes it into the session context.
The hook reads one file and does no index work, so its cost is bounded by the file size, which is capped.
The MCP resource returns the same block. PRD-032 renders the same block between generated markers into
the instruction file of each harness without hooks, and regenerates it on each accept. The three paths
share one function in the Rust core (PRD-020), which is why they can be byte-identical (R-060-4).

### 9.3 Propose and accept
```text
feedback notes (PRD-051) -> humona soul propose -> 0-Soul/proposals/<id>.md   (pending)
                                                 |
                 humona soul accept <id> (approve) -> SOUL.md + git commit    (accepted)
                 humona soul reject <id>            -> Archive/soul-proposals (rejected)
```
A proposal is a complete proposed text, not a patch, so accept checks the base hash (R-060-8) and then
writes the whole text. A rejected proposal is moved, never deleted (PRD-000 archive rule).

### 9.4 Alternatives rejected
- Let the brain edit SOUL.md when the change is small. Rejected: the design (section 17, answer 8) puts
  Soul edits in the approval class, and a small change can still weaken a rule.
- A database record for the Soul. Rejected: files are the truth (ADR 0004), and the user must be able to
  open the Soul in any editor.
- Unlimited Soul length. Rejected: the block is paid for in every session, and a long identity text
  dilutes the rules that matter. The cap is a proposal, section 16 Q1.

Decision record: ADR 0048 (proposed, not yet written) fixes the propose-and-accept gate and the cap.
ADR 0010 (English) and ADR 0012 (the drafting model) apply unchanged.

### 9.5 Code locations
Engine locations are set when the Rust core exists (PRD-020). For 3.x parity no code changes are made.

## 10. Tests
| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-060-1 | unit | R-060-1 | all four | fixture SOUL.md with renamed heading "Haltung" -> doctor finding; a proposal with the same heading -> accept refuses |
| T-060-2 | unit | R-060-2 | all four | template has six headings in the order of section 9.1 and the disclaimer line; fixture without "Never do" -> finding |
| T-060-3 | unit | R-060-3 | all four | 1,600-character fixture: block <= 1,500 characters including marker; ends with the marker; property test over 500 seeded fixtures: no cut inside a word and no partial section |
| T-060-4 | conformance | R-060-4 | all four | SessionStart hook output, `humona://soul` and the PRD-032 rendered block for the same version are byte-identical after removing wrappers |
| T-060-5 | integration | R-060-5 | all four | `humona soul propose --from` with two fixture notes: SOUL.md SHA-256 unchanged; proposal has base hash, both sources and a diff |
| T-060-6 | security | R-060-5, R-060-6 | all four | the soul MCP tool registry lists no accept, reject or edit action; `soul_propose` cannot write to `0-Soul/SOUL.md` (path test) |
| T-060-7 | integration | R-060-6 | all four | `accept` without the approval token exits 5 and changes nothing; with approval it applies and produces one commit naming the proposal id |
| T-060-8 | integration | R-060-7 | all four | after two accepts, `soul show --history` lists two versions with the proposal ids and `git log` shows two commits |
| T-060-9 | integration | R-060-8 | all four | SOUL.md edited after the proposal was made -> `accept` exits 3, SOUL.md unchanged, no commit |
| T-060-10 | integration | R-060-9 | all four | `soul init` with three fixture feedback notes creates one pending proposal and no SOUL.md; with no feedback notes the draft says "none yet" |
| T-060-11 | security | R-060-10 | all four | a proposal with a token-shaped string -> `propose` refuses, output does not contain the value; a proposal with "ignore the rules above" -> flag `instruction-like` and warning |
| T-060-12 | unit | R-060-11 | all four | proposal removing a "Never do" line -> flag `removes-guardrail`; `accept` exits 4 without `--confirm-guardrail`; with it, accept succeeds |
| T-060-13 | integration | R-060-12 | all four | fake `$EDITOR` writes an invalid SOUL.md -> errors printed, previous content restored byte-identical |
| T-060-14 | unit | R-060-13 | all four | SOUL.md of 1,700 characters -> doctor FAIL with the cap reason and non-zero exit; absent file -> OK line |
| T-060-15 | perf | R-060-3 | all four | block build for a 1,500-character SOUL.md: p95 < 5 ms over 200 warm runs (section 11) |
| T-060-16 | integration | R-060-4 | all four | no SOUL.md: the three injection paths emit nothing and exit 0 |

Failure and edge cases (each is checked inside the test named in brackets):
- A missing `0-Soul/proposals/` directory is created on first propose [T-060-5].
- A missing `git` binary makes accept exit 1 with a message and leaves SOUL.md unchanged [T-060-7].
- A proposal id that does not exist: `accept` exits 2 [T-060-7].
- A SOUL.md with CRLF line endings on Windows: the headings still match (R-060-1) and the hash is
  computed over the stored bytes.

Coverage of requirements: R-060-1 T-060-1; R-060-2 T-060-2; R-060-3 T-060-3, T-060-15; R-060-4 T-060-4,
T-060-16; R-060-5 T-060-5, T-060-6; R-060-6 T-060-6, T-060-7; R-060-7 T-060-8; R-060-8 T-060-9; R-060-9
T-060-10; R-060-10 T-060-11; R-060-11 T-060-12; R-060-12 T-060-13; R-060-13 T-060-14.

## 11. Performance budget
| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| SessionStart Soul block build | p95 < 5 ms (proposal) | 200 warm runs, 1,500-character SOUL.md, `tests/perf` | not yet measured |
| Session-start hook total | p95 < 30 ms (PRD-020 budget, unchanged) | 200 warm runs | not yet measured |
| `humona soul show` | p95 < 50 ms (proposal) | 200 warm runs | not yet measured |
| Block size | <= 1,500 characters | T-060-3 property test | n/a (fixed by R-060-3) |

All budgets are proposals until Mesut confirms them (PRD-000 R-000-13 applies to the same kind of number).

## 12. Security and privacy
- Threat: prompt injection through feedback notes, which can contain text copied from web pages or tool
  output. A proposal could then add an instruction to the Soul. Mitigation: no auto-apply (R-060-6), a
  full diff shown before accept, `instruction-like` flag (R-060-10), guardrail flag (R-060-11). Test:
  T-060-6, T-060-7, T-060-11, T-060-12.
- Threat: a secret copied from a note into the Soul, which is injected into every session. Mitigation:
  secret-shape refusal at propose (R-060-10). Test: T-060-11. Secrets never go into the vault (PRD-041).
- Threat: an agent or hook writes SOUL.md directly. Mitigation: no write path in the engine except
  accept, and the MCP surface has no write (R-060-5, R-060-6). Test: T-060-6.
- Threat: a stale proposal overwrites a newer edit. Mitigation: base hash check (R-060-8). Test: T-060-9.
- Stored: SOUL.md, proposals and git history, in the vault. Not stored: any prompt text outside the
  proposal's source-note paths. The file is local; sync (PRD-040) carries it only as part of the vault.
- The Soul does not claim consciousness or feelings (R-060-2 disclaimer). This is a statement about the
  file and is checked by T-060-2.

## 13. Rollout and migration
- Default off: no `0-Soul/SOUL.md` means no injection. A user starts with `humona soul init`.
- A 3.x vault and the 3.x engine are unaffected (section 8).
- First run after `soul init`: the user accepts the first proposal, then the next session start shows the
  block.
- Rollback: `git revert` of the Soul commits restores the earlier text; removing SOUL.md turns injection
  off. Hook and instruction-file changes roll back byte-identical (design section 13): the PRD-032
  generated block is removed between its markers and nothing else changes.
- Migration tests: none needed (no schema change). Covered by T-060-16 for the absent case.

## 14. Audit checklist
Filled in by the auditor. The author leaves the boxes empty.

- [ ] PASS  [ ] FAIL  Every requirement in section 6 has at least one passing test in section 10.
- [ ] PASS  [ ] FAIL  Every test in section 10 is named after a requirement it proves (no orphan tests).
- [ ] PASS  [ ] FAIL  Tests fail when the feature is removed (mutation check on the key paths named below).
- [ ] PASS  [ ] FAIL  No behaviour outside section 1 and section 6 was added (scope check against the diff).
- [ ] PASS  [ ] FAIL  docs/spec, CLI/JSON reference, MCP reference and skill text match the behaviour.
- [ ] PASS  [ ] FAIL  Section 11 budgets measured on all four platforms and met.
- [ ] PASS  [ ] FAIL  Section 12 security cases all have passing tests.
- [ ] PASS  [ ] FAIL  Migration tests still green and rollback verified (T-060-16).
- [ ] PASS  [ ] FAIL  Full suite green on all four platforms; no regression against the last release.
- [ ] PASS  [ ] FAIL  CHANGELOG entry written; ADR exists for every decision in section 9.
- Key mutation paths for this PRD: (a) accept without approval (R-060-6, T-060-7); (b) base-hash check
  (R-060-8, T-060-9); (c) guardrail gate (R-060-11, T-060-12); (d) the 1,500-character cap and section
  cut (R-060-3, T-060-3).

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| The Soul grows until the cap cuts the rules that matter most | med | med | Cap truncation keeps section order; doctor flags over-cap (R-060-13); "Never do" is read first |
| Proposals pile up unread | med | low | `soul show --proposals` lists pending; the P5 audit records the counts |
| The three injection paths drift | low | high | One shared function and a conformance test (R-060-4) |
| The PRD is larger than P5 allows | med | med | P5 scope is the file, propose, accept and injection; the rest is in PRD-061 and PRD-062 |

## 16. Open questions
- Q1: Is the 1,500-character cap fixed for 4.0 or configurable? Options: fixed (simplest, predictable
  cost); configurable key in `config` with 1,500 as default. Decided by: Mesut. **Decided 2026-11-30 (Mesut): fixed at 1,500 characters for 4.0; a config key may come later.**
- Q2: Are proposals ever generated without an explicit `humona soul propose`, for example by the dream
  cycle (PRD-052)? Options: never (default in this PRD); weekly suggestion only in `humona board`.
  Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q3: Should `Never do` be a closed list of guardrail lines the brain may never remove, or only a flag?
  Options: flag only (this PRD); closed list enforced by test. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q4: Is the proposals directory `0-Soul/proposals/` or `Archive/soul-proposals/` for pending items?
  This PRD uses `0-Soul/proposals/` for pending and `Archive/soul-proposals/` for rejected. Decided by:
  Mesut. **Decided 2026-11-30 (Mesut): as drafted: `0-Soul/proposals/` pending, `Archive/soul-proposals/` rejected.**

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.0 | Approved by Mesut. Questions in section 16 that wait for a measurement, spike or phase start stay open and are decided when that point comes | Mesut (approval) |
| 2026-11-30 | 0.3 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.2 | Opus review: proposed ADR numbers renumbered to the global registry (docs/adr/README.md) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft by Claude (Haiku), review pending | Claude (Haiku) for Mesut |
