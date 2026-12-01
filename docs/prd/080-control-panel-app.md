---
id: "080"
title: "Control panel app"
status: approved
version: "4.0"
phase: "P6"
owner: "Mesut"
created: 2026-11-27
updated: 2026-12-01
depends_on: ["000", "021", "022", "023", "040", "041", "052", "053", "060", "061", "070", "071"]
adrs: ["0002", "0008", "0054", "0055"]
---

# PRD-080: Control panel app

## 1. Summary
PRD-080 adds an optional desktop control panel for humona 4.0: a Tauri 2 app that sits in the tray or
menu bar and shows brain health, learning approvals, the Soul and agent files, note history and diffs,
search, the sync and backup state, and a command palette. The panel talks to `humonad` only, through the
same API the CLI uses, and every panel action must map to a CLI command with `--json` output. It is not a
notes editor and not a second brain. It ships in phase P6, after the chat path (P2) and the learning brain
(P5) are audited, and it meets WCAG 2.2 AA. The measurable result: the parity gate passes for every panel
action, and the phase 6 audit finds zero panel-only capabilities.

## 2. Problem
The 4.0 design asks for a GUI for approvals, diffs, the Soul editor and sync status (design section 5 and
section 12), and it requires that the GUI never hold a feature the CLI or MCP lacks (design principle 3,
ADR 0008). Today nothing in the repository defines what the GUI may do, so the first GUI would be free to
add logic of its own. The 3.x engine has no GUI surface and no machine-readable form for most of the
panel's data:

- `humona doctor` takes only `--fix` (`engine/humona.py:3863`). The panel's health screen needs `--json`
  output, which 3.x does not have. The gap is owned by PRD-021.
- `humona lint` and `humona stats` already have `--json` (`engine/humona.py:3818` and the `--json` loop at
  `engine/humona.py:3958`). `humona search`, `facts` and `timeline` do too.
- Proposals (Soul edits, skill drafts, dream merges) do not exist yet in 3.x. ADR 0002 and design section 6
  require that they are shown as diffs and approved in chat or in the panel. Their CLI shape is owned by
  PRD-052, PRD-053 and PRD-060.
- History, diff and blame are not in 3.x. They are owned by PRD-070.

No evidence of user demand for a GUI exists yet, because 3.x has no GUI. The need is stated in the design
(section 5, section 12) and in ADR 0002, Option 3 (no app) is the fallback if P6 fails its audit. The
measurement that will produce evidence is the P6 prototype: idle memory, installed size and the time a
user needs to approve one proposal (Q7 in section 16).

## 3. Goals
- G1: Every panel action is listed in a parity manifest that names its CLI command, its `--json` form and
  its humonad method. A gate fails the build when an action has no entry or the CLI does not expose it.
- G2: The panel has no capability that the CLI or MCP lacks, checked in both directions.
- G3: A user can review and decide every proposal (approve, reject) from the panel, with the full diff in
  view and no automatic approval.
- G4: Every screen meets WCAG 2.2 AA, checked by automated and manual tests on the four platforms.
- G5: All user-facing strings come from a catalog with English and Turkish complete.
- G6: The panel is unsigned for 4.0 (ADR 0009), and the first launch explains what the user will see on
  each OS.

## 4. Non-goals
- A notes editor, a wiki page editor, or any editing of notes in place. Notes are edited in any editor
  (design principle 2). The Soul and agent editor (section 6, R-080-7) edits only the Soul and agent files.
- A graph view, backlink canvas, or any visual knowledge map. Out of scope for 4.0.
- A plugin or extension system for the panel. Owned by no PRD for 4.0; a plugin model would need its own
  PRD and an ADR.
- Auto-update of the panel. Deferred to PRD-091 (R-091-12, R-091-15).
- Code signing and notarisation. Deferred by ADR 0009; revisit before 4.0 GA (PRD-091).
- Remote or team access, shared vault UI and team roles. Owned by 4.x (design section 17, answer 13).
- The sync providers themselves and their credentials. Owned by PRD-040 and PRD-041; the panel only shows
  their state (R-080-11).
