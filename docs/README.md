# humona documentation index

This folder holds the documentation of humona 4.0: the product specifications (PRDs), the decisions
(ADRs), the public specifications, the architecture and engineering notes, the audits, and the templates
that every one of them is written from. The roadmap that orders the work is `../ROADMAP.md`.

## How the documents relate

* A PRD (product requirements document) describes one feature or part of 4.0: the problem, goals,
  requirements, tests, audit checklist and open questions. Each PRD has an id (three digits) and a
  status.
* An ADR (architecture decision record) records one decision: the context, the options, the chosen
  option and its consequences. A PRD links the ADRs for the decisions it depends on. An ADR is written
  when a PRD needs a decision that has not been made yet.
* A spec is a versioned public contract (the Memory Spec, the MCP tool reference, the CLI and JSON
  reference, the proxy API). A PRD changes a spec; the spec never describes a feature that no PRD owns.
* An audit is the independent check of a PRD or a phase. It is written by a reviewer who has no build
  context, to `audit/<id>-audit.md` or `audit/phase-<n>.md`, and it is listed in `audit/README.md`.
  A PRD becomes `audited` only when its audit file says PASS.

## Lifecycle

The lifecycle of every PRD, ADR, phase and audit is defined in PRD-000, the quality system:
`prd/000-quality-system.md`, sections 9.2 (status lifecycles), 9.3 (numbering), 9.5 (Definition of
Done) and 9.6 (audit gates). `quality.md` is the summary.

* PRD: `draft` -> `approved` (Mesut only) -> `in-progress` -> `done` -> `audited`.
* ADR: `proposed` -> `accepted` or `rejected`; later `superseded by ADR-NNNN` or `deprecated`.
* Phase: `planned` -> `docs` -> `in-progress` -> `audit` -> `done`. A phase starts only after the
  previous phase's audit is PASS and Mesut has signed off.

## Index

### Process

* [`../ROADMAP.md`](../ROADMAP.md): the 4.0 phases, their PRDs and status, and the 3.x roadmap.
* [`quality.md`](quality.md): summary of the gates, the Definition of Done, the rules and their enforcers,
  and the proposed targets.
* [`testing.md`](testing.md): test layout, test IDs, the four-platform matrix and tools by stage.
* [`release.md`](release.md): the release checklist, in order.
* [`contributing-dev.md`](contributing-dev.md): how to develop and run the suite locally (stub).
* [`audit/README.md`](audit/README.md): index of every audit file and its result.

### Product (PRDs)

* [`prd/000-quality-system.md`](prd/000-quality-system.md): PRD-000, the quality system. Approved
  2026-11-27. It defines the document set, lifecycles, numbering, test layout, audit gates and release.
