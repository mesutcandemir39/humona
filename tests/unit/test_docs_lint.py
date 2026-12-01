"""Tests of tools/docs_lint.py (PRD-000, T-000-1 to T-000-21).

    python3 -m unittest discover -s tests/unit

Each unit test copies the synthetic fixture repository (fixtures/docs_lint/repo) into a temporary
directory, adds the real templates, release checklist, quality summary and audit index, breaks one
thing and checks that the lint reports exactly that rule. No network; nothing outside the temp dir.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "docs_lint" / "repo"
sys.path.insert(0, str(ROOT / "tools"))
import docs_lint  # noqa: E402

REAL = ["docs/templates/prd.md", "docs/templates/adr.md", "docs/templates/audit.md",
        "docs/release.md", "docs/quality.md", "docs/audit/README.md"]
PRD = "docs/prd/100-example.md"


class Repo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="docs-lint-")
        self.root = Path(self.tmp) / "repo"
        shutil.copytree(FIXTURE, self.root)
        for rel in REAL:   # empty folders are not tracked by git, so a fresh clone may lack them
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / rel, self.root / rel)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def read(self, rel):
        return (self.root / rel).read_text(encoding="utf-8")

    def write(self, rel, text, newline="\n"):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "w", encoding="utf-8", newline=newline) as fh:
            fh.write(text)

    def edit(self, rel, old, new):
        text = self.read(rel)
        self.assertIn(old, text)
        self.write(rel, text.replace(old, new, 1))

    def findings(self, rule=None):
        out = docs_lint.lint(self.root)
        return [f for f in out if rule is None or f["rule"] == rule]

    def audit(self, target, result="PASS", signed=True, undecided=False):
        text = (ROOT / "docs/templates/audit.md").read_text(encoding="utf-8")
        text = re.sub(r"^target: .*$", 'target: "%s"' % target, text, flags=re.M)
        text = re.sub(r"^result: .*$", "result: %s" % result, text, flags=re.M)
        mark = "- [x] PASS  [ ] FAIL" if result == "PASS" else "- [ ] PASS  [x] FAIL"
        text = text.replace("- [ ] PASS  [ ] FAIL", mark)
        if undecided:
            text = text.replace(mark, "- [ ] PASS  [ ] FAIL", 1)
        if signed:
            text = re.sub(r"(- Independent reviewer[^\n]*)", "- Independent reviewer (fresh subagent): result %s  "
                          "date 2026-12-01  reviewer auditor-1" % result, text)
            text = re.sub(r"(- Mesut:[^\n]*)", "- Mesut: result %s  date 2026-12-01  note ok" % result, text)
        return text

    def index_row(self, target, kind, name, result, status):
        self.edit("docs/audit/README.md", "|---|---|---|---|---|---|---|",
                  "|---|---|---|---|---|---|---|\n| %s | %s | %s | %s | %s | 2026-12-01 | Opus 5.5 |"
                  % (target, kind, name, result, status))


class TestFixture(Repo):
    def test_fixture_is_clean(self):
        self.assertEqual(self.findings(), [])


class TestPrdRules(Repo):
    def test_T000_1_missing_section(self):
        # T-000-1
        for newline in ("\n", "\r\n"):
            text = docs_lint.Lint(self.root).read(self.root / PRD)
            self.write(PRD, text.replace("## 11. Performance budget\nNone.\n\n", ""), newline=newline)
            got = self.findings("R-000-2")
            self.assertEqual(len(got), 1, got)
            self.assertIn("Performance budget", got[0]["message"])
            self.assertEqual(got[0]["path"], PRD)

    def test_T000_1_crlf_clean_and_frontmatter(self):
        # T-000-1: CRLF checkouts still match; a missing key and a bad status are reported
        self.write(PRD, self.read(PRD), newline="\r\n")
        self.assertEqual(self.findings(), [])
        self.edit(PRD, 'owner: "Mesut"\n', "")
        self.edit(PRD, "status: approved", "status: maybe")
        msgs = [f["message"] for f in self.findings("R-000-2")]
        self.assertTrue(any("'owner'" in m for m in msgs), msgs)
        self.assertTrue(any("'maybe'" in m for m in msgs), msgs)

    def test_T000_2_requirement_without_test(self):
        # T-000-2
        self.edit(PRD, "- R-100-2 (SHOULD)", "- R-100-3 (MUST): Untested.\n- R-100-2 (SHOULD)")
        got = self.findings("R-000-3")
        self.assertEqual(len(got), 1, got)
        self.assertIn("R-100-3 has no test", got[0]["message"])

    def test_T000_3_orphan_test(self):
        # T-000-3
        self.edit(PRD, "| T-100-2 | unit | R-100-2 |", "| T-100-2 | unit | R-100-2, R-100-9 |")
        got = self.findings("R-000-3")
        self.assertEqual(len(got), 1, got)
        self.assertIn("R-100-9", got[0]["message"])
        self.assertIn("orphan", got[0]["message"])

    def test_T000_3_requirement_typed_with_other_prd_id(self):
        # T-000-3: a requirement id typed with a different PRD id is an orphan
        self.edit(PRD, "| T-100-2 | unit | R-100-2 |", "| T-100-2 | unit | R-101-2 |")
        msgs = [f["message"] for f in self.findings("R-000-3")]
        self.assertTrue(any("R-101-2" in m and "orphan" in m for m in msgs), msgs)

    def test_T000_4_duplicate_test_id(self):
        # T-000-4
        other = self.read(PRD).replace('id: "100"', 'id: "101"').replace("R-100-", "R-101-")
        other = other.replace("| T-100-2 |", "| T-101-2 |")       # T-100-1 stays: the duplicate
        self.write("docs/prd/101-other.md", other)
        got = self.findings("R-000-4")
        self.assertEqual(len(got), 1, got)
        self.assertIn("T-100-1 is also declared", got[0]["message"])

    def test_T000_5_in_progress_needs_test_sources(self):
        # T-000-5
        self.assertEqual(self.findings("R-000-4"), [])          # approved: ids need not exist yet
        self.edit(PRD, "status: approved", "status: in-progress")
        got = self.findings("R-000-4")
        self.assertEqual(sorted(f["message"].split()[0] for f in got), ["T-100-1", "T-100-2"])
        self.write("tests/unit/test_example.py", "def test_T100_1_x():  # T-100-1\n    pass\n"
                   "def test_T100_2_y():  # T-100-2\n    pass\n")
        self.assertEqual(self.findings("R-000-4"), [])


class TestAdrRules(Repo):
    def test_T000_6_adr_headings_status_numbers(self):
        # T-000-6
        text = self.read("docs/adr/0001-example.md")
        bad = text.replace("## Decision Outcome\n", "## Outcome\n").replace("status: accepted", "status: maybe")
        self.write("docs/adr/0002-bad.md", bad)
        self.write("docs/adr/0002-twin.md", text)
        got = self.findings("R-000-5")
        msgs = sorted(f["message"] for f in got)
        self.assertEqual(len(got), 3, msgs)
        self.assertTrue(any("Decision Outcome" in m for m in msgs))
        self.assertTrue(any("'maybe'" in m for m in msgs))
        self.assertTrue(any("0002 is also used" in m for m in msgs))


class TestAuditRules(Repo):
    def test_T000_7_audited_needs_audit_file(self):
        # T-000-7
        self.edit(PRD, "status: approved", "status: audited")
        self.write("tests/unit/test_example.py", "# T-100-1\n# T-100-2\n")
        got = self.findings("R-000-6")
        self.assertEqual(len(got), 1, got)
        self.assertIn("docs/audit/100-audit.md", got[0]["message"])
        self.write("docs/audit/100-audit.md", self.audit("100"))
        self.index_row("100", "prd", "100-audit.md", "PASS", "audited")
        self.assertEqual(self.findings(), [])

    def test_T000_8_pass_needs_signoff_and_audited_needs_pass(self):
        # T-000-8
        self.write("docs/audit/100-audit.md", self.audit("100", signed=False))
        got = self.findings("R-000-6")
        self.assertEqual(len(got), 1, got)
        self.assertIn("sign-off line is blank", got[0]["message"])
        self.edit(PRD, "status: approved", "status: audited")
        self.write("tests/unit/test_example.py", "# T-100-1\n# T-100-2\n")
        self.write("docs/audit/100-audit.md", self.audit("100", result="FAIL"))
        got = self.findings("R-000-6")
        self.assertEqual(len(got), 1, got)
        self.assertIn("not PASS", got[0]["message"])

    def test_T000_8_reaudit_wins(self):
        # T-000-8: the latest audit round decides (-audit-2.md after a FAIL)
        self.edit(PRD, "status: approved", "status: audited")
        self.write("tests/unit/test_example.py", "# T-100-1\n# T-100-2\n")
        self.write("docs/audit/100-audit.md", self.audit("100", result="FAIL"))
        self.write("docs/audit/100-audit-2.md", self.audit("100"))
        self.assertEqual(self.findings("R-000-6"), [])

    def test_T000_16_audit_index(self):
        # T-000-16
        self.write("docs/audit/100-audit.md", self.audit("100", result="FAIL"))
        got = self.findings("R-000-15")
        self.assertEqual(len(got), 1, got)
        self.assertIn("no row", got[0]["message"])
        self.index_row("100", "prd", "100-audit.md", "FAIL", "in-progress")   # PRD is approved
        got = self.findings("R-000-15")
        self.assertEqual(len(got), 1, got)
        self.assertIn("differs from the status of 100", got[0]["message"])
        self.edit("docs/audit/README.md", "| in-progress |", "| approved |")
        self.assertEqual(self.findings("R-000-15"), [])

    def test_T000_19_undecided_line_counts_as_fail(self):
        # T-000-19
        self.write("docs/audit/100-audit.md", self.audit("100", undecided=True))
        self.index_row("100", "prd", "100-audit.md", "PASS", "approved")
        got = self.findings("R-000-10")
        self.assertEqual(len(got), 1, got)
        self.assertIn("counts as FAIL", got[0]["message"])


class TestPhaseGate(Repo):
    def test_T000_9_phase_needs_previous_phase_audit(self):
        # T-000-9
        self.edit("ROADMAP.md", "### P2 Server\n\nPhase status: planned.", "### P2 Server\n\nPhase status: in-progress.")
        got = self.findings("R-000-7")
        self.assertEqual(len(got), 1, got)
        self.assertIn("phase-1.md", got[0]["message"])
        self.write("docs/audit/phase-1.md", self.audit("phase-1", signed=False))
        self.assertEqual(len(self.findings("R-000-7")), 1)
        self.write("docs/audit/phase-1.md", self.audit("phase-1"))
        self.assertEqual(self.findings("R-000-7"), [])


class TestDocSet(Repo):
    def test_T000_10_document_set_and_index(self):
        # T-000-10 (integration): the real repository has the whole document set, linked
        self.assertEqual([f for f in docs_lint.lint(ROOT) if f["rule"] == "R-000-1"], [])
        self.write("docs/extra.md", "# Unlinked\n")
        got = self.findings("R-000-1")
        self.assertEqual(len(got), 1, got)
        self.assertIn("docs/extra.md is not linked", got[0]["message"])
        os.remove(self.root / "docs/release.md")
        msgs = [f["message"] + f["path"] for f in self.findings("R-000-1")]
        self.assertTrue(any("missing document" in m and "docs/release.md" in m for m in msgs), msgs)

    def test_T000_10_missing_docs_dir_is_a_finding(self):
        # T-000-10: a missing docs/ directory is a finding, not a traceback
        shutil.rmtree(self.root / "docs")
        got = self.findings()
        self.assertEqual([f["rule"] for f in got], ["R-000-1"])


class TestConformance(unittest.TestCase):
    def test_T000_11_real_docs_pass(self):
        # T-000-11
        bad = [f for f in docs_lint.lint(ROOT)
               if f["path"].startswith(("docs/prd/000-", "docs/adr/", "docs/audit/"))]
        self.assertEqual(bad, [])

    def test_T000_11_cli_contract(self):
        # T-000-11: section 7.1, exit codes and JSON keys
        run = subprocess.run([sys.executable, str(ROOT / "tools/docs_lint.py"), "--json"],
                             capture_output=True, text=True, timeout=60)
        self.assertIn(run.returncode, (0, 1))
        data = json.loads(run.stdout)
        self.assertEqual(set(data), {"ok", "findings"})
        self.assertEqual(data["ok"], run.returncode == 0)
        for f in data["findings"]:
            self.assertEqual(set(f), {"rule", "path", "line", "message"})
        bad = subprocess.run([sys.executable, str(ROOT / "tools/docs_lint.py"), "--nope"],
                             capture_output=True, text=True, timeout=60)
        self.assertEqual(bad.returncode, 2)

    def test_T000_20_release_steps(self):
        # T-000-20
        self.assertEqual([f for f in docs_lint.lint(ROOT) if f["rule"] == "R-000-11"], [])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs").mkdir()
            text = (ROOT / "docs/release.md").read_text(encoding="utf-8")
            text = re.sub(r"^6\. SBOM.*\n", "", text, flags=re.M)
            (root / "docs/release.md").write_text(text, encoding="utf-8")
            got = [f for f in docs_lint.lint(root) if f["rule"] == "R-000-11"]
            self.assertEqual(len(got), 1, got)
            self.assertIn("CycloneDX", got[0]["message"])


class TestLayout(Repo):
    def test_T000_12_test_layout(self):
        # T-000-12 (integration)
        self.assertEqual([f for f in docs_lint.lint(ROOT) if f["rule"] == "R-000-8"], [])
        self.write("tests/test_humona.py", "# allowlisted 3.x suite\n")
        self.assertEqual(self.findings("R-000-8"), [])
        self.write("tests/test_stray.py", "# outside the eight directories\n")
        self.write("tests/other/test_x.py", "# also outside\n")
        got = sorted(f["path"] for f in self.findings("R-000-8"))
        self.assertEqual(got, ["tests/other/test_x.py", "tests/test_stray.py"])
        shutil.rmtree(self.root / "tests/perf")
        self.assertTrue(any(f["path"] == "tests/perf" for f in self.findings("R-000-8")))

    def test_T000_12_symlink_out_of_root_is_reported_not_read(self):
        # T-000-12 / PRD-000 section 12: a symlink is reported, never followed
        outside = Path(self.tmp) / "outside"
        outside.mkdir()
        (outside / "test_leak.py").write_text("# T-100-1\n", encoding="utf-8")
        try:
            os.symlink(outside, self.root / "tests/unit/link", target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("this platform does not allow creating symlinks")
        self.edit(PRD, "status: approved", "status: in-progress")
        got = self.findings("R-000-8")
        self.assertTrue(any("outside the repository" in f["message"] for f in got), got)
        ids = [f["message"] for f in self.findings("R-000-4")]
        self.assertTrue(any(m.startswith("T-100-1") for m in ids), "the lint read through the symlink")


class TestExport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="docs-lint-export-")
        cls.out = Path(cls.tmp) / "public"
        run = subprocess.run([sys.executable, str(ROOT / "setup/export_public.py"), str(cls.out)],
                             capture_output=True, text=True, timeout=300)
        assert run.returncode == 0, run.stdout + run.stderr

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_T000_13_public_ci_four_platforms(self):
        # T-000-13 (integration)
        # In the private tree the template sits in setup/ and the export places it; in the public copy
        # (where this suite also runs) the workflow is already in .github/workflows/.
        private = (ROOT / "setup/workflow-test.yml").exists()
        workflows = sorted(((self.out if private else ROOT) / ".github/workflows").glob("*.yml"))
        self.assertTrue(workflows)
        text = "\n".join(w.read_text(encoding="utf-8") for w in workflows)
        self.assertRegex(text, r"\bubuntu-[\w.]+")                         # Linux x64
        self.assertRegex(text, r"\bwindows-[\w.]+")                        # Windows x64
        self.assertRegex(text, r"\bmacos-(?:latest|1[4-9]|2\d)\b(?!-intel)")  # macOS arm64
        self.assertRegex(text, r"\bmacos-(?:13\b|[\w.]+-intel\b)")         # macOS x64 (Intel)
        if private:
            self.assertFalse((ROOT / ".github/workflows").exists(), "the private tree must not carry CI")
        lint_public = [f for f in docs_lint.lint(self.out) if f["rule"] == "R-000-9"]
        self.assertEqual(lint_public, [])

    def test_T000_14_export_has_no_private_data(self):
        # T-000-14 (security): no memory content, no private/, no real eval prompts
        self.assertFalse((self.out / "private").exists())
        self.assertFalse((self.out / "memory/private").exists())
        notes = [p for p in (self.out / "memory").rglob("*") if p.is_file() and p.name != ".gitkeep"]
        self.assertEqual(notes, [], "the export carries memory content")
        for p in (self.out / "tests/eval").rglob("*"):
            if p.is_file():
                text = p.read_text(encoding="utf-8", errors="replace")
                self.assertNotRegex(text, r"[\"']?source[\"']?\s*:\s*[\"']?real\b", p)


class TestSecrets(Repo):
    def test_T000_15_secret_reported_by_position_only(self):
        # T-000-15 (security). The value is built at run time, so no secret-shaped string is stored.
        value = "sk" + "-" + "Zq7" * 10
        self.write("docs/spec/README.md", "# Spec\n\nkey here: %s end\n" % value)
        self.write("tests/unit/fixtures/case.txt", "x " + value + "\n")
        got = self.findings("R-000-16")
        self.assertEqual(sorted((f["path"], f["line"]) for f in got),
                         [("docs/spec/README.md", 3), ("tests/unit/fixtures/case.txt", 1)])
        self.assertIn("column 11", [f for f in got if f["path"].startswith("docs")][0]["message"])
        self.assertNotIn(value, json.dumps(got))
        self.assertNotIn(value[3:], json.dumps(got))


class TestQuality(Repo):
    def test_T000_17_rule_without_enforcer(self):
        # T-000-17
        self.assertEqual(self.findings("R-000-14"), [])
        self.edit("docs/quality.md", "| Every rule in this file names an enforcer |",
                  "| A rule nobody checks | nothing yet |\n| Every rule in this file names an enforcer |")
        got = self.findings("R-000-14")
        self.assertEqual(len(got), 1, got)

    def test_T000_21_number_without_proposal_marker(self):
        # T-000-21
        self.assertEqual(self.findings("R-000-13"), [])
        self.edit("docs/quality.md", "## Tooling\n", "## Tooling\n\nRust line coverage must be 85%.\n")
        got = self.findings("R-000-13")
        self.assertEqual(len(got), 1, got)


class TestBudget(unittest.TestCase):
    def test_T000_18_wall_time_budget(self):
        # T-000-18 (integration): 10 runs on this repository, p95 under 2 s (PRD-000 section 11)
        times = []
        for _ in range(10):
            t = time.perf_counter()
            subprocess.run([sys.executable, str(ROOT / "tools/docs_lint.py")], capture_output=True, timeout=60)
            times.append(time.perf_counter() - t)
        p95 = sorted(times)[int(0.95 * (len(times) - 1))]
        self.assertLess(p95, 2.0, "p95 %.3f s" % p95)

    def test_T000_18_stdlib_only(self):
        # T-000-18 / section 11: docs-lint imports the standard library only
        src = (ROOT / "tools/docs_lint.py").read_text(encoding="utf-8")
        mods = set(re.findall(r"^(?:import|from) (\w+)", src, re.M))
        self.assertTrue(mods <= {"json", "os", "re", "sys", "pathlib"}, mods)


if __name__ == "__main__":
    unittest.main()
