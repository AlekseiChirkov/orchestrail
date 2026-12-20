"""Standalone acceptance checks. Run with python3 -I scripts/check-decomposition.py."""

import ast
import hashlib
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


class Order(Fixture):
    ref = "interface:token-schema"
    conflict = ("shared-file-unordered", "src/app.py T-03a T-03b")

    def test_interface_owners(self):
        for owner, code in (("T-02", "owner-invalid"), ("T-03", "owner-invalid"),
                            ("—", "owner-missing"), ("T-07", "id-unresolved")):
            self.plan.write_text(PLAN.replace("INV-2 | T-03a", f"INV-2 | {owner}"))
            self.assertIn((code, owner if owner == "T-07" else self.ref), self.violations())
        self.plan.write_text(PLAN.replace("INV-2 | T-03a", "INV-2 | task"))
        self.result()
        edit(self.plan, "INV-2", "INV-3")
        self.assertIn(("owner-invalid", self.ref), self.violations())

    def test_interface_tags(self):
        edit(self.docs["T-01"], ", " + self.ref, "")
        edit(self.docs["T-03b"], "AC-02", "AC-02, " + self.ref)
        self.assertEqual(self.violations(), {("tag-missing", "T-01 " + self.ref),
                                             ("tag-unlisted", "T-03b " + self.ref)})
        start, end = PLAN.index("| Interface |"), PLAN.index("## Decomposition")
        self.plan.write_text(PLAN[:start] + "None\n" + PLAN[end:])
        self.assertEqual(self.violations(), {("tag-unlisted", key + " " + self.ref)
                                             for key in ("T-02", "T-03a", "T-03b")})

    def test_interface_shape(self):
        row = next(line for line in PLAN.splitlines() if line.startswith("| token-schema"))
        for old, new, name in (("token-schema", "Token_Schema", "Token_Schema"),
                               (row, row + "\n" + row, "token-schema"),
                               ("INV-2", "TBD", "token-schema")):
            self.plan.write_text(PLAN.replace(old, new))
            self.assertIn(("cell-invalid", "## Interfaces " + name), self.violations())
        self.plan.write_text(PLAN.replace("Consumers |", "Readers |"))
        self.assertEqual(self.violations(), {("table-malformed", "## Interfaces")})

    def test_contracts(self):
        option = "--allow-pending-interface-questions"
        for value, suffix in (("pending-design", "pending"), ("INV-3", "unknown"), ("pending:Q1", "pending")):
            self.plan.write_text(PLAN.replace("INV-2", value))
            self.assertEqual(self.violations(), {("interface-contract-" + suffix, self.ref)})
        state = self.state.read_text() + "## Open Questions (batch)\n"
        question = "- Q1: Token shape?\n"
        for count in (0, 2):
            self.state.write_text(state + question * count)
            self.assertEqual(self.violations(option), {("interface-question-unknown", self.ref)})
        self.state.write_text(state + question)
        edit(self.plan, "Q1 | T-03a", "Q1 | task")
        self.result(option)
        self.state.write_text(state.replace("### Acceptance Criteria", "- Token includes issuer\n### Acceptance Criteria"))
        edit(self.plan, "pending:Q1", "INV-3")
        self.result()
        edit(self.plan, "| token-schema", "| issuer | T-01 | T-02 | INV-3 | task |\n| token-schema")
        self.assertEqual({s for c, s in self.violations() if c == "interface-contract-shared"},
                         {self.ref, "interface:issuer"})

    def test_empty_duplicate_question(self):
        edit(self.plan, "INV-2", "pending:Q1")
        batch = self.state.read_text() + "## Open Questions (batch)\n"
        for questions in ("- Q1: Token shape?\n- Q1:\n", "- Q1:\n"):
            self.state.write_text(batch + questions)
            self.assertEqual(self.violations("--allow-pending-interface-questions"),
                             {("interface-question-unknown", self.ref)})

    def test_invalid_repository_name(self):
        name = "service one"
        (self.root / name).mkdir()
        self.state.write_text(self.state.read_text() + f"## Repositories\n- repo: {name} | base_branch: main\n")
        edit(self.plan, "| Status |", "| Status | Repo |")
        edit(self.plan, "|--------|", "|--------|------|")
        edit(self.plan, "| pending |", f"| pending | {name} |")
        leaves = self.docs.keys() - {"T-03"}
        for key in leaves:
            edit(self.docs[key], "## Context", f"## Context\n- working_dir: {self.root / name}")
        self.assertEqual(self.violations(), {("repository-unresolved", key) for key in leaves})

    def test_interface_order(self):
        edit(self.plan, "T-02 | leaf | T-01", "T-02 | leaf | —")
        self.assertIn(("interface-order-missing", self.ref + " T-02"), self.violations())
        for consumers in ("T-01, T-03a", "T-02, T-02", ""):
            self.plan.write_text(PLAN.replace("T-02, T-03a", consumers))
            self.assertIn(("interface-party-invalid", self.ref), self.violations())

    def test_dependencies(self):
        self.share_file()
        for prerequisite, code, subject in (("T-07", "id-unresolved", "T-07"),
                                            ("T-01 (schema)", "depends-on-malformed", "T-02"),
                                            ("T-01, T-01", "depends-on-malformed", "T-02"),
                                            ("T-03", "graph-cycle", "T-02 T-03 T-03a T-03b")):
            self.plan.write_text(PLAN.replace("T-02 | leaf | T-01", "T-02 | leaf | " + prerequisite))
            self.assertEqual(self.violations(), {(code, subject)})
        self.plan.write_text(PLAN.replace("T-01 | leaf | —", "T-01 | leaf | T-01")
                             .replace("T-03a | leaf | T-02", "T-03a | leaf | T-03"))
        self.assertEqual(self.violations(), {("graph-cycle", "T-01"), ("graph-cycle", "T-03 T-03a")})
        self.plan.write_text(PLAN.replace("\n\n## Coverage", "\n| T-04 | leaf | T-03 | pending |\n\n## Coverage")
                             .replace("T-03b | leaf | T-02", "T-03b | leaf | T-03a"))
        external = self.task / "T-04"
        external.mkdir()
        (external / "description.md").write_text("## Context\n- Exclusive resources: none\n")
        self.result()

    def test_membership(self):
        edit(self.state, "children: T-03a", "children: T-03, T-03a")
        self.assertIn(("composite-membership-invalid", "T-03"), self.violations())
        edit(self.state, "children: T-03, ", "children: ")
        edit(self.plan, "T-01 | leaf", "T-01 | composite")
        self.assertIn(("composite-membership-invalid", "T-01"), self.violations())
        edit(self.state, "## Subtask Progress", "## Subtask Progress\n[composite] T-01 | issue\n  children: T-03a")
        self.assertIn(("composite-membership-invalid", "T-03a"), self.violations())

    def share_file(self):
        for key in ("T-03a", "T-03b"):
            edit(self.docs[key], f"src/{key}.py", "src/app.py")

    def test_files(self):
        self.share_file()
        path = self.docs["T-03b"]
        doc = path.read_text()
        for value in ("src/app.py", "src/app.py, src/*", "./src//app.py",
                      "`src/old.py` -> `src/app.py`", "src/app.py -> src/new.py"):
            path.write_text(doc.replace("src/app.py", value))
            self.assertEqual(self.violations(), {self.conflict})
        path.write_text(doc.replace("src/app.py", "src/, src/*.py, ../src/app.py, src/App.py"))
        self.result()
        path.write_text(doc)
        edit(self.plan, "T-03b | leaf | T-02", "T-03b | leaf | T-02, T-03a")
        self.result()

    def test_repositories(self):
        self.share_file()
        for name in ("service", "client"):
            (self.root / name).mkdir()
        self.state.write_text(self.state.read_text() + "## Repositories\n"
                              "- repo: service | base_branch: main\n- repo: client | base_branch: main\n")
        edit(self.plan, "| Status |", "| Status | Repo |")
        edit(self.plan, "|--------|", "|--------|------|")
        edit(self.plan, "| pending |", "| pending | service |")
        edit(self.plan, "T-03b | leaf | T-02 | pending | service", "T-03b | leaf | T-02 | pending | client")
        for key in ("T-01", "T-02", "T-03a"):
            edit(self.docs[key], "## Context", f"## Context\nworking_dir: {self.root / 'service'}")
        path = self.docs["T-03b"]
        doc = path.read_text()
        route = "working_dir: ../../../../../client\n"
        for field in ("", route * 2, "working_dir: missing\n", f"working_dir: {self.root / 'service'}\n"):
            path.write_text(doc.replace("## Context\n", "## Context\n" + field))
            self.assertEqual(self.violations(), {("repository-unresolved", "T-03b")})
        path.write_text(doc.replace("## Context\n", "## Context\n" + route))
        self.result()
        edit(self.plan, "| client |", "| undeclared |")
        self.assertEqual(self.violations(), {("repository-unresolved", "T-03b")})

    def test_fixes(self):
        self.share_file()
        path = self.docs["T-03b"]
        folder = path.parent.rename(self.task / "T-03b-fix-token")
        path = folder / "description.md"
        self.assertEqual(self.violations(), {self.conflict})
        line = "- Integration fix for: T-03"
        doc = path.read_text()
        for field in (line + "\n" + line, "- Integration fix for: T-01"):
            path.write_text(doc.replace("- Exclusive resources: none", field))
            self.assertIn(("fix-origin-invalid", "T-03b"), self.violations())
        path.write_text(doc.replace("- Exclusive resources: none", line))
        self.result()
        edit(self.plan, "\n\n## Coverage", "\n| T-01-fix-parser | leaf | — | pending |\n\n## Coverage")
        fix = self.task / "T-01-fix-parser"
        fix.mkdir()
        (fix / "description.md").write_text("## Scope\n- Target files: src/app.py\n")
        self.result()
        edit(self.plan, "T-01-fix-parser | leaf | —", "T-01-fix-parser | leaf | T-07")
        self.assertEqual(self.violations(), {("id-unresolved", "T-07")})

    def test_resources(self):
        path = self.docs["T-02"]
        doc = path.read_text()
        line = "- Exclusive resources: "
        for value in ("", line + "none\n" + line + "none", line + "none, port 8080",
                      line + "api, api", line + "api,"):
            path.write_text(doc.replace(line + "none", value))
            self.assertEqual(self.violations(), {("resources-line-invalid", "T-02")})
        path.write_text(doc.replace(line + "none", line + "port 8080"))
        self.result()


