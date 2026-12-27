#!/usr/bin/env python3
"""Standalone generation and publication acceptance checks."""
import ast
import contextlib
import fcntl
import hashlib
import io
import runpy
from unittest.mock import patch
import time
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

    def embedded(self, *args):
        script = str(self.root / GEN)
        stream = io.BytesIO()
        with io.TextIOWrapper(stream, encoding="utf-8") as stdout, contextlib.redirect_stdout(stdout), \
                patch.object(sys, "argv", [script, "--root", str(self.root), *args]), \
                patch.dict(os.environ, self.env, clear=True):
            runpy.run_path(script, run_name="__main__")
            stdout.flush()
            return stream.getvalue()

    def test_offline_generation_and_profile_isolation(self):
        profiles = self.root / "profiles"
        fragment = "profiles/p1/always-on-fragment.md"
        self.put(fragment, "profile-only-marker\n\n")
        self.put("harness/beta/capabilities.md", self.read(CAP) + "\nModel B costs $99.\n")
        self.put(CAP, "\n".join(self.read(CAP).replace("name: git", "name: " + key) for key in
                                ("git", "hooks", "sub-agents", "concurrent-sub-agents", "worktrees", "agent-messaging")))
        accesses = []
        def observe(method):
            def recorded(path, *args, **kwargs):
                if path.is_relative_to(profiles):
                    accesses.append(path)
                return method(path, *args, **kwargs)
            return recorded
        with patch("socket.socket", side_effect=AssertionError("network access")) as network, \
                patch("subprocess.Popen", side_effect=AssertionError("process creation")) as process, \
                patch.object(Path, "stat", observe(Path.stat)), patch.object(Path, "open", observe(Path.open)), \
                patch.object(Path, "iterdir", observe(Path.iterdir)):
            self.embedded("--write")
            self.assertEqual(b"", self.embedded("--check"))
            self.assertEqual([], accesses)
            self.assertEqual(b"profile-only-marker\n", self.embedded("--profile", "p1"))
            self.assertIn(self.root / fragment, accesses)
            network.assert_not_called()
            process.assert_not_called()
        self.assertIn("| `hooks` | yes | unknown |", self.read("docs/harness-matrix.md"))
        self.assertIn("Model B costs $99.", self.read("harness/beta/always-on.md"))
        for item in json.loads(self.read(MANIFEST))["outputs"]:
            content = self.read(item["path"])
            self.assertNotIn("profile-only-marker", content)
            if item["path"].startswith("docs/"):
                self.assertNotIn("Model B costs $99.", content)
        self.assertNotIn("profiles/", self.read(MANIFEST))
        (self.root / fragment).unlink()
        (self.root / fragment).symlink_to(self.root / CORE)
        self.invoke("--profile", "p1", status=2, code="unsafe-input-path")

    def test_runtime_guard_precedes_standard_library_imports(self):
        module = ast.parse(self.read(GEN))
        imports = []
        for statement in module.body:
            if isinstance(statement, ast.If):
                self.assertEqual("runtime_guard(sys.version_info)", ast.unparse(statement.test))
                break
            if isinstance(statement, (ast.Import, ast.ImportFrom)):
                imports.append(ast.unparse(statement))
        self.assertEqual(["import sys"], imports)
        for node in ast.walk(module):
            if isinstance(node, ast.ImportFrom):
                self.assertIn(node.module.partition(".")[0], sys.stdlib_module_names)
            elif isinstance(node, ast.Import):
                for name in node.names:
                    self.assertIn(name.name.partition(".")[0], sys.stdlib_module_names)
        guard = runpy.run_path(str(self.root / GEN))["runtime_guard"]
        with contextlib.redirect_stderr(io.StringIO()) as errors:
            self.assertEqual(3, guard((3, 10)))
            self.assertIsNone(guard((3, 11)))
        self.assertIn("runtime-unavailable", errors.getvalue())

    def test_step_order_and_directory_independence(self):
        template = self.read(FLOW)
        for name, step in zip("abcdef", ("5", "4b", "2.5", "4a", "2", "4")):
            self.put(f"workflows/{name}.md", template.replace('step: "-"', f"step: {step}  "))
        self.invoke("--write")
        order = [row.split("|")[2].strip() for row in self.read(COMMANDS).splitlines() if row.startswith("| `/")]
        self.assertEqual(["-", "2", "2.5", "4", "4a", "4b", "5"], order)
        original = Path.iterdir
        with patch.object(Path, "iterdir", lambda path: reversed(list(original(path)))):
            self.assertEqual(b"", self.embedded("--check"))

    def test_source_change_during_render(self):
        resume = self.root / "resume"
        self.env["ORCHESTRAIL_GEN_DOCS_TEST_RESUME"] = str(resume)
        def edit(_):
            self.put(CORE, "changed")
            resume.touch()
        with patch("time.sleep", edit), contextlib.redirect_stderr(io.StringIO()) as errors, \
                self.assertRaises(SystemExit) as raised:
            self.embedded("--write")
        self.assertEqual(3, raised.exception.code)
        self.assertIn("input-changed", errors.getvalue())
        self.assertFalse((self.root / JOURNAL).exists())
        self.assertFalse((self.root / MANIFEST).exists())
        self.assertFalse((self.root / BODY).exists())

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

    def test_manifest_and_extracted_records(self):
        self.invoke("--write")
        receipt = json.loads(self.read(MANIFEST))
        sha = lambda path: hashlib.sha256((self.root / path).read_bytes()).hexdigest()
        self.assertEqual(receipt["generator"]["sha256"], sha(GEN))
        self.assertEqual(receipt["outputs"], sorted(receipt["outputs"], key=lambda item: item["path"]))
        for item in receipt["outputs"]:
            self.assertEqual(item["sha256"], sha(item["path"]))
        projected = {
            FLOW: dict(front_matter=dict(description="demo # example", phase="entry", step="-",
                       reads=["<task-dir>/state.md → ## Subtask Progress"], writes=[], called_by=["demo"],
                       loads=dict(schema_version=1, mandatory=[])), invocation="/demo", caller_names=["demo"]),
            "rules/contract-phases.md": dict(front_matter=dict(description="phases", load="always"),
                vocabularies=[dict(section="## Canonical Status Formats", subject="task", values=["open", "done"],
                                   meanings=[]),
                              dict(section="## Finalization", subject="finalization", values=["complete"], meanings=[])],
                behaviours=[dict(behaviour="Commit", requires=["git"])])
        }
        files = [CORE]
        for name in ("alpha", "beta"):
            projected[f"harness/{name}/deploy.env"] = dict(adapter_present=True)
            files.extend([f"harness/{name}/always-on-header.md", f"harness/{name}/capabilities.md"])
        expected = [dict(path=p, sha256=sha(p), hash_scope="file") for p in files]
        for path, record in projected.items():
            data = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
            expected.append(dict(path=path, sha256=hashlib.sha256(data).hexdigest(), hash_scope="extract"))
        self.assertEqual(receipt["inputs"], sorted(expected, key=lambda item: item["path"]))
        self.put("other.py", self.read(GEN) + "\n")
        result = subprocess.run([sys.executable, "-I", "other.py", "--check", "--root", str(self.root)],
                                cwd=self.root, env=self.env, capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn(b"generator-source-mismatch", result.stderr)

    def test_vocabulary_and_capability_schema(self):
        self.put("rules/contract-other.md", "---\ndescription: demo\nload: always\n---\n"
                 "Status values for task: `done` | `open`.\n")
        self.put(CAP, self.read(CAP).replace("2024-02-29", "2025-02-29"))
        result = self.invoke("--write", status=2, code="vocabulary-conflict")
        self.assertIn("capability-schema", result.stderr)
        self.assertIn("rules/contract-phases.md:", result.stderr)

    def test_recovery_does_not_authorize_unrelated_paths(self):
        self.invoke("--write")
        self.put("private.md", "preserve")
        self.put(JOURNAL, '{"schema_version":1,"entries":[{"path":"private.md"}]}')
        self.invoke("--write", status=3, code="publication-incomplete")
        self.invoke("--write", "--force")
        self.assertEqual("preserve", self.read("private.md"))
        self.put("docs/reference/.commands.md.gen-docs.tmp", "conflict")
        self.invoke("--write", "--force", status=3, code="temporary-conflict")

    def test_intervening_edit_stops_even_forced_publication(self):
        self.check_intervening_edit(retire=False)

    def test_intervening_edit_stops_orphan_deletion(self):
        self.check_intervening_edit(retire=True)
        self.assertFalse((self.root / BODY).exists())

    def check_intervening_edit(self, retire):
        self.invoke("--write")
        if retire:
            (self.root / CAP).unlink()
            (self.root / "harness/alpha/deploy.env").unlink()
            (self.root / "harness/alpha/always-on-header.md").unlink()
        self.put(CORE, "change")
        resume = self.root / "resume"
        env = self.env | dict(ORCHESTRAIL_GEN_DOCS_TEST_RESUME=str(resume),
                              ORCHESTRAIL_GEN_DOCS_TEST_RESUME_AT="before-action:" + BODY)
        with subprocess.Popen([sys.executable, "-I", GEN, "--write", "--force", "--root", str(self.root)],
                              cwd=self.root, env=env, stderr=subprocess.PIPE) as writer:
            deadline = time.monotonic() + 5
            while not (self.root / JOURNAL).exists() and time.monotonic() < deadline:
                time.sleep(.02)
            self.put(BODY, "intervening edit")
            resume.touch()
            _, stderr = writer.communicate(timeout=10)
            self.assertEqual(writer.returncode, 3)
            self.assertIn(b"ownership-conflict", stderr)
        self.assertEqual(self.read(BODY), "intervening edit")
        self.invoke("--write", status=3, code="ownership-conflict")
        self.invoke("--write", "--force")

    def test_staged_and_normal_freshness_gate(self):
        # Copy the deployment engine but isolate every unrelated gate and installer.
        for file in (SOURCE / "scripts").iterdir():
            if file.is_file() and file.suffix in (".py", ".sh", ".txt", ".json"):
                shutil.copyfile(file, self.root / "scripts" / file.name)
        for script in ("check-phase-finalize.py", "check-finalization-safety.py", "check-finalization-workflow.py"):
            self.put("scripts/" + script, "raise SystemExit(0)\n")
        self.put("scripts/validate-contracts.sh", "exit 0\n")
        self.put("scripts/measure-context.sh", "exit 0\n")
        self.put("scripts/install-hooks.sh", "exit 1\n")
        self.put("principles/example.md", "Example\n")
        for name in ("alpha", "beta"):
            self.put(f"harness/{name}/deploy.env",
                     f"skills_dir=$HOME/.{name}/skills\nalways_on_path=$HOME/.{name}/INSTRUCTIONS.md\n")
        self.invoke("--write")
        disposable = tempfile.TemporaryDirectory()
        self.addCleanup(disposable.cleanup)
        outside = Path(disposable.name).resolve()
        home = outside / "home"
        self.env.update(HOME=str(home), XDG_CONFIG_HOME=str(outside / "config"), XDG_STATE_HOME=str(outside / "state"))
        home.mkdir()
        with tempfile.TemporaryDirectory() as temp:
            stage = Path(temp).resolve() / "staged"
            def sync(staged=False, expected=0):
                command = ["bash", "scripts/sync.sh", "--from", str(self.root)]
                if staged:
                    command.extend(["--stage", str(stage)])
                result = subprocess.run(command, env=self.env, cwd=self.root, capture_output=True, timeout=30)
                self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
                return result
            sync()
            sync()
            sync(True)
            for name in ("alpha", "beta"):
                generated = self.read(f"harness/{name}/always-on.md")
                for directory in (home, stage):
                    target = directory / f".{name}/INSTRUCTIONS.md"
                    self.assertEqual(target.read_text(), generated + "\n## Current hook installation\n\n"
                                     'installation-result: {"reason":"no-native-adapter","status":"unavailable"}\n')
                    for file in (directory / f".{name}/skills").rglob("SKILL.md"):
                        self.assertNotIn(file.read_text(), (self.read(CORE), name + "\n"))
            stage = stage.with_name("must-not-exist")
            self.put("scripts/measure-context.sh", 'touch "$HOME/meter-ran"\nexit 1\n')
            self.put(CORE, "changed")
            for staged in (True, False):
                self.assertIn(b"generated files are not current", sync(staged, 1).stderr)
            self.put(FLOW, "invalid")
            self.assertIn(b"generated-file check failed (exit 2)", sync(True, 1).stderr)
            self.assertFalse(stage.exists())
            self.assertFalse((home / "meter-ran").exists())

    def test_profile(self):
        self.put("profiles/local/always-on-fragment.md", "fragment\n\n")
        self.assertEqual("fragment\n", self.invoke("--profile", "local").stdout)
        self.invoke("--profile", "../local", status=2, code="usage")
        self.invoke("--profile", "missing", status=2, code="profile-not-found")


if __name__ == "__main__":
    unittest.main()
