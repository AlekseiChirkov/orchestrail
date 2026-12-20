#!/usr/bin/env python3
"""Exercise independent planning on enabled disposable deliveries."""

import hashlib
import json
from pathlib import Path
import runpy
import unittest
from uuid import uuid4

from delivery_state import Blocked

fixture = runpy.run_path(str(Path(__file__).with_name("check-testing-policy.py")))
dispatch = fixture["dispatch"]
ON = fixture["ON"]
RISK = dict(defect="wrong caption", effect="ambiguous title", recovery="revert",
            assertion="gap in view checks", reason="display only", triggers=[])
NOTE = dict(origin="visible title", outcome="show current title", check="read rendered title",
            boundary="view", assertion="title equals label", behavior="changed")


class MethodTests(unittest.TestCase):
    def start(self, calibration=True):
        self.project = fixture["PolicyTests"]()
        manager = self.project.delivery(ON if calibration else ON.replace("yes", "no"))
        self.controller = manager.__enter__()
        self.addCleanup(manager.__exit__, None, None, None)
        self.author, self.reviewer = uuid4().hex, uuid4().hex
        policy = self.controller.testing_policy()
        self.inputs = dict(leaf="title", scope=hashlib.sha256(b"accepted sources and checks").hexdigest(),
                           policy_digest=policy["digest"], generation=policy["generation"])
        self.open()

    def call(self, op, **fields):
        return dispatch(self.controller, dict(action="testing-method", op=op, **(self.inputs | fields)))

    def open(self, **fields):
        try:
            result = self.call("open", **fields)
        except Blocked as error:
            self.fail(str(error))
        self.inputs["revision"] = result["revision"]
        return result

    def assess(self, reviewer=False, *, actor=None, omissions=None, qualified=True, scope=None, **risk):
        fields = dict(role="reviewer" if reviewer else "author",
                      actor=actor or (self.reviewer if reviewer else self.author),
                      qualified=qualified, scope=scope or self.inputs["scope"], blind=True, assessment=RISK | risk)
        if reviewer:
            fields.update(challenge="checked stored history and view", omissions=omissions or [])
        return self.call("seal", **fields)

    def test_triggers(self):
        self.start(False)
        for trigger in ("charging", "charging-input", "charging-wiring", "access", "access-input",
                        "access-wiring", "calculation", "calculation-input", "calculation-units",
                        "calculation-wiring", "data-loss", "corruption", "confidentiality",
                        "irreversible", "operational", "unresolved"):
            with self.subTest(trigger=trigger):
                self.inputs["leaf"] = trigger
                self.inputs.pop("revision")
                self.open()
                self.assess(triggers=[trigger], defect="changed currency units with unchanged formula")
                with self.assertRaises(Blocked):
                    self.call("select")
                self.assess(True)
                decision = self.call("select", resolution="the affected input can reach this boundary")
                self.assertEqual(decision["method"], "full")

    def test_short(self):
        self.start(False)
        with self.assertRaises(Blocked):
            self.assess(assertion="")
        self.assess()
        decision = self.call("select")
        self.assertEqual(decision["method"], "short")
        for key, value in self.inputs.items():
            self.assertEqual(decision[key], value)
        for missing in NOTE:
            with self.assertRaises(Blocked):
                self.call("plan", guarantees={"display": NOTE | {missing: ""}})
        plan = self.call("plan", guarantees={"display": NOTE})
        self.assertRegex(plan["digest"], "^[a-f0-9]{64}$")
        self.assertEqual(plan["guarantees"]["display"], NOTE)
        self.assertEqual(self.call("read"), plan)

    def test_calibration(self):
        self.start()
        marker = "private caption risk"
        receipt = self.assess(defect=marker)
        for result in (receipt, self.open(), dispatch(self.controller, {"action": "status"})):
            self.assertNotIn(marker, json.dumps(result))
        with self.assertRaises(Blocked):
            self.call("select")
        with self.assertRaises(Blocked):
            self.assess(True, actor=self.author)
        with self.assertRaises(Blocked):
            self.assess(True, scope="f" * 64)
        self.assess(True, triggers=["unresolved"])
        with self.assertRaises(Blocked):
            self.call("select")
        self.assertEqual(self.call("select", resolution="harm remains unresolved")["method"], "full")
        self.inputs.update(leaf="adjacent")
        self.inputs.pop("revision")
        self.open()
        self.assess(True, triggers=["unresolved"])
        self.assess()
        decision = self.call("select", resolution="caption cannot affect the amount",
                             resolved_material_risk=True)
        self.assertEqual(decision["method"], "short")
        self.assertEqual(decision["assessments"]["reviewer"]["assessment"]["triggers"], ["unresolved"])

    def test_revealed_resolution_cannot_approve_replacement_risk(self):
        self.start()
        self.assess()
        self.assess(True, triggers=["unresolved"], effect="misleading caption")
        self.assertEqual(self.call("reveal")["reviewer"]["assessment"]["effect"], "misleading caption")
        stale = dict(self.inputs, resolution="caption cannot affect the amount",
                     resolved_material_risk=True)
        self.inputs.update(self.call("expose", actor=self.reviewer))
        self.assess(True, actor=uuid4().hex, triggers=["unresolved"], effect="irrecoverable loss")
        with self.assertRaises(Blocked):
            self.call("select", **stale)
        self.assertEqual(self.call("reveal")["reviewer"]["assessment"]["effect"], "irrecoverable loss")
        self.assertEqual(self.call("select", resolution="loss remains possible")["method"], "full")

    def test_exposure(self):
        self.start()
        self.assess()
        self.assess(True)
        self.call("expose", actor=self.reviewer)
        with self.assertRaises(Blocked):
            self.call("select")
        with self.assertRaises(Blocked):
            self.assess(True)
        with self.assertRaises(Blocked):
            self.assess(True, actor=uuid4().hex, qualified=False)
        self.assess(True, actor=uuid4().hex)
        selected = self.call("select")
        self.assertNotEqual(selected["assessments"]["reviewer"]["actor"], self.reviewer)
        self.assertIn(self.reviewer, json.dumps(self.controller.lease.read()))

    def test_reviewer_only_risk_requires_fresh_challenge_after_exposure(self):
        self.start(False)
        self.assess()
        self.assess(True, triggers=["data-loss"], omissions=["archive"])
        self.call("expose", actor=self.reviewer)
        with self.assertRaises(Blocked):
            self.call("select")
        self.assess(True, actor=uuid4().hex, triggers=["data-loss"], omissions=["archive"])
        decision = self.call("select", resolution="cannot restore history", resolved_material_risk=False)
        self.assertEqual(decision["method"], "full")
        with self.assertRaises(Blocked):
            self.call("plan", guarantees={"archive": NOTE | dict(critical=True, consequence="loss")})

    def test_reviewer_only_risk_cannot_be_downgraded(self):
        self.start()
        self.assess()
        self.assess(True, triggers=["charging-input", "unresolved"])
        decision = self.call("select", resolution="caption safe, charging input remains",
                             resolved_material_risk=True)
        self.assertEqual(decision["method"], "full")
        self.assertEqual(decision["triggers"], ["charging-input"])

    def test_amendment(self):
        self.start(False)
        self.assess()
        self.call("select")
        plan = self.call("plan", guarantees={"display": NOTE})
        self.project.publish("# Unrelated\n" + ON.replace("yes", "no"))
        self.assertEqual(self.call("read"), plan)
        for stale in (dict(policy_digest="0" * 64), dict(generation=1), dict(scope="b" * 64)):
            with self.assertRaises(Blocked):
                self.call("read", **stale)
        record = self.controller.lease.read()
        record["testing_evidence"] = {"title": {"red": "prior observation"}}
        self.controller.lease.write(record)
        previous = self.inputs.copy()
        self.inputs["scope"] = "b" * 64
        self.call("amend", reason="include changed units")
        with self.assertRaises(Blocked):
            self.call("read", **previous)
        self.inputs.pop("revision")
        self.open()
        with self.assertRaises(Blocked):
            self.call("select")
        self.assertNotEqual(previous["revision"], self.inputs["revision"])
        current = self.controller.lease.read()
        self.assertIn(plan["digest"], json.dumps(current))
        self.assertIn("prior observation", json.dumps(current))
        self.assertNotIn("title", current.get("testing_evidence", {}))

    def test_full_plan(self):
        self.start()
        self.assess(triggers=["calculation-units", "operational"])
        self.assess(True, omissions=["history"], triggers=["calculation-units", "operational"])
        self.call("select")
        expected = dict(value="1.23", source="manual cents conversion", independent=True)
        service = dict(workload="100 requests/s", threshold="p95 under 1s", source="load trace")
        amounts = NOTE | dict(critical=True, consequence="wrong charge", calculation=expected)
        history = NOTE | dict(critical=True, consequence="archive unavailable", operational=service)
        def plan(first, second, dispositions):
            return self.call("plan", guarantees=dict(amount=first, history=second),
                             dispositions=dispositions)
        resolved = {"history": "cover archive separately"}
        with self.assertRaises(Blocked):
            plan(amounts, history, {})
        for key in service:
            with self.assertRaises(Blocked):
                plan(amounts, history | dict(operational=service | {key: ""}), resolved)
        for invalid in (None, expected | dict(independent=False), expected | dict(source="")):
            with self.assertRaises(Blocked):
                plan(amounts | dict(calculation=invalid), history, resolved)
        accepted = plan(amounts, history, resolved)
        self.assertEqual(accepted["dispositions"], resolved)
        self.assertEqual(accepted["guarantees"]["amount"]["calculation"], expected)


if __name__ == "__main__":
    unittest.main()
