#!/usr/bin/env python3
"""Check the terminal preview branches using only local disposable inputs."""
import hashlib
import os
from pathlib import Path
import re
import runpy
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
    if name == "spec-run":
        operations = re.findall(r"`(mode|preflight|route|reconcile)`", section)
        if operations != ["mode", "preflight", "route", "reconcile"] or not all(
                phrase in section for phrase in ("both modes", "per repository", "with a plan",
                                                 "omit `--allow-pr` from `repo-set.py preflight`")):
            raise ValueError("missing local repository preview")
    return section, labels


def snapshot(root):
    result = {}
    for path in root.rglob("*"):
        stat = path.lstat()
        content = (os.readlink(path) if path.is_symlink() else
                   hashlib.sha256(path.read_bytes()).digest() if path.is_file() else None)
        result[path.relative_to(root)] = stat.st_mode, stat.st_size, stat.st_mtime_ns, content
    return result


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

    def test_repository_preview(self):
        source = (ROOT / "workflows/spec-run.md").read_text()
        section, _ = branch("spec-run", source)
        with self.assertRaises(ValueError):
            branch("spec-run", source.replace("`reconcile`", "reconcile"))
        helpers = runpy.run_path(str(ROOT / "scripts/check-repo-set.py"))
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            fixture = helpers["Fixture"](base)
            fixture.env.update(GIT_OPTIONAL_LOCKS="0", GIT_ALLOW_PROTOCOL="file")
            backend = fixture.repo("backend", remote=False)
            fixture.repo("frontend", remote=False)
            head = fixture.head(backend)
            fixture.git(backend, "checkout", "-qb", "feat/watchlist-api")
            tip = fixture.commit(backend, "api.py", "feat: add watchlist")
            fixture.git(backend, "checkout", "-q", "dev")
            plan = fixture.write_plan()
            fixture.write_descriptions()
            state = fixture.write_state(helpers["block"](
                "T-01", "backend", "feat/watchlist-api", "dev", head, [(tip[:12], "feat: add watchlist")]))
            (fixture.home / "registry").write_text(str(fixture.root))
            for name in ("gh", "curl", "push", "build"):
                stub = base / name
                stub.write_text('#!/bin/sh\ntouch "$HOME/forbidden"\nexit 1\n')
                stub.chmod(0o700)
            before = snapshot(base)

            def check(operation, *args):
                code, report = helpers["run_helper"](fixture, operation, *args, path_prefix=base)
                self.assertEqual(code, 0, report)
                self.assertEqual(before, snapshot(base))
                return report

            self.assertEqual(check("mode", "--root", str(backend))["mode"], "single-repository")
            args = ["--root", str(fixture.root), "--state", str(state)]
            mode, preflight, route, reconcile = re.findall(r"`(mode|preflight|route|reconcile)`", section)
            self.assertEqual(check(mode, *args)["mode"], "multi-repository")
            local = check(preflight, *args)
            self.assertEqual(local["publication"], "not-authorized")
            self.assertEqual([repo["name"] for repo in local["repositories"]], ["backend", "frontend"])
            self.assertEqual(check(route, *args, "--plan", str(plan))["stacks"],
                             {"backend": ["T-01", "T-02"], "frontend": ["T-03", "T-04"]})
            self.assertEqual(check(reconcile, *args)["checkpoints"][0]["result"], "consistent")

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

            before = snapshot(home)
            for name in LABELS:
                text, labels = branch(name, (ROOT / "workflows" / (name + ".md")).read_text())
                for value in ("local.md", "missing.md", "https://example.invalid"):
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
                    if name == "spec-run":
                        self.assertIn("publication", uncertain)
                    elif value == "missing.md":
                        self.assertIn("missing", uncertain)
                    if name == "bugfix":
                        self.assertIn("reproduction", uncertain)
                        if "://" in value:
                            self.assertIn("URL", uncertain)
                    self.assertEqual(before, snapshot(home))


if __name__ == "__main__":
    unittest.main(verbosity=2)