- Mobile apps. Not in the design.
- Any feature that exists only in the panel. Such a feature is rejected at review, not added (ADR 0008).

## 5. Users and real scenarios
Users: Mesut (maintainer and first user); a Claude Code or Codex user who prefers a window to a chat
approval; a user who reads a Turkish-language interface and writes in Turkish; a user who relies on a
screen reader or the keyboard alone; a support engineer who asks the user to paste the health screen.

- S1: Given the brain has two pending Soul proposals and one merge proposal, when the user opens the
  approvals screen, then each proposal is listed with a diff; when the user accepts one, the panel sends
  the proposal id and the diff hash, and the same change applied from `humona proposals accept` gives the
  same result.
- S2: Given humonad is not running, when the user opens the panel, then the panel shows "brain offline"
  with a start action, reads no vault file, and offers no fallback write path.
- S3: Given a note changed three times in a week, when the user opens its history and asks for the diff of
  the last two revisions, then the panel shows the same diff as `humona diff NOTE --json`.
- S4: Given a user who navigates only with the keyboard and a screen reader, when they open the command
  palette and run "sync now", then every control is reachable, announced and confirmed, and the action
  maps to `humona sync` in the parity manifest.
- S5: Given a Turkish-language OS locale, when the panel starts, then all strings come from the Turkish
  catalog, while the Soul text and the vault stay in English (ADR 0010).

## 6. Requirements
- R-080-1 (MUST): The panel reads and writes only through the humonad API. It opens no vault file, runs no
  shell command, and makes no network request except to the local humonad endpoint. Its Tauri capability
  set has no filesystem, shell, or HTTP permission.
- R-080-2 (MUST): Every panel action has an entry in the parity manifest with a CLI command, its `--json`
  form and its humonad method. The build fails if an action has no entry, or if the CLI reference
  (`docs/spec/cli.md`, generated by PRD-021) does not list the command.
- R-080-3 (MUST): The panel calls no humonad method that no CLI command calls. A panel-only method fails
  the gate.
- R-080-4 (MUST): The health screen shows the output of `humona doctor --json` and `humona lint --json`
  without changing its meaning. Each check keeps its name and status.
- R-080-5 (MUST): The approvals screen lists Soul, skill and merge proposals, and shows each as a diff.
  Accept and reject send the proposal id and the diff hash. The API refuses a stale hash and the panel
  shows the refusal.
- R-080-6 (MUST): The panel never approves a proposal automatically, and accept is not the focused default
  in any dialog. A bulk approve requires a confirmation that states the count.
- R-080-7 (MUST): The Soul and agent editor writes only `0-Soul/SOUL.md` and `0-Soul/agents/<name>.md`,
  through the API. Names are validated before any call, and a name with path parts is refused in the UI
  and by the API.
- R-080-8 (MUST): The panel has no note editor, no graph view and no plugin system. The manifest has no
  route for any of them, and the bundle has no graph library.
- R-080-9 (MUST): The history screen shows note history, diff and blame from the API with the same content
  as `humona history`, `humona diff` and `humona blame` in JSON. Restore runs only through the API restore
  command, after a confirmation.
- R-080-10 (MUST): Search returns the same results in the same order as `humona search --json` for the same
  query and vault.
- R-080-11 (MUST): The sync and backup center shows the configured providers, the last snapshot and the
  result of the last restore test. It never shows key material, tokens or provider passwords. The default
  local backup is named as local (ADR 0011).
- R-080-12 (MUST): The command palette reaches every panel action. Every action is reachable by keyboard
  without a pointer.
- R-080-13 (MUST): Every screen passes an automated WCAG 2.2 AA check (axe-core or an equivalent rule set)
  with no serious or critical violation, in light and dark themes.
- R-080-14 (MUST): Every function works with the keyboard alone. Focus is visible and never obscured, no
  control traps focus, and no action requires dragging without a single-pointer or keyboard alternative
  (WCAG 2.5.7).
- R-080-15 (MUST): Text contrast is at least 4.5:1, and non-text UI contrast is at least 3:1, in both
  themes. Content reflows at 320 CSS pixels wide without horizontal scrolling. Animation respects the OS
  reduced-motion setting. Text stays usable at 200 per cent OS text scale.