class Boundaries(Fixture):
    heading = "### Boundary Alternatives"
    decisions = "## Decomposition Decisions"
    marker = "economics: structural-only"
    prefix, body = PLAN.split(heading)
    header, row = body.split("| B-1", 1)
    row = "| B-1" + row

    def test_codes(self):
        self.result()
        groups = {
            ("merge", "chosen"): "one-result compatible-files context-fits no-intermediate-gate compatible-risk",
            ("merge", "rejected"): "separate-results leaf-health incompatible-files context-too-wide "
                                   "intermediate-gate incompatible-risk architectural-boundary",
            ("split", "chosen"): "separate-acceptance architectural-boundary incompatible-conditions "
                                 "context-too-wide contended-interface uncertainty",
            ("split", "rejected"): "one-result no-independent-verification leaf-health below-minimum-steps",
        }
        valid, invalid = [], []
        for (kind, outcome), words in groups.items():
            codes = words.split()
            valid.append((kind, outcome, ", ".join(reversed(codes))))
            if (kind, outcome) == ("merge", "chosen"):
                invalid.extend((kind, outcome, ", ".join(c for c in codes if c != missing))
                               for missing in codes)
            else:
                valid.extend((kind, outcome, code) for code in codes)
            invalid.extend((kind, outcome, value) for value in
                           ("", "cheaper-model", words.replace(" ", ", ") + ", cheaper-model", codes[0] + ","))
        for cases in (valid, invalid):
            rows = "".join(f"| B-{n} | {kind} | reader and parser | {outcome} | {codes} | shared parser |\n"
                           for n, (kind, outcome, codes) in enumerate(cases, 1))
            self.plan.write_text(PLAN.replace(self.row, rows))
            if cases is valid:
                self.result()
            else:
                self.assertEqual(self.violations(), {("boundary-row-invalid", f"B-{n}")
                                                     for n in range(1, len(cases) + 1)})

    def test_cells(self):
        for old, new in (("B-1", "B-x"), ("B-1", ""), ("merge", "join"), ("chosen", "pending"),
                         ("reader + parser → T-02", ""), ("shared parser", ""), (self.row, self.row * 2)):
            self.plan.write_text(PLAN.replace(old, new))
            key = (new or "body") if old == "B-1" else "B-1"
            self.assertEqual(self.violations(), {("cell-invalid", f"{self.heading} {key}")})

    def test_body(self):
        self.plan.write_text(self.prefix + self.heading + "\nNone — single module\n")
        self.result()
        for body in ("", "None", "None — ", "None — reason\nextra", "extra" + self.body, self.body + "extra"):
            self.plan.write_text(self.prefix + self.heading + "\n" + body)
            self.assertEqual(self.violations(), {("boundary-row-invalid", self.heading)})

    def test_table(self):
        for change in (self.body.replace("Alternative", "Decision"), self.body.replace(" | chosen", "")):
            self.plan.write_text(PLAN.replace(self.body, change))
            self.assertEqual(self.violations(), {("table-malformed", self.heading)})

    def test_economics(self):
        for value in ("", "economics: calibrated", self.marker + "\n" + self.marker,
                      self.marker + "\neconomics: calibrated", "summary\n" + self.marker):
            self.plan.write_text(PLAN.replace(self.marker, value))
            self.assertEqual(self.violations(), {("economics-line-invalid", self.decisions)})
        self.plan.write_text(PLAN.replace(self.marker, "").replace(self.heading, self.marker + "\n" + self.heading))
        self.assertEqual(self.violations(), {("economics-line-invalid", self.decisions)})

    def test_suppression(self):
        invalid = PLAN.replace(", compatible-risk", "")
        for plan, code, subject in (
            (invalid.replace(self.decisions, "## Other"), "section-missing", self.decisions),
            (invalid + self.heading, "section-duplicate", self.heading),
            (invalid.replace("merge", "other"), "cell-invalid", self.heading + " B-1"),
            (invalid + "| incomplete |", "table-malformed", self.heading),
        ):
            self.plan.write_text(plan)
            self.assertEqual(self.violations(), {(code, subject)})
        self.plan.write_text(invalid.replace("shared parser", "").replace(self.marker, ""))
        self.assertEqual(self.violations(), {("cell-invalid", self.heading + " B-1"),
                                             ("boundary-row-invalid", "B-1"),
                                             ("economics-line-invalid", self.decisions)})