* [`prd/001-project-guess-gate.md`](prd/001-project-guess-gate.md): PRD-001, project guess gate (3.1, approved).
* [`prd/002-recall-relevance-and-log.md`](prd/002-recall-relevance-and-log.md): PRD-002, recall relevance and recall log (3.1, approved).
* [`prd/003-humona-mv-and-dead-paths.md`](prd/003-humona-mv-and-dead-paths.md): PRD-003, `humona mv` and dead paths (3.1, approved).
* [`prd/004-similar-note-warning.md`](prd/004-similar-note-warning.md): PRD-004, similar-note warning (3.1, approved).
* [`prd/005-multi-project-episodes.md`](prd/005-multi-project-episodes.md): PRD-005, multi-project episodes (3.1, approved).
* [`prd/010-memory-spec-v1.md`](prd/010-memory-spec-v1.md): PRD-010, Memory Spec v1 (P0, approved).
* [`prd/011-golden-tests.md`](prd/011-golden-tests.md): PRD-011, golden tests of 3.x behaviour (P0, approved).
* [`prd/055-eval.md`](prd/055-eval.md): PRD-055, eval of recall and project guess (P0, approved).
* [`prd/020-rust-core.md`](prd/020-rust-core.md): PRD-020, Rust core (P1, approved).
* [`prd/021-cli-parity.md`](prd/021-cli-parity.md): PRD-021, CLI parity (P1, approved).
* [`prd/022-humonad.md`](prd/022-humonad.md): PRD-022, humonad (P2, approved).
* [`prd/023-mcp-server.md`](prd/023-mcp-server.md): PRD-023, MCP server (P2, approved).
* [`prd/024-claude-code-skills.md`](prd/024-claude-code-skills.md): PRD-024, Claude Code skills and slash commands (P2, approved).
* [`prd/030-harness-adapters.md`](prd/030-harness-adapters.md): PRD-030, Harness adapters and connect (P3, approved).
* [`prd/031-memory-proxy.md`](prd/031-memory-proxy.md): PRD-031, Memory proxy (P3, approved).
* [`prd/032-instruction-file-rendering.md`](prd/032-instruction-file-rendering.md): PRD-032, Instruction-file rendering (P3, approved).
* [`prd/040-sync-backup-hub.md`](prd/040-sync-backup-hub.md): PRD-040, Sync and backup hub (P4, approved).
* [`prd/041-encryption.md`](prd/041-encryption.md): PRD-041, Encryption (P4, approved).
* [`prd/042-remote-machines.md`](prd/042-remote-machines.md): PRD-042, Remote machines (P4, approved).
* [`prd/050-utility-learning.md`](prd/050-utility-learning.md): PRD-050, Utility learning (P5, approved).
* [`prd/051-correction-capture.md`](prd/051-correction-capture.md): PRD-051, Correction capture (P5, approved).
* [`prd/052-dream-cycle.md`](prd/052-dream-cycle.md): PRD-052, Dream cycle (P5, approved).
* [`prd/053-skill-distillation.md`](prd/053-skill-distillation.md): PRD-053, Skill distillation (P5, approved).
* [`prd/054-hebbian-links-and-decay.md`](prd/054-hebbian-links-and-decay.md): PRD-054, Hebbian links and usage-based decay (P5, approved).
* [`prd/060-soul.md`](prd/060-soul.md): PRD-060, Soul (P5, approved).
* [`prd/061-agent-souls.md`](prd/061-agent-souls.md): PRD-061, Agent souls and sync (P5, approved).
* [`prd/062-agent-runtime.md`](prd/062-agent-runtime.md): PRD-062, Agent runtime and worktrees (P5, approved).
* [`prd/070-versioning.md`](prd/070-versioning.md): PRD-070, Versioning: history, diff, restore, blame, fork, merge, rewind (P5, approved).
* [`prd/071-permissions-and-audit.md`](prd/071-permissions-and-audit.md): PRD-071, Permissions and audit log (P3, approved).
* [`prd/080-control-panel-app.md`](prd/080-control-panel-app.md): PRD-080, Control panel app (P6, approved).
* [`prd/090-migrate-3x-to-4.md`](prd/090-migrate-3x-to-4.md): PRD-090, Migrate 3.x to 4.0 (P2, approved).
* [`prd/091-installers-and-packages.md`](prd/091-installers-and-packages.md): PRD-091, Installers and packages (P7, approved).
* All 33 PRDs were approved by Mesut (PRD-000 on 2026-11-27, the others on 2026-12-01). Their phase
  and status are tracked in `../ROADMAP.md`.

### Decisions (ADRs)

[`adr/README.md`](adr/README.md) is the ADR registry: number, title, status and the PRD
that needs each decision. ADR 0013 (test and quality tooling) and 0014 (public CI matrix and release supply
chain) are reserved numbers (PRD-000 Q14) and are not written yet; 0013 pins tool versions at P1 start.

