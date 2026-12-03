#!/usr/bin/env python3
"""Exercise controller checkpoints in disposable offline repositories.

Usage: python3 -I scripts/check-controller-step.py [unittest selectors].
Exit zero only when all selected checks pass. Fixture Git writes never touch the
source checkout; helper processes use isolated Python and a private HOME.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest


SOURCE = Path(__file__).resolve().parents[1]
ENGINE = SOURCE / "scripts/controller-step.py"
ARCHIVE = SOURCE / ".ai/tasks/completed/task-007-harness-git-rails"
PYTHON = sys.executable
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

    def __init__(self, root: Path, *, ignored: bool = False) -> None:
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
        self.git("init", "-q", "-b", "main")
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
