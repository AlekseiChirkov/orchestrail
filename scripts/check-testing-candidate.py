#!/usr/bin/env python3
"""Exercise prefix admission and provider reconciliation in disposable repositories."""

from dataclasses import asdict, replace
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest

from delivery_git import Pull
from delivery_state import Blocked

fixture = runpy.run_path(str(Path(__file__).with_name("check-testing-evidence.py")))
dispatch = fixture["fixture"]["dispatch"]
CASE = fixture["CASE"]
PASS = fixture["report"]([(CASE, "")])


class CandidateTests(unittest.TestCase):
    def prepare(self, stack=False, manual=False):
        evidence = self.evidence = fixture["EvidenceTests"]()
        self.addCleanup(evidence.doCleanups)
        evidence.setup_plan(dict(fixture["NOTE"], behavior="n-a") if manual else fixture["PRESERVED"])
        self.method = method = evidence.method
        self.controller = method.controller
        self.repo = repo = evidence.repo
        self.tip = self.controller.binding.starting_tip
        self.review = dict(actor="inventory-reviewer", qualified=True, verdict="accept", reason="checked title")
        if manual:
            self.inspect_prose()
        else:
            evidence.observe("pinned", [(CASE, "")])
            evidence.green()
            evidence.observe("validation", [(CASE, "")])
        self.rows = {"title": dict(block="T-01", evidence=evidence.invoke("accept")["digest"])}
        self.pulls = []
        self.candidates = []
        self.add_pull("feature/title", ["T-01"])
        if stack:
            repo.write("guide", "Title")
            evidence.commit("guide")
            for name, block in (("guide", "T-02"), ("fix", "T-02-fix-label"), ("combined", "T-03")):
                method.inputs.pop("revision")
                method.inputs["leaf"] = name
                method.open()
                method.assess()
                method.call("select")
                plan = method.call("plan", guarantees={"display": dict(fixture["NOTE"], behavior="n-a")})
                evidence.plan = plan
                self.other = dict(leaf=name)
                evidence.invoke("designate", implementer="builder", baseline=evidence.baseline, cases={}, **self.other)
                self.inspect_prose(**self.other)
                self.rows[name] = dict(block=block, evidence=evidence.invoke("accept", **self.other)["digest"])
            self.add_pull("feature/guide", ["T-02", "T-02-fix-label"])
        self.state = repo.task / "state.md"
        repo.task.mkdir(parents=True)
        body = f"spec_path: {repo.spec}\n## Subtask Progress\n"
        for item in self.candidates:
            for member in item["members"]:
                body += f'{member["id"]} | Title | atomic-validation: complete\n  branch: {item["branch"]}\n'
        if stack:
            body += "[composite] T-03 | Combined | composite-validation: complete\n  children: T-01, T-02\n"
        self.state.write_text(body)
        self.readiness = dict(command="pre-review", status="ready",
                              resolution=dict(task_path=str(repo.task), spec_path=str(repo.root / repo.spec)),
                              repositories=[dict(path=str(repo.root), base_branch="dev", candidates=self.candidates)])
        self.inventory = dict(**self.review, leaves=self.rows, task_review="all task invariants covered")

    def inspect_prose(self, **fields):
        observation = self.evidence.invoke("manual", justification="spelling only, no executable behavior",
                                           observation="rendered heading checked", **fields)
        self.evidence.review(observation["digest"], **fields)

    def add_pull(self, branch, blocks):
        base, point = (self.pulls[-1].branch, self.pulls[-1].head) if self.pulls else ("dev", self.tip)
        head = self.repo.git("rev-parse", "HEAD")
        pull = Pull("example/repo", len(self.pulls) + 1, base, branch, head, "open", False)
        self.pulls.append(pull)
        self.candidates.append(dict(pr=f"https://github.com/example/repo/pull/{pull.number}", branch=branch,
                                    original_tip=head, base_commit=point, members=[dict(id=b) for b in blocks],
                                    pr_receipt=dict(state="OPEN", base_ref=base, head_sha=head)))

    def freeze(self, **fields):
        dispatch(self.controller, dict(action="accept-ready-stack", task=str(self.repo.task),
                                       pulls=list(map(asdict, self.pulls)), readiness=self.readiness,
                                       testing=self.inventory | fields))

    def checkout(self, revision=None):
        root = Path(self.enterContext(TemporaryDirectory())).resolve() / "candidate"
        self.repo.git("worktree", "add", "--detach", str(root), revision or self.plan.entry.pull.head)
        self.inputs = dict(self.evidence.inputs, root=str(root))
        return root

    def start(self, **fields):
        self.prepare(**fields)
        self.freeze()
        self.plan = self.controller.next_merge(self.tip)
        self.checkout()
        with self.assertRaises(Blocked):
            self.begin()

    def call(self, op, leaf="title", **fields):
        return dispatch(self.controller, dict(action="testing-candidate", op=op, target_tip=self.tip,
                                              leaf=leaf, guarantee="display") | fields)

    def approve(self, leaf="title", **fields):
        try:
            return self.call("reuse", leaf, **(self.inputs | self.review |
                             dict(equivalent=True, eligible=True) | fields))
        except Blocked as error:
            self.fail(str(error))

    def begin(self):
        self.controller.begin_merge(self.plan, self.plan.tree)

    def publish(self, pull=None):
        return self.repo.begin_publication(self.controller, pull or self.plan.entry.pull, self.tip)

    def merge(self, drift=False):
        self.repo.git("checkout", "--detach", self.tip)
        self.repo.git("merge", "--no-ff", "--no-commit", self.plan.entry.pull.head)
        if drift:
            self.repo.write("extra", "unreviewed")
            self.repo.git("add", "--", "extra")
        self.repo.git("commit", "-qm", "Integrate feature")
        self.tip = self.repo.git("rev-parse", "HEAD")
        self.repo.git("update-ref", "refs/remotes/origin/dev", self.tip)
        merged = replace(self.plan.entry.pull, base="dev", state="merged", merge_commit=self.tip,
                         merged_at="2026-12-03T00:00:00Z")
        self.controller.reconcile_publication(merged, self.tip)

    def test_inventory(self):
        self.prepare(stack=True)
        with self.assertRaises(Blocked):
            self.controller.ready_stack(self.repo.task, self.readiness, self.pulls)
        for missing in self.rows:
            with self.subTest(missing=missing), self.assertRaises(Blocked):
                self.freeze(leaves={key: row for key, row in self.rows.items() if key != missing})
        with self.assertRaises(Blocked):
            self.freeze(actor=self.method.author)
        with self.assertRaises(Blocked):
            self.freeze(task_review="")
        delayed = dict(self.rows, title=dict(self.rows["title"], prerequisites={"display": ["T-02"]}))
        with self.assertRaises(Blocked):
            self.freeze(leaves=delayed)
        self.state.write_text(self.state.read_text() + "T-04 | Omitted | atomic-validation: complete\n")
        with self.assertRaises(Blocked):
            self.freeze()

    def test_checkout(self):
        self.start()
        for change in (dict(root=str(self.repo.root)), dict(environment={}), dict(eligible=False),
                       dict(equivalent=False), dict(actor=self.method.author)):
            with self.assertRaises(Blocked):
                self.call("reuse", **(self.inputs | self.review | dict(eligible=True, equivalent=True) | change))
        root = Path(self.inputs["root"])
        (root / "hidden").write_text("overlay")
        with self.assertRaises(Blocked):
            self.call("begin", **self.inputs)
        (root / "hidden").unlink()
        (root / "labels").write_text("changed")
        self.repo.git("-C", str(root), "add", "--", "labels")
        with self.assertRaises(Blocked):
            self.call("begin", **self.inputs)

    def test_observation(self):
        self.start()
        for native in (fixture["report"]([(CASE, "<skipped/>")]), fixture["report"]([(fixture["OLD"], "")])):
            token = self.call("begin", **self.inputs)["invocation"]
            with self.assertRaises(Blocked):
                self.call("finish", invocation=token, native=native, complete=True, exit_code=0, **self.inputs)
        token = self.call("begin", **self.inputs)["invocation"]
        report = dict(native=PASS, complete=True, exit_code=0)
        labels = Path(self.inputs["root"]) / "labels"
        labels.write_text("changed")
        with self.assertRaises(Blocked):
            self.call("finish", invocation=token, **report, **self.inputs)
        labels.write_text("expected")
        with self.assertRaises(Blocked):
            self.call("reuse", eligible=True, equivalent=True, **self.review, **self.inputs)
        with self.assertRaises(Blocked):
            self.call("finish", invocation=token, **report, **self.inputs)
        token = self.call("begin", **self.inputs)["invocation"]
        digest = self.call("finish", invocation=token, **report, **self.inputs)["digest"]
        with self.assertRaises(Blocked):
            self.begin()
        self.call("review", digest=digest, **self.review)
        self.begin()

    def test_renewal_after_skip(self):
        self.start()
        token = self.call("begin", **self.inputs)["invocation"]
        with self.assertRaises(Blocked):
            self.call("finish", invocation=token, native=fixture["report"]([(CASE, "<skipped/>")]),
                      complete=True, exit_code=0, **self.inputs)
        for reason in ("re-reviewed title", "checked the same inventory again"):
            self.call("renew", **dict(self.inventory, reason=reason))
            with self.assertRaises(Blocked):
                self.call("reuse", eligible=True, equivalent=True, **self.review, **self.inputs)
            with self.assertRaises(Blocked):
                self.begin()
        token = self.call("begin", **self.inputs)["invocation"]
        digest = self.call("finish", invocation=token, native=PASS, complete=True,
                           exit_code=0, **self.inputs)["digest"]
        self.call("review", digest=digest, **self.review)
        self.begin()
        self.assertEqual(self.publish()["action"], "merge")

    def test_finish_once(self):
        self.start()
        token = self.call("begin", **self.inputs)["invocation"]
        args = dict(invocation=token, complete=True, exit_code=0, **self.inputs)
        digest = self.call("finish", native=PASS, **args)["digest"]
        replacement = fixture["report"]([(CASE, ""), (fixture["OLD"], "")])
        with self.assertRaises(Blocked):
            self.call("finish", native=replacement, **args)
        self.call("review", digest=digest, **self.review)
        self.begin()

    def test_reuse(self):
        self.start()
        for impact in ("uncertain", "affected"):
            with self.assertRaises(Blocked):
                self.call("reuse", eligible=True, equivalent=True, impact=impact, **self.inputs, **self.review)
        self.assertEqual(self.approve(), self.approve())
        self.begin()
        self.assertEqual(self.publish()["action"], "merge")
        with self.assertRaises(Blocked):
            self.call("begin", **self.inputs)
        self.merge()
        self.assertEqual(self.controller.lease.read()["stage"], "finalization")

    def test_rematerialize(self):
        self.start()
        token = self.call("begin", **self.inputs)["invocation"]
        digest = self.call("finish", invocation=token, native=PASS, complete=True,
                           exit_code=0, **self.inputs)["digest"]
        verdict = self.call("review", digest=digest, **self.review)
        self.repo.git("worktree", "remove", self.inputs["root"])
        with self.assertRaises(Blocked):
            self.begin()
        self.checkout()
        self.assertEqual(self.call("restore", **self.inputs), verdict)
        self.begin()

    def test_advanced_target(self):
        self.start()
        self.approve()
        self.repo.git("checkout", "--detach", self.tip)
        self.repo.write("unrelated", "upstream")
        self.evidence.commit("unrelated")
        self.tip = self.repo.git("rev-parse", "HEAD")
        self.repo.git("update-ref", "refs/remotes/origin/dev", self.tip)
        self.plan = self.controller.next_merge(self.tip)
        with self.assertRaises(Blocked):
            self.begin()
        with self.assertRaises(Blocked):
            self.call("begin", **self.inputs)
        self.repo.git("-C", self.inputs["root"], "merge", "--no-ff", "--no-commit", self.tip)
        with self.assertRaises(Blocked):
            self.call("reuse", eligible=True, equivalent=True, **self.review, **self.inputs)
        self.approve(impact="unaffected")
        self.begin()

    def test_exemption(self):
        self.start(manual=True)
        self.approve()
        self.begin()

    def test_retry(self):
        self.start()
        self.approve()
        self.begin()
        intent = self.publish()["intent"]
        self.controller.confirm_unapplied(intent, self.pulls[0], self.tip, "transient-no-effect")
        (Path(self.inputs["root"]) / "labels").write_text("unexpected")
        with self.assertRaises(Blocked):
            self.publish()
        self.assertFalse(self.controller.lease.read()["pending_provider_effects"])

    def test_race(self):
        self.start()
        self.approve()
        self.begin()
        self.publish()
        with self.assertRaises(Blocked):
            self.merge(drift=True)
        self.assertTrue(self.controller.lease.read()["pending_provider_effects"])
        self.assertFalse(self.controller.stage_evidence("integration"))
        with self.assertRaises(Blocked):
            self.publish()

    def test_renewal(self):
        self.start()
        self.approve()
        self.begin()
        self.method.call("amend", scope="a" * 64, reason="changed scope")
        with self.assertRaises(Blocked):
            self.publish()

    def test_prefixes(self):
        self.start(stack=True)
        self.assertEqual(len(self.call("status")["deferred"]), 3)
        self.approve()
        self.begin()
        self.publish()
        self.merge()
        self.plan = self.controller.next_merge(self.tip)
        self.checkout()
        self.assertFalse(self.call("status")["deferred"])
        for leaf in ("guide", "fix", "combined"):
            with self.assertRaises(Blocked):
                self.begin()
            self.approve(leaf)
        with self.assertRaises(Blocked):
            self.begin()
        for impact in (None, "uncertain"):
            with self.assertRaises(Blocked):
                self.call("reuse", eligible=True, equivalent=True, impact=impact, **self.inputs, **self.review)
        self.approve(impact="unaffected")
        self.begin()
        self.assertEqual(self.publish()["action"], "retarget")
        retargeted = replace(self.pulls[1], base="dev")
        self.controller.reconcile_publication(retargeted, self.tip)
        (Path(self.inputs["root"]) / "unexpected").write_text("overlay")
        with self.assertRaises(Blocked):
            self.publish(retargeted)


if __name__ == "__main__":
    unittest.main()
