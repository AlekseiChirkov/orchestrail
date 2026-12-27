#!/usr/bin/env python3
"""Exercise behavioral review through the session on disposable deliveries."""

import hashlib
import os
from pathlib import Path
import runpy
import signal
import subprocess
import sys
import unittest
from unittest.mock import patch

from delivery_state import Blocked
from testing_evidence import artifact, retain, parse_native

fixture = runpy.run_path(str(Path(__file__).with_name("check-testing-methods.py")))
NOTE = fixture["NOTE"]
PRESERVED = dict(NOTE, behavior="preserved")
CASE = "test_view::test_title[en]"
OLD = "test_view::test_title[fr]"
FAIL = '<failure message="assert title == label">assert title == label</failure>'
# Ends the process right after it created the first file for the evidence.
KILLED_WRITER = """
import os, signal, sys
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0, sys.argv[1])
from testing_evidence import retain
create = os.open
def end(path, flags, *rest, **options):
    descriptor = create(path, flags, *rest, **options)
    if flags & os.O_CREAT:
        os.kill(os.getpid(), signal.SIGKILL)
    return descriptor
os.open = end
retain(SimpleNamespace(directory=Path(sys.argv[2])), sys.stdin.read())
"""


def report(rows):
    cases = "".join(f'<testcase classname="test_view" name="{name.split("::")[1]}">{body}</testcase>'
                    for name, body in rows)
    failures = cases.count("<failure")
    return (f'<testsuites><testsuite name="pytest" tests="{len(rows)}" errors="0" '
            f'failures="{failures}" skipped="0">{cases}</testsuite></testsuites>')


