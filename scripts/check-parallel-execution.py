"""Offline contract fixtures. Run python3 -I scripts/check-parallel-execution.py."""

from __future__ import annotations

import os
import subprocess
import sys
import uuid
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
if (ROOT / "scripts/parallel_evidence.py").exists():
    import parallel_evidence as p
if (ROOT / "scripts/parallel_journal.py").exists():
    import parallel_journal as j

CHECK = {"label": "output", "pass_condition": "matches the expected value"}
RUN = str(uuid.UUID(int=1))
OP = str(uuid.UUID(int=2))


def leaf(key, deps=(), parent=None, repo="."):
    return dict(
        id=key,
        repository=repo,
        parent=parent,
        dependencies=list(deps),
        criteria=["X" if not parent else "Y"],
        invariants=["I"],
        requirements=["R"],
        checks=[CHECK],
        description_digest=p.digest(key.encode()),
        claims=dict(
            writes=[key, key + ".test"],
            test_writes=[key + ".test"],
            resources=[],
            interfaces=[],
            evidence="boundary, coverage, inventory",
        ),
    )


def gate(key, children, repo="."):
    return dict(
        id=key,
        repository=repo,
        children=children,
        criteria=["Y"],
        invariants=["I"],
        description_digest=p.digest(key.encode()),
        checks=[CHECK],
    )


def graph(leaves, gates=(), order=None, external=None, entry="spec-run"):
    by_id = {item["id"]: item for item in [*leaves, *gates]}
    rows = [
        dict(
            id=k,
            type="composite" if "children" in by_id[k] else "leaf",
            repository=by_id[k]["repository"],
            parent=by_id[k].get("parent"),
            dependencies=by_id[k].get("dependencies", (external or {}).get(k, [])),
            priority=i,
        )
        for i, k in enumerate(order or by_id)
    ]
    return p.Graph(rows, leaves, list(gates), [b"contract", b"invariants"], entry)