* [`adr/0001-rust-core.md`](adr/0001-rust-core.md): Rust core for humona 4.0 (accepted).
* [`adr/0002-tauri-2-control-panel.md`](adr/0002-tauri-2-control-panel.md): Tauri 2 for the optional control panel (accepted).
* [`adr/0003-tantivy-sqlite-search.md`](adr/0003-tantivy-sqlite-search.md): tantivy for BM25 and SQLite for state, vectors and provenance (accepted).
* [`adr/0004-files-as-truth.md`](adr/0004-files-as-truth.md): Markdown files are the source of truth (accepted).
* [`adr/0005-mcp-universal-surface.md`](adr/0005-mcp-universal-surface.md): MCP as the universal surface next to the CLI and skills (accepted).
* [`adr/0006-apache-2-0-license.md`](adr/0006-apache-2-0-license.md): Apache-2.0 for humona 4.0; 3.x stays MIT (accepted).
* [`adr/0007-core-in-humona-repository.md`](adr/0007-core-in-humona-repository.md): The Rust core lives in `core/` inside the humona repository (accepted).
* [`adr/0008-app-after-chat-path.md`](adr/0008-app-after-chat-path.md): The desktop app is built after the chat path is complete (accepted).
* [`adr/0009-unsigned-builds.md`](adr/0009-unsigned-builds.md): Unsigned builds for now, with checksums and provenance (accepted).
* [`adr/0010-english-soul-files.md`](adr/0010-english-soul-files.md): Soul and agent files are always written in English (accepted).
* [`adr/0011-default-sync-local-backup.md`](adr/0011-default-sync-local-backup.md): The default sync is an automatic local backup (accepted).
* [`adr/0012-internal-model-is-users-ai-session.md`](adr/0012-internal-model-is-users-ai-session.md): The internal model is the user's current AI session by default (accepted).
* [`adr/0015-embedding-runtime-feature-flag.md`](adr/0015-embedding-runtime-feature-flag.md): Embedding runtime and model behind a feature flag (proposed).
* [`adr/0016-atomic-writes-mtime-check.md`](adr/0016-atomic-writes-mtime-check.md): Atomic writes with mtime/size check and conflict copy, no OS lock (accepted).
* [`adr/0017-per-os-directories-3x-locations.md`](adr/0017-per-os-directories-3x-locations.md): Per-OS state and vault directories kept at 3.x locations (accepted).
* [`adr/0018-cli-contract-parity-exit-codes-json.md`](adr/0018-cli-contract-parity-exit-codes-json.md): CLI contract: 3.x parity, exit codes, JSON compatibility (accepted).
* [`adr/0019-engine-selection-coexistence.md`](adr/0019-engine-selection-coexistence.md): Engine selection and coexistence (HUMONA_ENGINE, delegation set) (accepted).
* [`adr/0020-humonad-lifecycle-os-supervision.md`](adr/0020-humonad-lifecycle-os-supervision.md): humonad lifecycle and OS supervision (accepted).
* [`adr/0021-local-api-socket-json-rpc.md`](adr/0021-local-api-socket-json-rpc.md): Local API transport: socket/named pipe, JSON-RPC 2.0 (proposed).
* [`adr/0022-single-writer-advisory-lock.md`](adr/0022-single-writer-advisory-lock.md): Single writer via OS advisory lock on the state directory (accepted).
* [`adr/0023-mcp-default-toolset-byte-budget.md`](adr/0023-mcp-default-toolset-byte-budget.md): MCP default toolset and byte budget (proposed).
* [`adr/0024-mcp-permission-modes-per-client.md`](adr/0024-mcp-permission-modes-per-client.md): MCP permission modes per client (P2 minimal) (accepted).
* [`adr/0025-skills-thin-wrappers-over-cli-mcp.md`](adr/0025-skills-thin-wrappers-over-cli-mcp.md): Skills and slash commands are thin wrappers over CLI/MCP (accepted).
* [`adr/0026-chat-approvals-as-pending-proposals.md`](adr/0026-chat-approvals-as-pending-proposals.md): Chat approvals as pending proposals with explicit accept/reject (accepted).
* [`adr/0027-skills-installed-only-when-commands-exist.md`](adr/0027-skills-installed-only-when-commands-exist.md): Skills installed only when the engine provides their commands (accepted).
* [`adr/0028-migration-copy-verify-commit.md`](adr/0028-migration-copy-verify-commit.md): Migration is copy, verify, commit, with rollback; vault never rewritten (proposed).
* [`adr/0029-python-engine-kept-as-humona-3.md`](adr/0029-python-engine-kept-as-humona-3.md): Python engine kept as humona-3 until the user removes it (accepted).
* [`adr/0030-harness-adapter-model.md`](adr/0030-harness-adapter-model.md): Harness adapter model: capability detection, tagged reversible connect (proposed).
* [`adr/0031-memory-proxy-loopback-token-system-injection.md`](adr/0031-memory-proxy-loopback-token-system-injection.md): Memory proxy is loopback-only with token auth and system-level injection (proposed).
* [`adr/0032-upstream-keys-in-os-keychain.md`](adr/0032-upstream-keys-in-os-keychain.md): Upstream API keys live in the OS keychain only (accepted).
* [`adr/0033-managed-block-contract-instruction-files.md`](adr/0033-managed-block-contract-instruction-files.md): Managed block contract for instruction-file rendering (proposed).
* [`adr/0034-permission-model.md`](adr/0034-permission-model.md): Permission model: principals, modes, operation classes, secret rule (accepted).
* [`adr/0035-audit-log-sqlite.md`](adr/0035-audit-log-sqlite.md): Audit log in SQLite outside the vault, append-only, hash-chained (accepted).
* [`adr/0036-policy-file-toml-approved-copy.md`](adr/0036-policy-file-toml-approved-copy.md): Policy file format (TOML) and approved-copy enforcement (accepted).
* [`adr/0037-one-sync-provider-trait.md`](adr/0037-one-sync-provider-trait.md): One sync provider trait; git is a provider (accepted).
* [`adr/0038-snapshot-format-retention-pre-restore.md`](adr/0038-snapshot-format-retention-pre-restore.md): Snapshot format, retention and pre-restore snapshot (accepted).
* [`adr/0039-markdown-three-way-merge-conflict-copies.md`](adr/0039-markdown-three-way-merge-conflict-copies.md): Markdown three-way merge and conflict copies (accepted).
* [`adr/0040-age-recipients-keychain-recovery-identity.md`](adr/0040-age-recipients-keychain-recovery-identity.md): age X25519 recipients, keychain identity, recovery identity (proposed).
* [`adr/0041-opt-in-vault-lock.md`](adr/0041-opt-in-vault-lock.md): Opt-in vault lock (encryption at rest) (accepted).
* [`adr/0042-remote-machines-ssh-only.md`](adr/0042-remote-machines-ssh-only.md): Remote machines over SSH only, no listening port (proposed).
* [`adr/0043-utility-machine-local-sqlite.md`](adr/0043-utility-machine-local-sqlite.md): Utility is machine-local SQLite state, not a note key (proposed).
* [`adr/0044-correction-approval-language-independent.md`](adr/0044-correction-approval-language-independent.md): Correction candidates never saved without approval; language-independent detection (proposed).
* [`adr/0045-dream-branch-eval-gate.md`](adr/0045-dream-branch-eval-gate.md): Dream on a vault branch with eval gate; model work in session or deferred (proposed).
* [`adr/0046-distilled-skills-chat-approval.md`](adr/0046-distilled-skills-chat-approval.md): Distilled skills installed only by explicit chat approval (proposed).
* [`adr/0047-learned-state-sqlite-not-rebuildable-from-files.md`](adr/0047-learned-state-sqlite-not-rebuildable-from-files.md): Learned state (utility, associations, candidates) lives in SQLite and is not rebuildable from files (accepted).
* [`adr/0048-soul-propose-and-accept-gate.md`](adr/0048-soul-propose-and-accept-gate.md): Soul propose-and-accept gate and injection cap (accepted).
* [`adr/0049-agent-file-source-marker-and-adapter-contract.md`](adr/0049-agent-file-source-marker-and-adapter-contract.md): Agent file source marker, overwrite rule, adapter contract (accepted).
* [`adr/0050-worktree-per-run-and-atomic-merge.md`](adr/0050-worktree-per-run-and-atomic-merge.md): Worktree-per-run model and atomic merge (accepted).
* [`adr/0051-versioning-vault-git-plus-local-journal.md`](adr/0051-versioning-vault-git-plus-local-journal.md): Versioning on vault git plus always-on local journal (accepted).
* [`adr/0052-one-commit-or-journal-entry-per-operation.md`](adr/0052-one-commit-or-journal-entry-per-operation.md): One commit or journal entry per logical operation with provenance (accepted).
* [`adr/0053-forks-as-branches-per-note-three-way-merge.md`](adr/0053-forks-as-branches-per-note-three-way-merge.md): Forks as git branches; per-note three-way merge (accepted).
* [`adr/0054-control-panel-frontend-stack.md`](adr/0054-control-panel-frontend-stack.md): Control panel frontend stack and bundling (proposed).
* [`adr/0055-message-catalog-format-and-locales.md`](adr/0055-message-catalog-format-and-locales.md): Message catalog format and locales (accepted).
* [`adr/0056-distribution-channels-and-order.md`](adr/0056-distribution-channels-and-order.md): Distribution channels and their order (proposed).
* [`adr/0057-update-and-rollback-model.md`](adr/0057-update-and-rollback-model.md): Update and rollback model (proposed).
* [`adr/0058-project-guess-gate.md`](adr/0058-project-guess-gate.md): Project-guess gate: name hit, or absolute floor plus 2x margin (proposed).
* [`adr/0059-recall-log-without-prompt-text.md`](adr/0059-recall-log-without-prompt-text.md): Recall log: machine-local, bounded, no prompt text or hash (proposed).
* [`adr/0060-mv-limited-to-home.md`](adr/0060-mv-limited-to-home.md): `humona mv` moves only under HOME and edits only vault notes (proposed).
* [`adr/0061-similar-note-gate-without-bm25.md`](adr/0061-similar-note-gate-without-bm25.md): Similar-note gate: title overlap, equal title or warm cosine, never BM25 (proposed).

