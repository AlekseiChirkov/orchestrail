#!/usr/bin/env python3
"""Check the terminal preview branches using only local disposable inputs."""
import hashlib
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
STOP = "**Stop after the dry-run report.**"
LABELS = {
    "discovery": ("Resolved spec", "Task directory", "Children", "Derived analysis"),
    "bugfix": ("Task directory", "Quick-gate verdict", "Reproduction test", "Reproduction result"),
    "spec-run": ("Local preflight", "Current plan", "Proposed stack"),
}


def branch(name, source):
    header, body = source.split("---\n", 2)[1:]
    mandatory = header.split("  conditional:")[0]
    load = '    - path: rules/contract-dry-run.md\n      sections: ["## Dry-run contract"]'
    if load not in mandatory or not re.search(r"^Invocation: .*\[--dry-run\]", body, re.M):
        raise ValueError("missing argument or section load")
    before, preview = body.split("## Dry-run\n")
    if not re.fullmatch(r'Load the sources in .*\n\nInvocation: [^\n]+\n\nParse local arguments first[.] For `--dry-run` go directly to Dry-run[.] Otherwise skip it[.]\n\n', before):
        raise ValueError("preview must precede ordinary actions")
    section = re.split(r"^## ", preview, maxsplit=1, flags=re.M)[0].strip()
    if not section.endswith(STOP) or "contract-dry-run → ## Dry-run contract" not in section:
        raise ValueError("missing terminal contract")
    labels = re.findall(r"^\d+\. `([^`]+)`", section, re.M)
    if tuple(labels) != LABELS[name] or "Uncertain" not in section:
        raise ValueError("missing preview decision")
    return section, labels


class Preview(unittest.TestCase):
    def test_contract(self):
        rule = (ROOT / "rules/contract-dry-run.md").read_text()
        self.assertRegex(rule, r"^---\ndescription: .+\nload: on-demand\n---\n\n## Dry-run contract\n")
        self.assertEqual(re.findall(r"^([1-7])\. \*\*(.+?)\.\*\*", rule, re.M), list(zip("1234567",
                         ("Reads", "No writes", "Telemetry only", "No execution", "Report", "Uncertain", "No resume state"))))
        for value in ("GIT_OPTIONAL_LOCKS=0", "Inputs read", "Would write", "Would run", "Next command",
                      "--step dry-run --outcome skipped --note approximate", "no web request"):
            self.assertIn(value, rule)

    def test_routes(self):
        for name in LABELS:
            source = (ROOT / "workflows" / (name + ".md")).read_text()
            branch(name, source)
            with self.assertRaises(ValueError):
                branch(name, source.replace(STOP, "Continue."))
            with self.assertRaises(ValueError):
                branch(name, source.replace("Parse local arguments first.", "Write state. Parse local arguments first."))

    def test_local_decisions(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            project = home / "project"
            project.mkdir()
            env = dict(os.environ, HOME=str(home), GIT_OPTIONAL_LOCKS="0", GIT_CONFIG_GLOBAL=os.devnull)
            subprocess.run(["git", "init", "-q", project], check=True, env=env)
            (home / "registry").write_text(str(project))
            (project / ".ai").mkdir()
            (project / ".ai/state").write_text("initial")
            (project / "local.md").write_text("local input")
            for name in ("gh", "curl", "push", "build"):
                stub = home / name
                stub.write_text('#!/bin/sh\ntouch "$HOME/forbidden"\nexit 1\n')
                stub.chmod(0o700)
            env["PATH"] = str(home) + os.pathsep + env["PATH"]

            def snapshot():
                return {p.relative_to(home): hashlib.sha256(p.read_bytes()).digest()
                        for p in home.rglob("*") if p.is_file()}

            before = snapshot()
            for name in LABELS:
                text, labels = branch(name, (ROOT / "workflows" / (name + ".md")).read_text())
                for value in ("local.md", "missing.md", "https://example.invalid"):
                    for multi in (False, True):
                        uncertain = []
                        for label in labels:
                            decision = text.split("`" + label + "`", 1)[1].split("\n\n", 1)[0]
                            if label in ("Task directory", "Resolved spec") and "missing" in decision:
                                if not (project / value).is_file():
                                    uncertain.append("missing")
                            if label == "Task directory" and "URL" in decision and "://" in value:
                                uncertain.append("URL")
                            if label == "Reproduction result" and "Uncertain" in decision:
                                uncertain.append("reproduction")
                            if label == "Local preflight":
                                self.assertIn("git status", decision)
                                subprocess.run(["git", "status", "--porcelain"], cwd=project,
                                               check=True, env=env, capture_output=True)
                                if "--allow-pr" in decision and "authentication" in decision:
                                    uncertain.append("publication")
                            if label == "Proposed stack" and multi:
                                self.assertIn("per repository", decision)
                                self.assertIn("omit `--allow-pr`", decision)
                        if name == "spec-run":
                            self.assertIn("publication", uncertain)
                        elif value == "missing.md":
                            self.assertIn("missing", uncertain)
                        if name == "bugfix":
                            self.assertIn("reproduction", uncertain)
                            if "://" in value:
                                self.assertIn("URL", uncertain)
                        self.assertEqual(before, snapshot())


if __name__ == "__main__":
    unittest.main(verbosity=2)
