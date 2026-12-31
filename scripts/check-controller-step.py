#!/usr/bin/env python3
"""Exercise controller checkpoints in disposable offline repositories.

Usage: python3 -I scripts/check-controller-step.py [unittest selectors].
Exit zero only when all selected checks pass. Fixture Git writes never touch the
source checkout; helper processes use isolated Python and a private HOME.
"""

from __future__ import annotations

import hashlib
import importlib.util
import inspect
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import typing
import unittest


SOURCE = Path(__file__).resolve().parents[1]
ENGINE = SOURCE / "scripts/controller-step.py"
ARCHIVE = SOURCE / ".ai/tasks/completed/task-007-harness-git-rails"
PYTHON = str(Path(sys.executable).resolve(strict=True))
GIT = shutil.which("git", path="/usr/bin:/bin")
LIMIT = 1_048_576
LEAF = "T-01"
READ_NAMES = ["git-repository", "git-head", "git-status", "task-state", "plan",
              "leaf-block", "leaf-description", "journal"]
LEAF_KEYS = {"id", "atomic_tests", "atomic_execution", "atomic_validation",
             "last_action", "blocker", "repo", "branch", "base_branch", "base_commit",
             "pr", "target_files", "commits", "notes", "unknown_fields",
             "composite_parent", "description_path"}
STOP_CODES = [
    "checkpoint-mismatch", "worktree-changed", "block-invalid", "red-not-established",
    "report-form-unexpected", "report-contains-marker", "delta-truncated", "delta-invalid",
    "event-exists", "conflict", "op-not-allowed", "transition-not-allowed",
    "protected-field", "target-missing", "not-applied", "partial", "diverged",
    "commit-mismatch", "commit-missing", "manual-unconfirmed", "proposal-missing",
    "journal-record-invalid", "input-too-large", "file-missing", "invalid-arguments",
    "unknown-command",
]
VERSION = {
    "schema_version": 1, "kind": "controller_version",
    "record_schemas": {name: 1 for name in (
        "checkpoint_attempt", "checkpoint_message", "checkpoint_proposal",
        "checkpoint_receipt", "checkpoint_reconciliation", "checkpoint_summary",
        "controller_inspection")},
    "registries": {
        "checkpoint_kinds": ["red", "pinned", "green", "review"],
        "delta_operations": ["plan-status", "block-field", "block-notes-append",
                             "section-append", "request"],
        "disable": "ORCHESTRAIL_CONTROLLER_STEP=off",
        "exit_codes": {"0": "completed", "1": "rejected",
                       "2": "invalid-invocation", "3": "unavailable"},
        "journal": ["attempts", "reports", "messages", "proposals", "receipts"],
        "stop_codes": STOP_CODES,
    },
}


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, ensure_ascii=False,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def digest(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def write(path: Path, data: str | bytes) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data.encode("utf-8") if isinstance(data, str) else data)
    return path


def snapshot(root: Path) -> dict[str, tuple[bytes, int, int]]:
    """Include ignored files and every Git file, excluding only directory mtimes."""
    found = {}
    for path in root.rglob("*"):
        info = path.lstat()
        if stat.S_ISREG(info.st_mode):
            found[path.relative_to(root).as_posix()] = (
                path.read_bytes(), stat.S_IMODE(info.st_mode), info.st_mtime_ns)
        elif stat.S_ISLNK(info.st_mode):
            found[path.relative_to(root).as_posix()] = (
                os.fsencode(os.readlink(path)), stat.S_IMODE(info.st_mode), info.st_mtime_ns)
    return found


