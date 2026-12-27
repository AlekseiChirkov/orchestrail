#!/usr/bin/env python3
"""Standalone generation and publication acceptance checks."""
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1]
GEN = "scripts/gen-docs.py"
MANIFEST = "docs/reference/manifest.json"
JOURNAL = "docs/reference/.gen-docs.journal.json"
COMMANDS = "docs/reference/commands.md"
FLOW = "workflows/demo.md"
CAP = "harness/alpha/capabilities.md"
BODY = "harness/alpha/always-on.md"
CORE = "templates/always-on-core.md"


class Generator(unittest.TestCase):
    def put(self, name, text):
        target = self.root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def read(self, name):
        return (self.root / name).read_text(encoding="utf-8")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.env = dict(PATH=os.environ["PATH"], HOME=str(self.root / "home"),
                        XDG_CONFIG_HOME=str(self.root / "config"), XDG_STATE_HOME=str(self.root / "state"))
        self.assertTrue((SOURCE / GEN).is_file(), "The standalone generator is missing")
        self.put(GEN, (SOURCE / GEN).read_text())
        self.put(CORE, "shared\n")
        for name in ("alpha", "beta"):
            self.put(f"harness/{name}/deploy.env", "")
            self.put(f"harness/{name}/always-on-header.md", name + "\n")
            self.put(f"harness/{name}/capabilities.md", "declaration\n")
        self.put(CAP, "name: git\nstate: yes\nruntime: local\nverified: 2024-02-29\nevidence: test\n")
        self.put("docs/USAGE.md", "[a](reference/commands.md) [b](reference/statuses.md) "
                 "[c](reference/rules.md) [d](harness-matrix.md)\n")
        self.put(FLOW, """---
description: "demo # example"
phase: entry
step: "-"
reads:
  - "<task-dir>/state.md → ## Subtask Progress"
writes: []
called_by:
  - "demo"
loads:
  schema_version: 1
  mandatory: []
---
Invocation: `/demo`
Called by: `/demo` after `/other`.
""")
        self.put("rules/contract-phases.md", """---
description: phases
load: always
---
## Canonical Status Formats
Status values for task: `open` | `done`.
## Finalization
Status values for finalization: `complete`.
## Capabilities
| Behaviour | Workflow | Requires | Without it |
| --- | --- | --- | --- |
| Commit | demo | `git` | Stop |
""")

    def invoke(self, *args, status=0, code=None, **env):
        result = subprocess.run([sys.executable, "-I", GEN, "--root", str(self.root), *args],
                                cwd=self.root, env=self.env | env, capture_output=True, text=True, timeout=15)
        self.assertEqual(status, result.returncode, result.stderr)
        if code:
            self.assertIn(f"gen-docs: {code}:", result.stderr)
        return result

    def test_generation(self):
        self.invoke("--write")
        self.assertTrue(self.read(BODY).endswith("\n\nalpha\n\nshared\n\n" + self.read(CAP)))
        self.assertIn("| Commit | `git` | available | unavailable |", self.read("docs/harness-matrix.md"))
        self.assertIn("## Call cycles\n\n`/demo`", self.read(COMMANDS))
        self.assertEqual(6, len(json.loads(self.read(MANIFEST))["outputs"]))
        self.put(FLOW, self.read(FLOW) + "incidental prose\n")
        self.assertEqual("", self.invoke("--check").stdout)
        self.assertEqual("", self.invoke("--write", TZ="UTC").stdout)
        self.put("docs/USAGE.md", "| `/demo` | duplicate |\n")
        self.invoke("--check", status=1, code="usage-duplicate")

    def test_input_errors(self):
        original = self.read(FLOW)
        for part, replacement, code in [
            ("writes: []", "", "metadata-missing-field"),
            ("<task-dir>", "..", "metadata-invalid-value"),
            ("schema_version: 1", "schema_version: 2", "unsupported-schema-version"),
            ('"demo"', '"gone"', "missing-target"),
            ("Called by: `/demo`", "Called by: other", "metadata-conflict"),
            ("Invocation:", "Example:", "invocation-missing"),
            ("step:", "extra:", "metadata-unknown-field"),
            ("reads:", "phase: entry\nreads:", "metadata-duplicate-key"),
        ]:
            with self.subTest(code=code):
                self.put(FLOW, original.replace(part, replacement))
                self.invoke("--write", status=2, code=code)
                self.assertFalse((self.root / MANIFEST).exists())

    def test_recovery(self):
        self.invoke("--write")
        for fault in ("after-temp", "after-replace-1", "before-manifest", "before-journal-delete"):
            self.put(CORE, fault)
            self.invoke("--write", status=3, ORCHESTRAIL_GEN_DOCS_TEST_FAULT=fault)
            self.invoke("--check", status=3, code="publication-incomplete")
            self.invoke("--write")
            self.invoke("--check")
            self.assertFalse((self.root / JOURNAL).exists())

    def test_ownership(self):
        self.invoke("--write")
        self.put(BODY, "local")
        self.invoke("--check", status=1, code="output-edited")
        self.invoke("--write", status=3, code="ownership-conflict")
        self.assertIn("forced " + BODY, self.invoke("--write", "--force").stderr)
        (self.root / CAP).unlink()
        (self.root / "harness/alpha/deploy.env").unlink()
        self.invoke("--check", status=1, code="output-orphaned")
        self.invoke("--write")
        self.assertFalse((self.root / BODY).exists())

    def test_lock_and_safety(self):
        self.invoke("--write")
        with (self.root / "docs/reference/.gen-docs.lock").open() as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.invoke("--check", status=3, code="lock-held")
            self.invoke("--write", status=3, code="lock-held")
        (self.root / BODY).unlink()
        (self.root / BODY).symlink_to(self.root / CORE)
        self.invoke("--write", "--force", status=3, code="unsafe-output-path")
        self.put(CORE, "word " * 1201)
        self.invoke("--write", status=1, code="size-limit")

    def test_profile(self):
        self.put("profiles/local/always-on-fragment.md", "fragment\n\n")
        self.assertEqual("fragment\n", self.invoke("--profile", "local").stdout)
        self.invoke("--profile", "../local", status=2, code="usage")
        self.invoke("--profile", "missing", status=2, code="profile-not-found")


if __name__ == "__main__":
    unittest.main()
