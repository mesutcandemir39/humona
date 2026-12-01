# Release checklist

This is the release procedure for humona 4.0 and later. Every step is required and runs in the order
given. It is the checklist of PRD-000 section 9.10; docs-lint checks that the steps are present
(T-000-20, `docs/quality.md`).

Status: draft (content from PRD-000, approved 2026-11-27; the step order is checked by docs-lint, rule R-000-11).
Owner: PRD-000 (this checklist); PRD-091 owns the distribution channels (step 12).

## Steps

1. Every phase in the release is audited PASS, with its sign-off. The release audit is written as
   `docs/audit/release-<version>.md`.
2. Full suite green on the four platforms (macOS x64, macOS arm64, Windows x64, Linux x64). The public
   CI run link is recorded in the release audit.
3. SemVer decision per `VERSIONING.md`. MAJOR for anything that breaks a documented contract, such as a
   `--json` shape change or a vault schema that older engines cannot read.
4. `CHANGELOG.md` in Keep a Changelog format, with sections Added, Changed, Deprecated, Removed, Fixed
   and Security. A deprecation names the release that removes it; removal comes at least two minor
   releases later (`VERSIONING.md`).
5. `release.json`: `latest`, `min_supported` and `yanked` are updated.
6. SBOM in CycloneDX format is generated and attached.
7. SLSA provenance is generated and attached, and verified by the verifier before the release is
   announced.
8. OpenSSF Scorecard is run on the public repository; the score and the failing checks are recorded.
9. cargo-deny and cargo-audit are clean, or each exception is written down with a reason.
10. Binaries are unsigned for now (ADR 0009). The release notes say so, and SHA-256 checksums are
    published with each artifact.
11. Tag as in `VERSIONING.md` step 6 (`git tag -s`; whether tags stay signed is open, Q4).
12. Distribution channels per PRD-091: Homebrew, npm, pip, winget and the install script.
13. After release, watch the issue tracker. A bad release goes into `yanked` and a fix ships.

## Notes

* Steps 6 to 8 name tools that are not yet confirmed (Q9): the SBOM generator, the SLSA generator and
  the Scorecard threshold are to be confirmed before PRD-091.
* The release audit file is public-safe: no private vault detail, note title or machine path (Q16).