### Specifications

* [`spec/README.md`](spec/README.md): what the specification folder will contain and who owns each file
  (stub). The Memory Spec v1 (PRD-010), the MCP tool reference (PRD-023), the CLI and JSON reference
  (PRD-021) and the proxy API (PRD-031) are not written yet.

### Architecture and engineering

* [`architecture.md`](architecture.md): components and data flow (stub, owner PRD-020).
* [`security.md`](security.md): threat model, secrets and encryption (stub, owners PRD-011 and PRD-041).
* [`engine-map.md`](engine-map.md): the 3.x engine map, generated from the engine's section markers by
  `tools/engine_map.py`. It is an existing 3.x document; it describes `engine/humona.py`.
* [`testing.md`](testing.md), [`release.md`](release.md), [`quality.md`](quality.md),
  [`contributing-dev.md`](contributing-dev.md): listed under Process above.

### Audits

* [`audit/README.md`](audit/README.md): the audit index. No audit has been written yet; the first will be
  `audit/000-audit.md` after Mesut reviews PRD-000.

### Templates

* [`templates/prd.md`](templates/prd.md): PRD template (17 sections, including Tests and Audit checklist).
* [`templates/adr.md`](templates/adr.md): ADR template, MADR 4.0 structure.
* [`templates/audit.md`](templates/audit.md): audit template with the three checklist groups.

