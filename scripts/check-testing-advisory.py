#!/usr/bin/env python3
"""Exercise private advisory planning and the durable comparison ledger."""

import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

from testing_pilot import Pilot

HERE = Path(__file__).resolve().parent
methods = runpy.run_path(str(HERE / "check-testing-methods.py"))
pilot = runpy.run_path(str(HERE / "check-testing-pilot.py"))


class Commands(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.task = self.root / "task"
        self.task.mkdir()
        self.ledger = self.root / "ledger"
        self.config = self.root / "protocol"

    def invoke(self, script, args, request, expected=True):
        response = subprocess.run([sys.executable, "-B", str(HERE / script), *args], input=json.dumps(request),
                                  text=True, capture_output=True, timeout=5)
        self.assertEqual(response.returncode, 0 if expected else 1, response.stderr + response.stdout)
        return json.loads(response.stdout).get("result")

    def advisory(self, request, expected=True):
        return self.invoke("testing-advisory.py", ["--root", self.root, "--task", self.task], request, expected)

    def test_advisory(self):
        subprocess.run(["git", "init", "-q", self.root], check=True)
        subprocess.run(["git", "-C", self.root, "-c", "user.name=Test", "-c", "user.email=t@example.invalid",
                        "commit", "-qm", "baseline", "--allow-empty"], check=True)
        status = self.advisory({"action": "status"})
        self.assertEqual(status["declaration"], "off")
        policy = status["testing_policy"]
        req = dict(action="testing-method", leaf="quick", scope="a" * 64, generation=policy["generation"],
                   policy_digest=policy["digest"])
        req.update(self.advisory(dict(req, op="open")))
        self.advisory(dict(req, op="seal", role="author", actor="writer", blind=True,
                           qualified=True, assessment=methods["RISK"]))
        self.assertEqual(self.advisory(dict(req, op="select"))["method"], "short")
        self.advisory(dict(req, op="plan", guarantees={"label": methods["NOTE"]}))
        current = self.advisory({"action": "status"})
        self.assertNotIn("assessments", json.dumps(current))
        self.advisory({"action": "testing-candidate"}, False)
        self.assertEqual(self.advisory({"action": "renew"})["testing_policy"]["generation"], 1)
        path, = (self.root / ".git/orchestrail-testing-advisory").glob("*.json")
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(len(json.loads(path.read_text())["testing_history"]), 1)
        self.assertFalse((self.root / ".git/orchestrail-delivery").exists())

    def test_short_panel(self):
        config = dict(pilot["protocol"](), panel="short")
        for task in config["tasks"].values():
            task.update(triggers=[])
            for fault in task["faults"].values():
                fault.update(severity="minor")
        self.assertIsNone(Pilot(config).report()["short"])
        config["tasks"]["access"]["triggers"] = ["data-loss"]
        with self.assertRaises(ValueError):
            Pilot(config)

    def test_replay(self):
        self.config.write_text(json.dumps(pilot["protocol"]()))
        args = [self.config, "--ledger", self.ledger]
        self.invoke("testing-pilot.py", args + ["begin"], dict(risk="access", arm="enabled", author="writer"))
        report = self.invoke("testing-pilot.py", args + ["report"], {})
        self.assertFalse(report["rollout"])
        self.assertEqual(report, self.invoke("testing-pilot.py", args + ["report"], {}))
        self.config.write_text(self.config.read_text() + " ")
        self.invoke("testing-pilot.py", args + ["report"], {}, False)
        self.config.write_text(self.config.read_text().strip())
        self.ledger.write_text(self.ledger.read_text().replace("writer", "other"))
        self.invoke("testing-pilot.py", args + ["report"], {}, False)


if __name__ == "__main__":
    unittest.main()
