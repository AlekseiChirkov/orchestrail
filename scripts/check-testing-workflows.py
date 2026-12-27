#!/usr/bin/env python3
"""Qualify both installed instruction sets against their selected delivery source."""

import json
import os
import runpy
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
GUIDE = "docs/testing-methods-v1.md"


HOOKS = {
    "discovery-decompose": ("Planning", "## Instructions"),
    "atomic-execution-tests": ("Test authoring", "## Step 2 — Derive the test plan"),
    "atomic-execution-implement": ("Implementation", "## Execute Steps"),
    "atomic-execution-repair": ("Repairs", "## Reproduce"),
    "atomic-validation-close": ("Leaf closure", "## Instructions"),
    "validation-create-fixes": ("Fix plans", "## Instructions"),
    "validation-execute-fixes": ("Fix evidence", "## Instructions"),
    "composite-validation": ("Combined guarantees", "## Step 1 — Integration check"),
    "validation-contract": ("Contract acceptance", "## Instructions"),
    "spec-run": ("Dispatch", "## Step 0 — Preflight and resume"),
    "execution-execute": ("Dispatch", "## Instructions"),
    "deliver-spec": ("Delivery", "## Stage 2 — Development"),
    "rule-contract-delivery": ("Delivery", "## Child handoffs"),
    "rule-contract-quick-execution": ("Quick", "**MANDATORY on the quick path"),
    "rule-contract-repair-loop": ("Repairs", "0. **Step 0.**"),
}
METER = runpy.run_path(str(ROOT / "scripts/measure-context.py"))
METHOD = "rules/contract-test-method.md"


class MethodLoads(unittest.TestCase):
    def test_method_switch(self):
        self.assertEqual(METER["condition_registry"](ROOT)["method.policy"], {"off", "v1"})
        for skill in HOOKS:
            path = ("rules/" + skill[5:] if skill.startswith("rule-") else "workflows/" + skill) + ".md"
            with self.subTest(path=path):
                self.assertEqual(METER["validate_load_declaration"](ROOT, path), [])
                loads = METER["parse_load_declaration"]((ROOT / path).read_text(), path)
                self.assertFalse(any(row.path == METHOD for row in loads.mandatory))
                edge, = [row for row in loads.conditional if row.path == METHOD]
                evaluate = METER["evaluate_condition"]
                self.assertIs(evaluate(edge.condition, {"method.policy": "off"}), False)
                self.assertIs(evaluate(edge.condition, {"method.policy": "v1"}), True)
                self.assertIsNone(evaluate(edge.condition, {}))
                self.assertEqual(edge.on_unknown, "load")

    def test_standalone_policy_read_only(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            runbook = root / ".ai/context/runbook.md"
            runbook.parent.mkdir(parents=True)

            def check(expected):
                result = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/testing-advisory.py"),
                                         "--root", str(root), "--policy"], capture_output=True, text=True)
                self.assertEqual(result.returncode, 1 if expected is None else 0, result.stderr)
                self.assertEqual(json.loads(result.stdout).get("result"), expected)
                self.assertFalse((root / ".git/orchestrail-testing-advisory").exists())

            def git(*args):
                subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                                "-c", "commit.gpgSign=false", "-c", "core.hooksPath=/dev/null",
                                *args], cwd=root, check=True, capture_output=True)

            check("off")
            git("init", "-q")
            check("off")
            git("commit", "-qm", "Empty", "--allow-empty")
            check("off")
            section = "## Testing method policy\ntesting-methods: "
            runbook.write_text(section + "v1\ncalibration: yes\n")
            check("off")
            for text, expected in [(section + "off\n", "off"),
                                   (section + "v1\ncalibration: no\n", "v1"),
                                   ((section + "off\n") * 2, None)]:
                runbook.write_text(text)
                git("add", "--", ".ai/context/runbook.md")
                git("commit", "-qm", "Change policy")
                check(expected)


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
                self.check_method_routes(read)

    def check_method_routes(self, read):
        owner = read("rule-contract-test-method")
        self.assertIn("testing-advisory.py", read("rule-contract-test-policy"))
        for skill in ("select", "review", "evidence", "pilot"):
            self.assertIn("/test-method-" + skill, read("test-method-" + skill))
        for name, (section, boundary) in HOOKS.items():
            with self.subTest(hook=name):
                header, body = read(name).split("---", 2)[1:]
                self.assertIn('condition: "method.policy == v1"', header)
                self.assertIn("path: " + METHOD, header)
                citation = "contract-test-method → ## " + section
                self.assertEqual(owner.splitlines().count("## " + section), 1)
                self.assertIn(boundary, body)
                self.assertIn(citation, body.split(boundary, 1)[0])
        self.assertIn("testing-policy", read("deliver-spec"))
        self.assertIn("Only for `v1` append `--repair-policy bounded-local`", read("deliver-spec"))
        for phrase in ("fresh leaf reviewer", "before any new test", "shared reviewer",
                       "candidate reviewer", "missing role", "original baseline",
                       "Testing evidence for <leaf> is unresolved: <guarantee>",
                       "before the first child", "after GREEN", "before closure"):
            self.assertIn(phrase, " ".join(owner.split()))
        self.assertIn("leaf-quality", read("spec-run"))

    def test_installed_method_routes(self):
        for skills, source in self.sources.items():
            with self.subTest(package=skills.parent.name):
                self.assertEqual(source, ROOT)
                self.check_method_routes(lambda name: (skills / name / "SKILL.md").read_text())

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