### Existing 3.x material

These files predate the 4.0 plan and are not governed by PRD-000 unless a PRD changes them. They are
listed so that every file under `docs/` is linked from here.

* [`forum/awesome-lists.md`](forum/awesome-lists.md): notes on awesome-list submissions.
* [`forum/show-hn.md`](forum/show-hn.md), [`forum/reddit-claudeai.md`](forum/reddit-claudeai.md),
  [`forum/reddit-localllama.md`](forum/reddit-localllama.md), [`forum/reddit-sideproject.md`](forum/reddit-sideproject.md),
  [`forum/x-thread.md`](forum/x-thread.md): launch-post drafts.
* [`forum/hero.png`](forum/hero.png), [`forum/comparison.png`](forum/comparison.png),
  [`forum/memory-layers.png`](forum/memory-layers.png), [`forum/session-flow.png`](forum/session-flow.png),
  [`forum/token-cost.png`](forum/token-cost.png): images for the launch posts.
* [`install.gif`](install.gif), [`session-start.gif`](session-start.gif), [`usage.gif`](usage.gif):
  demonstration recordings used in the README.
* [`logo.svg`](logo.svg), [`logo-512.png`](logo-512.png): project logo.

## Adding a document

1. Write it from its template (`templates/`).
2. Add it to this index under its group.
3. If it is a PRD or ADR, follow the numbering rules of PRD-000 section 9.3.
4. Run docs-lint once it exists (`python3 tools/docs_lint.py`); rule R-000-1 requires every file under
   `docs/` to be linked from this page.