class EvidenceTests(unittest.TestCase):
    def invoke(self, op, **fields):
        request = dict(action="testing-evidence", leaf="title", decision_digest=self.plan["digest"], op=op)
        return fixture["dispatch"](self.method.controller, request | fields)

    def setup_plan(self, row=NOTE, mixed=False, shared=False, defer=False):
        method = self.method = fixture["MethodTests"]()
        self.addCleanup(method.doCleanups)
        method.start(False)
        critical = row.get("critical")
        method.assess(triggers=["data-loss"] if critical else [])
        if critical:
            method.assess(True, triggers=["data-loss"])
        method.call("select")
        guarantees = {"display": row}
        if mixed:
            guarantees["translation"] = PRESERVED
        if shared:
            guarantees["caption"] = dict(row, outcome="label visible")
        self.plan = method.call("plan", guarantees=guarantees)
        repo = self.repo = method.project.repo
        self.test = repo.write("test_view.py", "def test_title(title, label):\n    assert title == label\n")
        repo.write("labels", "expected")
        self.commit("labels", repo.spec)
        self.baseline = repo.git("rev-parse", "HEAD")
        self.commit("test_view.py")
        self.inputs = dict(root=str(repo.root), argv=[sys.executable, "-m", "pytest", "test_view.py"],
                           cwd=".", environment={"LANG": "C"}, tests=["test_view.py"], fixtures=["labels"])
        self.cases = {"display": {CASE: "assert title == label"}}
        if mixed:
            self.cases["translation"] = {OLD: "assert title == label"}
        if shared:
            self.cases["caption"] = self.cases["display"].copy()
        if defer:
            return
        try:
            self.invoke("designate", implementer="builder", baseline=self.baseline, cases={} if row["behavior"] == "n-a"
                        else self.cases, **self.inputs)
        except Blocked as error:
            self.fail(str(error))

    def commit(self, *paths):
        self.repo.git("add", "--", *paths)
        self.repo.git("commit", "-qm", "Update title checks")

    def begin(self, phase="red", **changes):
        return self.invoke("begin", phase=phase, **(self.inputs | changes))["invocation"]

    def finish(self, invocation, rows, **changes):
        fields = dict(invocation=invocation, native=report(rows), complete=True,
                      exit_code=int(any(body for _, body in rows)), **self.inputs)
        return self.invoke("finish", **(fields | changes))["digest"]

    def review(self, digest, **changes):
        fields = dict(digest=digest, actor=self.method.reviewer, qualified=True, verdict="accept",
                      reasons={name: "inspected assertion and native result" for name in self.cases})
        return self.invoke("review", **(fields | changes))

    def observe(self, phase, rows, **changes):
        self.review(self.finish(self.begin(phase, **changes), rows, **changes))

    def green(self):
        self.invoke("continue", **self.inputs)
        self.repo.write("view.py", "title = 'expected'\n")
        self.commit("view.py")

    def test_red(self):
        self.setup_plan(mixed=True)
        with self.assertRaises(Blocked):
            self.begin("validation")
        self.observe("red", [(CASE, FAIL), (OLD, "")])
        self.green()
        self.observe("validation", [(CASE, ""), (OLD, "")])
        accepted = self.invoke("accept")
        self.assertEqual(set(accepted["guarantees"]), {"display", "translation"})
        self.assertEqual(accepted["tree"], self.repo.git("rev-parse", "HEAD^{tree}"))

    def test_wrong_failure(self):
        self.setup_plan(mixed=True)
        for rows in ([(CASE, ""), (OLD, "")], [(CASE, FAIL), (OLD, FAIL)],
                     [(CASE, FAIL.replace("title", "fixture")), (OLD, "")]):
            with self.subTest(rows=rows), self.assertRaises(Blocked):
                self.observe("red", rows)
                self.invoke("continue", **self.inputs)

    def test_nested_failure(self):
        from testing_evidence import parse_native

        body = """<failure message="AssertionError: fixture unavailable">
&gt;       assert title() == label
test_view.py:8:
&gt;       raise AssertionError("fixture unavailable")
E       AssertionError: fixture unavailable

helper.py:3: AssertionError</failure>"""
        with self.assertRaises(Blocked):
            parse_native(report([(CASE, body)]), 1)

    def linked_roots(self):
        from tempfile import TemporaryDirectory

        directory = Path(self.enterContext(TemporaryDirectory())).resolve()
        linked, foreign = directory / "linked", directory / "foreign"
        self.repo.git("worktree", "add", "--detach", str(linked), "HEAD")
        self.repo.git("clone", "-q", "--local", str(self.repo.root), str(foreign))
        self.repo.write("labels", "local changes")
        self.repo.write(".git/info/exclude", "private.data\n")
        self.repo.write("private.data", "local only")
        self.addCleanup(self.assert_primary_intact)
        return str(linked), str(foreign)

    def assert_primary_intact(self):
        self.assertEqual((self.repo.root / "labels").read_text(), "local changes")
        self.assertEqual((self.repo.root / "private.data").read_text(), "local only")

    def test_linked_red(self):
        self.setup_plan(defer=True)
        linked, foreign = self.linked_roots()
        designation = dict(self.inputs, implementer="builder", baseline=self.baseline, cases=self.cases)
        with self.assertRaises(Blocked):
            self.invoke("designate", **dict(designation, root=foreign))
        self.inputs["root"] = linked
        try:
            self.invoke("designate", **dict(designation, root=linked))
        except Blocked as error:
            self.fail(str(error))
        self.observe("red", [(CASE, FAIL)])
        self.invoke("continue", **self.inputs)
        with self.assertRaises(Blocked):
            self.invoke("continue", **dict(self.inputs, root=foreign))
        self.repo.git("-C", linked, "commit", "--allow-empty", "-qm", "Advance checkout")
        with self.assertRaises(Blocked):
            self.invoke("continue", **self.inputs)

    def test_linked_manual(self):
        self.setup_plan(dict(NOTE, behavior="n-a"))
        linked, foreign = self.linked_roots()
        observation = dict(justification="Heading spelling only, no executable checks",
                           observation="Inspected the rendered heading")
        with self.assertRaises(Blocked):
            self.invoke("manual", root=foreign, **observation)
        try:
            result = self.invoke("manual", root=linked, **observation)
        except Blocked as error:
            self.fail(str(error))
        self.review(result["digest"])
        self.assertEqual(self.invoke("accept")["tree"], self.repo.git("-C", linked, "rev-parse", "HEAD^{tree}"))

    def test_drift(self):
        self.setup_plan()
        self.observe("red", [(CASE, FAIL)])
        self.invoke("continue", **self.inputs)
        for path in (self.test, self.repo.root / "labels"):
            original = path.read_bytes()
            path.write_bytes(original + b" ")
            with self.assertRaises(Blocked):
                self.invoke("continue", **self.inputs)
            path.write_bytes(original)
        self.repo.write("view.py", "title = 'premature'\n")
        self.commit("view.py")
        with self.assertRaises(Blocked):
            self.invoke("continue", **self.inputs)

    def test_reopen_requires_new_validation(self):
        self.setup_plan()
        self.observe("red", [(CASE, FAIL)])
        self.green()
        self.observe("validation", [(CASE, "")])
        self.invoke("accept")
        self.repo.write("view.py", "title = 'updated'\n")
        self.commit("view.py")
        self.invoke("reopen", root=str(self.repo.root), head=self.repo.git("rev-parse", "HEAD"),
                    reason="repair", implementer="replacement")
        with self.assertRaises(Blocked):
            self.invoke("accept")
        self.observe("validation", [(CASE, "")])
        self.invoke("accept")

    def test_vitest_session(self):
        self.setup_plan(defer=True)
        self.baseline = self.repo.git("rev-parse", "HEAD")
        self.repo.write("one.test.js", "expect(1).toBe(2)")
        self.repo.write("two.test.js", "expect(1).toBe(1)")
        self.repo.write("package-lock.json", "{}")
        self.commit("one.test.js", "two.test.js", "package-lock.json")
        self.inputs.update(report="vitest-junit", lockfile="package-lock.json",
                           tests=["one.test.js", "two.test.js"], fixtures=["labels", "package-lock.json"])
        self.invoke("designate", implementer="builder", baseline=self.baseline,
                    cases={"display": {"one.test.js::one": "expect(1).toBe(2)"}}, **self.inputs)
        data = Path(__file__).resolve().parents[1] / "tests/fixtures/testing-methods"
        self.review(self.finish(self.begin(), [], native=(data / "vitest.xml").read_text(), exit_code=1))
        self.invoke("continue", **self.inputs)

    def test_captured_reports(self):
        data = Path(__file__).resolve().parents[1] / "tests/fixtures/testing-methods"
        native = (data / "pytest.xml").read_text()
        self.assertEqual(list(parse_native(native, 1).values()), [
            "with pytest.raises(ValueError):", "with pytest.raises(ValueError,match='bad'):",
            "assert False", "self.assertEqual(1,2)"])
        vitest = (data / "vitest.xml").read_text()
        sources = {"one.test.js": "expect(1).toBe(2)"}
        self.assertEqual(parse_native(vitest, 1, sources), {
            "one.test.js::one": sources["one.test.js"], "two.test.js::two": ""})
        for bad in (vitest.replace("AssertionError", "TypeError"), vitest.replace('tests="2"', 'tests="1"'),
                    vitest.replace("one.test.js:1", "other.js:1"), vitest.replace('skipped="0"', 'skipped="1"')):
            with self.assertRaises(Blocked):
                parse_native(bad, 1, sources)

    def test_reviewer_cannot_be_implementer(self):
        self.setup_plan()
        d = self.finish(self.begin(), [(CASE, FAIL)])
        with self.assertRaises(Blocked):
            self.review(d, actor="builder")

    def test_native(self):
        self.setup_plan()
        self.observe("red", [(CASE, FAIL)])
        self.green()
        for rows, changes in (([(CASE, "<skipped/>")], {}), ([(OLD, "")], {}),
                              ([(CASE, ""), (CASE, "")], {}), ([(CASE, "")], dict(complete=False)),
                              ([(CASE, "")], dict(environment={"LANG": "fr"})),
                              ([(CASE, "")], dict(native="<testsuites>"))):
            with self.subTest(rows=rows, changes=changes), self.assertRaises(Blocked):
                self.review(self.finish(self.begin("validation"), rows, exit_code=0, **changes))
                self.invoke("accept")
        invocation = self.begin("validation")
        with self.assertRaises(Blocked):
            self.finish(invocation, [(CASE, "")], complete=False)
        with self.assertRaises(Blocked):
            self.finish(invocation, [(CASE, "")])
        invocation = self.begin("validation")
        self.repo.write("labels", "unexpected")
        with self.assertRaises(Blocked):
            self.finish(invocation, [(CASE, "")])

    def test_trials(self):
        self.setup_plan(dict(NOTE, critical=True, consequence="archive lost"))
        self.observe("red", [(CASE, FAIL)])
        self.green()
        self.observe("validation", [(CASE, "")])
        with self.assertRaises(Blocked):
            self.invoke("accept")
        with self.assertRaises(Blocked):
            self.observe("healthy", [(CASE, FAIL)], isolated=True)
        self.observe("healthy", [(CASE, "")], isolated=True)
        self.repo.write("view.py", "title = 'wrong'\n")
        self.commit("view.py")
        trial = dict(isolated=True, fault="replace current title with unrelated caption")
        for body in ("<error/>", "", FAIL.replace("title", "setup")):
            with self.assertRaises(Blocked):
                self.observe("fault", [(CASE, body)], **trial)
                self.invoke("accept")
        self.observe("fault", [(CASE, FAIL)], **trial)
        self.assertIn("display", self.invoke("accept")["guarantees"])

    def test_review(self):
        self.setup_plan()
        digest = self.finish(self.begin(), [(CASE, FAIL)])
        for changes in (dict(actor=self.method.author), dict(qualified=False), dict(reasons={})):
            with self.assertRaises(Blocked):
                self.review(digest, **changes)
        with self.assertRaises(Blocked):
            self.review("0" * 64)
        with self.assertRaises(Blocked):
            self.invoke("continue", **self.inputs)
        self.review(digest)
        self.invoke("continue", **self.inputs)

    def test_pins(self):
        self.setup_plan(PRESERVED)
        self.observe("pinned", [(CASE, "")])
        self.green()
        self.observe("validation", [(CASE, "")])
        self.assertIn("display", self.invoke("accept")["guarantees"])

    def test_shared_case_and_distinct_trials(self):
        from tempfile import TemporaryDirectory

        self.setup_plan(dict(NOTE, critical=True, consequence="archive lost"), shared=True)
        self.observe("red", [(CASE, FAIL)])
        self.green()
        extra = "test_view::test_addition"
        self.observe("validation", [(CASE, ""), (extra, "")])
        with TemporaryDirectory() as directory:
            root = Path(directory).resolve() / "isolated"
            self.repo.git("worktree", "add", "--detach", str(root), "HEAD")
            for target in self.cases:
                trial = dict(root=str(root), target=target, isolated=True)
                self.observe("healthy", [(CASE, "")], **trial)
                (root / "view.py").write_text(f"title = '{target}'\n")
                self.repo.git("-C", str(root), "add", "--", "view.py")
                self.observe("fault", [(CASE, FAIL)], fault="alter " + target, **trial)
                self.repo.git("-C", str(root), "restore", "--staged", "--worktree", "--", "view.py")
                if target == "display":
                    with self.assertRaises(Blocked):
                        self.invoke("accept")
        self.assertEqual(set(self.invoke("accept")["guarantees"]), set(self.cases))

    def test_artifact_readback(self):
        self.setup_plan()
        self.observe("red", [(CASE, FAIL)])
        artifact, = self.method.controller.lease.directory.glob("native-*")
        artifact.write_text(report([(CASE, "")]))
        with self.assertRaises(Blocked):
            self.invoke("continue", **self.inputs)

    def test_evidence_that_another_session_is_still_writing(self):
        self.setup_plan()
        lease = self.method.controller.lease
        native = report([(CASE, FAIL)])
        create, observed = os.open, []

        def interleave(path, flags, *rest, **options):
            descriptor = create(path, flags, *rest, **options)
            if flags & os.O_CREAT and not observed:
                observed.append("unfinished")
                try:
                    observed.append(retain(lease, native))
                except Blocked as error:
                    observed.append(str(error))
            return descriptor

        with patch.object(os, "open", interleave):
            digest = retain(lease, native)
        self.assertEqual(observed, ["unfinished", digest])
        self.assertEqual(artifact(lease, digest), native)
        self.assertEqual([path.name for path in lease.directory.glob("*native*")], ["native-" + digest])

    def test_evidence_after_a_killed_writer(self):
        self.setup_plan()
        lease = self.method.controller.lease
        native = report([(CASE, FAIL)])
        writer = subprocess.run([sys.executable, "-B", "-c", KILLED_WRITER, str(Path(__file__).parent),
                                 str(lease.directory)], input=native, text=True, capture_output=True, timeout=30)
        self.assertEqual(writer.returncode, -signal.SIGKILL, writer.stderr)
        try:
            self.review(self.finish(self.begin(), [(CASE, FAIL)]))
        except Blocked as error:
            self.fail(str(error))

    def test_damaged_evidence_is_restored_and_kept(self):
        self.setup_plan()
        directory = self.method.controller.lease.directory
        native = report([(CASE, FAIL)]).encode()
        path = directory / ("native-" + hashlib.sha256(native).hexdigest())
        damaged = native[:40]
        path.write_bytes(damaged)
        path.chmod(0o600)
        try:
            self.review(self.finish(self.begin(), [(CASE, FAIL)]))
        except Blocked as error:
            self.fail(str(error))
        self.assertEqual(path.read_bytes(), native)
        copy = directory / ("damaged-" + hashlib.sha256(damaged).hexdigest())
        self.assertEqual((copy.read_bytes(), copy.stat().st_mode & 0o777), (damaged, 0o600))

    def test_evidence_path_that_is_not_private_is_refused_unchanged(self):
        self.setup_plan()
        lease = self.method.controller.lease
        native = report([(CASE, FAIL)])
        path = lease.directory / ("native-" + hashlib.sha256(native.encode()).hexdigest())
        foreign = self.repo.root / "foreign"
        foreign.write_bytes(b"foreign")
        path.symlink_to(foreign)
        with self.assertRaises(Blocked):
            retain(lease, native)
        self.assertTrue(path.is_symlink())
        path.unlink()
        path.write_bytes(b"foreign")
        path.chmod(0o644)
        with self.assertRaises(Blocked):
            retain(lease, native)
        self.assertEqual((path.read_bytes(), foreign.read_bytes()), (b"foreign", b"foreign"))

    def test_exemption(self):
        self.setup_plan(dict(NOTE, behavior="n-a"))
        with self.assertRaises(Blocked):
            self.invoke("manual", justification="", observation="")
        digest = self.invoke("manual", justification="Only prose changes, no executable surface at any level",
                             observation="Inspected heading spelling in rendered guide")["digest"]
        self.review(digest)
        self.assertIn("display", self.invoke("accept")["guarantees"])


if __name__ == "__main__":
    unittest.main()
