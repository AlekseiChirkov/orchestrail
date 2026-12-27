#!/usr/bin/env python3
"""Exercise prefix admission and provider reconciliation in disposable repositories."""

from dataclasses import asdict, replace
from pathlib import Path
import hashlib
import json
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from delivery_git import Pull
from delivery_controller import Checkpoints
from delivery_state import Blocked, Lease, bind

fixture = runpy.run_path(str(Path(__file__).with_name("check-testing-evidence.py")))
dispatch = fixture["fixture"]["dispatch"]
CASE = fixture["CASE"]
PASS = fixture["report"]([(CASE, "")])


class CandidateTests(unittest.TestCase):
    def prepare(self, stack=False, manual=False, vitest=False):
        evidence = self.evidence = fixture["EvidenceTests"]()
        self.addCleanup(evidence.doCleanups)
        evidence.setup_plan(dict(fixture["NOTE"], behavior="n-a") if manual else fixture["PRESERVED"],
                            defer=vitest)
        self.method = method = evidence.method
        self.controller = method.controller
        self.repo = repo = evidence.repo
        self.tip = self.controller.binding.starting_tip
        self.review = dict(actor="inventory-reviewer", qualified=True, verdict="accept", reason="checked title")
        if vitest:
            self.prepare_vitest()
        elif manual:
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
            if vitest:
                repo.write("package-lock.json", '{"version":2}')
                evidence.commit("guide", "package-lock.json")
            else:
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

    def prepare_vitest(self):
        evidence = self.evidence
        self.repo.write("package-lock.json", "{}")
        self.repo.write("other-lock.json", "{}")
        evidence.commit("package-lock.json", "other-lock.json")
        evidence.baseline = self.repo.git("rev-parse", "HEAD")
        self.repo.write("view.test.js", "expect(title).toBe(label)")
        evidence.commit("view.test.js")
        evidence.inputs.update(report="vitest-junit", lockfile="package-lock.json", tests=["view.test.js"])
        evidence.invoke("designate", implementer="builder", baseline=evidence.baseline,
                        cases={"display": {"view.test.js::title": "expect(title).toBe(label)"}}, **evidence.inputs)
        self.native = ('<testsuites tests="1" failures="0" errors="0"><testsuite name="view.test.js" '
                       'tests="1" failures="0" errors="0" skipped="0"><testcase classname="view.test.js" '
                       'name="title"/></testsuite></testsuites>')
        evidence.review(evidence.finish(evidence.begin("pinned"), [], native=self.native))
        evidence.green()
        evidence.review(evidence.finish(evidence.begin("validation"), [], native=self.native))

    def test_vitest_lockfile_change(self):
        self.start(stack=True, vitest=True)
        self.approve()
        with self.assertRaises(Blocked):
            self.call("restore", **dict(self.inputs, lockfile="other-lock.json"))
        self.begin()
        self.publish()
        self.merge()
        self.plan = self.controller.next_merge(self.tip)
        self.checkout()
        with self.assertRaisesRegex(Blocked, "lockfile changed"):
            self.call("reuse", eligible=True, equivalent=True, impact="unaffected", **self.inputs, **self.review)
        token = self.call("begin", **self.inputs)["invocation"]
        digest = self.call("finish", invocation=token, native=self.native, complete=True,
                           exit_code=0, **self.inputs)["digest"]
        self.call("review", digest=digest, impact="affected", **self.review)
        for leaf in ("guide", "fix", "combined"):
            self.approve(leaf)
        self.begin()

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


