# Architecture

This document will describe the components of humona 4.0 and how they connect: the Rust core, the
`humonad` daemon, the CLI, the MCP server, the memory proxy, the optional control panel, and the
clients (hooks and harness adapters). It will include one diagram of the process and data flow.

The design the content is drawn from is design section 5 (architecture) and principles 4 and 5
(one brain process; offline first). The decisions behind the shape are ADR 0001 (Rust core), ADR 0003
(search and state), ADR 0004 (files as truth), ADR 0005 (MCP surface), ADR 0007 (core in the humona
repository) and ADR 0008 (app after the chat path).

Status: stub
Owner: PRD-020 (content); this stub is written by PRD-000.

## Headings this document will contain

1. Overview and principles
2. Components (humona-core, humonad, CLI, MCP server, memory proxy, control panel, clients)
3. Diagram of processes and data flow
4. Storage: vault files, state directory, indexes (tantivy and SQLite)
5. Concurrency and atomic writes (temp file, rename, mtime check, `.conflict` copy)
6. Hook path and its time budget
7. Platform notes (macOS x64 and arm64, Windows x64, Linux x64)
8. Links to the specifications in `docs/spec/`
