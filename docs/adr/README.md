# ADR registry

One number per decision, assigned centrally by the Opus review on 2026-11-27 because parallel PRD drafters
proposed overlapping numbers. New ADRs take the next free number from this table. Format: MADR 4
(`docs/templates/adr.md`).

| ADR | Title | Status | Source PRD |
|---|---|---|---|
| [0001](0001-rust-core.md) | Rust core for humona 4.0 | accepted | design |
| [0002](0002-tauri-2-control-panel.md) | Tauri 2 for the optional control panel | accepted | design |
| [0003](0003-tantivy-sqlite-search.md) | tantivy for BM25 and SQLite for state, vectors and provenance | accepted | design |
| [0004](0004-files-as-truth.md) | Markdown files are the source of truth | accepted | design |
| [0005](0005-mcp-universal-surface.md) | MCP as the universal surface next to the CLI and skills | accepted | design |
| [0006](0006-apache-2-0-license.md) | Apache-2.0 for humona 4.0; 3.x stays MIT | accepted | design |
| [0007](0007-core-in-humona-repository.md) | The Rust core lives in `core/` inside the humona repository | accepted | design |
| [0008](0008-app-after-chat-path.md) | The desktop app is built after the chat path is complete | accepted | design |
| [0009](0009-unsigned-builds.md) | Unsigned builds for now, with checksums and provenance | accepted | design |
| [0010](0010-english-soul-files.md) | Soul and agent files are always written in English | accepted | design |
| [0011](0011-default-sync-local-backup.md) | The default sync is an automatic local backup | accepted | design |
| [0012](0012-internal-model-is-users-ai-session.md) | The internal model is the user's current AI session by default | accepted | design |
| 0013 | Test and quality tooling (versions pinned at P1 start) | reserved | 000 |
| 0014 | CI matrix and release supply chain | reserved (drafted in PRD-091) | 000, 091 |
| [0015](0015-embedding-runtime-feature-flag.md) | Embedding runtime and model behind a feature flag | proposed | 020 |
| [0016](0016-atomic-writes-mtime-check.md) | Atomic writes with mtime/size check and conflict copy, no OS lock | accepted | 020 |
| [0017](0017-per-os-directories-3x-locations.md) | Per-OS state and vault directories kept at 3.x locations | accepted | 020 |
| [0018](0018-cli-contract-parity-exit-codes-json.md) | CLI contract: 3.x parity, exit codes, JSON compatibility | accepted | 021 |
| [0019](0019-engine-selection-coexistence.md) | Engine selection and coexistence (HUMONA_ENGINE, delegation set) | accepted | 021 |
| [0020](0020-humonad-lifecycle-os-supervision.md) | humonad lifecycle and OS supervision | accepted | 022 |
| [0021](0021-local-api-socket-json-rpc.md) | Local API transport: socket/named pipe, JSON-RPC 2.0 | proposed | 022 |
| [0022](0022-single-writer-advisory-lock.md) | Single writer via OS advisory lock on the state directory | accepted | 022 |
| [0023](0023-mcp-default-toolset-byte-budget.md) | MCP default toolset and byte budget | proposed | 023 |
| [0024](0024-mcp-permission-modes-per-client.md) | MCP permission modes per client (P2 minimal) | accepted | 023 |
| [0025](0025-skills-thin-wrappers-over-cli-mcp.md) | Skills and slash commands are thin wrappers over CLI/MCP | accepted | 024 |
| [0026](0026-chat-approvals-as-pending-proposals.md) | Chat approvals as pending proposals with explicit accept/reject | accepted | 024 |
| [0027](0027-skills-installed-only-when-commands-exist.md) | Skills installed only when the engine provides their commands | accepted | 024 |
| [0028](0028-migration-copy-verify-commit.md) | Migration is copy, verify, commit, with rollback; vault never rewritten | proposed | 090 |
| [0029](0029-python-engine-kept-as-humona-3.md) | Python engine kept as humona-3 until the user removes it | accepted | 090 |
| [0030](0030-harness-adapter-model.md) | Harness adapter model: capability detection, tagged reversible connect | proposed | 030 |
| [0031](0031-memory-proxy-loopback-token-system-injection.md) | Memory proxy is loopback-only with token auth and system-level injection | proposed | 031 |
| [0032](0032-upstream-keys-in-os-keychain.md) | Upstream API keys live in the OS keychain only | accepted | 031 |
| [0033](0033-managed-block-contract-instruction-files.md) | Managed block contract for instruction-file rendering | proposed | 032 |
| [0034](0034-permission-model.md) | Permission model: principals, modes, operation classes, secret rule | accepted | 071 |
| [0035](0035-audit-log-sqlite.md) | Audit log in SQLite outside the vault, append-only, hash-chained | accepted | 071 |
| [0036](0036-policy-file-toml-approved-copy.md) | Policy file format (TOML) and approved-copy enforcement | accepted | 071 |
| [0037](0037-one-sync-provider-trait.md) | One sync provider trait; git is a provider | accepted | 040 |
| [0038](0038-snapshot-format-retention-pre-restore.md) | Snapshot format, retention and pre-restore snapshot | accepted | 040 |
| [0039](0039-markdown-three-way-merge-conflict-copies.md) | Markdown three-way merge and conflict copies | accepted | 040 |
| [0040](0040-age-recipients-keychain-recovery-identity.md) | age X25519 recipients, keychain identity, recovery identity | proposed | 041 |
| [0041](0041-opt-in-vault-lock.md) | Opt-in vault lock (encryption at rest) | accepted | 041 |
| [0042](0042-remote-machines-ssh-only.md) | Remote machines over SSH only, no listening port | proposed | 042 |
| [0043](0043-utility-machine-local-sqlite.md) | Utility is machine-local SQLite state, not a note key | proposed | 050 |
| [0044](0044-correction-approval-language-independent.md) | Correction candidates never saved without approval; language-independent detection | proposed | 051 |
| [0045](0045-dream-branch-eval-gate.md) | Dream on a vault branch with eval gate; model work in session or deferred | proposed | 052 |
| [0046](0046-distilled-skills-chat-approval.md) | Distilled skills installed only by explicit chat approval | proposed | 053 |
| [0047](0047-learned-state-sqlite-not-rebuildable-from-files.md) | Learned state (utility, associations, candidates) lives in SQLite and is not rebuildable from files | accepted | 053, 054 |
| [0048](0048-soul-propose-and-accept-gate.md) | Soul propose-and-accept gate and injection cap | accepted | 060 |
| [0049](0049-agent-file-source-marker-and-adapter-contract.md) | Agent file source marker, overwrite rule, adapter contract | accepted | 061 |
| [0050](0050-worktree-per-run-and-atomic-merge.md) | Worktree-per-run model and atomic merge | accepted | 062 |
| [0051](0051-versioning-vault-git-plus-local-journal.md) | Versioning on vault git plus always-on local journal | accepted | 070 |
| [0052](0052-one-commit-or-journal-entry-per-operation.md) | One commit or journal entry per logical operation with provenance | accepted | 070 |
| [0053](0053-forks-as-branches-per-note-three-way-merge.md) | Forks as git branches; per-note three-way merge | accepted | 070 |
| [0054](0054-control-panel-frontend-stack.md) | Control panel frontend stack and bundling | proposed | 080 |
| [0055](0055-message-catalog-format-and-locales.md) | Message catalog format and locales | accepted | 080 |
| [0056](0056-distribution-channels-and-order.md) | Distribution channels and their order | proposed | 091 |
| [0057](0057-update-and-rollback-model.md) | Update and rollback model | proposed | 091 |
| [0058](0058-project-guess-gate.md) | Project-guess gate: name hit, or absolute floor plus 2x margin | proposed | 001 |
| [0059](0059-recall-log-without-prompt-text.md) | Recall log: machine-local, bounded, no prompt text or hash | proposed | 002 |
| [0060](0060-mv-limited-to-home.md) | `humona mv` moves only under HOME and edits only vault notes | proposed | 003 |
| [0061](0061-similar-note-gate-without-bm25.md) | Similar-note gate: title overlap, equal title or warm cosine, never BM25 | proposed | 004 |
