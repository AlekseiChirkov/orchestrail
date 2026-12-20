#!/usr/bin/env python3
"""Qualify both installed instruction sets against their selected delivery source."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
GUIDE = "docs/testing-methods-v1.md"


class WorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        home = Path(temporary.name).resolve()
        cls.env = dict(HOME=str(home), PATH=os.environ["PATH"], TMPDIR=str(home),
                       GIT_CONFIG_GLOBAL=os.devnull, XDG_CONFIG_HOME=str(home / "config"),
                       XDG_STATE_HOME=str(home / "state"))
        cls.sources = {}
        packages = {"claude": "CLAUDE.md", "codex": "AGENTS.md"}
        for config in (ROOT / "harness").glob("*/deploy.env"):
            if config.parent.name not in packages or any(
                not line.split("=", 1)[1].startswith("$HOME/.") or ".." in line
                for line in config.read_text().splitlines()
                if line.startswith(("skills_dir=", "always_on_path="))
            ):
                raise ValueError("qualification requires isolated home adapters")
        subprocess.run([sys.executable, "-I", str(ROOT / "scripts/deploy-skills.py"),
                        "deploy", "--from", str(ROOT), "--hook-result", "{}"],
                       cwd=home, env=cls.env, check=True, stdout=subprocess.PIPE)
        for package, entry in packages.items():
            root = home / f".{package}"
            address, = [line.removeprefix("codegraph-helper: ")
                        for line in (root / entry).read_text().splitlines()
                        if line.startswith("codegraph-helper: ")]
            cls.sources[root / "skills"] = Path(json.loads(address)).parents[1]

    def test_packaged_routes(self) -> None:
        for skills, source in self.sources.items():
            with self.subTest(package=skills.parent.name):
                self.assertEqual(source, ROOT)
                for suite, cases in {
                    "policy": ["PolicyTests.test_disabled", "PolicyTests.test_invalid"],
                    "methods": ["MethodTests.test_full_plan", "MethodTests.test_exposure"],
                    "evidence": ["EvidenceTests.test_red", "EvidenceTests.test_wrong_failure",
                                 "EvidenceTests.test_drift"],
                    "candidate": ["CandidateTests.test_prefixes", "CandidateTests.test_race",
                                  "CandidateTests.test_exemption", "CandidateTests.test_renewal_after_skip"],
                }.items():
                    result = subprocess.run(
                        [sys.executable, "-B", str(source / f"scripts/check-testing-{suite}.py"), *cases],
                        cwd=skills, env=self.env, capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stderr)

                def read(name: str) -> str:
                    return (skills / name / "SKILL.md").read_text()

                delivery = read("deliver-spec")
                self.assertIn("unowned child run", delivery)
                self.assertIn("Apply this read-only route", read("spec-run"))
                self.assertIn("prior quick or unowned", read("rule-contract-delivery"))
                self.assertTrue("testing-policy" in delivery and GUIDE in delivery,
                                "missing conditional policy lookup and guide")
                for name, action in (
                    ("spec-run", "testing-policy"),
                    ("discovery-decompose", "testing-method"),
                    ("atomic-execution-tests", "testing-evidence"),
                    ("atomic-execution-implement", "testing-evidence"),
                    ("validation-contract", "testing-evidence"),
                    ("rule-contract-delivery", "testing-candidate"),
                ):
                    self.assertTrue(action in read(name), f"{name} missing {action}")

    def test_bound_guide(self) -> None:
        for skills, source in self.sources.items():
            with self.subTest(package=skills.parent.name):
                guide = (source / GUIDE).read_text()
                for action in ("testing-policy", "testing-method", "testing-evidence",
                               "accept-ready-stack", "testing-candidate", "reconcile-publication"):
                    self.assertTrue(f"`{action}`" in guide, f"missing {action} protocol")
                self.assertIn("testing-methods: off", (source / "docs/TESTING-METHODS.md").read_text())


if __name__ == "__main__":
    unittest.main()
