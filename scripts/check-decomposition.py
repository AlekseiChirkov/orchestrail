"""Standalone acceptance checks. Run with python3 -I scripts/check-decomposition.py."""

import ast
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
IDS = ["AC-01", "AC-02", "AC-03"]
SPEC = """## Acceptance Criteria
- AC-01 Issue token
- AC-02 Exchange token
- AC-03 Parse token
"""
STATE = """spec_path: .ai/specs/tokens.md
flow: full

## Phases
- discovery: in-progress
- execution: not-started
- validation: not-started
- finalization: not-started

## Task Analysis
### Assumptions
- Offline tokens

## Solution Design
### Invariants
- Tokens expire
- Token contains expiry and subject
### Acceptance Criteria
- AC-01 Issue
- AC-02 Exchange
- AC-03 Parse

## Subtask Progress
"""
PLAN = """## Subtasks

| ID | Type | Depends On | Status |
|----|------|------------|--------|
| T-01 | leaf | — | pending |
| T-02 | leaf | T-01 | pending |
| T-03 | composite | T-02 | pending |
| T-03a | leaf | T-02 | pending |
| T-03b | leaf | T-02 | pending |

## Coverage

| Criterion | Subtasks | Integration owner |
|-----------|----------|-------------------|
| AC-01 | T-01 | — |
| AC-02 | T-03a, T-03b | T-03 |
| AC-03 | T-02 | — |

## Interfaces

| Interface | Producer | Consumers | Contract | Integration owner |
|-----------|----------|-----------|----------|-------------------|
| token-schema | T-01 | T-02, T-03a | INV-2 | T-03a |

## Decomposition Decisions

economics: structural-only

| Subtask | Decision | Signals | Rationale |
|---------|----------|---------|-----------|
| T-02 | leaf | S1=6, S2=1, S3=1, S4=false, S5=1 | one module |

### Boundary Alternatives

| Alternative | Kind | Candidates | Outcome | Codes | Evidence |
|-------------|------|------------|---------|-------|----------|
| B-1 | merge | reader + parser → T-02 | chosen | one-result, compatible-files, context-fits, no-intermediate-gate, compatible-risk | shared parser |
"""
TAGS = {
    "T-01": "AC-01, interface:token-schema",
    "T-02": "AC-03, interface:token-schema",
    "T-03": "AC-02",
    "T-03a": "AC-02, interface:token-schema",
    "T-03b": "AC-02",
}


def edit(path, old, new):
    source = path.read_text()
    if old not in source:
        raise AssertionError(f"Fixture lacks {old!r}")
    path.write_text(source.replace(old, new))


def snapshot(root):
    return {p: (p.stat().st_mode, p.stat().st_mtime_ns, p.read_bytes() if p.is_file() else None)
            for p in root.rglob("*")}