class Contract(unittest.TestCase):
    def test_instructions(self):
        for name in ["spec-run", "execution", "execution-execute"]:
            source = (ROOT / "workflows" / (name + ".md")).read_text()
            self.assertIn("--max-workers N", source)
            self.assertIn("--sequential", source)
            self.assertIn("contract-parallel", source)
        for name in ["restack", "finalization", "discovery-decompose", "discovery-finalize"]:
            self.assertIn("contract-parallel", (ROOT / "workflows" / (name + ".md")).read_text())
        self.assertFalse(p.RELEASED_PROFILES)
        for name in ["parallel_evidence", "parallel_journal"]:
            self.assertNotIn("subprocess", (ROOT / "scripts" / (name + ".py")).read_text())

    def setUp(self):
        if self._testMethodName != "test_instructions":
            self.assertIn("p", globals(), "missing parallel evidence contract")

    def test_revisions(self):
        leaves = [leaf("a"), leaf("b"), leaf("c", parent="P"), leaf("d", parent="P")]
        leaves[-1]["claims"]["resources"] = ["queue-db"]
        gates = [gate("P", ["c", "d"])]
        before = graph(leaves, gates)
        leaves[-1]["claims"]["resources"] = None
        after = graph(leaves, gates)
        after.verify_started(before, ["a"])
        self.assertEqual(before.plan["plan_revision"], after.plan["plan_revision"])
        self.assertNotEqual(before.plan["evidence_revision"], after.plan["evidence_revision"])
        with self.assertRaisesRegex(ValueError, "stale-input"):
            after.verify_started(before, ["d"])
        for path in ["..", "/tmp", "x//y", "a/.git/b", ".ai/tasks/todo/plan.md", "z/"]:
            leaves[0]["claims"]["writes"].append(path)
            with self.assertRaisesRegex(ValueError, "invalid-plan"):
                graph(leaves, gates)
            leaves[0]["claims"]["writes"].pop()

    def test_shared_order(self):
        for entry in ["spec-run", "execution"]:
            a, b, c, d, e = (
                leaf("a"),
                leaf("b"),
                leaf("c", parent="P"),
                leaf("d", parent="Q"),
                leaf("e", ["P", "Q"]),
            )
            g = graph(
                [a, b, c, d, e],
                [gate("P", ["c"]), gate("Q", ["d"])],
                ["a", "b", "P", "c", "Q", "d", "e"],
                entry=entry,
            )
            self.assertEqual(g.frontier(set(), set(), {}, 2), ["a", "b"])
            self.assertEqual(g.frontier(set(), set(), {"a": "running", "b": "candidate"}, 2), ["c"])
            self.assertEqual(
                g.frontier(set(), set(), {"a": "running", "b": "candidate", "c": "candidate"}, 2), ["d"]
            )
            self.assertEqual(g.frontier({"a", "b", "c", "d"}, set(), {}, 1), ["P"])
            self.assertEqual(g.frontier({"a", "b", "c", "d", "P"}, set(), {}, 2), ["Q"])
            self.assertEqual(g.frontier({"a", "b", "c", "d", "P", "Q"}, set(), {}, 2), ["e"])
            self.assertEqual(g.frontier(set(), set(), {"b": "submitted"}, 1), ["b"])
            self.assertEqual(g.frontier(set(), set(), {"b": "quarantined"}, 2), [])
        self.assertEqual(graph([]).frontier(set(), set(), {}, 2), [])
        for bad in [[leaf("a", ["z"])], [leaf("a", ["b"]), leaf("b", ["a"])], [leaf("a"), leaf("a")]]:
            with self.assertRaisesRegex(ValueError, "invalid-plan"):
                graph(bad)
        with self.assertRaisesRegex(ValueError, "invalid-plan"):
            graph([leaf("x", parent="P", repo="other")], [gate("P", ["x"])])

    def test_conflicts_and_alternating_paths(self):
        for field, value in [
            ("writes", ["a/b"]),
            ("writes", ["a"]),
            ("interfaces", ["api"]),
            ("resources", ["lock"]),
            ("resources", None),
        ]:
            a, b = leaf("a"), leaf("b")
            if field != "writes":
                a["claims"][field] = value
            b["claims"][field] = b["claims"][field] + value if value else None
            self.assertEqual(graph([a, b]).frontier(set(), set(), {}, 2), ["a"])
        x, a, b, c = leaf("X"), leaf("A", ["X"]), leaf("B"), leaf("C")
        a["claims"]["writes"].append("B")
        g = graph([x, a, b, c])
        self.assertEqual(g.frontier(set(), set(), {}, 3), ["X", "C"])
        self.assertEqual(g.frontier({"X"}, set(), {}, 2), ["A", "C"])
        self.assertEqual(g.frontier({"X", "A"}, set(), {}, 2), ["B", "C"])
        a1, a2, b1, b2, c = (
            leaf("A1", ["B2"], repo="A"),
            leaf("A2", repo="A"),
            leaf("B1", ["C"], repo="B"),
            leaf("B2", repo="B"),
            leaf("C", repo="C"),
        )
        a2["claims"]["resources"] = b1["claims"]["resources"] = ["db"]
        g = graph([a1, a2, b1, b2, c])
        self.assertIn("B1", g.earlier["A2"])
        self.assertCountEqual(g.frontier(set(), set(), {}, 3), ["C", "B2"])
        self.assertEqual(g.frontier({"C"}, set(), {"B2": "candidate"}, 3), ["B1"])

    def test_options_and_collapse(self):
        g = graph(
            [leaf("p1", parent="P"), leaf("c", ["p1"]), leaf("p2", ["c"], parent="P")],
            [gate("P", ["p1", "p2"])],
        )
        self.assertTrue(g.cyclic_units)
        for args in [
            ["--max-workers", "0"],
            ["--max-workers"],
            ["--sequential"] * 2,
            ["--max-workers", "1"] * 2,
            ["--max-workers", "1.0"],
        ]:
            with self.assertRaisesRegex(ValueError, "invalid-options"):
                p.options(args)
        for kw, reason in [
            ({"disabled": True}, "owner-disabled"),
            ({"released": False}, "rollout-disabled"),
            ({"legacy": True}, "legacy"),
            ({"repair": True}, "repair-policy-serial"),
            ({"cyclic_units": True}, "unsupported-stack-order"),
            ({"clean": False}, "checkout-ineligible"),
            ({"qualified": False}, "capability-unverified"),
            ({"available": 1}, "capacity-insufficient"),
            ({"pair": False}, "no-independent-pair"),
            ({}, "parallel-ready"),
        ]:
            inputs = dict(requested=3, available=2, permitted=4, released=True, qualified=True, pair=True)
            self.assertEqual(p.mode(**(inputs | kw))["reason"], reason)
        self.assertEqual(p.mode(1, 2, 3)["reason"], "owner-disabled")

    def test_proof(self):
        scope = dict(
            adapter="test",
            runtime="1",
            permissions="restricted",
            policy="sandbox",
            root="/fixture",
            tools=["editor"],
            capacity=2,
        )
        proof = dict(
            scope=scope,
            observed_at=10,
            expires_at=15,
            invocation=RUN,
            deadline_at=100,
            stop_timeout_ms=5,
            capabilities={k: True for k in p.CAPABILITIES},
            probes=[
                dict(token=str(i), queried=str(i), start=9, end=10, handoff=str(i), expected=str(i))
                for i in range(2)
            ],
            canaries={
                k: ("written" if k.endswith("/scratch") else "permission-denied") for k in p.canaries(scope)
            },
            protected_unchanged=True,
        )
        approval = dict(
            scope=scope,
            date="2026-12-27",
            approved=True,
            real=True,
            rehearsal=p.digest(proof),
            readers=sorted(p.READERS),
        )
        self.assertTrue(p.qualified(scope, proof, approval, RUN, 11))
        for change in [{"real": False}, {"readers": []}, {"scope": scope | {"runtime": "2"}}]:
            self.assertFalse(p.qualified(scope, proof, approval | change, RUN, 11))
        for change in [
            {"protected_unchanged": False},
            {"capabilities": {}},
            {"stop_timeout_ms": None},
            {"canaries": {}},
            {"invocation": OP},
        ]:
            self.assertFalse(p.qualified(scope, proof | change, approval, RUN, 11))
        self.assertFalse(p.qualified(scope, proof, approval, RUN, 16))
        proof["canaries"]["validator/editor/candidate"] = "written"
        self.assertFalse(p.qualified(scope, proof, approval, RUN, 11))

    def test_effects(self):
        claims = leaf("a")["claims"]
        frozen = {"a.test": "R"}
        actual = {"a.test": "R", "a": "G"}
        p.effects(claims, {}, actual, frozen, [], [])
        for change in [{"a.test": "X"}, {"ignored": "Y"}]:
            with self.assertRaisesRegex(ValueError, "handoff-mismatch"):
                p.effects(claims, {}, actual | change, frozen, [], [])
        with self.assertRaisesRegex(ValueError, "handoff-mismatch"):
            p.effects(claims, {"old": "G"}, actual, frozen, [], [])
        with self.assertRaisesRegex(ValueError, "handoff-mismatch"):
            p.effects(claims, {}, actual, frozen, ["other"], [])

    def test_receipt(self):
        art = p.digest(b"pass")
        inputs = dict(checks=[p.digest(CHECK)], contract_revision=art)
        receipt = dict(
            kind="candidate",
            subject="a",
            attempt=OP,
            inputs=inputs,
            commit="a" * 40,
            tree="b" * 40,
            checks=[dict(id=p.digest(CHECK), status="pass", artifact=art)],
            role="validator",
            profile="isolated",
            verdict="pass",
        )
        p.verify_receipt(receipt, "candidate", "a", inputs, "b" * 40)
        for change in [
            dict(tree="a" * 40),
            dict(kind="integrated"),
            dict(checks=[]),
            dict(inputs=inputs | {"foreign": "stale"}),
            dict(verdict="fail"),
        ]:
            with self.assertRaises(ValueError):
                p.verify_receipt(receipt | change, "candidate", "a", inputs, "b" * 40)

    def test_unprojected_journal_blocks_legacy_reader(self):
        with TemporaryDirectory() as tmp:
            state = Path(tmp) / "state.md"
            state.write_text("# Task\n")
            state.with_name("parallel-run.json").write_text("{")
            result = subprocess.run(
                [sys.executable, "-I", ROOT / "scripts/repo-set.py", "mode", "--root", tmp, "--state", state],
                capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("reconciliation-required", result.stdout)

    def test_journal(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            task = root / "task"
            task.mkdir()
            doc = j.initial(
                graph([leaf("a")]).plan,
                "task",
                "execution",
                RUN,
                "root",
                10,
                {
                    ".": dict(
                        name=".",
                        checkout=".",
                        base_ref=None,
                        base_commit="a" * 40,
                        base_tree="b" * 40,
                        commit="a" * 40,
                        tree="b" * 40,
                        units=["a"],
                        position=0,
                        head="a" * 40,
                        index=p.digest(b"index"),
                    )
                },
                p.mode(2, 2, 2, released=True, qualified=True, pair=False),
            )
            with j.Store(root, task) as store:
                store.cas(None, doc)
                art = store.put(b"before")
                self.assertEqual(art, store.put(b"before"))
                pending = dict(
                    kind="project-state",
                    id=OP,
                    target="state.md",
                    subject="a",
                    old=art,
                    new=store.put(b"after"),
                    artifacts=[art, store.put(b"after")],
                )
                doc = j.intent(doc, pending)
                store.cas(0, doc)
                with self.assertRaises(ValueError):
                    store.cas(0, doc)
                with self.assertRaises(ValueError), j.Store(root, task):
                    self.fail("second coordinator")
            with j.Store(root, task) as store:
                doc = store.read()
                self.assertEqual(doc["pending"], pending)
                completed = j.finish(doc, pending, pending["new"])
                store.cas(1, completed)
                self.assertEqual(j.finish(completed, pending, pending["new"]), completed)
                with self.assertRaises(ValueError):
                    j.finish(completed, pending | dict(target="plan.md"), pending["new"])
                with self.assertRaises(ValueError):
                    store.cas(2, completed | dict(revision=3, schema_version=2))
                with self.assertRaises(ValueError):
                    store.cas(2, completed | dict(revision=3, branch_model="parallel-stack-v1"))

                check = dict(id=p.digest(CHECK), status="pass", artifact=art)
                receipt = dict(
                    kind="candidate", subject="a", attempt=RUN, inputs=dict(checks=[check["id"]]),
                    commit="a" * 40, tree="b" * 40, role="validator", profile="sandbox",
                    verdict="pass", checks=[check],
                )
                j.validate(completed | dict(receipts={p.digest(receipt): receipt}))
                for bad in [dict(status="fail"), dict(status="unknown"), dict(artifact="missing")]:
                    invalid = receipt | dict(checks=[check | bad])
                    with self.subTest(bad=bad), self.assertRaises(ValueError):
                        j.validate(completed | dict(receipts={p.digest(invalid): invalid}))

                attempt = dict(
                    id=RUN, leaf="a", number=1, repository=".", workspace="isolated", dispatch=None,
                    worker="worker", validator=None, deadline_at=20, started_at=10, ended_at=None,
                    inputs={}, claims={}, description_digest=art, reservation="held",
                    base_commit="a" * 40, base_tree="b" * 40, candidate_ref=None, failure=None,
                    state="implementing", commit=None, tree=None, checkpoint="c" * 40,
                    accepted_receipt=None, handoff=art,
                    red_gate=dict(operation=OP, checkpoint="c" * 40, handoff=art, mode="red"),
                )
                green = pending | dict(
                    kind="green-authorize", subject=RUN, target="worker",
                    new=dict(checkpoint="c" * 40, handoff=art),
                )
                for bad in [dict(kind="dispatch"), dict(subject=OP), dict(new=dict(checkpoint=None, handoff=art)), {}]:
                    op = green | bad
                    record = j.finish(j.intent(doc | dict(pending=None), op), op, OP)
                    record["attempts"] = {RUN: attempt}
                    if bad:
                        with self.subTest(bad=bad), self.assertRaises(ValueError):
                            j.validate(record)
                    else:
                        j.validate(record)

                changed = deepcopy(completed)
                changed["revision"] = 3
                changed["repositories"]["."]["index"] = p.digest(b"different")
                with self.assertRaises(ValueError):
                    store.cas(2, changed)

    def test_unknown_barrier_before_unrelated_repository(self):
        first = leaf("x", repo="A")
        second = leaf("y", repo="B")
        second["claims"]["resources"] = None
        g = graph([first, second])
        self.assertEqual(g.frontier(set(), set(), {"x": "running"}, 2), [])
        self.assertEqual(g.frontier(set(), set(), {"x": "parked"}, 2), ["y"])

    def test_recovery(self):
        self.assertEqual(
            p.remaining(
                {"a": "x", "b": "y", "z": "z"},
                {"a": "A", "b": "B", "z": "z"},
                {"a": "A", "b": "y", "z": "z"},
            ),
            ["b"],
        )
        with self.assertRaises(ValueError):
            p.remaining({"a": "x"}, {"a": "A"}, {"a": "x", "z": "extra"})
        for kind in ["push", "draft-pr", "promote-pr", "retarget-pr"]:
            new = dict(head="a" * 40, base="main")
            self.assertEqual(p.remote(kind, [], new, [new], True, True), "complete")
            for obs, auth, gate in [
                ([new, new], True, True),
                ([{}], True, True),
                ([], False, True),
                ([], True, False),
            ]:
                with self.assertRaises(ValueError):
                    p.remote(kind, [], new, obs, auth, gate)

    def test_metrics(self):
        events = [
            dict(index=i, time=t, kind=k, subject=s)
            for i, (t, k, s) in enumerate(
                [
                    (1, "role-start", "a"),
                    (2, "role-start", "b"),
                    (3, "role-exit", "a"),
                    (4, "role-unknown", "b"),
                    (5, "run-pause", "run"),
                    (7, "run-resume", "run"),
                    (8, "retry", "b"),
                    (9, "integration-start", "a"),
                    (11, "integration-end", "a"),
                ]
            )
        ]
        result = p.metrics(events, 0, 12)
        self.assertEqual(result, p.metrics(deepcopy(events), 0, 12))
        self.assertEqual(
            [result[k] for k in ("peak", "active_ms", "paused_ms", "retries", "integration_ms")],
            [2, 10, 2, 1, 2],
        )
        self.assertIsNone(result["usage"])

    def test_no_op_parent_and_publication(self):
        base = "a" * 40
        tree = "b" * 40
        receipts = {}
        checks = [dict(id=p.digest(CHECK), status="pass", artifact=p.digest(b"log"))]

        def record(subject, kind, **inputs):
            item = dict(
                subject=subject,
                attempt=OP,
                inputs=dict(checks=[p.digest(CHECK)], **inputs),
                checks=checks,
                kind=kind,
                role="validator",
                profile="sandbox",
                verdict="pass",
                commit=base,
                tree=tree,
            )
            receipts[p.digest(item)] = item
            return p.digest(item)

        rid = record("c", "integrated")
        gid = record("P", "composite", children=[rid], repository=".", commit=base, tree=tree)
        unit = dict(
            unit_id="P",
            repository=".",
            base_branch="main",
            base_oid=base,
            effect="unchanged",
            head_oid=base,
            head_branch=None,
            tree_oid=tree,
            gate_receipt_id=gid,
            integrated_receipt_ids=[rid],
            pr=None,
            anchors=[],
            merges=[],
            prior_manifest=None,
        )
        manifest = dict(schema_version=1, run_id=RUN, plan_revision=p.digest(b"plan"), units=[unit])
        facts = {base: dict(tree=tree)}
        self.assertEqual(p.history(manifest, receipts, facts, {"P": ["c"]}), p.digest(manifest))
        for change in [dict(head_branch="new"), dict(pr={"url": "x"}), dict(gate_receipt_id=rid)]:
            with self.assertRaises(ValueError):
                p.history(manifest | dict(units=[unit | change]), receipts, facts, {"P": ["c"]})
        inputs = receipts[gid]["inputs"]
        self.assertTrue(p.current_gate(gid, receipts, "P", inputs))
        self.assertFalse(p.current_gate(gid, receipts, "P", inputs | {"children": ["other"]}))
        self.assertFalse(p.current_gate(rid, receipts, "P", inputs))

    def test_equivalent_replay(self):
        scenarios = []
        for slots in [1, 2]:
            g = graph([leaf("a"), leaf("b")])
            events = []
            verdicts = []
            for t, k, s in (
                [
                    (0, "role-start", "a"),
                    (5, "role-exit", "a"),
                    (5, "role-start", "b"),
                    (10, "role-exit", "b"),
                ]
                if slots == 1
                else [
                    (0, "role-start", "a"),
                    (0, "role-start", "b"),
                    (5, "role-exit", "b"),
                    (5, "role-exit", "a"),
                ]
            ):
                events.append(dict(index=len(events), kind=k, time=t, subject=s))
            for key in g.positions:
                verdicts.append((key, p.digest(g.items[key]), "pass"))
            scenarios.append(
                dict(input=g.plan, verdicts=verdicts, metrics=p.metrics(events, 0, events[-1]["time"]))
            )
        result = p.comparison(*scenarios)
        self.assertEqual(result["elapsed_ms"], [10, 5])
        self.assertEqual(result["peak"], [1, 2])
        self.assertEqual(result["quality"], [True, True])
        self.assertEqual(result["usage"], [None, None])
        with self.assertRaises(ValueError):
            p.comparison(scenarios[0], scenarios[1] | dict(input={}))

    def test_dispatch_and_green_recovery(self):
        op = dict(id=OP, subject="a", kind="dispatch", target="role", old=None, new="scratch", artifacts=[])
        response = dict(
            operation=OP, subject="a", role="role", workspace="scratch", status="running", token="writer"
        )
        self.assertEqual(p.dispatch_observation(op, response), "running")
        for change in [
            dict(status="unknown"),
            dict(status="absent"),
            dict(workspace="other"),
            dict(token=None),
        ]:
            with self.assertRaisesRegex(ValueError, "reconciliation-required"):
                p.dispatch_observation(op, response | change)
        self.assertEqual(
            p.dispatch_observation(op, response | dict(status="absent", proved_absent=True)), "absent"
        )
        claims = leaf("a")["claims"]
        frozen = {"a.test": "test"}
        for mode, observed in [("red", "expected-failure"), ("characterization", "pass")]:
            gate = p.freeze(claims, {}, frozen, mode, observed, p.digest(b"log"), "a" * 40, OP)
            self.assertEqual(gate["blobs"], frozen)
            with self.assertRaisesRegex(ValueError, "handoff-mismatch"):
                p.freeze(claims, {}, frozen | {"a": "early"}, mode, observed, p.digest(b"log"), "a" * 40, OP)
        with self.assertRaisesRegex(ValueError, "unverified-test-scope"):
            p.freeze(
                claims | dict(test_writes=None),
                {},
                frozen,
                "red",
                "expected-failure",
                p.digest(b"log"),
                "a" * 40,
                OP,
            )
        exemption = p.freeze(
            claims | dict(test_writes=[]), {}, {}, "none", "manual", p.digest(b"approval"), None, OP
        )
        self.assertIsNone(exemption["checkpoint"])


class History(unittest.TestCase):
    def test_two_branches_bundle_and_anchor(self):
        self.assertIn("p", globals(), "missing merge reader")
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            env.update(
                HOME=tmp,
                XDG_CONFIG_HOME=tmp,
                GIT_CONFIG_NOSYSTEM="1",
                GIT_AUTHOR_NAME="Test",
                GIT_COMMITTER_NAME="Test",
                GIT_AUTHOR_EMAIL="test@example.com",
                GIT_COMMITTER_EMAIL="test@example.com",
                GIT_AUTHOR_DATE="1700000000 +0000",
                GIT_COMMITTER_DATE="1700000000 +0000",
                GIT_NO_REPLACE_OBJECTS="1",
            )

            def git(*args):
                return subprocess.check_output(
                    ["git", "-c", "core.hooksPath=/dev/null", *args], cwd=tmp, env=env, text=True
                ).strip()

            git("init", "-q", "-b", "main")
            git("commit", "-q", "--allow-empty", "-m", "chore: start")
            base = git("rev-parse", "HEAD")
            originals = {}
            for key in ("a", "b"):
                git("switch", "-q", "-c", "private-" + key, base)
                commits = []
                for name in [key + ".test", key]:
                    (root / name).write_text(name)
                    git("add", name)
                    git("commit", "-q", "-m", ("test" if name.endswith("test") else "feat") + ": add " + key)
                    commits.append(git("rev-parse", "HEAD"))
                originals[key] = commits
            units, receipts, facts = [], {}, {}
            prior, branch = base, "main"
            for key in ("a", "b"):
                red, green = originals[key]
                git("switch", "-q", "-c", key, prior)
                git("merge", "--no-ff", "--no-edit", green)
                tip = git("rev-parse", "HEAD")
                tree = git("rev-parse", "HEAD^{tree}")
                self.assertEqual(git("merge-base", prior, tip), prior)
                self.assertEqual(
                    git("diff", "--name-only", prior + "..." + tip).splitlines(), [key, key + ".test"]
                )
                git("merge-base", "--is-ancestor", red, tip)
                receipt = dict(
                    kind="integrated",
                    subject=key,
                    attempt=OP if key == "a" else RUN,
                    inputs={"checks": [p.digest(CHECK)]},
                    commit=tip,
                    tree=tree,
                    checks=[dict(id=p.digest(CHECK), status="pass", artifact=p.digest(b"ok"))],
                    role="validator",
                    profile="isolated",
                    verdict="pass",
                )
                rid = p.digest(receipt)
                receipts[rid] = receipt
                merge = dict(
                    leaf_id=key,
                    attempt_id=receipt["attempt"],
                    pinned_base_oid=base,
                    candidate_oid=green,
                    original_oids=[red, green],
                    red_oid=red,
                    first_parent_oid=prior,
                    merge_oid=tip,
                    integrated_receipt_id=rid,
                )
                unit = dict(
                    unit_id=key,
                    repository=".",
                    base_branch=branch,
                    base_oid=prior,
                    effect="changed",
                    head_branch=key,
                    head_oid=tip,
                    tree_oid=tree,
                    gate_receipt_id=None,
                    integrated_receipt_ids=[rid],
                    pr=None,
                    anchors=[],
                    prior_manifest=None,
                    merges=[merge],
                )
                units.append(unit)
                facts[tip] = dict(
                    tree=tree,
                    parents=git("show", "-s", "--format=%P", tip).split(),
                    original=git("rev-list", "--reverse", prior + ".." + green).split(),
                    first_parent=git("rev-list", "--reverse", "--first-parent", prior + ".." + tip).split(),
                    reachable=git("rev-list", prior + ".." + tip).split(),
                    base=git("merge-base", prior, tip),
                )
                prior, branch = tip, key
            manifest = dict(schema_version=1, run_id=RUN, plan_revision=p.digest(b"plan"), units=units)
            self.assertIn("p", globals(), "missing merge reader")
            p.history(manifest, receipts, facts, {"a": ["a"], "b": ["b"]})
            heads = {
                key: dict(
                    local=unit["head_oid"],
                    remote=unit["head_oid"],
                    pr=unit["head_oid"],
                    base=unit["base_branch"],
                    url="https://example.org/" + key,
                )
                for key, unit in zip(["a", "b"], units)
            }
            for unit in units:
                unit["pr"] = dict(url=heads[unit["unit_id"]]["url"], head_oid=unit["head_oid"])
            p.pre_review(manifest, receipts, facts, {"a": ["a"], "b": ["b"]}, heads, True)
            with self.assertRaises(ValueError):
                p.pre_review(manifest, receipts, facts, {"a": ["a"], "b": ["b"]}, heads, False)
            with self.assertRaises(ValueError):
                p.pre_review(
                    manifest,
                    receipts,
                    facts,
                    {"a": ["a"], "b": ["b"]},
                    heads | {"b": heads["b"] | dict(remote=base)},
                    True,
                )
            for bad in [dict(red_oid=base), dict(original_oids=[])]:
                altered = deepcopy(manifest)
                altered["units"][1]["merges"][0].update(bad)
                with self.assertRaises(ValueError):
                    p.history(altered, receipts, facts, {"a": ["a"], "b": ["b"]})
            git("bundle", "create", "proof.bundle", "refs/heads/b")
            git("init", "-q", "--bare", "target")
            git("-C", "target", "bundle", "verify", "../proof.bundle")
            git("-C", "target", "bundle", "unbundle", "../proof.bundle")
            self.assertEqual(git("-C", "target", "for-each-ref"), "")
            git("-C", "target", "update-ref", "refs/heads/b", tip, "0" * len(tip))
            git("-C", "target", "merge-base", "--is-ancestor", originals["b"][0], tip)
            git("switch", "-q", "main")

            # A checkout run can apply part of the verified delta, then resume.
            def metadata():
                return (git("rev-parse", "HEAD"), (root / ".git/index").read_bytes(), git("show-ref"))

            pinned = metadata()
            expected = {name: git("show", tip + ":" + name) for name in ("a", "a.test", "b", "b.test")}
            (root / "a").write_text(expected["a"])
            remaining = p.remaining({}, expected, {"a": (root / "a").read_text()})
            self.assertEqual(remaining, ["a.test", "b", "b.test"])
            for name in remaining:
                (root / name).write_text(expected[name])
            self.assertEqual(metadata(), pinned)
            self.assertEqual({name: (root / name).read_text() for name in expected}, expected)
            for name in expected:
                (root / name).unlink()
            git("merge", "--squash", "a")
            git("commit", "-q", "-m", "feat: land a")
            target = git("rev-parse", "HEAD")
            git("switch", "-q", "b")
            git("merge", "--no-ff", "--no-edit", target)
            self.assertEqual(git("show", "-s", "--format=%P", "HEAD").split(), [tip, target])
            self.assertEqual(git("diff", "--name-only", target + "...HEAD").split(), ["b", "b.test"])
            git("merge-base", "--is-ancestor", originals["b"][0], "HEAD")


if __name__ == "__main__":
    unittest.main()
