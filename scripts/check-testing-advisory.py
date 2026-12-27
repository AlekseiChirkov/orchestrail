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
        return json.loads(response.stdout)["result" if expected else "error"]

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

    def test_adopt(self):
        target = methods["MethodTests"]()
        self.addCleanup(target.doCleanups)
        target.start(False)
        self.root = target.project.repo.root
        self.task = self.root / "source-task"
        self.task.mkdir()
        status = self.advisory({"action": "status"})
        request = dict(target.inputs, action="testing-method", leaf="source")
        request.pop("revision")
        request.update(self.advisory(dict(request, op="open")))
        self.advisory(dict(request, op="seal", role="author", actor="writer", blind=True,
                           qualified=True, assessment=methods["RISK"]))
        self.advisory(dict(request, op="select"))
        prior = self.advisory(dict(request, op="plan", guarantees={"label": methods["NOTE"]}))
        target.inputs.pop("revision")
        ref = dict(record=status["record"], leaf="source", digest=prior["digest"])
        confirmation = dict(actor="writer", qualified=True, verdict="accept", reason="same source")
        with self.assertRaises(methods["Blocked"]):
            target.call("adopt", advisory=ref, confirmation=confirmation)
        confirmation.update(actor="fresh")
        adopted = target.call("adopt", advisory=ref, confirmation=confirmation)
        self.assertNotEqual(adopted["digest"], prior["digest"])
        self.assertEqual(adopted["adopted_from"], ref)
        self.assertNotIn("title", target.controller.lease.read().get("testing_evidence", {}))

    def test_live_snapshot(self):
        repo = methods["fixture"]["fixture"]["HandoffTests"]()
        repo.setUp()
        self.addCleanup(repo.doCleanups)
        self.root, self.task = repo.root, repo.task
        self.task.mkdir(parents=True)
        policy = self.advisory({"action": "status"})["testing_policy"]
        req = dict(action="testing-method", leaf="guide", scope="a" * 64, generation=policy["generation"],
                   policy_digest=policy["digest"])
        req.update(self.advisory(dict(req, op="open")))
        self.advisory(dict(req, op="seal", role="author", actor="writer", blind=True,
                           qualified=True, assessment=methods["RISK"]))
        self.advisory(dict(req, op="select"))
        plan = self.advisory(dict(req, op="plan", guarantees={"label": dict(methods["NOTE"], behavior="n-a")}))
        req = dict(action="testing-evidence", leaf="guide", decision_digest=plan["digest"])
        self.advisory(dict(req, op="designate", implementer="editor", baseline=repo.start, cases={}))
        product = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve() / "product"
        repo.git("worktree", "add", "--detach", str(product), repo.start)
        (product / "guide").write_text("Title")
        repo.git("-C", str(product), "add", "--", "guide")
        repo.git("-C", str(product), "commit", "-qm", "Add guide")
        run = self.advisory(dict(req, op="manual", root=str(product), justification="heading only",
                                 observation="read the rendered heading"))
        self.advisory(dict(req, op="review", digest=run["digest"], actor="reader", qualified=True,
                           verdict="accept", reasons={"label": "checked heading"}))
        accept = dict(req, op="accept", live_paths=["guide"])
        self.assertIn("guide", self.advisory(dict(accept, live_paths=[]), False))
        self.assertIn("guide", self.advisory(accept, False))
        live = repo.write("guide", "wrong")
        self.assertIn("guide", self.advisory(accept, False))
        live.write_text("Title")
        live.chmod(0o755)
        self.assertIn("guide", self.advisory(accept, False))
        live.chmod(0o644)
        index = self.root / ".git/index"
        before = repo.git("rev-parse", "HEAD"), index.read_bytes(), live.read_bytes()
        self.advisory(accept)
        self.assertEqual(before, (repo.git("rev-parse", "HEAD"), index.read_bytes(), live.read_bytes()))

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