- R-080-16 (MUST): Every control has an accessible name and role. A diff announces its number of added and
  removed lines. Colour is never the only carrier of meaning.
- R-080-17 (MUST): Every user-facing string comes from the message catalog. English and Turkish are
  complete. The build fails when a key exists in English and is missing in Turkish. No sentence is built by
  concatenating fragments.
- R-080-18 (SHOULD): Search and sort use locale-aware casing, so the Turkish dotted and dotless i are
  handled correctly.
- R-080-19 (MUST): The About screen states that the build is unsigned. On first launch the panel shows a
  one-time guide for the current OS, and the guide links to the matching how-to in `docs/user/` (PRD-091).
- R-080-20 (MUST): The panel has no in-app update check and no telemetry. The About screen shows the panel
  version and the humonad version.
- R-080-21 (MUST): Destructive actions (restore, forget, delete, disconnect a provider) show a confirmation
  that names the item. The API call is sent only after the confirmation.
- R-080-22 (SHOULD): The budgets in section 11 are met on the four platforms.
- R-080-23 (MUST): When humonad is not reachable, the panel shows an offline state with a start action. It
  does not read vault files and does not write through a second path.
- R-080-24 (MUST): The tray or menu bar icon shows three states (ok, attention, offline). Each state has a
  distinct shape and a text label; colour is not the only signal.
- R-080-25 (MUST): Note content and proposal content are shown as text. The panel never inserts it as HTML,
  and the webview runs under a strict content security policy with no remote script.

## 7. Surfaces
### 7.1 CLI command and JSON output
The panel adds no CLI command. Its actions map to commands owned by other PRDs. The parity manifest
(`app/ui/actions.json`, R-080-2) is the source of this table. Names are proposals; the owning PRD confirms
or renames them. A rename breaks the parity gate on purpose, so the panel and the CLI change together.

| Panel action | CLI command (`--json`) | humonad method | Owner PRD |
|---|---|---|---|
| Health: doctor | `humona doctor --json` (new flag, 3.x has `--fix` only) | `health.doctor` | 021 |
| Health: lint | `humona lint --json` (exists in 3.x) | `health.lint` | 021 |
| Brain stats | `humona stats --json` (exists in 3.x) | `brain.stats` | 021 |
| Proposals: list | `humona proposals list --json` (proposed) | `proposals.list` | 052, 053, 060 |
| Proposals: show diff | `humona proposals show ID --json` (proposed) | `proposals.show` | 052, 053, 060 |
| Proposals: accept or reject | `humona proposals accept|reject ID --diff-hash H --json` (proposed) | `proposals.decide` | 052, 053, 060 |
| Soul: read or write | `humona soul show --json`, `humona soul set --from FILE --json` (proposed) | `soul.get`, `soul.set` | 060 |
| Agents: list, read, write | `humona agent list|show|set --json` (proposed) | `agents.*` | 061 |
| Search | `humona search QUERY --json` (exists in 3.x) | `search.query` | 021 |
| Note history | `humona history NOTE --json` (proposed) | `history.list` | 070 |
| Note diff | `humona diff NOTE [--from R --to R] --json` (proposed) | `history.diff` | 070 |
| Note blame | `humona blame NOTE --json` (proposed) | `history.blame` | 070 |
| Restore a revision | `humona restore NOTE --to R --json` (proposed) | `history.restore` | 070 |
| Sync: status | `humona sync status --json` (proposed) | `sync.status` | 040 |
| Backup: run and show last | `humona backup --json` (3.x has `--into`, `--restore`; `--json` is new) | `backup.run`, `backup.status` | 040 |
| Daemon: status and start | `humona daemon status|start --json` (proposed) | `daemon.status`, `daemon.start` | 022 |
| Permissions and audit view | `humona audit list --json` (proposed) | `audit.list` | 071 |

The command palette has no API of its own. It lists the actions in the manifest.

### 7.2 MCP tool
Not applicable. The panel adds no MCP tool. Every method it calls is already exposed by the CLI and, where
PRD-023 says so, by MCP. The MCP reference (`docs/spec/mcp.md`) is not changed by this PRD.

