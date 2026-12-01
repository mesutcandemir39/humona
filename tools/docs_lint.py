#!/usr/bin/env python3
"""docs-lint: mechanical checks of the humona 4.0 docs (PRD-000).

    python3 tools/docs_lint.py [--json]

Exit 0: no findings. 1: findings. 2: usage error. Standard library only, no network.
Rule ids are the requirement ids of PRD-000, so each finding points at the requirement it breaks.
The lint reads only files inside the repository root and never follows a symlink.
"""
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PRD_STATUS = {"draft", "approved", "in-progress", "done", "audited", "withdrawn"}   # withdrawn: PRD-000 Q12
ADR_STATUS = re.compile(r"^(proposed|accepted|rejected|deprecated|withdrawn|superseded by ADR-\d{4})$")
LATE_STATUS = {"in-progress", "done", "audited"}   # test ids must exist in the sources (R-000-4)
PHASE_STARTED = {"in-progress", "audit", "done"}   # R-000-7
DOC_SET = ["docs/README.md", "ROADMAP.md", "docs/prd", "docs/adr", "docs/spec", "docs/architecture.md",
           "docs/testing.md", "docs/security.md", "docs/release.md", "docs/contributing-dev.md",
           "docs/quality.md", "docs/audit", "docs/audit/README.md", "docs/templates/prd.md",
           "docs/templates/adr.md", "docs/templates/audit.md", "CHANGELOG.md", "SECURITY.md"]
TEST_DIRS = ["unit", "integration", "golden", "conformance", "eval", "perf", "security", "migration"]
TEST_ALLOW = {"tests/test_humona.py"}              # the 3.x suite, until PRD-011 moves it (section 9.4)
TEST_SOURCE_EXT = {".py", ".rs"}
# Release steps of PRD-000 section 9.10, one keyword each, in order (R-000-11).
RELEASE_STEPS = ["audited PASS", "four platforms", "SemVer", "Keep a Changelog", "release.json", "CycloneDX",
                 "SLSA", "Scorecard", "cargo-deny", "unsigned", "tag", "PRD-091", "yanked"]
SECRETS = [re.compile(p) for p in (
    r"AKIA[0-9A-Z]{16}",
    r"\bgh[pousr]_[A-Za-z0-9]{36,}",
    r"\bgithub_pat_[A-Za-z0-9_]{22,}",
    r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}",
    r"\bxox[abprs]-[A-Za-z0-9-]{10,}",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    r"\bAIza[0-9A-Za-z_-]{35}",
    r"(?i)\b(?:api[_-]?key|secret|token|password)\s*[:=]\s*[\"'][A-Za-z0-9_\-/+=]{16,}[\"']",
)]
UNFILLED = re.compile(r"_{3,}")


