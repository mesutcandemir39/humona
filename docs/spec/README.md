# Specifications

This folder will hold the public specifications of humona 4.0. A specification is versioned, has no
product logic of its own, and is what any tool can implement (design principle 1).

Status: stub
Owner: PRD-010 (Memory Spec v1), PRD-023 (MCP tool reference), PRD-021 (CLI and JSON reference),
PRD-031 (memory proxy API). This index is written by PRD-000.

## Files this folder will contain

| File | Content | Owner |
|---|---|---|
| `SPEC.md` (or `memory-spec-v1.md`) | Humona Memory Spec v1: vault layout, frontmatter, links, provenance, versioning | PRD-010 |
| `schema/` | JSON Schema 2020-12 for frontmatter and the vault schema file | PRD-010 |
| `mcp.md` | MCP tool reference: names, inputs, outputs, errors | PRD-023 |
| `cli.md` | CLI and JSON output reference, with exit codes (0 ok, 1 findings or failure, 2 usage) | PRD-021 |
| `proxy-api/openapi.yaml` | Memory proxy API as OpenAPI 3.1 | PRD-031 |
| `humonad-rpc.json` | humonad local API (JSON-RPC 2.0) as OpenRPC | PRD-022 |
| `adapter-manifest.md` | Harness adapter manifest format | PRD-030 |

Rules that apply to every file here:

* A spec change is made with the PRD that changes the behaviour, and the changelog says so.
* The CLI and JSON reference must match the behaviour of the implemented exit codes and JSON keys
  (PRD-000 section 14, docs match behaviour).
* The conformance suite in `tests/conformance` is the proof that an implementation matches the spec.
