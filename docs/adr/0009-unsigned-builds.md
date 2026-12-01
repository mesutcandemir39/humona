---
status: accepted
date: 2026-11-27
deciders: [Mesut]
---

# 0009: Unsigned builds for now, with checksums and provenance

## Context and Problem Statement

macOS and Windows can warn users about unsigned binaries. Code signing and notarisation cost money
every year (Apple's developer programme is 99 USD per year, design section 16; a Windows certificate
has its own cost). The project has no budget for signing now (design section 17, answer 12). The
release process (PRD-091, `docs/release.md`) still needs a way for users to verify what they install.

## Decision Drivers

* No budget for signing certificates in 4.0 development (design section 17, answer 12).
* Users must be able to verify the artifact they downloaded (checksums and provenance).
* Distribution through Homebrew, npm, pip, winget and an install script (design section 18).
* The decision is revisited before P7 (design section 17, answer 12).

## Considered Options

* Option 1: Unsigned binaries, with SHA-256 checksums, SBOM and SLSA provenance published per release.
* Option 2: Sign and notarise every release now (Apple Developer ID, Windows code signing).
* Option 3: Sign only from P7, when the first public release is prepared.

## Decision Outcome

Chosen option: "Option 1: unsigned, with checksums and provenance", because it costs nothing, gives
users a way to verify the artifacts, and keeps the release process unchanged when signing is added
later. Option 2 is not affordable now. Option 3 is the same decision with the signing step deferred,
and it is the planned revisit before P7.

### Consequences

* Good: no certificate cost; release steps in `docs/release.md` (steps 10 and 6 and 7) define checksums
  and provenance.
* Good: when signing is added, the checksum and provenance steps stay and only the signing step is new.
* Bad: macOS and Windows show warnings for direct downloads of unsigned binaries. The release notes
  must say so (`docs/release.md`, step 10).
* Bad: some users will not install unsigned software; this limits reach until signing exists.

### Confirmation

* Checked by: the release checklist step 10 (release notes state that binaries are unsigned, and
  SHA-256 checksums are published) and the PRD-091 audit line that verifies both in the release
  artifacts. The revisit before P7 is recorded in the phase 7 audit.

## Pros and Cons of the Options

### Option 1: Unsigned with checksums and provenance

* Good, because no cost and verifiable artifacts.
* Bad, because OS warnings reduce reach.

### Option 2: Sign now

* Good, because users see no warnings from the OS.
* Bad, because it costs money every year with no revenue yet.

### Option 3: Sign at P7

* Good, because the cost is paid only when a public release is near.
* Bad, because until then the artifacts are unsigned, the same as Option 1.

## More Information

* Related: PRD-091, PRD-000 section 9.10; design sections 16 and 17 (answer 12).
* Revisit: before P7 (design section 17, answer 12).
