# Security

This document will hold the threat model of humona 4.0, the rules for secrets, and the design of
encryption at rest and in transit for the sync and backup hub. It is the threat model, not the process for
reporting a vulnerability; that process is in `SECURITY.md` at the repository root.

The threats already named by PRD-000 are: a secret written into a document that reaches the public
repository; the public export shipping the private vault or real prompts; a symlink that lets the lint
read a file outside the repository; and audit files that expose private vault details (PRD-000 section 12).

Status: stub
Owner: PRD-011 (hooks and the 3.x secret scan) and PRD-041 (encryption); this stub is written by PRD-000.

## Headings this document will contain

1. Scope and assets (the vault, the state directory, keys, the public repository)
2. Threat model (actors, entry points, trust boundaries)
3. Secrets: what is never stored, redaction of the sensory trace, scanning of synced notes
4. Path confinement: every model-chosen path goes through `inside()` in 3.x; the Rust equivalent in 4.0
5. Permission modes per agent and scope (PRD-071)
6. Encryption at rest and in transit: age, key in the OS keychain, recovery key (PRD-041)
7. Supply chain: dependencies, SBOM, provenance, Scorecard (see `docs/release.md`)
8. Known limits and open questions