class ProjectFixture:
    """Reusable real Git repository, task grammar and isolated report checkout."""

    def __init__(self, root: Path, *, ignored: bool = False, object_format: str = "sha1") -> None:
        self.root = root
        self.work = root / "workspace"
        self.home = root / "home"
        self.source = root / "source"
        self.task = self.work / ".ai/tasks/todo/task-checkpoint-example"
        self.state = self.task / "state.md"
        self.plan = self.task / "plan.md"
        self.description = self.task / (LEAF + "-example/description.md")
        self.home.mkdir(parents=True)
        self.work.mkdir()
        self.env = {
            "PATH": "/usr/bin:/bin", "HOME": str(self.home), "LC_ALL": "C",
            "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_AUTHOR_NAME": "Checkpoint Fixture", "GIT_COMMITTER_NAME": "Checkpoint Fixture",
            "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
            "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
            "GIT_TERMINAL_PROMPT": "0", "GIT_OPTIONAL_LOCKS": "0",
            "ORCHESTRAIL_HOME": str(self.source),
        }
        self.git("init", "-q", "-b", "main", "--object-format=" + object_format)
        write(self.work / "src/example.py", "VALUE = 1\n")
        write(self.work / "tests/test_example.py", "assert 1 + 1 == 2\n")
        write(self.work / ".gitignore", ".ai/\n" if ignored else ".ai/tasks/*/*/checkpoints/\n")
        write(self.source / "rules/contract-reports.md",
              (SOURCE / "rules/contract-reports.md").read_bytes())
        write(self.description, "# Example\n\n## Goal\nInspect the example.\n\n"
              "## Steps\n1. Read facts.\n\n## Acceptance Criteria\n- Preserve files.\n")
        self.set_plan([(LEAF, "leaf", "in-progress", "—")])
        self.set_state()
        self.git("add", "--", "src/example.py", "tests/test_example.py", ".gitignore")
        if not ignored:
            self.git("add", "--", str(self.state.relative_to(self.work)),
                     str(self.plan.relative_to(self.work)),
                     str(self.description.relative_to(self.work)))
        self.git("commit", "-qm", "test: establish checkpoint fixture")
        self.base = self.git("rev-parse", "HEAD").stdout.decode().strip()
        self.set_state(base=self.base)

    def git(self, *args: str) -> subprocess.CompletedProcess[bytes]:
        if GIT is None:
            raise RuntimeError("Fixture construction requires git")
        result = subprocess.run([GIT, *args], cwd=self.work, env=self.env,
                                capture_output=True, check=False, timeout=15)
        if result.returncode:
            raise RuntimeError(f"Fixture Git failed: {args!r}: {result.stderr!r}")
        return result

    def set_state(self, *, tests: str | None = "not-started", base: str | None = None,
                  branch: str = "main", extra: str = "", blocks: str = "") -> None:
        original = (ARCHIVE / "state.md").read_text(encoding="utf-8")
        front = original.split("## Task Analysis", 1)[0]
        front = re.sub(r"^spec_path:.*$", "spec_path: example.md", front, flags=re.M)
        front = front.replace("- execution: complete", "- execution: in-progress")
        front = front.replace("- validation: complete", "- validation: not-started")
        header = f"{LEAF} | Example | "
        if tests is not None:
            header += f"atomic-tests: {tests} | "
        header += "atomic-execution: not-started | atomic-validation: not-started\n"
        write(self.state, front + "## Subtask Progress\n\n" + header +
              "  last_action: Await checks.\n  target_files: src/example.py, tests/test_example.py\n"
              "  blocker: none\n  notes: Fixture evidence.\n"
              f"  branch: {branch}\n  base_branch: main\n  base_commit: {base or ''}\n"
              "  commits:\n  pr:\n" + extra + "\n" + blocks)

    def set_plan(self, rows: list[tuple[str, str, str, str]], *, typed: bool = False) -> None:
        original = (ARCHIVE / "plan.md").read_text(encoding="utf-8")
        prefix = original.split("| " + LEAF + " |", 1)[0]
        if typed:
            prefix = "## Subtasks\n\n| ID | Name | Type | Depends On | Status |\n|---|---|---|---|---|\n"
        body = []
        for leaf, kind, status, depends in rows:
            middle = kind if typed else "Read facts"
            body.append(f"| {leaf} | Example | {middle} | {depends} | {status} |\n")
        write(self.plan, prefix + "".join(body) + "\n## Execution Strategy\nSequential.\n")

    def command(self, *args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run([PYTHON, "-I", str(ENGINE), *args], cwd=self.work,
                              env=self.env if env is None else env, capture_output=True,
                              check=False, timeout=20)

    def inspect(self, *, leaf: str | None = LEAF,
                env: dict[str, str] | None = None) -> subprocess.CompletedProcess[bytes]:
        args = ["inspect", "--work", str(self.work), "--task", str(self.task)]
        if leaf is not None:
            args += ["--leaf", leaf]
        return self.command(*args, env=env)


class ControllerInspectionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="controller-check-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.fixture = ProjectFixture(self.root / "primary")

    def document(self, result: subprocess.CompletedProcess[bytes], status: int = 0) -> dict:
        self.assertEqual(result.returncode, status, result.stderr.decode(errors="replace"))
        self.assertTrue(result.stdout, "The public command must emit its JSON result")
        value = json.loads(result.stdout)
        self.assertEqual(result.stdout, canonical(value))
        return value

    def error(self, result: subprocess.CompletedProcess[bytes], status: int, code: str) -> None:
        self.assertEqual(result.returncode, status, result.stderr.decode(errors="replace"))
        self.assertEqual(result.stdout, b"")
        self.assertRegex(result.stderr.decode(), r"^" + re.escape(code) + r": [^\r\n]+\n$")
        self.assertNotIn(b"Traceback", result.stderr)

    def test_version_exact_registry_and_repeatability(self) -> None:
        first = self.fixture.command("version")
        second = self.fixture.command("version")
        self.assertEqual(self.document(first), VERSION)
        self.assertEqual(first.stdout, second.stdout)
        self.assertEqual(first.stderr, b"")

    def test_version_missing_git_reports_unavailable(self) -> None:
        empty = self.root / "empty-bin"
        empty.mkdir()
        result = self.fixture.command("version", env={**self.fixture.env, "PATH": str(empty)})
        self.error(result, 3, "unavailable")
        self.assertIn(b"git-unavailable", result.stderr)

    def test_version_requires_every_report_field_anchor(self) -> None:
        path = self.fixture.source / "rules/contract-reports.md"
        original = path.read_text()
        for form in ("RED", "GREEN", "Check", "Completion"):
            with self.subTest(form=form):
                write(path, re.sub(r"^Report fields — " + form + r":.*\n", "", original, flags=re.M))
                result = self.fixture.command("version")
                self.error(result, 3, "unavailable")
                self.assertIn(b"report-contract-unavailable", result.stderr)

    def test_python_version_seam_rejects_unsupported_runtime(self) -> None:
        self.assertTrue(ENGINE.is_file(), "The controller must expose require_python")
        sys.dont_write_bytecode = True
        spec = importlib.util.spec_from_file_location("checkpoint_controller", ENGINE)
        self.assertIsNotNone(spec)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        self.addCleanup(sys.modules.pop, spec.name, None)
        spec.loader.exec_module(module)
        module.require_python((3, 11, 0))
        try:
            module.require_python((3, 10, 0))
        except Exception as error:
            self.assertEqual(getattr(error, "status", None), 3)
            self.assertIn("python-unsupported", str(error))
        else:
            self.fail("Python 3.10 must raise the unavailable result")

    def test_version_runs_under_the_running_interpreter_outside_the_checkout(self) -> None:
        outside = self.root / "outside"
        outside.mkdir()
        result = subprocess.run([PYTHON, "-I", str(ENGINE), "version"], cwd=outside,
                                env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                                capture_output=True, check=False, timeout=20)
        interpreter = "Python " + ".".join(map(str, sys.version_info[:3]))
        self.assertEqual(result.returncode, 0,
                         interpreter + ": " + result.stderr.decode(errors="replace"))
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout, canonical(VERSION))

    def test_every_helper_annotation_resolves_under_the_running_interpreter(self) -> None:
        interpreter = "Python " + ".".join(map(str, sys.version_info[:3]))
        previous = sys.dont_write_bytecode
        sys.dont_write_bytecode = True
        self.addCleanup(setattr, sys, "dont_write_bytecode", previous)
        spec = importlib.util.spec_from_file_location("checkpoint_annotations", ENGINE)
        self.assertIsNotNone(spec)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        self.addCleanup(sys.modules.pop, spec.name, None)
        try:
            spec.loader.exec_module(module)
        except Exception as error:
            self.fail(interpreter + " cannot import the helper: " + type(error).__name__ + ": " + str(error))
        annotated = []
        for value in vars(module).values():
            if getattr(value, "__module__", None) != spec.name:
                continue
            if inspect.isfunction(value):
                annotated.append(value)
            elif inspect.isclass(value):
                annotated.append(value)
                annotated += [member for member in vars(value).values() if inspect.isfunction(member)]
        self.assertGreater(len(annotated), 100, "The helper's functions and classes must be inspected")
        unresolved = []
        for value in annotated:
            try:
                typing.get_type_hints(value)
            except Exception as error:
                unresolved.append(value.__qualname__ + ": " + type(error).__name__ + ": " + str(error))
        self.assertEqual(unresolved, [], interpreter)

    def test_unknown_command_has_empty_stdout_and_one_reason(self) -> None:
        self.error(self.fixture.command("unexpected"), 2, "unknown-command")

    def test_cli_rejects_missing_repeated_abbreviated_and_foreign_options(self) -> None:
        common = ["inspect", "--work", str(self.fixture.work), "--task", str(self.fixture.task)]
        cases = [[], ["inspect"], common + ["--leaf", LEAF, "--leaf", LEAF],
                 common + ["--work", str(self.fixture.work)],
                 common + ["--lea", LEAF], common + ["--role", "implementer"],
                 ["version", "--work", str(self.fixture.work)], ["version", "--help"]]
        for args in cases:
            with self.subTest(args=args):
                self.error(self.fixture.command(*args), 2, "invalid-arguments")

    def test_cli_rejects_invalid_identifier_enum_digest_and_telemetry(self) -> None:
        common = ["--work", str(self.fixture.work), "--task", str(self.fixture.task)]
        cases = [
            ["inspect", *common, "--leaf", "../T-01"],
            ["inspect", *common, "--leaf", "T-1"],
            ["attempt", *common, "--leaf", LEAF, "--role", "reader"],
            ["attempt", *common, "--leaf", LEAF, "--role", "implementer", "--input-handoff-digest", "A" * 64],
            ["attempt", *common, "--leaf", LEAF, "--role", "implementer", "--telemetry-ref", "bad value"],
            ["compose", *common, "--attempt-id", "T-01.implementer.01", "--checkpoint", "red"],
            ["compose", *common, "--attempt-id", "T-01.implementer.1", "--checkpoint", "blue"],
            ["render", *common, "--event", "T-01.implementer.1.red", "--emit", "xml"],
            ["receipt", *common, "--event", "T-01.implementer.0.green"],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.error(self.fixture.command(*args), 2, "invalid-arguments")

    def test_inspect_exact_keys_sources_digests_and_empty_journal(self) -> None:
        data = self.document(self.fixture.inspect())
        self.assertEqual(set(data), {"schema_version", "kind", "reads", "repository", "task",
                                     "plan_rows", "leaf", "journal", "obstacles", "sufficient"})
        self.assertEqual(data["kind"], "controller_inspection")
        self.assertEqual(data["schema_version"], 1)
        self.assertTrue(data["sufficient"])
        self.assertEqual([read["name"] for read in data["reads"]], READ_NAMES)
        for read in data["reads"]:
            self.assertEqual(set(read), {"name", "status", "source", "sha256", "error_code"})
            self.assertEqual(read["status"], "ok")
            self.assertIsNone(read["error_code"])
            self.assertTrue(read["source"])
        reads = {entry["name"]: entry for entry in data["reads"]}
        for name, path in (("task-state", self.fixture.state), ("plan", self.fixture.plan),
                           ("leaf-description", self.fixture.description)):
            self.assertEqual(reads[name]["sha256"], digest(path.read_bytes()))
        self.assertEqual(set(data["leaf"]), LEAF_KEYS)
        self.assertEqual(data["leaf"]["description_path"], "task:T-01-example/description.md")
        self.assertEqual(data["leaf"]["target_files"], ["src/example.py", "tests/test_example.py"])
        self.assertEqual(data["leaf"]["commits"], [])
        self.assertIsNone(data["leaf"]["repo"])
        self.assertIsNone(data["leaf"]["pr"])
        self.assertEqual(data["journal"], {"active_attempts": {"implementer": None, "validator": None}, "events": {}})
        self.assertEqual(data["obstacles"], [])
        self.assertEqual(data["task"], {"task_id": self.fixture.task.name, "flow": "full",
                                      "phases": {"discovery": "complete", "execution": "in-progress", "validation": "not-started"}})

    def test_inspect_without_leaf_omits_leaf_reads(self) -> None:
        data = self.document(self.fixture.inspect(leaf=None))
        self.assertEqual([read["name"] for read in data["reads"]],
                         [name for name in READ_NAMES if not name.startswith("leaf-")])
        self.assertIsNone(data["leaf"])
        self.assertIsNone(data["journal"])
        self.assertTrue(data["sufficient"])

    def test_inspect_repository_identity_dirty_paths_and_ignored_variant(self) -> None:
        for ignored in (False, True):
            with self.subTest(ignored=ignored):
                fixture = self.fixture if not ignored else ProjectFixture(self.root / "ignored", ignored=True)
                write(fixture.work / "odd name\nfile.txt", "new\n")
                write(fixture.task / "checkpoints/reports/draft.tmp", "ignored\n")
                data = self.document(fixture.inspect())
                repository = data["repository"]
                self.assertEqual(set(repository), {"repository_id", "worktree_id", "top_level",
                                                   "branch", "head_revision", "dirty_paths"})
                self.assertEqual(repository["repository_id"], digest(str((fixture.work / ".git").resolve()).encode()))
                self.assertEqual(repository["worktree_id"], digest(str(fixture.work.resolve()).encode()))
                self.assertEqual(repository["head_revision"], fixture.base)
                self.assertEqual(repository["branch"], "main")
                self.assertEqual(repository["top_level"], str(fixture.work))
                expected = ["odd name\nfile.txt"]
                if not ignored:
                    expected.append(str(fixture.state.relative_to(fixture.work)))
                self.assertEqual(repository["dirty_paths"], sorted(expected))

    def test_inspect_read_only_and_byte_identical_with_recording_git(self) -> None:
        recording = self.root / "recording"
        recording.mkdir()
        calls = self.root / "git-calls.jsonl"
        wrapper = write(recording / "git", "#!" + PYTHON + "\nimport json, os, sys\n"
                        + "with open(" + repr(str(calls)) + ", 'a') as out:\n"
                        + "    out.write(json.dumps({'args': sys.argv[1:], 'env': dict(os.environ)}) + '\\n')\n"
                        + "os.execv(" + repr(GIT) + ", ['git', *sys.argv[1:]])\n")
        wrapper.chmod(0o755)
        env = {**self.fixture.env, "PATH": str(recording), "UNRELATED_SECRET": "do-not-propagate",
               "GIT_DIR": str(self.root / "foreign"), "GIT_CONFIG_COUNT": "1",
               "GIT_CONFIG_KEY_0": "core.bare", "GIT_CONFIG_VALUE_0": "true"}
        before = snapshot(self.fixture.root)
        first, second = self.fixture.inspect(env=env), self.fixture.inspect(env=env)
        self.document(first)
        self.document(second)
        self.assertEqual(first.stdout, second.stdout)
        self.assertEqual(snapshot(self.fixture.root), before)
        entries = [json.loads(line) for line in calls.read_text().splitlines()]
        self.assertTrue(entries)
        allowed = {"rev-parse", "status", "merge-base", "cat-file", "diff-tree", "ls-files", "check-attr"}
        for entry in entries:
            args, child = entry["args"], entry["env"]
            self.assertTrue(any(arg in allowed for arg in args), args)
            self.assertEqual(child["GIT_OPTIONAL_LOCKS"], "0")
            self.assertEqual(child["GIT_TERMINAL_PROMPT"], "0")
            self.assertEqual(child["LC_ALL"], "C")
            for key in ("UNRELATED_SECRET", "GIT_DIR", "GIT_CONFIG_COUNT", "GIT_CONFIG_KEY_0", "GIT_CONFIG_VALUE_0"):
                self.assertNotIn(key, child)
            if "status" in args:
                for flag in ("--porcelain=v1", "-z", "--untracked-files=all", "--no-renames"):
                    self.assertIn(flag, args)

    def test_inspect_does_not_run_configured_fsmonitor_or_python_alias(self) -> None:
        marker = self.root / "executed"
        hook = write(self.root / "monitor", "#!/bin/sh\nprintf unsafe > " + str(marker) + "\n")
        hook.chmod(0o755)
        self.fixture.git("config", "core.fsmonitor", str(hook))
        self.fixture.git("config", "alias.status", "!" + str(hook))
        write(self.fixture.work / "json.py", "from pathlib import Path\nPath(" + repr(str(marker)) + ").touch()\n")
        before = snapshot(self.fixture.root)
        self.document(self.fixture.inspect(env={**self.fixture.env, "PYTHONPATH": str(self.fixture.work)}))
        self.assertFalse(marker.exists(), "Inspection must never run configured programs or local import aliases")
        self.assertEqual(snapshot(self.fixture.root), before)

    def test_inspect_suppresses_required_clean_and_process_filters(self) -> None:
        marker = self.root / "filter-executed"
        hook = write(self.root / "filter", "#!/bin/sh\nprintf unsafe > " + str(marker) + "\ncat\n")
        hook.chmod(0o755)
        write(self.fixture.work / ".gitattributes", "src/example.py filter=observer\n")
        self.fixture.git("config", "filter.observer.clean", str(hook))
        self.fixture.git("config", "filter.observer.process", str(hook))
        self.fixture.git("config", "filter.observer.required", "true")
        write(self.fixture.work / "src/example.py", "VALUE = 2\n")
        before = snapshot(self.fixture.root)
        data = self.document(self.fixture.inspect())
        self.assertIn("src/example.py", data["repository"]["dirty_paths"])
        self.assertFalse(marker.exists(), "Read-only status must not execute Git filters")
        self.assertEqual(snapshot(self.fixture.root), before)

    def test_plan_unreadable_keeps_every_other_read_ok(self) -> None:
        self.fixture.plan.chmod(0)
        self.addCleanup(self.fixture.plan.chmod, 0o644)
        data = self.document(self.fixture.inspect(), 1)
        self.assertFalse(data["sufficient"])
        self.assertEqual([item["name"] for item in data["reads"]], READ_NAMES)
        for item in data["reads"]:
            self.assertEqual(item["status"], "error" if item["name"] == "plan" else "ok")
            self.assertEqual(item["error_code"], "unreadable" if item["name"] == "plan" else None)

    def test_plan_missing_invalid_utf8_and_malformed_are_independent(self) -> None:
        for code, content in (("missing", None), ("invalid-utf8", b"\xff"), ("parse-error", b"# No table\n")):
            with self.subTest(code=code):
                if content is None:
                    self.fixture.plan.unlink(missing_ok=True)
                else:
                    write(self.fixture.plan, content)
                data = self.document(self.fixture.inspect(), 1)
                reads = {item["name"]: item for item in data["reads"]}
                self.assertEqual(reads["plan"]["error_code"], code)
                self.assertEqual(reads["leaf-description"]["status"], "ok")
                self.assertEqual(reads["git-head"]["status"], "ok")
                self.assertEqual(data["leaf"]["id"], LEAF)

    def test_inspect_reports_dependency_graph_and_composite_readiness(self) -> None:
        rows = [(LEAF, "leaf", "in-progress", "—"), ("T-02", "composite", "done", ""),
                ("T-02a", "leaf", "reviewed", "-"), ("T-03", "leaf", "not-started", "T-02"),
                ("T-04", "leaf", "not-started", "T-99"), ("T-05", "leaf", "not-started", "T-06"),
                ("T-06", "leaf", "not-started", "T-05"), ("T-07", "leaf", "not-started", "T-02a")]
        self.fixture.set_plan(rows, typed=True)
        for validation, ready in (("in-progress", False), ("complete", True)):
            with self.subTest(validation=validation):
                self.fixture.set_state(base=self.fixture.base, blocks=
                    "[composite] T-02 | Group | rollup: done | integration-validation: " + validation + "\n"
                    "  children: T-01, T-02a\n  blocker: none\n  notes:\n")
                data = self.document(self.fixture.inspect())
                indexed = {row["id"]: row for row in data["plan_rows"]}
                self.assertEqual([row["id"] for row in data["plan_rows"]], [row[0] for row in rows])
                for row in indexed.values():
                    self.assertEqual(set(row), {"id", "type", "status", "depends_on", "dependencies_satisfied"})
                self.assertEqual(indexed["T-03"]["dependencies_satisfied"], ready)
                self.assertTrue(indexed["T-07"]["dependencies_satisfied"])
                self.assertEqual(indexed[LEAF]["depends_on"], [])
                self.assertFalse(indexed["T-04"]["dependencies_satisfied"])
                self.assertEqual(data["leaf"]["composite_parent"], "T-02")
                self.assertEqual(data["obstacles"], ["dependency-cycle", "dependency-unknown"])

    def test_inspect_missing_type_defaults_leaf_and_branch_obstacle(self) -> None:
        self.fixture.set_state(branch="feat/other", base=self.fixture.base)
        data = self.document(self.fixture.inspect())
        self.assertEqual(data["plan_rows"], [{"id": LEAF, "type": "leaf", "status": "in-progress",
                                             "depends_on": [], "dependencies_satisfied": True}])
        self.assertEqual(data["obstacles"], ["branch-mismatch"])
        self.assertTrue(data["sufficient"])

    def test_inspect_preserves_every_atomic_tests_state_and_absence(self) -> None:
        for value in ("red", "pinned", "failed", "not-started", "green", "n-a", None):
            with self.subTest(value=value):
                self.fixture.set_state(tests=value, base=self.fixture.base)
                data = self.document(self.fixture.inspect())
                self.assertEqual(data["leaf"]["atomic_tests"], value)
                self.assertEqual(set(data["leaf"]), LEAF_KEYS)

    def test_inspect_note_groups_digest_continuations_unknown_fields_and_fences(self) -> None:
        self.fixture.set_state(base=self.fixture.base, extra=
            "  notes: tdd: red digest — first → test_one; second → test_two, test_three; context-packet: implementer none — disabled\n"
            "         verification: observed\n  custom_z: first\n  custom_a: other\n  custom_z: repeated\n"
            "  ```text\n  notes: hidden\n  ```\n  notes: final note\n")
        data = self.document(self.fixture.inspect())
        self.assertEqual(data["leaf"]["notes"], ["Fixture evidence.",
            "tdd: red digest — first → test_one; second → test_two, test_three",
            "context-packet: implementer none — disabled", "verification: observed", "final note"])
        self.assertEqual(data["leaf"]["unknown_fields"], ["custom_a", "custom_z"])

    def test_inspect_duplicate_known_field_and_header_report_block_invalid(self) -> None:
        original = self.fixture.state.read_text()
        for changed in (original.replace("  blocker: none", "  blocker: none\n  blocker: other"),
                        original.replace(" | atomic-validation:", " | atomic-tests: red | atomic-validation:")):
            with self.subTest(changed=changed):
                write(self.fixture.state, changed)
                data = self.document(self.fixture.inspect(), 1)
                self.assertIn("block-invalid", data["obstacles"])
                read = next(item for item in data["reads"] if item["name"] == "leaf-block")
                self.assertEqual(read["error_code"], "parse-error")
                self.assertEqual(next(item for item in data["reads"] if item["name"] == "leaf-description")["status"], "ok")

    def test_inspect_reads_every_recorded_commit_entry_form_as_revisions(self) -> None:
        for size in (40, 64):
            first, second, third = "a" * size, "b" * size, "c" * size
            for value, expected in (
                    ("", []), ("none", []), ("\u2014", []),
                    (first, [first]), (f"{first}, {second}", [first, second]), (f"{first},{second},", [first, second]),
                    (f"{first} test: cover parser", [first]),
                    (f"{first} test(parser)!: cover a, b, and c, {second} feat: parse a, b", [first, second]),
                    (f"{first} test: cover a, {second}, {third} merge: parser, lexer", [first, second, third]),
                    (f"{first} Merge branch 'feat/a' into feat/b, {second} fix: drop faded, defaced", [first, second]),
                    # An unusable entry stays visible; it is never absorbed into the previous summary.
                    (f"{first} test: cover a, abc1234 feat: parse a", [first, "abc1234 feat: parse a"]),
                    (f"{first}, loose words", [first, "loose words"]),
                    (first[:-1] + " test: cover a", [first[:-1] + " test: cover a"]),
                    (first.upper(), [first.upper()])):
                with self.subTest(size=size, value=value):
                    self.fixture.set_state(base=self.fixture.base)
                    write(self.fixture.state, self.fixture.state.read_text().replace("  commits:\n", "  commits: " + value + "\n"))
                    self.assertEqual(self.document(self.fixture.inspect())["leaf"]["commits"], expected)

    def test_inspect_missing_and_ambiguous_descriptions_are_explicit(self) -> None:
        self.fixture.description.unlink()
        data = self.document(self.fixture.inspect(), 1)
        self.assertIn("description-missing", data["obstacles"])
        write(self.fixture.description, "# First\n")
        write(self.fixture.task / (LEAF + "-duplicate/description.md"), "# Second\n")
        data = self.document(self.fixture.inspect(), 1)
        self.assertIn("description-ambiguous", data["obstacles"])
        self.assertIsNone(data["leaf"]["description_path"])

    def test_inspect_journal_ignores_temporary_records_and_rejects_invalid_json(self) -> None:
        path = self.fixture.task / "checkpoints/attempts/T-01.implementer.1.json"
        write(path.with_suffix(".json.tmp"), b"unfinished")
        self.assertEqual(self.document(self.fixture.inspect())["journal"]["events"], {})
        write(path, b"{invalid")
        data = self.document(self.fixture.inspect(), 1)
        read = next(item for item in data["reads"] if item["name"] == "journal")
        self.assertEqual(read["error_code"], "parse-error")
        self.assertIn("journal-record-invalid", data["obstacles"])

    def test_inspect_oversized_journal_keeps_other_read_facts(self) -> None:
        write(self.fixture.task / "checkpoints/attempts/T-01.implementer.1.json", b" " * (LIMIT + 1))
        data = self.document(self.fixture.inspect(), 1)
        read = next(item for item in data["reads"] if item["name"] == "journal")
        self.assertEqual(read["error_code"], "too-large")
        self.assertEqual(data["leaf"]["id"], LEAF)
        self.assertEqual(data["repository"]["head_revision"], self.fixture.base)

    def test_task_outside_repository_is_rejected_before_dispatch(self) -> None:
        outside = self.root / "project/.ai/tasks/todo/task-example"
        outside.mkdir(parents=True)
        before = snapshot(self.root)
        result = self.fixture.command("attempt", "--work", str(self.fixture.work),
                                      "--task", str(outside), "--leaf", LEAF, "--role", "implementer")
        self.error(result, 2, "target-outside-repository")
        self.assertEqual(snapshot(self.root), before)

    def test_task_symlink_escape_is_rejected(self) -> None:
        outside = self.root / "outside"
        outside.mkdir()
        alias = self.fixture.work / "task-alias"
        alias.symlink_to(outside, target_is_directory=True)
        result = self.fixture.command("inspect", "--work", str(self.fixture.work), "--task", str(alias))
        self.error(result, 2, "target-outside-repository")


class ControllerInspectionRepairTests(unittest.TestCase):
    setUp = ControllerInspectionTests.setUp
    document = ControllerInspectionTests.document
    error = ControllerInspectionTests.error

    def failing_common_directory_environment(self) -> dict[str, str]:
        directory = self.root / "common-directory-failure"
        directory.mkdir()
        wrapper = write(directory / "git", "#!" + PYTHON + " -I\nimport os, sys\n"
                        "if '--git-common-dir' in sys.argv:\n    raise SystemExit(42)\n"
                        + "os.execv(" + repr(GIT) + ", ['git', *sys.argv[1:]])\n")
        wrapper.chmod(0o755)
        return {**self.fixture.env, "PATH": str(directory)}

    def test_known_top_level_rejects_external_task_when_common_directory_fails(self) -> None:
        external = ProjectFixture(self.root / "external")
        environment = self.failing_common_directory_environment()
        before = snapshot(self.root)
        result = self.fixture.command("inspect", "--work", str(self.fixture.work),
                                      "--task", str(external.task), "--leaf", LEAF,
                                      env=environment)
        self.error(result, 2, "target-outside-repository")
        self.assertEqual(snapshot(self.root), before)

    def test_unknown_repository_does_not_read_task_artifacts(self) -> None:
        nonrepo = self.root / "nonrepository"
        nonrepo.mkdir()
        before = snapshot(self.fixture.root)
        result = self.fixture.command("inspect", "--work", str(nonrepo),
                                      "--task", str(self.fixture.task), "--leaf", LEAF)
        data = self.document(result, 1)
        self.assertFalse(data["sufficient"])
        self.assertEqual([item["name"] for item in data["reads"]], READ_NAMES)
        for read in data["reads"]:
            with self.subTest(read=read["name"]):
                self.assertEqual(read["status"], "error")
                self.assertEqual(read["error_code"],
                                 "git-failed" if read["name"].startswith("git-") else "unreadable")
                self.assertIsNone(read["sha256"])
        self.assertIsNone(data["repository"]["top_level"])
        self.assertIsNone(data["task"]["flow"])
        self.assertEqual(data["task"]["phases"], {})
        self.assertEqual(data["plan_rows"], [])
        self.assertIsNone(data["leaf"])
        self.assertIsNone(data["journal"])
        self.assertEqual(snapshot(self.fixture.root), before)

    def test_common_directory_failure_preserves_verified_top_level_and_safe_reads(self) -> None:
        environment = self.failing_common_directory_environment()
        before = snapshot(self.fixture.root)
        data = self.document(self.fixture.inspect(env=environment), 1)
        self.assertFalse(data["sufficient"])
        self.assertEqual(data["repository"]["top_level"], str(self.fixture.work))
        self.assertEqual(data["repository"]["worktree_id"], digest(str(self.fixture.work).encode()))
        self.assertIsNone(data["repository"]["repository_id"])
        self.assertEqual(data["repository"]["head_revision"], self.fixture.base)
        self.assertEqual(data["leaf"]["id"], LEAF)
        for read in data["reads"]:
            self.assertEqual(read["status"], "error" if read["name"] == "git-repository" else "ok")
        self.assertEqual(snapshot(self.fixture.root), before)

    def test_unencodable_and_nonfinite_journal_json_stay_independent_read_errors(self) -> None:
        path = self.fixture.task / "checkpoints/messages/T-01.implementer.1.red.json"
        malformed = (
            b'"value":"\\ud800"',
            b'"value":1e9999',
            b'"value":{"\\udfff":"nested"}',
            b'"value":[{"number":-1e9999}]',
        )
        for index, fragment in enumerate(malformed):
            with self.subTest(case=index):
                write(path, b'{"schema_version":1,"kind":"checkpoint_message",'
                      b'"payload_digest":"x",' + fragment + b'}\n')
                before = snapshot(self.fixture.root)
                result = self.fixture.inspect()
                self.assertNotIn(b"Traceback", result.stderr)
                data = self.document(result, 1)
                self.assertFalse(data["sufficient"])
                self.assertEqual([read["name"] for read in data["reads"]], READ_NAMES)
                for read in data["reads"]:
                    self.assertEqual(read["status"], "error" if read["name"] == "journal" else "ok")
                    self.assertEqual(read["error_code"], "parse-error" if read["name"] == "journal" else None)
                self.assertIn("journal-record-invalid", data["obstacles"])
                self.assertEqual(data["leaf"]["id"], LEAF)
                self.assertEqual(snapshot(self.fixture.root), before)

    def test_dangling_external_journal_links_are_not_accepted_as_absent(self) -> None:
        for component in ("checkpoints", "checkpoints/attempts"):
            with self.subTest(component=component):
                fixture = ProjectFixture(self.root / component.replace("/", "-"))
                alias = fixture.task / component
                alias.parent.mkdir(parents=True, exist_ok=True)
                alias.symlink_to(self.root / "missing-external-journal", target_is_directory=True)
                before = snapshot(fixture.root)
                result = fixture.inspect()
                data = self.document(result, 1)
                self.assertFalse(data["sufficient"])
                self.assertIsNone(data["journal"])
                read = next(item for item in data["reads"] if item["name"] == "journal")
                self.assertEqual(read["status"], "error")
                self.assertEqual(read["error_code"], "unreadable")
                self.assertIsNone(read["sha256"])
                self.assertEqual(data["leaf"]["id"], LEAF)
                self.assertEqual(snapshot(fixture.root), before)


    def test_state_receipts_groups_remain_repeatable_unknown_fields(self) -> None:
        for count in (1, 2):
            with self.subTest(groups=count):
                extra = "".join("  state_receipts: opaque-entry-" + str(index) + "\n"
                                for index in range(count))
                self.fixture.set_state(base=self.fixture.base, extra=extra)
                before = snapshot(self.fixture.root)
                data = self.document(self.fixture.inspect())
                self.assertTrue(data["sufficient"])
                self.assertEqual(data["leaf"]["unknown_fields"], ["state_receipts"])
                self.assertEqual(data["obstacles"], [])
                self.assertEqual(set(data["leaf"]), LEAF_KEYS)
                self.assertEqual(snapshot(self.fixture.root), before)


ATTEMPT_KEYS = {
    "schema_version", "kind", "attempt_id", "leaf_id", "role", "attempt", "supersedes",
    "dispatched", "packet_digest", "task_contract_hash", "input_handoff_digest", "telemetry_ref",
}
MESSAGE_KEYS = {
    "schema_version", "kind", "event_id", "attempt_id", "leaf_id", "role", "attempt", "checkpoint",
    "task_id", "repository_id", "worktree_id", "branch", "head_revision", "base_commit", "block",
    "test_mode", "verdict", "test_paths", "changed_paths", "stage_paths", "expected_parent",
    "frozen_tests", "source_digests", "description_sha256", "report_sha256", "report_forms",
    "acceptance_criteria", "findings", "blockers", "decisions_needed", "evidence", "empty_reasons",
    "next_gate", "proposed_delta", "manual_deltas", "packet_digest", "task_contract_hash",
    "context_receipt", "input_handoff_digest", "telemetry_ref", "payload_digest",
}
REPORT_FIELDS = {
    "RED": "Boundary|Task|Outcome|Mode|Test level|Acceptance criteria|Tests|Command|Expected|Observed|Test commit|Findings|Blockers|Decisions needed|Evidence|Next",
    "GREEN": "Boundary|Task|Outcome|Changes|Frozen tests|Acceptance criteria|Checks|Uncovered criteria|Findings|Blockers|Decisions needed|Evidence|Next",
    "Check": "Boundary|Task|Outcome|Scope|Inputs|Acceptance criteria|Checks|Verified obligations|Unverified obligations|Findings|Verdict|Blockers|Decisions needed|Evidence|Next",
    "Completion": "Boundary|Task|Outcome|Last verified revision|Completed obligations|Remaining limitations|Branch|Pull request|Findings|Blockers|Decisions needed|Evidence|Next",
}


def report_form(name: str, **overrides: object) -> str:
    values = {"Boundary": name, "Task": LEAF, "Outcome": "Verified fixture boundary.",
              "Mode": "ordinary", "Test level": "integration", "Tests": ["work:tests/test_example.py test_example"],
              "Acceptance criteria": ["Preserve exact checkpoint observations."],
              "Verdict": "DONE", "Next": "Continue the verified boundary."}
    values.update(overrides)
    lines = ["Fixture step complete."]
    for field in REPORT_FIELDS[name].split("|"):
        value = values.get(field, "none")
        lines.append(field + ":" + ("" if isinstance(value, list) else " " + str(value)))
        if isinstance(value, list):
            lines.extend("  - " + item for item in value)
    return "\n".join(lines) + "\n"


class ControllerCompositionTests(unittest.TestCase):
    setUp = ControllerInspectionTests.setUp
    document = ControllerInspectionTests.document
    error = ControllerInspectionTests.error

    def state(self, tests: str | None = "red", *, execution: str = "not-started",
              validation: str = "not-started", notes: str = "", commits: str = "",
              targets: str = "src/example.py, tests/test_example.py", blocker: str = "none") -> None:
        self.fixture.set_state(tests=tests, base=self.fixture.base, extra=notes)
        text = self.fixture.state.read_text()
        text = text.replace("atomic-execution: not-started", "atomic-execution: " + execution)
        text = text.replace("atomic-validation: not-started", "atomic-validation: " + validation)
        text = text.replace("  commits:\n", "  commits: " + commits + "\n")
        text = text.replace("  target_files: src/example.py, tests/test_example.py\n",
                            "  target_files: " + targets + "\n")
        text = text.replace("  blocker: none", "  blocker: " + blocker)
        write(self.fixture.state, text)

    def attempt_command(self, role: str = "implementer", *options: str) -> subprocess.CompletedProcess[bytes]:
        return self.fixture.command("attempt", "--work", str(self.fixture.work), "--task",
                                    str(self.fixture.task), "--leaf", LEAF, "--role", role, *options)

    def seed_attempt(self, role: str = "implementer", number: int = 1,
                     untracked: list[dict] | None = None) -> dict:
        identifier = f"{LEAF}.{role}.{number}"
        result = {
            "schema_version": 1, "kind": "checkpoint_attempt", "attempt_id": identifier,
            "leaf_id": LEAF, "role": role, "attempt": number,
            "supersedes": f"{LEAF}.{role}.{number - 1}" if number > 1 else None,
            "dispatched": {
                "repository_id": digest(str(self.fixture.work / ".git").encode()),
                "worktree_id": digest(str(self.fixture.work).encode()), "branch": "main",
                "head_revision": self.fixture.base, "state_sha256": digest(self.fixture.state.read_bytes()),
                "plan_sha256": digest(self.fixture.plan.read_bytes()),
                "description_sha256": digest(self.fixture.description.read_bytes()),
                "untracked": untracked or [],
            },
            "packet_digest": None, "task_contract_hash": None,
            "input_handoff_digest": None, "telemetry_ref": None,
        }
        write(self.fixture.task / f"checkpoints/attempts/{identifier}.json", canonical(result))
        return result

    def compose(self, kind: str = "red", *, number: int = 1, role: str | None = None,
                body: str | bytes | None = None, env: dict | None = None) -> subprocess.CompletedProcess[bytes]:
        role = role or ("validator" if kind == "review" else "implementer")
        identifier = f"{LEAF}.{role}.{number}"
        if body is not None:
            write(self.fixture.task / f"checkpoints/reports/{identifier}.{kind}.md", body)
        return self.fixture.command("compose", "--work", str(self.fixture.work), "--task",
                                    str(self.fixture.task), "--attempt-id", identifier,
                                    "--checkpoint", kind, env=env)

    def rejected(self, result: subprocess.CompletedProcess[bytes], *codes: str) -> dict:
        data = self.document(result, 1)
        self.assertEqual(set(data), {"schema_version", "kind", "command", "event_id", "reasons"})
        self.assertEqual(data["kind"], "controller_rejection")
        self.assertEqual([item["code"] for item in data["reasons"]], sorted(codes))
        self.assertTrue(all(set(item) == {"code", "detail", "index"} for item in data["reasons"]))
        self.assertNotIn(b"Fixture step complete", result.stderr)
        self.assertNotIn(b"Verified fixture boundary", result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)
        return data

    def seed_test_receipt(self, mode: str = "ordinary", amendments: int = 0) -> dict:
        kind = "pinned" if mode == "characterize" else "red"
        self.state("pinned" if kind == "pinned" else "red")
        write(self.fixture.work / "tests/test_example.py", "assert 2 + 2 == 4\n")
        self.seed_attempt()
        message = self.document(self.compose(kind, body=report_form("RED", Mode=mode)))
        event = message["event_id"]
        message["block"]["amendment_notes"] = amendments
        message.pop("payload_digest")
        message["payload_digest"] = digest(canonical(message).rstrip(b"\n"))
        write(self.fixture.task / f"checkpoints/messages/{event}.json", canonical(message))
        receipt = {
            "schema_version": 1, "kind": "checkpoint_receipt", "event_id": event,
            "payload_digest": message["payload_digest"], "seq": 1, "proposal_ids": [], "files": [],
            "manual_deltas": [], "commit": None, "state_sha256": digest(self.fixture.state.read_bytes()),
            "plan_sha256": digest(self.fixture.plan.read_bytes()), "output_handoff_digest": None,
        }
        write(self.fixture.task / f"checkpoints/receipts/{event}.json", canonical(receipt))
        return message

    def packet(self, label: str, contract: str, *, large: bool = False) -> str:
        local = self.fixture.work / ".ai"
        roots = [
            {"name": "local", "path": str(local), "real_path": str(local), "present": True},
            {"name": "task", "path": str(self.fixture.task), "real_path": str(self.fixture.task), "present": True},
            {"name": "umbrella", "path": str(self.fixture.work.parent / ".ai"), "real_path": None, "present": False},
            {"name": "work", "path": str(self.fixture.work), "real_path": str(self.fixture.work), "present": True},
        ]
        description = "task:" + self.fixture.description.relative_to(self.fixture.task).as_posix()
        sources = []
        for relative in ("principles/architecture.md", "principles/coding.md", "principles/domain.md",
                         "memory/architecture.md", "adr/index.md", "context/runbook.md"):
            sources.append({"label": "local:" + relative, "path": str(local / relative),
                            "part": "stable", "present": False, "sha256": None})
        sources.append({"label": "local:memory/state.md", "path": str(local / "memory/state.md"),
                        "part": "view", "present": False, "sha256": None})
        for part, name, path in (("contract", description, self.fixture.description),
                                 ("contract", "task:state.md", self.fixture.state),
                                 ("view", "task:state.md", self.fixture.state),
                                 ("view", "task:plan.md", self.fixture.plan)):
            sources.append({"label": name, "path": str(path), "part": part, "present": True,
                            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
        body = (b"x" * (LIMIT + 10) + b"\n" if large else b"# Packet\n") + label.encode() + b"\n"
        manifest = {"schema_version": 1, "kind": "role-packet", "hash": "sha256",
                    "parts": {"stable": {"bytes": 1, "sha256": "a" * 64},
                              "contract": {"bytes": 1, "sha256": contract},
                              "view": {"bytes": 1, "sha256": "c" * 64}},
                    "body_sha256": hashlib.sha256(body).hexdigest(), "role": "implementer",
                    "roots": roots, "sources": sorted(sources, key=lambda item: (item["part"], item["label"])),
                    "task": {"description": description, "leaf": LEAF},
                    "git": {"head": self.fixture.base, "branch": "main", "base_commit": None, "changed_paths": None},
                    "derivation": "verbatim-sections@1", "predecessor": None,
                    "design_basis": "unrecorded"}
        identity = hashlib.sha256(canonical(manifest).rstrip(b"\n")).hexdigest()
        write(self.fixture.work / f".git/orchestrail-context/packets/{identity}.md",
              body + b"<!-- manifest\n" + canonical(manifest) + b"-->\n")
        return "sha256:" + identity

    def test_attempt_exact_schema_untracked_handoff_and_no_effect(self) -> None:
        write(self.fixture.work / "scratch.txt", "original scratch\n")
        write(self.fixture.work / ".ai/private.txt", "bookkeeping\n")
        before = snapshot(self.fixture.root)
        first = self.attempt_command("implementer", "--input-handoff-digest", "1" * 64,
                                     "--telemetry-ref", "checkpoint:example.1")
        record = self.document(first)
        self.assertEqual(set(record), ATTEMPT_KEYS)
        self.assertEqual(record["kind"], "checkpoint_attempt")
        self.assertEqual(record["attempt_id"], LEAF + ".implementer.1")
        self.assertEqual(record["attempt"], 1)
        self.assertIsNone(record["supersedes"])
        self.assertEqual(record["input_handoff_digest"], "1" * 64)
        self.assertEqual(record["telemetry_ref"], "checkpoint:example.1")
        self.assertEqual(record["dispatched"], {
            "repository_id": digest(str(self.fixture.work / ".git").encode()),
            "worktree_id": digest(str(self.fixture.work).encode()), "branch": "main",
            "head_revision": self.fixture.base, "state_sha256": digest(self.fixture.state.read_bytes()),
            "plan_sha256": digest(self.fixture.plan.read_bytes()),
            "description_sha256": digest(self.fixture.description.read_bytes()),
            "untracked": [{"path": "scratch.txt", "sha256": digest(b"original scratch\n")}],
        })
        second = self.attempt_command("implementer", "--input-handoff-digest", "1" * 64,
                                      "--telemetry-ref", "checkpoint:example.1")
        self.assertEqual(first.stdout, second.stdout)
        self.assertEqual(snapshot(self.fixture.root), before)

    def test_attempt_lineage_ignores_temporary_files_and_other_roles(self) -> None:
        first = self.seed_attempt()
        self.seed_attempt("validator", 8)
        write(self.fixture.task / f"checkpoints/attempts/{LEAF}.implementer.99.json.tmp", "unfinished")
        record = self.document(self.attempt_command())
        self.assertEqual(record["attempt"], 2)
        self.assertEqual(record["supersedes"], first["attempt_id"])
        self.assertIsNone(record["input_handoff_digest"])
        self.assertIsNone(record["telemetry_ref"])

    def test_attempt_oversized_untracked_inventory_has_no_stdout(self) -> None:
        for index in range(3400):
            write(self.fixture.work / (f"scratch-{index:05d}-" + "x" * 230), b"x")
        before = snapshot(self.fixture.root)
        result = self.attempt_command()
        self.error(result, 3, "unavailable")
        self.assertIn(b"record-too-large", result.stderr)
        self.assertEqual(snapshot(self.fixture.root), before)

    def test_attempt_large_git_observation_reports_record_too_large(self) -> None:
        bindir = self.root / "large-git"
        stub = write(bindir / "git", f"#!{PYTHON} -I\nimport os,sys\n"
                     "if 'status' in sys.argv:\n sys.stdout.buffer.write(b'?' * (17 * 1048576))\n"
                     f"else:\n os.execv({GIT!r}, [{GIT!r}] + sys.argv[1:])\n")
        stub.chmod(0o755)
        environment = {**self.fixture.env, "PATH": str(bindir)}
        result = self.fixture.command("attempt", "--work", str(self.fixture.work), "--task",
                                      str(self.fixture.task), "--leaf", LEAF, "--role", "implementer",
                                      env=environment)
        self.error(result, 3, "unavailable")
        self.assertIn(b"record-too-large", result.stderr)

    def test_attempt_and_compose_containment_stays_inside_repository(self) -> None:
        self.document(self.attempt_command())
        external = self.root / "umbrella/.ai/tasks/todo/task-external"
        external.mkdir(parents=True)
        before = snapshot(self.root)
        for command, suffix in (("attempt", ("--leaf", LEAF, "--role", "implementer")),
                                ("compose", ("--attempt-id", LEAF + ".implementer.1", "--checkpoint", "red"))):
            with self.subTest(command=command):
                result = self.fixture.command(command, "--work", str(self.fixture.work),
                                              "--task", str(external), *suffix)
                self.error(result, 2, "target-outside-repository")
        self.assertEqual(snapshot(self.root), before)

    def test_red_and_pinned_messages_hash_only_dirty_tests(self) -> None:
        for kind, mode in (("red", "ordinary"), ("pinned", "characterize")):
            with self.subTest(kind=kind):
                self.state(kind)
                write(self.fixture.work / "tests/test_example.py", "assert 2 + 2 == 4\n")
                attempt = self.seed_attempt()
                body = report_form("RED", Mode=mode, Evidence=["Exact evidence text α."])
                self.compose(kind, body=body)
                before = snapshot(self.fixture.root)
                result = self.compose(kind)
                message = self.document(result)
                self.assertEqual(set(message), MESSAGE_KEYS)
                self.assertEqual(message["test_paths"], [{"path": "work:tests/test_example.py",
                                                          "sha256": digest(b"assert 2 + 2 == 4\n")}])
                self.assertEqual(message["stage_paths"], ["tests/test_example.py"])
                self.assertEqual(message["changed_paths"], [])
                self.assertEqual(message["report_forms"], ["RED"])
                self.assertEqual(message["test_mode"], mode)
                self.assertEqual(message["frozen_tests"], "not-applicable")
                self.assertEqual(message["task_id"], self.fixture.task.name)
                self.assertEqual(message["expected_parent"], attempt["dispatched"]["head_revision"])
                self.assertEqual(message["report_sha256"], digest(body.encode()))
                self.assertEqual(message["description_sha256"], digest(self.fixture.description.read_bytes()))
                self.assertEqual(message["source_digests"], {"task:state.md": digest(self.fixture.state.read_bytes()),
                                                            "task:plan.md": digest(self.fixture.plan.read_bytes())})
                self.assertEqual(message["evidence"], ["Exact evidence text α."])
                self.assertEqual(message["empty_reasons"], {"findings": "none", "blockers": "none",
                                                           "decisions_needed": "none"})
                self.assertEqual(message["payload_digest"], digest(canonical({k: v for k, v in message.items()
                                                                            if k != "payload_digest"}).rstrip(b"\n")))
                self.assertEqual(self.compose(kind).stdout, result.stdout)
                self.assertEqual(snapshot(self.fixture.root), before)

    def test_green_exemptions_need_exact_notes_and_allow_preceding_red_form(self) -> None:
        for tests, note, mode in (("n-a", "tdd: none — Documentation only.", "n-a"),
                                  (None, "pre-TDD task, TDD step skipped", "not applicable — pre-TDD task")):
            with self.subTest(mode=mode):
                self.state(tests, execution="complete", notes="  notes: " + note + "\n")
                self.seed_attempt()
                body = report_form("RED", Mode=mode) + report_form("GREEN") + "Finalize complete.\n"
                data = self.document(self.compose("green", body=body))
                self.assertEqual(data["test_mode"], "n-a" if tests else "pre-tdd")
                self.assertEqual(data["test_paths"], [])
                self.assertEqual(data["frozen_tests"], "not-applicable")
                self.assertEqual(data["report_forms"], ["RED", "GREEN"])
                self.state(tests, execution="complete")
                self.rejected(self.compose("green"), "checkpoint-mismatch")

    def test_review_aggregates_check_completion_lists_in_report_order(self) -> None:
        self.state("green", execution="complete", validation="complete")
        self.seed_attempt("validator")
        body = report_form("Check", Findings=["First finding."], Evidence=["First evidence."])
        body += report_form("Completion", Findings=["Second finding."], Evidence=["Second evidence."],
                            Next="Review finished.")
        data = self.document(self.compose("review", body=body))
        self.assertEqual(data["report_forms"], ["Check", "Completion"])
        self.assertEqual(data["findings"], ["First finding.", "Second finding."])
        self.assertEqual(data["evidence"], ["First evidence.", "Second evidence."])
        self.assertEqual(data["next_gate"], "Review finished.")
        self.assertEqual(data["verdict"], "DONE")
        self.assertIsNone(data["expected_parent"])
        self.assertIsNone(data["test_mode"])
        self.assertEqual(data["stage_paths"], [])
        self.state("green", execution="complete", validation="failed")
        self.assertEqual(self.document(self.compose("review", body=report_form("Check", Verdict="NEEDS WORK")))["verdict"], "NEEDS WORK")

    def test_superseded_attempt_precedes_report_and_block_errors(self) -> None:
        self.state("failed")
        self.seed_attempt()
        self.seed_attempt(number=2)
        self.rejected(self.compose(body="ORCHESTRAIL_REPORT_V1 marker\n"), "attempt-superseded")
        self.rejected(self.compose(number=3, body=report_form("RED")), "attempt-unknown")

    def test_checkpoint_consistency_collects_state_and_form_failures(self) -> None:
        cases = [
            ("red", "not-started", "not-started", "not-started", report_form("RED"), ["checkpoint-mismatch"]),
            ("red", "failed", "not-started", "not-started", report_form("RED"), ["red-not-established"]),
            ("red", "green", "complete", "not-started", report_form("RED") + report_form("GREEN"),
             ["checkpoint-mismatch", "report-form-unexpected"]),
            ("red", "not-started", "not-started", "not-started", "No forms here.\n",
             ["checkpoint-mismatch", "report-form-missing"]),
            ("pinned", "red", "not-started", "not-started", report_form("RED", Mode="characterize"), ["checkpoint-mismatch"]),
            ("green", "green", "complete", "not-started", report_form("GREEN"), ["checkpoint-mismatch"]),
            ("review", "green", "complete", "failed", report_form("Check"), ["checkpoint-mismatch"]),
        ]
        for kind, tests, execution, validation, body, codes in cases:
            with self.subTest(kind=kind, tests=tests, body=body[:25]):
                self.state(tests, execution=execution, validation=validation)
                self.seed_attempt("validator" if kind == "review" else "implementer")
                self.rejected(self.compose(kind, body=body), *codes)

    def test_rejection_details_name_each_field_and_status_to_correct(self) -> None:
        self.state("not-started")
        self.seed_attempt()
        write(self.fixture.work / "tests/test_example.py", "assert 2 + 2 == 4\n")
        body = report_form("RED", **{"Acceptance criteria": "2/2 mapped",
                                     "Tests": "tests/test_example.py, identities in delta"})
        data = self.rejected(self.compose(body=body), "checkpoint-mismatch",
                             "report-form-unexpected", "test-paths-unreported")
        details = {item["code"]: item["detail"] for item in data["reasons"]}
        self.assertIn("RED Acceptance criteria", details["report-form-unexpected"])
        self.assertIn("list", details["report-form-unexpected"])
        self.assertNotIn("2/2 mapped", details["report-form-unexpected"])
        self.assertIn("atomic-tests not-started", details["checkpoint-mismatch"])
        self.assertIn("expected atomic-tests red", details["checkpoint-mismatch"])
        self.assertIn("tests/test_example.py", details["test-paths-unreported"])
        data = self.rejected(self.compose(body=report_form("RED") + report_form("GREEN")),
                             "checkpoint-mismatch", "report-form-unexpected")
        details = {item["code"]: item["detail"] for item in data["reasons"]}
        self.assertIn("found RED, GREEN", details["report-form-unexpected"])

    def test_corrected_report_is_accepted_as_a_new_attempt_without_touching_the_rejected_one(self) -> None:
        self.state("not-started")
        self.seed_attempt()
        write(self.fixture.work / "tests/test_example.py", "assert 2 + 2 == 4\n")
        self.rejected(self.compose(body=report_form("RED", Tests="tests/test_example.py, identities in delta")),
                      "checkpoint-mismatch", "test-paths-unreported")
        report = self.fixture.task / f"checkpoints/reports/{LEAF}.implementer.1.red.md"
        original = report.read_bytes()
        attempt = self.document(self.attempt_command())
        self.assertEqual((attempt["attempt"], attempt["supersedes"]), (2, LEAF + ".implementer.1"))
        write(self.fixture.task / f"checkpoints/attempts/{attempt['attempt_id']}.json", canonical(attempt))
        self.state("red")
        data = self.document(self.compose(number=2, body=report_form("RED")))
        self.assertEqual(data["stage_paths"], ["tests/test_example.py"])
        self.assertEqual(report.read_bytes(), original)

    def test_report_forms_are_strict_ordered_and_role_bound(self) -> None:
        self.state("red")
        self.seed_attempt()
        for body in (report_form("RED", Mode="characterize"), report_form("RED") * 2,
                     report_form("GREEN"), report_form("RED") + report_form("Check")):
            with self.subTest(body=body[:65]):
                self.rejected(self.compose(body=body), "report-form-unexpected")
        incomplete = report_form("RED").replace("Task: " + LEAF + "\nOutcome:", "Outcome:")
        self.rejected(self.compose(body=incomplete), "report-form-missing")
        self.seed_attempt("validator")
        self.rejected(self.compose("red", role="validator", body=report_form("RED")), "checkpoint-mismatch")

    def test_report_disk_rejections_are_safe_and_precede_content_checks(self) -> None:
        self.state("failed")
        self.seed_attempt()
        cases = [(report_form("RED").replace("\n", "\r\n").encode(), ["report-not-canonical"]),
                 (report_form("RED").encode() + b"\n", ["report-not-canonical"]),
                 (report_form("RED").rstrip("\n").encode(), ["report-not-canonical"]),
                 (b"ORCHESTRAIL_REPORT_V1 private\nORCHESTRAIL_DISPATCH_V1 private\n", ["report-contains-marker"]),
                 (b"\xff\n", ["invalid-utf8"])]
        for body, codes in cases:
            with self.subTest(codes=codes, size=len(body)):
                self.rejected(self.compose(body=body), *codes)

    def test_compose_oversized_input_and_missing_contract_have_empty_stdout(self) -> None:
        self.seed_attempt()
        self.error(self.compose(body=b"x" * (LIMIT + 1)), 2, "input-too-large")
        write(self.fixture.source / "rules/contract-reports.md", "No report anchors.\n")
        result = self.compose(body=report_form("RED"))
        self.error(result, 3, "unavailable")
        self.assertIn(b"report-contract-unavailable", result.stderr)

    def test_existing_message_is_repeated_exactly_or_rejected(self) -> None:
        self.state()
        self.seed_attempt()
        first = self.compose(body=report_form("RED"))
        message = self.document(first)
        path = self.fixture.task / f"checkpoints/messages/{message['event_id']}.json"
        write(path, first.stdout)
        self.assertEqual(self.compose().stdout, first.stdout)
        altered = dict(message, next_gate="A different next gate.")
        altered.pop("payload_digest")
        altered["payload_digest"] = digest(canonical(altered).rstrip(b"\n"))
        write(path, canonical(altered))
        self.rejected(self.compose(), "event-exists")

    def test_branch_identity_rejects_same_head_wrong_branch(self) -> None:
        self.state()
        self.seed_attempt()
        self.fixture.git("checkout", "-qb", "other")
        self.rejected(self.compose(body=report_form("RED")), "worktree-changed")
        self.fixture.git("checkout", "-q", "main")
        write(self.fixture.state, self.fixture.state.read_text().replace("  branch: main", "  branch: declared-other"))
        self.rejected(self.compose(), "worktree-changed")
        self.state()
        self.fixture.git("tag", "main")
        self.assertEqual(self.document(self.compose())["branch"], "main")

    def test_frozen_receipt_paths_detect_amendments_in_all_note_forms(self) -> None:
        original = self.seed_test_receipt()
        self.state("green", execution="complete")
        self.seed_attempt(number=2)
        data = self.document(self.compose("green", number=2, body=report_form("GREEN")))
        self.assertEqual(data["frozen_tests"], "intact")
        self.assertEqual(data["test_mode"], "ordinary")
        self.assertEqual(data["test_paths"], original["test_paths"])
        write(self.fixture.work / "tests/test_example.py", "assert 3 + 3 == 6\n")
        self.assertEqual(self.document(self.compose("green", number=2))["frozen_tests"], "changed-unrecorded")
        for notes in ("  notes: tdd: test amended — Updated assertion.\n",
                      "  notes: Evidence.\n    tdd: test amended — Updated assertion.\n",
                      "  notes: tdd: red digest — first → test_first; second → test_second; tdd: test amended — Updated assertion.\n"):
            with self.subTest(notes=notes):
                self.state("green", execution="complete", notes=notes)
                data = self.document(self.compose("green", number=2))
                self.assertEqual(data["frozen_tests"], "amended")
                self.assertEqual(data["block"]["amendment_notes"], 1)
                self.assertEqual(data["stage_paths"], ["tests/test_example.py"])
                self.assertEqual(data["changed_paths"][0]["sha256"], digest(b"assert 3 + 3 == 6\n"))

    def test_manual_test_commit_supplies_paths_and_parent_after_head_advances(self) -> None:
        self.state()
        self.seed_attempt()
        write(self.fixture.work / "tests/test_example.py", "assert 4 + 4 == 8\n")
        self.fixture.git("add", "--", "tests/test_example.py")
        self.fixture.git("commit", "-qm", "test(example): pin expected behavior")
        test_commit = self.fixture.git("rev-parse", "HEAD").stdout.decode().strip()
        self.state("green", execution="complete", commits=test_commit)
        write(self.fixture.work / "src/example.py", "VALUE = 2\n")
        data = self.document(self.compose("green", body=report_form("GREEN")))
        self.assertEqual(data["frozen_tests"], "unknown")
        self.assertEqual(data["expected_parent"], test_commit)
        self.assertEqual(data["head_revision"], test_commit)
        self.assertEqual(data["test_paths"], [{"path": "work:tests/test_example.py", "sha256": digest(b"assert 4 + 4 == 8\n")}])
        self.assertEqual(data["stage_paths"], ["src/example.py"])
        self.fixture.work.joinpath("src/example.py").unlink()
        data = self.document(self.compose("green"))
        self.assertEqual(data["changed_paths"], [{"path": "work:src/example.py", "sha256": None}])
        self.assertEqual(data["stage_paths"], ["src/example.py"])

    def test_compose_rejects_unusable_revisions_before_publication(self) -> None:
        good, notes = self.fixture.base, "  notes: tdd: none \u2014 Documentation only.\n"
        for commits in ("abc1234 test: cover parser", good[:-1], good.upper(), "loose words",
                        f"{good} test: cover a, abc1234 feat: parse a"):
            with self.subTest(commits=commits):
                self.state("n-a", execution="complete", notes=notes, commits=commits)
                self.seed_attempt()
                before = snapshot(self.fixture.task / "checkpoints/attempts")
                data = self.rejected(self.compose("green", body=report_form("GREEN")), "block-invalid")
                self.assertIn("commits", data["reasons"][0]["detail"])
                self.assertEqual(snapshot(self.fixture.task / "checkpoints/attempts"), before)
        with self.subTest(base="abbreviated"):
            self.state("n-a", execution="complete", notes=notes)
            write(self.fixture.state, self.fixture.state.read_text().replace("base_commit: " + good, "base_commit: " + good[:7]))
            data = self.rejected(self.compose("green"), "block-invalid")
            self.assertIn("base_commit", data["reasons"][0]["detail"])
        with self.subTest(commits="none"):
            self.state("n-a", execution="complete", notes=notes, commits="none")
            self.assertEqual(self.document(self.compose("green"))["expected_parent"], good)

    def test_unlisted_changes_compare_dispatch_scratch_digest_and_report_all_paths(self) -> None:
        self.state()
        write(self.fixture.work / "scratch.txt", "scratch\n")
        self.seed_attempt(untracked=[{"path": "scratch.txt", "sha256": digest(b"scratch\n")}])
        self.document(self.compose(body=report_form("RED")))
        write(self.fixture.work / "scratch.txt", "changed scratch\n")
        write(self.fixture.work / "extra.py", "changed source\n")
        data = self.rejected(self.compose(), "unlisted-changes")
        detail = " ".join(item["detail"] for item in data["reasons"])
        self.assertIn("scratch.txt", detail)
        self.assertIn("extra.py", detail)

    def test_red_reports_must_name_each_dirty_target_path(self) -> None:
        self.state()
        self.seed_attempt()
        write(self.fixture.work / "src/example.py", "VALUE = 2\n")
        data = self.rejected(self.compose(body=report_form("RED")), "test-paths-unreported")
        self.assertIn("src/example.py", data["reasons"][0]["detail"])
        result = self.compose(body=report_form("RED", Tests=["src/example.py test_changed"]))
        self.assertEqual(self.document(result)["stage_paths"], ["src/example.py"])

    def test_selected_content_rejects_conversion_symlinks_cr_and_directories(self) -> None:
        for case in ("filter", "ident", "text", "eol", "working-tree-encoding", "symlink", "cr", "directory"):
            with self.subTest(case=case):
                self.fixture = ProjectFixture(self.root / ("content-" + case))
                self.state()
                path = self.fixture.work / "tests/test_example.py"
                if case == "symlink":
                    path.unlink()
                    path.symlink_to("../src/example.py")
                elif case == "directory":
                    path.unlink()
                    path.mkdir()
                    write(path / "nested.txt", "nested\n")
                else:
                    write(path, "assert 2 == 2\r\n" if case == "cr" else "assert 2 == 2\n")
                if case in ("filter", "ident", "text", "eol", "working-tree-encoding"):
                    values = {"filter": "filter=example", "ident": "ident", "text": "text", "eol": "eol=lf",
                              "working-tree-encoding": "working-tree-encoding=UTF-8"}
                    write(self.fixture.work / ".git/info/attributes", "tests/test_example.py " + values[case] + "\n")
                self.seed_attempt()
                result = self.compose(body=report_form("RED"))
                data = self.document(result, 1)
                self.assertIn("unsupported-content", [reason["code"] for reason in data["reasons"]])
                self.assertNotIn(b"Fixture step complete", result.stderr)

    def test_sentinel_named_filters_never_execute_and_are_unsupported(self) -> None:
        for driver in ("unset", "unspecified"):
            with self.subTest(driver=driver):
                self.fixture = ProjectFixture(self.root / ("filter-" + driver))
                self.state()
                sentinel = self.fixture.root / "filter-executed"
                self.fixture.git("config", "filter." + driver + ".clean", f"touch '{sentinel}'; cat")
                write(self.fixture.work / ".git/info/attributes", f"tests/test_example.py filter={driver}\n")
                write(self.fixture.work / "tests/test_example.py", "assert 2 == 2\n")
                self.seed_attempt()
                before = snapshot(self.fixture.root)
                self.rejected(self.compose(body=report_form("RED")), "unsupported-content")
                self.assertFalse(sentinel.exists())
                after = snapshot(self.fixture.root)
                after.pop(f"workspace/{self.fixture.task.relative_to(self.fixture.work)}/checkpoints/reports/{LEAF}.implementer.1.red.md")
                self.assertEqual(after, before)

    def test_deltas_preserve_operation_targets_and_source_coordinates(self) -> None:
        self.state()
        self.seed_attempt()
        operations = [
            {"op": "plan-status", "row": LEAF, "from": "in-progress", "to": "done"},
            {"op": "block-field", "block": "T-02", "field": "rollup", "from": "not-started", "to": "done"},
            {"op": "block-notes-append", "block": "T-02", "text": "Retain target identity."},
            {"op": "section-append", "section": "## Improvement Proposals (" + LEAF + ")", "lines": ["Exact addition."]},
            {"op": "request", "action": "compress-state"},
        ]
        structured = "\n" + "".join(canonical(item).decode() for item in operations)
        manual = "Apply the existing proposal update.\n"
        body = report_form("RED") + "~~~~delta\n" + structured + "~~~~\n"
        body += "```delta\n" + manual + "```\n```delta\n\n```\n"
        data = self.document(self.compose(body=body))
        self.assertEqual(data["proposed_delta"], [dict(item, block_index=0, line=index + 2)
                                                  for index, item in enumerate(operations)])
        self.assertEqual(data["manual_deltas"], [{"block": 1, "sha256": digest(manual.encode()), "reason": "delta-unstructured"},
                                                 {"block": 2, "sha256": digest(b"\n"), "reason": "delta-empty"}])

    def test_delta_invalid_json_strings_and_truncation_are_rejected(self) -> None:
        self.state()
        self.seed_attempt()
        cases = [('{}', "delta-invalid"), ('{"op":"request","action":"compress-state","extra":"x"}', "delta-invalid"),
                 ('{"op":"request","action":"compress-state","action":"compress-state"}', "delta-invalid"),
                 ('{"op":"request","action":null}', "delta-invalid"),
                 ('{"op":"request","action":"compress-state\\n"}', "delta-invalid"),
                 ('{"op":"request","action":"\\ud800"}', "delta-invalid"),
                 ('{"op":"request","action":NaN}', "delta-invalid"),
                 ('...', "delta-truncated"), ('…', "delta-truncated"),
                 ('Private [truncated] data', "delta-truncated"), ('Private [omitted] data', "delta-truncated")]
        for content, code in cases:
            with self.subTest(content=content):
                self.rejected(self.compose(body=report_form("RED") + "```delta\n" + content + "\n```\n"), code)
        self.rejected(self.compose(body=report_form("RED") + "```delta\nUnterminated.\n"), "delta-truncated")

    def test_packet_successors_and_receipts_use_latest_role_note_and_tail_manifest(self) -> None:
        first = self.packet("first", "1" * 64)
        second = self.packet("second", "2" * 64, large=True)
        self.state("n-a", execution="complete", notes="  notes: tdd: none — Documentation only.; context-packet: implementer " + first + "\n")
        attempt = self.document(self.attempt_command("implementer", "--input-handoff-digest", "3" * 64,
                                                   "--telemetry-ref", "example.boundary"))
        self.assertEqual((attempt["packet_digest"], attempt["task_contract_hash"]), (first, "sha256:" + "1" * 64))
        write(self.fixture.task / f"checkpoints/attempts/{attempt['attempt_id']}.json", canonical(attempt))
        receipt = "context-receipt: implementer packet " + second + " fresh epoch 2"
        notes = ("  notes: tdd: none — Documentation only.; context-packet: implementer " + first + "\n"
                 "    context-packet: implementer successor " + second + " — source-changed; " + receipt + "\n"
                 "  notes: context-packet: validator none — disabled\n")
        self.state("n-a", execution="complete", notes=notes)
        data = self.document(self.compose("green", body=report_form("GREEN")))
        self.assertEqual((data["packet_digest"], data["task_contract_hash"]), (second, "sha256:" + "2" * 64))
        self.assertEqual(data["context_receipt"], receipt)
        self.assertEqual(data["input_handoff_digest"], "3" * 64)
        self.assertEqual(data["telemetry_ref"], "example.boundary")
        self.assertEqual(set(data), MESSAGE_KEYS)

    def test_missing_unreadable_invalid_and_disabled_packets_clear_both_fields(self) -> None:
        packet = self.packet("bad", "4" * 64)
        path = self.fixture.work / (".git/orchestrail-context/packets/" + packet[7:] + ".md")
        cases = ["none — disabled", "successor none — unavailable", "sha256:" + "f" * 64,
                 packet, packet]
        for index, entry in enumerate(cases):
            with self.subTest(entry=entry, index=index):
                if index == 3:
                    write(path, "No manifest.\n")
                if index == 4:
                    path.chmod(0)
                self.state("n-a", execution="complete", notes="  notes: tdd: none — Documentation only.; context-packet: implementer " + entry + "\n")
                attempt = self.document(self.attempt_command())
                self.assertIsNone(attempt["packet_digest"])
                self.assertIsNone(attempt["task_contract_hash"])
                self.seed_attempt()
                data = self.document(self.compose("green", body=report_form("GREEN")))
                self.assertIsNone(data["packet_digest"])
                self.assertIsNone(data["task_contract_hash"])

    def test_malformed_attempt_records_do_not_gain_active_identity(self) -> None:
        self.state()
        record = self.seed_attempt()
        record["attempt"] = True
        write(self.fixture.task / f"checkpoints/attempts/{record['attempt_id']}.json", canonical(record))
        self.rejected(self.compose(body=report_form("RED")), "journal-record-invalid")


    def test_attempt_and_message_packet_reads_are_bounded_from_file_end(self) -> None:
        import builtins
        import io
        from contextlib import redirect_stderr, redirect_stdout
        from unittest.mock import patch

        packet = self.packet("observed-tail", "5" * 64, large=True)
        self.state("n-a", execution="complete", notes="  notes: tdd: none — Documentation only.; context-packet: implementer " + packet + "\n")
        packet_path = self.fixture.work / (".git/orchestrail-context/packets/" + packet[7:] + ".md")
        # The helper reads backwards in 4096-byte chunks until it holds four newlines: the last
        # three lines plus the newline that ends the fourth from the end. The manifest line
        # embeds absolute fixture roots, so derive the bound from those fixture bytes rounded
        # up to whole chunks, with no spare one, and keep it far below a whole-packet read.
        chunk = 4096
        content = packet_path.read_bytes()
        needed = sum(len(line) for line in content.splitlines(keepends=True)[-3:]) + 1
        bound = -(-needed // chunk) * chunk
        self.assertLess(bound * 4, len(content), (bound, len(content)))
        sys.dont_write_bytecode = True
        spec = importlib.util.spec_from_file_location("checkpoint_packet_observation", ENGINE)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        self.addCleanup(sys.modules.pop, spec.name, None)
        spec.loader.exec_module(module)
        observations = []

        class ObservedFile:
            def __init__(self, stream: object) -> None:
                self.stream = stream

            def __getattr__(self, name: str) -> object:
                return getattr(self.stream, name)

            def __enter__(self) -> object:
                self.stream.__enter__()
                return self

            def __exit__(self, *args: object) -> object:
                return self.stream.__exit__(*args)

            def read(self, size: int = -1) -> object:
                offset = self.stream.tell()
                data = self.stream.read(size)
                observations.append((offset, len(data)))
                return data

            def readline(self, size: int = -1) -> object:
                offset = self.stream.tell()
                data = self.stream.readline(size)
                observations.append((offset, len(data)))
                return data

        def wrapped(opener: object) -> object:
            def opening(*args: object, **kwargs: object) -> object:
                stream = opener(*args, **kwargs)
                # os.fdopen opens through the patched io.open; wrap a stream once so
                # each read is counted once.
                if isinstance(stream, ObservedFile):
                    return stream
                try:
                    observed = os.fstat(stream.fileno())
                except (OSError, AttributeError):
                    return stream
                return ObservedFile(stream) if os.path.samestat(observed, packet_path.stat()) else stream
            return opening

        def observed_command(command: str, *suffix: str) -> dict:
            observations.clear()
            output = io.BytesIO()
            text_output = io.TextIOWrapper(output, encoding="utf-8", write_through=True)
            diagnostics = io.StringIO()
            args = [command, "--work", str(self.fixture.work), "--task", str(self.fixture.task), *suffix]
            with patch.dict(os.environ, self.fixture.env, clear=True), redirect_stdout(text_output), redirect_stderr(diagnostics):
                with patch("builtins.open", wrapped(builtins.open)), patch("io.open", wrapped(io.open)), patch("os.fdopen", wrapped(os.fdopen)):
                    status = module.main(args)
            self.assertEqual(status, 0, diagnostics.getvalue())
            result = json.loads(output.getvalue())
            self.assertEqual(result["packet_digest"], packet)
            self.assertTrue(observations, "Packet reads must be observed for each command")
            self.assertTrue(all(offset >= packet_path.stat().st_size - bound for offset, size in observations), observations)
            self.assertLessEqual(sum(size for offset, size in observations), bound)
            text_output.detach()
            return result

        attempt = observed_command("attempt", "--leaf", LEAF, "--role", "implementer")
        write(self.fixture.task / f"checkpoints/attempts/{attempt['attempt_id']}.json", canonical(attempt))
        write(self.fixture.task / f"checkpoints/reports/{attempt['attempt_id']}.green.md", report_form("GREEN"))
        before = snapshot(self.fixture.root)
        observed_command("compose", "--attempt-id", attempt["attempt_id"], "--checkpoint", "green")
        self.assertEqual(snapshot(self.fixture.root), before)


class ControllerCompositionRepairTests(unittest.TestCase):
    setUp = ControllerCompositionTests.setUp
    document = ControllerCompositionTests.document
    rejected = ControllerCompositionTests.rejected
    state = ControllerCompositionTests.state
    seed_attempt = ControllerCompositionTests.seed_attempt
    attempt_command = ControllerCompositionTests.attempt_command
    compose = ControllerCompositionTests.compose
    packet = ControllerCompositionTests.packet

    def test_report_and_delta_lines_preserve_inline_unicode_separators(self) -> None:
        for separator in ("\u2028", "\u2029", "\x85", "\v", "\f"):
            for placement in ("list", "scalar", "delta", "notes"):
                with self.subTest(separator=repr(separator), placement=placement):
                    literal = "Preserve" + separator + "this item exactly."
                    notes = "  notes: tdd: none — Documentation only.\n"
                    if placement == "notes":
                        notes += "  notes: tdd: test amended — " + literal + "\n"
                    self.state("n-a", execution="complete", notes=notes)
                    self.seed_attempt()
                    overrides = {"Findings": [literal]} if placement == "list" else {"Next": literal} if placement == "scalar" else {}
                    body = report_form("GREEN", **overrides)
                    if placement == "delta":
                        operation = {"op": "block-notes-append", "block": "T-02", "text": literal}
                        body += "```delta\n" + canonical(operation).decode() + "```\n"
                    report = self.fixture.task / f"checkpoints/reports/{LEAF}.implementer.1.green.md"
                    write(report, body)
                    before = snapshot(self.fixture.root)
                    data = self.document(self.compose("green"))
                    if placement == "list":
                        self.assertEqual(data["findings"], [literal])
                    elif placement == "scalar":
                        self.assertEqual(data["next_gate"], literal)
                    elif placement == "delta":
                        self.assertEqual(data["proposed_delta"], [dict(operation, block_index=0, line=1)])
                    else:
                        self.assertEqual(data["block"]["amendment_notes"], 1)
                        observed = json.loads(self.fixture.inspect().stdout)
                        self.assertIn("tdd: test amended — " + literal, observed["leaf"]["notes"])
                    self.assertEqual(data["report_sha256"], digest(body.encode()))
                    self.assertEqual(snapshot(self.fixture.root), before)

    def test_invalid_target_paths_do_not_short_circuit_content_reasons(self) -> None:
        self.state("not-started", targets="../invalid.py, tests/test_example.py")
        self.seed_attempt()
        write(self.fixture.work / "tests/test_example.py", "assert 2 + 2 == 4\n")
        write(self.fixture.work / "src/example.py", "VALUE = 2\n")
        body = 'No forms.\n\n```delta\n{"op":"request","action":"invalid"}\n```\n'
        write(self.fixture.task / f"checkpoints/reports/{LEAF}.implementer.1.red.md", body)
        before = snapshot(self.fixture.root)
        data = self.rejected(self.compose(), "checkpoint-mismatch", "delta-invalid",
                             "report-form-missing", "test-paths-unreported", "unlisted-changes",
                             "unsupported-content")
        self.assertTrue(all(item["index"] is None for item in data["reasons"]))
        self.assertEqual(snapshot(self.fixture.root), before)

    def test_unrelated_untracked_symlinks_hash_raw_targets_without_dereference(self) -> None:
        for label, target in (("relative", "src/example.py"), ("dangling", "missing-target"),
                              ("external", str(self.root / "outside-private")),
                              ("unicode", "missing-α-target")):
            with self.subTest(target=label):
                self.fixture = ProjectFixture(self.root / ("link-" + label))
                self.state("n-a", execution="complete", notes="  notes: tdd: none — Documentation only.\n")
                link = self.fixture.work / "scratch-link"
                link.symlink_to(target)
                if label == "external":
                    write(Path(target), b"Sensitive outside bytes.\n").chmod(0)
                before = snapshot(self.fixture.root)
                attempt = self.document(self.attempt_command())
                self.assertEqual(attempt["dispatched"]["untracked"],
                                 [{"path": "scratch-link", "sha256": digest(os.fsencode(target))}])
                self.assertEqual(snapshot(self.fixture.root), before)
                write(self.fixture.task / f"checkpoints/attempts/{attempt['attempt_id']}.json", canonical(attempt))
                self.document(self.compose("green", body=report_form("GREEN")))
                if label == "external":
                    Path(target).chmod(0o600)
                    write(Path(target), "Different outside bytes.\n")
                    self.document(self.compose("green"))
                link.unlink()
                link.symlink_to(target + "-changed")
                self.rejected(self.compose("green"), "unlisted-changes")
                self.state("red", targets="scratch-link")
                self.rejected(self.compose("red", body=report_form("RED", Tests=["scratch-link test_link"])),
                              "unsupported-content")

    def test_packet_fields_require_the_complete_manifest_schema(self) -> None:
        packet = self.packet("complete-schema", "6" * 64)
        path = self.fixture.work / (".git/orchestrail-context/packets/" + packet[7:] + ".md")
        original = json.loads(path.read_bytes().split(b"\n")[-3])
        variants = []
        for key in ("derivation", "roots", "sources", "body_sha256", "role", "task", "git", "design_basis", "predecessor"):
            manifest = json.loads(json.dumps(original))
            del manifest[key]
            variants.append(("missing-" + key, manifest))
        for label, changes in (
                ("empty-roots", {"roots": []}), ("empty-sources", {"sources": []}),
                ("empty-git", {"git": {}}), ("null-task", {"task": None}),
                ("unsupported-derivation", {"derivation": "future@2"}),
                ("unknown-top-level-field", {"extension": True}),
                ("wrong-body-digest", {"body_sha256": "not-a-digest"}),
                ("wrong-role", {"role": "reviewer"}),
                ("wrong-design-basis", {"design_basis": "accepted"}),
                ("wrong-predecessor", {"predecessor": "invalid"})):
            variants.append((label, dict(original, **changes)))
        for label, part in (("missing-view", "view"), ("missing-stable", "stable")):
            manifest = json.loads(json.dumps(original))
            del manifest["parts"][part]
            variants.append((label, manifest))
        for value in (None, 0, -1, True, "1"):
            manifest = json.loads(json.dumps(original))
            manifest["parts"]["contract"]["bytes"] = value
            variants.append(("invalid-part-length-" + str(value), manifest))
        manifest = json.loads(json.dumps(original))
        manifest["task"]["description"] = None
        variants.append(("missing-description-label", manifest))
        manifest = json.loads(json.dumps(original))
        manifest["git"]["changed_paths"] = []
        variants.append(("implementer-with-diff", manifest))
        for label, manifest in variants:
            for command in ("attempt", "compose"):
                with self.subTest(manifest=label, command=command):
                    write(path, b"<!-- manifest\n" + canonical(manifest) + b"-->\n")
                    self.state("n-a", execution="complete", notes="  notes: tdd: none — Documentation only.; context-packet: implementer " + packet + "\n")
                    self.seed_attempt()
                    if command == "compose":
                        write(self.fixture.task / f"checkpoints/reports/{LEAF}.implementer.1.green.md", report_form("GREEN"))
                    before = snapshot(self.fixture.root)
                    result = self.attempt_command() if command == "attempt" else self.compose("green")
                    data = self.document(result)
                    self.assertEqual((data["packet_digest"], data["task_contract_hash"]), (None, None))
                    self.assertEqual(snapshot(self.fixture.root), before)

    def test_report_list_scalars_require_canonical_empty_reasons(self) -> None:
        self.state("n-a", execution="complete", notes="  notes: tdd: none — Documentation only.\n")
        self.seed_attempt()
        for field in ("Acceptance criteria", "Findings", "Blockers", "Decisions needed", "Evidence"):
            for value in ("Unrecognized scalar.", "unknown", "unknown — ", "not applicable — ", "None"):
                with self.subTest(field=field, value=value):
                    body = report_form("GREEN", **{field: value})
                    write(self.fixture.task / f"checkpoints/reports/{LEAF}.implementer.1.green.md", body)
                    before = snapshot(self.fixture.root)
                    self.rejected(self.compose("green"), "report-form-unexpected")
                    self.assertEqual(snapshot(self.fixture.root), before)
        self.state("green", execution="complete", validation="complete")
        self.seed_attempt("validator")
        body = report_form("Check", Findings=["An observed finding."])
        body += report_form("Completion", Findings="Unrecognized scalar.")
        self.rejected(self.compose("review", body=body), "report-form-unexpected")

    def test_manual_test_commit_retains_every_representable_work_path(self) -> None:
        with self.subTest(work="repository-root"):
            self.state()
            self.seed_attempt()
            write(self.fixture.work / "tests/test_example.py", "assert 3 + 3 == 6\n")
            write(self.fixture.plan, self.fixture.plan.read_bytes() + b"\n")
            plan_path = self.fixture.plan.relative_to(self.fixture.work).as_posix()
            self.fixture.git("add", "--", "tests/test_example.py", plan_path)
            self.fixture.git("commit", "-qm", "test(checkpoints): preserve test and bookkeeping evidence")
            revision = self.fixture.git("rev-parse", "HEAD").stdout.decode().strip()
            self.state("green", execution="complete", commits=revision)
            data = self.document(self.compose("green", body=report_form("GREEN")))
            self.assertEqual(data["test_paths"], [
                {"path": "work:" + plan_path, "sha256": digest(self.fixture.plan.read_bytes())},
                {"path": "work:tests/test_example.py", "sha256": digest(b"assert 3 + 3 == 6\n")},
            ])
            self.assertEqual(data["frozen_tests"], "unknown")
            self.assertEqual(data["stage_paths"], [])
        with self.subTest(work="repository-subdirectory"):
            self.fixture = ProjectFixture(self.root / "subdirectory", ignored=True)
            repository = self.fixture.work
            self.fixture.work = repository / "component"
            self.fixture.work.mkdir()
            self.state()
            attempt = self.document(self.attempt_command())
            write(self.fixture.task / f"checkpoints/attempts/{attempt['attempt_id']}.json", canonical(attempt))
            write(self.fixture.work / "tests/test_example.py", "assert 4 + 4 == 8\n")
            write(self.fixture.work / ".ai/bookkeeping.md", "Exact local bookkeeping.\n")
            write(repository / "outside.py", "OUTSIDE = 1\n")
            self.fixture.git("add", "--", "tests/test_example.py", "../outside.py")
            self.fixture.git("add", "-f", "--", ".ai/bookkeeping.md", str(self.fixture.plan))
            self.fixture.git("commit", "-qm", "test(checkpoints): retain work-relative evidence")
            revision = self.fixture.git("rev-parse", "HEAD").stdout.decode().strip()
            self.state("green", execution="complete", commits=revision)
            data = self.document(self.compose("green", body=report_form("GREEN")))
            self.assertEqual(data["test_paths"], [
                {"path": "work:.ai/bookkeeping.md", "sha256": digest(b"Exact local bookkeeping.\n")},
                {"path": "work:tests/test_example.py", "sha256": digest(b"assert 4 + 4 == 8\n")},
            ])
            self.assertTrue(all(".." not in item["path"].split("/") for item in data["test_paths"]))
            self.assertEqual(data["stage_paths"], [])


class ControllerRenderingTests(unittest.TestCase):
    setUp = ControllerCompositionTests.setUp
    document = ControllerCompositionTests.document
    error = ControllerCompositionTests.error
    state = ControllerCompositionTests.state
    compose = ControllerCompositionTests.compose
    attempt_command = ControllerCompositionTests.attempt_command

    def configure(self, kind: str = "green", *, verdict: str = "DONE",
                  leaf_status: str | None = None, parent_status: str = "done",
                  integration: str = "in-progress") -> None:
        tests = kind if kind in ("red", "pinned") else "n-a"
        self.state(tests, execution="complete" if kind in ("green", "review") else "not-started",
                   validation=("complete" if verdict == "DONE" else "failed") if kind == "review" else "not-started",
                   notes="  notes: tdd: none — Fixture exercises checkpoint bookkeeping.\n")
        parent = ("[composite] T-02 | Parent | integration-validation: " + integration +
                  " | rollup: done\n  children: T-01\n  blocker: none\n"
                  "  notes: First note.\n     Continued evidence.\n"
                  "  state_receipts: opaque receipt bytes\n"
                  "  notes: Last note.\n     Last continuation.\n"
                  "  opaque: Preserve café\u2028inline\u0085bytes.\n"
                  "  state_receipts: another opaque receipt\n")
        write(self.fixture.state, self.fixture.state.read_bytes() + parent.encode())
        self.fixture.set_plan([(LEAF, "leaf", leaf_status or ("done" if kind == "review" else "in-progress"), "—"),
                               ("T-02", "composite", parent_status, "—"),
                               ("T-03", "leaf", "done", "—")], typed=True)

    def message(self, operations: list[dict], kind: str = "green", *, verdict: str = "DONE",
                manual: bool = False) -> dict:
        role = "validator" if kind == "review" else "implementer"
        attempt = self.document(self.attempt_command(role))
        write(self.fixture.task / f"checkpoints/attempts/{attempt['attempt_id']}.json", canonical(attempt))
        form = report_form("Check", Verdict=verdict) if kind == "review" else report_form(
            "RED", Mode="characterize" if kind == "pinned" else "ordinary") if kind in ("red", "pinned") else report_form("GREEN")
        body = form + "```delta\n" + "".join(canonical(item).decode() for item in operations) + "```\n"
        if manual:
            body += "```delta\nRetain the separately approved prose edit.\n```\n"
        value = self.document(self.compose(kind, body=body))
        return self.save_message(value)

    def save_message(self, value: dict) -> dict:
        value.pop("payload_digest", None)
        value["payload_digest"] = digest(canonical(value)[:-1])
        write(self.fixture.task / f"checkpoints/messages/{value['event_id']}.json", canonical(value))
        return value

    def render(self, message: dict, emit: str = "json") -> subprocess.CompletedProcess[bytes]:
        return self.fixture.command("render", "--work", str(self.fixture.work), "--task",
                                    str(self.fixture.task), "--event", message["event_id"], "--emit", emit)

    def proposal(self, message: dict) -> dict:
        value = self.document(self.render(message))
        self.assertEqual(set(value), {"schema_version", "kind", "event_id", "payload_digest",
                                     "proposal_seq", "derived", "operations", "files", "requests",
                                     "manual_deltas", "patch_sha256", "apply_root", "proposal_id"})
        self.assertEqual(value["schema_version"], 1)
        self.assertEqual(value["kind"], "checkpoint_proposal")
        self.assertEqual(value["event_id"], message["event_id"])
        self.assertEqual(value["payload_digest"], message["payload_digest"])
        self.assertEqual(value["proposal_id"], digest(canonical({key: item for key, item in value.items()
                                                                if key != "proposal_id"})[:-1]))
        return value

    def reject_render(self, message: dict, reasons: list[tuple[int | None, str]]) -> None:
        before = snapshot(self.fixture.root)
        for emit in ("json", "patch"):
            with self.subTest(emit=emit):
                result = self.render(message, emit)
                self.assertEqual(snapshot(self.fixture.root), before)
                value = self.document(result, 1)
                self.assertEqual(set(value), {"schema_version", "kind", "command", "event_id", "reasons"})
                self.assertEqual((value["schema_version"], value["kind"], value["command"], value["event_id"]),
                                 (1, "controller_rejection", "render", message["event_id"]))
                self.assertEqual([(item["index"], item["code"]) for item in value["reasons"]], reasons)
                for item in value["reasons"]:
                    self.assertEqual(set(item), {"code", "detail", "index"})
                    self.assertRegex(item["detail"], r"^[^\r\n]+$")
                    self.assertNotIn("Private fixture", item["detail"])
                self.assertNotIn(b"Traceback", result.stderr)

    def patch(self, message: dict) -> bytes:
        result = self.render(message, "patch")
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertEqual(result.stderr, b"")
        return result.stdout

    def apply(self, proposal: dict, patch: bytes) -> None:
        for arguments in (("apply", "--check"), ("apply",)):
            result = subprocess.run([GIT, *arguments], input=patch, cwd=proposal["apply_root"],
                                    env=self.fixture.env, capture_output=True, check=False, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr.decode())

    def test_render_exact_proposal_tracks_ordered_targets_requests_and_manual_deltas(self) -> None:
        self.configure()
        operations = [{"op": "block-field", "block": "T-02", "field": "rollup", "from": "done", "to": "blocked"},
                      {"op": "plan-status", "row": LEAF, "from": "in-progress", "to": "done"},
                      {"op": "request", "action": "compress-state"}]
        message = self.message(operations, manual=True)
        before = snapshot(self.fixture.root)
        proposal = self.proposal(message)
        patch = self.patch(message)
        self.assertEqual(snapshot(self.fixture.root), before)
        self.assertEqual(proposal["proposal_seq"], 1)
        self.assertFalse(proposal["derived"])
        self.assertEqual(proposal["requests"], ["compress-state"])
        self.assertEqual(proposal["manual_deltas"], message["manual_deltas"])
        self.assertEqual(proposal["patch_sha256"], digest(patch))
        self.assertEqual(proposal["apply_root"], str(self.fixture.work))
        self.assertEqual([item["target"] for item in proposal["files"]], ["task:state.md", "task:plan.md"])
        self.assertEqual(proposal["operations"][:2], [
            {"index": index, "op": operation["op"], "classification": "apply", "reason": None}
            for index, operation in enumerate(operations[:2])])
        self.assertEqual(proposal["operations"][2], {"index": 2, "op": "request",
                                                    "classification": "already-applied", "reason": None})
        for item in proposal["files"]:
            self.assertEqual(set(item), {"target", "before_sha256", "after_sha256"})
            self.assertEqual(item["before_sha256"], digest((self.fixture.task / item["target"][5:]).read_bytes()))
        self.assertLess(patch.index(b"/state.md"), patch.index(b"/plan.md"))
        self.assertEqual(self.render(message).stdout, canonical(proposal))

    def test_render_exact_unified_diff_preserves_reordered_plan_columns_and_padding(self) -> None:
        self.configure()
        original = ("## Subtasks\n\n| Status      | Name | ID | Depends On |\n|-------------|------|----|------------|\n"
                    "| in-progress | Example | T-01 | — |\n\n## End\nKeep bytes.\n")
        write(self.fixture.plan, original)
        message = self.message([{"op": "plan-status", "row": LEAF, "from": "in-progress", "to": "done"}])
        proposal = self.proposal(message)
        path = self.fixture.plan.relative_to(self.fixture.work).as_posix()
        expected = (f"--- a/{path}\n+++ b/{path}\n@@ -2,7 +2,7 @@\n \n"
                    " | Status      | Name | ID | Depends On |\n |-------------|------|----|------------|\n"
                    "-| in-progress | Example | T-01 | — |\n+| done        | Example | T-01 | — |\n"
                    " \n ## End\n Keep bytes.\n").encode()
        self.assertEqual(self.patch(message), expected)
        self.apply(proposal, expected)
        self.assertEqual(self.fixture.plan.read_bytes(), original.replace("| in-progress |", "| done        |").encode())

    def test_render_patch_applies_to_tracked_ignored_and_nested_work_directories(self) -> None:
        for ignored in (False, True):
            for nested in (False, True):
                with self.subTest(ignored=ignored, nested=nested):
                    self.fixture = ProjectFixture(self.root / f"apply-{ignored}-{nested}", ignored=ignored)
                    repository = self.fixture.work
                    if nested:
                        self.fixture.work = repository / "package"
                        self.fixture.work.mkdir()
                    self.configure()
                    if nested and not ignored:
                        self.fixture.git("add", "--", str(self.fixture.state), str(self.fixture.plan))
                        self.fixture.git("commit", "-qm", "test(checkpoints): prepare tracked parent task")
                    operations = [{"op": "plan-status", "row": LEAF, "from": "in-progress", "to": "done"},
                                  {"op": "block-field", "block": "T-02", "field": "blocker", "from": "none", "to": "Review pending."}]
                    message = self.message(operations)
                    old_state, old_plan = self.fixture.state.read_bytes(), self.fixture.plan.read_bytes()
                    expected_state = old_state.replace(b"  children: T-01\n  blocker: none\n", b"  children: T-01\n  blocker: Review pending.\n")
                    expected_plan = old_plan.replace(b"| T-01 | Example | leaf | \xe2\x80\x94 | in-progress |", b"| T-01 | Example | leaf | \xe2\x80\x94 | done        |")
                    before = snapshot(self.fixture.root)
                    proposal = self.proposal(message)
                    patch = self.patch(message)
                    self.assertEqual(snapshot(self.fixture.root), before)
                    self.assertEqual(proposal["apply_root"], str(repository))
                    self.assertEqual(proposal["files"], [
                        {"target": "task:plan.md", "before_sha256": digest(old_plan), "after_sha256": digest(expected_plan)},
                        {"target": "task:state.md", "before_sha256": digest(old_state), "after_sha256": digest(expected_state)}])
                    self.apply(proposal, patch)
                    self.assertEqual(self.fixture.state.read_bytes(), expected_state)
                    self.assertEqual(self.fixture.plan.read_bytes(), expected_plan)
                    after = snapshot(self.fixture.root)
                    for target in (self.fixture.state, self.fixture.plan):
                        before.pop(target.relative_to(self.fixture.root).as_posix())
                        after.pop(target.relative_to(self.fixture.root).as_posix())
                    self.assertEqual(after, before)
                    again = self.proposal(message)
                    self.assertTrue(again["derived"])
                    self.assertEqual([item["classification"] for item in again["operations"]], ["already-applied"] * 2)
                    self.assertEqual(again["files"], [])
                    self.assertIsNone(again["patch_sha256"])
                    self.assertEqual(self.patch(message), b"")

    def test_render_unrelated_commit_note_derives_without_rewriting_message(self) -> None:
        self.configure()
        message = self.message([{"op": "plan-status", "row": LEAF, "from": "in-progress", "to": "done"}])
        first = self.proposal(message)
        path = self.fixture.task / f"checkpoints/messages/{message['event_id']}.json"
        message_bytes = path.read_bytes()
        write(self.fixture.state, self.fixture.state.read_bytes().replace(b"  commits: \n", b"  commits: " + b"a" * 40 + b"\n"))
        second = self.proposal(message)
        self.assertTrue(second["derived"])
        self.assertNotEqual(second["proposal_id"], first["proposal_id"])
        self.assertEqual(second["payload_digest"], first["payload_digest"])
        self.assertEqual(path.read_bytes(), message_bytes)
        self.assertEqual([item["target"] for item in second["files"]], ["task:plan.md"])

    def test_render_saved_proposals_advance_sequence_and_unsaved_renders_are_stable(self) -> None:
        self.configure()
        message = self.message([{"op": "request", "action": "compress-state"}])
        first = self.proposal(message)
        self.assertEqual(self.proposal(message), first)
        write(self.fixture.task / f"checkpoints/proposals/{message['event_id']}.1.json", canonical(first))
        write(self.fixture.task / f"checkpoints/proposals/{message['event_id']}.2.json.tmp", b"interrupted")
        second = self.proposal(message)
        self.assertEqual(second["proposal_seq"], 2)
        self.assertNotEqual(second["proposal_id"], first["proposal_id"])
        self.assertEqual(second["requests"], ["compress-state"])
        self.assertEqual(second["files"], [])
        self.assertIsNone(second["patch_sha256"])
        self.assertEqual(self.patch(message), b"")

    def test_render_review_sequential_integration_completion_unlocks_parent_review(self) -> None:
        self.configure("review")
        operations = [{"op": "block-field", "block": "T-02", "field": "integration-validation", "from": "in-progress", "to": "complete"},
                      {"op": "plan-status", "row": "T-02", "from": "done", "to": "reviewed"}]
        message = self.message(operations, "review")
        proposal = self.proposal(message)
        self.assertEqual([item["classification"] for item in proposal["operations"]], ["apply", "apply"])
        self.apply(proposal, self.patch(message))
        self.assertIn(b"integration-validation: complete | rollup: done", self.fixture.state.read_bytes())
        self.assertIn(b"| T-02 | Example | composite | \xe2\x80\x94 | reviewed |", self.fixture.plan.read_bytes())

    def test_render_review_parent_review_requires_preceding_completion(self) -> None:
        self.configure("review")
        message = self.message([{"op": "plan-status", "row": "T-02", "from": "done", "to": "reviewed"},
                                {"op": "block-field", "block": "T-02", "field": "integration-validation", "from": "in-progress", "to": "complete"}], "review")
        self.reject_render(message, [(0, "transition-not-allowed")])

    def test_render_review_repair_reverts_integration_and_parent_status(self) -> None:
        self.configure("review", parent_status="reviewed", integration="complete")
        message = self.message([{"op": "block-field", "block": "T-02", "field": "integration-validation", "from": "complete", "to": "not-started"},
                                {"op": "plan-status", "row": "T-02", "from": "reviewed", "to": "in-progress"}], "review")
        proposal = self.proposal(message)
        self.assertEqual([item["classification"] for item in proposal["operations"]], ["apply", "apply"])
        self.apply(proposal, self.patch(message))
        self.assertIn(b"integration-validation: not-started", self.fixture.state.read_bytes())
        self.assertIn(b"| T-02 | Example | composite | \xe2\x80\x94 | in-progress |", self.fixture.plan.read_bytes())

    def test_render_unchanged_allowed_operations_bypass_transition_restrictions(self) -> None:
        for kind in ("green", "review"):
            with self.subTest(kind=kind):
                self.configure(kind, parent_status="reviewed")
                operations = [{"op": "plan-status", "row": "T-02", "from": "reviewed", "to": "reviewed"},
                              {"op": "block-field", "block": "T-02", "field": "blocker", "from": "none", "to": "none"}]
                message = self.message(operations, kind)
                proposal = self.proposal(message)
                self.assertEqual([item["classification"] for item in proposal["operations"]], ["already-applied"] * 2)
                self.assertEqual(proposal["files"], [])
                self.assertEqual(self.patch(message), b"")

    def test_render_changed_cell_and_incorrect_unchanged_value_conflict(self) -> None:
        self.configure()
        message = self.message([{"op": "plan-status", "row": LEAF, "from": "in-progress", "to": "done"},
                                {"op": "block-field", "block": "T-02", "field": "blocker", "from": "pending", "to": "pending"}])
        write(self.fixture.plan, self.fixture.plan.read_bytes().replace(b"| in-progress |", b"| blocked |"))
        self.reject_render(message, [(0, "conflict"), (1, "conflict")])

    def test_render_protected_targets_fields_and_disallowed_operations_sort_reasons(self) -> None:
        self.configure()
        message = self.message([{"op": "request", "action": "compress-state"}])
        operations = [{"op": "block-field", "block": LEAF, "field": "blocker", "from": "none", "to": "Private fixture secret."},
                      {"op": "plan-status", "row": "T-03", "from": "done", "to": "done"},
                      {"op": "block-field", "block": "T-02", "field": "branch", "from": "main", "to": "foreign"},
                      {"op": "block-field", "block": "T-02", "field": "children", "from": LEAF, "to": "T-03"},
                      {"op": "section-append", "section": f"## Improvement Proposals ({LEAF})", "lines": ["Allowed only on review."]},
                      {"op": "plan-status", "row": LEAF, "from": "done", "to": "reviewed"}]
        message["proposed_delta"] = [dict(item, block_index=0, line=index + 1) for index, item in enumerate(operations)]
        self.save_message(message)
        self.reject_render(message, [(0, "protected-field"), (1, "protected-field"), (2, "protected-field"),
                                     (3, "protected-field"), (4, "op-not-allowed"), (5, "transition-not-allowed")])

    def test_render_checkpoint_policy_rejects_red_pinned_and_wrong_verdict_transitions(self) -> None:
        for kind, verdict in (("red", "DONE"), ("pinned", "DONE"), ("review", "DONE"), ("review", "NEEDS WORK")):
            with self.subTest(kind=kind, verdict=verdict):
                self.fixture = ProjectFixture(self.root / f"policy-{kind}-{verdict}")
                self.configure(kind, verdict=verdict)
                operations = ([{"op": "request", "action": "compress-state"}] if kind != "review" else
                              [{"op": "plan-status", "row": LEAF, "from": "done", "to": "blocked" if verdict == "DONE" else "reviewed"}])
                message = self.message(operations, kind, verdict=verdict)
                self.reject_render(message, [(0, "op-not-allowed" if kind != "review" else "transition-not-allowed")])

    def test_render_review_leaf_status_follows_done_and_needs_work_verdicts(self) -> None:
        for verdict, target in (("DONE", "reviewed"), ("NEEDS WORK", "blocked")):
            with self.subTest(verdict=verdict):
                self.fixture = ProjectFixture(self.root / f"verdict-{target}")
                self.configure("review", verdict=verdict)
                message = self.message([{"op": "plan-status", "row": LEAF, "from": "done", "to": target}], "review", verdict=verdict)
                proposal = self.proposal(message)
                self.apply(proposal, self.patch(message))
                self.assertIn(("| T-01 | Example | leaf | — | " + target + " |").encode(), self.fixture.plan.read_bytes())

    def test_render_notes_append_preserves_opaque_groups_and_replays_idempotently(self) -> None:
        self.configure()
        text = "New note with café\u2028inline\u0085characters."
        original = self.fixture.state.read_bytes()
        message = self.message([{"op": "block-notes-append", "block": "T-02", "text": text},
                                {"op": "block-notes-append", "block": "T-02", "text": text}])
        proposal = self.proposal(message)
        self.assertEqual([item["classification"] for item in proposal["operations"]], ["apply", "already-applied"])
        self.apply(proposal, self.patch(message))
        expected = original.replace(b"     Last continuation.\n", b"     Last continuation.\n  notes: " + text.encode() + b"\n")
        self.assertEqual(self.fixture.state.read_bytes(), expected)
        self.assertEqual([item["classification"] for item in self.proposal(message)["operations"]], ["already-applied"] * 2)

    def test_render_section_append_preserves_existing_content_and_creates_missing_section(self) -> None:
        self.configure("review")
        original = self.fixture.state.read_bytes() + ("\n## Improvement Proposals (T-01)\n\nKeep old text.\n"
                    "```text\n## Foreign heading inside fence\n```\n\n## Following\nUnchanged ending.\n").encode()
        write(self.fixture.state, original)
        operations = [{"op": "section-append", "section": "## Improvement Proposals (T-01)", "lines": ["A new item.", "  Its evidence."]},
                      {"op": "section-append", "section": "## Integration Issues (T-02)", "lines": ["Parent evidence."]}]
        message = self.message(operations, "review")
        proposal = self.proposal(message)
        self.apply(proposal, self.patch(message))
        expected = original.replace(b"\n## Following\n", b"A new item.\n  Its evidence.\n\n## Following\n")
        expected += b"\n## Integration Issues (T-02)\nParent evidence.\n"
        self.assertEqual(self.fixture.state.read_bytes(), expected)
        self.assertEqual([item["classification"] for item in self.proposal(message)["operations"]], ["already-applied"] * 2)
        self.assertEqual(self.patch(message), b"")

    def test_render_section_append_cannot_inject_unrelated_top_level_sections(self) -> None:
        for index, lines in enumerate((["## Solution Design", "Private fixture text."],
                                       ["# Root", "Private fixture text."],
                                       ["```text", "Private fixture text."],
                                       ["~~~text", "Private fixture text."])):
            with self.subTest(lines=lines):
                self.fixture = ProjectFixture(self.root / f"section-injection-{index}")
                self.configure("review")
                message = self.message([{"op": "section-append", "section": "## Improvement Proposals (T-01)",
                                         "lines": lines}], "review")
                self.reject_render(message, [(0, "protected-field")])

    def test_render_missing_plan_row_is_target_missing(self) -> None:
        self.configure()
        message = self.message([{"op": "plan-status", "row": LEAF, "from": "in-progress", "to": "done"}])
        write(self.fixture.plan, self.fixture.plan.read_bytes().replace(b"| T-01 | Example | leaf | \xe2\x80\x94 | in-progress |\n", b""))
        self.reject_render(message, [(0, "target-missing")])

    def test_render_corrupt_message_digest_and_extra_record_fields_are_rejected(self) -> None:
        for mutation in ("digest", "extra"):
            with self.subTest(mutation=mutation):
                self.fixture = ProjectFixture(self.root / f"message-{mutation}")
                self.configure()
                message = self.message([{"op": "request", "action": "compress-state"}])
                if mutation == "digest":
                    message["payload_digest"] = "sha256:" + "0" * 64
                else:
                    message["unexpected"] = "Private fixture content."
                    self.save_message(message)
                write(self.fixture.task / f"checkpoints/messages/{message['event_id']}.json", canonical(message))
                self.reject_render(message, [(None, "journal-record-invalid")])

    def test_render_wrong_branch_and_superseded_attempt_are_rejected(self) -> None:
        for mutation, code in (("branch", "worktree-changed"), ("attempt", "attempt-superseded")):
            with self.subTest(mutation=mutation):
                self.fixture = ProjectFixture(self.root / f"identity-{mutation}")
                self.configure()
                message = self.message([{"op": "request", "action": "compress-state"}])
                if mutation == "branch":
                    self.fixture.git("checkout", "-qb", "other")
                else:
                    attempt = self.document(self.attempt_command())
                    write(self.fixture.task / f"checkpoints/attempts/{attempt['attempt_id']}.json", canonical(attempt))
                self.reject_render(message, [(None, code)])

    def test_render_invalid_encoding_and_malformed_composite_refuse_without_effect(self) -> None:
        for mutation, code in (("utf8", "invalid-utf8"), ("crlf", "unsupported-line-endings"), ("block", "block-invalid")):
            with self.subTest(mutation=mutation):
                self.fixture = ProjectFixture(self.root / f"content-{mutation}")
                self.configure()
                message = self.message([{"op": "block-field", "block": "T-02", "field": "rollup", "from": "done", "to": "blocked"}])
                data = self.fixture.state.read_bytes()
                data = data + b"\xff" if mutation == "utf8" else data.replace(b"\n", b"\r\n") if mutation == "crlf" else data.replace(b"  children: T-01\n", b"  children: T-01\n  children: T-03\n")
                write(self.fixture.state, data)
                self.reject_render(message, [(None, code)])

    def test_render_target_symlink_escape_rejects_before_reading_external_content(self) -> None:
        self.configure()
        message = self.message([{"op": "plan-status", "row": LEAF, "from": "in-progress", "to": "done"}])
        external = write(self.root / "private-plan.md", "Private fixture external content.\n")
        self.fixture.plan.unlink()
        self.fixture.plan.symlink_to(external)
        before = snapshot(self.root)
        result = self.render(message)
        self.assertEqual(snapshot(self.root), before)
        self.error(result, 2, "target-outside-repository")


    def test_render_section_append_allows_nested_headings_and_balanced_fenced_examples(self) -> None:
        self.configure("review")
        original = self.fixture.state.read_bytes()
        lines = ["### Detail", "```text", "## Quoted heading", "# Quoted root", "```", "Evidence retained."]
        message = self.message([{"op": "section-append", "section": "## Improvement Proposals (T-01)",
                                 "lines": lines}], "review")
        proposal = self.proposal(message)
        self.apply(proposal, self.patch(message))
        self.assertEqual(self.fixture.state.read_bytes(), original + b"\n## Improvement Proposals (T-01)\n" +
                         ("\n".join(lines) + "\n").encode())
        self.assertEqual(self.patch(message), b"")

    def test_render_patch_preserves_missing_final_newline(self) -> None:
        self.configure()
        original = ("## Subtasks\n\n| ID | Status | Depends On |\n|----|--------|------------|\n"
                    "| T-01 | in-progress | — |")
        write(self.fixture.plan, original)
        message = self.message([{"op": "plan-status", "row": LEAF, "from": "in-progress", "to": "done"}])
        proposal = self.proposal(message)
        patch = self.patch(message)
        self.assertIn(b"\\ No newline at end of file\n", patch)
        self.apply(proposal, patch)
        self.assertEqual(self.fixture.plan.read_bytes(), original.replace("| in-progress |", "| done        |").encode())
        self.assertEqual(self.patch(message), b"")

    def test_render_green_cannot_change_integration_validation_even_when_unchanged(self) -> None:
        self.configure()
        message = self.message([{"op": "block-field", "block": "T-02", "field": "integration-validation",
                                 "from": "in-progress", "to": "in-progress"}])
        self.reject_render(message, [(0, "op-not-allowed")])

    def test_render_missing_target_file_and_oversized_message_have_exact_invocation_errors(self) -> None:
        for mutation, code in (("target", "file-missing"), ("message", "input-too-large")):
            with self.subTest(mutation=mutation):
                self.fixture = ProjectFixture(self.root / f"read-error-{mutation}")
                self.configure()
                message = self.message([{"op": "plan-status", "row": LEAF, "from": "in-progress", "to": "done"}])
                if mutation == "target":
                    self.fixture.plan.unlink()
                else:
                    write(self.fixture.task / f"checkpoints/messages/{message['event_id']}.json", b" " * (LIMIT + 1))
                before = snapshot(self.fixture.root)
                result = self.render(message)
                self.assertEqual(snapshot(self.fixture.root), before)
                self.error(result, 2, code)


    def test_compose_nested_work_ignores_parent_task_and_outside_product_changes(self) -> None:
        repository = self.fixture.work
        nested = repository / "package"
        write(nested / "src/example.py", "VALUE = 1\n")
        write(nested / "tests/test_example.py", "assert 1 + 1 == 2\n")
        self.fixture.git("add", "--", "package")
        self.fixture.git("commit", "-qm", "test(checkpoints): establish nested package")
        self.fixture.work = nested
        self.configure()
        product = write(nested / "src/example.py", "VALUE = 2\n")
        write(repository / "src/example.py", "OUTSIDE = 2\n")
        attempt = self.document(self.attempt_command())
        write(self.fixture.task / f"checkpoints/attempts/{attempt['attempt_id']}.json", canonical(attempt))
        write(self.fixture.task / f"checkpoints/reports/{attempt['attempt_id']}.green.md", report_form("GREEN"))
        before = snapshot(self.fixture.root)
        result = self.compose("green")
        self.assertEqual(snapshot(self.fixture.root), before)
        message = self.document(result)
        self.assertEqual(message["stage_paths"], ["src/example.py"])
        self.assertEqual(message["changed_paths"], [{"path": "work:src/example.py", "sha256": digest(product.read_bytes())}])
        self.assertEqual(message["source_digests"], {"task:state.md": digest(self.fixture.state.read_bytes()),
                                                      "task:plan.md": digest(self.fixture.plan.read_bytes())})


class ControllerRenderingRepairTests(unittest.TestCase):
    setUp = ControllerRenderingTests.setUp
    document = ControllerRenderingTests.document
    state = ControllerRenderingTests.state
    configure = ControllerRenderingTests.configure
    attempt_command = ControllerRenderingTests.attempt_command
    compose = ControllerRenderingTests.compose
    message = ControllerRenderingTests.message
    save_message = ControllerRenderingTests.save_message
    render = ControllerRenderingTests.render
    proposal = ControllerRenderingTests.proposal
    reject_render = ControllerRenderingTests.reject_render
    patch = ControllerRenderingTests.patch
    apply = ControllerRenderingTests.apply

    def test_blocker_whitespace_is_exact_and_replays_without_conflict(self) -> None:
        for index, value in enumerate(("  Paused  ", " ", "\tPaused\t")):
            with self.subTest(value=repr(value)):
                self.fixture = ProjectFixture(self.root / f"blocker-whitespace-{index}")
                self.configure("review")
                original = self.fixture.state.read_bytes()
                message = self.message([{"op": "block-field", "block": "T-02", "field": "blocker",
                                         "from": "none", "to": value}], "review")
                before = snapshot(self.fixture.root)
                proposal = self.proposal(message)
                patch = self.patch(message)
                self.assertEqual(snapshot(self.fixture.root), before)
                self.assertEqual(proposal["operations"], [{"index": 0, "op": "block-field", "classification": "apply", "reason": None}])
                self.apply(proposal, patch)
                expected = original.replace(b"  children: T-01\n  blocker: none\n",
                                            b"  children: T-01\n  blocker: " + value.encode() + b"\n")
                self.assertEqual(self.fixture.state.read_bytes(), expected)
                applied = snapshot(self.fixture.root)
                replay = self.proposal(message)
                self.assertEqual(replay["operations"], [{"index": 0, "op": "block-field", "classification": "already-applied", "reason": None}])
                self.assertEqual(replay["files"], [])
                self.assertIsNone(replay["patch_sha256"])
                self.assertEqual(self.patch(message), b"")
                self.assertEqual(snapshot(self.fixture.root), applied)

    def test_blank_before_opaque_block_fence_does_not_extend_blocker_field(self) -> None:
        for marker in ("```", "~~~"):
            with self.subTest(marker=marker):
                self.fixture = ProjectFixture(self.root / ("fence-backtick" if marker == "```" else "fence-tilde"))
                self.configure("review")
                original = self.fixture.state.read_bytes().replace(
                    b"  children: T-01\n  blocker: none\n",
                    ("  children: T-01\n  blocker: none\n\n  " + marker + "text\n"
                     "  blocker: Opaque content.\n  " + marker + "\n").encode())
                write(self.fixture.state, original)
                self.assertTrue(self.document(self.fixture.inspect())["sufficient"])
                message = self.message([{"op": "block-field", "block": "T-02", "field": "blocker",
                                         "from": "none", "to": "Waiting for review."}], "review")
                before = snapshot(self.fixture.root)
                proposal = self.proposal(message)
                patch = self.patch(message)
                self.assertEqual(snapshot(self.fixture.root), before)
                self.apply(proposal, patch)
                self.assertEqual(self.fixture.state.read_bytes(), original.replace(
                    b"  children: T-01\n  blocker: none\n", b"  children: T-01\n  blocker: Waiting for review.\n"))
                self.assertEqual(self.patch(message), b"")

    def test_plan_row_optional_final_delimiter_matches_inspection_and_preserves_layout(self) -> None:
        self.configure("review")
        original = self.fixture.plan.read_bytes().replace(
            b"| T-01 | Example | leaf | \xe2\x80\x94 | done |\n",
            b"| T-01 | Example | leaf | \xe2\x80\x94 | done\n")
        write(self.fixture.plan, original)
        self.assertTrue(self.document(self.fixture.inspect())["sufficient"])
        message = self.message([{"op": "plan-status", "row": LEAF, "from": "done", "to": "reviewed"}], "review")
        before = snapshot(self.fixture.root)
        proposal = self.proposal(message)
        patch = self.patch(message)
        self.assertEqual(snapshot(self.fixture.root), before)
        self.apply(proposal, patch)
        expected = original.replace(b"| T-01 | Example | leaf | \xe2\x80\x94 | done\n",
                                    b"| T-01 | Example | leaf | \xe2\x80\x94 | reviewed \n")
        self.assertEqual(self.fixture.plan.read_bytes(), expected)
        replay = self.proposal(message)
        self.assertEqual(replay["operations"], [{"index": 0, "op": "plan-status", "classification": "already-applied", "reason": None}])
        self.assertEqual(self.patch(message), b"")

    def test_saved_proposals_require_every_mandatory_field_even_with_valid_self_digest(self) -> None:
        missing_fields = ("derived", "operations", "files", "requests", "manual_deltas", "patch_sha256", "apply_root")
        for missing in missing_fields:
            with self.subTest(missing=missing):
                self.fixture = ProjectFixture(self.root / ("partial-proposal-" + missing))
                self.configure()
                message = self.message([{"op": "request", "action": "compress-state"}])
                proposal = self.proposal(message)
                proposal.pop(missing)
                proposal.pop("proposal_id")
                proposal["proposal_id"] = digest(canonical(proposal)[:-1])
                write(self.fixture.task / f"checkpoints/proposals/{message['event_id']}.1.json", canonical(proposal))
                self.reject_render(message, [(None, "journal-record-invalid")])

    def test_review_requires_explicit_valid_verdict_before_authorizing_any_operation(self) -> None:
        operations = [{"op": "plan-status", "row": LEAF, "from": "done", "to": "blocked"},
                      {"op": "block-field", "block": "T-02", "field": "blocker", "from": "none", "to": "Needs changes."},
                      {"op": "block-notes-append", "block": "T-02", "text": "Review evidence."},
                      {"op": "section-append", "section": "## Improvement Proposals (T-01)", "lines": ["Review evidence."]},
                      {"op": "request", "action": "compress-state"}]
        for index, operation in enumerate(operations):
            for verdict in (None, "UNKNOWN"):
                with self.subTest(operation=operation["op"], verdict=verdict):
                    self.fixture = ProjectFixture(self.root / f"review-verdict-{index}-{verdict}")
                    self.configure("review", verdict="NEEDS WORK")
                    message = self.message([operation], "review", verdict="NEEDS WORK")
                    message["verdict"] = verdict
                    self.save_message(message)
                    self.reject_render(message, [(None, "journal-record-invalid")])


RECEIPT_KEYS = {
    "schema_version", "kind", "event_id", "payload_digest", "seq", "proposal_ids", "files",
    "manual_deltas", "commit", "state_sha256", "plan_sha256", "output_handoff_digest",
}
SUMMARY_TOTALS = {
    "attempts", "reports", "messages", "proposals", "derived_proposals", "receipts",
    "operations_applied", "operations_already_applied", "manual_deltas", "conflict_reports",
}


class ControllerRecoveryTests(unittest.TestCase):
    """Drive public boundaries with actual commits and independently saved artifacts."""

    setUp = ControllerInspectionTests.setUp
    document = ControllerInspectionTests.document
    rejected = ControllerCompositionTests.rejected
    configure = ControllerRenderingTests.configure
    state = ControllerCompositionTests.state
    render = ControllerRenderingTests.render
    proposal = ControllerRenderingTests.proposal
    patch = ControllerRenderingTests.patch
    apply = ControllerRenderingTests.apply

    def command(self, name: str, *options: str) -> subprocess.CompletedProcess[bytes]:
        return self.fixture.command(name, "--work", str(self.fixture.work), "--task",
                                    str(self.fixture.task), *options)

    def leaf_id(self) -> str:
        return getattr(self, "selected_leaf", LEAF)

    def replace_leaf(self, transform: object) -> None:
        text = self.fixture.state.read_text()
        start = text.index(self.leaf_id() + " | Example |")
        match = re.search(r"\n(?:T-[0-9]+|\[composite\])", text[start:])
        end = start + match.start() + 1 if match else len(text)
        write(self.fixture.state, text[:start] + transform(text[start:end]) + text[end:])

    def statuses(self, tests: str | None, execution: str = "complete",
                 validation: str = "not-started") -> None:
        def change(block: str) -> str:
            block = re.sub(r"atomic-tests: [^|\n]+ \| ", "", block)
            if tests is not None:
                block = block.replace(" | atomic-execution:", " | atomic-tests: " + tests + " | atomic-execution:", 1)
            block = re.sub(r"atomic-execution: [^|\n]+", "atomic-execution: " + execution + " ", block, count=1)
            return re.sub(r"atomic-validation: [^\n]+", "atomic-validation: " + validation, block, count=1)
        self.replace_leaf(change)

    def append_commit(self, revision: str) -> None:
        if getattr(self, "titled", False):
            revision += " " + self.fixture.git("log", "-1", "--format=%s", revision).stdout.decode().strip()
        def change(block: str) -> str:
            return re.sub(r"^  commits:([^\n]*)$", lambda match: "  commits: " +
                          (match[1].strip() + ", " if match[1].strip() else "") + revision,
                          block, count=1, flags=re.M)
        self.replace_leaf(change)

    def dispatch(self, role: str = "implementer", *options: str) -> dict:
        value = self.document(self.command("attempt", "--leaf", self.leaf_id(), "--role", role, *options))
        path = self.fixture.task / f"checkpoints/attempts/{value['attempt_id']}.json"
        self.assertFalse(path.exists())
        write(path, canonical(value))
        return value

    def save_report(self, event: str, body: str) -> str:
        """Model immutable publication outcomes; the production writer is separate."""
        path = self.fixture.task / f"checkpoints/reports/{event}.md"
        payload = body.encode()
        if path.exists():
            if path.read_bytes() == payload:
                return "duplicate"
            write(path.with_name(event + ".conflict-" + digest(payload)[7:19] + ".md"), payload)
            return "conflict"
        write(path, payload)
        return "saved"

    def body(self, kind: str, operations: list[dict] = (), *, manual: bool = False,
             mode: str = "ordinary") -> str:
        if kind in ("red", "pinned"):
            text = report_form("RED", Task=self.leaf_id(), Mode=mode)
        elif kind == "green":
            text = report_form("GREEN", Task=self.leaf_id()) + "Execution finalized.\n"
        else:
            text = report_form("Check", Task=self.leaf_id()) + report_form("Completion", Task=self.leaf_id())
        if operations:
            text += "```delta\n" + "".join(canonical(item).decode() for item in operations) + "```\n"
        if manual:
            text += "```delta\nAppend the approved checkpoint note.\n```\n"
        return text

    def compose_saved(self, attempt: dict, kind: str, body: str | None = None) -> dict:
        event = attempt["attempt_id"] + "." + kind
        if body is not None:
            self.assertEqual(self.save_report(event, body), "saved")
        value = self.document(self.command("compose", "--attempt-id", attempt["attempt_id"], "--checkpoint", kind))
        self.assertEqual(set(value), MESSAGE_KEYS)
        write(self.fixture.task / f"checkpoints/messages/{event}.json", canonical(value))
        return value

    def commit_message(self, message: dict, *, extra: list[str] = (), append: bool = True) -> str:
        paths = message["stage_paths"] + list(extra)
        if paths:
            self.fixture.git("add", "--", *paths)
        self.fixture.env.update(GIT_AUTHOR_DATE="2001-01-01T00:00:00Z",
                                GIT_COMMITTER_DATE="2001-01-01T00:00:00Z")
        subject = "test: pin checkpoint example" if message["checkpoint"] in ("red", "pinned") else "feat: complete checkpoint example"
        if getattr(self, "titled", False):
            subject += getattr(self, "suffix", ", its commas, and its quotes")
        self.fixture.git("commit", "--allow-empty", "-qm", subject)
        revision = self.fixture.git("rev-parse", "HEAD").stdout.decode().strip()
        if append:
            self.append_commit(revision)
        return revision

    def save_proposal(self, message: dict, *, apply: bool = False, patch_file: bool = True) -> tuple[dict, bytes]:
        proposal, patch = self.proposal(message), self.patch(message)
        stem = self.fixture.task / f"checkpoints/proposals/{message['event_id']}.{proposal['proposal_seq']}"
        self.assertFalse(Path(str(stem) + ".json").exists())
        write(Path(str(stem) + ".json"), canonical(proposal))
        if patch and patch_file:
            write(Path(str(stem) + ".patch"), patch)
        if apply and patch:
            self.apply(proposal, patch)
        return proposal, patch

    def seeded_receipt(self, message: dict, commit: str | None, *, handoff: str | None = None) -> dict:
        """Build a documented receipt only after real commits and patch application."""
        proposals = sorted((json.loads(path.read_bytes()) for path in
                            (self.fixture.task / "checkpoints/proposals").glob(message["event_id"] + ".*.json")),
                           key=lambda item: item["proposal_seq"])
        self.assertTrue(proposals)
        commit_value = None
        if commit is not None:
            prefix = self.fixture.git("rev-parse", "--show-prefix").stdout.decode().strip()
            records = message["test_paths"] if message["checkpoint"] in ("red", "pinned") else message["changed_paths"]
            commit_value = {"sha": commit, "parent": message["expected_parent"],
                            "paths": [{"path": prefix + item["path"][5:], "sha256": item["sha256"]} for item in records],
                            "bookkeeping_paths": []}
        receipts = list((self.fixture.task / "checkpoints/receipts").glob("*.json"))
        value = {"schema_version": 1, "kind": "checkpoint_receipt", "event_id": message["event_id"],
                 "payload_digest": message["payload_digest"], "seq": len(receipts) + 1,
                 "proposal_ids": [item["proposal_id"] for item in proposals], "files": proposals[-1]["files"],
                 "manual_deltas": [dict(item, applied="asserted") for item in message["manual_deltas"]],
                 "commit": commit_value, "state_sha256": digest(self.fixture.state.read_bytes()),
                 "plan_sha256": digest(self.fixture.plan.read_bytes()), "output_handoff_digest": handoff}
        write(self.fixture.task / f"checkpoints/receipts/{message['event_id']}.json", canonical(value))
        return value

    def receipt(self, message: dict, commit: str | None = None, *, manual: bool = False,
                handoff: str | None = None) -> subprocess.CompletedProcess[bytes]:
        options = ["--event", message["event_id"]]
        if commit is not None:
            options += ["--commit", commit]
        if manual:
            options += ["--manual-applied"]
        if handoff is not None:
            options += ["--output-handoff-digest", handoff]
        return self.command("receipt", *options)

    def prepare_green(self, *, manual: bool = False, operations: list[dict] | None = None,
                      ignored: bool = False, nested: bool = False, label: str = "green") -> tuple[dict, str, dict, bytes]:
        self.fixture = ProjectFixture(self.root / label, ignored=ignored)
        if nested:
            self.fixture.work = self.fixture.work / "package"
            self.fixture.work.mkdir()
            write(self.fixture.work / "src/example.py", "VALUE = 1\n")
            write(self.fixture.work / "tests/test_example.py", "assert 1 + 1 == 2\n")
            self.fixture.git("add", "--", "src/example.py", "tests/test_example.py")
            self.fixture.git("commit", "-qm", "test: prepare nested example")
            self.fixture.base = self.fixture.git("rev-parse", "HEAD").stdout.decode().strip()
        self.configure()
        attempt = self.dispatch()
        write(self.fixture.work / "src/example.py", "VALUE = 2\n")
        if operations is None:
            operations = [{"op": "plan-status", "row": LEAF, "from": "in-progress", "to": "done"},
                          {"op": "block-field", "block": "T-02", "field": "blocker", "from": "none", "to": "Review pending."}]
        message = self.compose_saved(attempt, "green", self.body("green", operations, manual=manual))
        commit = self.commit_message(message)
        if manual:
            self.replace_leaf(lambda block: block.replace("  notes: Fixture evidence.\n", "  notes: Fixture evidence.\n  notes: Approved checkpoint note.\n"))
        proposal, patch = self.save_proposal(message)
        return message, commit, proposal, patch

    def reconciliation(self) -> dict:
        result = self.command("reconcile")
        value = self.document(result)
        self.assertEqual(set(value), {"schema_version", "kind", "journal", "events"})
        self.assertEqual((value["schema_version"], value["kind"]), (1, "checkpoint_reconciliation"))
        for event in value["events"]:
            self.assertEqual(set(event), {"attempt_id", "event_id", "expected", "state", "next_action", "details"})
            self.assertEqual(set(event["details"]), {"reasons", "commit"})
            self.assertEqual(event["details"]["reasons"], sorted(set(event["details"]["reasons"])))
        return value

    def event(self, value: dict, identifier: str | None, *, attempt: str | None = None) -> dict:
        matches = [item for item in value["events"] if item["event_id"] == identifier
                   and (attempt is None or item["attempt_id"] == attempt)]
        self.assertEqual(len(matches), 1, value)
        return matches[0]

    def assert_state(self, identifier: str | None, state: str, action: str, *, attempt: str | None = None) -> dict:
        event = self.event(self.reconciliation(), identifier, attempt=attempt)
        self.assertEqual((event["state"], event["next_action"]), (state, action))
        return event

    def test_receipt_exact_schema_commit_digests_and_optional_handoff(self) -> None:
        for handoff in (None, "b" * 64):
            with self.subTest(handoff=handoff):
                message, commit, proposal, patch = self.prepare_green(label="handoff-" + str(handoff))
                self.apply(proposal, patch)
                before = snapshot(self.fixture.root)
                result = self.receipt(message, commit, handoff=handoff)
                value = self.document(result)
                self.assertEqual(set(value), RECEIPT_KEYS)
                self.assertEqual(value, {"schema_version": 1, "kind": "checkpoint_receipt", "event_id": message["event_id"],
                    "payload_digest": message["payload_digest"], "seq": 1, "proposal_ids": [proposal["proposal_id"]],
                    "files": proposal["files"], "manual_deltas": [], "commit": {"sha": commit, "parent": message["expected_parent"],
                    "paths": [{"path": "src/example.py", "sha256": digest(b"VALUE = 2\n")}], "bookkeeping_paths": []},
                    "state_sha256": digest(self.fixture.state.read_bytes()), "plan_sha256": digest(self.fixture.plan.read_bytes()),
                    "output_handoff_digest": handoff})
                self.assertEqual(self.receipt(message, commit, handoff=handoff).stdout, result.stdout)
                self.assertEqual(snapshot(self.fixture.root), before)

    def test_receipt_classifies_unapplied_partial_and_diverged_bytes(self) -> None:
        for condition, code in (("before", "not-applied"), ("partial", "partial"), ("diverged", "diverged")):
            with self.subTest(condition=condition):
                message, commit, proposal, patch = self.prepare_green(label=condition)
                if condition != "before":
                    before_state = self.fixture.state.read_bytes()
                    self.apply(proposal, patch)
                    if condition == "partial":
                        write(self.fixture.state, before_state)
                    else:
                        write(self.fixture.plan, self.fixture.plan.read_bytes() + b"Unexpected target edit.\n")
                before = snapshot(self.fixture.root)
                self.rejected(self.receipt(message, commit), code)
                self.assertEqual(snapshot(self.fixture.root), before)

    def test_receipt_requires_proposal_commit_and_manual_confirmation(self) -> None:
        for condition, code in (("proposal", "proposal-missing"), ("commit", "commit-missing"),
                                ("manual", "manual-unconfirmed")):
            with self.subTest(condition=condition):
                message, commit, proposal, patch = self.prepare_green(manual=condition == "manual", label=condition)
                self.apply(proposal, patch)
                if condition == "proposal":
                    shutil.rmtree(self.fixture.task / "checkpoints/proposals")
                self.rejected(self.receipt(message, None if condition == "commit" else commit), code)

    def test_receipt_accepts_tracked_ignored_nested_and_deleted_product_paths(self) -> None:
        for ignored in (False, True):
            for nested in (False, True):
                with self.subTest(ignored=ignored, nested=nested):
                    message, commit, proposal, patch = self.prepare_green(ignored=ignored, nested=nested,
                                                                         label=f"paths-{ignored}-{nested}")
                    self.apply(proposal, patch)
                    value = self.document(self.receipt(message, commit))
                    self.assertEqual(value["commit"]["paths"], [{"path": ("package/" if nested else "") + "src/example.py",
                                                               "sha256": digest(b"VALUE = 2\n")}])
        with self.subTest(deletion=True):
            self.fixture = ProjectFixture(self.root / "deleted")
            self.configure()
            attempt = self.dispatch()
            (self.fixture.work / "src/example.py").unlink()
            message = self.compose_saved(attempt, "green", self.body("green"))
            commit = self.commit_message(message)
            self.save_proposal(message)
            value = self.document(self.receipt(message, commit))
            self.assertEqual(value["commit"]["paths"], [{"path": "src/example.py", "sha256": None}])

    def test_receipt_commit_predicate_rejects_extra_wrong_missing_and_nonhead_effects(self) -> None:
        for fault in ("extra", "wrong-bytes", "missing-path", "wrong-parent", "nonhead", "merge"):
            with self.subTest(fault=fault):
                message, commit, proposal, patch = self.prepare_green(label="predicate-" + fault)
                self.apply(proposal, patch)
                if fault == "nonhead":
                    self.fixture.git("commit", "--allow-empty", "-qm", "chore: advance fixture")
                else:
                    self.fixture.git("reset", "--soft", message["expected_parent"])
                    if fault == "extra":
                        write(self.fixture.work / "unrelated.txt", "Unrelated product bytes.\n")
                        self.fixture.git("add", "--", "unrelated.txt")
                    elif fault == "wrong-bytes":
                        write(self.fixture.work / "src/example.py", "VALUE = 999\n")
                        self.fixture.git("add", "--", "src/example.py")
                    elif fault == "missing-path":
                        self.fixture.git("reset", "-q", "HEAD", "--", "src/example.py")
                    elif fault == "wrong-parent":
                        self.fixture.git("reset", "-q", "HEAD", "--", "src/example.py")
                        self.fixture.git("commit", "--allow-empty", "-qm", "chore: insert foreign parent")
                        self.fixture.git("add", "--", "src/example.py")
                    if fault == "merge":
                        tree = self.fixture.git("write-tree").stdout.decode().strip()
                        commit = self.fixture.git("commit-tree", tree, "-p", message["expected_parent"], "-p", commit,
                                                  "-m", "feat: merge example").stdout.decode().strip()
                        self.fixture.git("update-ref", "refs/heads/main", commit)
                    else:
                        self.fixture.git("commit", "--allow-empty", "-qm", "feat: incomplete checkpoint")
                        commit = self.fixture.git("rev-parse", "HEAD").stdout.decode().strip()
                self.rejected(self.receipt(message, commit), "commit-mismatch")

    def test_receipt_allows_bookkeeping_and_regular_file_mode_change(self) -> None:
        for mode in (False, True):
            with self.subTest(mode=mode):
                self.fixture = ProjectFixture(self.root / ("bookkeeping-" + str(mode)))
                self.configure()
                attempt = self.dispatch()
                write(self.fixture.work / "src/example.py", "VALUE = 2\n")
                if mode:
                    (self.fixture.work / "src/example.py").chmod(0o755)
                message = self.compose_saved(attempt, "green", self.body("green"))
                bookkeeping = str(self.fixture.state.relative_to(self.fixture.work))
                write(self.fixture.work / ".ai/memory/example.md", "Verified knowledge.\n")
                commit = self.commit_message(message, extra=[bookkeeping, ".ai/memory/example.md"])
                self.save_proposal(message)
                value = self.document(self.receipt(message, commit))
                self.assertEqual(value["commit"]["bookkeeping_paths"], sorted([bookkeeping, ".ai/memory/example.md"]))
                self.assertEqual(value["commit"]["paths"], [{"path": "src/example.py", "sha256": digest(b"VALUE = 2\n")}])

    def test_receipt_manual_test_commit_is_exact_green_parent(self) -> None:
        self.configure("red")
        attempt = self.dispatch()
        write(self.fixture.work / "tests/test_example.py", "assert 3 + 3 == 6\n")
        self.fixture.git("add", "--", "tests/test_example.py")
        self.fixture.git("commit", "-qm", "test(example)!: establish manual boundary")
        boundary = self.fixture.git("rev-parse", "HEAD").stdout.decode().strip()
        self.append_commit(boundary)
        self.statuses("green")
        write(self.fixture.work / "src/example.py", "VALUE = 3\n")
        message = self.compose_saved(attempt, "green", self.body("green"))
        self.assertEqual(message["expected_parent"], boundary)
        commit = self.commit_message(message)
        self.save_proposal(message)
        self.assertEqual(self.document(self.receipt(message, commit))["commit"]["parent"], boundary)

    def test_receipt_retains_all_proposals_and_uses_latest_saved_file_digests(self) -> None:
        message, commit, first, patch = self.prepare_green()
        before = self.fixture.state.read_bytes()
        self.apply(first, patch)
        write(self.fixture.state, before)
        second, rest = self.save_proposal(message)
        self.apply(second, rest)
        value = self.document(self.receipt(message, commit))
        self.assertEqual(value["proposal_ids"], [first["proposal_id"], second["proposal_id"]])
        self.assertEqual(value["files"], second["files"])
        self.assertEqual(len(value["files"]), 1)

    def test_reconcile_without_journal_has_exact_absent_document(self) -> None:
        before = snapshot(self.fixture.root)
        self.assertEqual(self.reconciliation(), {"schema_version": 1, "kind": "checkpoint_reconciliation", "journal": "absent", "events": []})
        self.assertEqual(snapshot(self.fixture.root), before)

    def seed_red_boundary(self) -> tuple[dict, str]:
        self.configure("red")
        attempt = self.dispatch()
        write(self.fixture.work / "tests/test_example.py", "assert 5 + 5 == 10\n")
        message = self.compose_saved(attempt, "red", self.body("red"))
        commit = self.commit_message(message)
        self.save_proposal(message)
        self.seeded_receipt(message, commit)
        return message, commit

    def test_reconcile_red_commit_boundary_has_empty_proposal_before_receipt(self) -> None:
        self.configure("red")
        attempt = self.dispatch()
        write(self.fixture.work / "tests/test_example.py", "assert 7 + 7 == 14\n")
        message = self.compose_saved(attempt, "red", self.body("red"))
        commit = self.commit_message(message)
        self.assert_state(message["event_id"], "committed", "render-and-apply")
        proposal, patch = self.save_proposal(message)
        self.assertEqual((proposal["files"], patch), ([], b""))
        receipt = self.document(self.receipt(message, commit))
        self.assertEqual(receipt["files"], [])

    def interruption_fixture(self, stage: int) -> tuple[dict, dict, str | None, dict | None, bytes]:
        self.seed_red_boundary()
        attempt = self.dispatch()
        self.assertEqual(attempt["attempt"], 2)
        self.statuses("green")
        write(self.fixture.work / "src/example.py", "VALUE = 8\n")
        operations = [{"op": "plan-status", "row": LEAF, "from": "in-progress", "to": "done"},
                      {"op": "block-field", "block": "T-02", "field": "blocker", "from": "none", "to": "Review pending."}]
        event = attempt["attempt_id"] + ".green"
        body = self.body("green", operations, manual=True)
        message, commit, proposal, patch = {"event_id": event}, None, None, b""
        if stage >= 1:
            self.save_report(event, body)
        if stage >= 2:
            message = self.compose_saved(attempt, "green")
        if stage >= 3:
            commit = self.commit_message(message, append=False)
        if stage >= 4:
            self.append_commit(commit)
        if stage >= 5:
            self.replace_leaf(lambda block: block.replace("  notes: Fixture evidence.\n", "  notes: Fixture evidence.\n  notes: Approved checkpoint note.\n"))
            proposal, patch = self.save_proposal(message)
        if stage >= 6:
            before_state = self.fixture.state.read_bytes()
            self.apply(proposal, patch)
            if stage == 6:
                write(self.fixture.state, before_state)
        if stage >= 8:
            self.seeded_receipt(message, commit)
        return attempt, message, commit, proposal, patch

    def complete_interruption(self, stage: int, attempt: dict, message: dict, commit: str | None,
                              proposal: dict | None, patch: bytes, *, real_receipt: bool) -> tuple[bytes, bytes, str]:
        if stage == 0:
            operations = [{"op": "plan-status", "row": LEAF, "from": "in-progress", "to": "done"},
                          {"op": "block-field", "block": "T-02", "field": "blocker", "from": "none", "to": "Review pending."}]
            self.save_report(message["event_id"], self.body("green", operations, manual=True))
        if stage < 2:
            message = self.compose_saved(attempt, "green")
        if stage < 3:
            commit = self.commit_message(message, append=False)
        if stage < 4:
            self.append_commit(commit)
        if stage < 5:
            self.replace_leaf(lambda block: block.replace("  notes: Fixture evidence.\n", "  notes: Fixture evidence.\n  notes: Approved checkpoint note.\n"))
        if stage < 7:
            proposal, patch = self.save_proposal(message, apply=True)
        if stage < 8:
            if real_receipt:
                value = self.document(self.receipt(message, commit, manual=True))
                write(self.fixture.task / f"checkpoints/receipts/{message['event_id']}.json", canonical(value))
            else:
                self.seeded_receipt(message, commit)
        return self.fixture.state.read_bytes(), self.fixture.plan.read_bytes(), commit

    def test_reconcile_nine_interruptions_resume_to_exact_uninterrupted_bytes(self) -> None:
        expected = [("dispatched", "await-or-recreate"), ("reported", "compose"), ("received", "commit"),
                    ("commit-found", "record-commit"), ("committed", "manual-then-render"),
                    ("proposed", "render-and-apply"), ("partially-applied", "render-and-apply"),
                    ("applied-unreceipted", "receipt"), ("receipted", "none")]
        for stage, (state, action) in enumerate(expected):
            with self.subTest(stage=stage, state=state):
                self.fixture = ProjectFixture(self.root / ("interruption-" + str(stage)))
                values = self.interruption_fixture(stage)
                attempt, message, commit, proposal, patch = values
                backup = self.root / ("saved-" + str(stage))
                shutil.copytree(self.fixture.root, backup)
                final = self.complete_interruption(stage, *values, real_receipt=False)
                shutil.rmtree(self.fixture.root)
                shutil.copytree(backup, self.fixture.root)
                before = snapshot(self.fixture.root)
                event = self.assert_state(None if stage == 0 else message["event_id"], state, action,
                                          attempt=attempt["attempt_id"])
                self.assertEqual(event["expected"], "green")
                self.assertEqual(event["details"]["commit"], commit if stage == 3 else None)
                self.assertEqual(snapshot(self.fixture.root), before)
                self.assertEqual(self.complete_interruption(stage, *values, real_receipt=True), final)
                self.assert_state(message["event_id"], "receipted", "none")
                count = self.fixture.git("log", "--format=%s", attempt["dispatched"]["head_revision"] + "..HEAD").stdout
                self.assertEqual(count.splitlines(), [b"feat: complete checkpoint example"])

    def test_titled_entries_complete_red_green_review_and_recovery(self) -> None:
        self.titled = True
        for object_format, size in (("sha1", 40), ("sha256", 64)):
            with self.subTest(object_format=object_format):
                self.fixture = ProjectFixture(self.root / ("titled-" + object_format), object_format=object_format)
                messages = self.full_ledger(public_receipts=True)
                self.assertEqual([item["checkpoint"] for item in messages[:3]], ["red", "green", "review"])
                history = self.fixture.git("rev-list", "--reverse", "HEAD").stdout.decode().split()
                self.assertTrue(all(len(revision) == size for revision in history))
                self.assertEqual([item["expected_parent"] for item in messages if item["checkpoint"] != "review"], history[:-1])
                self.assertIn(f"  commits: {history[1]} test: pin checkpoint example, its commas, and its quotes, {history[2]} feat: ",
                              self.fixture.state.read_text())
                self.assertEqual(self.document(self.fixture.inspect())["leaf"]["commits"], history[1:3])
                self.assertEqual({item["state"] for item in self.reconciliation()["events"]}, {"receipted"})
                self.assertEqual(self.document(self.command("summary"))["totals"]["receipts"], 10)

    def test_titled_entries_resume_after_every_commit_interruption(self) -> None:
        self.titled = True
        for stage, state, action in ((2, "received", "commit"), (3, "commit-found", "record-commit"),
                                     (4, "committed", "manual-then-render"), (7, "applied-unreceipted", "receipt")):
            with self.subTest(stage=stage):
                self.fixture = ProjectFixture(self.root / ("titled-interruption-" + str(stage)))
                values = self.interruption_fixture(stage)
                attempt, message = values[:2]
                self.assert_state(message["event_id"], state, action, attempt=attempt["attempt_id"])
                self.complete_interruption(stage, *values, real_receipt=True)
                self.assert_state(message["event_id"], "receipted", "none")

    def test_manual_test_boundary_is_recognised_in_titled_entries(self) -> None:
        self.titled = True
        self.configure("red")
        attempt = self.dispatch()
        write(self.fixture.work / "tests/test_example.py", "assert 3 + 3 == 6\n")
        self.fixture.git("add", "--", "tests/test_example.py")
        self.fixture.git("commit", "-qm", "test(example)!: establish a, b")
        boundary = self.fixture.git("rev-parse", "HEAD").stdout.decode().strip()
        self.append_commit(boundary)
        self.statuses("green")
        write(self.fixture.work / "src/example.py", "VALUE = 3\n")
        message = self.compose_saved(attempt, "green", self.body("green"))
        self.assertEqual([item["path"] for item in message["test_paths"]], ["work:tests/test_example.py"])
        self.assertEqual(message["expected_parent"], boundary)
        commit = self.commit_message(message)
        self.save_proposal(message)
        self.assertEqual(self.document(self.receipt(message, commit))["commit"]["parent"], boundary)

    def legacy_message(self, message: dict, parent: str) -> tuple[dict, Path, bytes]:
        """Save the bytes that earlier releases published for a titled commits entry."""
        value = {key: item for key, item in message.items() if key != "payload_digest"}
        value["expected_parent"] = parent
        value["payload_digest"] = digest(canonical(value)[:-1])
        path = write(self.fixture.task / f"checkpoints/messages/{message['event_id']}.json", canonical(value))
        return value, path, path.read_bytes()

    def test_saved_messages_with_legacy_parent_text_resume_without_rewriting(self) -> None:
        self.titled = True
        for object_format in ("sha1", "sha256"):
            for suffix, last in (("", None), (", its commas, and its quotes", "and its quotes")):
                with self.subTest(object_format=object_format, last=last):
                    self.suffix = suffix
                    self.fixture = ProjectFixture(self.root / f"legacy-{object_format}-{bool(last)}", object_format=object_format)
                    attempt, message, *rest = self.interruption_fixture(2)
                    parent = message["expected_parent"]
                    message, path, original = self.legacy_message(message, last or parent + " test: pin checkpoint example")
                    self.assert_state(message["event_id"], "received", "commit")
                    repeated = self.command("compose", "--attempt-id", attempt["attempt_id"], "--checkpoint", "green")
                    self.assertEqual((repeated.returncode, repeated.stdout), (0, original))
                    self.complete_interruption(2, attempt, message, *rest, real_receipt=True)
                    receipt = json.loads((self.fixture.task / f"checkpoints/receipts/{message['event_id']}.json").read_bytes())
                    self.assertEqual(receipt["commit"]["parent"], parent)
                    self.assert_state(message["event_id"], "receipted", "none")
                    self.assertEqual(path.read_bytes(), original)

    def test_legacy_parent_text_cannot_replace_parent_evidence(self) -> None:
        self.titled = True
        attempt, message, *_ = self.interruption_fixture(2)
        parent = message["expected_parent"]
        for text in ("its quotes", "and its quotes ", "its commas", "none", parent[:7] + " test: pin", parent.upper(),
                     parent + "\ttest: pin", parent + " ", parent + " test: pin\nfeat: more", parent + "0 test: pin"):
            with self.subTest(text=text):
                value, path, original = self.legacy_message(message, text)
                self.rejected(self.render(value), "journal-record-invalid")
                self.assert_state(value["event_id"], "invalid", "stop")
                self.rejected(self.command("compose", "--attempt-id", attempt["attempt_id"], "--checkpoint", "green"), "event-exists")
                self.assertEqual(path.read_bytes(), original)
        with self.subTest(text="another commit"):
            value, _, _ = self.legacy_message(message, self.fixture.base + " test: establish checkpoint fixture")
            self.rejected(self.command("compose", "--attempt-id", attempt["attempt_id"], "--checkpoint", "green"), "event-exists")
            commit = self.commit_message(value)
            self.save_proposal(value)
            self.rejected(self.receipt(value, commit, manual=True), "commit-mismatch")
        with self.subTest(text="unsigned change"):
            value, path, original = self.legacy_message(message, parent + " test: pin checkpoint example")
            write(path, original.replace(b"test: pin", b"test: pun"))
            self.rejected(self.render(value), "journal-record-invalid")

    def test_reconcile_receipts_use_recorded_branch_and_survive_reviewed_replay(self) -> None:
        for scenario in ("different-head", "reset-away", "missing-branch", "reviewed-closed"):
            with self.subTest(scenario=scenario):
                message, commit, proposal, patch = self.prepare_green(label=scenario)
                self.apply(proposal, patch)
                self.seeded_receipt(message, commit)
                self.fixture.git("branch", "other", message["expected_parent"])
                if scenario == "different-head":
                    self.fixture.git("switch", "-q", "other")
                elif scenario in ("reset-away", "missing-branch", "reviewed-closed"):
                    if scenario == "reviewed-closed":
                        self.statuses("n-a", validation="complete")
                        write(self.fixture.plan, self.fixture.plan.read_bytes().replace(b"| done        |", b"| reviewed    |", 1))
                        self.replace_leaf(lambda block: re.sub(r"^  commits:.*$", "  commits: " + self.fixture.base, block, flags=re.M))
                    self.fixture.git("switch", "-q", "other")
                    if scenario == "reset-away":
                        self.fixture.git("update-ref", "refs/heads/main", message["expected_parent"])
                    else:
                        self.fixture.git("branch", "-D", "main")
                state = "receipt-contradicted" if scenario in ("reset-away", "missing-branch") else "receipted"
                event = self.assert_state(message["event_id"], state, "stop" if state == "receipt-contradicted" else "none")
                self.assertEqual(event["details"]["commit"], commit if state == "receipt-contradicted" else None)

    def test_reconcile_commit_found_and_recorded_ancestry_ignore_visible_head(self) -> None:
        for recorded in (False, True):
            with self.subTest(recorded=recorded):
                message, commit, proposal, patch = self.prepare_green(label="tip-" + str(recorded))
                shutil.rmtree(self.fixture.task / "checkpoints/proposals")
                if not recorded:
                    self.replace_leaf(lambda block: block.replace(commit, ""))
                self.fixture.git("branch", "other", message["expected_parent"])
                self.fixture.git("switch", "-q", "other")
                event = self.assert_state(message["event_id"], "committed" if recorded else "commit-found",
                                          "render-and-apply" if recorded else "record-commit")
                self.assertEqual(event["details"]["commit"], None if recorded else commit)

    def test_reconcile_manual_red_completion_and_green_fallback_do_not_reapply(self) -> None:
        for committed in (False, True):
            with self.subTest(committed=committed):
                self.fixture = ProjectFixture(self.root / ("manual-red-" + str(committed)))
                self.configure("red")
                attempt = self.dispatch()
                event = attempt["attempt_id"] + ".red"
                self.save_report(event, "Legacy test boundary without a report form.\n")
                if committed:
                    write(self.fixture.work / "tests/test_example.py", "assert 8 + 8 == 16\n")
                    self.fixture.git("add", "--", "tests/test_example.py")
                    self.fixture.git("commit", "-qm", "test: preserve manual boundary")
                    self.append_commit(self.fixture.git("rev-parse", "HEAD").stdout.decode().strip())
                value = self.reconciliation()
                found = self.event(value, event)
                self.assertEqual((found["state"], found["next_action"]), ("manual-route", "none" if committed else "manual"))
                if committed:
                    self.assertEqual(self.event(value, None)["expected"], "green")
        for complete in (False, True):
            with self.subTest(green_complete=complete):
                self.fixture = ProjectFixture(self.root / ("manual-green-" + str(complete)))
                self.configure()
                attempt = self.dispatch()
                write(self.fixture.work / "outside.txt", "Unlisted implementation.\n")
                event = attempt["attempt_id"] + ".green"
                self.save_report(event, self.body("green"))
                if complete:
                    self.fixture.git("add", "--", "outside.txt")
                    self.fixture.git("commit", "-qm", "feat: complete manual implementation")
                    self.append_commit(self.fixture.git("rev-parse", "HEAD").stdout.decode().strip())
                    self.fixture.set_plan([(LEAF, "leaf", "done", "—"), ("T-02", "composite", "done", "—")], typed=True)
                    self.statuses("n-a", validation="complete")
                    reviewer = self.dispatch("validator")
                    self.save_report(reviewer["attempt_id"] + ".review", "Legacy reviewed boundary.\n")
                self.assert_state(event, "manual-route", "none" if complete else "manual")

    def test_reconcile_ordered_due_events_omit_exempt_and_receipted_test_boundaries(self) -> None:
        for mode in ("ordinary", "characterize", "n-a", "pre-tdd"):
            with self.subTest(mode=mode):
                self.fixture = ProjectFixture(self.root / ("due-" + mode))
                self.configure("pinned" if mode == "characterize" else "red")
                if mode in ("n-a", "pre-tdd"):
                    self.statuses("n-a" if mode == "n-a" else None, execution="in-progress")
                attempt = self.dispatch()
                reviewer = self.dispatch("validator")
                value = self.reconciliation()
                self.assertEqual([(item["attempt_id"], item["event_id"], item["expected"], item["state"])
                                  for item in value["events"]], [
                    (attempt["attempt_id"], None, "green" if mode in ("n-a", "pre-tdd") else "test-boundary", "dispatched"),
                    (reviewer["attempt_id"], None, "review", "dispatched")])
        with self.subTest(recreated=True):
            self.fixture = ProjectFixture(self.root / "due-recreated")
            original, commit = self.seed_red_boundary()
            old_bytes = (self.fixture.task / f"checkpoints/attempts/{original['attempt_id']}.json").read_bytes()
            attempt = self.dispatch()
            value = self.reconciliation()
            self.assertEqual(self.event(value, None, attempt=attempt["attempt_id"])["expected"], "green")
            self.assertEqual((self.fixture.task / f"checkpoints/attempts/{original['attempt_id']}.json").read_bytes(), old_bytes)
            self.assertEqual(self.event(value, original["event_id"])["state"], "receipted")

    def test_reconcile_superseded_reports_are_noops_before_late_content_errors(self) -> None:
        self.configure("red")
        old = self.dispatch()
        event = old["attempt_id"] + ".red"
        self.save_report(event, "ORCHESTRAIL_REPORT_V1 private invalid late report\n")
        newer = self.dispatch()
        self.statuses("failed")
        value = self.reconciliation()
        self.assertEqual((self.event(value, event)["state"], self.event(value, event)["next_action"]), ("superseded", "none"))
        self.assertEqual(self.event(value, None, attempt=newer["attempt_id"])["expected"], "test-boundary")

    def test_reconcile_conflicts_precede_receiptless_progress_and_requests_are_not_applied_effects(self) -> None:
        for scenario in ("report", "operation", "request-plus-change", "request-only"):
            with self.subTest(scenario=scenario):
                operations = [{"op": "request", "action": "compress-state"}]
                if scenario != "request-only":
                    operations.insert(0, {"op": "plan-status", "row": LEAF, "from": "in-progress", "to": "done"})
                message, commit, proposal, patch = self.prepare_green(operations=operations, label=scenario)
                if scenario == "report":
                    self.assertEqual(self.save_report(message["event_id"], "Conflicting return.\n"), "conflict")
                elif scenario == "operation":
                    self.fixture.set_plan([(LEAF, "leaf", "blocked", "—"), ("T-02", "composite", "done", "—")], typed=True)
                expected = "conflicted" if scenario in ("report", "operation") else "applied-unreceipted" if scenario == "request-only" else "proposed"
                self.assert_state(message["event_id"], expected, "stop" if expected == "conflicted" else "receipt" if scenario == "request-only" else "render-and-apply")
                self.assertEqual(proposal["requests"], ["compress-state"])
                if scenario.startswith("request"):
                    if patch:
                        self.apply(proposal, patch)
                    value = self.document(self.receipt(message, commit))
                    write(self.fixture.task / f"checkpoints/receipts/{message['event_id']}.json", canonical(value))
                    self.assert_state(message["event_id"], "receipted", "none")
                    self.assertEqual(json.loads((self.fixture.task / f"checkpoints/proposals/{message['event_id']}.1.json").read_bytes())["requests"], ["compress-state"])

    def test_reconcile_invalid_event_keeps_independent_neighbor_facts(self) -> None:
        for artifact in ("message", "proposal", "receipt", "oversized-report", "disagreeing-patch"):
            with self.subTest(artifact=artifact):
                self.fixture = ProjectFixture(self.root / ("invalid-" + artifact))
                red, boundary = self.seed_red_boundary()
                attempt = self.dispatch()
                self.statuses("green")
                write(self.fixture.work / "src/example.py", "VALUE = 9\n")
                message = self.compose_saved(attempt, "green", self.body("green", [{"op": "plan-status", "row": LEAF, "from": "in-progress", "to": "done"}]))
                commit = self.commit_message(message)
                proposal, patch = self.save_proposal(message, apply=True)
                self.seeded_receipt(message, commit)
                event = message["event_id"]
                if artifact == "message":
                    write(self.fixture.task / f"checkpoints/messages/{event}.json", b"{broken\n")
                elif artifact == "proposal":
                    proposal["proposal_id"] = "sha256:" + "0" * 64
                    write(self.fixture.task / f"checkpoints/proposals/{event}.1.json", canonical(proposal))
                elif artifact == "receipt":
                    path = self.fixture.task / f"checkpoints/receipts/{event}.json"
                    receipt = json.loads(path.read_bytes())
                    receipt["payload_digest"] = "sha256:" + "0" * 64
                    write(path, canonical(receipt))
                elif artifact == "oversized-report":
                    write(self.fixture.task / f"checkpoints/reports/{event}.md", b"x" * (LIMIT + 1))
                else:
                    write(self.fixture.task / f"checkpoints/proposals/{event}.1.patch", "Wrong patch bytes.\n")
                value = self.reconciliation()
                bad = self.event(value, event)
                self.assertEqual((bad["state"], bad["next_action"]), ("invalid", "stop"))
                self.assertEqual(bad["details"]["reasons"], ["input-too-large"] if artifact == "oversized-report" else ["journal-record-invalid"])
                self.assertEqual(self.event(value, red["event_id"])["state"], "receipted")

    def test_reconcile_saved_proposal_without_patch_is_recoverable(self) -> None:
        message, commit, proposal, patch = self.prepare_green()
        (self.fixture.task / f"checkpoints/proposals/{message['event_id']}.1.patch").unlink()
        self.assert_state(message["event_id"], "proposed", "render-and-apply")
        recovered, remaining = self.save_proposal(message, apply=True)
        self.assertEqual(remaining, patch)
        self.assertEqual(recovered["proposal_seq"], 2)
        value = self.document(self.receipt(message, commit))
        self.assertEqual(value["proposal_ids"], [proposal["proposal_id"], recovered["proposal_id"]])

    def test_inspection_projects_highest_attempt_kind_through_reconciliation(self) -> None:
        self.configure("red")
        first = self.dispatch()
        write(self.fixture.work / "tests/test_example.py", "assert 9 + 9 == 18\n")
        first_message = self.compose_saved(first, "red", self.body("red"))
        second = self.dispatch()
        self.save_report(second["attempt_id"] + ".red", self.body("red"))
        value = self.document(self.fixture.inspect())
        self.assertTrue(value["sufficient"])
        self.assertEqual(value["journal"], {"active_attempts": {"implementer": second["attempt_id"], "validator": None},
                                          "events": {"red": {"event_id": second["attempt_id"] + ".red", "state": "reported"}}})
        self.assertEqual(self.event(self.reconciliation(), first_message["event_id"])["state"], "superseded")
        self.fixture.plan.chmod(0)
        broken = self.document(self.fixture.inspect(), 1)
        self.assertEqual([item["name"] for item in broken["reads"] if item["status"] == "error"], ["plan"])
        self.assertEqual(broken["journal"], value["journal"])
        self.assertEqual([item["name"] for item in broken["reads"]], READ_NAMES)

    def full_ledger(self, *, public_receipts: bool) -> list[dict]:
        self.fixture.set_state(base=self.fixture.base)
        text = self.fixture.state.read_text()
        block = text[text.index(LEAF + " | Example |"):]
        for leaf in ("T-02", "T-03", "T-04"):
            text += block.replace(LEAF, leaf)
            write(self.fixture.task / (leaf + "-example/description.md"), self.fixture.description.read_bytes())
        write(self.fixture.state, text)
        rows = [(leaf, "leaf", "in-progress", "—") for leaf in ("T-01", "T-02", "T-03", "T-04")]
        self.fixture.set_plan(rows)
        messages = []
        for index, (leaf, mode) in enumerate(zip(("T-01", "T-02", "T-03", "T-04"),
                                                ("ordinary", "characterize", "n-a", "pre-tdd"))):
            self.selected_leaf = leaf
            tests = "red" if mode == "ordinary" else "pinned" if mode == "characterize" else "n-a" if mode == "n-a" else None
            self.statuses(tests, execution="in-progress")
            note = "tdd: none — Text-only fixture." if mode == "n-a" else "pre-TDD task, TDD step skipped" if mode == "pre-tdd" else "Observed test boundary."
            self.replace_leaf(lambda value: value.replace("  notes: Fixture evidence.", "  notes: " + note))
            attempt = self.dispatch("implementer", "--input-handoff-digest", "a" * 64)
            kinds = (["red" if mode == "ordinary" else "pinned"] if mode in ("ordinary", "characterize") else []) + ["green", "review"]
            prior = []
            for kind in kinds:
                if kind in ("red", "pinned"):
                    write(self.fixture.work / "tests/test_example.py", f"assert {index + 10} == {index + 10}\n")
                    operations = []
                elif kind == "green":
                    self.statuses("green" if mode in ("ordinary", "characterize") else tests)
                    write(self.fixture.work / "src/example.py", f"VALUE = {index + 20}\n")
                    operations = [{"op": "plan-status", "row": leaf, "from": "in-progress", "to": "done"}]
                else:
                    self.statuses("green" if mode in ("ordinary", "characterize") else tests, validation="complete")
                    attempt = self.dispatch("validator")
                    operations = [{"op": "plan-status", "row": leaf, "from": "done", "to": "reviewed"}]
                body = self.body(kind, operations, mode=mode)
                message = self.compose_saved(attempt, kind, body)
                messages.append(message)
                self.assertEqual(message["input_handoff_digest"], None if kind == "review" else "a" * 64)
                self.assertEqual(message["stage_paths"], ["tests/test_example.py"] if kind in ("red", "pinned") else ["src/example.py"] if kind == "green" else [])
                commit = self.commit_message(message) if kind != "review" else None
                proposal, patch = self.save_proposal(message, apply=True)
                if public_receipts:
                    receipt = self.document(self.receipt(message, commit, handoff="b" * 64))
                    write(self.fixture.task / f"checkpoints/receipts/{message['event_id']}.json", canonical(receipt))
                else:
                    receipt = self.seeded_receipt(message, commit, handoff="b" * 64)
                self.assertEqual(set(receipt), RECEIPT_KEYS)
                self.assertEqual(receipt["output_handoff_digest"], "b" * 64)
                prior.append(receipt["seq"])
                before = snapshot(self.fixture.root)
                self.assertEqual(self.save_report(message["event_id"], body), "duplicate")
                self.assertEqual(snapshot(self.fixture.root), before)
            self.assertEqual(prior, sorted(prior))
            self.assertEqual(len(prior), len(set(prior)))
        self.selected_leaf = LEAF
        return messages

    def test_complete_ordinary_pinned_exempt_and_legacy_ledger_has_ten_events(self) -> None:
        messages = self.full_ledger(public_receipts=True)
        self.assertEqual(len(messages), 10)
        self.assertEqual(len(list((self.fixture.task / "checkpoints/messages").glob("*.json"))), 10)
        receipt_paths = list((self.fixture.task / "checkpoints/receipts").glob("*.json"))
        self.assertEqual(len(receipt_paths), 10)
        self.assertEqual(sorted(json.loads(path.read_bytes())["seq"] for path in receipt_paths), list(range(1, 11)))
        self.assertEqual([message["checkpoint"] for message in messages],
                         ["red", "green", "review", "pinned", "green", "review", "green", "review", "green", "review"])
        self.assertTrue(all(event["state"] == "receipted" for event in self.reconciliation()["events"]))

    def test_summary_counts_only_journal_records_and_preserves_exact_measurement_scope(self) -> None:
        messages = self.full_ledger(public_receipts=False)
        before = snapshot(self.fixture.root)
        result = self.command("summary")
        value = self.document(result)
        self.assertEqual(set(value), {"schema_version", "kind", "task_id", "leaves", "totals"})
        self.assertEqual((value["schema_version"], value["kind"], value["task_id"]),
                         (1, "checkpoint_summary", self.fixture.task.name))
        self.assertEqual(set(value["totals"]), SUMMARY_TOTALS)
        self.assertEqual(value["totals"], {"attempts": 8, "reports": 10, "messages": 10, "proposals": 10,
                                          "derived_proposals": 6, "receipts": 10, "operations_applied": 8,
                                          "operations_already_applied": 0, "manual_deltas": 0, "conflict_reports": 0})
        for leaf in ("T-01", "T-02", "T-03", "T-04"):
            self.assertEqual(value["leaves"][leaf], {"attempts": {"implementer": 1, "validator": 1},
                                                    "events": {item["event_id"]: "receipted" for item in messages if item["leaf_id"] == leaf}})
        keys = []
        def collect(item: object) -> None:
            if isinstance(item, dict):
                for key, nested in item.items():
                    keys.append(key)
                    collect(nested)
        collect(value)
        self.assertFalse(any(re.search(r"token|cost|duration|request|tool|saving", key) for key in keys))
        self.assertEqual(self.command("summary").stdout, result.stdout)
        self.assertEqual(snapshot(self.fixture.root), before)
        write(self.fixture.work / "telemetry.json", canonical({"tokens": 9000, "cost": 22, "duration": 42}))
        self.assertEqual(self.command("summary").stdout, result.stdout)

    def test_summary_counts_derived_retries_requests_manual_and_conflicting_reports(self) -> None:
        operations = [{"op": "plan-status", "row": LEAF, "from": "in-progress", "to": "done"},
                      {"op": "request", "action": "compress-state"}]
        message, commit, first, patch = self.prepare_green(manual=True, operations=operations)
        self.apply(first, patch)
        second, empty = self.save_proposal(message)
        self.seeded_receipt(message, commit)
        self.save_report(message["event_id"], "A different preserved report.\n")
        value = self.document(self.command("summary"))
        self.assertEqual(value["totals"], {"attempts": 1, "reports": 1, "messages": 1, "proposals": 2,
                                          "derived_proposals": 2, "receipts": 1, "operations_applied": 1,
                                          "operations_already_applied": 1, "manual_deltas": 1, "conflict_reports": 1})
        self.assertEqual(value["leaves"][LEAF]["events"], {message["event_id"]: "receipted"})

    def test_recovery_commands_are_repeatable_and_execute_only_readonly_git(self) -> None:
        message, commit, proposal, patch = self.prepare_green()
        self.apply(proposal, patch)
        recorder = self.root / "recording-bin"
        recorder.mkdir()
        calls = self.root / "git-calls.jsonl"
        wrapper = write(recorder / "git", f"#!{PYTHON} -I\nimport json,os,sys\n"
                        f"with open({str(calls)!r}, 'a') as stream: stream.write(json.dumps(sys.argv[1:]) + '\\n')\n"
                        f"os.execv({str(GIT)!r}, ['git', *sys.argv[1:]])\n")
        wrapper.chmod(0o755)
        self.fixture.env["PATH"] = str(recorder)
        for name, options in (("receipt", ["--event", message["event_id"], "--commit", commit]),
                              ("reconcile", []), ("summary", [])):
            with self.subTest(command=name):
                before = snapshot(self.fixture.root)
                first, second = self.command(name, *options), self.command(name, *options)
                self.document(first)
                self.assertEqual(first.stdout, second.stdout)
                self.assertEqual(snapshot(self.fixture.root), before)
        allowed = {"rev-parse", "status", "merge-base", "cat-file", "diff-tree", "ls-files", "check-attr"}
        for line in calls.read_text().splitlines():
            argv = json.loads(line)
            subcommand = next(item for item in argv if item in allowed or item in {"log", "show", "rev-list", "update-index", "add", "commit"})
            self.assertIn(subcommand, allowed)


class ControllerRecoveryRepairTests(unittest.TestCase):
    """Pin isolated event failures, receipt attribution and unbounded product bytes."""

    setUp = ControllerRecoveryTests.setUp
    document = ControllerRecoveryTests.document
    command = ControllerRecoveryTests.command
    leaf_id = ControllerRecoveryTests.leaf_id
    replace_leaf = ControllerRecoveryTests.replace_leaf
    statuses = ControllerRecoveryTests.statuses
    append_commit = ControllerRecoveryTests.append_commit
    dispatch = ControllerRecoveryTests.dispatch
    save_report = ControllerRecoveryTests.save_report
    body = ControllerRecoveryTests.body
    compose_saved = ControllerRecoveryTests.compose_saved
    commit_message = ControllerRecoveryTests.commit_message
    save_proposal = ControllerRecoveryTests.save_proposal
    seeded_receipt = ControllerRecoveryTests.seeded_receipt
    receipt = ControllerRecoveryTests.receipt
    configure = ControllerRecoveryTests.configure
    state = ControllerRecoveryTests.state
    render = ControllerRecoveryTests.render
    proposal = ControllerRecoveryTests.proposal
    patch = ControllerRecoveryTests.patch
    apply = ControllerRecoveryTests.apply
    prepare_green = ControllerRecoveryTests.prepare_green
    seed_red_boundary = ControllerRecoveryTests.seed_red_boundary
    reconciliation = ControllerRecoveryTests.reconciliation
    event = ControllerRecoveryTests.event
    assert_state = ControllerRecoveryTests.assert_state

    def test_inconsistent_stage_evidence_is_local_invalidity_with_prior_receipt_preserved(self) -> None:
        red, test_commit = self.seed_red_boundary()
        attempt = self.dispatch()
        self.statuses("green")
        write(self.fixture.work / "src/example.py", "VALUE = 101\n")
        message = self.compose_saved(attempt, "green", self.body("green"))
        self.commit_message(message)
        self.assertEqual(message["expected_parent"], test_commit)
        self.assertEqual(message["stage_paths"], ["src/example.py"])
        message["stage_paths"] = []
        message.pop("payload_digest")
        message["payload_digest"] = digest(canonical(message)[:-1])
        write(self.fixture.task / f"checkpoints/messages/{message['event_id']}.json", canonical(message))
        before = snapshot(self.fixture.root)
        value = self.reconciliation()
        self.assertEqual(self.event(value, red["event_id"])["state"], "receipted")
        broken = self.event(value, message["event_id"])
        self.assertEqual((broken["state"], broken["next_action"]), ("invalid", "stop"))
        self.assertEqual(broken["details"], {"reasons": ["journal-record-invalid"], "commit": None})
        self.assertEqual(snapshot(self.fixture.root), before)

    def test_receipt_commit_attribution_rejects_an_ancestor_with_fabricated_commit_facts(self) -> None:
        for fault in ("self-parent", "wrong-parent", "invented-bookkeeping"):
            with self.subTest(fault=fault):
                message, commit, proposal, patch = self.prepare_green(label="receipt-attribution-" + fault)
                self.apply(proposal, patch)
                receipt = self.seeded_receipt(message, commit)
                if fault == "self-parent":
                    receipt["commit"]["sha"] = message["expected_parent"]
                elif fault == "wrong-parent":
                    self.fixture.git("commit", "--allow-empty", "-qm", "chore: advance example history")
                    other = self.fixture.git("rev-parse", "HEAD").stdout.decode().strip()
                    self.append_commit(other)
                    receipt["commit"]["sha"] = other
                else:
                    receipt["commit"]["bookkeeping_paths"] = [".ai/memory/never-committed.md"]
                named = receipt["commit"]["sha"]
                self.fixture.git("merge-base", "--is-ancestor", named, "refs/heads/main")
                write(self.fixture.task / f"checkpoints/receipts/{message['event_id']}.json", canonical(receipt))
                before = snapshot(self.fixture.root)
                broken = self.assert_state(message["event_id"], "invalid", "stop")
                self.assertEqual(broken["details"], {"reasons": ["journal-record-invalid"], "commit": None})
                self.assertEqual(snapshot(self.fixture.root), before)

    def test_large_product_blob_retains_exact_digest_for_receipt_and_commit_recovery(self) -> None:
        self.configure()
        attempt = self.dispatch()
        payload = b"A" * (16 * LIMIT + 65537) + b"\n"
        expected_digest = digest(payload)
        write(self.fixture.work / "src/example.py", payload)
        message = self.compose_saved(attempt, "green", self.body("green"))
        self.assertEqual(message["changed_paths"], [{"path": "work:src/example.py", "sha256": expected_digest}])
        commit = self.commit_message(message)
        self.save_proposal(message)
        before = snapshot(self.fixture.root)
        value = self.document(self.receipt(message, commit))
        self.assertEqual(value["commit"], {"sha": commit, "parent": message["expected_parent"],
                                          "paths": [{"path": "src/example.py", "sha256": expected_digest}],
                                          "bookkeeping_paths": []})
        self.assert_state(message["event_id"], "applied-unreceipted", "receipt")
        self.assertEqual(snapshot(self.fixture.root), before)
        write(self.fixture.task / f"checkpoints/receipts/{message['event_id']}.json", canonical(value))
        self.assert_state(message["event_id"], "receipted", "none")

    def test_invalid_utf8_report_has_same_manual_route_in_every_read_surface(self) -> None:
        self.configure()
        attempt = self.dispatch()
        event_id = attempt["attempt_id"] + ".green"
        report = b"Private legacy report with undecodable bytes: \xff\n"
        write(self.fixture.task / f"checkpoints/reports/{event_id}.md", report)
        before = snapshot(self.fixture.root)
        event = self.assert_state(event_id, "manual-route", "manual")
        self.assertEqual(event["details"], {"reasons": ["invalid-utf8"], "commit": None})
        summary = self.document(self.command("summary"))
        self.assertEqual(summary["leaves"][LEAF]["events"], {event_id: "manual-route"})
        self.assertEqual(summary["totals"]["reports"], 1)
        inspected = self.document(self.fixture.inspect())
        self.assertTrue(inspected["sufficient"])
        self.assertEqual(inspected["journal"]["events"], {"green": {"event_id": event_id, "state": "manual-route"}})
        self.assertEqual([item["name"] for item in inspected["reads"] if item["status"] != "ok"], [])
        self.assertEqual(snapshot(self.fixture.root), before)


CHECKPOINT_RULES = {
    "contract-checkpoints": ["Helper route"],
    "contract-checkpoint-stops": ["Stop classes"],
    "contract-checkpoint-manual": ["Manual route", "External effects"],
    "contract-delta-operations": ["Delta operations"],
    "contract-delta-policy": ["Operation policy"],
}
CHECKPOINT_REGISTRIES = {
    "Checkpoint kinds": ("contract-checkpoints", "checkpoint_kinds"),
    "Checkpoint journal": ("contract-checkpoints", "journal"),
    "Controller-step exit codes": ("contract-checkpoints", "exit_codes"),
    "Controller-step disable": ("contract-checkpoints", "disable"),
    "Checkpoint stop codes": ("contract-checkpoint-stops", "stop_codes"),
    "Delta operations": ("contract-delta-operations", "delta_operations"),
}
CHECKPOINT_ANCHORS = [
    "Checkpoint route: in a single-repository run, after Step 0 item 2, probe `$ORCHESTRAIL_HOME/scripts/controller-step.py version` once; use `contract-checkpoints → ## Helper route` only on exit 0 and only while `ORCHESTRAIL_CONTROLLER_STEP` is unset, empty or `on`; otherwise, in multi-repository mode and after any later exit 3, use `contract-checkpoint-manual → ## Manual route`.",
    "Checkpoint resume: on the helper route, run `controller-step.py reconcile` before item 3's clean-tree decision, name its next actions in any stop, and otherwise follow them before any other mutation.",
    "Checkpoint waiting: while a worker runs, act only on the waiting triggers of `contract-checkpoints → ## Helper route`.",
    "Checkpoint acceptance: on the helper route, a leaf's next worker step, its Validator, the next branch and any pull request wait for the saved receipt of the preceding boundary.",
    "Checkpoint facts: on the helper route, take plan, leaf, branch and dependency facts after a boundary from `controller-step.py inspect`, not from whole-file reads.",
    "Checkpoint progress: report each accepted boundary in one line — event id, resulting statuses, next gate — without restating the worker report.",
    "Checkpoint isolation: never pass an Implementer report, checkpoint message, proposal, receipt or journal path to a Validator.",
    "Checkpoint final response: end the GREEN batch and the validation batch with every report form of the batch in step order, then every delta block.",
    "Checkpoint dry run: `--dry-run` saves no journal record.",
]
UNRECEIPTED_REPORTS = "Unreceipted reports: on the manual route, for every reports/<event_id>.md of an active attempt without receipts/<event_id>.json whose canonical completion predicate does not hold, apply its delta blocks as that boundary's received deltas before any later step of that leaf; never apply them once the predicate holds."
DELTA_WORKFLOWS = ("atomic-execution-finalize", "atomic-validation-close",
                   "atomic-validation-propose", "composite-validation")


def checkpoint_contract_failures(root: Path, registries: dict[str, object]) -> list[str]:
    """Compare public instruction anchors against the helper's public registries."""
    failures = []
    for label, (owner, key) in CHECKPOINT_REGISTRIES.items():
        path = root / "rules" / (owner + ".md")
        lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
        found = [line for line in lines if line.startswith(label + ": ")]
        if len(found) != 1:
            failures.append(label)
            continue
        value = found[0].split(": ", 1)[1]
        parsed: object = value.split(" | ") if " | " in value else value
        if key == "exit_codes":
            try:
                parsed = dict(item.split(" ", 1) for item in parsed)
            except (ValueError, TypeError):
                parsed = None
        if parsed != registries[key]:
            failures.append(label)
    path = root / "workflows/spec-run.md"
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    for anchor in CHECKPOINT_ANCHORS:
        prefix = anchor.split(":", 1)[0] + ":"
        if [line for line in lines if line.startswith(prefix)] != [anchor]:
            failures.append(prefix[:-1])
    path = root / "rules/contract-checkpoint-manual.md"
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    if [line for line in lines if line.startswith("Unreceipted reports:")] != [UNRECEIPTED_REPORTS]:
        failures.append("Unreceipted reports")
    return failures


class ControllerWorkflowTests(unittest.TestCase):
    """Executable instruction contracts and the documented write-once shell API."""

    def text(self, relative: str, root: Path = SOURCE) -> str:
        path = root / relative
        self.assertTrue(path.is_file(), "Missing checkpoint contract: " + relative)
        return path.read_text(encoding="utf-8")

    def rule(self, name: str) -> str:
        return self.text("rules/" + name + ".md")

    def flat(self, text: str) -> str:
        return " ".join(text.split())

    def section(self, text: str, heading: str) -> str:
        self.assertIn(heading + "\n", text)
        return text.split(heading + "\n", 1)[1].split("\n## ", 1)[0]

    def assert_tokens(self, text: str, tokens: tuple[str, ...]) -> None:
        for token in tokens:
            with self.subTest(token=token):
                self.assertIn(token, self.flat(text))

    def save_program(self) -> str:
        blocks = re.findall(r"^```sh checkpoint-save\n(.*?)^```\s*$",
                            self.rule("contract-checkpoints"), re.M | re.S)
        self.assertEqual(len(blocks), 1, "One executable checkpoint-save block is required")
        self.assertIn("checkpoint_save()", blocks[0])
        return blocks[0]

    def save(self, program: str, incoming: Path, final: Path, *, keep: str = "yes",
             fail_link: bool = False) -> str:
        stub = "ln() { return 1; }\n" if fail_link else ""
        result = subprocess.run(
            ["/bin/sh", "-c", program + "\n" + stub + 'checkpoint_save "$1" "$2" "$3"',
             "checkpoint-save", str(incoming), str(final), keep],
            capture_output=True, check=False, timeout=10,
            env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        return result.stdout.decode("utf-8").strip()

    def test_rule_owners_have_exact_single_sections_and_bounded_on_demand_bodies(self) -> None:
        for name, headings in CHECKPOINT_RULES.items():
            with self.subTest(rule=name):
                text = self.rule(name)
                self.assertRegex(text, r"\A---\ndescription: [^\n]+\nload: on-demand\n---\n")
                self.assertEqual(re.findall(r"^## (.+)$", text, re.M), headings)
                self.assertLessEqual(len(text.split()), 700, name + ": rule-size-exceeded")

    def test_public_registry_and_workflow_anchors_match_exactly(self) -> None:
        result = subprocess.run([PYTHON, "-I", str(ENGINE), "version"], capture_output=True,
                                check=False, timeout=15, env={"PATH": "/usr/bin:/bin"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, canonical(VERSION))
        self.assertEqual(checkpoint_contract_failures(SOURCE, json.loads(result.stdout)["registries"]), [])

    def test_drift_checks_name_each_removed_altered_or_duplicate_anchor(self) -> None:
        self.assertEqual(checkpoint_contract_failures(SOURCE, VERSION["registries"]), [])
        anchors = [("rules/" + owner + ".md", label) for label, (owner, _) in CHECKPOINT_REGISTRIES.items()]
        anchors += [("workflows/spec-run.md", line.split(":", 1)[0]) for line in CHECKPOINT_ANCHORS]
        anchors += [("rules/contract-checkpoint-manual.md", "Unreceipted reports")]
        with tempfile.TemporaryDirectory(prefix="checkpoint-drift-") as temporary:
            root = Path(temporary)
            for relative, _ in anchors:
                write(root / relative, self.text(relative))
            for relative, label in anchors:
                original = self.text(relative)
                line = next(line for line in original.splitlines() if line.startswith(label + ": "))
                for replacement in ("", line + " altered", line + "\n" + line):
                    with self.subTest(label=label, replacement=replacement):
                        write(root / relative, original.replace(line, replacement, 1))
                        self.assertEqual(checkpoint_contract_failures(root, VERSION["registries"]), [label])
                write(root / relative, original)

    def test_orchestrator_loads_every_owner_and_worker_loads_both_delta_contracts(self) -> None:
        orchestrator = self.text("workflows/spec-run.md").split("---", 2)[1]
        for name in CHECKPOINT_RULES:
            with self.subTest(rule=name):
                self.assertEqual(orchestrator.count("- path: rules/" + name + ".md"), 1)
        for name in DELTA_WORKFLOWS:
            with self.subTest(workflow=name):
                text = self.text("workflows/" + name + ".md")
                front = text.split("---", 2)[1]
                for rule in ("contract-delta-operations", "contract-delta-policy"):
                    self.assertEqual(front.count("path: rules/" + rule + ".md"), 1)
                self.assertIn("`contract-delta-operations → ## Delta operations`", text)
                self.assertIn("`contract-delta-policy → ## Operation policy`", text)
                self.assert_tokens(text, ("Under `/spec-run`", "fenced `delta` block", "free-text", "Outside `/spec-run`"))

    def test_split_owners_cite_canonical_contracts_and_stop_without_losing_old_rules(self) -> None:
        shared = self.section(self.rule("contract-orchestration-state"), "## Shared-file discipline")
        self.assertRegex(self.flat(shared), r"Canonical definitions:.*contract-checkpoints.*contract-delta-operations.*contract-delta-policy")
        self.assert_tokens(shared, ("Sub-agents write **only** their own", "structurally intact", "plan.md"))
        stops = self.rule("protocol-orchestration-escalation").split(
            "### Conditions that always stop the run, regardless of class\n", 1)[1]
        self.assertIn("- A checkpoint outcome classified stop by `contract-checkpoint-stops → ## Stop classes`.", stops)
        self.assertIn("- A repair outcome classified stop by `contract-repair → ## Stop classes`.", stops)
        self.assertEqual(len(re.findall(r"^- ", stops, re.M)), 8)

    def test_helper_transaction_orders_attempt_report_commit_manual_patch_and_receipt(self) -> None:
        text = self.rule("contract-checkpoints")
        ordered = ("1.", "attempts/<attempt_id>.json", "2.", "messages/<event_id>.json", "3.",
                   "stage_paths", "commits:", "4.", "manual_deltas", "5.", "render --emit json",
                   "render --emit patch", "6.", "git apply --check", "git apply", "7.",
                   "receipt", "receipts/<event_id>.json")
        offset = 0
        for fragment in ordered:
            found = text.find(fragment, offset)
            self.assertGreaterEqual(found, offset, "Missing or reordered transaction step: " + fragment)
            offset = found + len(fragment)
        self.assert_tokens(text, ("context-packet:", "exit 0", "KEEP_CONFLICT", "yes", "no",
                                  "mkdir -p", "ORCHESTRAIL_REPORT_V1", "second", "**stop**",
                                  "separate Bash call", "git-field", "manual deltas"))

    def test_helper_kind_selection_and_waiting_triggers_cover_every_return(self) -> None:
        text = self.rule("contract-checkpoints")
        self.assert_tokens(text, ("Validator", "review", "Implementer", "green", "pinned", "red",
                                  "inspect --leaf", "n-a", "absent", "otherwise", "failed", "not-started"))
        last = self.flat(text).split("While a worker", 1)
        self.assertEqual(len(last), 2, "Waiting triggers must be the final paragraph")
        self.assert_tokens(last[1], ("final response", "finished, failed or unknown", "relay or an answer",
                                     "owner message", "resume", "reconcile", "await-or-recreate", "never infers success"))

    def test_stop_classes_preserve_fallback_precedence_and_second_apply_failure(self) -> None:
        text = self.rule("contract-checkpoint-stops")
        self.assert_tokens(text, ("no-op", "attempt-superseded", "duplicate", "fallback (boundary)",
                                  "report-form-missing", "attempt-unknown", "report-not-canonical",
                                  "unsupported-line-endings", "invalid-utf8", "unsupported-content",
                                  "unlisted-changes", "test-paths-unreported", "fallback (facts)",
                                  "sufficient: false", "fallback (run)", "exit 3", "link-failed",
                                  "target-outside-repository", "second", "git apply --check",
                                  "stop, then fallback (run), fallback (boundary), fallback (facts), no-op",
                                  "complete report", "branch", "commits", "journal"))

    def test_correctable_rejections_return_to_the_worker_before_any_stop(self) -> None:
        text = self.rule("contract-checkpoint-stops")
        self.assertEqual(text.count("### Worker correction\n"), 1)
        lines = [line for line in text.splitlines() if line.startswith("Correctable codes: ")]
        self.assertEqual(len(lines), 1)
        codes = lines[0].split(": ", 1)[1].split(" | ")
        self.assertEqual(codes, ["checkpoint-mismatch", "report-form-unexpected", "report-form-missing",
                                 "report-contains-marker", "report-not-canonical", "delta-truncated",
                                 "delta-invalid", "test-paths-unreported", "unlisted-changes"])
        for code in ("red-not-established", "worktree-changed", "block-invalid", "event-exists",
                     "conflict", "protected-field", "commit-mismatch", "journal-record-invalid"):
            self.assertNotIn(code, codes)
        section = text.split("### Worker correction\n", 1)[1]
        self.assert_tokens(section, ("neither a stop nor an owner question", "blocker", "`atomic-tests: failed`",
                                     "past the expected boundary", "new `attempt`", "same worker",
                                     "fresh worker", "every code and detail", "digests", "two corrections",
                                     "never edits the worker's"))
        self.assertIn("before each spawn/recreation/correction", self.flat(self.rule("contract-checkpoints")))
        delivery = self.flat(self.text("workflows/deliver-spec.md"))
        self.assertIn("`contract-checkpoint-stops → ### Worker correction`", delivery)

    def test_workers_know_the_list_fields_and_write_their_own_progress_block(self) -> None:
        reports = self.rule("contract-reports")
        self.assertEqual([line for line in reports.splitlines() if line.startswith("List fields: ")],
                         ["List fields: Acceptance criteria | Tests | Findings | Blockers | Decisions needed | Evidence"])
        fields = set().union(*(item.split("|") for item in REPORT_FIELDS.values()))
        self.assertLessEqual({"Acceptance criteria", "Tests", "Findings", "Blockers", "Decisions needed", "Evidence"}, fields)
        self.assert_tokens(reports, ("followed by a space", "never on the field line"))
        run = self.text("workflows/spec-run.md")
        anchor = "Worker state ownership: every Implementer and Validator assignment says that the worker writes its own `## Subtask Progress` block before it reports, and returns deltas only for shared files; never ask a worker to return its own block."
        self.assertEqual([line for line in run.splitlines() if line.startswith("Worker state ownership:")], [anchor])
        self.assertIn("Write the leaf block to `state.md` before reporting; never return it as a delta.",
                      self.flat(self.text("workflows/atomic-execution-tests.md")))

    def test_manual_route_rejects_incomplete_deltas_and_applies_receiptless_reports_once(self) -> None:
        text = self.rule("contract-checkpoint-manual")
        self.assertEqual(text.splitlines().count(UNRECEIPTED_REPORTS), 1)
        self.assert_tokens(text, ("contract-reports → ## Consuming reports", "contract-delta-policy → ## Operation policy",
                                  "no journal record", "read", "structurally intact", "Step 0", "reconcile",
                                  "canonical completion predicate", "test:", "feat:", "commits:", "reviewed", "done"))

    def test_delta_contract_defines_every_operation_and_no_rewrite_or_protected_effect(self) -> None:
        operations = self.rule("contract-delta-operations")
        self.assert_tokens(operations, ("one JSON object per line", "plan-status", "block-field", "block-notes-append",
                                        "section-append", "request", "compress-state", "single-line", "UTF-8", "CR",
                                        "LF", "NUL", "duplicate", "unknown", "missing", "delta-invalid", "already-applied",
                                        "conflict", "free-text", "unknown fields", "byte for byte"))
        policy = self.rule("contract-delta-policy")
        self.assert_tokens(policy, ("children:", "red", "pinned", "none", "green", "implementer", "review", "validator",
                                    "DONE", "NEEDS WORK", "integration-validation", "rollup", "blocker", "block-notes-append",
                                    "section-append", "request", "from", "to", "op-not-allowed", "transition-not-allowed",
                                    "protected-field", "leaf block", "git fields", "removal", "idempotence"))

    def test_single_repository_probe_and_resume_defer_only_tracked_clean_decision(self) -> None:
        text = self.text("workflows/spec-run.md")
        step = self.section(text, "## Step 0 — Preflight and resume")
        self.assertIn(CHECKPOINT_ANCHORS[0], step)
        self.assertIn(CHECKPOINT_ANCHORS[1], step)
        self.assertIn('CONTROLLER_HELPER="${ORCHESTRAIL_HOME:+$ORCHESTRAIL_HOME/scripts/controller-step.py}"', step)
        self.assertIn('python3 -I "$CONTROLLER_HELPER" version', step)
        self.assert_tokens(step, ("defer only", "tracked-clean", "reconcile", "before any other mutation",
                                  "Never stash or commit it merely to clear this gate."))
        self.assertIn("and `repo-set.py` is never used", text)
        self.assertNotIn("and the helper is never used", text)
        self.assert_tokens(text, ("multi-repository mode", "no availability probe and no helper subcommand",
                                  "For `--dry-run`, run no controller helper subcommand"))

    def test_receipt_gates_context_continuation_validator_and_final_response_composition(self) -> None:
        text = self.text("workflows/spec-run.md")
        loop = self.section(text, "## Step 4 — Subtask loop")
        self.assertIn(CHECKPOINT_ANCHORS[3], loop)
        self.assert_tokens(loop, ("On the helper route the commit takes `stage_paths` from `compose`.",
                                  "`target_files:` holds test files only", "`git --literal-pathspecs add -- <paths>`",
                                  "quote each path", "shell expansion", "On the manual route, re-read the plan and recompute the pending dependency order after each delta"))
        self.assertIn("every report form", loop)
        green = loop.split("After recording the applicable context result", 1)[1].split("**4.3 Validator.", 1)[0]
        validator = loop.split("**4.3 Validator.", 1)[1].split("**4.4 Composite rollup.", 1)[0]
        self.assert_tokens(green, ("GREEN", "final response", "every `delta` block"))
        self.assert_tokens(validator, ("Check", "Completion", "final response", "every `delta` block", "saved receipt"))
        self.assert_tokens(loop, ("verify --packet <path> --parts stable,contract", "--predecessor sha256:<hex>",
                                  "Record the entry before spawning.", "evidence", "Do not apply this accepted checkpoint again in Step 4.6."))

    def test_helper_route_retains_existing_evidence_gate_logging_and_fix_callback(self) -> None:
        text = self.text("workflows/spec-run.md")
        self.assertIn(CHECKPOINT_ANCHORS[5], text)
        self.assert_tokens(text, ("inspect every complete `delta` block", "verify each evidence reference",
                                  "Request the complete delta or reload/re-run unavailable evidence",
                                  "ORCHESTRAIL_DISPATCH_V1", "ORCHESTRAIL_REPORT_V1",
                                  "--step atomic-execution-tests --outcome ok --tests red --note approximate",
                                  "--step subtask --subtask T-XX --tests <atomic-tests> --gate <verdict> --note approximate",
                                  "--step batch-gate --stops 1 --questions N --note approximate",
                                  "--step dry-run --outcome skipped --note approximate"))
        section = "## Step 6 — Fix-tasks\n" + self.section(text, "## Step 6 — Fix-tasks")
        self.assertEqual(hashlib.sha256(section.encode()).hexdigest(), "d7918e9ca1de2187f2adc6239f91cc8079b0687dec45bef8e00de24dcbafd413")

    def test_save_to_free_name_publishes_exact_bytes(self) -> None:
        program = self.save_program()
        with tempfile.TemporaryDirectory(prefix="checkpoint-save-") as directory:
            root = Path(directory)
            incoming = write(root / "report.md.tmp", b"canonical report\n")
            final = root / "report.md"
            inode = incoming.stat().st_ino
            self.assertEqual(self.save(program, incoming, final), "saved")
            self.assertFalse(incoming.exists())
            self.assertEqual((final.read_bytes(), final.stat().st_ino), (b"canonical report\n", inode))

    def test_save_equal_report_is_duplicate_without_replacing_original(self) -> None:
        program = self.save_program()
        with tempfile.TemporaryDirectory(prefix="checkpoint-save-") as directory:
            root = Path(directory)
            final = write(root / "report.md", b"canonical report\n")
            before = (final.stat().st_ino, final.stat().st_mtime_ns)
            incoming = write(root / "report.md.tmp", final.read_bytes())
            self.assertEqual(self.save(program, incoming, final), "duplicate")
            self.assertFalse(incoming.exists())
            self.assertEqual((final.stat().st_ino, final.stat().st_mtime_ns), before)
            self.assertEqual(sorted(path.name for path in root.iterdir()), ["report.md"])

    def test_save_different_report_keeps_both_with_digest_named_conflict(self) -> None:
        program = self.save_program()
        with tempfile.TemporaryDirectory(prefix="checkpoint-save-") as directory:
            root = Path(directory)
            final = write(root / "report.md", b"original\n")
            inode = final.stat().st_ino
            payload = b"conflicting report\n"
            incoming = write(root / "report.md.tmp", payload)
            self.assertEqual(self.save(program, incoming, final), "conflict")
            conflict = root / ("report.conflict-" + hashlib.sha256(payload).hexdigest()[:12] + ".md")
            self.assertEqual(conflict.read_bytes(), payload)
            self.assertFalse(incoming.exists())
            self.assertEqual((final.read_bytes(), final.stat().st_ino), (b"original\n", inode))

    def test_save_repeated_conflict_preserves_existing_conflict_inode_and_bytes(self) -> None:
        program = self.save_program()
        with tempfile.TemporaryDirectory(prefix="checkpoint-save-") as directory:
            root = Path(directory)
            final = write(root / "report.md", b"original\n")
            payload = b"conflicting report\n"
            conflict = write(root / ("report.conflict-" + hashlib.sha256(payload).hexdigest()[:12] + ".md"), payload)
            before = (conflict.stat().st_ino, conflict.stat().st_mtime_ns)
            incoming = write(root / "report.md.tmp", payload)
            self.assertEqual(self.save(program, incoming, final), "conflict")
            self.assertEqual((conflict.stat().st_ino, conflict.stat().st_mtime_ns), before)
            self.assertEqual(conflict.read_bytes(), payload)
            self.assertFalse(incoming.exists())

    def test_save_conflict_name_collision_preserves_every_byte_and_incoming_temp(self) -> None:
        program = self.save_program()
        with tempfile.TemporaryDirectory(prefix="checkpoint-save-") as directory:
            root = Path(directory)
            final = write(root / "report.md", b"original\n")
            payload = b"conflicting report\n"
            conflict = write(root / ("report.conflict-" + hashlib.sha256(payload).hexdigest()[:12] + ".md"), b"earlier collision\n")
            incoming = write(root / "report.md.tmp", payload)
            before = snapshot(root)
            inode = conflict.stat().st_ino
            self.assertEqual(self.save(program, incoming, final), "conflict")
            self.assertEqual(snapshot(root), before)
            self.assertEqual(conflict.stat().st_ino, inode)

    def test_save_failed_conflict_publication_remains_conflict_and_keeps_incoming(self) -> None:
        program = self.save_program()
        with tempfile.TemporaryDirectory(prefix="checkpoint-save-") as directory:
            root = Path(directory)
            final = write(root / "report.md", b"original\n")
            incoming = write(root / "report.md.tmp", b"conflicting report\n")
            before = snapshot(root)
            self.assertEqual(self.save(program, incoming, final, fail_link=True), "conflict")
            self.assertEqual(snapshot(root), before)

    def test_save_failed_free_name_is_link_failed_and_removes_temp(self) -> None:
        program = self.save_program()
        with tempfile.TemporaryDirectory(prefix="checkpoint-save-") as directory:
            root = Path(directory)
            incoming = write(root / "report.md.tmp", b"canonical report\n")
            self.assertEqual(self.save(program, incoming, root / "report.md", fail_link=True), "link-failed")
            self.assertEqual(list(root.iterdir()), [])

    def test_save_nonreport_conflict_preserves_record_without_conflict_copy(self) -> None:
        program = self.save_program()
        with tempfile.TemporaryDirectory(prefix="checkpoint-save-") as directory:
            root = Path(directory)
            final = write(root / "message.json", b'{"original":true}\n')
            inode = final.stat().st_ino
            incoming = write(root / "message.json.tmp", b'{"different":true}\n')
            self.assertEqual(self.save(program, incoming, final, keep="no"), "conflict")
            self.assertEqual(final.read_bytes(), b'{"original":true}\n')
            self.assertEqual(final.stat().st_ino, inode)
            self.assertEqual(list(root.iterdir()), [final])


class ControllerWorkflowRepairTests(unittest.TestCase):
    """Protect portable publication and exact manual recovery/reporting contracts."""

    text = ControllerWorkflowTests.text
    rule = ControllerWorkflowTests.rule
    save_program = ControllerWorkflowTests.save_program
    flat = ControllerWorkflowTests.flat

    def run_save(self, program: str, incoming: Path, final: Path, functions: str = "") -> str:
        result = subprocess.run(
            ["/bin/sh", "-c", program + "\n" + functions + '\ncheckpoint_save "$1" "$2" yes',
             "checkpoint-save", str(incoming), str(final)], capture_output=True, check=False,
            timeout=10, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        return result.stdout.decode("utf-8").strip()

    def test_save_portable_link_supports_free_names_without_linking_inside_directories(self) -> None:
        program = self.save_program()
        portable = 'ln() { for option do [ "$option" != -T ] || return 64; done; command ln "$@"; }'
        for obstacle in ("absent", "directory", "conflict-directory"):
            with self.subTest(obstacle=obstacle), tempfile.TemporaryDirectory(prefix="checkpoint-portable-") as directory:
                root = Path(directory)
                payload = b"incoming report\n"
                incoming = write(root / "report.md.tmp", payload)
                final = root / "report.md"
                conflict = root / ("report.conflict-" + hashlib.sha256(payload).hexdigest()[:12] + ".md")
                if obstacle == "directory":
                    final.mkdir()
                elif obstacle == "conflict-directory":
                    write(final, b"stored report\n")
                    conflict.mkdir()
                self.assertEqual(self.run_save(program, incoming, final, portable),
                                 "saved" if obstacle == "absent" else "conflict")
                if obstacle == "absent":
                    self.assertEqual(final.read_bytes(), payload)
                    self.assertFalse(incoming.exists())
                elif obstacle == "directory":
                    self.assertEqual(list(final.iterdir()), [])
                    self.assertTrue(incoming.exists() or conflict.is_file())
                    self.assertEqual((incoming if incoming.exists() else conflict).read_bytes(), payload)
                else:
                    self.assertEqual(list(conflict.iterdir()), [])
                    self.assertEqual(incoming.read_bytes(), payload)
                    self.assertEqual(final.read_bytes(), b"stored report\n")

    def test_canonical_symlink_with_matching_bytes_is_conflict_not_duplicate(self) -> None:
        program = self.save_program()
        with tempfile.TemporaryDirectory(prefix="checkpoint-symlink-") as directory:
            root = Path(directory)
            payload = b"same incoming bytes\n"
            external = write(root / "stored-report", payload)
            final = root / "report.md"
            final.symlink_to(external.name)
            incoming = write(root / "report.md.tmp", payload)
            before = (external.stat().st_ino, external.read_bytes(), final.lstat().st_ino)
            self.assertEqual(self.run_save(program, incoming, final), "conflict")
            self.assertTrue(final.is_symlink())
            self.assertEqual((external.stat().st_ino, external.read_bytes(), final.lstat().st_ino), before)
            conflict = root / ("report.conflict-" + hashlib.sha256(payload).hexdigest()[:12] + ".md")
            self.assertTrue(incoming.exists() or conflict.is_file())
            retained = incoming if incoming.exists() else conflict
            self.assertFalse(retained.is_symlink())
            self.assertEqual(retained.read_bytes(), payload)

    def test_conflict_symlink_with_matching_bytes_retains_incoming_temporary_evidence(self) -> None:
        program = self.save_program()
        with tempfile.TemporaryDirectory(prefix="checkpoint-symlink-") as directory:
            root = Path(directory)
            payload = b"same incoming bytes\n"
            final = write(root / "report.md", b"canonical report\n")
            external = write(root / "stored-conflict", payload)
            conflict = root / ("report.conflict-" + hashlib.sha256(payload).hexdigest()[:12] + ".md")
            conflict.symlink_to(external.name)
            incoming = write(root / "report.md.tmp", payload)
            before = snapshot(root)
            inode = conflict.lstat().st_ino
            self.assertEqual(self.run_save(program, incoming, final), "conflict")
            self.assertEqual(snapshot(root), before)
            self.assertEqual(conflict.lstat().st_ino, inode)

    def test_conflict_digest_failure_never_publishes_an_empty_or_invalid_suffix(self) -> None:
        program = self.save_program()
        for output in ("", "0123", "not-a-hexadecimal-digest"):
            with self.subTest(output=output), tempfile.TemporaryDirectory(prefix="checkpoint-hash-") as directory:
                root = Path(directory)
                final = write(root / "report.md", b"canonical report\n")
                incoming = write(root / "report.md.tmp", b"incoming report\n")
                before = snapshot(root)
                functions = ("sha256sum() { return 1; }\n"
                             "shasum() { printf '%s\\n' '" + output + "'; return 1; }")
                self.assertEqual(self.run_save(program, incoming, final, functions), "conflict")
                self.assertEqual(snapshot(root), before)

    def test_manual_completion_uses_readable_scoped_test_commits_and_not_missing_objects(self) -> None:
        text = self.rule("contract-checkpoint-manual")
        pattern = re.search(r"`(\^test[^`]+)`", text)
        self.assertIsNotNone(pattern, "The manual route must define the exact test-subject expression")
        self.assertEqual(pattern.group(1), r"^test(\([^)]*\))?!?: ")
        self.assertIn("`git cat-file commit <sha>`", text)
        self.assertRegex(self.flat(text), r"(?i)unreadable commits are neither test nor non-test commits")
        self.assertRegex(self.flat(text), r"(?i)last matching entry in `commits:` order")
        with tempfile.TemporaryDirectory(prefix="checkpoint-manual-commits-") as directory:
            fixture = ProjectFixture(Path(directory))
            for subject, expected in (("test: cover parser", True), ("test(parser): cover parser", True),
                                      ("test!: change fixtures", True), ("test(parser)!: change fixtures", True),
                                      ("feat: implement parser", False), ("test:missing space", False),
                                      ("testing: describe parser", False)):
                with self.subTest(subject=subject):
                    fixture.git("commit", "--allow-empty", "-qm", subject)
                    body = fixture.git("cat-file", "commit", "HEAD").stdout
                    observed = body.split(b"\n\n", 1)[1].splitlines()[0].decode()
                    self.assertEqual(re.match(pattern.group(1), observed) is not None, expected)
            missing = subprocess.run([GIT, "cat-file", "commit", "0" * 40], cwd=fixture.work,
                                     env=fixture.env, capture_output=True, check=False, timeout=10)
            self.assertNotEqual(missing.returncode, 0)
            self.assertEqual(missing.stdout, b"")

    def test_stop_payload_covers_helper_save_and_patch_without_changing_declared_stops(self) -> None:
        stops = self.rule("contract-checkpoint-stops")
        helper = self.rule("contract-checkpoints")
        self.assertRegex(self.flat(stops),
                         r"Every checkpoint stop report.{0,100}event ID.{0,100}numeric exit code.{0,100}all reason codes")
        self.assertRegex(self.flat(stops), r"(?i)save.{0,100}conflict.{0,100}git apply --check")
        self.assertIn("`contract-checkpoint-stops → ## Stop classes`", helper)
        stop_line = next(line for line in stops.splitlines() if line.startswith("| stop |"))
        patch_line = next(line for line in helper.splitlines() if '"Checkpoint patch failed twice;' in line)
        self.assertEqual(hashlib.sha256(stop_line.encode()).hexdigest(), "242544d86bcb948ed48f164c58173e908792f509b00e4a280a30486a5ca2f7d1")
        self.assertEqual(hashlib.sha256(patch_line.encode()).hexdigest(), "5907aea792d6996d1275e12da2c8746bd2181eb864de67dfccca71f450876dcc")


class ControllerDeliveryTests(unittest.TestCase):
    """Operating instructions and private journal defaults for delivered checkouts."""

    JOURNAL_PATTERNS = (
        ".ai/tasks/*/*/checkpoints/",
        ".ai/context/finalization/*/snapshot/task/checkpoints/",
    )

    def assert_private_paths(self, fixture: ProjectFixture, *, knowledge_ignored: bool = False) -> None:
        private = (
            ".ai/tasks/todo/task-example/checkpoints/reports/event.md",
            ".ai/tasks/completed/task-example/checkpoints/attempts/attempt.json",
            ".ai/context/finalization/example/snapshot/task/checkpoints/reports/event.md",
        )
        public = (
            ".ai/tasks/todo/task-example/description.md",
            ".ai/context/finalization/example/journal.json",
            ".ai/context/finalization/example/snapshot/task/state.md",
        )
        for relative in private + public:
            write(fixture.work / relative, "Fixture evidence.\n")
            result = subprocess.run([GIT, "check-ignore", "--no-index", "--", relative],
                                    cwd=fixture.work, env=fixture.env, capture_output=True,
                                    check=False, timeout=10)
            with self.subTest(path=relative):
                self.assertEqual(result.returncode, 0 if relative in private or knowledge_ignored else 1,
                                 result.stderr.decode())

    def test_source_ignore_patterns_keep_only_checkpoint_evidence_private(self) -> None:
        contents = (SOURCE / ".gitignore").read_text(encoding="utf-8")
        for pattern in self.JOURNAL_PATTERNS:
            with self.subTest(pattern=pattern):
                self.assertEqual(contents.splitlines().count("/" + pattern), 1)
        with tempfile.TemporaryDirectory(prefix="controller-delivery-ignore-") as temporary:
            fixture = ProjectFixture(Path(temporary))
            write(fixture.work / ".gitignore", contents)
            self.assert_private_paths(fixture)

    def test_setup_installs_private_defaults_for_new_and_tracked_knowledge_projects(self) -> None:
        source = (SOURCE / "scripts/setup-new-project.sh").read_text(encoding="utf-8")
        entries = re.search(r"(?m)^GITIGNORE_ENTRIES=\(\n(.*?)^\)", source, re.S)
        self.assertIsNotNone(entries)
        for pattern in self.JOURNAL_PATTERNS:
            with self.subTest(pattern=pattern):
                self.assertIn('"' + pattern + '"', entries.group(1))
        for tracked in (False, True):
            with self.subTest(tracked_knowledge=tracked):
                with tempfile.TemporaryDirectory(prefix="controller-delivery-setup-") as temporary:
                    fixture = ProjectFixture(Path(temporary), ignored=not tracked)
                    write(fixture.work / ".gitignore", "# Existing consumer policy\n")
                    environment = fixture.env | {
                        "ORCHESTRAIL_HOME": str(SOURCE),
                        "XDG_CONFIG_HOME": str(fixture.home / ".config"),
                        "XDG_STATE_HOME": str(fixture.home / ".local/state"),
                    }
                    for repetition in range(2):
                        result = subprocess.run(["/bin/bash", str(SOURCE / "scripts/setup-new-project.sh")],
                                                cwd=fixture.work, env=environment, input=b"\n",
                                                capture_output=True, check=False, timeout=30)
                        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                        lines = (fixture.work / ".gitignore").read_text(encoding="utf-8").splitlines()
                        self.assertEqual(lines.count(".ai/"), 0 if tracked else 1)
                        if tracked:
                            self.assertNotIn(b"appended to .gitignore: .ai/", result.stdout)
                        for pattern in self.JOURNAL_PATTERNS:
                            with self.subTest(repetition=repetition, pattern=pattern):
                                self.assertEqual(lines.count(pattern), int(tracked))
                    self.assert_private_paths(fixture, knowledge_ignored=not tracked)

    def test_operating_guides_explain_enable_disable_resume_and_private_evidence(self) -> None:
        for relative in ("docs/USAGE.md", "docs/SPEC-RUN-QUICKSTART.md"):
            contents = " ".join((SOURCE / relative).read_text(encoding="utf-8").split())
            with self.subTest(document=relative):
                for token in ("ORCHESTRAIL_CONTROLLER_STEP=on", "ORCHESTRAIL_CONTROLLER_STEP=off",
                              "<task>/checkpoints/", "reconcile"):
                    with self.subTest(token=token):
                        self.assertIn(token, contents)
                self.assertRegex(contents, r"/spec-run <[^>]+>")
        usage = (SOURCE / "docs/USAGE.md").read_text(encoding="utf-8")
        for pattern in self.JOURNAL_PATTERNS:
            with self.subTest(pattern=pattern):
                self.assertIn("`" + pattern + "`", usage)
        self.assertRegex(" ".join(usage.split()), r"(?i)tracked.{0,100}knowledge.{0,180}checkpoint")

    def test_usage_and_decision_record_state_measurement_limits(self) -> None:
        for relative in ("docs/USAGE.md", ".ai/adr/0035-task-015-deterministic-checkpoint-boundaries.md"):
            with self.subTest(document=relative):
                path = SOURCE / relative
                self.assertTrue(path.is_file(), relative)
                contents = " ".join(path.read_text(encoding="utf-8").split())
                self.assertRegex(contents, r"(?i)no token, cost or time saving.{0,45}(?:has|have) been measured")
                self.assertRegex(contents, r"(?i)comparisons belong to spec 012")

    def test_accepted_decision_indexes_contract_archival_and_declined_proposals(self) -> None:
        name = "0035-task-015-deterministic-checkpoint-boundaries.md"
        index = (SOURCE / ".ai/adr/index.md").read_text(encoding="utf-8")
        rows = [line for line in index.splitlines() if "(" + name + ")" in line]
        self.assertEqual(len(rows), 1)
        self.assertIn("Accepted", rows[0])
        path = SOURCE / ".ai/adr" / name
        self.assertTrue(path.is_file(), name)
        contents = " ".join(path.read_text(encoding="utf-8").split())
        self.assertIn("Accepted", contents)
        for token in ("journal", "message", "delta", "helper route", "snapshot",
                      "byte", "Checkpoint patch failed twice; reconcile current bytes before resuming."):
            with self.subTest(token=token):
                self.assertIn(token, contents)
        for proposal, reason in (("AUD-08-045", "compression"), ("AUD-08-046", "notes:")):
            with self.subTest(proposal=proposal):
                self.assertRegex(contents, proposal + r".{0,100}(?i:declined).{0,750}" + re.escape(reason))

    def test_script_catalog_and_runbook_publish_the_standalone_acceptance_command(self) -> None:
        catalog = (SOURCE / "scripts/README.md").read_text(encoding="utf-8")
        self.assertRegex(catalog, r"(?m)^\| `controller-step\.py` \|.*Python 3\.11.*\|$")
        self.assertRegex(catalog, r"(?m)^\| `check-controller-step\.py` \|.*\|$")
        for relative in ("scripts/README.md", ".ai/context/runbook.md"):
            with self.subTest(document=relative):
                self.assertIn("python3 -I scripts/check-controller-step.py",
                              (SOURCE / relative).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