### 7.3 Skill and slash command
Not applicable. The panel is not a skill. The skills in PRD-024 (for example `humona-brain`, `soul`,
`history`) already reach the same CLI commands from chat, so the approval in chat and the approval in the
panel use the same method.

## 8. Data and spec changes
- Vault schema: none. `SCHEMA` stays as PRD-010 defines it. The panel reads and writes through the API
  only.
- Memory Spec v1: none. The panel relies on the spec's Soul and agent layout (PRD-010 and PRD-060).
- Index or SQLite: none owned here. Proposal storage, history and audit tables belong to PRD-052, PRD-053,
  PRD-070 and PRD-071.
- Panel settings: a small per-user settings file under the OS application-config directory, holding only
  the theme, the locale and the tray behaviour. It never holds vault content, tokens or key material. The
  file is written by the panel, not by the engine, and is deleted by uninstall (PRD-091).
- Repository: new directory `app/` (Tauri backend under `app/src-tauri/`, web frontend under `app/ui/`),
  the parity manifest `app/ui/actions.json`, and the message catalogs `app/ui/locales/en.json` and
  `app/ui/locales/tr.json`.

## 9. Design notes
### 9.1 Shape
```text
 tray / menu bar icon ----+
                          v
 webview (app/ui, strict CSP, no remote script)
        |  typed IPC commands (allowlist from actions.json)
        v
 Tauri backend (app/src-tauri, no fs/shell/http plugins)
        |  humonad API (local socket or named pipe; PRD-022)
        v
 humonad  ---- same methods the CLI calls (PRD-021) ----  humona CLI
```

The Tauri backend is a thin client. It holds no business logic. Each IPC command it exposes maps to one
humonad method, and the allowlist in `actions.json` is the only list of commands the webview may call.

### 9.2 Parity gate
`actions.json` is the single source of truth for what the panel can do. The gate (T-080-2, T-080-3,
T-080-4) reads it and checks three things: each action names a CLI command that the CLI reference lists
with `--json`; each humonad method used by the panel is used by a CLI command (no panel-only method); and
the IPC allowlist equals the set of actions. A planted action without a CLI mapping must fail the gate
(T-080-26), which is the mutation check the audit repeats by hand.

### 9.3 Screens
- Health: doctor and lint results, with a link to the lint item. Read-only except "run fix" for checks that
  have a CLI `--fix` form.
- Approvals: list of pending proposals grouped by kind (Soul, skill, merge). Each opens a diff view with
  line counts. Accept and reject are separate buttons; accept is never focused by default.
- Soul and agents: a plain text area for `SOUL.md` and each agent file, a diff preview before save, and a
  character counter against the Soul cap (about 1,500 characters, design section 9). No note editing.
- History: note picker, revision list, diff between two revisions, blame view. Restore asks for
  confirmation.
- Search: query field, result list with title, project and score as humonad returns them. Opening a result
  shows its text in a read-only view, and the user can open the file in an external editor.
- Sync and backup: providers and their state, the last snapshot time, the last restore test, the local
  backup statement (ADR 0011). Adding a provider is delegated to the PRD-040 flow.
- Command palette: a searchable list of manifest actions, with the keyboard shortcut for each.
- Offline: one screen, one start action.

### 9.4 Tray and menu bar
Three states: ok (no pending approvals, no lint error), attention (pending approvals or lint errors), and
offline (humonad unreachable). The icon has a distinct shape per state, and the menu's first line states
the state in text (R-080-24).

### 9.5 Localisation (proposal)
- English and Turkish first, with English as the source language. Other languages are added later by the
  same catalog rules. Decision: Q3 in section 16.
- Strings are keyed by id. Plurals and parameters use ICU MessageFormat (proposal, ADR 0055).
- Dates and numbers use the platform's Intl formatting. No fixed date format is hard-coded.
- The UI language never changes persisted content. The Soul, agent files and the vault stay English
  (ADR 0010). A note in Turkish stays in Turkish.
- Layout must hold at 30 per cent text expansion (pseudo-locale test).