class Overhead(Fixture):
    def setUp(self):
        super().setUp()
        self.summary = self.root / "summary"
        self.records = self.root / "records"
        self.store = self.task / "verification/reviews"
        self.controller = dict(schema_version=1, kind="checkpoint_summary", task_id=self.task.name,
                               leaves={"T-01": dict(attempts=dict(implementer=1, validator=1), events={})})
        self.summary.write_text(json.dumps(self.controller))
        self.digests = ["sha256:" + char * 64 for char in "ab"]

    def report(self, *args):
        run = self.invoke(*args, command="overhead")
        self.assertEqual((run.returncode, run.stderr), (0, b""))
        self.assertNotIn(b"PRIVATE", run.stdout)
        self.assertNotIn(b"complexity", run.stdout)
        data = json.loads(run.stdout)
        self.assertEqual(run.stdout, (json.dumps(data, ensure_ascii=False, sort_keys=True,
                                                  separators=(",", ":")) + "\n").encode())
        return data

    def gap(self, field, reason, *args):
        data = self.report(*args)
        self.assertIn(dict(subject="T-01", field=field, reason=reason), data["unavailable"])
        first = data["leaves"][0]
        if field == "packets.bytes":
            self.assertEqual(first["packets"], dict(count=2, bytes=None))
        else:
            self.assertIsNone(first[field])

    def review(self, key, seq, scope, *actions):
        path = self.store / key / f"{seq}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(dict(schema_version=1, kind="review_record", scope_key=key,
                                        scope=scope, checks=[dict(action=a) for a in actions])))
        return path

    def packets(self, *digests):
        notes = ("PRIVATE; context-packet: implementer " + digests[0] +
                 "\n         context-packet: implementer successor " + digests[1] + " — resume")
        self.state.write_text(self.state.read_text().replace("notes: none", "notes: " + notes, 1))

    def record(self, digest, size=1, verdict="fresh"):
        return json.dumps(dict(schema_version=1, kind="role-packet", command="verify", status="ok",
                               verdict=verdict, digest=digest, path="PRIVATE",
                               parts=dict(stable=dict(bytes=size), contract=dict(bytes=2), view=dict(bytes=0)))) + "\n"

    def test_report(self):
        self.packets(*self.digests)
        self.records.write_text("\n" + self.record(self.digests[0]) + self.record(self.digests[1], 7))
        self.review("T-01", 1, "full-leaf", "executed", "executed")
        self.review("T-01", 2, "finding-led", "reused", "executed")
        self.review("T-03", 1, "full-integration")
        self.state.write_text(self.state.read_text() + """## Repair Episodes
- T-01.E1 | opened | PRIVATE
- T-01.E1.A1 | reserved | slot local | PRIVATE
- T-01.E1.A1 | cancelled | PRIVATE
- T-01.E1 | closed | PRIVATE
- T-01.E0 | opened | PRIVATE
- T-01xE1.A2 | reserved | slot escalated | PRIVATE
- T-01.E1.A3 | reserved | slot escalated |PRIVATE
## Other
- T-01.E2 | opened | PRIVATE
""")
        self.spec.unlink()
        before = snapshot(self.root)
        args = ("--controller-summary", self.summary, "--context-records", self.records)
        data = self.report(*args)
        self.assertEqual(data, self.report(*args))
        self.assertEqual(before, snapshot(self.root))
        self.assertEqual(data["sources"], [dict(input=name, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
                                           for name, path in (("context-records", self.records),
                                                              ("controller-summary", self.summary))])
        self.assertEqual(data["leaves"][0], dict(
            id="T-01", composite=None, atomic_validation="not-started", attempts=dict(implementer=1, validator=1),
            packets=dict(count=2, bytes=dict(stable=8, contract=4, view=0)),
            reviews=dict(records=2, scopes={"full-leaf": 1, "finding-led": 1}, checks_executed=3, checks_reused=1),
            repairs=dict(episodes=1, attempts=dict(local=1, escalated=0), closed=1)))
        self.assertEqual(data["leaves"][1]["repairs"], dict(episodes=0, attempts=dict(local=0, escalated=0), closed=0))
        self.assertEqual(data["composites"], [dict(id="T-03", reviews=dict(
            records=1, scopes={"full-integration": 1}, checks_executed=0, checks_reused=0))])
        self.assertEqual(data["not_reported"], ["cost", "tokens", "tool_output_bytes"])

    def test_repair_prefix_requires_space_before_empty_payload(self):
        ledger = self.state.read_text() + "## Repair Episodes\n"
        for leaf, suffix in (("T-01", " "), ("T-02", "")):
            prefix = f"- {leaf}.E1"
            for event in (" | opened |", ".A1 | reserved | slot local |",
                          ".A2 | reserved | slot escalated |", " | closed |"):
                ledger += prefix + event + suffix + "\n"
        self.state.write_text(ledger)
        leaves = self.report()["leaves"]
        self.assertEqual([leaf["repairs"] for leaf in leaves[:2]], [
            dict(episodes=1, attempts=dict(local=1, escalated=1), closed=1),
            dict(episodes=0, attempts=dict(local=0, escalated=0), closed=0),
        ])

    def test_absent(self):
        reasons = dict(attempts="controller-summary-absent", packets="no-packet-entries",
                       repairs="no-repair-ledger", reviews="no-records")
        leaves = [dict(id=k, composite="T-03" if len(k) > 4 else None, atomic_validation="not-started",
                       **dict.fromkeys(reasons)) for k in TAGS if k != "T-03"]
        gaps = [dict(subject=k, field=f, reason=r) for k in TAGS for f, r in reasons.items()
                if k != "T-03" or f == "reviews"]
        self.assertEqual(self.report(), dict(schema_version=1, kind="decomposition_overhead", sources=[],
                         subtasks=dict(leaves=4, composites=1), leaves=leaves, composites=[dict(id="T-03", reviews=None)],
                         unavailable=gaps, not_reported=["cost", "tokens", "tool_output_bytes"]))

    def test_status(self):
        original = self.state.read_text()
        status = " | atomic-validation: not-started"
        for value in ("", status * 2, " | atomic-validation: PRIVATE"):
            self.state.write_text(original.replace(status, value, 1))
            self.gap("atomic_validation", "no-validation-status")

    def test_packets(self):
        a, b = self.digests
        self.packets(a, b)
        args = ("--context-records", self.records)
        self.gap("packets.bytes", "context-records-absent")
        self.records.write_text(self.record(a) + self.record(b, True) + self.record(b, verdict="stale"))
        self.gap("packets.bytes", "context-record-missing", *args)
        self.records.write_text(self.record(a) + self.record(a, 9))
        self.gap("packets.bytes", "context-record-conflict", *args)
        edit(self.state, b, a)
        self.records.write_text(self.record(a) * 2)
        self.assertEqual(self.report(*args)["leaves"][0]["packets"],
                         dict(count=2, bytes=dict(stable=2, contract=4, view=0)))

    def test_attempts(self):
        args = ("--controller-summary", self.summary)
        for value in (True, -1, 1.5, None, "PRIVATE"):
            self.controller["leaves"]["T-01"]["attempts"]["validator"] = value
            self.summary.write_text(json.dumps(self.controller))
            self.gap("attempts", "summary-attempts-invalid", *args)
        self.controller["leaves"].clear()
        self.summary.write_text(json.dumps(self.controller))
        self.gap("attempts", "not-in-summary", *args)

    def test_reviews(self):
        self.review("T-01", 1, "full-leaf")
        self.review("T-01", 10, "full-task")
        path = self.review("T-01", 2, "full-integration")
        (path.parent / "01.json").write_text("PRIVATE")
        for raw in (path.read_text(), "PRIVATE", path.read_text().replace("T-01", "T-02"),
                    self.review("T-01", 2, "full-leaf", "PRIVATE").read_text()):
            path.write_text(raw)
            self.gap("reviews", "review-record-invalid:2.json")
        path.unlink()
        self.gap("reviews", "review-record-invalid:10.json")

    def test_links(self):
        path = self.review("T-01", 1, "full-leaf")
        for link in (path, path.parent, self.store, self.store.parent):
            target = link.rename(self.root / "PRIVATE")
            link.symlink_to(target)
            self.gap("reviews", "review-record-invalid:1.json" if link == path else "reviews-unreadable")
            link.unlink()
            target.rename(link)

    def test_errors(self):
        def reject(reason, *args):
            run = self.invoke(*args, command="overhead")
            self.assertEqual((run.returncode, run.stdout), (2, b""))
            self.assertRegex(run.stderr.decode(), "^" + reason + ": [^\\n]+\\n$")
            self.assertNotIn(b"PRIVATE", run.stderr)

        option = "--controller-summary"
        for changes in (dict(task_id="PRIVATE"), dict(leaves={"T-09": {}}), dict(leaves={"T-03": {}})):
            self.summary.write_text(json.dumps(dict(self.controller, **changes)))
            reject("summary-mismatch", option, self.summary)
        reject("invalid-arguments", option, self.summary, option, self.summary)
        reject("invalid-arguments", "--allow-pending-interface-questions")
        for raw in (b"PRIVATE", b"[]", b"{}\n[]", b"\xff", b'{"a":NaN}', b'{"a":1,"a":2}'):
            self.summary.write_bytes(raw)
            for flag in (option, "--context-records"):
                reject("input-invalid", flag, self.summary)
        reject("input-invalid", "--context-records", self.records)
        edit(self.state, "children: T-03a", "children: T-09")
        reject("input-invalid")
        edit(self.state, "children: T-09", "children: T-03a")
        self.plan.write_text("PRIVATE")
        reject("input-invalid")



class Instructions(unittest.TestCase):
    coverage = "contract-decomposition-coverage → ## Coverage and Interfaces"
    boundaries = "protocol-decomposition-boundaries → ## Structural boundaries"
    topology = "contract-decomposition-topology → ## Sequential plan order"
    verify = "protocol-decomposition-verification → ## Verify a decomposition"

    def section(self, citation):
        name, heading = citation.split(" → ")
        path = ROOT / "rules" / (name + ".md")
        self.assertTrue(path.is_file(), citation)
        lines = path.read_text().splitlines()
        self.assertEqual(lines.count(heading), 1, citation)
        return "\n".join(lines[lines.index(heading) + 1:]).split("\n## ")[0]

    def workflow(self, name):
        return (ROOT / "workflows" / (name + ".md")).read_text()

    def require(self, text, *terms):
        for term in terms:
            self.assertIn(term, " ".join(text.split()))

    def test_boundaries(self):
        rule = self.section(self.boundaries)
        self.require(rule, "economics: structural-only", "cost, token, probability and duration estimates",
                     "plans and descriptions", "Never split solely for a cheaper model")
        self.require(self.section("contract-subtask-decomposition → ## Decomposition Rules"), self.boundaries)
        readers = [self.workflow("discovery-" + step) for step in ("decompose", "design")]
        for text in readers + [(ROOT / "scripts" / file).read_text()
                               for file in ("decomposition.py", "decomposition_engine.py")]:
            for term in ("effort-input", "quality_floor"):
                self.assertNotIn(term, text)
        for code in ("compatible-files", "no-intermediate-gate", "compatible-risk"):
            self.assertEqual(sum(text.replace("incompatible-", "").count(code)
                                 for text in [rule, *readers, self.section(self.coverage),
                                              self.section(self.topology), self.section(self.verify)]), 1)

    def test_order(self):
        self.require(self.section(self.topology),
                     "Express each named shared-file or interface ordering constraint as a `Depends On` edge.",
                     "integration order alone", "no sibling edge")
        self.require(self.workflow("discovery-decompose"), self.topology,
                     "solely from cross-repository", "Do not claim unsupported parallel execution.")
        self.require(self.workflow("composite-validation"), self.topology,
                     "- Integration fix for: <composite ID>", "delta")

    def test_writers(self):
        protected = self.section("contract-spec-phases → ## Multi-Phase Spec Rules")
        self.require(protected.split("**`plan.md`:**")[1].split("**")[0],
                     "## Coverage", "## Interfaces", "### Boundary Alternatives", "economics:")
        self.require(self.section(self.coverage), "| Criterion | Subtasks | Integration owner |",
                     "| Interface | Producer | Consumers | Contract | Integration owner |")
        self.require(self.workflow("discovery-analyze"), "DC-<n>", self.coverage)
        self.require(self.workflow("discovery-decompose"), self.coverage, self.boundaries,
                     "## Coverage", "## Interfaces", "None", "pending-design", "### Boundary Alternatives")
        template = (ROOT / "templates/subtask-description.md").read_text()
        self.require(template.split("## Context")[1].split("## ")[0], "- Exclusive resources: none")
        self.require(template.split("## Acceptance Criteria")[1].split("## ")[0], "(covers: AC-", "interface:")

    def execution_gate(self, name, step=""):
        header = self.workflow(name).split("\n---\n", 1)[0]
        mandatory = header.split("\n  mandatory:\n", 1)[1].split("\n  conditional:", 1)[0]
        self.assertIn("    - path: rules/contract-execution-control.md", mandatory.splitlines())
        control = self.section("contract-execution-control → ## Execution control")
        route = f"`/{name}`{step}"
        paragraphs = [p for p in control.split("\n\n") if p.startswith(route)]
        self.assertEqual(len(paragraphs), 1, route)
        self.require(paragraphs[0], "load", self.verify + " → ### Pre-branch gate")
        return paragraphs[0]

    def test_reconcile(self):
        self.require(self.workflow("discovery-design"), self.coverage, "one invariant per",
                     "pending:Q<n>", "one matching question", "`task`")
        self.require(self.section(self.verify), "(source: user)", "(source: delivery <receipt>)",
                     "- Interface <name> (Q<n>) — <agreed shape>", "verbatim", "before clearing",
                     "before writing or replaying", "Interfaces row order")
        for step in (0, 1):
            with self.subTest(step=step):
                self.require(self.execution_gate("spec-run", f" Step {step}"),
                             "empty batch", "strict", "before any branch or execution worker")

    def test_initial_gate(self):
        self.require(self.section(self.verify), "### Pre-branch gate", "legacy", "## Coverage",
                     "## Interfaces", "### Boundary Alternatives", "economics:", "any", "strict",
                     "branch checkpoint", "empty batch")
        self.require(self.execution_gate("execution-execute"),
                     "standalone", "strict", "before any branch or execution worker",
                     "Do not answer questions or reconcile")

    def test_finalization(self):
        finalize = self.workflow("discovery-finalize")
        self.require(finalize.split("Run the task artifact validator")[1].split("Run `/compress-state")[0],
                     self.verify)
        rule = self.section(self.verify)
        self.require(rule, 'python3 -I "$ORCHESTRAIL_HOME/scripts/decomposition.py" verify --task',
                     "--allow-pending-interface-questions", "pre-batch", "Exit 1", "Exit 2", "Exit 3", "manual")
        for name in ("discovery-analyze", "discovery-decompose", "discovery-design",
                     "discovery-finalize", "spec-run", "execution-execute"):
            for line in self.workflow(name).splitlines():
                if "decomposition.py" in line:
                    self.assertIn("verify", line)
        owners = {
            "analyze": "criteria-absent",
            "design": "interface-contract-pending interface-contract-unknown interface-question-unknown interface-contract-shared",
            "decompose": """section-missing table-malformed criterion-uncovered criterion-unknown
                criterion-duplicate-row withdrawal-unrecorded deferral-invalid tag-missing tag-unlisted
                owner-missing owner-invalid interface-party-invalid interface-order-missing
                shared-file-unordered id-unresolved depends-on-malformed graph-cycle
                composite-membership-invalid repository-unresolved description-unresolved
                resources-line-invalid boundary-row-invalid economics-line-invalid cell-invalid section-duplicate""",
        }
        for step, codes in owners.items():
            self.require(rule.split("/discovery-" + step)[1].split("\n\n")[0], *codes.split())
        self.require(rule.split("/composite-validation")[1].split("\n\n")[0], "fix-origin-invalid")

    def test_started(self):
        heading = "### Started-record preservation"
        rule = self.section(self.verify)
        self.assertEqual(rule.splitlines().count(heading), 1)
        self.require(rule.split(heading)[1].split("\n### ")[0], "Status", "progress block", "not-started",
                     "Coverage", "Interfaces", "covers tags", "resource declaration",
                     "invariant text and ordinal", "before writing", "reconciliation blocker")
        for name in ("discovery-decompose", "discovery-design"):
            self.require(self.workflow(name), self.verify + " → " + heading)
        for step in (0, 1):
            with self.subTest(step=step):
                self.require(self.execution_gate("spec-run", f" Step {step}"),
                             self.verify + " → " + heading, "before any reconciliation write")


class Guidance(unittest.TestCase):
    def test_vocabulary(self):
        domain = (ROOT / ".ai/principles/domain.md").read_text()
        rows = domain.partition("## Vocabulary\n")[2].partition("\n## ")[0].splitlines()
        for term in ("Spec criterion", "Coverage", "Covers tag", "Integration owner",
                     "Interface contract", "Boundary alternative"):
            with self.subTest(term=term):
                prefix = f"| **{term}** |"
                self.assertTrue(any(row.startswith(prefix) and row[len(prefix):].strip(" |")
                                    for row in rows), prefix)

    def test_decision(self):
        directory = ROOT / ".ai/adr"
        index = (directory / "index.md").read_text()
        records = [[cell.strip() for cell in row.strip("|").split("|")]
                   for row in index.splitlines() if row.startswith("|")]
        decisions = [row for row in records if len(row) == 5 and "decomposition" in row[1].lower()]
        self.assertTrue(decisions, "Missing decomposition decision")
        for number, title, status, date, link in decisions:
            with self.subTest(title=title):
                self.assertRegex(link, r"^\[[^\]]+\]\(\d+-[a-z0-9-]+\.md\)$")
                path = directory / link.split("(")[1][:-1]
                self.assertTrue(path.is_file(), path)
                self.assertEqual(status, "Accepted")
                self.assertRegex(path.read_text(), r"(?m)^## Status\s+Accepted$")

    def test_reference(self):
        architecture = (ROOT / ".ai/memory/architecture.md").read_text()
        surface = architecture.partition("## Contract surface")[2].partition("\n## ")[0]
        for name, text in (("Contract surface", surface), ("Scripts", (ROOT / "scripts/README.md").read_text())):
            with self.subTest(name=name):
                self.assertTrue("scripts/decomposition.py" in text, name)

    def test_usage(self):
        usage = (ROOT / "docs/USAGE.md").read_text()
        for token in ("decomposition.py overhead", "--controller-summary", "--context-records",
                      "controller-step.py summary", "context-pack.sh verify --packet"):
            self.assertTrue(token in usage, token)

    def test_policy(self):
        sections = (ROOT / "docs/USAGE.md").read_text().split("\n## ")
        self.assertTrue(any("decomposition.py overhead" in section and "GOLDEN-RUNS.md" in section
                            and "strategy_details" in section and "promote" in section
                            for section in sections), "Missing golden-run policy comparison guidance")


if __name__ == "__main__":
    unittest.main()