class PublicationSession(unittest.TestCase):
    """Drive both command boundaries and reconcile a simulated provider's actual Git merge."""

    def setUp(self):
        policy = fixture["fixture"]["fixture"]
        project = policy["PolicyTests"]()
        repo = self.repo = project.repo = policy["fixture"]["HandoffTests"]()
        repo.setUp()
        self.addCleanup(repo.doCleanups)
        tip = self.tip = project.publish(policy["ON"].replace("yes", "no"))
        binding = bind(repo.root, repo.spec, "dev", policy["ORIGIN"], tip, repository_id=17)
        with Lease(binding) as lease:
            controller = Checkpoints(binding, lease)
            controller.begin_draft()
            spec = repo.root / repo.spec
            content = spec.read_bytes() + b"Reviewed.\n"
            digest = hashlib.sha256(content).hexdigest()
            controller.begin_draft_write(digest)
            spec.write_bytes(content)
            controller.draft_ready(dict(spec=repo.spec, verdict="READY FOR DEVELOPMENT",
                                        original_digest=binding.original_digest, reviewed_digest=digest,
                                        review_evidence="Independent review"))
            controller.begin_development()
        repo.git("checkout", "-qb", "feature/title")
        repo.git("add", "--", repo.spec)
        repo.git("commit", "-qm", "Review spec")
        self.baseline = repo.git("rev-parse", "HEAD")
        self.session = self.enterContext(subprocess.Popen(
            [sys.executable, "-B", str(Path(__file__).with_name("delivery-session.py")), "--resume",
             "--root", repo.root, "--spec", repo.spec, "--origin", policy["ORIGIN"], "--target-tip", tip,
             "--repository-id", "17"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True))
        ready = json.loads(self.session.stdout.readline())
        self.assertTrue(ready["ok"], ready)
        self.policy = self.send(action="testing-policy")
        self.review = dict(actor="inventory", verdict="accept", qualified=True, reason="reviewed title")
        self.inputs = dict(root=str(repo.root), argv=[sys.executable, "-m", "pytest"], cwd=".",
                           tests=["test_view.py"], fixtures=[], environment={})

    def send(self, expected=True, **request):
        print(json.dumps(request), file=self.session.stdin, flush=True)
        reply = json.loads(self.session.stdout.readline())
        self.assertEqual(reply["ok"], expected, (request.get("op", request["action"]), reply))
        return reply.get("result")

    def advisory(self, **request):
        with subprocess.Popen([sys.executable, "-B", str(Path(__file__).with_name("testing-advisory.py")),
                               "--root", self.repo.root, "--task", self.repo.task],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as process:
            reply = json.loads(process.communicate(json.dumps(request), timeout=10)[0])
            self.assertTrue(reply["ok"], reply)
            return reply["result"]

    def plan(self, leaf):
        full = leaf == "full"
        adopt = leaf == "adopted"
        send = self.advisory if adopt else self.send
        req = dict(action="testing-method", leaf=leaf, scope="a" * 64,
                   generation=self.policy["generation"], policy_digest=self.policy["digest"])
        delivery = req.copy()
        if adopt:
            status = self.advisory(action="status")
            req.update(policy_digest=status["testing_policy"]["digest"])
        req.update(send(**req, op="open"))
        risk = dict(fixture["fixture"]["RISK"], triggers=["data-loss"] if full else [])
        send(**req, op="seal", actor="author", role="author", qualified=True, blind=True, assessment=risk)
        if full:
            self.send(False, **req, op="select")
            send(**req, op="seal", actor="challenger", role="reviewer", qualified=True, blind=True,
                 assessment=risk, omissions=[], challenge="checked persistence")
        self.assertEqual(send(**req, op="select")["method"], "full" if full else "short")
        row = dict(fixture["NOTE"], critical=True, consequence="lost title") if full else dict(
            fixture["NOTE"], behavior="n-a")
        plan = send(**req, op="plan", guarantees={"display": row})
        if adopt:
            source = dict(record=status["record"], leaf=leaf, digest=plan["digest"])
            self.send(False, **delivery, op="adopt", advisory=source)
            plan = self.send(**delivery, op="adopt", advisory=source,
                             confirmation=dict(self.review, actor="confirmer"))
        self.request = dict(action="testing-evidence", leaf=leaf, decision_digest=plan["digest"])
        cases = {"display": {CASE: "assert title == label"}} if full else {}
        self.send(**self.request, op="designate", baseline=self.baseline, cases=cases,
                  implementer="builder", **self.inputs)

    def observe(self, phase, **changes):
        req = self.request
        inputs = self.inputs | changes
        if phase == "manual":
            run = self.send(**req, op="manual", justification="heading only", observation="checked title")
        else:
            invocation = self.send(**req, op="begin", phase=phase, **inputs)["invocation"]
            fails = phase in ("red", "fault")
            run = self.send(**req, op="finish", invocation=invocation, complete=True, exit_code=int(fails),
                            native=fixture["report"]([(CASE, fixture["FAIL"] if fails else "")]), **inputs)
        if phase == "red":
            self.send(False, **req, op="continue", **inputs)
        else:
            self.send(False, **req, op="accept")
        actor = {"full": "challenger", "adopted": "confirmer"}.get(req["leaf"], "shared")
        self.send(**req, op="review", actor=actor, qualified=True, verdict="accept",
                  digest=run["digest"], reasons={"display": "verified title"})

    def test_publication(self):
        repo = self.repo
        repo.task.mkdir(parents=True)
        repo.write("test_view.py", "def test_title(title, label):\n    assert title == label\n")
        repo.git("add", "--", "test_view.py")
        repo.git("commit", "-qm", "Check title")
        self.plan("full")
        self.observe("red")
        self.send(**self.request, op="continue", **self.inputs)
        repo.write("view.py", "title = 'expected'\n")
        repo.git("add", "--", "view.py")
        repo.git("commit", "-qm", "Show title")
        self.observe("validation")
        fault = Path(self.enterContext(TemporaryDirectory())).resolve() / "fault"
        repo.git("worktree", "add", "--detach", str(fault), "HEAD")
        self.observe("healthy", root=str(fault), isolated=True)
        (fault / "view.py").write_text("title = 'wrong'\n")
        repo.git("-C", str(fault), "add", "--", "view.py")
        self.observe("fault", root=str(fault), isolated=True, fault="replace title")
        leaves = {"full": dict(block="T-01", evidence=self.send(**self.request, op="accept")["digest"])}
        for leaf, block in (("short", "T-02"), ("repaired", "T-03"), ("adopted", "T-04"), ("combined", "T-05")):
            self.plan(leaf)
            self.observe("manual")
            if leaf == "repaired":
                self.send(**self.request, op="accept")
                repo.write("guide", "Title")
                repo.git("add", "--", "guide")
                repo.git("commit", "-qm", "Repair guide")
                self.send(**self.request, op="reopen", root=str(repo.root), head=repo.git("rev-parse", "HEAD"),
                          reason="correct spelling", implementer="editor")
                self.observe("manual")
            leaves[leaf] = dict(block=block, evidence=self.send(**self.request, op="accept")["digest"])
        self.publish(leaves)

    def publish(self, leaves):
        repo = self.repo
        head = repo.git("rev-parse", "HEAD")
        pull = Pull("example/repo", 1, "dev", "feature/title", head, "open", False)
        members = [dict(id=row["block"]) for key, row in leaves.items() if key != "combined"]
        body = f"spec_path: {repo.spec}\n## Subtask Progress\n"
        for member in members:
            body += f'{member["id"]} | Title | atomic-validation: complete\n  branch: {pull.branch}\n'
        body += "[composite] T-05 | Combined | composite-validation: complete\n  children: T-01, T-02\n"
        (repo.task / "state.md").write_text(body)
        candidate = dict(pr="https://github.com/example/repo/pull/1", branch=pull.branch,
                         original_tip=head, base_commit=self.tip, members=members,
                         pr_receipt=dict(state="OPEN", base_ref="dev", head_sha=head))
        ready = dict(command="pre-review", status="ready",
                     resolution=dict(task_path=str(repo.task), spec_path=str(repo.root / repo.spec)),
                     repositories=[dict(path=str(repo.root), base_branch="dev", candidates=[candidate])])
        freeze = dict(action="accept-ready-stack", task=str(repo.task), pulls=[asdict(pull)], readiness=ready)
        self.send(False, **freeze)
        self.send(**freeze, testing=dict(self.review, leaves=leaves, task_review="all titles checked"))
        root = Path(self.enterContext(TemporaryDirectory())).resolve() / "candidate"
        repo.git("worktree", "add", "--detach", str(root), head)
        plan = self.send(action="next-merge", target_tip=self.tip)
        begin = dict(action="begin-merge", target_tip=self.tip, verified_tree=plan["tree"])
        for leaf in leaves:
            self.send(False, **begin)
            req = dict(self.inputs, action="testing-candidate", leaf=leaf, guarantee="display", root=str(root),
                       target_tip=self.tip, op="reuse", eligible=True, equivalent=True, impact="unaffected")
            self.send(False, **req, **dict(self.review, actor="shared"))
            self.send(**req, **self.review)
        self.send(**begin)
        self.send(action="acquire-integration")
        intent = self.send(action="begin-publication", pull=asdict(pull), target_tip=self.tip,
                           policy=repo.provider_policy(self.tip))
        self.assertEqual(intent["action"], "merge")
        repo.git("checkout", "--detach", self.tip)
        repo.git("merge", "--no-ff", "--no-commit", head)
        repo.git("commit", "-qm", "Merge title")
        merge = repo.git("rev-parse", "HEAD")
        repo.git("update-ref", "refs/remotes/origin/dev", merge)
        merged = replace(pull, state="merged", merge_commit=merge, merged_at="2026-12-03T00:00:00Z")
        self.send(action="reconcile-publication", pull=asdict(merged), target_tip=merge)
        self.assertEqual(self.send(action="status")["stage"], "finalization")


if __name__ == "__main__":
    unittest.main()