### 9.6 Accessibility approach
The target is WCAG 2.2 AA. Automated checks run on every screen in both themes. The manual checklist covers
keyboard flow, focus order, reflow, reduced motion and screen-reader names on each OS. Real screen readers
are VoiceOver on macOS, NVDA on Windows and Orca on Linux; the choice is recorded as Q7.

### 9.7 Alternatives rejected
- Electron (ADR 0002, Option 2): a second runtime and a bundled browser engine duplicate the core.
- A notes editor in the panel: duplicates editors the user already has, and it breaks the files-as-truth
  rule of editing (ADR 0004).
- A web app served by humonad: exposes a network surface that ADR 0005 keeps local, and it hides the
  tray integration the design asks for.
- Panel-only logic for approvals: rejected by ADR 0008 and by R-080-3.

### 9.8 Decisions this PRD needs
- ADR 0002 (accepted): Tauri 2.
- ADR 0008 (accepted): the app after the chat path.
- ADR 0054 (proposed, to be written): frontend stack and bundling. Options: a small framework or plain
  TypeScript with a minimal component layer. Recommended: decide with a prototype at P6 start, measured on
  the section 11 budgets. No CDN at runtime.
- ADR 0055 (proposed, to be written): message catalog format, locale selection and pseudo-locale testing.

### 9.9 Code locations
No code exists yet; the paths are planned. The 3.x `doctor` has no JSON output (`engine/humona.py:3863`),
which PRD-021 must add before the health screen can be built. No 3.x code changes are made by this PRD.

## 10. Tests
Every requirement in section 6 has at least one test. Unless a row says otherwise, each test runs on all four
platforms. The UI tests run the built frontend against a mock humonad transport; the platform-specific
smoke test launches the native app. Fixtures are synthetic. The test for the note content and the Soul
editor uses a fixture vault, never a real one.

Automation limit (Q4): the WebDriver bridge that Tauri offers for end-to-end tests covers Windows and
Linux. macOS needs another route, so the macOS UI tests use the frontend build with the mock transport,
plus a native launch smoke test. This is a proposal until verified on a clean Tauri 2 project at P6 start.

| Test id | Type | Proves | Platforms | What it checks |
|---|---|---|---|---|
| T-080-1 | security | R-080-1, R-080-20 | all four | Static check of the Tauri capability files and the web bundle: no fs, shell or HTTP plugin; the only network target is the humonad endpoint; the CSP forbids remote script; no update-check URL |
| T-080-2 | unit | R-080-2 | all four | Manifest gate on a fixture: an action without a CLI entry or `--json` flag fails; the same action with both passes |
| T-080-3 | conformance | R-080-2 | all four | Every action in `actions.json` names a CLI command that the generated CLI reference (PRD-021) lists with `--json` |
| T-080-4 | conformance | R-080-3 | all four | Every humonad method the panel calls is called by at least one CLI command; a fixture panel-only method fails |
| T-080-5 | integration | R-080-4 | all four | On a fixture vault, the health screen data equals `humona doctor --json` and `humona lint --json`, check by check |
| T-080-6 | integration | R-080-5 | all four | Fixture proposals of three kinds render as diffs; accept sends the diff hash; a stale hash is refused by the API and shown as a refusal |
| T-080-7 | integration | R-080-6 | all four | Accept is not the focused default; bulk approve opens a confirmation with the count; no call is sent before confirmation |
| T-080-8 | security | R-080-7 | all four | The Soul and agent editor writes only the two allowed paths; a name such as `../x` or an absolute path is refused in the UI and by the API |
| T-080-9 | unit | R-080-8 | all four | The manifest has no note-editor, graph or plugin route; the bundle has no graph library import |
| T-080-10 | integration | R-080-9 | all four | History, diff and blame views equal `humona history`, `humona diff` and `humona blame` JSON on a fixture note |
| T-080-11 | conformance | R-080-10 | all four | On a 500-note fixture, 50 queries return the same ids in the same order from the panel and from `humona search --json` |
| T-080-12 | security | R-080-11 | all four | The sync center shows providers and the last snapshot; a fixture key string is absent from the DOM, the IPC log and the panel log |
| T-080-13 | integration | R-080-12 | all four | Every manifest action appears in the palette, and a keyboard-only run reaches each one |
| T-080-14 | integration | R-080-13 | all four | axe-core (or equivalent) over every screen in light and dark: no serious or critical violation |
| T-080-15 | integration | R-080-14 | all four | Scripted keyboard-only walk through every screen: focus visible, no trap, no drag-only control |
| T-080-16 | unit | R-080-15 | all four | Contrast check on the design tokens in both themes; reflow at 320 CSS px without horizontal scroll; reduced-motion query disables animation |
| T-080-17 | integration | R-080-16 | all four | Accessibility tree snapshot: tray items and controls have names and roles; a diff announces its added and removed counts |
| T-080-18 | unit | R-080-17 | all four | Every key in `en.json` exists in `tr.json`; a fixture missing key fails; no sentence built by concatenation (lint); pseudo-locale with 30 per cent expansion does not truncate |
| T-080-19 | unit | R-080-18 | all four | Turkish casing vectors: search and sort treat dotted and dotless i correctly |
| T-080-20 | integration | R-080-19, R-080-20 | all four | First-launch guide appears once per OS; About shows "unsigned", the panel version and the humonad version; the guide links to a how-to that exists |
| T-080-21 | perf | R-080-22 | all four | Budgets in section 11, measured as specified there |
| T-080-22 | integration | R-080-23 | all four | With humonad stopped: offline screen and start action shown; the panel process opens no vault path (file-access log check) |
| T-080-23 | unit | R-080-24 | all four | Tray state mapping: each state has a distinct icon shape and a text label |
| T-080-24 | integration | R-080-9, R-080-21 | all four | Restore, forget, and disconnect show a confirmation naming the item; the mock transport records no call before confirmation |
| T-080-25 | security | R-080-25 | all four | A fixture note and a fixture proposal containing script tags and event handlers are shown as text; no `innerHTML` of user content; CSP blocks an injected inline script |
| T-080-26 | conformance | R-080-2 | all four | Mutation check: a fixture action without a CLI mapping is added; the gate fails. The test then removes it and the gate passes |

