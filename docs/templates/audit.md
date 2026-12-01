---
target: ""                     # PRD id ("021") or phase ("phase-0") or release ("4.0.0-alpha.1")
type: prd                      # prd | phase | release
auditor: ""                    # name of the independent reviewer subagent
auditor_model: ""              # model that ran the audit (strongest available, e.g. Opus 5.5)
date: YYYY-MM-DD
result: FAIL                   # PASS | FAIL (set only after every line in section 2 is decided)
commit: ""                     # full commit hash the audit was run against
---
<!--
HOW TO USE THIS TEMPLATE
- Save as docs/audit/<prd-id>-audit.md for a PRD (e.g. 021-audit.md), or docs/audit/phase-<n>.md
  for a phase or a release. Add a row to docs/audit/README.md for every file.
- The auditor is a fresh subagent with no build context: it receives the PRD, this template and
  the repository at the named commit, and nothing from the author's session. Mesut signs after.
- Each line is decided PASS or FAIL with evidence (a test id and its result, a command and its
  output, a file path and line). "Looks fine" is not evidence. An unchecked line counts as FAIL.
- A finding of severity blocker or major means FAIL. Result is PASS only with zero open blocker or
  major findings.
-->

# Audit: <target>

## 1. Scope
- Target: <PRD id and title, or phase name, or release version>
- Commit audited: <hash>
- PRDs in scope: <list with their status before this audit>
- Method: <commands run, the platforms the results come from>

## 2. Checklist

### 2.1 Every PRD (type prd, and each PRD inside a phase or release)
<!-- The auditor marks PASS or FAIL on each line and cites evidence after the dash. -->
- [ ] PASS  [ ] FAIL  Every acceptance criterion (requirement R-<id>-<n>) has a named test (T-<id>-<n>) that passes. Evidence:
- [ ] PASS  [ ] FAIL  Tests fail when the feature is removed: mutation check on key paths run, and every surviving mutant is listed in section 3. Evidence:
- [ ] PASS  [ ] FAIL  No scope outside the PRD: the diff touches only files and behaviour the PRD names. Evidence:
- [ ] PASS  [ ] FAIL  Docs and spec match behaviour: docs/spec, CLI/JSON and MCP references, skill text, CHANGELOG. Evidence:
- [ ] PASS  [ ] FAIL  Performance budget met on all four platforms, with the measured numbers recorded. Evidence:
- [ ] PASS  [ ] FAIL  Security checklist: secrets never leave the vault or appear in logs; path escape refused; permission modes enforced; tests in tests/security/ pass. Evidence:
- [ ] PASS  [ ] FAIL  Migration still green: tests/migration/ passes on a copy of the real vault, and rollback restores settings.json byte-identical where hooks changed. Evidence:
- [ ] PASS  [ ] FAIL  Full suite green with no regression against the previous release. Evidence:

### 2.2 Phase and release only
<!-- Add these to every phase audit (docs/audit/phase-<n>.md) and every release audit. -->
- [ ] PASS  [ ] FAIL  All PRDs in the phase are audited with result PASS (list the audit files).
- [ ] PASS  [ ] FAIL  Full suite green on macOS x64, macOS arm64, Windows x64 and Linux x64 (CI on the public repo; local run recorded for the private repo).
- [ ] PASS  [ ] FAIL  Eval precision (tests/eval/) is not below the last release. Last release value: ___  This release value: ___
- [ ] PASS  [ ] FAIL  Real-vault dry run done on a copy of the maintainer's vault: doctor clean, lint has no new findings, recall output reviewed. Evidence:
- [ ] PASS  [ ] FAIL  Known issues listed in section 5, each with severity and a decision (fix now, next release, or accepted).

### 2.3 Release only
- [ ] PASS  [ ] FAIL  SemVer bump is correct for the changes (VERSIONING.md rules).
- [ ] PASS  [ ] FAIL  SBOM (CycloneDX) and SLSA provenance attached; OpenSSF Scorecard run.
- [ ] PASS  [ ] FAIL  cargo-deny and cargo-audit clean, or each exception is written down with a reason.

## 3. Mutation check
<!-- One row per key path. Mutant = the feature removed or a condition inverted. -->
| Key path | Mutation applied | Tests that failed | Survived? (yes/no) | Note |
|---|---|---|---|---|
| e.g. path containment in vault writes | remove the check | T-NNN-n | no | |

## 4. Findings
<!--
Severity: blocker (cannot ship, FAIL), major (FAIL until fixed), minor (fix or record), nit.
Fix: the change that resolves it, with the commit when done.
Verified: the test id or command that proves the fix, and its result. Leave blank until verified.
-->
| Id | Severity | Finding | Fix | Verified |
|---|---|---|---|---|
| F-1 | blocker | ... | ... | ... |

## 5. Known issues
<!-- Issues accepted for this target, with the decision and who made it. -->
- ...

## 6. Sign-off
<!-- Sign-off happens in this order. Neither line is filled before the checklist is complete. -->
- Independent reviewer (fresh subagent, no build context): result ______  date ______  reviewer ______
- Mesut: result ______  date ______  note ______
<!-- A phase starts only after PASS from the reviewer and Mesut's sign-off. ROADMAP status changes only then. -->
