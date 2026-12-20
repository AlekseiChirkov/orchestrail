#!/usr/bin/env python3
"""Exercise the evaluator with isolated synthetic checks and independent reviews."""

from importlib.util import find_spec
import subprocess
import sys
import unittest


ARMS = ("ordinary", "enabled", "bmad")
CHECK = b"import sys\nassert sys.argv[1] == 'valid', 'bound'\n"


def protocol():
    return dict(evaluator="panel", baseline="rev", tools="python3.12",
                methods=dict(zip(ARMS, ("local-1", "v1", "bmad-2/tea-1"))),
                roles={"author": ["a", "high"], "reviewer": ["b", "medium"]},
                budget="60 seconds", window="14 days", acceptance="all limits pass",
                tasks={risk: dict(task=name, requirements="reject invalid", interface="argv",
                                  healthy="valid", faults={"invalid": dict(
                                      severity="critical", mandatory=True, assertion="bound",
                                      behavior="reject", consequence=harm)})
                       for risk, name, harm in [("access", "deny", "data leak"),
                                                ("operational", "cap", "overload")]})


def observation(healthy="pass", faulty="fail", assertion="bound"):
    return dict(healthy=healthy, faulty=faulty, assertion=assertion)


class Comparison(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(find_spec("testing_pilot"), "missing matched pilot evaluator")
        from testing_pilot import Pilot
        self.create = Pilot
        self.plan = protocol()
        self.pilot = Pilot(self.plan)

    def attempt(self, risk="access", arm="enabled", control=None, **fields):
        self.pilot.begin(risk, arm, risk + arm)
        digest = self.pilot.seal(risk, arm, CHECK)
        record = dict(digest=digest, seconds=10, tokens=20, tests=2, guarantees=["limit"],
                      runtime=1, routing_errors=0, status="accepted",
                      controls={"invalid": control or observation()})
        self.pilot.finish(risk, arm, fields.pop("reviewer", "independent"), {**record, **fields})

    def row(self, risk="access", arm="enabled"):
        return self.pilot.report()["attempts"][risk][arm]

    def test_shared_panel(self):
        self.plan["tasks"]["access"]["faults"].clear()
        for risk in ("access", "operational"):
            for arm in ARMS:
                self.pilot.begin(risk, arm, risk + arm)
                digest = self.pilot.seal(risk, arm, CHECK)
                healthy, bad = [subprocess.run([sys.executable, "-I", "-c", CHECK, value],
                                               capture_output=True) for value in ("valid", "invalid")]
                self.assertEqual(healthy.returncode, 0)
                self.assertIn(b"AssertionError: bound", bad.stderr)
                self.pilot.finish(risk, arm, "independent", dict(
                    digest=digest, seconds=8, tokens=16, tests=1, guarantees=["limit"],
                    runtime=1, routing_errors=0, status="accepted", controls={"invalid": observation()}))
                self.assertEqual(self.row(risk, arm)["detections"], ["invalid"])
        report = self.pilot.report()
        self.assertTrue(report["comparable"])
        self.assertIsNone(report["short"])
        self.assertFalse(report["rollout"])
        self.assertEqual(report["protocol"]["window"], "14 days")

    def test_incomplete_cost(self):
        self.attempt(status="timeout", seconds=30, controls={}, runtime=None)
        self.attempt("operational")
        self.attempt(arm="ordinary", status="terminated", tokens=None,
                     control=observation("nonportable", None))
        report = self.pilot.report()
        self.assertEqual(set(report["totals"]), set(ARMS))
        self.assertFalse(report["comparable"])
        self.assertFalse(report["rollout"])
        self.assertEqual(self.row()["seconds"], 30)
        self.assertIsNone(self.row()["runtime"])
        self.assertEqual(self.row()["inconclusive"], {"invalid": "timeout"})
        self.assertEqual(self.row(arm="ordinary")["inconclusive"], {"invalid": "nonportable"})
        self.assertIsNone(report["totals"]["ordinary"]["seconds_per_accepted"])
        self.assertIsNone(report["totals"]["ordinary"]["tokens"])
        total = report["totals"]["enabled"]
        self.assertEqual((total["seconds_per_accepted"], total["tokens_per_accepted"]), (40, 40))
        row = self.row("operational")
        self.assertEqual((row["tests"], row["guarantees"], row["routing_errors"]), (2, ["limit"], 0))

    def test_freeze(self):
        with self.assertRaises(ValueError):
            self.create(dict(protocol(), methods={"enabled": "v1"}))
        with self.assertRaises(ValueError):
            self.pilot.begin("access", "ordinary", "panel")
        self.pilot.begin("access", "enabled", "writer")
        with self.assertRaises(ValueError):
            self.pilot.finish("access", "enabled", "reader", {"controls": {"invalid": observation()}})
        self.pilot.seal("access", "enabled", CHECK)
        with self.assertRaises(ValueError):
            self.pilot.seal("access", "enabled", CHECK + b"\n")
        with self.assertRaises(ValueError):
            self.attempt(arm="ordinary", digest="stale")
        with self.assertRaises(ValueError):
            self.attempt(arm="bmad", seconds=-1)

    def test_fault_severity_before_intake(self):
        for severity, mandatory in (("critical", False), ("Critical", True),
                                    ("CRITICAL", False), ("unknown", True)):
            with self.subTest(severity=severity, mandatory=mandatory):
                plan = protocol()
                plan["tasks"]["access"]["faults"]["invalid"].update(
                    severity=severity, mandatory=mandatory)
                with self.assertRaises(ValueError):
                    self.create(plan)

    def test_independent_review(self):
        with self.assertRaises(ValueError):
            self.attempt(reviewer="accessenabled")

    def test_uncertain_settings(self):
        self.plan["roles"]["author"] = [None, None]
        self.pilot = self.create(self.plan)
        for risk in self.plan["tasks"]:
            for arm in ARMS:
                self.attempt(risk, arm, tokens=None)
        self.assertFalse(self.pilot.report()["comparable"])
        self.assertIsNone(self.pilot.report()["totals"]["enabled"]["tokens_per_accepted"])

    def test_assertion(self):
        self.attempt(control=observation("fail"))
        self.assertEqual(self.row()["false_failures"], ["invalid"])
        self.assertFalse(self.row()["detections"])
        self.attempt(arm="ordinary", control=observation(assertion="unrelated"))
        self.assertFalse(self.row(arm="ordinary")["detections"])
        self.attempt(arm="bmad", control=observation(faulty="timeout"))
        self.assertEqual(self.row(arm="bmad")["inconclusive"], {"invalid": "timeout"})

    def test_local_recovery(self):
        for cause in ("selection", "design"):
            self.pilot = self.create(protocol())
            self.attempt(control=observation(faulty="pass"), cause=cause, scope="local")
            self.assertEqual(self.row()["serious_misses"], ["invalid"])
            self.assertEqual(self.pilot.report()["suspended"], ["access"])
            self.assertEqual(self.pilot.report()["totals"]["enabled"]["accepted"], 0)
            self.attempt("operational")
            key = ("access", "enabled", "invalid")
            proof = dict(original=observation(), fresh=observation(), case="another denial",
                         correction="check denied request", reviewer="audit")
            for patch in (dict(reviewer="accessenabled"), dict(case="deny"),
                          dict(original=observation(faulty="pass")), dict(fresh=observation("fail")),
                          dict(correction="")):
                with self.assertRaises(ValueError):
                    self.pilot.recover(*key, **{**proof, **patch})
            if cause == "selection":
                for version in (None, "v1"):
                    with self.assertRaises(ValueError):
                        self.pilot.recover(*key, **proof, version=version)
                proof["version"] = "v2"
            self.assertEqual(self.pilot.report()["suspended"], ["access"])
            self.pilot.recover(*key, **proof)
            self.assertFalse(self.pilot.report()["suspended"])
            self.assertEqual(self.row()["recovery"]["invalid"]["correction"], proof["correction"])
            self.assertEqual(self.row()["serious_misses"], ["invalid"])

    def test_shared_hold(self):
        for fields in ({}, dict(cause="fixture", scope="shared")):
            self.pilot = self.create(protocol())
            self.attempt(control=observation(faulty="pass"), **fields)
            self.assertEqual(self.pilot.report()["suspended"], ["project"])
            with self.assertRaises(ValueError):
                self.pilot.begin("operational", "enabled", "another")
            self.attempt("operational", "ordinary")

    def test_multiple_holds(self):
        panel = self.plan["tasks"]["access"]["faults"]
        panel["second"] = dict(panel["invalid"], assertion="other")
        self.pilot = self.create(self.plan)
        self.attempt(seconds=11.5, tokens=None, controls={
            "invalid": observation(), "second": observation(assertion="other")})
        self.attempt(arm="ordinary", controls={"invalid": observation(faulty="pass"),
                                                "second": observation("pass", "pass", "other")})
        gains = self.pilot.report()["gains"]
        self.assertEqual({g["fault"] for g in gains}, set(panel))
        self.assertEqual(gains[0]["incremental"], {"seconds": 1.5, "tokens": None})
        for name, expected in (("invalid", ["project"]), ("second", [])):
            control = observation(assertion=panel[name]["assertion"])
            self.pilot.recover("access", "ordinary", name, original=control, fresh=control,
                               case="another " + name, correction="check denial", cause="design",
                               reviewer="audit")
            self.assertEqual(self.pilot.report()["suspended"], expected)


if __name__ == "__main__":
    unittest.main()