Failure and edge cases:
- humonad returns a schema version the panel does not know: the panel shows "update required" and does not
  guess the fields. Covered by T-080-5 (fixture with an unknown version added) once the test is written.
- A proposal whose diff is empty: shown as "no change" and cannot be accepted.
- A note with a path containing spaces, non-ASCII characters and a Turkish letter: opens in history and in
  search.

Coverage of requirements: R-080-1 T-080-1; R-080-2 T-080-2, T-080-3, T-080-26; R-080-3 T-080-4; R-080-4
T-080-5; R-080-5 T-080-6; R-080-6 T-080-7; R-080-7 T-080-8; R-080-8 T-080-9; R-080-9 T-080-10, T-080-24;
R-080-10 T-080-11; R-080-11 T-080-12; R-080-12 T-080-13; R-080-13 T-080-14; R-080-14 T-080-15; R-080-15
T-080-16; R-080-16 T-080-17; R-080-17 T-080-18; R-080-18 T-080-19; R-080-19 T-080-20; R-080-20 T-080-1,
T-080-20; R-080-21 T-080-24; R-080-22 T-080-21; R-080-23 T-080-22; R-080-24 T-080-23; R-080-25 T-080-25.

## 11. Performance budget
Proposals, not measured. Measured at the P6 prototype (ADR 0002) and confirmed before the phase audit.

| Metric | Budget | Method | Current value and date |
|---|---|---|---|
| Tray or menu bar icon visible after login | < 1.5 s cold, < 0.5 s warm | 10 runs per platform, median and p95 | not yet measured |
| Main window first paint | < 500 ms warm | 20 runs, p95 | not yet measured |
| Search result list, 5,000-note fixture | < 150 ms p95 from keypress to rendered list | 200 queries, p95, humonad local | not yet measured |
| Accept one proposal, round trip to updated list | < 200 ms p95 | 100 actions, p95, humonad local | not yet measured |
| Idle memory (panel process, window hidden) | < 120 MB resident | 5-minute idle, median | not yet measured |
| Idle CPU | < 1 per cent average over 5 minutes | sampled every second | not yet measured |
| Installed size, per platform, excluding the OS web view | < 25 MB | size of the installed bundle | not yet measured |