class Fixture(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.task = self.root / ".ai/tasks/todo/task-f0"
        self.task.mkdir(parents=True)
        self.spec = self.root / ".ai/specs/tokens.md"
        self.spec.parent.mkdir()
        self.spec.write_text(SPEC)
        self.plan = self.task / "plan.md"
        self.plan.write_text(PLAN)
        self.state = self.task / "state.md"
        state = STATE
        self.docs = {}
        for key, tag in TAGS.items():
            composite = key == "T-03"
            if composite:
                state += ("[composite] T-03 | exchange | rollup: not-started | integration-validation: not-started\n"
                          "  children: T-03a, T-03b\n  blocker: none\n  notes: none\n")
            else:
                state += (f"{key} | tokens | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started\n"
                          "  last_action: planned\n  target_files: none\n  blocker: none\n  notes: none\n")
            path = self.docs[key] = self.task / f"{key}-tokens/description.md"
            path.parent.mkdir()
            context = "type: composite" if composite else "- Exclusive resources: none"
            path.write_text(f"## Context\n{context}\n## Scope\n- **Target files:** src/{key}.py\n"
                            f"## Acceptance Criteria\n- Tokens work (covers: {tag})\n")
        self.state.write_text(state)
        self.entry = self.root / "decomposition.py"
        self.engine = self.root / "decomposition_engine.py"
        for target in (self.entry, self.engine):
            source = ROOT / "scripts" / target.name
            if source.exists():
                shutil.copy(source, target)

    def invoke(self, *args, command="verify"):
        return subprocess.run([sys.executable, "-I", self.entry, command, "--task", self.task, *args],
                              capture_output=True, cwd=self.root)

    def result(self, *args, status="pass"):
        run = self.invoke(*args)
        self.assertEqual(run.returncode, int(status == "fail"), (run.stdout, run.stderr))
        self.assertEqual(run.stderr, b"")
        data = json.loads(run.stdout)
        self.assertEqual(run.stdout, (json.dumps(data, sort_keys=True, ensure_ascii=False,
                                                 separators=(",", ":")) + "\n").encode())
        self.assertEqual(set(data), {"schema_version", "kind", "status", "criteria", "subtasks", "violations"})
        self.assertEqual((data["schema_version"], data["kind"], data["status"]),
                         (1, "decomposition_verification", status))
        pairs = [(v["code"], v["subject"]) for v in data["violations"]]
        self.assertEqual(pairs, sorted(set(pairs)))
        for violation in data["violations"]:
            self.assertEqual(len(violation["detail"].splitlines()), 1)
        self.assertEqual(bool(pairs), status == "fail")
        return data

    def violations(self, *args):
        return {(v["code"], v["subject"]) for v in self.result(*args, status="fail")["violations"]}


class Criteria(Fixture):
    def test_coverage(self):
        data = self.result()
        self.assertEqual(data["criteria"], dict(source="spec-ids", ids=IDS, scope="whole", notes=[]))
        self.assertEqual(data["subtasks"], dict(leaves=4, composites=1))
        for change, code, subject in (
            (PLAN.replace("| AC-02 | T-03a, T-03b | T-03 |\n", ""), "criterion-uncovered", "AC-02"),
            (PLAN.replace("AC-03", "AC-09"), "criterion-unknown", "AC-09"),
            (PLAN.replace("AC-03", "AC-01"), "criterion-duplicate-row", "AC-01"),
        ):
            self.plan.write_text(change)
            self.assertIn((code, subject), self.violations())

    def test_owners(self):
        for members, owner, code in (("T-03a, T-03b", "—", "owner-missing"),
                                     ("T-03a, T-03b", "T-01", "owner-invalid"),
                                     ("T-03", "—", "owner-missing")):
            self.plan.write_text(PLAN.replace("T-03a, T-03b | T-03", f"{members} | {owner}"))
            self.assertIn((code, "AC-02"), self.violations())
        self.plan.write_text(PLAN.replace("AC-03 | T-02 | —", "AC-03 | T-02, T-01 | T-02"))
        edit(self.docs["T-01"], "AC-01", "AC-01, AC-03")
        self.result()
        edit(self.plan, "T-03a, T-03b | T-03", "T-03a, T-03b | task")
        edit(self.docs["T-03"], "(covers: AC-02)", "")
        edit(self.plan, "AC-01 | T-01 | —", "AC-01 | T-01 | task")
        self.result()
        edit(self.state, "AC-01 Issue", "AC-010 Issue")
        self.assertEqual(self.violations(), {("owner-invalid", "AC-01")})

    def test_tags(self):
        edit(self.docs["T-03"], "(covers: AC-02)", "\nOutside (covers: AC-02)")
        expected = {("tag-missing", "T-03 AC-02")}
        self.assertEqual(self.violations(), expected)
        edit(self.docs["T-03a"], "AC-02, ", "")
        edit(self.docs["T-02"], "Tokens work", "Tokens work (covers: AC-01)")
        self.assertEqual(self.violations(), expected | {("tag-missing", "T-03a AC-02"),
                                                       ("tag-unlisted", "T-02 AC-01")})

    def test_descriptions(self):
        self.docs["T-01"].unlink()
        (self.task / "T-03b-extra").mkdir()
        self.assertEqual(self.violations(), {("description-unresolved", "T-01"),
                                             ("description-unresolved", "T-03b")})

    def test_withdrawal(self):
        edit(self.plan, "AC-03 | T-02", "AC-03 | withdrawn — amendment")
        edit(self.docs["T-02"], "AC-03, ", "")
        expected = {("withdrawal-unrecorded", "AC-03")}
        self.assertEqual(self.violations(), expected)
        edit(self.state, "## Solution Design", "### Description Amendments\n- Amended: mention AC-03\n## Solution Design")
        self.assertEqual(self.violations(), expected)
        edit(self.state, "mention", "withdraw")
        self.result()
        edit(self.plan, "amendment | —", "amendment | T-01")
        self.assertEqual(self.violations(), {("cell-invalid", "## Coverage AC-03")})

    def test_deferral(self):
        self.spec.write_text(SPEC + "## Phase 1\n## Phase 2\n")
        edit(self.docs["T-02"], "AC-03, ", "")
        state = self.state.read_text()
        for active, later, assignment, valid in [(1, 2, True, True), (1, 2, False, False),
                                                  (1, 1, True, False), (1, 3, True, False),
                                                  (2, 1, True, False)]:
            self.plan.write_text(PLAN.replace("AC-03 | T-02", f"AC-03 | deferred — phase {later}"))
            note = f"- Defer AC-03 to phase {later} — roadmap assigns parsing later" if assignment else ""
            self.state.write_text(f"active_phase: {active}\n" + state.replace("- Offline tokens", note)
                                  + f"## Spec Phases\n- phase {active}: in-discovery — Core — task-f0\n"
                                    f"- phase {later}: deferred — Later — —\n")
            if valid:
                self.result()
            else:
                self.assertEqual(self.violations(), {("deferral-invalid", "AC-03")})

    def test_sources(self):
        head = "## Acceptance Criteria\n"
        withdrawn = "- [x] **AC-14** — Withdrawn\n- AC-15 (REQ-5) : withdrawn\n"
        ordinals = ["SPEC-1", "SPEC-2", "SPEC-3"]
        for spec, source, ids, notes in (
            (head + "1. First\n2) Second\n+ Third", "spec-ordinals", ordinals, []),
            (SPEC.replace("AC-02", ""), "spec-ordinals", ordinals, []),
            (SPEC.replace("AC-02", "AC-01"), "spec-ordinals", ordinals, ["duplicate-ids"]),
            (head + "Paragraph", "spec-ordinals", ["SPEC-1"], ["unstructured"]),
            ("## 12. Acceptance criteria\n* AC-01\n* AC-02", "spec-ids", IDS[:2], []),
            (head + withdrawn + "- AC-01 Active", "spec-ids", IDS[:1], []),
            (head + withdrawn, "none", [], []),
        ):
            self.spec.write_text(spec)
            data = self.result(status="fail")
            self.assertEqual(data["criteria"], dict(source=source, ids=ids, notes=notes, scope="whole"))
            if not ids:
                self.assertIn("criteria-absent", [v["code"] for v in data["violations"]])
        edit(self.state, "- Offline tokens", "- DC-1 Issue\n- DC-2 Exchange\n- See DC-3")
        for spec in ("~~~\n" + SPEC + "~~~", head + withdrawn):
            self.spec.write_text(spec)
            self.assertEqual(self.result(status="fail")["criteria"],
                             dict(source="derived", ids=["DC-1", "DC-2"], notes=[], scope="whole"))
        edit(self.state, "flow: full", "active_phase: 2")
        self.spec.write_text(head + "- AC-01\n## Phase 1\n" + SPEC + "### Phase 2\n" + head + "- AC-02\n- AC-03")
        self.assertEqual(self.result()["criteria"], dict(source="spec-ids", ids=IDS, notes=[], scope="phase 2"))

    def test_withdrawal_requires_requirement_references(self):
        self.spec.write_text(SPEC + "- AC-04 (account state) — Withdrawn accounts cannot sign in\n"
                             "- **AC-05** (REQ-01, REQ-02) — Withdrawn\n")
        data = self.result(status="fail")
        self.assertEqual(data["criteria"]["ids"], IDS + ["AC-04"])
        self.assertEqual([(v["code"], v["subject"]) for v in data["violations"]],
                         [("criterion-uncovered", "AC-04")])

    def test_shape(self):
        for old, new, code, subject in (
            ("T-01 | — |\n| AC-02", "T-01 and T-02 | — |\n| AC-02", "cell-invalid", "## Coverage AC-01"),
            ("## Coverage", "## Coverage\n## Coverage", "section-duplicate", "## Coverage"),
            ("Subtasks | Integration owner", "Leaves | Owner", "table-malformed", "## Coverage"),
        ):
            self.plan.write_text(PLAN.replace(old, new))
            self.assertIn((code, subject), self.violations())

    def test_legacy(self):
        self.task = self.root / ".ai/tasks/completed/task-007-harness-git-rails"
        spec = self.root / ".ai/specs/completed/007-harness-git-rails.md"
        spec.parent.mkdir()
        shutil.copy(ROOT / spec.relative_to(self.root), spec)
        shutil.copytree(ROOT / self.task.relative_to(self.root), self.task)
        issues = self.violations()
        for section in ("## Coverage", "## Interfaces", "### Boundary Alternatives"):
            self.assertIn(("section-missing", section), issues)
        self.assertIn(("economics-line-invalid", "## Decomposition Decisions"), issues)
        self.assertNotIn("criterion-uncovered", dict(issues))

    def test_quick(self):
        self.state.write_text("flow: quick\n")
        self.plan.unlink()
        data = self.result(status="not-applicable")
        self.assertIsNone(data["criteria"])
        self.assertIsNone(data["subtasks"])

    def test_offline(self):
        for path in (self.entry, self.engine):
            self.assertTrue(path.is_file(), path.name)
            for node in ast.walk(ast.parse(path.read_text())):
                if isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [node.module]
                else:
                    continue
                for name in names:
                    module = name.split(".")[0]
                    self.assertIn(module, sys.stdlib_module_names)
                    self.assertNotIn(module, {"subprocess", "socket", "urllib", "http", "ssl", "multiprocessing"})

    def test_read_only(self):
        before = snapshot(self.root)
        one, two = self.invoke(), self.invoke()
        self.assertEqual((one.returncode, two.returncode), (0, 0))
        self.assertEqual(one.stdout, two.stdout)
        self.assertEqual(snapshot(self.root), before)

    def test_errors(self):
        def error(prefix, *args):
            run = self.invoke(*args)
            self.assertEqual((run.returncode, run.stdout), (2, b""))
            self.assertRegex(run.stderr, prefix + rb": [^\r\n]+\n\Z")
            self.assertNotIn(b"private", run.stderr)

        error(b"invalid-arguments", "--private")
        error(b"invalid-arguments", "--task", "private")
        error(b"invalid-arguments", "--context-records", "private")
        self.plan.unlink()
        error(b"input-invalid")
        self.plan.write_bytes(b"private\xff")
        error(b"input-invalid")

    def test_runtime(self):
        self.assertTrue(self.entry.exists(), "missing verifier")
        ast.parse(self.entry.read_text(), feature_version=(3, 7))
        self.engine.write_text("raise RuntimeError('private')\n")
        program = ("import sys, runpy; sys.version_info=(3,10,0); "
                   "sys.argv=sys.argv[1:]; runpy.run_path(sys.argv[0], run_name='__main__')")
        old = subprocess.run([sys.executable, "-I", "-c", program, self.entry, "verify", "--task", self.task],
                             capture_output=True)
        self.assertEqual((old.returncode, old.stdout, old.stderr), (3, b"", b"unavailable: python\n"))
        run = self.invoke()
        self.assertEqual((run.returncode, run.stdout, run.stderr), (2, b"", b"internal-error: RuntimeError\n"))


if __name__ == "__main__":
    unittest.main()