class Lint:
    def __init__(self, root):
        self.root = Path(root)
        self.findings = []

    def add(self, rule, path, line, message):
        rel = path if isinstance(path, str) else path.relative_to(self.root).as_posix()
        self.findings.append({"rule": rule, "path": rel, "line": line, "message": message})

    # -- reading, inside the root only ------------------------------------------------------------
    def read(self, path):
        return path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").replace("\r", "\n")

    def walk(self, top, rule):
        """Every regular file under top. Symlinks are reported, never followed or read."""
        out = []
        if not top.is_dir() or top.is_symlink():
            return out
        for dirpath, dirnames, filenames in os.walk(top, followlinks=False):
            d = Path(dirpath)
            for name in sorted(dirnames + filenames):
                p = d / name
                if p.is_symlink():
                    target = os.path.realpath(p)
                    where = "outside the repository" if not _inside(target, self.root) else "inside the repository"
                    self.add(rule, p, 0, "symlink (%s) is not followed" % where)
                elif name in filenames:
                    out.append(p)
            dirnames[:] = sorted(n for n in dirnames if not (d / n).is_symlink())
        return sorted(out)

    # -- R-000-1 document set and index -----------------------------------------------------------
    def doc_set(self):
        for rel in DOC_SET:
            if not (self.root / rel).exists():
                self.add("R-000-1", rel, 0, "missing document from PRD-000 section 9.1")
        index = self.root / "docs/README.md"
        if not index.is_file():
            return
        text = self.read(index)
        linked = set()
        for target in re.findall(r"\]\(([^)\s#]+)", text):
            linked.add(os.path.normpath(os.path.join("docs", target)).replace(os.sep, "/"))
        for p in self.walk(self.root / "docs", "R-000-1"):
            rel = p.relative_to(self.root).as_posix()
            # audit files are indexed by docs/audit/README.md instead (R-000-15)
            if p.name.startswith(".") or rel == "docs/README.md" or rel.startswith("docs/audit/"):
                continue
            if rel not in linked:
                self.add("R-000-1", "docs/README.md", 0, "%s is not linked from docs/README.md" % rel)

    # -- PRDs: R-000-2, R-000-3, R-000-4 ----------------------------------------------------------
    def prd_template(self):
        tpl = self.root / "docs/templates/prd.md"
        if not tpl.is_file():
            return [], []
        text = self.read(tpl)
        fm, _ = frontmatter(text)
        return list(fm), re.findall(r"^(## \d+\. .+?)\s*$", text, re.M)

    def prds(self):
        keys, headings = self.prd_template()
        prds = {}
        for p in sorted((self.root / "docs/prd").glob("[0-9][0-9][0-9]-*.md")):
            if p.is_symlink():
                self.add("R-000-2", p, 0, "symlink is not followed")
                continue
            text = self.read(p)
            fm, body_line = frontmatter(text)
            pid = p.name[:3]
            for k in keys:
                if k not in fm:
                    self.add("R-000-2", p, 1, "frontmatter key '%s' is missing" % k)
            status = fm.get("status", "")
            if "status" in fm and status not in PRD_STATUS:
                self.add("R-000-2", p, 1, "status '%s' is not one of %s" % (status, ", ".join(sorted(PRD_STATUS))))
            if "id" in fm and fm["id"] != pid:
                self.add("R-000-2", p, 1, "id '%s' does not match the file name" % fm["id"])
            lines = text.split("\n")
            found = [(i + 1, l.rstrip()) for i, l in enumerate(lines) if re.match(r"^## \d+\. ", l)]
            names = [h for _, h in found]
            pos = 0
            for h in headings:
                if h in names[pos:]:
                    pos = names.index(h, pos) + 1
                elif h in names:
                    self.add("R-000-2", p, found[names.index(h)][0], "section '%s' is out of order" % h[3:])
                else:
                    self.add("R-000-2", p, 0, "missing section '%s'" % h[3:])
            prds[pid] = {"path": p, "status": status, "lines": lines, "phase": fm.get("phase", "")}
            self.trace(pid, p, lines)
        self.test_ids(prds)
        return prds

    def trace(self, pid, p, lines):
        """R-000-3: requirements of section 6 against the test table of section 10."""
        declared, tests = {}, []
        sect = None
        for i, line in enumerate(lines, 1):
            m = re.match(r"^## (\d+)\. ", line)
            if m:
                sect = int(m.group(1))
                continue
            if sect == 6:
                m = re.match(r"^\s*[-*]\s+\**(R-\d{3}-\d+)\b", line)
                if m:
                    declared.setdefault(m.group(1), i)
            elif sect == 10:
                cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.lstrip().startswith("|") else []
                if len(cells) >= 3 and re.fullmatch(r"T-\d{3}-\d+", cells[0]):
                    tests.append((cells[0], i, re.findall(r"R-\d{3}-\d+", cells[2])))
        proved = {r for _, _, rs in tests for r in rs}
        for r, i in declared.items():
            if r not in proved:
                self.add("R-000-3", p, i, "%s has no test in section 10" % r)
        for t, i, rs in tests:
            if not t.startswith("T-%s-" % pid):
                self.add("R-000-3", p, i, "%s does not carry this PRD's id %s" % (t, pid))
            if not rs:
                self.add("R-000-3", p, i, "%s names no requirement" % t)
            for r in rs:
                if r not in declared:
                    self.add("R-000-3", p, i, "%s names %s, which this PRD does not declare (orphan test)" % (t, r))
        if not declared:
            self.add("R-000-3", p, 0, "warning: this PRD declares no requirements")
        self._tests = getattr(self, "_tests", []) + [(t, p, i) for t, i, _ in tests]

    def test_ids(self, prds):
        """R-000-4: unique test ids; ids of in-progress PRDs exist in the test sources."""
        seen = {}
        for t, p, i in getattr(self, "_tests", []):
            if t in seen and seen[t] != (p, i):
                self.add("R-000-4", p, i, "%s is also declared in %s" % (t, seen[t][0].relative_to(self.root).as_posix()))
            seen.setdefault(t, (p, i))
        late = {pid for pid, d in prds.items() if d["status"] in LATE_STATUS}
        if not late:
            return
        sources = []
        for top in ("tests", "core"):
            for f in self.walk(self.root / top, "R-000-4"):
                if f.suffix in TEST_SOURCE_EXT:
                    sources.append(self.read(f))
        blob = "\n".join(sources)
        for t, p, i in getattr(self, "_tests", []):
            pid, n = t.split("-")[1:]
            if pid in late and not re.search(r"(?i)\bT[-_]?%s[-_]%s(?!\d)" % (pid, n), blob):
                self.add("R-000-4", p, i, "%s is not found in any test source" % t)

    # -- R-000-5 ADRs -----------------------------------------------------------------------------
    def adrs(self):
        tpl = self.root / "docs/templates/adr.md"
        required = []
        if tpl.is_file():
            required = re.findall(r"^(#{2,3} (?!Option)[A-Z][^\n]*?)\s*$", strip_comments(self.read(tpl)), re.M)
        numbers = {}
        for p in sorted((self.root / "docs/adr").glob("[0-9][0-9][0-9][0-9]-*.md")):
            if p.is_symlink():
                self.add("R-000-5", p, 0, "symlink is not followed")
                continue
            text = self.read(p)
            fm, _ = frontmatter(text)
            status = fm.get("status", "")
            if not ADR_STATUS.match(status):
                self.add("R-000-5", p, 1, "status '%s' is not an allowed ADR status" % status)
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", fm.get("date", "")):
                self.add("R-000-5", p, 1, "date is missing or not YYYY-MM-DD")
            if fm.get("deciders", "").strip("[] ") == "":
                self.add("R-000-5", p, 1, "deciders is missing or empty")
            have = set(l.rstrip() for l in strip_comments(text).split("\n"))
            for h in required:
                if h not in have:
                    self.add("R-000-5", p, 0, "missing heading '%s'" % h.lstrip("# "))
            num = p.name[:4]
            if num in numbers:
                self.add("R-000-5", p, 1, "ADR number %s is also used by %s" % (num, numbers[num].name))
            numbers.setdefault(num, p)

    # -- audits: R-000-6, R-000-10, R-000-15 ------------------------------------------------------
    def audits(self, prds, phases):
        audits = {}
        for p in sorted((self.root / "docs/audit").glob("*.md")):
            if p.name == "README.md" or p.is_symlink():
                continue
            text = self.read(p)
            fm, _ = frontmatter(text)
            lines = text.split("\n")
            result = fm.get("result", "")
            signed = signoff(lines)
            for i, line in enumerate(lines, 1):
                if re.match(r"^\s*- \[[ xX]\] PASS\s+\[[ xX]\] FAIL", line):
                    ticks = re.findall(r"\[([ xX])\] (PASS|FAIL)", line)
                    chosen = [w for box, w in ticks if box in "xX"]
                    if len(chosen) != 1:
                        self.add("R-000-10", p, i, "checklist line is undecided and counts as FAIL")
                    elif chosen[0] == "FAIL" and result == "PASS":
                        self.add("R-000-10", p, i, "result is PASS but this checklist line is FAIL")
            if result == "PASS" and not all(signed.values()):
                self.add("R-000-6", p, 1, "result is PASS but a sign-off line is blank")
            m = re.match(r"^(\d{3}|phase-[\w.]+|release-[\w.-]+?)(?:-audit)?(?:-(\d+))?\.md$", p.name)
            key = m.group(1) if m else p.stem
            rnd = int(m.group(2) or 1) if m else 1
            if key not in audits or rnd > audits[key]["round"]:
                audits[key] = {"path": p, "result": result, "signed": signed, "round": rnd}
            audits.setdefault("_all", []).append(p)
        for pid, d in prds.items():
            a = audits.get(pid)
            ok = bool(a) and a["result"] == "PASS" and all(a["signed"].values())
            if d["status"] == "audited" and not ok:
                why = "no docs/audit/%s-audit.md" % pid if not a else "its latest audit is not PASS with both sign-offs"
                self.add("R-000-6", d["path"], 1, "status is audited but %s" % why)
            elif ok and d["status"] != "audited":
                self.add("R-000-6", d["path"], 1, "audit %s is PASS and signed but status is %s"
                         % (a["path"].name, d["status"]))
        self.audit_index(audits, prds, phases)
        return audits

    def audit_index(self, audits, prds, phases):
        index = self.root / "docs/audit/README.md"
        if not index.is_file():
            return
        lines = self.read(index).split("\n")
        rows, header = {}, None
        for i, line in enumerate(lines, 1):
            if not line.lstrip().startswith("|"):
                continue
            cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")]
            if header is None:
                header = [c.lower() for c in cells]
                continue
            if set("".join(cells)) <= set("-: "):
                continue
            row = dict(zip(header, cells))
            rows[row.get("file", "")] = (row, i)
        for p in audits.get("_all", []):
            rel = p.relative_to(self.root / "docs/audit").as_posix()
            if rel not in rows and p.name not in rows:
                self.add("R-000-15", index, 0, "%s has no row in the audit index" % p.name)
        latest = {a["path"].name: k for k, a in audits.items() if k != "_all"}
        for name, (row, i) in rows.items():
            f = self.root / "docs/audit" / name
            if not f.is_file():
                self.add("R-000-15", index, i, "row names %s, which does not exist" % name)
                continue
            fm, _ = frontmatter(self.read(f))
            if row.get("result") and row["result"] != fm.get("result", ""):
                self.add("R-000-15", index, i, "result '%s' differs from the audit file ('%s')"
                         % (row["result"], fm.get("result", "")))
            key = latest.get(f.name)
            want = prds[key]["status"] if key in prds else phases.get(key[6:], {}).get("status") if key and key.startswith("phase-") else None
            if key and want is not None and row.get("status") != want:
                self.add("R-000-15", index, i, "status '%s' differs from the status of %s ('%s')"
                         % (row.get("status", ""), key, want))

    # -- R-000-7 phase gate -----------------------------------------------------------------------
    def phases(self):
        road = self.root / "ROADMAP.md"
        phases = {}
        if not road.is_file():
            return phases
        lines = self.read(road).split("\n")
        current = None
        for i, line in enumerate(lines, 1):
            m = re.match(r"^#{2,4} (\S+)", line)
            if m:
                current = m.group(1)
                continue
            m = re.match(r"^Phase status: ([\w-]+)", line)
            if m and current:
                name = current[1:] if re.fullmatch(r"P\d+", current) else current
                phases[name] = {"status": m.group(1), "line": i}
        return phases

    def phase_gate(self, phases):
        for name, d in phases.items():
            if not name.isdigit() or int(name) == 0 or d["status"] not in PHASE_STARTED:
                continue
            prev = str(int(name) - 1)
            f = self.root / ("docs/audit/phase-%s.md" % prev)
            ok = False
            if f.is_file() and not f.is_symlink():
                text = self.read(f)
                fm, _ = frontmatter(text)
                ok = fm.get("result") == "PASS" and signoff(text.split("\n"))["mesut"]
            if not ok:
                self.add("R-000-7", "ROADMAP.md", d["line"], "P%s is %s but docs/audit/phase-%s.md is not PASS "
                         "with Mesut's sign-off" % (name, d["status"], prev))

    # -- R-000-8 test layout ----------------------------------------------------------------------
    def test_layout(self):
        tests = self.root / "tests"
        for d in TEST_DIRS:
            if not (tests / d).is_dir():
                self.add("R-000-8", "tests/%s" % d, 0, "test directory is missing")
        for f in self.walk(tests, "R-000-8"):
            rel = f.relative_to(self.root).as_posix()
            parts = rel.split("/")
            if rel in TEST_ALLOW or f.name in (".gitkeep", "README.md", ".DS_Store") or "__pycache__" in parts:
                continue
            if len(parts) < 3 or parts[1] not in TEST_DIRS:
                self.add("R-000-8", rel, 0, "test file is outside the eight test directories")

    # -- R-000-9 CI only in the public copy -------------------------------------------------------
    def ci(self):
        # The private tree keeps the workflow template in setup/; the public export moves it to
        # .github/workflows/ and drops the template, so only the private tree is checked here.
        if (self.root / "setup/workflow-test.yml").exists() and (self.root / ".github/workflows").exists():
            self.add("R-000-9", ".github/workflows", 0, "the private repository must not contain a CI workflow")

    # -- R-000-11 release checklist ---------------------------------------------------------------
    def release(self):
        p = self.root / "docs/release.md"
        if not p.is_file():
            return
        text = self.read(p)
        m = re.search(r"^## Steps\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
        steps = m.group(1) if m else ""
        pos = 0
        for key in RELEASE_STEPS:
            at = steps.find(key, pos)
            if at >= 0:
                pos = at + len(key)
            elif key in steps:
                self.add("R-000-11", p, 0, "release step '%s' is out of order" % key)
            else:
                self.add("R-000-11", p, 0, "release step '%s' is missing" % key)

    # -- R-000-13, R-000-14 quality.md ------------------------------------------------------------
    def quality(self):
        p = self.root / "docs/quality.md"
        if not p.is_file():
            return
        section, rules = "", False
        for i, line in enumerate(self.read(p).split("\n"), 1):
            if line.startswith("## "):
                section = line
                rules = "enforce" in line.lower()
                continue
            if re.search(r"\d+(?:\.\d+)?\s?%", line) and "proposal" not in (section + line).lower():
                self.add("R-000-13", p, i, "coverage or mutation number without the proposal marker")
            if rules and line.lstrip().startswith("|"):
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if len(cells) < 2 or set("".join(cells)) <= set("-: ") or cells[0].lower() == "rule":
                    continue
                if not re.search(r"T-\d{3}-\d+|R-\d{3}-\d+|\baudit\b", cells[-1], re.I):
                    self.add("R-000-14", p, i, "rule names no test id, docs-lint rule or audit line")

    # -- R-000-16 secret-shaped strings -----------------------------------------------------------
    def secrets(self):
        files = self.walk(self.root / "docs", "R-000-16")
        for d in sorted((self.root / "tests").glob("**/fixtures")) if (self.root / "tests").is_dir() else []:
            if not d.is_symlink():
                files += self.walk(d, "R-000-16")
        for f in files:
            if f.suffix.lower() in (".png", ".gif", ".jpg", ".jpeg", ".ico", ".pdf"):
                continue
            for i, line in enumerate(self.read(f).split("\n"), 1):
                for rx in SECRETS:
                    for m in rx.finditer(line):
                        self.add("R-000-16", f, i, "secret-shaped string at column %d (value not shown)" % (m.start() + 1))

    def run(self):
        if not (self.root / "docs").is_dir():
            self.add("R-000-1", "docs", 0, "the docs/ directory is missing")
            return self.findings
        self.doc_set()
        prds = self.prds()
        self.adrs()
        phases = self.phases()
        self.audits(prds, phases)
        self.phase_gate(phases)
        self.test_layout()
        self.ci()
        self.release()
        self.quality()
        self.secrets()
        return self.findings


def frontmatter(text):
    """Flat `key: value` frontmatter (comments stripped). Returns (dict, first body line)."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return {}, 0
    fm = {}
    for i, line in enumerate(lines[1:], 2):
        if line.strip() == "---":
            return fm, i
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*?)\s*$", line)
        if m:
            val = re.sub(r"\s+#.*$", "", m.group(2)).strip()
            fm[m.group(1)] = val.strip("\"'")
    return fm, 0


def strip_comments(text):
    return re.sub(r"<!--.*?-->", "", text, flags=re.S)


def signoff(lines):
    """Both sign-off lines of an audit file, True when filled (no blank `___` left)."""
    out = {"reviewer": False, "mesut": False}
    for line in lines:
        s = line.strip()
        if s.startswith("- Independent reviewer"):
            out["reviewer"] = not UNFILLED.search(s)
        elif s.startswith("- Mesut:"):
            out["mesut"] = not UNFILLED.search(s)
    return out


def _inside(path, root):
    try:
        Path(path).resolve().relative_to(Path(root).resolve())
        return True
    except ValueError:
        return False


def lint(root=ROOT):
    return Lint(root).run()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if any(a not in ("--json",) for a in argv):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    findings = lint(ROOT)
    errors = [f for f in findings if not f["message"].startswith("warning:")]
    if "--json" in argv:
        print(json.dumps({"ok": not errors, "findings": findings}, indent=2))
    else:
        for f in findings:
            print("%s:%s: %s %s" % (f["path"], f["line"], f["rule"], f["message"]))
        print("docs-lint: %d finding(s)" % len(errors) if errors else "docs-lint: ok")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