Benchmarks live in `tests/perf/` (PRD-000 section 9.4) and the budgets are checked on all four platforms.

## 12. Security and privacy
- Threat: a note or proposal contains script or markup that runs in the webview. Mitigation: content is shown
  as text, the CSP forbids inline and remote script, and the webview has no access beyond the IPC allowlist.
  Test: T-080-25.
- Threat: the webview reaches the filesystem, a shell or the network through a Tauri plugin. Mitigation: no
  fs, shell or HTTP plugin; the capability files are checked. Test: T-080-1.
- Threat: a second process connects to the humonad endpoint and impersonates the panel. Mitigation: the
  endpoint permission rules belong to PRD-022 and PRD-071 (same-user only; socket 0600 or the named pipe ACL
  for the current user). The panel checks the server identity it expects and shows an error if it differs.
  Test: owned by PRD-022 (T-022-n); the panel's check is in T-080-22.
- Threat: a prompt injected into a proposal or a note asks for an approval. Mitigation: approval needs the user
  to click, the diff is shown, and the decision is tied to the diff hash. Test: T-080-6, T-080-7.
- Threat: a key, token or provider secret appears in the sync center or in logs. Mitigation: the panel never
  receives key material; the API returns status only; logs are scrubbed by humonad. Test: T-080-12.
- Threat: private notes (`private/`, never synced, design section 4) appear in screenshots, logs or the
  search index of the panel. Mitigation: the panel shows titles only for `private/` by default (Q2). Test: a
  fixture private note has no body in the panel DOM.
- Threat: the panel's own settings hold secrets. Mitigation: the settings file holds theme, locale and tray
  behaviour only. Test: T-080-12 scans the settings file for fixture key strings.
- Threat: a tampered build. Mitigation: checksums and provenance (PRD-091, ADR 0014). Unsigned in 4.0 (ADR
  0009); the About screen says so.
- Threat: a compromised UI dependency. Mitigation: a lockfile, `cargo-deny` and `cargo-audit` on the Rust side,
  and a dependency audit on the web side, all in CI on the public repository (PRD-000 section 9.7).
- No telemetry. The panel sends nothing except to humonad.

## 13. Rollout and migration
- The panel is a separate artifact. The CLI install (PRD-091) does not install it. The first 4.0 release
  ships it as an opt-in download.
- Default off: the tray icon does not start at login until the user turns it on. Q8 asks whether this stays.
- Existing vaults: no migration. The panel reads what humonad reads.
- Rollback: uninstall the panel. The vault is untouched and the CLI keeps working (PRD-091, R-091-19).
- If P6 fails its audit, ADR 0008 Option 3 applies: the panel is dropped from 4.0 and recorded in the phase audit.

## 14. Audit checklist
Filled in by the auditor, not the author. The author leaves the boxes empty.

- [ ] PASS  [ ] FAIL  Every requirement R-080-1 to R-080-25 has a passing test in section 10.
- [ ] PASS  [ ] FAIL  Every test in section 10 names a requirement it proves (no orphan tests).
- [ ] PASS  [ ] FAIL  The parity gate fails when an action has no CLI mapping (T-080-26), and when a panel-only method exists (T-080-4).
- [ ] PASS  [ ] FAIL  No note editor, graph view or plugin route exists in the manifest or the bundle (T-080-9).
- [ ] PASS  [ ] FAIL  The parity table in section 7.1 matches `app/ui/actions.json` and the CLI reference generated by PRD-021.
- [ ] PASS  [ ] FAIL  Accessibility: automated checks pass on all screens and both themes; the manual keyboard and screen-reader checklist is recorded per OS.
- [ ] PASS  [ ] FAIL  Section 11 budgets measured on all four platforms and met, or each miss recorded with a decision.
- [ ] PASS  [ ] FAIL  Section 12 security cases (T-080-1, T-080-8, T-080-12, T-080-25) all pass.
- [ ] PASS  [ ] FAIL  No scope outside section 1 and section 6 (no CLI command added, no vault change).
- [ ] PASS  [ ] FAIL  ADR 0054 and ADR 0055 exist and are accepted before the panel code is merged.
- [ ] PASS  [ ] FAIL  Full suite green on all four platforms; no regression against the last release.
- [ ] PASS  [ ] FAIL  CHANGELOG entry written; ADR exists for every decision in section 9.
- Key mutation paths for this PRD: the parity gate (R-080-2, R-080-3, T-080-26); the approval diff-hash
  coupling (R-080-5, T-080-6); the no-auto-approval rule (R-080-6, T-080-7); the Tauri capability set
  (R-080-1, T-080-1).

## 15. Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| The panel grows features the CLI lacks, because the GUI is the faster place to build them | med | high | the parity gate in both directions; a feature starts in the CLI and MCP (ADR 0008) |
| The owning PRDs rename the commands in section 7.1 | high | med | the table is a proposal; renames are made in `actions.json` and the CLI reference together |
| macOS UI end-to-end tests are not supported by the WebDriver bridge | high | med | mock-transport UI tests on macOS plus a native launch smoke test (section 10); recorded as Q4 |
| Web view differences per OS (WebKit, WebView2, WebKitGTK) break layout or accessibility | med | med | UI tests on all four platforms; the native smoke test on each OS at P6 |
| Accessibility regresses when new screens arrive | med | med | the automated check runs on every screen in CI; a new screen cannot merge without it |
| The panel is larger than P6 allows | med | med | ADR 0008 Option 3 is the fallback; scope cut before the audit, not during it |
| Unsigned builds deter users, so the panel reaches few people | high | low | the first-launch guide and the About statement; signing revisited before GA (PRD-091) |

## 16. Open questions
- Q1: Frontend stack (ADR 0054). Options: a small framework, or plain TypeScript with a minimal component
  layer. Decided by: Mesut, at P6 start, on a prototype measured against section 11.
- Q2: Private notes in the panel. Options: titles only by default; full text only after an explicit toggle per
  session; no display at all. Decided by: Mesut. **Decided 2026-11-30 (Mesut): titles only by default; full text only after an explicit toggle per session.**
- Q3: Languages at 4.0. Proposed: English and Turkish. Options: add a third language before GA. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q4: End-to-end UI tests on macOS. The Tauri WebDriver bridge is reported to cover Windows and Linux only.
  This must be verified on a clean Tauri 2 project before the test plan is fixed. Decided by: Mesut, at P6
  start, on the verification result.
- Q5: Soul editor. Options: a plain text area in the panel (proposed; the Soul is capped near 1,500
  characters) or open the file in the user's editor. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q6: Merge proposals that touch many notes. Options: show the first N changes with a "show all" control, or
  require the diff in full. Decided by: Mesut, with PRD-052. **Decided 2026-11-30 (Mesut): show the first 20 changes with a "show all" control; the accept button names the total count.**
- Q7: Real screen readers. Options: test with VoiceOver, NVDA and Orca before GA (proposed), or rely on
  automated checks plus a checklist. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q8: Tray at login. Default off (proposed) or on. Decided by: Mesut. **Decided 2026-11-30 (Mesut): the proposed option (accepted in bulk with the other recommendations).**
- Q9: Minimum OS and web view versions per platform (for example WebView2 on older Windows). Decided by: Mesut,
  at P6 start.
- Q10: First-launch wording for unsigned builds. The steps on macOS 15 and later and on Windows SmartScreen must
  be checked on clean machines before the text is final. Decided by: Mesut, verified at P6.

## 17. Changelog of this PRD
| Date | Version of this PRD | Change | By |
|---|---|---|---|
| 2026-12-01 | 1.0 | Approved by Mesut. Questions in section 16 that wait for a measurement, spike or phase start stay open and are decided when that point comes | Mesut (approval) |
| 2026-11-30 | 0.3 | Open questions decided by Mesut in review (section 16) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.2 | Opus review: proposed ADR numbers renumbered to the global registry (docs/adr/README.md) | Claude Opus 5.5 (review) |
| 2026-11-27 | 0.1 | First draft by Claude (Haiku), review pending | Claude (draft), Mesut (review pending) |
