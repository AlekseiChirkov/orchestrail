#!/usr/bin/env python3
"""Check review preparation through its public CLI in disposable Git fixtures.

Run: python3 -I scripts/check-scoped-verification.py. Requires Python 3.11+
and Git; exits zero only when every unittest passes. Fixture processes use
isolated home and Git configuration and never write to the source checkout.
"""

from __future__ import annotations

import ast
import errno
import runpy
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


# Fixture projects must live under a physical path: the helpers refuse a symbolic link in it, and the
# default temporary root of some hosts is one.
os.environ['TMPDIR'] = os.path.realpath(tempfile.gettempdir())
tempfile.tempdir = None

SOURCE = Path(__file__).resolve().parents[1]


REAL_BASH = runpy.run_path(str(SOURCE / "scripts/fixture_interpreters.py"))["BASH"]


def host_accepts_non_utf8_names() -> bool:
    """Whether the host file system can create a file whose name is not valid UTF-8."""
    with tempfile.TemporaryDirectory(prefix="host-probe-") as directory:
        try:
            with open(os.fsencode(directory) + b"/raw-\xff", "wb"):
                pass
        except OSError as error:
            if error.errno != errno.EILSEQ:
                raise
            return False
    return True


def host_runs_unreadable_executables() -> bool:
    """Whether the host runs a copied shell that has execute permission but no read permission."""
    import shutil

    shell = REAL_BASH
    env = dict(os.environ, DYLD_LIBRARY_PATH=str(Path(shell).parent.parent / "lib"))
    with tempfile.TemporaryDirectory(prefix="host-probe-") as directory:
        copy = Path(directory) / "bash"
        shutil.copyfile(shell, copy)
        copy.chmod(0o700)
        # A missing interpreter dependency or broken copy is a fixture error.
        subprocess.run([str(copy), "-c", "true"], env=env, capture_output=True, check=True, timeout=20)
        copy.chmod(0o111)
        try:
            subprocess.run([str(copy), "-c", "true"], env=env, capture_output=True, check=True, timeout=20)
            return True
        except PermissionError:
            return False
HELPER = SOURCE / "scripts/scoped-verification.py"
TASK = Path(".ai/tasks/todo/task-01-demo")
DESCRIPTION = "T-01-alpha/description.md"
STATE = """spec_path: .ai/specs/01-demo.md
flow: full

## Phases
- discovery: complete
- execution: complete
- validation: not-started

## Solution Design
### Decision
Use f.
### Acceptance Criteria
- f returns 1
- b exists
### Invariants
- f is pure
### Off-limits
- no network

## Subtask Progress
T-01 | alpha | atomic-tests: green | atomic-execution: complete | atomic-validation: in-progress
  last_action: execution finalized
  target_files: src/a.py, tests/test_a.py
  blocker: none
  notes: tdd: red digest — AC-1 → test_f
T-02 | beta | atomic-tests: green | atomic-execution: complete | atomic-validation: not-started
  last_action: execution finalized
  target_files: src/b.py
  blocker: none
  notes:
"""
LEAF = "## Goal\nReview alpha.\n## Context\n\n## Acceptance Criteria\n- AC one\n- AC two\n- AC three\n"
FIX_DESCRIPTION = (
    "## Goal\nRepair the assigned issue.\n## Context\nUse the approved issue.\n"
    "## Scope\nPreserve unrelated behavior.\n## Steps\n- Correct the finding.\n"
    "## Acceptance Criteria\n- Resolve the assigned issue.\n## Test Plan\n- Verify the repaired behavior.\n"
)
RUNBOOK = """## Commands
test:      python3 -c "import sys; sys.exit(0)"
lint:      python3 -c "print('lint')"
typecheck: (none)
build:     false
reusable: test, lint
"""


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, ensure_ascii=False,
                       separators=(",", ":")) + "\n").encode()


def digest(value: bytes) -> str:
    return "sha256:" + hashlib.sha256(value).hexdigest()


def snapshot(root: Path) -> dict[str, tuple[str, bytes]]:
    """Snapshot directory types and bytes without following symbolic links."""
    result = {}
    for directory, dirs, files in os.walk(root, followlinks=False):
        for name in sorted(dirs + files):
            path = Path(directory) / name
            key = path.relative_to(root).as_posix()
            if path.is_symlink():
                result[key] = ("symlink", os.fsencode(os.readlink(path)))
            elif path.is_dir():
                result[key] = ("directory", b"")
            else:
                result[key] = ("file", path.read_bytes())
    return result


class PreparationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="scoped-verification-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        home = self.root / "home"
        home.mkdir()
        self.env = {key: value for key, value in os.environ.items()
                    if not key.startswith(("GIT_", "ORCHESTRAIL_"))}
        self.env.update(HOME=str(home), XDG_CONFIG_HOME=str(home / ".config"),
                        GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                        GIT_AUTHOR_NAME="Fixture", GIT_COMMITTER_NAME="Fixture",
                        GIT_AUTHOR_EMAIL="fixture@example.invalid",
                        GIT_COMMITTER_EMAIL="fixture@example.invalid",
                        ORCHESTRAIL_OUTPUT_CAPTURE="off",
                        PYTHONDONTWRITEBYTECODE="1")
        self.git("init", "--initial-branch=fixture")
        # Snapshot the complete repository without racing maintenance after a commit.
        self.git("config", "maintenance.auto", "false")
        self.git("config", "gc.auto", "0")
        files = {
            "src/a.py": "def f():\n    return 1\n", "src/b.py": "B = 1\n",
            "tests/test_a.py": "from src.a import f\n",
            ".gitignore": "/cache/\n/.ai/tasks/*/*/verification/\n",
            ".ai/context/runbook.md": RUNBOOK, ".ai/specs/01-demo.md": "# Demo\n",
            str(TASK / "state.md"): STATE,
            str(TASK / "plan.md"): "## Subtasks\n| ID | Name | Depends On | Type | Status |\n"
                "|---|---|---|---|---|\n| T-01 | alpha | — | leaf | done |\n"
                "| T-02 | beta | — | leaf | done |\n",
            str(TASK / DESCRIPTION): LEAF,
            str(TASK / "T-02-beta/description.md"): LEAF,
        }
        for path, content in files.items():
            self.write(path, content)
        self.git("add", "--", *files)
        self.git("commit", "-m", "test: establish fixture")
        self.base = self.git("rev-parse", "HEAD").strip()
        self.write("src/a.py", "def f():\n    return 2\n")
        self.git("add", "--", "src/a.py")
        self.git("commit", "-m", "test: change fixture result")
        self.head = self.git("rev-parse", "HEAD").strip()
        self.task = self.repo / TASK

    def write(self, path: str | Path, content: str) -> None:
        target = self.repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    def git(self, *args: str, cwd: Path | None = None) -> str:
        result = subprocess.run(["git", *args], cwd=cwd or self.repo, env=self.env,
                                capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def arguments(self, *, level: str = "leaf", step: str = "contract",
                  base: bool = True, listed: tuple[str, ...] = ("src/a.py", "tests/test_a.py"),
                  work: Path | None = None) -> list[str]:
        args = ["prepare", "--level", level, "--scope-key", "task" if level == "task" else "T-01",
                "--work", str(work or self.repo), "--task", str(self.task)]
        if level == "task":
            args += ["--step", step]
        else:
            args += ["--description", str(self.task / DESCRIPTION)]
        if base:
            args += ["--base", self.base]
        for path in listed:
            args += ["--listed", path]
        return args

    def invoke(self, args: list[str], *, status: int = 0, error: str | None = None,
               env: dict[str, str] | None = None) -> tuple[dict, bytes]:
        result = subprocess.run([sys.executable, "-I", str(HELPER), *args],
                                cwd=self.repo, env=self.env | (env or {}),
                                capture_output=True, timeout=20)
        self.assertEqual(result.returncode, status,
                         f"CLI status for {args[0]}: stdout={result.stdout!r}; stderr={result.stderr!r}")
        self.assertEqual(len(result.stdout.splitlines()), 1,
                         f"Expected one JSON result line; stderr={result.stderr!r}")
        try:
            body = json.loads(result.stdout)
        except (ValueError, UnicodeError) as exc:
            self.fail(f"CLI did not return JSON: {exc}: {result.stdout!r}")
        self.assertEqual(result.stdout, canonical(body))
        self.assertEqual(body["ok"], error is None)
        self.assertEqual(body["subcommand"], args[0])
        if error:
            self.assertEqual(body["error"], error)
            self.assertIsInstance(body["detail"], str)
            self.assertTrue(body["detail"])
        return body, result.stdout

    def prepare(self, **kwargs: object) -> dict:
        return self.invoke(self.arguments(**kwargs))[0]["preparation"]

    def assert_subject(self, prep: dict, entries: list[dict], *, base: str | None,
                       clean: bool, head: str | None = None) -> None:
        expected = {"base": base, "head": self.head if head is None else head,
                    "clean": clean, "entries": entries}
        self.assertEqual(prep["subject"], expected | {"subject_digest": digest(canonical(expected))})

    def entry(self, status: str, path: str, content: bytes | None = None) -> dict:
        return {"status": status, "path": path,
                "sha256": digest(content) if content is not None else None}

    def test_leaf_preparation_has_exact_contract_obligations_and_checks(self) -> None:
        prep = self.prepare()
        sources = [["task:" + DESCRIPTION, digest(LEAF.encode())]]
        for heading, body in (("Decision", "Use f.\n"), ("Invariants", "- f is pure\n"),
                              ("Off-limits", "- no network\n\n")):
            sources.append([f"task:state.md → ## Solution Design → ### {heading}",
                            digest((f"### {heading}\n" + body).encode())])
        self.assertEqual(prep["contract"], {"sources": sources,
                         "contract_digest": digest(canonical(sources)),
                         "task_contract_hash": None, "packet_digest": None})
        expected = []
        for index, text in enumerate(("- AC one", "- AC two", "- AC three"), 1):
            expected.append({"id": f"AC-{index}", "kind": "acceptance",
                             "source": "task:" + DESCRIPTION + " → ## Acceptance Criteria",
                             "text_sha256": digest(text.encode()), "unstructured": False})
        for ident, kind, heading, text in (("INV-1", "invariant", "Invariants", "- f is pure"),
                                         ("OFF-1", "off-limits", "Off-limits", "- no network")):
            expected.append({"id": ident, "kind": kind,
                             "source": f"task:state.md → ## Solution Design → ### {heading}",
                             "text_sha256": digest(text.encode()), "unstructured": False})
        self.assertEqual(prep["obligations"], expected)
        self.assertEqual(prep["checks"], {"defined": [{"check": "test", "reusable": True},
                         {"check": "lint", "reusable": True}], "undefined": ["typecheck"], "warnings": []})
        self.assertEqual(prep["atomic_tests"], "green")
        self.assertEqual((prep["schema_version"], prep["kind"], prep["level"], prep["step"], prep["scope_key"]),
                         (1, "review_preparation", "leaf", "check", "T-01"))

    def test_preparation_is_deterministic_self_digested_and_read_only(self) -> None:
        before = snapshot(self.repo)
        first, output = self.invoke(self.arguments())
        self.assertEqual(output, self.invoke(self.arguments())[1])
        prep = first["preparation"]
        digest_input = {key: value for key, value in prep.items() if key != "preparation_digest"}
        self.assertEqual(prep["preparation_digest"], digest(canonical(digest_input)[:-1]))
        self.assertEqual(prep["history_digest"], digest(canonical([])))
        self.assertEqual(prep["recheck"], {"prior": None, "minimum_scope": "full-leaf",
                         "reasons": ["no-prior-record"], "fix_diff": [], "open_findings": [],
                         "rereview": [], "carry_eligible": []})
        self.assertEqual(snapshot(self.repo), before)

        source = self.repo / "src/b.py"
        contents = source.read_bytes()
        source.unlink()
        source.write_bytes(contents)
        index = self.repo / ".git/index"
        index_digest = digest(index.read_bytes())
        self.assertEqual(output, self.invoke(self.arguments())[1])
        self.assertEqual(digest(index.read_bytes()), index_digest, "Read-only preparation refreshed Git's index")

    def test_contract_hashes_change_only_with_owned_source_bytes(self) -> None:
        original = self.prepare()["contract"]["contract_digest"]
        self.write(TASK / "state.md", STATE.replace("execution finalized", "new progress"))
        self.assertEqual(self.prepare()["contract"]["contract_digest"], original)
        self.write(TASK / DESCRIPTION, LEAF + "\nExtra text.\n")
        changed = self.prepare()["contract"]["contract_digest"]
        self.assertNotEqual(changed, original)
        self.write(TASK / "state.md", STATE.replace("- f is pure", "- f stays pure"))
        self.assertNotEqual(self.prepare()["contract"]["contract_digest"], changed)
        args = self.arguments() + ["--task-contract-hash", digest(b"contract"), "--packet-digest", digest(b"packet")]
        contract = self.invoke(args)[0]["preparation"]["contract"]
        self.assertEqual(contract["task_contract_hash"], digest(b"contract"))
        self.assertEqual(contract["packet_digest"], digest(b"packet"))

    def test_task_full_quick_and_review_have_level_specific_obligations(self) -> None:
        full = self.prepare(level="task")
        self.assertEqual([item["id"] for item in full["obligations"]], ["AC-1", "AC-2", "INV-1", "OFF-1"])
        self.assertEqual(full["contract"]["sources"][0], ["spec:.ai/specs/01-demo.md", digest(b"# Demo\n")])
        self.assertEqual(full["recheck"]["minimum_scope"], "full-task")
        self.assertIsNone(full["atomic_tests"])
        self.assertEqual(self.prepare(level="task", step="review")["obligations"], [])
        self.write(".ai/specs/01-demo.md", "# Changed demo\n")
        self.assertNotEqual(self.prepare(level="task")["contract"]["contract_digest"], full["contract"]["contract_digest"])
        quick = STATE.replace("flow: full", "flow: quick") + "\n## Contract (quick)\n### Acceptance Criteria\n- quick obligation\n### Invariants\nKeep purity.\n### Off-limits\n- no calls\n"
        self.write(TASK / "state.md", quick)
        prep = self.prepare(level="task")
        self.assertEqual([item["id"] for item in prep["obligations"]], ["AC-1", "INV-1", "OFF-1"])
        self.assertEqual(prep["obligations"][1]["text_sha256"], digest(b"Keep purity."))
        self.assertTrue(prep["obligations"][1]["unstructured"])
        self.assertEqual(len(prep["contract"]["sources"]), 4)
        self.assertIn("## Contract (quick)", prep["contract"]["sources"][1][0])

    def test_composite_starts_with_full_integration_scope(self) -> None:
        prep = self.prepare(level="composite")
        self.assertEqual(prep["step"], "integration")
        self.assertEqual(prep["recheck"]["minimum_scope"], "full-integration")
        self.assertEqual(prep["recheck"]["reasons"], ["merged-result"])
        self.assertIsNone(prep["atomic_tests"])

    def test_legacy_leaf_without_tdd_field_remains_readable(self) -> None:
        self.write(TASK / "state.md", STATE.replace(" | atomic-tests: green", ""))
        self.assertEqual(self.prepare()["atomic_tests"], "absent")

    def test_changed_and_listed_paths_merge_and_exclude_task_files(self) -> None:
        self.write("src/c.py", "C = 1\n")
        self.write(TASK / "state.md", STATE + "\nProgress.\n")
        entries = [self.entry("M", "src/a.py", b"def f():\n    return 2\n"),
                   self.entry("listed", "src/b.py", b"B = 1\n"), self.entry("A", "src/c.py", b"C = 1\n")]
        self.assert_subject(self.prepare(listed=("src/b.py",)), entries, base=self.base, clean=False)
        self.assert_subject(self.prepare(base=False, listed=("src/b.py",)), entries[1:2], base=None, clean=False)

    def test_clean_subject_and_empty_list_ignore_task_and_cache_changes(self) -> None:
        self.write("cache/ignored", "ignored\n")
        self.write(TASK / "state.md", STATE + "\nProgress.\n")
        self.assert_subject(self.prepare(base=False, listed=()), [], base=None, clean=True)
        entries = [self.entry("M", "src/a.py", b"def f():\n    return 2\n"),
                   self.entry("listed", "tests/test_a.py", b"from src.a import f\n")]
        self.assert_subject(self.prepare(), entries, base=self.base, clean=True)

    def test_subject_matches_git_when_user_configuration_ignores_a_file(self) -> None:
        user_config = self.root / "user" / "gitconfig"
        user_config.parent.mkdir()
        excludes = self.root / "user" / "exclude"
        excludes.write_text("globally-ignored.py\n")
        self.env["GIT_CONFIG_GLOBAL"] = str(user_config)
        self.git("config", "--global", "core.excludesFile", str(excludes))
        self.write("globally-ignored.py", "VALUE = 1\n")
        self.assertEqual(self.git("ls-files", "--others", "--exclude-standard"), "")
        self.assertEqual(self.git("status", "--porcelain=v1", "--untracked-files=all"), "")
        with self.subTest(base=False):
            self.assert_subject(self.prepare(base=False, listed=()), [], base=None, clean=True)
        with self.subTest(base=True):
            entries = [self.entry("M", "src/a.py", b"def f():\n    return 2\n")]
            self.assert_subject(self.prepare(listed=()), entries, base=self.base, clean=True)

    def test_unborn_repository_has_null_head_and_empty_manifest(self) -> None:
        work = self.root / "unborn"
        work.mkdir()
        self.git("init", "--initial-branch=fixture", cwd=work)
        subject = {"base": None, "head": None, "clean": True, "entries": []}
        prep = self.prepare(work=work, base=False, listed=())
        self.assertEqual(prep["subject"], subject | {"subject_digest": digest(canonical(subject))})

    def test_missing_deleted_type_changed_and_symlink_paths_have_exact_digests(self) -> None:
        (self.repo / "src/b.py").unlink()
        (self.repo / "tests/test_a.py").unlink()
        (self.repo / "tests/test_a.py").symlink_to("../src/a.py")
        (self.repo / "src/broken.py").symlink_to("missing.py")
        entries = [self.entry("M", "src/a.py", b"def f():\n    return 2\n"),
                   self.entry("D", "src/b.py"), self.entry("A", "src/broken.py", b"missing.py"),
                   self.entry("listed", "src/missing.py"), self.entry("T", "tests/test_a.py", b"../src/a.py")]
        self.assert_subject(self.prepare(listed=("src/missing.py", "src/b.py", "tests/test_a.py")),
                            entries, base=self.base, clean=False)

    def test_manifest_records_file_directory_replacements_at_each_path(self) -> None:
        self.write("file-before", "old file\n")
        self.write("directory-before/child", "old child\n")
        self.git("add", "--", "file-before", "directory-before/child")
        self.git("commit", "-m", "test: establish replacement paths")
        self.head = self.git("rev-parse", "HEAD").strip()
        self.base = self.head

        (self.repo / "file-before").unlink()
        self.write("file-before/new-child", "new child\n")
        (self.repo / "directory-before/child").unlink()
        (self.repo / "directory-before").rmdir()
        self.write("directory-before", "new file\n")

        entries = [self.entry("A", "directory-before", b"new file\n"),
                   self.entry("D", "directory-before/child"),
                   self.entry("D", "file-before"),
                   self.entry("A", "file-before/new-child", b"new child\n")]
        for listed in ((), ("file-before", "directory-before/child")):
            with self.subTest(listed=listed):
                self.assert_subject(self.prepare(listed=listed), entries, base=self.base, clean=False)

    def test_index_deletion_hashes_ignored_bytes_that_remain_in_the_worktree(self) -> None:
        self.write("cache/retained", "tracked before removal\n")
        self.git("add", "-f", "--", "cache/retained")
        self.git("commit", "-m", "test: establish ignored tracked content")
        self.head = self.git("rev-parse", "HEAD").strip()
        self.base = self.head
        self.write("cache/retained", "current ignored bytes\n")
        self.git("rm", "--cached", "--", "cache/retained")

        self.assertEqual(self.git("ls-files", "--others", "--exclude-standard"), "")
        entries = [self.entry("D", "cache/retained", b"current ignored bytes\n")]
        self.assert_subject(self.prepare(listed=()), entries, base=self.base, clean=False)

    def test_manifest_hashes_a_directory_symlink_as_link_text(self) -> None:
        (self.repo / "source-link").symlink_to("src", target_is_directory=True)
        entries = [self.entry("listed", "source-link", b"src")]
        self.assert_subject(self.prepare(base=False, listed=("source-link",)), entries,
                            base=None, clean=False)

    def test_absolute_duplicate_and_service_paths_use_top_level_names(self) -> None:
        self.write("svc/x.py", "X = 1\n")
        self.write(TASK / "T-02-beta/description.md", LEAF.replace("## Context\n", "## Context\nworking_dir: ../../../../../svc\n"))
        self.write(TASK / "state.md", STATE.replace("target_files: src/b.py", "target_files: x.py"))
        prep = self.prepare(level="task", listed=(str(self.repo / "src/a.py"), str(self.repo / "svc/x.py"), "src/a.py"))
        self.assertEqual([item["path"] for item in prep["subject"]["entries"]], ["src/a.py", "svc/x.py"])
        prep = self.prepare(work=self.repo / "svc", base=False, listed=("x.py",))
        self.assertEqual(prep["subject"]["entries"], [self.entry("listed", "svc/x.py", b"X = 1\n")])

    def test_escaping_lexical_and_symlink_paths_are_refused(self) -> None:
        outside = self.root / "outside"
        outside.mkdir()
        (outside / "file.py").write_text("outside\n")
        (self.repo / "escape").symlink_to(outside, target_is_directory=True)
        (self.repo / "escape-file").symlink_to(outside / "missing.py")
        for path in ("../outside/file.py", str(outside / "missing.py"), "escape/file.py", "escape-file"):
            with self.subTest(path=path):
                before = snapshot(self.repo)
                self.invoke(self.arguments(listed=(path,)), status=2, error="path-invalid")
                self.assertEqual(snapshot(self.repo), before)

    def test_parent_navigation_cannot_rebind_a_path_after_a_symlink(self) -> None:
        self.write(".git/info/exclude", "/escape\n/src/jump\n")
        outside = self.root / "outside"
        (outside / "child").mkdir(parents=True)
        (outside / "a.py").write_text("OUTSIDE = 1\n")
        self.write("src/deeper/a.py", "DEEPER = 1\n")
        (self.repo / "src/deeper/child").mkdir()
        (self.repo / "escape").symlink_to(outside / "child", target_is_directory=True)
        (self.repo / "src/jump").symlink_to("deeper/child", target_is_directory=True)
        for path in ("escape/../a.py", "src/jump/../a.py"):
            with self.subTest(path=path):
                self.invoke(self.arguments(base=False, listed=(path,)), status=2, error="path-invalid")

    def test_description_parent_navigation_checks_the_supplied_path(self) -> None:
        outside = self.root / "outside-description"
        (outside / "child").mkdir(parents=True)
        (outside / "description.md").write_text(LEAF + "\nOutside.\n")
        leaf = (self.task / DESCRIPTION).parent
        (leaf / "jump").symlink_to(outside / "child", target_is_directory=True)
        args = self.arguments(base=False, listed=())
        args[args.index("--description") + 1] = str(leaf / "jump/../description.md")
        self.invoke(args, status=2, error="path-invalid")

    def test_parent_navigation_requires_a_real_directory_before_each_parent_step(self) -> None:
        leaf = (self.task / DESCRIPTION).parent
        for parent in (self.repo, self.task, leaf, self.repo / ".ai"):
            (parent / "blocker").write_text("not a directory\n")
        invalid_paths = {
            "--work": str(self.repo / "blocker/.."),
            "--task": str(self.task / "blocker/.."),
            "--description": str(leaf / "blocker/../description.md"),
            "--ai-dir": str(self.repo / ".ai/blocker/.."),
            "--listed": "blocker/../src/a.py",
        }
        for option, supplied in invalid_paths.items():
            with self.subTest(option=option):
                args = self.arguments(base=False, listed=())
                if option in args:
                    args[args.index(option) + 1] = supplied
                else:
                    args.extend([option, supplied])
                self.invoke(args, status=2, error="path-invalid")
        self.invoke(self.arguments(base=False, listed=("missing/../src/a.py",)),
                    status=2, error="path-invalid")
        subject = self.prepare(base=False, listed=("src/../src/a.py",))
        self.assertEqual([entry["path"] for entry in subject["subject"]["entries"]], ["src/a.py"])

    def test_nested_and_foreign_linked_repositories_are_refused(self) -> None:
        nested = self.repo / "nested"
        nested.mkdir()
        self.git("init", "--initial-branch=fixture", cwd=nested)
        self.git("worktree", "add", "--detach", str(self.repo / "linked"), self.head)
        for path in ("nested/missing.py", "linked/src/a.py"):
            with self.subTest(path=path):
                self.invoke(self.arguments(base=False, listed=(path,)), status=2, error="path-invalid")

    def test_linked_worktree_excludes_its_copy_of_external_task(self) -> None:
        work = self.root / "worktree"
        self.git("worktree", "add", "--detach", str(work), self.head)
        (work / TASK / "state.md").write_text(STATE + "\nLocal progress.\n")
        prep = self.prepare(work=work, base=False, listed=())
        self.assert_subject(prep, [], base=None, clean=True)

    def test_runbook_first_values_placeholders_and_reuse_warnings(self) -> None:
        self.write(".ai/context/runbook.md", "## Commands\ntest: <configure>\ntest: false\nlint: \ntypecheck: true\nreusable: test, typecheck, nonsense, test, , mystery\nreusable: lint\nbuild: false\n")
        self.assertEqual(self.prepare()["checks"], {"defined": [{"check": "typecheck", "reusable": True}],
                         "undefined": ["test", "lint"], "warnings": ["reusable-unknown:mystery", "reusable-unknown:nonsense"]})

    def test_missing_runbook_and_acceptance_sections_warn_without_writes(self) -> None:
        (self.repo / ".ai/context/runbook.md").unlink()
        self.write(TASK / DESCRIPTION, "## Goal\nNo acceptance section.\n")
        prep = self.prepare()
        self.assertEqual(prep["checks"]["defined"], [])
        self.assertEqual(prep["checks"]["undefined"], ["test", "lint", "typecheck"])
        self.assertIn("runbook-missing", prep["checks"]["warnings"])
        self.assertIn("no-acceptance-criteria", prep["checks"]["warnings"])
        self.assertEqual(prep["checks"]["warnings"], sorted(prep["checks"]["warnings"]))

    def test_missing_contract_section_has_null_source_and_warning(self) -> None:
        self.write(TASK / "state.md", STATE.replace("### Invariants\n- f is pure\n", ""))
        prep = self.prepare()
        label = "task:state.md → ## Solution Design → ### Invariants"
        self.assertIn([label, None], prep["contract"]["sources"])
        self.assertIn("section-absent:" + label, prep["checks"]["warnings"])
        self.assertNotIn("INV-1", [item["id"] for item in prep["obligations"]])

    def test_fences_nested_items_and_whitespace_preserve_obligation_boundaries(self) -> None:
        self.write(TASK / DESCRIPTION, "## Goal\nDemo\n```markdown\n## Acceptance Criteria\n- ignored\n```\n~~~\n## Acceptance Criteria\n- ignored too\n~~~\n## Acceptance Criteria\n- [ ] first  \n  continuation\t\n  - nested\n\n* second\n+ third\n4. fourth\n5) fifth\n## Other\n- excluded\n")
        items = self.prepare()["obligations"][:5]
        expected = [b"- [ ] first\n  continuation\n  - nested", b"* second", b"+ third", b"4. fourth", b"5) fifth"]
        self.assertEqual([item["text_sha256"] for item in items], [digest(text) for text in expected])
        self.assertEqual([item["id"] for item in items], [f"AC-{i}" for i in range(1, 6)])

    def test_duplicate_required_headings_are_ambiguous(self) -> None:
        self.write(TASK / DESCRIPTION, LEAF + "\n## Acceptance Criteria\n- duplicate\n")
        self.invoke(self.arguments(), status=2, error="contract-ambiguous")
        self.write(TASK / DESCRIPTION, LEAF)
        self.write(TASK / "state.md", STATE.replace("### Invariants", "### Decision\nOther.\n### Invariants"))
        self.invoke(self.arguments(), status=2, error="contract-ambiguous")

    def test_invalid_cli_combinations_return_usage_without_stores(self) -> None:
        variants = [self.arguments() + ["--step", "contract"],
                    ["prepare", "--level", "leaf"],
                    ["prepare", "--level", "task", "--scope-key", "task", "--task", str(self.task), "--work", str(self.repo)],
                    self.arguments() + ["--unknown"],
                    self.arguments() + ["--scope-key", "../escape"],
                    self.arguments(level="task") + ["--scope-key", "T-01"]]
        for args in variants:
            with self.subTest(args=args):
                before = snapshot(self.repo)
                self.invoke(args, status=2, error="usage")
                self.assertEqual(snapshot(self.repo), before)

    def test_invalid_base_and_missing_state_are_structured_failures(self) -> None:
        self.invoke(self.arguments() + ["--base", "does-not-exist"], status=2, error="base-invalid")
        (self.task / "state.md").unlink()
        self.invoke(self.arguments(), status=2, error="state-unreadable")

    def test_disabled_subcommands_do_nothing_and_version_still_works(self) -> None:
        commands = [self.arguments(), ["run", "--check", "test", "--work", str(self.repo), "--task", str(self.task)],
                    ["record", "--draft", str(self.task / "draft.json"), *self.arguments()[1:]]]
        for switch in ("off", "false", "ON"):
            for args in commands:
                with self.subTest(switch=switch, command=args[0]):
                    before = snapshot(self.repo)
                    self.invoke(args, status=4, error="disabled", env={"ORCHESTRAIL_SCOPED_VERIFICATION": switch})
                    self.assertEqual(snapshot(self.repo), before)
        version, _ = self.invoke(["version"], env={"ORCHESTRAIL_SCOPED_VERIFICATION": "off"})
        self.assertEqual(version, {"ok": True, "subcommand": "version", "schema_version": 1})
        for switch in ("", "on"):
            self.invoke(self.arguments(), env={"ORCHESTRAIL_SCOPED_VERIFICATION": switch})

    def test_non_repository_work_returns_unavailable_without_writes(self) -> None:
        before = snapshot(self.root)
        self.invoke(self.arguments(work=self.root), status=4, error="not-a-repository")
        self.assertEqual(snapshot(self.root), before)

    def test_runtime_version_interface_rejects_older_python(self) -> None:
        self.assertTrue(HELPER.is_file(), "review preparation helper is missing")
        driver = """import importlib.util, json, sys
spec = importlib.util.spec_from_file_location('verification', sys.argv[1])
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)
assert module.version_supported((3, 10, 0)) is False
assert module.version_supported((3, 11, 0)) is True
raise SystemExit(module.main(['version'], version_info=(3, 10, 0)))
"""
        result = subprocess.run([sys.executable, "-I", "-B", "-c", driver, str(HELPER)],
                                cwd=self.repo, env=self.env, capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 4, result.stderr)
        body = json.loads(result.stdout)
        self.assertEqual(result.stdout, canonical(body))
        self.assertFalse(body["ok"])
        self.assertEqual(body["error"], "runtime-unavailable")
        self.assertTrue(body["detail"])

    def test_entry_point_uses_syntax_accepted_by_python_that_supports_isolated_mode(self) -> None:
        try:
            syntax = ast.parse(HELPER.read_text(), feature_version=(3, 4))
        except SyntaxError as exc:
            self.fail(f"The runtime check cannot be reached with legacy Python syntax: {exc}")
        for node in ast.walk(syntax):
            if isinstance(node, ast.ImportFrom) and node.module == "__future__":
                self.assertNotIn("annotations", {alias.name for alias in node.names})

    def test_old_runtime_reports_before_loading_the_engine(self) -> None:
        driver = """import builtins, sys
launcher = sys.argv[1]
with open(launcher, "rb") as source:
    entry_code = compile(source.read(), launcher, "exec")
original_import = builtins.__import__
def limited_import(name, *args, **kwargs):
    if name in {"dataclasses", "typing"}:
        raise ImportError("This module is unavailable on the simulated legacy runtime: " + name)
    return original_import(name, *args, **kwargs)
sys.version_info = (3, 4, 10)
sys.argv = [launcher, "version"]
builtins.__import__ = limited_import
exec(entry_code, {"__file__": launcher, "__name__": "__main__"})
"""
        result = subprocess.run([sys.executable, "-I", "-B", "-c", driver, str(HELPER)],
                                cwd=self.repo, env=self.env, capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 4, result.stderr)
        body = json.loads(result.stdout)
        self.assertEqual(result.stdout, canonical(body))
        self.assertEqual((body["ok"], body["subcommand"], body["error"]),
                         (False, "version", "runtime-unavailable"))

    def test_helper_has_no_network_imports_or_model_launches(self) -> None:
        self.assertTrue(HELPER.is_file(), "review preparation helper is missing")
        engine = HELPER.with_name("scoped_verification_engine.py")
        forbidden = {"socket", "http", "urllib", "ssl", "ftplib", "smtplib", "asyncio"}
        for source in (HELPER, engine):
            with self.subTest(source=source.name):
                self.assertTrue(source.is_file(), "verification source is missing")
                self.assert_read_only_imports(ast.parse(source.read_text()), forbidden)

    def assert_read_only_imports(self, tree: ast.AST, forbidden: set[str]) -> None:
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                self.assertFalse(forbidden & {alias.name.split(".")[0] for alias in node.names})
            if isinstance(node, ast.ImportFrom):
                self.assertNotIn((node.module or "").split(".")[0], forbidden)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if isinstance(node.func.value, ast.Name) and node.func.value.id == "subprocess":
                    literals = {child.value for child in ast.walk(node) if isinstance(child, ast.Constant) and isinstance(child.value, str)}
                    self.assertFalse(literals & {"claude", "codex", "windsurf"})


class CheckRunTests(unittest.TestCase):
    """Exercise execution and receipt reuse through the public process boundary."""

    setUp = PreparationTests.setUp
    write = PreparationTests.write
    git = PreparationTests.git
    arguments = PreparationTests.arguments
    invoke = PreparationTests.invoke
    prepare = PreparationTests.prepare

    def command(self, value: str, *, reusable: str = "test") -> None:
        self.write(".ai/context/runbook.md",
                   f"## Commands\ntest: {value}\nlint: (none)\ntypecheck: (none)\n"
                   f"build: printf forbidden > cache/build\nreusable: {reusable}\n")
        (self.repo / "cache").mkdir(exist_ok=True)

    def run_args(self, *, check: str = "test", reuse: bool = True,
                 work: Path | None = None, task: Path | None = None) -> list[str]:
        return ["run", "--check", check, "--task", str(task or self.task),
                "--work", str(work or self.repo)] + (["--reuse"] if reuse else [])

    def run_check(self, **kwargs: object) -> tuple[dict, dict]:
        body, _ = self.invoke(self.run_args(**kwargs))
        self.assertEqual(set(body), {"ok", "subcommand", "check", "action", "receipt_id",
                         "receipt_path", "command_status", "evidence", "reusable", "not_reusable_reasons",
                         "reuse_refused", "stdout_path", "stderr_path", "output_reference"})
        path = Path(body["receipt_path"])
        receipt = json.loads(path.read_bytes())
        self.assertEqual(set(receipt), {"schema_version", "kind", "check", "command", "inputs",
                         "inputs_after", "command_status", "output", "reusable", "not_reusable_reasons",
                         "created_at", "nonce", "receipt_id"})
        self.assertEqual((receipt["schema_version"], receipt["kind"]), (1, "check_receipt"))
        self.assertEqual(body["check"], receipt["check"])
        self.assertRegex(receipt["nonce"], r"^[0-9a-f]{16}$")
        self.assertRegex(receipt["created_at"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertEqual(path.read_bytes(), canonical(receipt))
        unsigned = {key: value for key, value in receipt.items() if key != "receipt_id"}
        self.assertEqual(receipt["receipt_id"], digest(canonical(unsigned)[:-1]))
        self.assertEqual(body["receipt_id"], receipt["receipt_id"])
        self.assertEqual(path, self.store / "receipts" /
                         receipt["inputs"]["inputs_digest"].removeprefix("sha256:") /
                         (receipt["receipt_id"].removeprefix("sha256:") + ".json"))
        self.assertEqual(body["command_status"], receipt["command_status"])
        self.assertEqual(body["reusable"], receipt["reusable"])
        self.assertEqual(body["not_reusable_reasons"], receipt["not_reusable_reasons"])
        self.assertEqual(body["reuse_refused"], sorted(body["reuse_refused"]))
        self.assertEqual(receipt["not_reusable_reasons"], sorted(receipt["not_reusable_reasons"]))
        return body, receipt

    @property
    def store(self) -> Path:
        return self.repo / ".git/orchestrail-verification"

    def seed_review(self, *receipts: dict, task: Path | None = None) -> Path:
        """Publish a complete, self-digested specimen pending the record command."""
        prep = self.prepare()
        failures = [item for item in receipts if item["command_status"].get("code") != 0]
        record = {
            "schema_version": 1, "kind": "review_record", "level": "leaf", "step": "check",
            "scope_key": "T-01", "seq": 1, "preparation_digest": prep["preparation_digest"],
            "tier": "standard", "scope": "full-leaf",
            "minimum_scope": prep["recheck"]["minimum_scope"],
            "expansion_reasons": prep["recheck"]["reasons"],
            "subject": prep["subject"], "contract": prep["contract"], "recheck": prep["recheck"],
            "obligations": [{"id": item["id"], "kind": item["kind"],
                             "text_sha256": item["text_sha256"], "state": "verified",
                             "method": ["inspection"], "evidence_paths": [], "risks": [],
                             "note": "Inspected the acceptance contract and fixture source."}
                            for item in prep["obligations"]],
            "checks": [{"check": item["check"], "receipt_id": item["receipt_id"],
                        "command_status": item["command_status"], "evidence": "usable",
                        "action": "executed"} for item in receipts],
            "reviewed_paths": sorted(item["path"] for item in prep["subject"]["entries"]),
            "interface_impact": [], "tdd_audit": {"atomic_tests": "green", "outcome": "performed"},
            "findings": [{"id": f"T-01/F{index}", "severity": "important",
                          "title": "The check failed", "obligations": [], "locations": [],
                          "evidence": ["Observed the check receipt."], "status": "open",
                          "same_as": None, "check": item["check"], "decision": None}
                         for index, item in enumerate(failures, 1)],
            "outcomes": [], "verdict": "NEEDS WORK" if failures else "DONE",
            "created_at": "2026-12-07T00:00:00Z",
        }
        record["record_digest"] = digest(canonical(record)[:-1])
        path = (task or self.task) / "verification/reviews/T-01/1.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(canonical(record))
        return path

    def replace_receipt(self, body: dict, receipt: dict) -> Path:
        """Create a self-digested adversarial specimen, retaining the input bucket."""
        receipt = dict(receipt)
        receipt.pop("receipt_id", None)
        receipt["receipt_id"] = digest(canonical(receipt)[:-1])
        original = Path(body["receipt_path"])
        original.unlink()
        path = original.with_name(receipt["receipt_id"].removeprefix("sha256:") + ".json")
        path.write_bytes(canonical(receipt))
        return path

    def tree_rows(self) -> list[list]:
        """Independent regular-file oracle for the exact effective-tree fixtures."""
        result = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                                cwd=self.repo, env=self.env, capture_output=True, check=True)
        rows = []
        for raw in sorted(set(result.stdout.split(b"\0")) - {b""}):
            name = raw.decode("utf-8")
            if name == str(TASK) or name.startswith(str(TASK) + "/"):
                continue
            path = self.repo / name
            if path.is_symlink():
                rows.append([name, "symlink", False, digest(os.fsencode(os.readlink(path)))])
            elif path.exists():
                rows.append([name, "file", bool(path.stat().st_mode & 0o111), digest(path.read_bytes())])
            else:
                rows.append([name, "deleted", False, None])
        return rows

    def capture_home(self, wrapper: str | None = None) -> Path:
        home = self.root / "capture-home"
        scripts = home / "scripts"
        scripts.mkdir(parents=True, exist_ok=True)
        for name in ("capture-output.sh", "capture-output.py"):
            (scripts / name).write_bytes((SOURCE / "scripts" / name).read_bytes())
        if wrapper is not None:
            (scripts / "real-capture-output.sh").write_bytes((scripts / "capture-output.sh").read_bytes())
            (scripts / "capture-output.sh").write_text(wrapper, encoding="utf-8")
        self.env.pop("ORCHESTRAIL_OUTPUT_CAPTURE", None)
        self.env["ORCHESTRAIL_HOME"] = str(home)
        return home

    def test_direct_result_is_canonical_private_and_preserves_nonzero_exit(self) -> None:
        self.command("printf 'out café'; printf 'err payload' >&2; exit 3")
        self.env["FIXTURE_PRIVATE_VALUE"] = "private-environment-sentinel"
        before = snapshot(self.repo)
        body, receipt = self.run_check()
        self.assertEqual(body["action"], "executed")
        self.assertEqual(body["command_status"], {"kind": "exit", "code": 3})
        self.assertEqual(body["evidence"], "usable")
        self.assertTrue(body["reusable"])
        self.assertEqual(body["reuse_refused"], ["no-receipt"])
        self.assertEqual(receipt["output"]["mode"], "direct")
        self.assertEqual(receipt["output"]["capture_status"], "complete")
        self.assertEqual(receipt["output"]["fallback"], "disabled")
        self.assertIsNone(body["output_reference"])
        self.assertNotIn(b"out caf", canonical(body))
        self.assertNotIn(b"err payload", canonical(body))
        self.assertNotIn(b"private-environment-sentinel", canonical(receipt))
        self.assertIn("café".encode(), Path(body["receipt_path"]).read_bytes())
        for stream, data in (("stdout", "out café".encode()), ("stderr", b"err payload")):
            path = Path(body[stream + "_path"])
            self.assertEqual(path, self.store / "outputs" / digest(data).removeprefix("sha256:"))
            self.assertEqual(path.read_bytes(), data)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(receipt["output"][stream], {"sha256": digest(data), "bytes": len(data)})
        self.assertEqual(Path(body["receipt_path"]).stat().st_mode & 0o777, 0o600)
        after = snapshot(self.repo)
        for path, value in before.items():
            self.assertEqual(after[path], value, path)
        self.assertTrue(all(path.startswith(".git/orchestrail-verification/") or
                            path == ".git/orchestrail-verification" for path in after.keys() - before.keys()))
        for path in self.store.rglob("*"):
            if path.is_dir():
                self.assertEqual(path.stat().st_mode & 0o777, 0o700)

    def test_effective_inputs_hash_exact_tree_environment_command_and_worktree(self) -> None:
        import platform
        import shutil
        self.command("true")
        self.write("src/café.py", "VALUE = 3\n")
        (self.repo / "src/a.py").chmod(0o755)
        (self.repo / "src/b.py").unlink()
        (self.repo / "src/link.py").symlink_to("a.py")
        self.write("cache/ignored", "ignored\n")
        self.write(TASK / "local-progress", "excluded\n")
        self.env.update(PWD="ignored-pwd", OLDPWD="ignored-oldpwd", SHLVL="77", _="ignored-last")
        expected_tree = digest(canonical(self.tree_rows()))
        _, receipt = self.run_check()
        bash = Path(shutil.which("bash", path=self.env["PATH"])).resolve()
        self.assertEqual(receipt["command"], {"argv": ["bash", "-c", "true"],
                         "argv0_path": str(bash), "argv0_sha256": digest(bash.read_bytes()), "cwd": "."})
        inputs = receipt["inputs"]
        self.assertEqual(inputs["tree_digest"], expected_tree)
        self.assertEqual(receipt["inputs_after"], {"tree_digest": expected_tree})
        env_bytes = b"".join(os.fsencode(key) + b"=" + os.fsencode(value) + b"\0"
                             for key, value in sorted(self.env.items())
                             if key not in {"PWD", "OLDPWD", "SHLVL", "_"})
        self.assertEqual(inputs["environment_digest"], digest(env_bytes))
        self.assertEqual(inputs["worktree_id"], digest(str(self.repo.resolve()).encode()))
        self.assertEqual(inputs["platform"], {"system": platform.system(), "release": platform.release(),
                                             "machine": platform.machine()})
        self.assertRegex(inputs["inputs_digest"], r"^sha256:[0-9a-f]{64}$")

    def test_only_a_verified_same_task_reference_enables_reuse(self) -> None:
        self.command("printf x >> cache/launches")
        first, receipt = self.run_check()
        second, _ = self.run_check()
        self.assertEqual(second["action"], "executed")
        self.assertIn("not-referenced", second["reuse_refused"])
        self.assertNotEqual(first["receipt_id"], second["receipt_id"])
        original = Path(first["receipt_path"]).read_bytes()
        self.seed_review(receipt)
        reused, _ = self.run_check()
        self.assertEqual((reused["action"], reused["receipt_id"], reused["reuse_refused"]),
                         ("reused", first["receipt_id"], []))
        self.assertEqual((self.repo / "cache/launches").read_bytes(), b"xx")
        self.assertEqual(Path(first["receipt_path"]).read_bytes(), original)

    def test_untrusted_review_records_do_not_authorize_reuse(self) -> None:
        self.command("printf x >> cache/launches")
        _, receipt = self.run_check()
        record = self.seed_review(receipt)
        raw = record.read_bytes()
        record.write_bytes(raw.replace(b'"tier":"standard"', b'"tier":"economy"'))
        body, _ = self.run_check()
        self.assertEqual(body["action"], "executed")
        self.assertIn("not-referenced", body["reuse_refused"])
        record.unlink()
        target = self.root / "external-record.json"
        target.write_bytes(raw)
        record.symlink_to(target)
        body, _ = self.run_check()
        self.assertEqual(body["action"], "executed")
        self.assertIn("not-referenced", body["reuse_refused"])
        record.unlink()
        self.seed_review(receipt, task=self.root / "different-task")
        body, _ = self.run_check()
        self.assertEqual(body["action"], "executed")
        self.assertIn("not-referenced", body["reuse_refused"])

    def test_reuse_ignores_task_progress_ignored_files_and_shell_bookkeeping(self) -> None:
        self.command("printf x >> cache/launches")
        first, receipt = self.run_check()
        self.seed_review(receipt)
        self.write("cache/generated", "ignored\n")
        self.write(TASK / "state.md", STATE + "\nProgress only.\n")
        self.env.update(PWD="different", OLDPWD="different", SHLVL="99", _="different")
        body, _ = self.run_check()
        self.assertEqual((body["action"], body["receipt_id"]), ("reused", first["receipt_id"]))
        self.assertEqual((self.repo / "cache/launches").read_bytes(), b"x")

    def test_source_untracked_environment_command_and_mode_changes_invalidate_reuse(self) -> None:
        self.command("printf x >> cache/launches")
        _, receipt = self.run_check()
        self.seed_review(receipt)
        original = (self.repo / "src/b.py").read_bytes()
        for change in ("source", "untracked", "environment", "command", "executable"):
            with self.subTest(change=change):
                if change == "source":
                    self.write("src/b.py", "B = 2\n")
                elif change == "untracked":
                    self.write("src/new.py", "NEW = 1\n")
                elif change == "environment":
                    self.env["CHECK_VARIANT"] = "new"
                elif change == "command":
                    self.command("printf x >> cache/launches; true")
                else:
                    (self.repo / "src/b.py").chmod(0o755)
                body, fresh = self.run_check()
                self.assertEqual(body["action"], "executed")
                self.assertNotEqual(fresh["inputs"]["inputs_digest"], receipt["inputs"]["inputs_digest"])
                (self.repo / "src/b.py").write_bytes(original)
                (self.repo / "src/b.py").chmod(0o644)
                (self.repo / "src/new.py").unlink(missing_ok=True)
                self.env.pop("CHECK_VARIANT", None)
                self.command("printf x >> cache/launches")

    def test_linked_worktree_has_separate_identity_and_shared_receipt_store(self) -> None:
        self.command("true")
        _, first = self.run_check()
        self.seed_review(first)
        work = self.root / "linked-worktree"
        self.git("worktree", "add", "--detach", str(work), self.head)
        (work / ".ai/context/runbook.md").write_bytes((self.repo / ".ai/context/runbook.md").read_bytes())
        (work / TASK / "state.md").write_text(STATE + "\nProgress only.\n")
        body, receipt = self.run_check(work=work)
        self.assertEqual(body["action"], "executed")
        self.assertEqual(receipt["inputs"]["tree_digest"], first["inputs"]["tree_digest"])
        self.assertNotEqual(receipt["inputs"]["worktree_id"], first["inputs"]["worktree_id"])
        self.assertEqual(receipt["inputs"]["worktree_id"], digest(str(work.resolve()).encode()))

    def test_failing_referenced_result_remains_failing_when_reused(self) -> None:
        self.command("printf x >> cache/launches; exit 7")
        first, receipt = self.run_check()
        self.seed_review(receipt)
        body, _ = self.run_check()
        self.assertEqual(body["action"], "reused")
        self.assertEqual(body["receipt_id"], first["receipt_id"])
        self.assertEqual(body["command_status"], {"kind": "exit", "code": 7})
        self.assertEqual((self.repo / "cache/launches").read_bytes(), b"x")

    def test_conflicting_usable_receipts_force_execution_even_without_two_references(self) -> None:
        self.command("printf x >> cache/launches; test ! -f cache/fail")
        _, first = self.run_check()
        self.seed_review(first)
        self.write("cache/fail", "fail\n")
        second, failed = self.run_check(reuse=False)
        self.assertEqual(failed["inputs"]["inputs_digest"], first["inputs"]["inputs_digest"])
        self.assertEqual(second["command_status"], {"kind": "exit", "code": 1})
        self.assertIn("disabled-by-flag", second["reuse_refused"])
        body, _ = self.run_check()
        self.assertEqual(body["action"], "executed")
        self.assertIn("conflicting-receipts", body["reuse_refused"])
        self.assertEqual((self.repo / "cache/launches").read_bytes(), b"xxx")

    def test_lexicographically_first_referenced_receipt_is_selected(self) -> None:
        self.command("true")
        first, first_receipt = self.run_check()
        second, second_receipt = self.run_check(reuse=False)
        record = self.seed_review(first_receipt)
        first_record = record.read_bytes()
        self.seed_review(second_receipt)
        second_record = json.loads(record.read_bytes())
        record.write_bytes(first_record)
        second_record["seq"] = 2
        second_record.pop("record_digest")
        second_record["record_digest"] = digest(canonical(second_record)[:-1])
        record.with_name("2.json").write_bytes(canonical(second_record))
        body, _ = self.run_check()
        self.assertEqual(body["action"], "reused")
        self.assertEqual(body["receipt_id"], min(first["receipt_id"], second["receipt_id"]))

    def test_damaged_stream_is_reported_and_existing_evidence_is_not_overwritten(self) -> None:
        self.command("printf payload; printf x >> cache/launches")
        first, receipt = self.run_check()
        self.seed_review(receipt)
        original = Path(first["receipt_path"]).read_bytes()
        Path(first["stdout_path"]).write_bytes(b"damaged")
        body, _ = self.run_check()
        self.assertEqual(body["action"], "executed")
        self.assertTrue(any(item.startswith("receipt-damaged:") for item in body["reuse_refused"]))
        self.assertEqual(Path(first["receipt_path"]).read_bytes(), original)
        self.assertEqual((self.repo / "cache/launches").read_bytes(), b"xx")

    def test_receipt_filename_self_digest_and_embedded_identity_are_verified(self) -> None:
        self.command("true")
        first, receipt = self.run_check()
        self.seed_review(receipt)
        path = Path(first["receipt_path"])
        saved = path.read_bytes()
        for alteration in ("self-digest", "filename", "embedded-inputs", "schema"):
            with self.subTest(alteration=alteration):
                path.write_bytes(saved)
                candidate = json.loads(saved)
                if alteration == "self-digest":
                    candidate["created_at"] = "2026-12-07T00:00:01Z"
                    path.write_bytes(canonical(candidate))
                elif alteration == "filename":
                    path.rename(path.with_name("0" * 64 + ".json"))
                else:
                    if alteration == "embedded-inputs":
                        candidate["command"]["cwd"] = "another-directory"
                    else:
                        candidate["schema_version"] = 99
                    path = self.replace_receipt(first, candidate)
                body, _ = self.run_check()
                self.assertEqual(body["action"], "executed")
                self.assertTrue(any(reason.startswith("receipt-damaged:") for reason in body["reuse_refused"]))
                for existing in Path(first["receipt_path"]).parent.glob("*.json"):
                    existing.unlink()
                path = Path(first["receipt_path"])

    def test_not_declared_and_missing_checks_cannot_be_reused_or_launched(self) -> None:
        self.command("printf x >> cache/launches", reusable="")
        body, receipt = self.run_check()
        self.assertFalse(receipt["reusable"])
        self.assertIn("not-declared", receipt["not_reusable_reasons"])
        self.assertIn("not-declared", body["reuse_refused"])
        for check in ("build", "typecheck"):
            with self.subTest(check=check):
                before = snapshot(self.repo)
                failure, _ = self.invoke(self.run_args(check=check), status=2, error="check-undefined")
                self.assertFalse(failure["started"])
                self.assertEqual(snapshot(self.repo), before)
        self.assertFalse((self.repo / "cache/build").exists())

    def test_tree_mutation_is_recorded_and_never_reusable(self) -> None:
        self.command("printf 'GENERATED = 1\\n' > src/gen.py")
        before = digest(canonical(self.tree_rows()))
        body, receipt = self.run_check()
        self.assertEqual(body["command_status"], {"kind": "exit", "code": 0})
        self.assertEqual(receipt["inputs"]["tree_digest"], before)
        self.assertEqual(receipt["inputs_after"]["tree_digest"], digest(canonical(self.tree_rows())))
        self.assertNotEqual(receipt["inputs_after"]["tree_digest"], before)
        self.assertFalse(receipt["reusable"])
        self.assertIn("inputs-changed-during-run", receipt["not_reusable_reasons"])

    def test_nested_repository_and_gitlink_inputs_are_unknown(self) -> None:
        self.command("true")
        expected = self.tree_rows()
        nested = self.repo / "vendor/nested"
        nested.mkdir(parents=True)
        self.git("init", "--initial-branch=fixture", cwd=nested)
        (nested / "file").write_text("nested\n")
        self.git("add", "--", "file", cwd=nested)
        self.git("commit", "-m", "test: establish nested fixture", cwd=nested)
        self.git("update-index", "--add", "--cacheinfo", "160000", self.head, "vendor/gitlink")
        body, receipt = self.run_check()
        self.assertFalse(body["reusable"])
        self.assertIn("unknown-input:nested-repository", receipt["not_reusable_reasons"])
        self.assertIn("unknown-input:submodule", receipt["not_reusable_reasons"])
        expected.extend([["vendor/gitlink", "unknown", False, None],
                         ["vendor/nested/", "unknown", False, None]])
        self.assertEqual(receipt["inputs"]["tree_digest"], digest(canonical(sorted(expected))))

    def test_unmerged_and_unreadable_paths_are_unknown(self) -> None:
        self.command("true")
        expected = self.tree_rows()
        oid = self.git("rev-parse", "HEAD:src/a.py").strip()
        index = f"0 {'0' * 40}\tsrc/a.py\n100644 {oid} 1\tsrc/a.py\n100644 {oid} 2\tsrc/a.py\n"
        result = subprocess.run(["git", "update-index", "--index-info"], input=index.encode(),
                                cwd=self.repo, env=self.env, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        unreadable = self.repo / "src/b.py"
        unreadable.chmod(0)
        self.addCleanup(unreadable.chmod, 0o644)
        body, receipt = self.run_check()
        self.assertFalse(body["reusable"])
        self.assertIn("unknown-input:unmerged", receipt["not_reusable_reasons"])
        self.assertIn("unknown-input:unreadable", receipt["not_reusable_reasons"])
        self.assertNotIn("unknown-input:path-encoding", receipt["not_reusable_reasons"])
        expected = [([row[0], "unknown", False, None] if row[0] in {"src/a.py", "src/b.py"}
                     else row) for row in expected]
        self.assertEqual(receipt["inputs"]["tree_digest"], digest(canonical(sorted(expected))))

    @unittest.skipUnless(host_accepts_non_utf8_names(),
                         "host limitation: the file system rejects file names that are not valid UTF-8")
    def test_unmerged_unreadable_and_non_utf8_paths_are_unknown(self) -> None:
        self.command("true")
        expected = self.tree_rows()
        oid = self.git("rev-parse", "HEAD:src/a.py").strip()
        index = f"0 {'0' * 40}\tsrc/a.py\n100644 {oid} 1\tsrc/a.py\n100644 {oid} 2\tsrc/a.py\n"
        result = subprocess.run(["git", "update-index", "--index-info"], input=index.encode(),
                                cwd=self.repo, env=self.env, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        raw_path = os.fsencode(self.repo) + b"/src/raw-\xff.py"
        with open(raw_path, "wb") as handle:
            handle.write(b"raw path\n")
        unreadable = self.repo / "src/b.py"
        unreadable.chmod(0)
        self.addCleanup(unreadable.chmod, 0o644)
        body, receipt = self.run_check()
        self.assertFalse(body["reusable"])
        self.assertIn("unknown-input:unmerged", receipt["not_reusable_reasons"])
        self.assertIn("unknown-input:unreadable", receipt["not_reusable_reasons"])
        self.assertIn("unknown-input:path-encoding", receipt["not_reusable_reasons"])
        expected = [([row[0], "unknown", False, None] if row[0] in {"src/a.py", "src/b.py"}
                     else row) for row in expected]
        raw_name = b"src/raw-\xff.py"
        ordered = [(os.fsencode(row[0]), row) for row in expected]
        ordered.append((raw_name, [raw_name.hex(), "unknown-path-bytes", False, None]))
        self.assertEqual(receipt["inputs"]["tree_digest"],
                         digest(canonical([row for _, row in sorted(ordered)])))

    def test_broken_external_and_excluded_symlink_targets_are_unknown(self) -> None:
        self.command("true")
        (self.repo / "src/broken").symlink_to("missing")
        (self.repo / "src/external").symlink_to(self.root / "outside")
        (self.root / "outside").write_text("outside\n")
        (self.repo / "src/excluded").symlink_to(self.task / "state.md")
        body, receipt = self.run_check()
        self.assertFalse(body["reusable"])
        self.assertIn("unknown-input:symlink-target", receipt["not_reusable_reasons"])

    def test_signal_exit_is_distinct_from_a_shell_exit_code(self) -> None:
        self.command("kill -9 $$")
        body, receipt = self.run_check()
        self.assertEqual(body["command_status"], {"kind": "signal", "signal": 9})
        self.assertEqual(body["evidence"], "unusable")
        self.assertFalse(body["reusable"])
        self.assertIn("abnormal-exit", receipt["not_reusable_reasons"])

    def test_unresolved_shell_publishes_a_start_error_without_launch(self) -> None:
        import shutil
        self.command("printf x >> cache/launches")
        binary = self.root / "only-git"
        binary.mkdir()
        (binary / "git").symlink_to(shutil.which("git"))
        self.env["PATH"] = str(binary)
        body, receipt = self.run_check()
        self.assertEqual(body["command_status"]["kind"], "start-error")
        self.assertTrue(body["command_status"]["detail"])
        self.assertIsNone(receipt["command"]["argv0_path"])
        self.assertIsNone(receipt["command"]["argv0_sha256"])
        self.assertIn("abnormal-exit", receipt["not_reusable_reasons"])
        self.assertFalse((self.repo / "cache/launches").exists())

    def test_unsafe_or_unwritable_store_refuses_before_launch(self) -> None:
        self.command("printf x >> cache/launches")
        outside = self.root / "outside-store"
        outside.mkdir()
        self.store.symlink_to(outside, target_is_directory=True)
        body, _ = self.invoke(self.run_args(), status=3, error="store-unwritable")
        self.assertFalse(body["started"])
        self.assertFalse((self.repo / "cache/launches").exists())
        self.assertEqual(list(outside.iterdir()), [])
        self.store.unlink()
        self.store.mkdir(mode=0o500)
        self.addCleanup(self.store.chmod, 0o700)
        body, _ = self.invoke(self.run_args(), status=3, error="store-unwritable")
        self.assertFalse(body["started"])
        self.assertFalse((self.repo / "cache/launches").exists())

    def publication_failure(self, *, uncertain: bool) -> None:
        self.command("printf x >> cache/launches")
        if uncertain:
            self.capture_home('while [ "$1" != -- ]; do shift; done\nshift\n"$@"\n'
                              "printf 'capture: v1 unpublished\\nOUTPUT none — publish-failed\\n'\nexit 125\n")
        driver = '''import os, runpy, sys
original = os.link
def deny_receipt(source, destination, *args, **kwargs):
    if "/receipts/" in os.fspath(destination) and os.path.exists("cache/launches"):
        raise PermissionError("Fixture denies final receipt publication")
    return original(source, destination, *args, **kwargs)
os.link = deny_receipt
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
'''
        result = subprocess.run([sys.executable, "-I", "-B", "-c", driver, str(HELPER), *self.run_args()],
                                cwd=self.repo, env=self.env, capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 3, result.stdout)
        body = json.loads(result.stdout)
        self.assertEqual(result.stdout, canonical(body))
        self.assertEqual(body["error"], "store-unwritable")
        self.assertIs(body["started"], None if uncertain else True)
        if not uncertain:
            self.assertEqual(body["command_status"], {"kind": "exit", "code": 0})
        self.assertEqual((self.repo / "cache/launches").read_bytes(), b"x")
        self.assertEqual(list((self.store / "receipts").rglob("*.json")), [])

    def test_post_launch_publication_failure_reports_started_without_replay(self) -> None:
        self.publication_failure(uncertain=False)

    def test_uncertain_capture_publication_failure_reports_unknown_without_replay(self) -> None:
        self.publication_failure(uncertain=True)

    def interrupt_case(self, *, capture: bool, interrupt: int) -> None:
        import signal
        import time
        self.command("echo $$ > cache/pid; exec sleep 30")
        if capture:
            self.capture_home()
        process = subprocess.Popen([sys.executable, "-I", str(HELPER), *self.run_args()],
                                   cwd=self.repo, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        pid_path = self.repo / "cache/pid"
        try:
            deadline = time.monotonic() + 5
            while not pid_path.exists() and process.poll() is None and time.monotonic() < deadline:
                time.sleep(0.02)
            if process.poll() is not None:
                output, error = process.communicate()
                self.fail(f"run ended before launching its check: {process.returncode}; {output!r}; {error!r}")
            self.assertTrue(pid_path.exists(), "The check did not reach its launch marker")
            child = int(pid_path.read_text())
            process.send_signal(interrupt)
            output, error = process.communicate(timeout=10)
            self.assertEqual(process.returncode, 4, error)
            body = json.loads(output)
            self.assertEqual(output, canonical(body))
            self.assertEqual(body["error"], "interrupted")
            self.assertIsNot(body["started"], False)
            deadline = time.monotonic() + 3
            while time.monotonic() < deadline:
                try:
                    os.killpg(child, 0)
                except ProcessLookupError:
                    break
                time.sleep(0.02)
            else:
                self.fail("The interrupted command process group still exists")
            self.assertEqual(list((self.store / "receipts").rglob("*.json")), [])
        finally:
            if process.poll() is None:
                process.kill()
                process.communicate(timeout=5)
            if pid_path.exists():
                try:
                    os.killpg(int(pid_path.read_text()), signal.SIGKILL)
                except ProcessLookupError:
                    pass

    def test_interrupt_terminates_child_group_and_publishes_no_receipt(self) -> None:
        import signal
        self.interrupt_case(capture=False, interrupt=signal.SIGTERM)

    def test_capture_interrupt_is_forwarded_without_receipt_or_replay(self) -> None:
        import signal
        self.interrupt_case(capture=True, interrupt=signal.SIGINT)

    def test_real_capture_binds_manifest_command_and_stream_evidence(self) -> None:
        import shlex
        self.command("printf 'capture café'; printf 'separate error' >&2; exit 3")
        log = self.root / "wrapper-arguments"
        home = self.root / "capture-home"
        self.capture_home(f'printf "%s\\0" "$@" >> {shlex.quote(str(log))}\n'
                          f'exec bash {shlex.quote(str(home / "scripts/real-capture-output.sh"))} "$@"\n')
        body, receipt = self.run_check()
        output = receipt["output"]
        self.assertEqual(output["mode"], "capture-output")
        self.assertEqual(body["command_status"], {"kind": "exit", "code": 3})
        self.assertEqual(body["evidence"], "usable")
        self.assertTrue(body["reusable"])
        self.assertIsNone(body["stdout_path"])
        self.assertIsNone(body["stderr_path"])
        self.assertEqual(body["output_reference"], output["reference"])
        self.assertRegex(output["reference"], r"^OUTPUT [0-9a-f]{32} \| sha256:[0-9a-f]{64} \| exit:3 \| capture:complete$")
        artifact = self.repo / ".git/orchestrail-output" / output["artifact_id"]
        raw = (artifact / "manifest.json").read_bytes()
        manifest = json.loads(raw)
        self.assertEqual(output["manifest_sha256"], hashlib.sha256(raw).hexdigest())
        keys = {"capture_status", "command_status", "purpose", "argv_sha256", "cwd", "worktree",
                "head", "started_at", "ended_at"}
        self.assertEqual(output["manifest"], {key: manifest[key] for key in keys})
        argv_bytes = json.dumps(receipt["command"]["argv"], ensure_ascii=True, sort_keys=True,
                                separators=(",", ":")).encode("ascii")
        self.assertEqual(manifest["argv_sha256"], hashlib.sha256(argv_bytes).hexdigest())
        self.assertEqual(manifest["cwd"], str(self.repo.resolve()))
        self.assertEqual(manifest["purpose"], "test")
        self.assertEqual(log.read_bytes().split(b"\0")[:6],
                         [b"run", b"--purpose", b"test", b"--", b"bash", b"-c"])
        self.assertIn(b"verify\0--reference\0", log.read_bytes())
        self.assertNotIn(b"--timeout-seconds", log.read_bytes())
        self.assertNotIn(b"--limit-bytes", log.read_bytes())
        self.assertEqual(list((self.store / "outputs").glob("*")), [])

    def test_capture_artifact_loss_and_unavailable_verifier_force_fresh_execution(self) -> None:
        import shutil
        self.command("printf x >> cache/launches")
        home = self.capture_home()
        first, receipt = self.run_check()
        self.seed_review(receipt)
        artifact = self.repo / ".git/orchestrail-output" / receipt["output"]["artifact_id"]
        shutil.rmtree(artifact)
        body, fresh = self.run_check()
        self.assertEqual(body["action"], "executed")
        self.assertTrue(any(reason.startswith("receipt-damaged:") for reason in body["reuse_refused"]))
        self.seed_review(fresh)
        (home / "scripts/capture-output.sh").rename(home / "scripts/unavailable.sh")
        body, direct = self.run_check()
        self.assertEqual(body["action"], "executed")
        self.assertIn("capture-unverifiable", body["reuse_refused"])
        self.assertEqual(direct["output"]["mode"], "direct")
        self.assertEqual(direct["output"]["fallback"], "unavailable")
        self.assertEqual(direct["inputs"]["inputs_digest"], receipt["inputs"]["inputs_digest"])
        self.assertEqual((self.repo / "cache/launches").read_bytes(), b"xxx")

    def test_self_digested_capture_manifest_and_status_tampering_is_rejected(self) -> None:
        self.command("printf x >> cache/launches")
        self.capture_home()
        for field in ("cwd", "argv_sha256", "purpose", "command_status"):
            with self.subTest(field=field):
                body, receipt = self.run_check(reuse=False)
                if field == "command_status":
                    receipt["command_status"] = {"kind": "exit", "code": 7}
                else:
                    receipt["output"]["manifest"][field] = "incorrect"
                path = self.replace_receipt(body, receipt)
                tampered = json.loads(path.read_bytes())
                self.seed_review(tampered)
                result, _ = self.run_check()
                self.assertEqual(result["action"], "executed")
                self.assertTrue(any(reason.startswith("receipt-damaged:") for reason in result["reuse_refused"]))

    def test_capture_refusal_falls_back_once_and_disabled_switch_is_explicit(self) -> None:
        self.command("printf x >> cache/launches; echo git")
        self.capture_home()
        body, receipt = self.run_check()
        self.assertEqual(receipt["output"]["mode"], "direct")
        self.assertEqual(receipt["output"]["fallback"], "git-command-refused")
        self.assertEqual((self.repo / "cache/launches").read_bytes(), b"x")
        self.env["ORCHESTRAIL_OUTPUT_CAPTURE"] = "off"
        _, receipt = self.run_check()
        self.assertEqual(receipt["output"]["fallback"], "disabled")
        self.assertEqual((self.repo / "cache/launches").read_bytes(), b"xx")

    def test_capture_unsafe_store_refusal_uses_direct_execution_once(self) -> None:
        self.command("printf x >> cache/launches")
        self.capture_home()
        (self.repo / ".git/orchestrail-output").write_text("not a directory\n")
        _, receipt = self.run_check()
        self.assertEqual(receipt["output"]["mode"], "direct")
        self.assertEqual(receipt["output"]["fallback"], "store-unsafe")
        self.assertEqual((self.repo / "cache/launches").read_bytes(), b"x")

    def test_capture_published_exit_127_is_a_result_not_a_prelaunch_refusal(self) -> None:
        self.command("printf x >> cache/launches; missing-fixture-command")
        self.capture_home()
        body, receipt = self.run_check()
        self.assertEqual(receipt["output"]["mode"], "capture-output")
        self.assertEqual(body["command_status"], {"kind": "exit", "code": 127})
        self.assertEqual(body["evidence"], "usable")
        self.assertEqual((self.repo / "cache/launches").read_bytes(), b"x")

    def test_uncertain_capture_never_replays_a_possibly_started_check(self) -> None:
        self.command("printf x >> cache/launches")
        self.capture_home('while [ "$1" != -- ]; do shift; done\nshift\n"$@"\n'
                          "printf 'capture: v1 unpublished\\nOUTPUT none — publish-failed\\n'\nexit 125\n")
        body, receipt = self.run_check()
        self.assertEqual(body["command_status"], {"kind": "aborted", "label": "unknown"})
        self.assertEqual(body["evidence"], "unusable")
        self.assertEqual(receipt["output"], {"mode": "capture-output", "reference": None,
                         "artifact_id": None, "manifest_sha256": None, "manifest": None})
        self.assertEqual(receipt["not_reusable_reasons"], ["abnormal-exit", "capture-failed"])
        self.assertFalse(body["reusable"])
        self.assertEqual((self.repo / "cache/launches").read_bytes(), b"x")

    def test_capture_verify_failure_after_publication_does_not_replay(self) -> None:
        import shlex
        self.command("printf x >> cache/launches")
        home = self.root / "capture-home"
        self.capture_home('if [ "$1" = verify ]; then printf "{}\\n"; exit 1; fi\n'
                          f'exec bash {shlex.quote(str(home / "scripts/real-capture-output.sh"))} "$@"\n')
        body, receipt = self.run_check()
        self.assertEqual(body["command_status"], {"kind": "aborted", "label": "unknown"})
        self.assertEqual(body["evidence"], "unusable")
        self.assertIn("capture-failed", receipt["not_reusable_reasons"])
        self.assertFalse(body["reusable"])
        self.assertEqual((self.repo / "cache/launches").read_bytes(), b"x")

    def capture_verification_fixture(self, variant: str) -> None:
        """Use a real captured artifact and a controlled verification response."""
        import shlex
        home = self.root / "capture-home"
        shim = self.root / "capture-shim.py"
        self.capture_home(f"exec {shlex.quote(sys.executable)} {shlex.quote(str(shim))} \"$@\"\n")
        source = '''import hashlib, json, pathlib, subprocess, sys
real = pathlib.Path(__file__).parent / "capture-home/scripts/real-capture-output.sh"
variant = VARIANT
args = sys.argv[1:]
if args[0] == "verify":
    reference = args[args.index("--reference") + 1]
    parts = reference.split(" | ")
    artifact_id = parts[0].split()[1]
    manifest_sha256 = parts[1].removeprefix("sha256:")
    reply = {"artifact_id": artifact_id, "capture_status": parts[3].removeprefix("capture:"),
             "command": "verify", "label": parts[2], "manifest_sha256": manifest_sha256,
             "schema_version": 1, "status": "ok"}
    if variant == "wrong-id":
        reply["artifact_id"] = "0" * 32
    elif variant == "wrong-digest":
        reply["manifest_sha256"] = "0" * 64
    print(json.dumps(reply, sort_keys=True, separators=(",", ":")))
    raise SystemExit(0)
result = subprocess.run(["bash", str(real), *args], capture_output=True)
lines = result.stdout.decode().splitlines()
if variant == "partial" and lines and lines[0].startswith("capture: v1 "):
    artifact_id = lines[0].split()[2]
    path = pathlib.Path.cwd() / ".git/orchestrail-output" / artifact_id / "manifest.json"
    manifest = json.loads(path.read_bytes())
    manifest["capture_status"] = "partial"
    raw = (json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\\n").encode()
    path.write_bytes(raw)
    manifest_sha256 = hashlib.sha256(raw).hexdigest()
    lines[-1] = f"OUTPUT {artifact_id} | sha256:{manifest_sha256} | {manifest['command_status']['label']} | capture:partial"
    sys.stdout.write("\\n".join(lines) + "\\n")
else:
    sys.stdout.buffer.write(result.stdout)
sys.stderr.buffer.write(result.stderr)
raise SystemExit(result.returncode)
'''
        shim.write_text(source.replace("variant = VARIANT", "variant = " + repr(variant)), encoding="utf-8")

    def test_partial_published_capture_retains_reference_but_is_not_usable(self) -> None:
        self.command("printf x >> cache/launches")
        self.capture_verification_fixture("partial")
        body, receipt = self.run_check()
        self.assertEqual(body["command_status"], {"kind": "exit", "code": 0})
        self.assertEqual(receipt["output"]["manifest"]["capture_status"], "partial")
        self.assertRegex(receipt["output"]["artifact_id"], r"^[0-9a-f]{32}$")
        self.assertTrue(body["output_reference"].endswith("capture:partial"))
        self.assertEqual(body["evidence"], "unusable")
        self.assertFalse(body["reusable"])
        self.assertIn("capture-failed", receipt["not_reusable_reasons"])
        self.assertEqual((self.repo / "cache/launches").read_bytes(), b"x")

    def test_successful_verify_reply_must_match_artifact_id_and_manifest_digest(self) -> None:
        self.command("printf x >> cache/launches")
        for index, variant in enumerate(("wrong-id", "wrong-digest"), 1):
            with self.subTest(variant=variant):
                self.capture_verification_fixture(variant)
                body, receipt = self.run_check()
                self.assertEqual(body["command_status"], {"kind": "aborted", "label": "unknown"})
                self.assertEqual(body["evidence"], "unusable")
                self.assertFalse(body["reusable"])
                self.assertIn("capture-failed", receipt["not_reusable_reasons"])
                self.assertEqual((self.repo / "cache/launches").read_bytes(), b"x" * index)


class ReceiptBoundaryTests(unittest.TestCase):
    """Pin receipt provenance and the exact execution/publication boundaries."""

    write = PreparationTests.write
    git = PreparationTests.git
    arguments = PreparationTests.arguments
    invoke = PreparationTests.invoke
    prepare = PreparationTests.prepare
    command = CheckRunTests.command
    run_args = CheckRunTests.run_args
    run_check = CheckRunTests.run_check
    store = CheckRunTests.store
    seed_review = CheckRunTests.seed_review
    replace_receipt = CheckRunTests.replace_receipt
    capture_home = CheckRunTests.capture_home

    def setUp(self) -> None:
        PreparationTests.setUp(self)

    def run_from_caller(self) -> tuple[dict, dict]:
        result = subprocess.run([sys.executable, "-I", str(HELPER), *self.run_args()],
                                cwd=self.root, env=self.env, capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        body = json.loads(result.stdout)
        self.assertEqual(result.stdout, canonical(body))
        receipt = json.loads(Path(body["receipt_path"]).read_bytes())
        return body, receipt

    def relative_shell(self, exit_code: int) -> Path:
        wrapper = self.repo / "cache/bash"
        wrapper.write_text(f"#!/bin/sh\nprintf x >> cache/launches\nexit {exit_code}\n", encoding="utf-8")
        wrapper.chmod(0o755)
        self.env["PATH"] = "cache:/usr/bin:/bin"
        return wrapper

    def test_relative_path_records_the_shell_selected_in_the_command_directory(self) -> None:
        self.command("true")
        wrapper = self.relative_shell(0)
        body, receipt = self.run_from_caller()
        self.assertEqual(body["command_status"], {"kind": "exit", "code": 0})
        self.assertEqual((self.repo / "cache/launches").read_bytes(), b"x")
        self.assertEqual(receipt["command"]["argv0_path"], str(wrapper.resolve()))
        self.assertEqual(receipt["command"]["argv0_sha256"], digest(wrapper.read_bytes()))

    def test_replacing_an_ignored_relative_path_shell_invalidates_its_receipt(self) -> None:
        self.command("true")
        self.relative_shell(0)
        _, first = self.run_from_caller()
        self.seed_review(first)
        wrapper = self.relative_shell(7)
        body, receipt = self.run_from_caller()
        self.assertEqual(body["action"], "executed")
        self.assertEqual(body["command_status"], {"kind": "exit", "code": 7})
        self.assertNotEqual(receipt["inputs"]["inputs_digest"], first["inputs"]["inputs_digest"])
        self.assertEqual(receipt["command"]["argv0_sha256"], digest(wrapper.read_bytes()))
        self.assertEqual((self.repo / "cache/launches").read_bytes(), b"xx")

    def test_erasing_the_stored_manifest_copy_cannot_authorize_capture_reuse(self) -> None:
        self.command("printf x >> cache/launches")
        self.capture_home()
        first, receipt = self.run_check()
        receipt["output"]["manifest"] = None
        path = self.replace_receipt(first, receipt)
        stored = path.read_bytes()
        self.seed_review(json.loads(stored))
        body, _ = self.run_check()
        self.assertEqual(body["action"], "executed")
        self.assertIn("receipt-damaged:" + path.name, body["reuse_refused"])
        self.assertEqual(path.read_bytes(), stored)
        self.assertEqual((self.repo / "cache/launches").read_bytes(), b"xx")

    def test_a_resealed_review_narrower_than_its_minimum_does_not_authorize_reuse(self) -> None:
        self.command("printf x >> cache/launches")
        _, receipt = self.run_check()
        path = self.seed_review(receipt)
        record = json.loads(path.read_bytes())
        self.assertEqual(record["minimum_scope"], "full-leaf")
        record["scope"] = "finding-led"
        record.pop("record_digest")
        record["record_digest"] = digest(canonical(record)[:-1])
        path.write_bytes(canonical(record))
        body, _ = self.run_check()
        self.assertEqual(body["action"], "executed")
        self.assertIn("not-referenced", body["reuse_refused"])
        self.assertEqual((self.repo / "cache/launches").read_bytes(), b"xx")

    def publication_fault(self, phase: str) -> subprocess.CompletedProcess:
        """Inject only at the receipt's real hard-link or subsequent temp cleanup."""
        driver = '''import os, pathlib, runpy, signal, sys
phase = sys.argv[1]
original_link = os.link
original_unlink = pathlib.Path.unlink
committed = set()
def receipt_link(source, destination, *args, **kwargs):
    target = pathlib.Path(destination)
    chosen = "/receipts/" in os.fspath(target) and target.suffix == ".json"
    if chosen and phase == "before":
        pathlib.Path("cache/injection").write_text(phase)
        os.kill(os.getpid(), signal.SIGTERM)
    result = original_link(source, destination, *args, **kwargs)
    if chosen:
        committed.add(target.parent)
        pathlib.Path("cache/injection").write_text(phase)
        if phase == "after":
            os.kill(os.getpid(), signal.SIGTERM)
    return result
def temporary_unlink(path, *args, **kwargs):
    if phase == "cleanup" and path.parent in committed and path.name.startswith(".tmp-"):
        raise PermissionError("Fixture denies cleanup after committed receipt publication")
    return original_unlink(path, *args, **kwargs)
os.link = receipt_link
pathlib.Path.unlink = temporary_unlink
sys.argv = sys.argv[2:]
runpy.run_path(sys.argv[0], run_name="__main__")
'''
        return subprocess.run([sys.executable, "-I", "-B", "-c", driver, phase, str(HELPER),
                               *self.run_args(reuse=False)], cwd=self.repo, env=self.env,
                              capture_output=True, timeout=20)

    def assert_committed_outcome(self, result: subprocess.CompletedProcess) -> None:
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        body = json.loads(result.stdout)
        self.assertEqual(result.stdout, canonical(body))
        self.assertEqual((body["ok"], body["action"], body["evidence"]), (True, "executed", "usable"))
        self.assertEqual(body["command_status"], {"kind": "exit", "code": 0})
        path = Path(body["receipt_path"])
        receipt = json.loads(path.read_bytes())
        self.assertEqual(path.read_bytes(), canonical(receipt))
        self.assertEqual(body["receipt_id"], receipt["receipt_id"])
        unsigned = {key: value for key, value in receipt.items() if key != "receipt_id"}
        self.assertEqual(receipt["receipt_id"], digest(canonical(unsigned)[:-1]))
        self.assertEqual(list((self.store / "receipts").rglob("*.json")), [path])

    def test_receipt_publication_is_the_commit_boundary_for_interruption(self) -> None:
        self.command("printf x >> cache/launches")
        for phase in ("before", "after"):
            with self.subTest(phase=phase):
                result = self.publication_fault(phase)
                self.assertEqual((self.repo / "cache/injection").read_text(), phase)
                if phase == "before":
                    self.assertEqual(result.returncode, 4, result.stdout + result.stderr)
                    body = json.loads(result.stdout)
                    self.assertEqual(result.stdout, canonical(body))
                    self.assertEqual((body["ok"], body["error"], body["started"]), (False, "interrupted", True))
                    self.assertEqual(list((self.store / "receipts").rglob("*.json")), [])
                    self.assertEqual((self.repo / "cache/launches").read_bytes(), b"x")
                else:
                    self.assert_committed_outcome(result)
                    self.assertEqual((self.repo / "cache/launches").read_bytes(), b"xx")

    def test_temporary_cleanup_failure_preserves_the_committed_result(self) -> None:
        self.command("printf x >> cache/launches")
        result = self.publication_fault("cleanup")
        self.assertEqual((self.repo / "cache/injection").read_text(), "cleanup")
        self.assert_committed_outcome(result)
        self.assertEqual((self.repo / "cache/launches").read_bytes(), b"x")

    def test_interrupting_a_reuse_verifier_proves_no_new_check_started(self) -> None:
        import shlex
        import signal
        import time
        self.command("printf x >> cache/launches")
        home = self.capture_home()
        _, receipt = self.run_check()
        self.seed_review(receipt)
        before = {path: path.read_bytes() for path in (self.store / "receipts").rglob("*.json")}
        marker = self.root / "verifier-started"
        self.capture_home('if [ "$1" = verify ]; then\n'
                          f'  printf "%s" "$$" > {shlex.quote(str(marker))}\n'
                          '  exec sleep 30\nfi\n'
                          f'exec bash {shlex.quote(str(home / "scripts/real-capture-output.sh"))} "$@"\n')
        process = subprocess.Popen([sys.executable, "-I", str(HELPER), *self.run_args()],
                                   cwd=self.repo, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            deadline = time.monotonic() + 5
            while not marker.exists() and process.poll() is None and time.monotonic() < deadline:
                time.sleep(0.02)
            self.assertTrue(marker.exists(), "The reuse-only verifier did not reach its start marker")
            process.send_signal(signal.SIGTERM)
            stdout, stderr = process.communicate(timeout=10)
            self.assertEqual(process.returncode, 4, stdout + stderr)
            body = json.loads(stdout)
            self.assertEqual(stdout, canonical(body))
            self.assertEqual(body["error"], "interrupted")
            self.assertIs(body["started"], False)
            self.assertEqual({path: path.read_bytes() for path in (self.store / "receipts").rglob("*.json")}, before)
            self.assertEqual((self.repo / "cache/launches").read_bytes(), b"x")
        finally:
            if process.poll() is None:
                process.kill()
                process.communicate(timeout=5)
            if marker.exists():
                try:
                    os.killpg(int(marker.read_text()), signal.SIGKILL)
                except ProcessLookupError:
                    pass

    def test_intact_unpublished_capture_does_not_poison_a_later_reusable_receipt(self) -> None:
        self.command("printf x >> cache/launches")
        self.capture_home('while [ "$1" != -- ]; do shift; done\nshift\n"$@"\n'
                          "printf 'capture: v1 unpublished\\nOUTPUT none — publish-failed\\n'\nexit 125\n")
        first, aborted = self.run_check()
        self.assertEqual(first["command_status"], {"kind": "aborted", "label": "unknown"})
        self.assertIsNone(aborted["output"]["artifact_id"])
        original = Path(first["receipt_path"]).read_bytes()
        self.capture_home()
        second, successful = self.run_check(reuse=False)
        self.assertEqual(second["evidence"], "usable")
        self.assertEqual(successful["inputs"]["inputs_digest"], aborted["inputs"]["inputs_digest"])
        self.seed_review(successful)
        body, _ = self.run_check()
        self.assertEqual((body["action"], body["receipt_id"], body["reuse_refused"]),
                         ("reused", second["receipt_id"], []))
        self.assertEqual(Path(first["receipt_path"]).read_bytes(), original)
        self.assertEqual((self.repo / "cache/launches").read_bytes(), b"xx")

    def test_signal_during_final_stdout_write_preserves_the_committed_outcome(self) -> None:
        self.command("printf x >> cache/launches")
        driver = '''import os, pathlib, runpy, signal, sys
original = sys.stdout
class BinaryBoundary:
    fired = False
    def write(self, data):
        if not self.fired and b'"subcommand":"run"' in data:
            self.fired = True
            receipts = list(pathlib.Path(".git/orchestrail-verification/receipts").rglob("*.json"))
            pathlib.Path("cache/stdout-injection").write_text(str(len(receipts)))
            os.kill(os.getpid(), signal.SIGTERM)
        return original.buffer.write(data)
    def flush(self):
        return original.buffer.flush()
class OutputBoundary:
    buffer = BinaryBoundary()
    def write(self, data):
        return original.write(data)
    def flush(self):
        return original.flush()
    def __getattr__(self, name):
        return getattr(original, name)
sys.stdout = OutputBoundary()
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
'''
        result = subprocess.run([sys.executable, "-I", "-B", "-c", driver, str(HELPER),
                                 *self.run_args(reuse=False)], cwd=self.repo, env=self.env,
                                capture_output=True, timeout=20)
        self.assertEqual((self.repo / "cache/stdout-injection").read_text(), "1")
        self.assertEqual(len(list((self.store / "receipts").rglob("*.json"))), 1)
        self.assertEqual((self.repo / "cache/launches").read_bytes(), b"x")
        self.assert_committed_outcome(result)

    def assert_selected_shell_cannot_fall_through(self, *, delegated: bool) -> None:
        import shlex
        import shutil
        self.command("printf x >> cache/check-launches")
        if delegated:
            self.capture_home()
        actual_bash = shutil.which("bash", path=self.env["PATH"])
        actual_sh = shutil.which("sh", path=self.env["PATH"])
        self.assertIsNotNone(actual_bash)
        self.assertIsNotNone(actual_sh)
        first, second = self.root / "first-bin", self.root / "second-bin"
        first.mkdir()
        second.mkdir()
        selected = first / "bash"
        selected.write_text(f"#!{self.root / 'missing-interpreter'}\nexit 99\n", encoding="utf-8")
        selected.chmod(0o755)
        alternate = second / "bash"
        alternate.write_text(f"#!{actual_sh}\nprintf a >> cache/alternate-launches\n"
                             f"exec {shlex.quote(actual_bash)} \"$@\"\n", encoding="utf-8")
        alternate.chmod(0o755)
        self.env["PATH"] = os.pathsep.join((str(first), str(second), self.env["PATH"]))
        body, receipt = self.run_check(reuse=False)
        self.assertEqual(receipt["command"]["argv0_path"], str(selected.resolve()))
        self.assertEqual(receipt["command"]["argv0_sha256"], digest(selected.read_bytes()))
        marker = self.repo / "cache/alternate-launches"
        self.assertFalse(marker.exists(), f"A later PATH candidate ran: {marker.read_bytes() if marker.exists() else None!r}")
        self.assertFalse((self.repo / "cache/check-launches").exists())
        self.assertEqual(body["command_status"]["kind"], "start-error")
        self.assertEqual(body["evidence"], "unusable")
        self.assertFalse(body["reusable"])
        self.assertIn("abnormal-exit", body["not_reusable_reasons"])
        self.assertEqual(receipt["command"]["argv"], ["bash", "-c", "printf x >> cache/check-launches"])

    def test_direct_launch_does_not_fall_through_an_unstartable_selected_shell(self) -> None:
        self.assert_selected_shell_cannot_fall_through(delegated=False)

    def test_delegated_launch_does_not_fall_through_an_unstartable_selected_shell(self) -> None:
        self.assert_selected_shell_cannot_fall_through(delegated=True)

    def test_leaf_record_with_inapplicable_tdd_audit_cannot_authorize_reuse(self) -> None:
        self.command("printf x >> cache/launches")
        _, receipt = self.run_check()
        path = self.seed_review(receipt)
        record = json.loads(path.read_bytes())
        record["tdd_audit"]["outcome"] = "not-applicable"
        record.pop("record_digest")
        record["record_digest"] = digest(canonical(record)[:-1])
        path.write_bytes(canonical(record))
        body, _ = self.run_check()
        self.assertEqual(body["action"], "executed")
        self.assertIn("not-referenced", body["reuse_refused"])
        self.assertEqual((self.repo / "cache/launches").read_bytes(), b"xx")

    def test_full_scope_record_with_interface_impact_cannot_authorize_reuse(self) -> None:
        self.command("printf x >> cache/launches")
        _, receipt = self.run_check()
        path = self.seed_review(receipt)
        record = json.loads(path.read_bytes())
        self.assertEqual(record["scope"], "full-leaf")
        record["interface_impact"] = [{"path": "src/a.py", "classification": "none"}]
        record.pop("record_digest")
        record["record_digest"] = digest(canonical(record)[:-1])
        path.write_bytes(canonical(record))
        body, _ = self.run_check()
        self.assertEqual(body["action"], "executed")
        self.assertIn("not-referenced", body["reuse_refused"])
        self.assertEqual((self.repo / "cache/launches").read_bytes(), b"xx")

    @unittest.skipUnless(host_runs_unreadable_executables(),
                         "host limitation: an executable without read permission cannot be run")
    def test_unreadable_shell_is_unknown_input_even_when_it_executes(self) -> None:
        import shutil

        self.command("printf x >> cache/launches")
        search = self.env.get("PATH", os.defpath)
        source_shell = REAL_BASH
        self.env["DYLD_LIBRARY_PATH"] = str(Path(source_shell).parent.parent / "lib")
        self.assertTrue(os.access(source_shell, os.X_OK))
        executable = self.repo / "cache/bash"
        shutil.copyfile(source_shell, executable)
        executable.chmod(0o111)
        self.env["PATH"] = os.pathsep.join(("cache", search))
        body, receipt = self.run_from_caller()
        self.assertEqual(body["command_status"], {"kind": "exit", "code": 0})
        self.assertEqual(receipt["command"]["argv0_path"], str(executable.resolve()))
        self.assertIsNone(receipt["command"]["argv0_sha256"])
        self.assertFalse(body["reusable"])
        self.assertIn("unknown-input:unreadable", body["not_reusable_reasons"])
        self.seed_review(receipt)
        fresh, _ = self.run_from_caller()
        self.assertEqual(fresh["action"], "executed")
        self.assertEqual((self.repo / "cache/launches").read_bytes(), b"xx")


class ReviewRecordTests(unittest.TestCase):
    """Publish drafts and inspect independent historical specimens via the CLI."""

    setUp = PreparationTests.setUp
    write = PreparationTests.write
    git = PreparationTests.git
    arguments = PreparationTests.arguments
    invoke = PreparationTests.invoke
    prepare = PreparationTests.prepare
    run_args = CheckRunTests.run_args
    run_check = CheckRunTests.run_check
    store = CheckRunTests.store
    command = CheckRunTests.command
    replace_receipt = CheckRunTests.replace_receipt

    def receipts(self, **kwargs: object) -> list[dict]:
        return [self.run_check(check=name, **kwargs)[1] for name in ("test", "lint")]

    def finding(self, number: int = 1, *, scope: str = "T-01") -> dict:
        return {"id": f"{scope}/F{number}", "severity": "important",
                "title": "The return value needs correction", "obligations": ["AC-2"],
                "locations": [{"path": "src/a.py", "line": 2}],
                "evidence": ["The implementation returns the wrong value."],
                "status": "open", "same_as": None, "check": None, "decision": None}

    def draft(self, prep: dict, receipts: list[dict]) -> dict:
        return {
            "level": prep["level"], "step": prep["step"], "scope_key": prep["scope_key"],
            "preparation_digest": prep["preparation_digest"], "tier": "standard",
            "scope": prep["recheck"]["minimum_scope"],
            "obligations": [{"id": item["id"], "state": "verified", "method": ["inspection"],
                "evidence_paths": [{"path": "src/a.py" if item["id"] == "AC-2" else "tests/test_a.py",
                    "sha256": digest((self.repo / ("src/a.py" if item["id"] == "AC-2"
                                                  else "tests/test_a.py")).read_bytes())}],
                "risks": [], "note": "Inspected the contract and its current implementation."}
                for item in prep["obligations"]],
            "checks": [{"check": item["check"], "receipt_id": item["receipt_id"]} for item in receipts],
            "reviewed_paths": sorted(item["path"] for item in prep["subject"]["entries"]),
            "interface_impact": [],
            "tdd_audit": {"atomic_tests": prep["atomic_tests"],
                          "outcome": "performed" if prep["level"] == "leaf" else "not-applicable"},
            "findings": [], "outcomes": [], "verdict": None if prep["level"] == "task" else "DONE",
        }

    def draft_file(self, draft: dict) -> Path:
        path = self.task / "verification/drafts/review.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(canonical(draft))
        return path

    def record_args(self, path: Path, **kwargs: object) -> list[str]:
        return ["record", "--draft", str(path), *self.arguments(**kwargs)[1:]]

    def publish(self, draft: dict, **kwargs: object) -> tuple[dict, dict]:
        path = self.draft_file(draft)
        before = snapshot(self.repo)
        body, _ = self.invoke(self.record_args(path, **kwargs))
        published = Path(body["record_path"])
        raw = published.read_bytes()
        record = json.loads(raw)
        self.assertEqual(raw, canonical(record))
        self.assertEqual(body["file_sha256"], digest(raw))
        self.assertEqual(record["record_digest"], digest(canonical(
            {key: value for key, value in record.items() if key != "record_digest"})[:-1]))
        self.assertEqual(published, self.task / "verification/reviews" /
                         draft["scope_key"] / f"{body['seq']}.json")
        self.assertEqual(record["seq"], body["seq"])
        self.assertEqual(published.stat().st_mode & 0o777, 0o600)
        for directory in (published.parent, published.parent.parent):
            if directory.relative_to(self.repo).as_posix() not in before:
                self.assertEqual(directory.stat().st_mode & 0o777, 0o700)
        after = snapshot(self.repo)
        self.assertEqual({key: value for key, value in after.items() if key in before}, before)
        added = {key: value for key, value in after.items() if key not in before and value[0] != "directory"}
        self.assertEqual(added, {published.relative_to(self.repo).as_posix(): ("file", raw)})
        return body, record

    def refuse(self, draft: dict, *reasons: str, **kwargs: object) -> dict:
        path = self.draft_file(draft)
        before = snapshot(self.repo)
        body, _ = self.invoke(self.record_args(path, **kwargs), status=1, error="record-refused")
        self.assertEqual(body["reasons"], sorted(set(body["reasons"])))
        for reason in reasons:
            self.assertIn(reason, body["reasons"])
        self.assertEqual(snapshot(self.repo), before)
        return body

    def seal(self, record: dict, path: Path) -> None:
        record.pop("record_digest", None)
        record["record_digest"] = digest(canonical(record)[:-1])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(canonical(record))

    def marker(self, path: Path, record: dict) -> str:
        return (f"verification: review {record['scope_key']} {record['step']} "
                f"#{record['seq']} {record['scope']} {digest(path.read_bytes())}")

    def mark(self, path: Path, record: dict) -> None:
        state = (self.task / "state.md").read_text()
        marker = self.marker(path, record)
        if record["level"] == "task":
            heading = "Contract Check" if record["step"] == "contract" else "Code Review"
            state += f"\n## {heading}\n{marker}\n"
        else:
            state = state.replace("  notes: tdd: red digest — AC-1 → test_f",
                                  "  notes: tdd: red digest — AC-1 → test_f; " + marker)
        self.write(TASK / "state.md", state)

    def specimen(self, *, number: int = 1, mark: bool = True,
                 **kwargs: object) -> tuple[Path, dict]:
        """Construct a schema-level prior without relying on record publication."""
        receipts = self.receipts()
        prep = self.prepare(**kwargs)
        draft = self.draft(prep, receipts)
        finding = self.finding(number, scope=prep["scope_key"])
        if not draft["obligations"]:
            finding["obligations"] = []
        draft["findings"] = [finding]
        if prep["level"] != "task":
            draft["verdict"] = "NEEDS WORK"
        record = draft | {
            "schema_version": 1, "kind": "review_record", "seq": number,
            "minimum_scope": prep["recheck"]["minimum_scope"],
            "expansion_reasons": prep["recheck"]["reasons"],
            "subject": prep["subject"], "contract": prep["contract"], "recheck": prep["recheck"],
            "created_at": "2026-12-07T00:00:00Z",
            "checks": [item | {"command_status": receipt["command_status"],
                "evidence": "usable", "action": "executed"}
                for item, receipt in zip(draft["checks"], receipts)],
            "obligations": [item | {"kind": obligation["kind"], "text_sha256": obligation["text_sha256"]}
                            for item, obligation in zip(draft["obligations"], prep["obligations"])],
        }
        path = self.task / "verification/reviews" / prep["scope_key"] / f"{number}.json"
        self.seal(record, path)
        if mark:
            self.mark(path, record)
        return path, record

    def fix(self, path: str = "src/a.py", content: str = "def f():\n    return 1\n") -> None:
        self.write(path, content)
        self.git("add", "--", path)
        self.git("commit", "-m", "test: correct fixture behavior")

    def answered(self, prep: dict, receipts: list[dict]) -> dict:
        draft = self.draft(prep, receipts)
        draft["outcomes"] = [{"finding": item, "outcome": "resolved",
                              "evidence": ["Read the corrected implementation."], "decision": None}
                             for item in prep["recheck"]["open_findings"]]
        if draft["scope"] == "finding-led":
            rereview = {item["id"] for item in prep["recheck"]["rereview"]}
            required_paths = {item["path"] for item in prep["recheck"]["fix_diff"]}
            required_paths.update(evidence["path"] for item in draft["obligations"]
                                  if item["id"] in rereview for evidence in item["evidence_paths"])
            draft["reviewed_paths"] = sorted(required_paths)
            draft["interface_impact"] = [{"path": item["path"], "classification": "none"}
                                         for item in prep["recheck"]["fix_diff"]]
            for item in draft["obligations"]:
                if item["id"] in prep["recheck"]["carry_eligible"]:
                    item.update(state="carried", evidence_paths=[])
        return draft

    def test_source_ignore_rule_is_exact_and_does_not_hide_neighboring_task_files(self) -> None:
        content = (SOURCE / ".gitignore").read_text()
        self.assertIn("/.ai/tasks/*/*/verification/", content.splitlines())
        self.write(".gitignore", content)
        names = [str(TASK / "verification/reviews/T-01/1.json"),
                 str(TASK / "verification/drafts/review.json")]
        for name in names:
            result = subprocess.run(["git", "check-ignore", "--no-index", "--", name],
                                    cwd=self.repo, env=self.env, capture_output=True, text=True, timeout=20)
            self.assertEqual((result.returncode, result.stdout.strip()), (0, name))
        for name in (str(TASK / "state.md"), str(TASK / DESCRIPTION), "src/verification/module.py"):
            result = subprocess.run(["git", "check-ignore", "--no-index", "--", name],
                                    cwd=self.repo, env=self.env, capture_output=True, timeout=20)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)

    def test_independent_history_specimen_is_accepted_by_receipt_provenance(self) -> None:
        self.specimen()
        for check in ("test", "lint"):
            with self.subTest(check=check):
                body, _ = self.run_check(check=check)
                self.assertEqual(body["action"], "reused")

    def test_publish_is_canonical_immutable_and_enables_only_same_task_reuse(self) -> None:
        receipts = self.receipts()
        before, _ = self.run_check()
        self.assertEqual(before["action"], "executed")
        self.assertIn("not-referenced", before["reuse_refused"])
        body, record = self.publish(self.draft(self.prepare(), receipts))
        self.assertEqual(body["seq"], 1)
        self.assertEqual((record["scope"], record["minimum_scope"], record["expansion_reasons"]),
                         ("full-leaf", "full-leaf", ["no-prior-record"]))
        self.assertEqual([item["action"] for item in record["checks"]], ["executed", "executed"])
        reused, _ = self.run_check()
        self.assertEqual((reused["action"], reused["receipt_id"]), ("reused", receipts[0]["receipt_id"]))
        original = Path(body["record_path"]).read_bytes()
        second, current = self.publish(self.draft(self.prepare(), receipts))
        self.assertEqual(second["seq"], 2)
        self.assertEqual([item["action"] for item in current["checks"]], ["reused", "reused"])
        self.assertEqual(Path(body["record_path"]).read_bytes(), original)

        self.command("true", reusable="")
        run, nonreusable = self.run_check()
        self.assertEqual(run["action"], "executed")
        self.assertFalse(nonreusable["reusable"])
        self.assertIn("not-declared", run["reuse_refused"])
        _, record = self.publish(self.draft(self.prepare(), [nonreusable]))
        self.assertEqual([item["action"] for item in record["checks"]], ["executed"])
        with self.subTest(previous_receipt="no reuse declaration"):
            self.refuse(self.draft(self.prepare(), [nonreusable]), "check-missing")
        fresh_run, fresh = self.run_check()
        self.assertEqual(fresh_run["action"], "executed")
        self.assertNotEqual(fresh["receipt_id"], nonreusable["receipt_id"])
        _, record = self.publish(self.draft(self.prepare(), [fresh]))
        self.assertEqual([item["action"] for item in record["checks"]], ["executed"])

        self.command("test ! -f cache/fail")
        _, passing = self.run_check()
        _, record = self.publish(self.draft(self.prepare(), [passing]))
        self.assertEqual([item["action"] for item in record["checks"]], ["executed"])
        self.write("cache/fail", "fail\n")
        _, failing = self.run_check(reuse=False)
        self.assertEqual(failing["command_status"], {"kind": "exit", "code": 1})
        self.assertEqual(failing["inputs"]["inputs_digest"], passing["inputs"]["inputs_digest"])
        (self.repo / "cache/fail").unlink()
        fresh_run, fresh = self.run_check()
        self.assertEqual(fresh_run["action"], "executed")
        self.assertIn("conflicting-receipts", fresh_run["reuse_refused"])
        self.assertNotEqual(fresh["receipt_id"], passing["receipt_id"])
        with self.subTest(previous_receipt="conflicting candidate"):
            self.refuse(self.draft(self.prepare(), [passing]), "check-missing")
        _, record = self.publish(self.draft(self.prepare(), [fresh]))
        self.assertEqual([item["action"] for item in record["checks"]], ["executed"])

    def test_draft_json_requires_exact_fields_types_and_closed_values(self) -> None:
        import copy

        draft = self.draft(self.prepare(), self.receipts())
        variants = [("extra", "unexpected", True), ("identity", "scope_key", "T-02"),
                    ("level", "level", "task"), ("step", "step", "review"),
                    ("verdict type", "verdict", True), ("impact type", "interface_impact", None)]
        for label, key, value in variants:
            with self.subTest(case=label):
                invalid = copy.deepcopy(draft)
                invalid[key] = value
                self.refuse(invalid, "draft-invalid")
        for raw in (b"{", b"[]", b'{"level":"leaf","level":"leaf"}', b'{"tier":NaN}'):
            with self.subTest(raw=raw):
                path = self.draft_file(draft)
                path.write_bytes(raw)
                self.invoke(self.record_args(path), status=1, error="record-refused")

    def test_tier_audit_and_coverage_failures_are_reported_together(self) -> None:
        draft = self.draft(self.prepare(), self.receipts())
        draft.update(tier="economy", reviewed_paths=[])
        draft["tdd_audit"]["outcome"] = "not-applicable"
        self.refuse(draft, "tier-invalid", "tdd-audit-invalid", "coverage-incomplete")

    def test_full_review_requires_every_changed_and_listed_path(self) -> None:
        draft = self.draft(self.prepare(), self.receipts())
        for omitted in ("src/a.py", "tests/test_a.py"):
            with self.subTest(omitted=omitted):
                self.refuse(draft | {"reviewed_paths": [name for name in draft["reviewed_paths"]
                                                       if name != omitted]}, "coverage-incomplete")

    def test_obligations_must_match_the_plan_once_each(self) -> None:
        draft = self.draft(self.prepare(), self.receipts())
        rows = draft["obligations"]
        for obligations in ([item for item in rows if item["id"] != "INV-1"], rows + [rows[0]],
                            rows + [rows[0] | {"id": "AC-99"}],
                            [rows[0] | {"state": "unknown"}, *rows[1:]]):
            with self.subTest(ids=[item["id"] for item in obligations]):
                self.refuse(draft | {"obligations": obligations}, "obligations-mismatch")

    def test_verified_obligations_require_current_inspection_or_check_evidence(self) -> None:
        import copy

        draft = self.draft(self.prepare(), self.receipts())
        for method, paths, note in (([], [], ""), (["inspection"], [], ""),
                                     (["check:typecheck"], [], "")):
            with self.subTest(method=method):
                invalid = copy.deepcopy(draft)
                invalid["obligations"][0].update(method=method, evidence_paths=paths, note=note)
                self.refuse(invalid, "evidence-missing")
        draft["obligations"][0].update(method=["check:test"], evidence_paths=[], note="")
        self.publish(draft)

    def test_inspection_can_name_the_examined_source_without_paths(self) -> None:
        draft = self.draft(self.prepare(), self.receipts())
        draft["obligations"][0].update(evidence_paths=[],
            note="Examined the leaf acceptance contract; the first item matches the implementation.")
        self.publish(draft)

    def test_missing_duplicate_extra_and_wrong_check_receipts_are_refused(self) -> None:
        draft = self.draft(self.prepare(), self.receipts())
        checks = draft["checks"]
        for rows in (checks[:1], checks + [checks[0]],
                     checks + [checks[0] | {"check": "typecheck"}],
                     [checks[0] | {"receipt_id": checks[1]["receipt_id"]}, checks[1]]):
            with self.subTest(checks=rows):
                self.refuse(draft | {"checks": rows}, "check-missing")

    def test_failing_check_requires_a_named_important_finding_and_needs_work(self) -> None:
        self.write(".ai/context/runbook.md", RUNBOOK.replace("print('lint')", "import sys; sys.exit(1)"))
        draft = self.draft(self.prepare(), self.receipts())
        self.refuse(draft, "check-failure-unreported", "verdict-inconsistent")
        finding = self.finding()
        finding.update(check="lint", obligations=[])
        draft["findings"] = [finding]
        self.refuse(draft, "verdict-inconsistent")
        finding["severity"] = "optional"
        self.refuse(draft | {"verdict": "NEEDS WORK"}, "check-failure-unreported")
        finding["severity"] = "important"
        draft["verdict"] = "NEEDS WORK"
        self.publish(draft)

    def test_abnormal_and_damaged_receipts_cannot_support_a_record(self) -> None:
        self.command("kill -9 $$")
        body, receipt = self.run_check()
        draft = self.draft(self.prepare(), [receipt])
        draft["verdict"] = "NEEDS WORK"
        self.refuse(draft, "check-incomplete")
        self.command("printf intact")
        body, receipt = self.run_check()
        draft = self.draft(self.prepare(), [receipt])
        Path(body["stdout_path"]).write_bytes(b"damaged")
        self.refuse(draft, "check-incomplete")

    def test_receipts_must_match_current_environment_tree_and_before_after_inputs(self) -> None:
        receipts = self.receipts()
        self.env["REVIEW_INPUT_VARIANT"] = "changed"
        self.refuse(self.draft(self.prepare(), receipts), "check-missing")
        self.env.pop("REVIEW_INPUT_VARIANT")
        self.fix()
        self.refuse(self.draft(self.prepare(), receipts), "check-missing")
        self.command("printf x >> src/b.py")
        _, changed = self.run_check()
        self.refuse(self.draft(self.prepare(), [changed]), "check-missing")

        self.write("src/b.py", "B = 1\n")
        self.write(".ai/context/runbook.md", RUNBOOK)
        tree_a = self.receipts()
        self.write("src/b.py", "B = 2\n")
        _, lint_b = self.run_check(check="lint")
        self.write("src/b.py", "B = 1\n")
        driver = """import pathlib, sys
sys.path.insert(0, sys.argv[1])
import scoped_verification_engine as engine
boundary, target, replacement = sys.argv[2:5]
verify = engine.receipt_evidence
def verify_then_edit(repo, receipt, *args, **kwargs):
    result = verify(repo, receipt, *args, **kwargs)
    if receipt['check'] == boundary:
        pathlib.Path(target).write_text(replacement)
    return result
engine.receipt_evidence = verify_then_edit
raise SystemExit(engine.dispatch(sys.argv[5:]))
"""
        for boundary, receipts, reason in (
            ("test", [tree_a[0], lint_b], "check-missing"),
            ("lint", tree_a, "preparation-stale"),
        ):
            with self.subTest(edit_after_receipt=boundary):
                self.write("src/b.py", "B = 1\n")
                path = self.draft_file(self.draft(self.prepare(), receipts))
                result = subprocess.run([sys.executable, "-I", "-B", "-c", driver,
                                         str(HELPER.parent), boundary, "src/b.py", "B = 2\n", *self.record_args(path)],
                                        cwd=self.repo, env=self.env, capture_output=True, text=True, timeout=20)
                self.assertEqual((self.repo / "src/b.py").read_text(), "B = 2\n")
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn(reason, json.loads(result.stdout)["reasons"])
                self.assertFalse((self.task / "verification/reviews/T-01/1.json").exists())

        self.write("src/b.py", "B = 1\n")
        runbook = self.repo / ".ai/context/runbook.md"
        runbook.unlink()
        runbook.symlink_to("../../cache/check-runbook.md")
        self.write("cache/check-runbook.md", RUNBOOK)
        for target, original, replacement in (
            ("cache/check-runbook.md", RUNBOOK, re.sub(r"^test:.*$", "test: false", RUNBOOK, flags=re.M)),
            ("cache/bin/bash", '#!/bin/sh\nexec /bin/bash "$@"\n', "#!/bin/sh\nexit 1\n"),
        ):
            with self.subTest(ignored_check_input=target):
                self.write(target, original)
                if target.endswith("/bash"):
                    (self.repo / target).chmod(0o755)
                    self.env["PATH"] = str(self.repo / "cache/bin") + os.pathsep + self.env["PATH"]
                path = self.draft_file(self.draft(self.prepare(), self.receipts()))
                result = subprocess.run([sys.executable, "-I", "-B", "-c", driver,
                                         str(HELPER.parent), "lint", target, replacement, *self.record_args(path)],
                                        cwd=self.repo, env=self.env, capture_output=True, text=True, timeout=20)
                self.assertEqual((self.repo / target).read_text(), replacement)
                self.write(target, original)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn("preparation-stale", json.loads(result.stdout)["reasons"])
                self.assertFalse((self.task / "verification/reviews/T-01/1.json").exists())

    def test_legacy_and_not_applicable_tdd_values_are_preserved(self) -> None:
        for value in ("n-a", "absent"):
            with self.subTest(atomic_tests=value):
                state = STATE.replace("atomic-tests: green", "atomic-tests: n-a", 1) if value == "n-a" else \
                        STATE.replace("atomic-tests: green | ", "", 1)
                self.write(TASK / "state.md", state)
                draft = self.draft(self.prepare(), self.receipts())
                self.assertEqual(draft["tdd_audit"], {"atomic_tests": value, "outcome": "performed"})
                self.publish(draft)

    def test_task_and_composite_audits_and_verdicts_follow_their_levels(self) -> None:
        receipts = self.receipts()
        for level in ("task", "composite"):
            with self.subTest(level=level):
                draft = self.draft(self.prepare(level=level), receipts)
                self.refuse(draft | {"tdd_audit": {"atomic_tests": None, "outcome": "performed"}},
                            "tdd-audit-invalid", level=level)
                if level == "task":
                    self.refuse(draft | {"verdict": "DONE"}, "verdict-inconsistent", level=level)
                _, record = self.publish(draft, level=level)
                self.assertEqual(record["scope"], "full-task" if level == "task" else "full-integration")

    def test_recomputing_after_source_or_candidate_commit_change_rejects_the_draft(self) -> None:
        draft = self.draft(self.prepare(), self.receipts())
        self.write("src/a.py", "def f():\n    return 3\n")
        self.refuse(draft, "preparation-stale")
        self.git("add", "--", "src/a.py")
        self.git("commit", "-m", "test: advance candidate")
        self.refuse(draft, "preparation-stale")

    def test_evidence_outside_the_manifest_is_checked_at_publication(self) -> None:
        self.write("src/a.py", "def f():\n    return 3\n")
        options = {"base": False, "listed": ("src/a.py",)}
        prep = self.prepare(**options)
        draft = self.draft(prep, self.receipts())
        self.assertFalse(prep["subject"]["clean"])
        self.write("tests/test_a.py", "from src.a import f\nassert f() == 1\n")
        self.assertEqual(self.prepare(**options)["preparation_digest"], prep["preparation_digest"])
        self.refuse(draft, "preparation-stale", **options)

    def test_same_head_linked_worktree_cannot_use_other_workspace_receipts(self) -> None:
        receipts = self.receipts()
        draft = self.draft(self.prepare(), receipts)
        linked = self.root / "linked"
        self.git("worktree", "add", "--detach", str(linked), "HEAD")
        self.refuse(draft, "check-missing", work=linked)

    def test_evidence_and_review_paths_cannot_escape_or_enter_another_repository(self) -> None:
        import copy

        draft = self.draft(self.prepare(), self.receipts())
        outside = self.root / "outside.py"
        outside.write_text("outside\n")
        (self.repo / "cache").mkdir()
        (self.repo / "cache/escape.py").symlink_to(outside)
        nested = self.repo / "cache/nested"
        nested.mkdir()
        self.git("init", "--initial-branch=nested", cwd=nested)
        (nested / "x.py").write_text("X = 1\n")
        for name in ("../outside.py", "cache/escape.py", "cache/nested/x.py"):
            with self.subTest(path=name):
                invalid = copy.deepcopy(draft)
                invalid["obligations"][0]["evidence_paths"] = [{"path": name, "sha256": digest(b"outside\n")}]
                path = self.draft_file(invalid)
                before = snapshot(self.repo)
                result = subprocess.run([sys.executable, "-I", str(HELPER), *self.record_args(path)],
                                        cwd=self.repo, env=self.env, capture_output=True, timeout=20)
                body = json.loads(result.stdout)
                self.assertIn((result.returncode, body.get("error")),
                              {(1, "record-refused"), (2, "path-invalid")})
                self.assertEqual(snapshot(self.repo), before)

    def test_finding_led_plan_carries_only_unchanged_inspection_evidence(self) -> None:
        path, prior = self.specimen()
        self.fix()
        before = snapshot(self.repo)
        prep = self.prepare()
        self.assertEqual(snapshot(self.repo), before)
        recheck = prep["recheck"]
        self.assertEqual(recheck["minimum_scope"], "finding-led")
        self.assertEqual(recheck["reasons"], [])
        self.assertEqual(recheck["prior"], {"path": str(path), "file_sha256": digest(path.read_bytes()),
            "record_digest": prior["record_digest"], "seq": 1, "verdict": "NEEDS WORK"})
        self.assertEqual(recheck["fix_diff"], [{"status": "M", "path": "src/a.py",
                                               "sha256": digest((self.repo / "src/a.py").read_bytes())}])
        self.assertEqual(recheck["open_findings"], ["T-01/F1"])
        self.assertEqual(recheck["rereview"], [{"id": "AC-2", "why": "evidence-changed"}])
        self.assertEqual(recheck["carry_eligible"], ["AC-1", "AC-3", "INV-1", "OFF-1"])

    def test_finding_led_publication_copies_carried_paths_and_prior_sequence(self) -> None:
        _, prior = self.specimen()
        self.fix()
        draft = self.answered(self.prepare(), self.receipts())
        draft["obligations"][0].update(state="carried", evidence_paths=prior["obligations"][0]["evidence_paths"])
        self.refuse(draft, "carry-invalid")
        draft["obligations"][0]["evidence_paths"] = []
        _, record = self.publish(draft)
        first = record["obligations"][0]
        self.assertEqual((first["state"], first["carried_from"], first["evidence_paths"]),
                         ("carried", 1, prior["obligations"][0]["evidence_paths"]))

    def test_full_scope_or_ineligible_carry_is_refused(self) -> None:
        draft = self.draft(self.prepare(), self.receipts())
        draft["obligations"][0].update(state="carried", evidence_paths=[])
        self.refuse(draft, "carry-invalid")
        self.specimen()
        self.fix()
        draft = self.answered(self.prepare(), self.receipts())
        draft["obligations"][1].update(state="carried", evidence_paths=[])
        self.refuse(draft, "carry-invalid")

    def test_open_prior_findings_need_exactly_one_consistent_outcome(self) -> None:
        self.specimen()
        self.fix()
        draft = self.answered(self.prepare(), self.receipts())
        outcome = {"finding": "T-01/F1", "outcome": "resolved", "evidence": ["Corrected."], "decision": None}
        for outcomes in ([], [outcome, outcome], [outcome | {"finding": "T-01/F99"}]):
            with self.subTest(outcomes=outcomes):
                self.refuse(draft | {"outcomes": outcomes}, "prior-outcome-missing")
        self.refuse(draft | {"outcomes": [outcome | {"outcome": "withdrawn", "evidence": []}]},
                    "withdrawal-unjustified")
        self.refuse(draft | {"outcomes": [outcome | {"outcome": "remains"}]}, "prior-outcome-missing")

    def test_interface_changes_and_missing_classifications_require_full_review(self) -> None:
        self.specimen()
        self.fix()
        prep = self.prepare()
        draft = self.answered(prep, self.receipts())
        draft["scope"] = "finding-led"
        for impacts in ([], [{"path": "src/a.py", "classification": "unknown"}],
                        [{"path": "src/a.py", "classification": "interface-change"}],
                        [{"path": "src/a.py", "classification": "invariant-change"}]):
            with self.subTest(impacts=impacts):
                self.refuse(draft | {"interface_impact": impacts}, "scope-too-narrow")
        widened = self.draft(prep, self.receipts())
        widened.update(scope="full-leaf", outcomes=draft["outcomes"])
        _, record = self.publish(widened)
        self.assertIn("reviewer-widened", record["expansion_reasons"])

    def test_finding_led_coverage_includes_fix_diff_and_required_evidence_paths(self) -> None:
        self.specimen()
        self.fix()
        draft = self.answered(self.prepare(), self.receipts())
        self.refuse(draft | {"reviewed_paths": []}, "coverage-incomplete")

    def test_recheck_reason_precedence_preserves_check_and_inspection_distinctions(self) -> None:
        path, prior = self.specimen(mark=False)
        rows = prior["obligations"]
        rows[0]["method"] = ["check:test"]
        rows[2].update(state="unverified", evidence_paths=[])
        rows[3].update(evidence_paths=[], note="Inspected the invariant source and found it satisfied.")
        prior["findings"][0]["obligations"].append("OFF-1")
        self.seal(prior, path)
        self.mark(path, prior)
        self.fix()
        recheck = self.prepare()["recheck"]
        self.assertEqual(recheck["minimum_scope"], "finding-led")
        self.assertEqual(recheck["rereview"], [
            {"id": "AC-1", "why": "check-evidence"}, {"id": "AC-2", "why": "evidence-changed"},
            {"id": "AC-3", "why": "prior-not-met"}, {"id": "INV-1", "why": "no-evidence-paths"},
            {"id": "OFF-1", "why": "finding-linked"}])
        self.assertEqual(recheck["carry_eligible"], [])

    def test_missing_evidence_carries_only_when_prior_also_observed_absence(self) -> None:
        path, prior = self.specimen(mark=False)
        prior["obligations"][0]["evidence_paths"] = [{"path": "src/absent.py", "sha256": None}]
        self.seal(prior, path)
        self.mark(path, prior)
        recheck = self.prepare()["recheck"]
        self.assertIn("AC-1", recheck["carry_eligible"])
        self.write("src/absent.py", "PRESENT = True\n")
        self.assertIn({"id": "AC-1", "why": "evidence-changed"}, self.prepare()["recheck"]["rereview"])

    def test_contract_changes_force_full_scope_without_losing_open_findings(self) -> None:
        self.specimen()
        for target, original, changed in (
            (TASK / DESCRIPTION, LEAF, LEAF.replace("AC one", "Changed acceptance")),
            (TASK / "state.md", (self.task / "state.md").read_text(),
             (self.task / "state.md").read_text().replace("f is pure", "f is deterministic"))):
            with self.subTest(target=target):
                self.write(target, changed)
                recheck = self.prepare()["recheck"]
                self.assertEqual(recheck["reasons"], ["contract-changed"])
                self.assertEqual(recheck["minimum_scope"], "full-leaf")
                self.assertEqual(recheck["open_findings"], ["T-01/F1"])
                self.assertEqual(recheck["carry_eligible"], [])
                self.write(target, original)

    def test_task_contract_sources_and_optional_contract_hash_control_eligibility(self) -> None:
        path, prior = self.specimen(level="task")
        self.write(".ai/specs/01-demo.md", "# Demo\nRevised source.\n")
        self.assertIn("contract-changed", self.prepare(level="task")["recheck"]["reasons"])
        self.write(".ai/specs/01-demo.md", "# Demo\n")
        args = self.arguments(level="task") + ["--task-contract-hash", digest(b"one")]
        prep = self.invoke(args)[0]["preparation"]
        self.assertNotIn("contract-changed", prep["recheck"]["reasons"])
        prior["contract"]["task_contract_hash"] = digest(b"two")
        self.seal(prior, path)
        state = (self.task / "state.md").read_text().split("\n## Contract Check\n")[0]
        self.write(TASK / "state.md", state)
        self.mark(path, prior)
        prep = self.invoke(args)[0]["preparation"]
        self.assertIn("contract-changed", prep["recheck"]["reasons"])

    def test_cross_leaf_paths_resolve_against_the_other_leaf_working_directory(self) -> None:
        self.write("svc/x.py", "X = 1\n")
        self.git("add", "--", "svc/x.py")
        self.git("commit", "-m", "test: establish service fixture")
        import os.path

        relative = os.path.relpath(self.repo / "svc", self.task / "T-02-beta")
        self.write(TASK / "T-02-beta/description.md", LEAF.replace("## Context\n", f"## Context\nworking_dir: {relative}\n"))
        self.write(TASK / "state.md", STATE.replace("target_files: src/b.py", "target_files: x.py"))
        self.specimen()
        self.fix("svc/x.py", "X = 2\n")
        recheck = self.prepare()["recheck"]
        self.assertEqual(recheck["minimum_scope"], "full-leaf")
        self.assertIn("cross-leaf-change", recheck["reasons"])

    def test_foreign_repository_leaf_ownership_does_not_create_cross_leaf_change(self) -> None:
        import os.path

        foreign = self.root / "foreign"
        foreign.mkdir()
        self.git("init", "--initial-branch=foreign", cwd=foreign)
        (foreign / "src").mkdir()
        (foreign / "src/a.py").write_text("FOREIGN = True\n")
        relative = os.path.relpath(foreign, self.task / "T-02-beta")
        self.write(TASK / "T-02-beta/description.md", LEAF.replace("## Context\n", f"## Context\nworking_dir: {relative}\n"))
        self.write(TASK / "state.md", STATE.replace("target_files: src/b.py", "target_files: src/a.py"))
        self.specimen()
        self.fix()
        recheck = self.prepare()["recheck"]
        self.assertEqual(recheck["minimum_scope"], "finding-led")
        self.assertNotIn("cross-leaf-change", recheck["reasons"])

    def test_accepted_dirty_and_unavailable_prior_subjects_force_full_scope(self) -> None:
        import copy

        path, prior = self.specimen(mark=False)
        for reason in ("prior-accepted", "prior-subject-dirty", "prior-subject-unavailable"):
            with self.subTest(reason=reason):
                record = copy.deepcopy(prior)
                if reason == "prior-accepted":
                    record.update(verdict="DONE", findings=[])
                elif reason == "prior-subject-dirty":
                    record["subject"]["clean"] = False
                else:
                    record["subject"]["head"] = "f" * len(self.head)
                unsigned = {key: value for key, value in record["subject"].items() if key != "subject_digest"}
                record["subject"]["subject_digest"] = digest(canonical(unsigned))
                self.seal(record, path)
                self.write(TASK / "state.md", STATE)
                self.mark(path, record)
                recheck = self.prepare()["recheck"]
                self.assertEqual(recheck["reasons"], [reason])
                self.assertEqual(recheck["minimum_scope"], "full-leaf")

    def test_task_review_surface_expansion_and_composite_always_widen(self) -> None:
        self.specimen(level="task", step="review")
        recheck = self.prepare(level="task", step="review", listed=("src/a.py", "tests/test_a.py", "src/b.py"))["recheck"]
        self.assertEqual(recheck["minimum_scope"], "full-task")
        self.assertEqual(recheck["reasons"], ["review-surface-expanded"])
        self.assertEqual(recheck["open_findings"], ["task/F1"])
        self.specimen(level="composite")
        recheck = self.prepare(level="composite")["recheck"]
        self.assertEqual(recheck["minimum_scope"], "full-integration")
        self.assertEqual(recheck["reasons"], ["merged-result"])
        self.assertEqual(recheck["open_findings"], ["T-01/F1"])

    def test_task_history_selects_each_step_independently_with_shared_sequence(self) -> None:
        self.specimen(level="task", step="contract", number=1)
        self.specimen(level="task", step="review", number=2)
        contract = self.prepare(level="task", step="contract")["recheck"]
        review = self.prepare(level="task", step="review")["recheck"]
        self.assertIsNotNone(contract["prior"])
        self.assertIsNotNone(review["prior"])
        self.assertEqual(contract["prior"]["seq"], 1)
        self.assertEqual(review["prior"]["seq"], 2)
        self.assertEqual(contract["minimum_scope"], "finding-led")
        self.assertEqual(review["minimum_scope"], "finding-led")
        draft = self.answered(self.prepare(level="task"), self.receipts())
        body, _ = self.publish(draft, level="task")
        self.assertEqual(body["seq"], 3)

    def test_invalid_newer_history_retains_the_valid_prior_and_its_findings(self) -> None:
        path, _ = self.specimen()
        damaged = path.with_name("2.json")
        for content in (b"{", b"{}", b'{"kind":"review_record","kind":"review_record"}'):
            with self.subTest(content=content):
                damaged.write_bytes(content)
                recheck = self.prepare()["recheck"]
                self.assertEqual(recheck["reasons"], ["prior-record-invalid"])
                self.assertIsNotNone(recheck["prior"])
                self.assertEqual(recheck["prior"]["seq"], 1)
                self.assertEqual(recheck["open_findings"], ["T-01/F1"])

    def test_last_marker_across_notes_groups_controls_prior_eligibility(self) -> None:
        path, prior = self.specimen(mark=False)
        marker = self.marker(path, prior)
        for tail, expected in ((marker, []), (marker + "; verification: review T-01 check none — disabled", ["prior-not-latest"]),
                               (marker[:-1] + ("0" if marker[-1] != "0" else "1"), ["prior-not-latest"]),
                               ("unrelated note", ["prior-not-latest"])):
            with self.subTest(tail=tail):
                state = STATE.replace("  notes: tdd: red digest — AC-1 → test_f",
                    "  notes: earlier; verification: review T-01 check none — helper-error\n"
                    "  notes: later\n    continued; " + tail)
                self.write(TASK / "state.md", state)
                self.assertEqual(self.prepare()["recheck"]["reasons"], expected)

    def test_history_snapshot_ignores_temporary_names_but_binds_every_record_byte(self) -> None:
        path, _ = self.specimen()
        first = self.prepare()
        path.with_name(".tmp-123-0123456789abcdef").write_bytes(b"unfinished")
        path.with_name("01.json").write_bytes(b"not a record name")
        path.with_name("notes.json").write_bytes(b"not a record name")
        self.assertEqual(first["history_digest"], self.prepare()["history_digest"])
        path.with_name("3.json").write_bytes(b"broken")
        second = self.prepare()
        self.assertNotEqual(first["history_digest"], second["history_digest"])
        path.with_name("3.json").write_bytes(b"other broken bytes")
        self.assertNotEqual(second["history_digest"], self.prepare()["history_digest"])

    def test_publication_advances_above_highest_regular_even_invalid_record(self) -> None:
        path, _ = self.specimen()
        path.with_name("9.json").write_bytes(b"broken")
        draft = self.answered(self.prepare(), self.receipts())
        body, _ = self.publish(draft)
        self.assertEqual(body["seq"], 10)

    def test_dangling_record_name_is_a_conflict_never_an_overwrite_or_skip(self) -> None:
        path, _ = self.specimen()
        conflict = path.with_name("2.json")
        conflict.symlink_to(self.root / "missing")
        draft = self.answered(self.prepare(), self.receipts())
        draft_path = self.draft_file(draft)
        before = snapshot(self.repo)
        self.invoke(self.record_args(draft_path), status=3, error="record-conflict")
        self.assertEqual(snapshot(self.repo), before)
        self.assertFalse(path.with_name("3.json").exists())

    def test_store_symlinks_are_refused_without_writing_outside_task(self) -> None:
        receipts = self.receipts()
        draft = self.draft(self.prepare(), receipts)
        draft_path = self.root / "draft.json"
        draft_path.write_bytes(canonical(draft))
        outside = self.root / "outside"
        outside.mkdir()
        (self.task / "verification").symlink_to(outside, target_is_directory=True)
        before = snapshot(self.root)
        self.invoke(self.record_args(draft_path), status=3, error="store-unwritable")
        self.assertEqual(snapshot(self.root), before)

    def test_fresh_history_makes_a_second_prepared_draft_stale_before_marker_write(self) -> None:
        draft = self.draft(self.prepare(), self.receipts())
        body, _ = self.publish(draft)
        original = Path(body["record_path"]).read_bytes()
        self.refuse(draft, "preparation-stale")
        self.assertEqual(Path(body["record_path"]).read_bytes(), original)
        self.assertFalse(Path(body["record_path"]).with_name("2.json").exists())

    def test_two_prepared_writers_conflict_at_the_reserved_sequence(self) -> None:
        import time

        draft = self.draft(self.prepare(), self.receipts())
        path = self.draft_file(draft)
        driver = '''import os, pathlib, sys
ready = pathlib.Path(sys.argv[1])
stage = sys.argv[2]
sys.path.insert(0, sys.argv[3])
import scoped_verification_engine as engine
original_link = os.link
original_evidence = engine.receipt_evidence
def reserved():
    ready.write_text("reserved")
    if sys.stdin.buffer.read(1) != b"x":
        raise RuntimeError("Fixture publication gate closed")
def publication_link(source, destination, *args, **kwargs):
    if stage == "publish" and str(destination).endswith(".json") and "/reviews/" in str(destination):
        reserved()
    return original_link(source, destination, *args, **kwargs)
def receipt_evidence(repo, receipt, *args, **kwargs):
    result = original_evidence(repo, receipt, *args, **kwargs)
    if stage == "after-receipts" and receipt["check"] == "lint":
        reserved()
    return result
os.link = publication_link
engine.receipt_evidence = receipt_evidence
raise SystemExit(engine.dispatch(sys.argv[4:]))
'''
        processes = []
        try:
            for index, stage in enumerate(("publish", "after-receipts")):
                ready = self.root / f"writer-{index}"
                process = subprocess.Popen([sys.executable, "-I", "-B", "-c", driver,
                    str(ready), stage, str(HELPER.parent), *self.record_args(path)], cwd=self.repo,
                    env=self.env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                processes.append(process)
                deadline = time.monotonic() + 10
                while not ready.exists() and process.poll() is None and time.monotonic() < deadline:
                    time.sleep(0.01)
                if not ready.exists() and process.poll() is not None:
                    output, error = process.communicate()
                    self.fail(f"Record did not reach its publication boundary: {output!r}; {error!r}")
                self.assertTrue(ready.exists(), "Writer did not reserve a record within ten seconds")
            first_output, first_error = processes[0].communicate(b"x", timeout=20)
            self.assertEqual(processes[0].returncode, 0, first_output + first_error)
            first = json.loads(first_output)
            published = Path(first["record_path"])
            original = published.read_bytes()
            second_output, second_error = processes[1].communicate(b"x", timeout=20)
            self.assertEqual(processes[1].returncode, 3, second_output + second_error)
            self.assertEqual(json.loads(second_output)["error"], "record-conflict")
            self.assertEqual(published.read_bytes(), original)
            self.assertFalse(published.with_name("2.json").exists())
        finally:
            for process in processes:
                if process.poll() is None:
                    process.kill()
                    process.communicate(timeout=10)

    def test_history_digest_and_prior_validation_use_the_same_sampled_bytes(self) -> None:
        path, prior = self.specimen()
        raw = path.read_bytes()
        baseline = self.prepare()
        marker = self.root / "sampled"
        driver = '''import os, pathlib, runpy, sys
target, marker = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
identity = target.stat()
original_fdopen = os.fdopen
class SampledStream:
    def __init__(self, stream):
        self.stream = stream
    def __enter__(self):
        self.stream.__enter__()
        return self
    def __exit__(self, *args):
        return self.stream.__exit__(*args)
    def __getattr__(self, name):
        return getattr(self.stream, name)
    def read(self, *args):
        data = self.stream.read(*args)
        if not marker.exists():
            marker.write_text("sampled")
            target.write_bytes(b"changed after sampling")
        return data
def sampled_fdopen(descriptor, *args, **kwargs):
    info = os.fstat(descriptor)
    stream = original_fdopen(descriptor, *args, **kwargs)
    if (info.st_dev, info.st_ino) == (identity.st_dev, identity.st_ino):
        return SampledStream(stream)
    return stream
os.fdopen = sampled_fdopen
sys.argv = sys.argv[3:]
runpy.run_path(sys.argv[0], run_name="__main__")
'''
        result = subprocess.run([sys.executable, "-I", "-B", "-c", driver,
            str(path), str(marker), str(HELPER), *self.arguments()], cwd=self.repo,
            env=self.env, capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(marker.exists(), "Preparation did not sample the published history")
        preparation = json.loads(result.stdout)["preparation"]
        self.assertEqual(preparation["history_digest"], baseline["history_digest"])
        self.assertEqual(preparation["recheck"]["reasons"], [])
        self.assertEqual(preparation["recheck"]["prior"], {
            "path": str(path), "file_sha256": digest(raw), "record_digest": prior["record_digest"],
            "seq": 1, "verdict": "NEEDS WORK"})

    def test_owner_acceptance_resolves_only_allowed_decision_sections(self) -> None:
        path, prior = self.specimen()
        base_state = (self.task / "state.md").read_text()
        for heading in ("## Task Analysis\n### Assumptions", "## Issue List\n### Deferred", "## Open Questions (batch)"):
            with self.subTest(heading=heading):
                state = base_state + "\n" + heading + "\n- owner: T-01/F1 accepted as intended\n"
                self.write(TASK / "state.md", state)
                line = len(state.splitlines())
                draft = self.answered(self.prepare(), self.receipts())
                draft["outcomes"] = [{"finding": "T-01/F1", "outcome": "owner-accepted",
                                      "evidence": ["Owner disposition checked."], "decision": f"task:state.md:{line}"}]
                self.publish(draft)
                # Each variant starts from the same independent prior record.
                for added in path.parent.glob("*.json"):
                    if added != path:
                        added.unlink()
                self.seal(prior, path)

    def test_owner_decision_references_reject_reviewer_sections_missing_lines_and_other_files(self) -> None:
        self.specimen()
        state = (self.task / "state.md").read_text() + "\n## Code Review\n- owner: T-01/F1 accepted as intended\n"
        self.write(TASK / "state.md", state)
        draft = self.answered(self.prepare(), self.receipts())
        for decision in (None, f"task:state.md:{len(state.splitlines())}", "task:state.md:9999",
                         "task:verification/drafts/review.json:1", "ai:adr/../state.md:1"):
            with self.subTest(decision=decision):
                draft["outcomes"] = [{"finding": "T-01/F1", "outcome": "owner-accepted",
                                      "evidence": ["Disposition claimed."], "decision": decision}]
                self.refuse(draft, "owner-decision-unreferenced")

    def test_adr_owner_decision_must_exist_and_name_the_finding(self) -> None:
        self.specimen()
        self.write(".ai/adr/accepted.md", "# Accepted disposition\n- owner: T-01/F1 accepted as intended\n")
        draft = self.answered(self.prepare(), self.receipts())
        outcome = {"finding": "T-01/F1", "outcome": "owner-accepted", "evidence": ["Owner decision read."],
                   "decision": "ai:adr/accepted.md:1"}
        draft["outcomes"] = [outcome]
        self.refuse(draft, "owner-decision-unreferenced")
        outcome["decision"] = "ai:adr/accepted.md:2"
        self.publish(draft)

    def test_owner_decision_pending_blocks_done_but_allows_needs_work(self) -> None:
        self.specimen()
        draft = self.answered(self.prepare(), self.receipts())
        finding = self.finding()
        finding["status"] = "owner-decision"
        draft["findings"] = [finding]
        draft["outcomes"] = [{"finding": finding["id"], "outcome": "owner-decision",
                              "evidence": ["The owner must decide."], "decision": None}]
        self.refuse(draft, "verdict-inconsistent")
        draft["verdict"] = "NEEDS WORK"
        self.publish(draft)

    def test_new_finding_numbers_and_recurrence_references_use_complete_scope_history(self) -> None:
        path, prior = self.specimen(mark=False)
        prior["findings"][0]["id"] = "T-01/F7"
        self.seal(prior, path)
        self.mark(path, prior)
        draft = self.answered(self.prepare(), self.receipts())
        for finding in (self.finding(1), self.finding(8) | {"same_as": "T-01/F99"},
                        self.finding(8) | {"status": "owner-accepted", "decision": "task:state.md:1"}):
            with self.subTest(finding=finding):
                self.refuse(draft | {"findings": [finding], "verdict": "NEEDS WORK"}, "finding-id-invalid")
        draft.update(findings=[self.finding(8) | {"same_as": "T-01/F7"}], verdict="NEEDS WORK")
        self.publish(draft)

    def test_deleted_fix_diff_uses_prior_head_without_a_base(self) -> None:
        self.specimen(base=False)
        (self.repo / "src/a.py").unlink()
        prep = self.prepare(base=False)
        self.assertEqual(prep["recheck"]["minimum_scope"], "finding-led")
        self.assertEqual(prep["recheck"]["fix_diff"], [{"status": "D", "path": "src/a.py", "sha256": None}])
        self.assertEqual(prep["recheck"]["prior"]["seq"], 1)


class ReviewDefensiveTests(unittest.TestCase):
    """Reject invalid review evidence and preserve structured CLI failures."""

    setUp = PreparationTests.setUp
    write = PreparationTests.write
    git = PreparationTests.git
    arguments = PreparationTests.arguments
    invoke = PreparationTests.invoke
    prepare = PreparationTests.prepare
    run_args = CheckRunTests.run_args
    run_check = CheckRunTests.run_check
    store = CheckRunTests.store
    receipts = ReviewRecordTests.receipts
    finding = ReviewRecordTests.finding
    draft = ReviewRecordTests.draft
    draft_file = ReviewRecordTests.draft_file
    record_args = ReviewRecordTests.record_args
    publish = ReviewRecordTests.publish
    refuse = ReviewRecordTests.refuse
    seal = ReviewRecordTests.seal
    marker = ReviewRecordTests.marker
    mark = ReviewRecordTests.mark
    specimen = ReviewRecordTests.specimen
    answered = ReviewRecordTests.answered

    def test_pathless_inspection_requires_both_a_source_and_an_observation(self) -> None:
        for note in ("OK", "The return value is 1.", "The leaf acceptance criterion."):
            with self.subTest(note=note):
                draft = self.draft(self.prepare(), self.receipts())
                draft["obligations"][0].update(evidence_paths=[], note=note)
                self.refuse(draft, "evidence-missing")

    def test_pathless_inspection_accepts_plain_prose_with_source_and_observation(self) -> None:
        draft = self.draft(self.prepare(), self.receipts())
        draft["obligations"][0].update(evidence_paths=[], note=(
            "The leaf acceptance criteria were examined; the first requirement is satisfied "
            "by the current implementation."))
        self.publish(draft)

    def test_escaped_unpaired_surrogates_produce_one_canonical_json_error(self) -> None:
        for location in ("reviewed_paths", "evidence_paths"):
            with self.subTest(location=location):
                draft = self.draft(self.prepare(), self.receipts())
                invalid_path = "src/\ud800.py"
                if location == "reviewed_paths":
                    draft["reviewed_paths"] = sorted([*draft["reviewed_paths"], invalid_path])
                else:
                    draft["obligations"][0]["evidence_paths"] = [{"path": invalid_path, "sha256": None}]
                path = self.task / "verification/drafts/unicode.json"
                path.parent.mkdir(parents=True, exist_ok=True)
                # The file is valid UTF-8 JSON; only its decoded path is not a Unicode scalar string.
                path.write_bytes((json.dumps(draft, ensure_ascii=True, sort_keys=True,
                                            separators=(",", ":")) + "\n").encode("utf-8"))
                before = snapshot(self.repo)
                result = subprocess.run([sys.executable, "-I", str(HELPER), *self.record_args(path)],
                                        cwd=self.repo, env=self.env, capture_output=True, timeout=20)
                self.assertEqual(len(result.stdout.splitlines()), 1,
                                 f"Expected one JSON error line; stderr={result.stderr!r}")
                try:
                    body = json.loads(result.stdout.decode("utf-8"))
                    expected = canonical(body)
                except (ValueError, UnicodeError) as exc:
                    self.fail(f"The CLI error is not canonical UTF-8 JSON: {exc}")
                self.assertEqual(result.stdout, expected)
                self.assertIn(result.returncode, (1, 2))
                self.assertIs(body["ok"], False)
                self.assertEqual(body["subcommand"], "record")
                self.assertIsInstance(body["error"], str)
                self.assertIsInstance(body["detail"], str)
                self.assertTrue(body["detail"])
                self.assertNotIn(b"Traceback", result.stderr)
                self.assertEqual(snapshot(self.repo), before)

    def test_resealed_impossible_history_is_invalid_without_selecting_a_prior(self) -> None:
        import copy

        path, original = self.specimen(mark=False)
        variants = ("first-review-closed", "future-prior", "invalid-date", "invalid-time", "missing-full-reasons")
        for variant in variants:
            with self.subTest(variant=variant):
                record = copy.deepcopy(original)
                if variant == "first-review-closed":
                    record["findings"][0]["status"] = "resolved"
                    record["verdict"] = "DONE"
                elif variant == "future-prior":
                    record["recheck"]["prior"] = {
                        "path": str(path.with_name("999.json")), "file_sha256": digest(path.read_bytes()),
                        "record_digest": original["record_digest"], "seq": 999, "verdict": "NEEDS WORK"}
                    record["recheck"]["reasons"] = ["prior-not-latest"]
                    record["expansion_reasons"] = ["prior-not-latest"]
                elif variant == "invalid-date":
                    record["created_at"] = "2026-02-30T10:30:00Z"
                elif variant == "invalid-time":
                    record["created_at"] = "2026-12-07T25:00:00Z"
                else:
                    record["recheck"]["reasons"] = []
                    record["expansion_reasons"] = []
                self.seal(record, path)
                self.write(TASK / "state.md", STATE)
                self.mark(path, record)
                before = snapshot(self.repo)
                recheck = self.prepare()["recheck"]
                self.assertEqual(snapshot(self.repo), before)
                self.assertEqual(recheck["reasons"], ["prior-record-invalid"])
                self.assertIsNone(recheck["prior"])
                self.assertEqual(recheck["open_findings"], [])
                self.assertEqual(recheck["minimum_scope"], "full-leaf")

    def test_adr_symlink_cannot_turn_a_reviewer_draft_into_an_owner_decision(self) -> None:
        self.specimen()
        target = self.task / "verification/drafts/claimed-decision.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("- owner: T-01/F1 accepted as intended\n", encoding="utf-8")
        adr = self.repo / ".ai/adr/accepted.md"
        adr.parent.mkdir(parents=True)
        adr.symlink_to(target)
        draft = self.answered(self.prepare(), self.receipts())
        draft["outcomes"] = [{"finding": "T-01/F1", "outcome": "owner-accepted",
                              "evidence": ["Disposition claimed through the ADR name."],
                              "decision": "ai:adr/accepted.md:1"}]
        self.refuse(draft, "owner-decision-unreferenced")

    def test_official_state_symlink_cannot_authorize_a_reviewer_owned_decision(self) -> None:
        self.specimen()
        state = self.task / "state.md"
        content = state.read_text() + "\n## Task Analysis\n### Assumptions\n- owner: T-01/F1 accepted as intended\n"
        target = self.task / "verification/drafts/claimed-state.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        state.unlink()
        state.symlink_to(target)
        draft = self.answered(self.prepare(), self.receipts())
        draft["outcomes"] = [{"finding": "T-01/F1", "outcome": "owner-accepted",
                              "evidence": ["Disposition claimed through the official state name."],
                              "decision": f"task:state.md:{len(content.splitlines())}"}]
        self.refuse(draft, "owner-decision-unreferenced")

    def test_non_string_owner_decisions_keep_the_specific_refusal_reason(self) -> None:
        self.specimen()
        draft = self.answered(self.prepare(), self.receipts())
        for decision in (7, False, [], {}):
            with self.subTest(decision=decision):
                draft["outcomes"] = [{"finding": "T-01/F1", "outcome": "owner-accepted",
                                      "evidence": ["Disposition claimed with an invalid reference."],
                                      "decision": decision}]
                self.refuse(draft, "owner-decision-unreferenced")

    def test_unknown_audit_outcomes_keep_the_specific_refusal_reason(self) -> None:
        receipts = self.receipts()
        for level in ("leaf", "task", "composite"):
            with self.subTest(level=level):
                draft = self.draft(self.prepare(level=level), receipts)
                draft["tdd_audit"]["outcome"] = "skipped"
                self.refuse(draft, "tdd-audit-invalid", level=level)


class ReviewEvidenceBoundaryTests(unittest.TestCase):
    """Keep prose evidence and error serialization consistent at public boundaries."""

    setUp = PreparationTests.setUp
    write = PreparationTests.write
    git = PreparationTests.git
    arguments = PreparationTests.arguments
    invoke = PreparationTests.invoke
    prepare = PreparationTests.prepare
    run_args = CheckRunTests.run_args
    run_check = CheckRunTests.run_check
    store = CheckRunTests.store
    receipts = ReviewRecordTests.receipts
    finding = ReviewRecordTests.finding
    draft = ReviewRecordTests.draft
    draft_file = ReviewRecordTests.draft_file
    record_args = ReviewRecordTests.record_args
    publish = ReviewRecordTests.publish
    seal = ReviewRecordTests.seal
    marker = ReviewRecordTests.marker
    mark = ReviewRecordTests.mark
    specimen = ReviewRecordTests.specimen

    def test_leaf_description_prose_with_an_observation_publishes(self) -> None:
        notes = (
            "The implementation returns 1, as required by the leaf description.",
            "The leaf description requires a return value of 1 and the implementation returns 1.",
        )
        for note in notes:
            with self.subTest(note=note):
                draft = self.draft(self.prepare(), self.receipts())
                draft["obligations"][0].update(evidence_paths=[], note=note)
                self.publish(draft)

    def test_resealed_pathless_ok_note_authorizes_neither_recheck_nor_receipt_reuse(self) -> None:
        path, record = self.specimen(mark=False)
        record["obligations"][0].update(evidence_paths=[], note="OK")
        self.seal(record, path)
        self.mark(path, record)
        before = snapshot(self.repo)
        recheck = self.prepare()["recheck"]
        self.assertEqual(snapshot(self.repo), before)
        check, _ = self.run_check()
        self.assertEqual(recheck["reasons"], ["prior-record-invalid"],
                         f"Invalid inspection note selected scope {recheck['minimum_scope']} "
                         f"and receipt action {check['action']}")
        self.assertIsNone(recheck["prior"])
        self.assertEqual(recheck["minimum_scope"], "full-leaf")
        self.assertEqual(recheck["carry_eligible"], [])
        self.assertEqual(check["action"], "executed")
        self.assertIn("not-referenced", check["reuse_refused"])

    def test_raw_non_utf8_listed_arguments_always_return_canonical_json_errors(self) -> None:
        for listed in (b"src/bad\xff.py", b"../bad\xff.py"):
            with self.subTest(listed=listed):
                args = [os.fsencode(value) for value in self.arguments(listed=())]
                before = snapshot(self.repo)
                result = subprocess.run([os.fsencode(sys.executable), b"-I", os.fsencode(HELPER),
                                         *args, b"--listed", listed], cwd=self.repo, env=self.env,
                                        capture_output=True, timeout=20)
                self.assertEqual(len(result.stdout.splitlines()), 1,
                                 f"Expected one JSON error line; stderr={result.stderr!r}")
                try:
                    body = json.loads(result.stdout.decode("utf-8"))
                    expected = canonical(body)
                except (ValueError, UnicodeError) as exc:
                    self.fail(f"The CLI error is not canonical UTF-8 JSON: {exc}")
                self.assertEqual(result.stdout, expected)
                self.assertEqual(result.returncode, 2)
                self.assertIs(body["ok"], False)
                self.assertEqual(body["subcommand"], "prepare")
                self.assertEqual(body["error"], "path-invalid")
                self.assertIsInstance(body["detail"], str)
                self.assertTrue(body["detail"])
                self.assertNotIn(b"Traceback", result.stderr)
                self.assertEqual(snapshot(self.repo), before)


# Public instruction contracts: fixed lines are pinned independently of the source
# under test; semantic clauses are checked within their owning sections.
VERIFICATION_ANCHORS = (
    (
        'Availability: use the scoped-verification helper only when ORCHESTRAIL_HOME is set, the helper '
        'is readable and its version subcommand exits 0, and only when every file of the review lies in '
        'the git work tree of --work; the checks resolve to its local runbook and working directory, '
        'and wrapping preserves every check’s authorization and native controls. Otherwise follow full '
        'review and append the verification none entry with its reason.'
    ),
    (
        'Order: run every defined check with run --reuse, then prepare, review and record. After '
        'publication, write the leaf or composite verdict or upsert the task review section. The task '
        'review record carries a null verdict. Append the verification entry last. Never run build. '
        'When the caller owns publication, return the draft for the coordinator handoff.'
    ),
    (
        'Obligations: every obligation prepare lists ends verified, carried, unverified or failed; only '
        'verified or carried counts as met.'
    ),
    (
        'Checks: with or without the helper, a defined test, lint or typecheck check that exits '
        'non-zero is a finding of at least important severity naming that check; a defined check that '
        'cannot start, is ended by a signal or loses its captured output is a blocker: set blocker:, '
        'write no verdict, append the none entry with reason blocked, and stop.'
    ),
    (
        'Mutation: compare working-tree inputs before and after each check, using receipt tree digests '
        'or native path, mode and byte snapshots. Before publishing a result, confirm each required '
        'check still matches the current inputs. After the first change, refresh stale results and '
        'repeat affected inspection. Execute any check at most twice. A second input change in the same '
        'review or a result that stays stale blocks the review with no verdict and no further launch.'
    ),
    (
        'Record: the review publisher runs record before writing a verdict. Correct or widen a refused '
        'draft once. On a second refusal, finish in full scope using the fallback procedure.'
    ),
    (
        'Fallback: use a full review. Retain current check evidence. Execute a check through its '
        'permitted native path after a verified preflight refusal before any check launch attempt. '
        'Block on a known start error or a possibly started check without usable evidence. On record '
        'conflict read the latest publication and leave it intact.'
    ),
    (
        'Handoff: return the draft and state delta when the caller owns publication. The caller checks '
        'the pinned review identity and workspace, saves the draft, and records before applying the '
        'delta. One fresh reviewer may correct a refused draft.'
    ),
    (
        'Tier: the only verification tier is standard; any other tier needs a recorded owner decision '
        'backed by an independent comparison.'
    ),
    (
        'Reviewer inputs: read all obligations, the complete change manifest, the scoped paths in full, '
        "judged evidence paths, test files, TDD notes and any prior record. Keep the Implementer's "
        'reasoning, report and self-assessment outside review.'
    ),
    (
        'Reuse: only the helper decides reuse, for identical inputs; a refused, damaged or conflicting '
        'receipt means the check runs again.'
    ),
    (
        'Declaration: list a check in reusable: only when the receipt captures every material input. '
        'Run checks that depend on unaccounted tools, ignored files, clocks, randomness or external '
        'services fresh.'
    ),
    (
        'Recheck: give each open prior finding exactly one outcome. In finding-led scope review all '
        'fix-diff paths and listed obligations; carry only carry-eligible obligations.'
    ),
    (
        'Expansion: use the full scope when prepare requires it or when any fix-diff path changes an '
        'interface or a shared invariant or has unknown impact; you may widen, never narrow.'
    ),
    (
        "Merged results: review a composite in full on its current combined tree; a child's verdict "
        'never stands for it.'
    ),
)
REVIEW_ROUTES = ("atomic-validation-check", "validation-contract", "validation-review",
                 "composite-validation")
VERIFICATION_LOAD_ROUTES = REVIEW_ROUTES + ("validation-execute-fixes", "validation")
FALLBACK_SENTENCE = (
    "When scoped verification falls back, follow the full review and check classification in "
    "`contract-verification → ## Review procedure` and append the verification entry for the observed outcome."
)


class ReviewWorkflowContractTests(unittest.TestCase):
    """Review source contracts preserve independent gates across every entry route."""

    def source(self, path: str) -> str:
        target = SOURCE / path
        self.assertTrue(target.is_file(), f"Missing instruction source: {path}")
        return target.read_text(encoding="utf-8")

    def workflow(self, name: str) -> str:
        return self.source(f"workflows/{name}.md")

    def rule(self) -> str:
        return self.source("rules/contract-verification.md")

    def section(self, text: str, heading: str) -> str:
        lines = text.splitlines()
        self.assertEqual(lines.count(heading), 1, f"Expected one {heading}")
        level = len(heading) - len(heading.lstrip("#"))
        body = []
        fence = None
        for line in lines[lines.index(heading) + 1:]:
            if line.startswith(("```", "~~~")):
                fence = None if fence else line[:3]
            elif fence is None and re.match(r"^#{1," + str(level) + r"} ", line):
                break
            body.append(line)
        return "\n".join(body)

    def contains(self, text: str, *clauses: str) -> None:
        flat = " ".join(text.split())
        for clause in clauses:
            with self.subTest(clause=clause):
                self.assertTrue(" ".join(clause.split()) in flat, f"Missing contract clause: {clause}")

    def ordered(self, text: str, *clauses: str) -> None:
        flat = " ".join(text.split())
        offset = 0
        for clause in clauses:
            needle = " ".join(clause.split())
            index = flat.find(needle, offset)
            self.assertNotEqual(index, -1, f"Missing or out of order: {clause}")
            offset = index + len(needle)

    def test_rule_front_matter_anchors_and_word_budget(self) -> None:
        text = self.rule()
        self.assertEqual(text.split("---", 2)[1].strip().splitlines(), [
            "description: Scoped verification — coverage, checks, reuse, records and recheck",
            "load: on-demand",
        ])
        self.assertEqual([line for line in text.splitlines() if line.startswith("## ")], [
            "## Review procedure", "## Reviewer inputs", "## Reuse", "## Recheck",
        ])
        for line in VERIFICATION_ANCHORS:
            with self.subTest(anchor=line.split(":", 1)[0]):
                self.assertEqual(text.splitlines().count(line), 1)
        self.assertLessEqual(len(text.split()), 700)

    def test_review_routes_load_the_whole_rule_once_as_mandatory(self) -> None:
        for name in VERIFICATION_LOAD_ROUTES:
            with self.subTest(workflow=name):
                metadata = self.workflow(name).split("---", 2)[1]
                mandatory = metadata.split("  mandatory:\n", 1)[1].split("  conditional:", 1)[0]
                line = "    - path: rules/contract-verification.md"
                self.assertEqual(metadata.splitlines().count(line), 1)
                self.assertIn(line, mandatory.splitlines())
                following = mandatory.split(line, 1)[1].splitlines()
                self.assertFalse(len(following) > 1 and following[1].startswith("      sections:"))

    def test_review_routes_preserve_fallback_classification_and_protocol_operations(self) -> None:
        for name in REVIEW_ROUTES:
            with self.subTest(workflow=name):
                text = self.workflow(name)
                self.contains(text, FALLBACK_SENTENCE, "run --reuse", "prepare", "record")
                for retired in ("reported as evidence gaps; do not claim", "report unavailable checks."):
                    self.assertNotIn(retired, " ".join(text.split()))

    def test_leaf_resolves_scope_after_checks_and_before_semantic_inspection(self) -> None:
        text = self.workflow("atomic-validation-check")
        bootstrap = self.section(text, "## Context Bootstrap")
        self.contains(bootstrap, "contract-verification → ## Review procedure", "--scope-key <T-XX>",
                      "--description", "--base <base_commit>", "--listed", "target_files:",
                      "--task-contract-hash", "--packet-digest")
        instructions = self.section(text, "## Instructions")
        self.ordered(instructions, "5.", "run --reuse", "prepare", "**Check completeness:**")
        self.contains(instructions, "fix-diff", "evidence", "finding-led", "full", "--listed")
        self.assertNotIn("4. Read changed files", instructions)

    def test_leaf_publication_precedes_verdict_and_marker_follows_verdict_notes(self) -> None:
        text = self.section(self.workflow("atomic-validation-check"), "## Instructions")
        self.ordered(text, "publish the record", "Record the verdict", "On **NEEDS WORK**",
                     "append the DM-8 entry as the last entry of this leaf's notes")
        self.contains(text, "append", "contract-context", "Scope: <scope> (minimum <minimum_scope>; <reasons>)",
                      "Verified obligations", "Unverified obligations", "Evidence", "text@1", "file")
        self.assertNotIn("and in `notes:` list", text)

    def test_leaf_starts_pending_review_atomically_after_guard(self) -> None:
        text = self.workflow("atomic-validation-check")
        self.ordered(text, "## Guard", "atomic-validation: in-progress",
                     "last_action: verification check pending", "5.", "run --reuse")
        self.contains(text, "one state update", "verification check ", "only", "blocker:", "rerun")

    def test_leaf_parent_prioritizes_blocker_and_pending_marker_over_old_resume_action(self) -> None:
        guard = self.section(self.workflow("atomic-validation"), "## Guard")
        self.ordered(guard, "verification check ", "last_action: verification check pending",
                     "| `last_action:`")
        self.contains(guard, "step 1", "/atomic-validation-check")
        self.assertIn("anything else, or absent", guard)

    def test_standalone_proposals_and_closure_stop_before_using_pending_review(self) -> None:
        for name in ("atomic-validation-propose", "atomic-validation-close"):
            with self.subTest(workflow=name):
                guard = self.section(self.workflow(name), "## Guard")
                self.contains(guard, "verification check ", "last_action: verification check pending",
                              "**stop**", "/atomic-validation-check")

    def test_blocked_leaf_and_composite_keep_in_progress_and_write_no_verdict(self) -> None:
        for name, field in (("atomic-validation-check", "atomic-validation"),
                            ("composite-validation", "integration-validation")):
            with self.subTest(workflow=name):
                text = self.workflow(name)
                self.contains(text, "blocker: verification check <name> could not complete — <detail>",
                              f"{field}: in-progress", "no verdict", "none — blocked", "**stop**")
                self.contains(text, "inputs changed on both runs", "inputs changed again during review")

    def test_task_reviews_check_before_preparing_and_inspecting_selected_scope(self) -> None:
        for name, step in (("validation-contract", "contract"), ("validation-review", "review")):
            with self.subTest(workflow=name):
                text = self.workflow(name)
                self.contains(text, "--level task", "--scope-key task", f"--step {step}", "--listed")
                instructions = self.section(text, "## Instructions")
                self.ordered(instructions, "run --reuse", "prepare")
                self.contains(instructions, "working_dir:", "finding-led", "fix-diff", "evidence",
                              "full", "open finding", "interface", "invariant", "unknown")
                self.contains(instructions, "DM-8", "last line", "null")
        contract = self.workflow("validation-contract")
        self.contains(contract, "rereview", "carried", "contract-format: exact",
                      "complete text", "PASS: <observed evidence>")
        self.assertNotIn("2. Read all implementation files", contract)
        self.assertNotIn("2. Read the same task-owned file set", self.workflow("validation-review"))

    def test_task_blockers_mark_downstream_evidence_stale_in_the_same_update(self) -> None:
        for name, section in (("validation-contract", "## Contract Check"),
                               ("validation-review", "## Code Review")):
            with self.subTest(workflow=name):
                text = self.workflow(name)
                self.contains(text, section, "blocked: verification check <name> could not complete — <detail>",
                              "none — blocked", "**stop**", "stale: verification review pending",
                              "same state update", "first non-blank", "## Issue List", "Preserve")
        self.contains(self.workflow("validation-contract"), "## Code Review")

    def test_task_parent_resumes_blocked_or_stale_writers_before_using_prior_decisions(self) -> None:
        guard = self.section(self.workflow("validation"), "## Guard")
        self.contains(guard, "blocked: verification check ", "stale: verification review pending",
                      "first non-blank", "/validation-contract", "/validation-review", "/validation-issues",
                      "successful writer", "completed fixes", "refreshed findings")
        self.ordered(guard, "blocked: verification check ", "On resume, use persisted outputs")
        self.contains(guard, "unassigned", "append", "never discard completed fixes")

    def test_review_guard_rejects_blocked_contract_before_semantic_work(self) -> None:
        guard = self.section(self.workflow("validation-review"), "## Guard")
        self.contains(guard, "## Contract Check", "blocked: verification check ",
                      "first non-blank", "**stop**", "/validation-contract")

    def test_issue_and_fix_guards_reject_blocked_or_stale_evidence_before_decisions(self) -> None:
        for name in ("validation-issues", "validation-create-fixes", "validation-execute-fixes",
                     "validation-finalize"):
            with self.subTest(workflow=name):
                guard = self.section(self.workflow(name), "## Guard")
                self.contains(guard, "blocked: verification check ", "stale: verification review pending",
                              "first non-blank", "**stop**", "## Contract Check", "## Code Review")
                if name != "validation-issues":
                    self.contains(guard, "## Issue List")
        self.contains(self.workflow("validation-issues"), "no issue decisions")
        self.contains(self.workflow("validation-execute-fixes"), "pending", "current approvals")

    def test_task_check_findings_survive_recordless_review_and_issue_deduplication(self) -> None:
        for name, heading in (("validation-contract", "### Check Findings"),
                              ("validation-review", "### Findings")):
            with self.subTest(workflow=name):
                text = self.workflow(name)
                self.contains(text, heading, "check", "working directory", "exit code", "output",
                              "important", "finding id")
        issues = self.section(self.workflow("validation-issues"), "## Instructions")
        self.contains(issues, "### Check Findings", "### Findings", "none", "deduplic")
        self.ordered(issues, "Priority:", "Findings: <ids>")

    def test_recheck_consumers_cite_the_rule_and_runbook_reuse_defaults_empty(self) -> None:
        for name in ("validation", "validation-execute-fixes"):
            with self.subTest(workflow=name):
                self.contains(self.workflow(name), "`contract-verification → ## Recheck`")
        commands = self.section(self.source("templates/.ai/context/runbook.md"), "## Commands")
        self.assertEqual([line for line in commands.splitlines() if line.startswith("reusable:")],
                         ["reusable:"])

    def test_native_fallback_retains_results_and_blocks_uncertain_launches(self) -> None:
        sources = self.rule() + "\n" + "\n".join(self.workflow(name) for name in REVIEW_ROUTES)
        self.contains(sources, "start-error", "started: false", "preflight", "before any check launch attempt",
                      "Retain current check evidence", "possibly started", "no usable", "blocked",
                      "latest", "leave", "intact", "native")

    def test_mutation_policy_bounds_scoped_and_native_checks_and_revalidates_before_publication(self) -> None:
        sources = self.rule() + "\n" + "\n".join(self.workflow(name) for name in REVIEW_ROUTES)
        mutation = next(line for line in VERIFICATION_ANCHORS if line.startswith("Mutation:"))
        self.assertIn(mutation, sources.splitlines())
        self.contains(sources, "tracked", "non-ignored", "paths", "modes", "bytes", "task directory",
                      "no Git", "snapshot", "unverifiable", "current", "twice")

    def test_command_instances_keep_directory_identity_order_and_native_permissions(self) -> None:
        sources = self.rule() + "\n" + "\n".join(self.workflow(name) for name in REVIEW_ROUTES)
        self.contains(sources, "working_dir:", "invocation directory", ".ai/context/runbook.md",
                      "../.ai/context/runbook.md", "parent directory", "undefined", "Deduplicate",
                      "check name", "real execution directory", "exact command value", "directory path bytes",
                      "test", "lint", "typecheck", "none — multi-repository", "exact instance")

    def test_reviewer_inputs_remain_independent_and_do_not_add_loads_to_coordinators(self) -> None:
        sentence = "The Validator's inputs follow `contract-verification → ## Reviewer inputs`."
        for path in ("workflows/spec-run.md", "rules/contract-orchestration-roles.md"):
            with self.subTest(source=path):
                text = self.source(path)
                self.assertEqual(" ".join(text.split()).count(sentence), 1)
                metadata = text.split("---", 2)[1]
                self.assertNotIn("path: rules/contract-verification.md", metadata)
        self.assertIn(next(line for line in VERIFICATION_ANCHORS if line.startswith("Reviewer inputs:")),
                      self.rule().splitlines())

    def test_coordinator_handoff_pins_identity_revalidates_and_publishes_before_delta(self) -> None:
        sources = self.rule() + "\n" + self.workflow("spec-run")
        self.contains(sources, "schema_version", "identity", "draft", "state_delta", "scope_key", "step",
                      "work", "task", "ai_dir", "worktree_root", "worktree_id", "base", "head",
                      "subject_digest", "prepare_argv", "preparation_digest", "verdict", "absolute",
                      "verification/drafts/", "pinned", "revalidat", "stale", "fresh independent reviewer")
        self.contains(sources, "second refusal", "full review")
        state = self.section(self.source("rules/contract-orchestration-state.md"), "## Shared-file discipline")
        self.contains(state, "immutable record", "sequential", "reviewer", "draft", "composite",
                      "orchestrator", "delta", "digest", "caller owns publication", "root")

    def test_composite_keeps_guard_before_checks_full_scope_and_delta_ownership(self) -> None:
        text = self.workflow("composite-validation")
        self.ordered(text, "## Guard", "## Step 1 — Integration check",
                     "integration-validation: in-progress", "run --reuse", "prepare")
        self.contains(text, "--level composite", "--scope-key", "--description", "--listed",
                      "full-integration", "DM-8", "notes", "delta", "verification check ", "only")
        self.contains(text, "do not write the shared files", "The Validator's own leaf block exemption never covers its composite.")

    def test_existing_critical_green_and_single_composite_trigger_gates_remain(self) -> None:
        leaf = self.workflow("atomic-validation-check")
        self.contains(leaf, "Then audit the test set itself:", "**No weakening**", "tdd: red digest",
                      "tdd: test amended", "**`critical`** finding", "Field absent → pre-TDD task.",
                      "**DONE**: all criteria met, no `critical` or `important` bugs.",
                      "**If NEEDS WORK**", "Do not proceed to Step 2.")
        self.contains(self.workflow("validation-contract"), "**Critical-failure stop gate.**",
                      "**stop immediately**", "Wait for explicit user decision.")
        self.contains(self.workflow("validation-review"), "Critical Failures Decision", "continue-marked",
                      "contract-tdd-green", "test amendment")
        callers = set()
        for path in (SOURCE / "workflows").glob("*.md"):
            for line in path.read_text().splitlines():
                if re.search(r"call ./composite-validation", line) and not re.search(
                        r"do \*\*not\*\* call|do not call|never call", line, re.I):
                    callers.add(path.stem)
        self.assertEqual(callers, {"atomic-validation-close"})


class ReviewRefreshGateTests(unittest.TestCase):
    """Review readiness and publication are gated by current evidence in execution order."""

    source = ReviewWorkflowContractTests.source
    workflow = ReviewWorkflowContractTests.workflow
    section = ReviewWorkflowContractTests.section
    contains = ReviewWorkflowContractTests.contains
    ordered = ReviewWorkflowContractTests.ordered

    def paragraph(self, text: str, *clauses: str) -> str:
        """Require related conditions in one instruction, not scattered mentions."""
        paragraphs = [" ".join(part.split()) for part in re.split(r"\n\s*\n", text)]
        matches = [part for part in paragraphs
                   if all(clause.casefold() in part.casefold() for clause in clauses)]
        self.assertTrue(matches, f"No instruction paragraph jointly states: {clauses}")
        return matches[0]

    def approval_sources(self) -> str:
        return "\n\n".join(self.workflow(name) for name in (
            "validation", "validation-create-fixes", "validation-execute-fixes", "validation-finalize"))

    def validator_return(self) -> str:
        text = self.workflow("spec-run")
        self.assertEqual(text.count("**4.3 Validator.**"), 1)
        review = text.split("**4.3 Validator.**", 1)[1].split("**4.4 Composite rollup.**", 1)[0]
        self.assertEqual(review.count("Require its final response"), 1)
        return review.split("Require its final response", 1)[1]

    def test_resume_execution_and_finalization_use_current_approval_readiness(self) -> None:
        cases = (
            ("validation", "## Guard", "or every listed fix is `reviewed`"),
            ("validation-execute-fixes", "## Instructions", "Confirm every Created entry is `reviewed`"),
            ("validation-finalize", "## Guard", "Otherwise every `Created:` entry must have"),
        )
        for name, heading, obsolete in cases:
            with self.subTest(workflow=name):
                body = self.section(self.workflow(name), heading)
                self.contains(body, "current approval readiness", "current approvals")
                self.assertNotIn(obsolete, " ".join(body.split()),
                                 "Historical Created entries must not unconditionally gate current readiness")

        readiness = self.section(self.workflow("validation-execute-fixes"), "### Current approval readiness")
        guard = self.paragraph(readiness, "first non-blank", "## Contract Check", "## Code Review",
                               "## Issue List", "blocked: verification check ",
                               "stale: verification review pending", "**stop**")
        self.ordered(readiness, guard, "Compute current approval readiness from")

    def test_only_revoked_never_started_fixes_without_execution_evidence_are_inactive(self) -> None:
        sources = self.approval_sources()
        exclusion = self.paragraph(sources, "only", "inactive", "revoked", "never-started",
                                   "no execution evidence")
        self.assertRegex(exclusion.casefold(), r"\b(exclud\w*|ignor\w*)\b")
        self.paragraph(sources, "preserve", "history", "Created:", "assignments", "progress")
        self.paragraph(sources, "inactive", "derived", "not a persisted status")

    def test_grouped_fix_execution_requires_every_assigned_issue_to_remain_approved(self) -> None:
        self.paragraph(self.approval_sources(), "grouped", "every issue", "current approvals", "**stop**")
        instructions = self.section(self.workflow("validation-execute-fixes"), "## Instructions")
        self.ordered(instructions, "current approval readiness", "3. For each ready fix:")
        self.contains(instructions, "all assigned issues", "current approvals")

    def test_unapproved_started_or_uncertain_work_stops_instead_of_being_excluded(self) -> None:
        self.paragraph(self.approval_sources(), "unapproved", "started", "uncertain", "**stop**")
        for name, heading in (("validation-create-fixes", "## Instructions"),
                              ("validation-execute-fixes", "## Instructions"),
                              ("validation-finalize", "## Guard")):
            with self.subTest(workflow=name):
                self.contains(self.section(self.workflow(name), heading), "current approval readiness")

    def test_empty_current_approvals_with_history_do_not_depend_on_zero_created_count(self) -> None:
        instructions = self.section(self.workflow("validation-create-fixes"), "## Instructions")
        self.assertIn("**Empty-Approved early exit.**", instructions)
        empty_branch = instructions.split("**Empty-Approved early exit.**", 1)[1].split("1b.", 1)[0]
        self.contains(empty_branch, "current approval readiness", "history", "current approvals")
        self.assertNotIn("The `fixes-count: 0` field", " ".join(empty_branch.split()))
        self.paragraph(empty_branch, "preserve", "Created:", "fixes-count")
        self.paragraph(empty_branch, "inactive", "finalization")

    def test_composite_membership_excludes_only_the_same_inactive_historical_fixes(self) -> None:
        close = self.section(self.workflow("atomic-validation-close"), "## Instructions")
        self.assertIn("5. **Composite integration-validation trigger", close)
        trigger = close.split("5. **Composite integration-validation trigger", 1)[1].split("6. Report:", 1)[0]
        guard = self.section(self.workflow("composite-validation"), "## Guard")
        for name, body in (("atomic-validation-close step 5", trigger), ("composite-validation Guard", guard)):
            with self.subTest(workflow=name):
                self.contains(body, "current approval readiness", "active children", "inactive historical",
                              "children:", "preserve")
                self.assertNotIn("For each child: check", body)
                self.assertNotIn("If ALL siblings have", body)
                self.paragraph(body, "active", "ordinary", "approved", "completed")

    def test_current_tree_integration_reuses_the_existing_trigger_without_reclosing_a_child(self) -> None:
        close = self.workflow("atomic-validation-close")
        guard = self.section(close, "## Guard")
        self.paragraph(guard, "already reviewed", "active child", "step 5", "without re-closing")
        self.ordered(guard, "step 5", "2. If block has `atomic-validation: complete`")
        self.contains(guard, "skip steps 1–4", "current tree")
        for name, heading in (("validation-execute-fixes", "## Instructions"),
                              ("validation-finalize", "## Guard")):
            with self.subTest(workflow=name):
                self.paragraph(self.section(self.workflow(name), heading), "current tree",
                               "/atomic-validation-close", "step 5", "already reviewed", "active child")
        callers = set()
        for path in (SOURCE / "workflows").glob("*.md"):
            for line in path.read_text().splitlines():
                if re.search(r"call ./composite-validation", line) and not re.search(
                        r"do \*\*not\*\* call|do not call|never call", line, re.I):
                    callers.add(path.stem)
        self.assertEqual(callers, {"atomic-validation-close"})

    def test_independent_green_execution_precedes_actual_preparation_and_criterion_judgment(self) -> None:
        body = self.section(self.workflow("atomic-validation-check"), "## Instructions")
        execution = ("- `green` → run the `test:` command over this subtask's tests through "
                     "`contract-output → ## Capture` and confirm they still pass.")
        preparation = "use `prepare` to select scope before semantic inspection."
        judgment = ("- Each Acceptance Criterion from `T-XX/description.md`: met / not met / partial. "
                    "Mark `[INCOMPLETE]` if not fully met.")
        flat = " ".join(body.split())
        for directive in (execution, preparation, judgment):
            self.assertEqual(flat.count(directive), 1, f"Expected one actual instruction: {directive}")
        self.ordered(body, execution, preparation, judgment)
        self.contains(body, "Then audit the test set itself:", "**No weakening**", "tdd: red digest",
                      "tdd: test amended", "**`critical`** finding")

    def test_first_input_change_reprepares_and_reinspects_before_publishing_or_falling_back(self) -> None:
        for name in REVIEW_ROUTES:
            with self.subTest(workflow=name):
                body = self.workflow(name)
                refresh = self.paragraph(body, "first input change", "prepare", "again", "inspection")
                self.assertRegex(refresh, r"(?i)(run|use|repeat|recompute)[^.!?]*`prepare`")
                self.contains(refresh, "before publication", "fallback", "current inputs")
                self.contains(body, "twice", "no third check")

    def test_sequential_publication_is_verified_before_accepting_the_review_transaction(self) -> None:
        returned = self.validator_return()
        self.ordered(returned,
                     "Verify the returned path, byte digest and matching review subject",
                     "Accept the review transaction")
        self.paragraph(returned, "all review deltas", "before", "publication", "helper", "manual")

    def test_caller_owned_record_and_fallback_results_are_verified_before_acceptance(self) -> None:
        returned = self.validator_return()
        flat = " ".join(returned.split())
        publication = "run `record` in the reviewed workspace"
        self.assertEqual(flat.count(publication), 1)
        self.ordered(returned, publication, "Verify the publication result", "Accept the review transaction")
        self.ordered(returned, "Verify the full-review fallback result", "Accept the review transaction")
        self.paragraph(returned, "full-review fallback", "actual", "verdict", "evidence")

    def test_all_review_deltas_wait_for_publication_or_fallback_verification(self) -> None:
        returned = self.validator_return()
        self.paragraph(returned, "all review deltas", "leaf", "composite", "plan", "compression")
        gate = self.paragraph(returned, "before", "transaction acceptance", "delta application",
                              "publication", "fallback")
        self.assertRegex(gate, r"(?i)verif\w+")
        shared = self.workflow("spec-run").split("**4.6 Shared state.**", 1)[1]
        self.paragraph(shared, "review", "publication", "fallback", "before", "apply")

        with self.subTest(boundary="coordinator"):
            blocker = self.paragraph(returned, "composite", "incomplete", "independently verify",
                                     "current", "evidence")
            self.ordered(returned, blocker, "Accept the review transaction")
            allowed = self.paragraph(returned, "only", "integration-validation: in-progress",
                                     "blocker: verification check ", "notes", "none — blocked")
            self.contains(allowed, "append", "final")
            stopped = self.paragraph(returned, "blocker", "transaction", "verdict", "success delta")
            self.assertRegex(stopped, r"(?i)\b(no|never|without|do not)\b")
        with self.subTest(boundary="composite return"):
            self.paragraph(self.workflow("composite-validation"), "cannot complete",
                           "integration-validation: in-progress", "blocker: verification check ",
                           "none — blocked", "delta", "evidence")
        with self.subTest(boundary="shared state"):
            self.paragraph(shared, "composite", "blocker", "step 4.3")
            ownership = self.section(self.source("rules/contract-orchestration-state.md"),
                                     "## Shared-file discipline")
            self.paragraph(ownership, "composite", "blocker", "evidence", "only", "orchestrator")
        with self.subTest(boundary="retain the separate leaf evidence"):
            retained = self.paragraph(returned, "stopped", "retain", "separate leaf review evidence")
            self.contains(retained, "existing attempt evidence", "without applying")
        with self.subTest(boundary="route a completed child before redispatch"):
            loop = self.section(self.workflow("spec-run"), "## Step 4 — Subtask loop")
            self.paragraph(loop, "before routing", "`done`", "validator", "stopped composite resume")
        with self.subTest(boundary="recover only the current leaf plan row"):
            recovery = self.paragraph(returned, "stopped composite resume", "atomic-validation: complete",
                                      "active child", "current combined tree", "no blocker")
            reconciliation = self.paragraph(returned, "leaf publication or full-review fallback",
                                            "`done` → `reviewed`", "only", "missing or stale",
                                            "step 4.5", "without re-closing")
            self.ordered(returned, recovery, reconciliation)
        with self.subTest(boundary="prioritize interrupted publication"):
            preflight = self.section(self.workflow("spec-run"), "## Step 0 — Preflight and resume")
            pending = self.paragraph(preflight, "stopped composite resume", "reviewed", "draft")
            self.ordered(preflight, pending, "Unreviewed leaves:")
            self.paragraph(returned, "stopped composite resume", "`reviewed`", "authorized draft")
        with self.subTest(boundary="reconcile an existing draft before creation"):
            publish = self.workflow("spec-run").split("**4.5 Pull request**", 1)[1].split("**4.6", 1)[0]
            self.paragraph(publish, "stopped composite resume", "before creation", "authoritative",
                           "same repository", "head", "base", "canonical URL", "open draft")
        with self.subTest(boundary="resume a verified integration repair"):
            self.paragraph(returned, "needs work", "verified composite result", "approved",
                           "fix sibling", "existing", "deferred")
        with self.subTest(boundary="manual checkpoint replay"):
            manual = self.source("rules/contract-checkpoint-manual.md")
            self.paragraph(manual, "stopped composite", "step 4.3", "unreceipted", "do not replay")
        with self.subTest(boundary="recover only owned tracked bookkeeping"):
            preflight = self.section(self.workflow("spec-run"), "## Step 0 — Preflight and resume")
            eligibility = self.paragraph(preflight, "manual stopped composite", "defer only", "tracked",
                                         "staged", "unrelated")
            reconciliation = self.paragraph(preflight, "exact expected bytes", "ordinary metadata commit",
                                            "recorded branch", "literal paths", "clean-tree check")
            self.ordered(preflight, eligibility, reconciliation, "5. Resume the earliest unfinished checkpoint:")
        with self.subTest(boundary="retain recoverable evidence without a journal"):
            self.paragraph(returned, "without an existing attempt store", "private", "0700",
                           "native", "leaf", "byte digest", "without a checkpoint receipt")
        with self.subTest(boundary="bind recordless integration repair before membership changes"):
            verdict = self.section(self.workflow("composite-validation"), "## Step 2 — Verdict and close / fix")
            evidence = self.paragraph(verdict, "recordless", "done", "needs work", "snapshot",
                                      "current check", "active_children", "before changing membership")
            self.ordered(verdict, evidence, "**If DONE:**")
        with self.subTest(boundary="recognize the stopped route before generic helper recovery"):
            preflight = self.section(self.workflow("spec-run"), "## Step 0 — Preflight and resume")
            stopped = self.paragraph(preflight, "verified stopped composite", "before ordinary helper",
                                     "manual stopped", "without a receipt")
            self.ordered(preflight, stopped, "Checkpoint resume:")
        with self.subTest(boundary="look up the hosted branch before any push"):
            publish = self.workflow("spec-run").split("**4.5 Pull request**", 1)[1].split("**4.6", 1)[0]
            recovery = self.paragraph(publish, "stopped composite resume", "before any push",
                                      "authoritative", "without pushing")
            self.ordered(publish, recovery, "For a new publication, push the branch, then open a **draft** PR against the verified base.")
        with self.subTest(boundary="resume interrupted local bookkeeping without a draft"):
            preflight = self.section(self.workflow("spec-run"), "## Step 0 — Preflight and resume")
            self.paragraph(preflight, "stopped composite resume", "unfinished",
                           "reviewed", "remaining local", "draft")
            self.paragraph(returned, "stopped composite resume", "`reviewed`", "remaining local",
                           "metadata commit", "recorded url", "recovery evidence", "authorized draft")


class InactiveFixConsumerTests(unittest.TestCase):
    """Exercise real completion and delivery readers with retained withdrawn fixes."""

    write = PreparationTests.write
    git = PreparationTests.git
    section = ReviewWorkflowContractTests.section
    withdrawn_id = "T-02-fix-withdrawn"

    def setUp(self) -> None:
        PreparationTests.setUp(self)
        self.env["FINALIZATION_TEST_ROOT"] = str(self.root)
        self.git("branch", "integration", self.base)
        self.active = (
            "T-01 | active product | atomic-tests: green | atomic-execution: complete | atomic-validation: complete\n"
            "  last_action: independently reviewed\n  target_files: src/a.py\n  blocker: none\n"
            "  notes: tdd: red digest — AC-1 checked independently\n"
            f"  branch: fixture\n  base_branch: integration\n  base_commit: {self.base}\n  commits: {self.head}\n"
        )
        self.approved = "None"
        self.deferred = "None"
        self.classification = ""
        self.integration_decisions = ""
        self.fix_block = ""
        self.extra_blocks = ""
        self.created = []
        self.plan_rows = ["| T-01 | Active product | leaf | reviewed |"]
        self.render()
        self.assert_completion(0)
        baseline = self.delivery()
        self.assertEqual(baseline["items"], ["T-01"])
        self.assertEqual(baseline["groups"][0]["original_commits"], [self.head])

    def render(self) -> str:
        verification = {
            "source_tips": {".": self.head}, "observed_at": "2026-12-07T12:00:00+00:00",
            "provenance": "independent disposable fixture", "coverage": "current product behavior",
            "commands": [{"argv": ["true"], "exit_code": 0, "stdout": "", "stderr": ""}],
        }
        state = (
            "flow: full\nbase_branch: integration\n## Phases\n- execution: complete\n- validation: in-progress\n"
            "## Solution Design\n### Invariants\n- Preserve behavior.\n### Acceptance Criteria\n"
            "- Deliver product.\n### Off-limits\n- Preserve unrelated work.\n## Subtask Progress\n"
            + self.active + self.fix_block + self.extra_blocks
            + "## Contract Check\ncontract-format: exact\n### Invariants\n| Invariant | Status |\n|---|---|\n"
            "| Preserve behavior. | PASS: independent inspection. |\n### Acceptance Criteria\n"
            "| Criterion | Status |\n|---|---|\n| Deliver product. | PASS: current behavior verified. |\n"
            "### Off-limits\n| Constraint | Status |\n|---|---|\n"
            "| Preserve unrelated work. | PASS: unrelated files retained. |\n"
            "## Code Review\n### Findings\nNone\n### Summary\nIndependent review found no remaining defects.\n"
            f"## Issue List\n### Approved\n{self.approved}\n### Deferred\n{self.deferred}\n"
            "## Fix-Tasks\nfixes-created: complete\n"
            f"fixes-count: {len(self.created)}\nCreated: {', '.join(self.created) or 'none'}\n"
            + ("### Fix Classification\n" + self.classification + "\n" if self.classification else "")
            + self.integration_decisions
            + "## Final Verification\nverification-record: " + json.dumps(verification, sort_keys=True) + "\n"
        )
        self.write(TASK / "state.md", state)
        self.write(TASK / "plan.md", "## Subtasks\n| ID | Name | Type | Status |\n|---|---|---|---|\n"
                   + "\n".join(self.plan_rows) + "\n")
        return state

    def approval_digest(self, state: str) -> str:
        """Bind exact trimmed section bodies, keyed by heading, in canonical JSON."""
        fixes = self.section(state, "## Fix-Tasks")
        selected = {
            "## Issue List": self.section(state, "## Issue List").strip(),
            "## Fix-Tasks → ### Fix Classification": (
                self.section(fixes, "### Fix Classification").strip()
                if "### Fix Classification" in fixes.splitlines() else ""),
        }
        for heading in sorted(re.findall(r"^## Integration Issues \([^\n]+\)$", state, re.M)):
            selected[heading] = self.section(state, heading).strip()
        return digest(canonical(selected))

    def stamp(self, state: str) -> str:
        marker = f"verification: withdrawn {self.withdrawn_id} {self.approval_digest(state)}"
        lines = state.splitlines()
        start = next(index for index, line in enumerate(lines) if line.startswith(self.withdrawn_id + " |"))
        end = next((index for index in range(start + 1, len(lines))
                    if lines[index] and not lines[index].startswith("  ")), len(lines))
        notes = [index for index in range(start + 1, end) if lines[index].startswith("  notes:")]
        self.assertTrue(notes)
        index = notes[-1]
        while index + 1 < end and lines[index + 1].startswith("    "):
            index += 1
        separator = "; " if lines[index].strip() != "notes:" else " "
        lines[index] += separator + marker
        state = "\n".join(lines) + "\n"
        self.write(TASK / "state.md", state)
        return state

    def bind_composite(self, state: str, children: tuple[str, ...] = ("T-01",), *,
                       recorded_base: bool = True) -> str:
        source = self.repo / "src/a.py"
        content = digest(source.read_bytes()) if source.is_file() else None
        subject = {
            "active_children": sorted(children),
            "repositories": [{
                "base": self.base if recorded_base else None, "name": ".",
                "paths": [{"path": "src/a.py", "status": "M" if recorded_base else "listed",
                           "mode": 0o644 if content else None, "kind": "file" if content else None,
                           "sha256": content}],
            }],
        }
        marker = f"verification: integration T-03 subject_digest={digest(canonical(subject))} " \
                 f"active_children={','.join(sorted(children))}"
        state = re.sub(r"(  notes: integration validation passed[^\n]*)",
                       lambda match: match[1] + "; " + marker, state, count=1)
        self.write(TASK / "state.md", state)
        return state

    def assert_gates_refuse(self) -> None:
        with self.subTest(reader="completion"):
            self.assert_completion(1)
        with self.subTest(reader="delivery"):
            self.delivery(status=1)

    def assert_symlink_dependency_binding(self, capture_argv: list[str], state: str) -> None:
        link, target = (self.repo / "src" / name for name in ("a.py", "b.py"))
        original_link = link.read_bytes()
        original_target = target.read_bytes() if target.is_file() else None
        check_argv = [sys.executable, "-I", "-c",
                      "from pathlib import Path; raise SystemExit(Path('src/a.py').read_text() != 'B = 1\\n')"]
        try:
            link.unlink()
            link.symlink_to("b.py")
            target.write_text("B = 1\n")
            check = subprocess.run(check_argv, cwd=self.repo, env=self.env, text=True, capture_output=True, timeout=20)
            self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
            self.write(TASK / "state.md", state)
            capture = subprocess.run(capture_argv, cwd=self.repo, env=self.env, text=True,
                                     capture_output=True, timeout=20)
            self.assertEqual(capture.returncode, 0, capture.stderr)
            surface = json.loads(capture.stdout)
            bound = re.sub(r"(  notes: integration validation passed[^\n]*)",
                           lambda match: match[1] + "; " + surface["binding"], state, count=1)
            receipt = {"argv": check_argv, "exit_code": check.returncode, "stdout": check.stdout, "stderr": check.stderr}
            bound = re.sub(r"^verification-record: (.+)$",
                           lambda match: "verification-record: " + json.dumps(
                               json.loads(match[1]) | {"commands": [receipt]}, sort_keys=True), bound, flags=re.M)
            self.write(TASK / "state.md", bound)
            self.assert_completion(0)
            with self.subTest(link_evidence="link and referent"):
                self.assertEqual(surface["repositories"][0]["paths"], [
                    {"path": "src/a.py", "status": "listed", "mode": 0o777, "kind": "symlink",
                     "sha256": digest(b"b.py")},
                    {"path": "src/b.py", "status": "listed", "mode": 0o644, "kind": "file",
                     "sha256": digest(b"B = 1\n")},
                ])
            with self.subTest(link_evidence="changed referent bytes"):
                target.write_text("B = 2\n")
                failing = subprocess.run(check_argv, cwd=self.repo, env=self.env, text=True,
                                         capture_output=True, timeout=20)
                self.assertEqual(failing.returncode, 1, failing.stdout + failing.stderr)
                self.assert_completion(1)
            target.write_text("B = 1\n")
            with self.subTest(link_evidence="changed referent executable mode"):
                target.chmod(0o755)
                self.assert_completion(1)
            target.chmod(0o644)
            with self.subTest(link_evidence="removed referent"):
                target.unlink()
                self.assert_completion(1)
            replacement = self.repo / "src/replacement.py"
            replacement.write_text("B = 1\n")
            try:
                with self.subTest(link_evidence="replacement with equal file bytes"):
                    target.symlink_to("replacement.py")
                    self.assert_completion(1)
            finally:
                target.unlink(missing_ok=True)
                replacement.unlink()
        finally:
            link.unlink(missing_ok=True)
            link.write_bytes(original_link)
            if original_target is None:
                target.unlink(missing_ok=True)
            else:
                target.write_bytes(original_target)
            self.write(TASK / "state.md", state)

    def withdraw(self, *, mixed: bool = False, composite: bool = False) -> str:
        self.created = [self.withdrawn_id]
        self.deferred = "1. Retired repair — current authoritative approval withdrawn."
        self.classification = (
            "| Issue | Severity | Gate 1 | Gate 2 | Gate 3 | Gate 4 | Grouping | Branch |\n"
            "|---|---|---|---|---|---|---|---|\n"
            f"| #1 Retired repair | important | pass | pass | pass | pass | shared | {self.withdrawn_id} |"
        )
        self.fix_block = (
            f"{self.withdrawn_id} | retained historical fix | atomic-tests: not-started | "
            "atomic-execution: not-started | atomic-validation: not-started\n"
            "  last_action: not-started\n  target_files:\n  blocker: none\n  notes:\n"
        )
        self.plan_rows.append(f"| {self.withdrawn_id} | Retained repair | leaf | not-started |")
        self.write(TASK / self.withdrawn_id / "description.md",
                   "## Goal\nRepair the previously assigned scope.\n## Context\nHistorical assignment.\n"
                   "## Acceptance Criteria\n- Resolve the assigned repair.\n")
        if mixed:
            self.approved = "1. Retained repair\n   Reason: Approve only the separately assigned active scope."
            self.deferred = "2. Removed behavior — approval of the original mixed group withdrawn."
            self.classification += (
                f"\n| #2 Removed behavior | important | pass | pass | pass | pass | shared | {self.withdrawn_id} |\n"
                "| #1 Retained repair | important | pass | pass | pass | pass | shared | T-04-fix-current |"
            )
            self.created.append("T-04-fix-current")
            self.extra_blocks += self.active.replace("T-01 | active product", "T-04-fix-current | current repair")
            self.plan_rows.append("| T-04-fix-current | Current repair | leaf | reviewed |")
            self.write(TASK / "T-04-fix-current/description.md", FIX_DESCRIPTION)
        if composite:
            self.extra_blocks += (
                "[composite] T-03 | combined product | integration-validation: complete | rollup: done\n"
                f"  children: T-01, {self.withdrawn_id}\n  blocker: none\n"
                "  notes: integration validation passed — current combined fixture tree checked\n"
            )
            self.plan_rows.append("| T-03 | Combined product | composite | reviewed |")
            self.integration_decisions = (
                "## Integration Issues (T-03)\n### Approved\nNone\n### Deferred\n"
                "1. Retired repair — authoritative integration approval withdrawn.\n"
            )
        return self.stamp(self.render())

    def assert_completion(self, status: int) -> subprocess.CompletedProcess:
        before = snapshot(self.repo)
        result = subprocess.run([sys.executable, "-B", str(SOURCE / "scripts/finalization_evidence.py"),
                                 str(self.task / "state.md"), "--before-completion"],
                                cwd=self.repo, env=self.env, text=True, capture_output=True, timeout=20)
        self.assertNotIn("Traceback", result.stderr, result.stderr)
        self.assertEqual(snapshot(self.repo), before, "The completion reader changed its input repository")
        self.assertEqual(result.returncode, status, result.stderr)
        if status:
            self.assertRegex(result.stderr, r"^[a-z][a-z-]+: ")
        return result

    def delivery(self, *, status: int = 0, validate: bool = False) -> dict:
        program = r"""
import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from finalization_evidence import validation, delivery_scope, grouped_items
from finalization_support import Refusal
root, task = Path(sys.argv[2]), Path(sys.argv[3])
state = (task / 'state.md').read_text()
try:
    if sys.argv[4] == 'validate':
        validation(state, task, canonical=True, before_completion=True)
    specs, assigned = delivery_scope(root, task, state, {}, 'full')
    groups = [group for spec in specs for group in grouped_items(Path(spec['path']), assigned[spec['name']])]
    print(json.dumps({'items': [item['id'] for members in assigned.values() for item in members],
                      'repositories': [spec['name'] for spec in specs], 'groups': groups}, sort_keys=True))
except Refusal as error:
    print(json.dumps({'check': error.check, 'reason': error.reason}, sort_keys=True))
    sys.exit(1)
"""
        before = snapshot(self.repo)
        result = subprocess.run([sys.executable, "-I", "-c", program, str(SOURCE / "scripts"),
                                 str(self.repo), str(self.task), "validate" if validate else "scope"],
                                cwd=self.repo, env=self.env, text=True, capture_output=True, timeout=20)
        self.assertNotIn("Traceback", result.stderr, result.stderr)
        self.assertEqual(snapshot(self.repo), before, "The delivery reader changed its input repository")
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        self.assertEqual(result.stderr, "")
        return json.loads(result.stdout)

    def test_baseline_actual_completion_and_delivery_readers_accept_active_history(self) -> None:
        self.assert_completion(0)
        self.assertEqual(self.delivery(validate=True)["items"], ["T-01"])

        full = (self.task / "state.md").read_text()
        quick = (full.replace("flow: full\n", "flow: quick\n", 1)
                 .replace("## Solution Design\n", "## Contract (quick)\n", 1)
                 .replace("## Subtask Progress\n",
                          "## TDD (quick)\nlevel: integration\ntests: product checks\n"
                          "red-observed: yes\ngreen-observed: yes\n\n## Subtask Progress\n", 1))
        for flow, state in (("full", full), ("quick", quick)):
            self.write(TASK / "state.md", state)
            self.assert_completion(0)
            for heading in ("## Contract Check", "## Code Review", "## Issue List"):
                for marker in ("blocked: verification check test could not complete — interrupted",
                               "stale: verification review pending"):
                    with self.subTest(flow=flow, section=heading, marker=marker):
                        blocked = state.replace(heading + "\n", f"{heading}\n\n  \n{marker}\n", 1)
                        self.write(TASK / "state.md", blocked)
                        self.assert_completion(1)

    def test_before_completion_accepts_a_bound_withdrawal_without_rewriting_history(self) -> None:
        state = self.withdraw()
        self.assertIn("atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started", state)
        self.assert_completion(0)
        self.assertEqual((self.task / "state.md").read_text(), state)
        self.assertIn(f"| {self.withdrawn_id} | Retained repair | leaf | not-started |",
                      (self.task / "plan.md").read_text())

    def test_delivery_scope_excludes_valid_withdrawal_before_branch_and_commit_grouping(self) -> None:
        self.withdraw()
        result = self.delivery()
        self.assertEqual(result["items"], ["T-01"])
        self.assertEqual(result["repositories"], ["."])
        self.assertEqual([member["leaf"] for group in result["groups"] for member in group["members"]], ["T-01"])
        self.assertEqual(result["groups"][0]["original_commits"], [self.head])

    def test_approval_classification_and_integration_changes_invalidate_the_note(self) -> None:
        state = self.withdraw(composite=True)
        variants = {
            "task approvals": state.replace("### Approved\nNone", "### Approved\n1. Retired repair — approved again.", 1),
            "classification": state.replace("#1 Retired repair", "#1 Different repair", 1),
            "integration decision": state.replace("authoritative integration approval withdrawn", "integration approval unresolved"),
        }
        for name, changed in variants.items():
            with self.subTest(change=name):
                self.write(TASK / "state.md", changed)
                self.assert_completion(1)
                self.delivery(status=1)

    def test_fresh_hash_does_not_override_an_approved_or_partly_approved_old_assignment(self) -> None:
        state = self.withdraw()
        for approved in ("1. Retired repair — still approved.", "1. Retired repair — approved with narrower scope."):
            with self.subTest(approved=approved):
                changed = state.replace("### Approved\nNone", "### Approved\n" + approved, 1)
                self.stamp(changed)
                self.assert_completion(1)
                self.delivery(status=1)

    def test_missing_mismatched_or_later_stale_withdrawal_notes_fail_closed(self) -> None:
        state = self.withdraw()
        marker = f"verification: withdrawn {self.withdrawn_id} {self.approval_digest(state)}"
        variants = {
            "absent": state.replace(marker, ""),
            "wrong digest": state.replace(marker, marker.rsplit(" ", 1)[0] + " sha256:" + "0" * 64),
            "wrong identity": state.replace(marker, marker.replace(self.withdrawn_id, "T-09-fix-other")),
            "latest stale": state.replace(marker, marker + "; " + marker.rsplit(" ", 1)[0] + " sha256:" + "0" * 64),
            "malformed": state.replace(marker, marker + " extra"),
            "duplicate authority": state + "\n## Issue List\n### Approved\nNone\n### Deferred\nNone\n",
        }
        for name, changed in variants.items():
            with self.subTest(note=name):
                self.write(TASK / "state.md", changed)
                self.assert_completion(1)
                self.delivery(status=1)

    def test_bound_notes_cannot_hide_started_or_forged_execution_evidence(self) -> None:
        state = self.withdraw()
        block = state.split(self.withdrawn_id + " |", 1)[1].split("## Contract Check", 1)[0]
        variants = {
            "execution started": block.replace("atomic-execution: not-started", "atomic-execution: in-progress"),
            "tests performed": block.replace("atomic-tests: not-started", "atomic-tests: green"),
            "review started": block.replace("atomic-validation: not-started", "atomic-validation: in-progress"),
            "missing lifecycle": block.replace(" | atomic-execution: not-started", ""),
            "changed files": block.replace("  target_files:\n", "  target_files: src/a.py\n"),
            "commits": block + f"  commits: {self.head}\n",
            "pull request": block + "  pr: https://github.com/example/project/pull/1\n",
            "TDD note": block.replace("  notes:", "  notes: tdd: red digest — execution happened;", 1),
            "GREEN output": block.replace("  notes:", "  notes: tdd: green output — retained execution;", 1),
            "execution action": block.replace("last_action: not-started", "last_action: implementation completed"),
        }
        for name, changed in variants.items():
            with self.subTest(evidence=name):
                self.write(TASK / "state.md", state.replace(block, changed, 1))
                self.assert_completion(1)
                self.delivery(status=1)

    def test_inactive_plan_status_must_remain_canonically_not_started(self) -> None:
        self.withdraw()
        original = (self.task / "plan.md").read_text()
        row = f"| {self.withdrawn_id} | Retained repair | leaf | not-started |"
        for status in ("in-progress", "done", "reviewed", "deferred"):
            with self.subTest(plan_status=status):
                self.write(TASK / "plan.md", original.replace(row, row.replace("not-started", status)))
                self.assert_completion(1)
                self.delivery(status=1)

    def test_refreshed_integration_approval_cannot_be_hidden_by_a_fresh_note(self) -> None:
        state = self.withdraw(composite=True)
        old = "## Integration Issues (T-03)\n### Approved\nNone"
        self.assertIn(old, state)
        changed = state.replace(old, "## Integration Issues (T-03)\n### Approved\n1. Retired repair — approved again.")
        self.stamp(changed)
        self.assert_completion(1)
        self.delivery(status=1)

    def test_a_withdrawal_note_never_excludes_an_ordinary_leaf(self) -> None:
        state = (self.task / "state.md").read_text()
        marker = f"verification: withdrawn T-01 {self.approval_digest(state)}"
        self.write(TASK / "state.md", state.replace("  notes:", "  notes: " + marker + ";", 1))
        self.assertEqual(self.delivery()["items"], ["T-01"])
        changed = (self.task / "state.md").read_text().replace("atomic-tests: green", "atomic-tests: not-started")
        self.write(TASK / "state.md", changed)
        self.assert_completion(1)
        self.delivery(status=1, validate=True)

    def test_active_tdd_and_repository_assignment_gates_survive_exclusion(self) -> None:
        state = self.withdraw()
        self.write(TASK / "state.md", state.replace("atomic-tests: green", "atomic-tests: not-started", 1))
        self.assert_completion(1)
        self.delivery(status=1, validate=True)
        self.write(TASK / "state.md", state.replace("  branch: fixture", "  repo: unknown\n  branch: fixture", 1))
        self.delivery(status=1)

    def test_composite_child_history_is_retained_while_only_active_members_are_delivered(self) -> None:
        state = self.withdraw(composite=True)
        current = self.bind_composite(state)
        marker = re.search(r"verification: integration T-03 [^\n]+", current)[0]
        blocked_review = "verification: review T-03 integration none — blocked"
        blocked_state = current.replace(
            f"children: T-01, {self.withdrawn_id}\n  blocker: none",
            f"children: T-01, {self.withdrawn_id}\n"
            "  blocker: verification check test could not complete — interrupted",
        )
        for condition, content in (
            ("missing", state),
            ("stale-subject", current.replace(marker, re.sub(r"sha256:[a-f0-9]{64}", "sha256:" + "0" * 64, marker))),
            ("stale-membership", current.replace(marker, marker + "," + self.withdrawn_id)),
            ("current-blocker", blocked_state),
            ("latest-review-blocked", current.replace(marker, marker + "; " + blocked_review)),
            ("blocked-review-with-continuation", blocked_state.replace(marker, marker + "\n    " + blocked_review)),
        ):
            with self.subTest(composite_evidence=condition):
                self.write(TASK / "state.md", content)
                self.assert_gates_refuse()
        self.write(TASK / "state.md", current)
        self.assert_completion(0)
        self.assertEqual(self.delivery()["items"], ["T-01"])
        self.assertIn(f"children: T-01, {self.withdrawn_id}", (self.task / "state.md").read_text())
        self.assertEqual((self.task / "state.md").read_text(), current)
        superseded = current.replace(marker, f"{blocked_review}; {marker}; "
                                     "verification: review T-03 integration none — disabled")
        self.write(TASK / "state.md", superseded)
        self.assert_completion(0)
        self.assertEqual(self.delivery()["items"], ["T-01"])
        self.write(TASK / "state.md", current)
        capture_argv = [sys.executable, "-B", str(SOURCE / "scripts/finalization_evidence.py"),
                        str(self.task / "state.md"), "--composite-subject", "T-03", "--composite-surface"]
        plan_path = self.task / "plan.md"
        reviewed_plan = plan_path.read_text()
        with self.subTest(composite_capture="one pending reviewed child"):
            plan_path.write_text(reviewed_plan.replace("| Active product | leaf | reviewed |",
                                                      "| Active product | leaf | done |"))
            self.assert_gates_refuse()
            try:
                capture = subprocess.run([*capture_argv, "--pending-reviewed-child", "T-01"],
                                         cwd=self.repo, env=self.env, text=True, capture_output=True, timeout=20)
                self.assertEqual(capture.returncode, 0, capture.stderr)
                self.assertEqual(json.loads(capture.stdout)["binding"], marker)
                for extra in ([], ["--pending-reviewed-child", self.withdrawn_id]):
                    refused = subprocess.run([*capture_argv, *extra], cwd=self.repo, env=self.env,
                                             text=True, capture_output=True, timeout=20)
                    self.assertEqual(refused.returncode, 1, refused.stderr)
            finally:
                plan_path.write_text(reviewed_plan)
        native = re.sub(r"^(?:  )?base_(?:branch|commit): [^\n]+\n", "", state, flags=re.M)
        with self.subTest(composite_capture="native source without a recorded Git base"):
            try:
                self.bind_composite(native, recorded_base=False)
                capture = subprocess.run(capture_argv, cwd=self.repo, env=self.env, text=True,
                                         capture_output=True, timeout=20)
                self.assertEqual(capture.returncode, 0, capture.stderr)
                paths = json.loads(capture.stdout)["repositories"][0]
                self.assertIsNone(paths["base"])
                self.assertEqual(paths["paths"][0]["path"], "src/a.py")
                self.assert_completion(0)
                self.write("src/a.py", "def f():\n    return 3\n")
                self.assert_completion(1)
            finally:
                self.write("src/a.py", "def f():\n    return 2\n")
                self.write(TASK / "state.md", current)
        with self.subTest(composite_capture="deleted listed target without a recorded Git base"):
            try:
                (self.repo / "src/a.py").unlink()
                deleted = self.bind_composite(native, recorded_base=False)
                capture = subprocess.run(capture_argv, cwd=self.repo, env=self.env, text=True,
                                         capture_output=True, timeout=20)
                self.assertEqual(capture.returncode, 0, capture.stderr)
                surface = json.loads(capture.stdout)
                self.assertIn(surface["binding"], deleted)
                self.assertEqual(surface["repositories"][0]["paths"], [
                    {"path": "src/a.py", "status": "listed", "mode": None, "kind": None, "sha256": None},
                ])
                self.assert_completion(0)
                self.write("src/a.py", "def f():\n    return 2\n")
                self.assert_completion(1)
            finally:
                self.write("src/a.py", "def f():\n    return 2\n")
                self.write(TASK / "state.md", current)
        with self.subTest(composite_capture="manual project outside Git"):
            git_repo, git_task = self.repo, self.task
            self.repo = self.root / "manual"
            self.task = self.repo / TASK
            try:
                self.write("src/a.py", "def f():\n    return 2\n")
                self.write(TASK / "plan.md", reviewed_plan)
                manual_unbound = re.sub(r"^  (?:branch|commits): [^\n]+\n", "", native, flags=re.M)
                manual_unbound = manual_unbound.replace(f'"source_tips": {{".": "{self.head}"}}', '"source_tips": {}')
                manual = self.bind_composite(manual_unbound, recorded_base=False)
                argv = [*capture_argv[:3], str(self.task / "state.md"), *capture_argv[4:]]
                capture = subprocess.run(argv, cwd=self.repo, env=self.env, text=True,
                                         capture_output=True, timeout=20)
                self.assertEqual(capture.returncode, 0, capture.stderr)
                self.assertIn(json.loads(capture.stdout)["binding"], manual)
                self.assert_completion(0)
                self.assertEqual(self.delivery(status=1)["check"], "repository-set-missing")
                with self.subTest(composite_capture="canonical read after local validation completes"):
                    self.write(TASK / "state.md", manual.replace("- validation: in-progress", "- validation: complete"))
                    completed = subprocess.run([*argv[:4], "--canonical"], cwd=self.repo, env=self.env,
                                               text=True, capture_output=True, timeout=20)
                    self.assertEqual(completed.returncode, 0, completed.stderr)
                with self.subTest(composite_capture="native symbolic link"):
                    self.assert_symlink_dependency_binding(argv, manual_unbound)
                self.write(TASK / "state.md", manual)
                self.write("src/a.py", "def f():\n    return 3\n")
                self.assert_completion(1)
                self.write("src/a.py", "def f():\n    return 2\n")
                self.git("init", "src")
                nested = subprocess.run(argv, cwd=self.repo, env=self.env, text=True,
                                        capture_output=True, timeout=20)
                self.assertEqual(nested.returncode, 1, nested.stdout + nested.stderr)
                self.assertIn("nested Git", nested.stderr)
                self.assert_completion(1)
                (self.repo / "src/.git").rename(self.root / "nested-git")
                (self.repo / "src/a.py").unlink()
                outside = self.root / "outside.py"
                outside.write_text("def f():\n    return 2\n")
                (self.repo / "src/a.py").symlink_to(outside)
                escape = subprocess.run(argv, cwd=self.repo, env=self.env, text=True,
                                        capture_output=True, timeout=20)
                self.assertEqual(escape.returncode, 1, escape.stdout + escape.stderr)
                self.assert_completion(1)
            finally:
                self.repo, self.task = git_repo, git_task
        for changed in ("bytes", "mode", "new-path"):
            with self.subTest(composite_input=changed):
                if changed == "bytes":
                    self.write("src/a.py", "def f():\n    return 3\n")
                elif changed == "mode":
                    (self.repo / "src/a.py").chmod(0o755)
                else:
                    self.write("src/extra.py", "EXTRA = 1\n")
                self.assert_gates_refuse()
                self.write("src/a.py", "def f():\n    return 2\n")
                (self.repo / "src/a.py").chmod(0o644)
                (self.repo / "src/extra.py").unlink(missing_ok=True)
        self.git("add", "--", str(TASK / "state.md"))
        self.git("commit", "-m", "test: record integration metadata")
        self.assert_completion(0)
        self.assertEqual(self.delivery()["items"], ["T-01"])

        linked = self.root / "combined worktree"
        self.git("worktree", "add", "-b", "combined", str(linked), self.head)
        current = ("spec_path: .ai/specs/01-demo.md\n" + current).replace(
            f"  children: T-01, {self.withdrawn_id}\n",
            f"  children: T-01, {self.withdrawn_id}\n  branch: combined\n  commits: {self.head}\n"
        )
        self.write(TASK / "state.md", current)
        capture = subprocess.run([sys.executable, "-B", str(SOURCE / "scripts/finalization_evidence.py"),
                                  str(self.task / "state.md"), "--composite-subject", "T-03", "--composite-surface"],
                                 cwd=self.repo, env=self.env, text=True, capture_output=True, timeout=20)
        self.assertEqual(capture.returncode, 0, capture.stderr)
        self.assertEqual(json.loads(capture.stdout)["binding"], marker)
        self.assertEqual(json.loads(capture.stdout)["repositories"][0]["paths"][0]["path"], "src/a.py")
        self.assert_completion(0)
        (linked / "src/a.py").write_text("def f():\n    return 3\n")
        self.assert_gates_refuse()
        (linked / "src/a.py").write_text("def f():\n    return 2\n")
        (linked / ".ai/specs/01-demo.md").write_text("# Demo\n\nRecord delivery status.\n")
        self.git("add", "--", ".ai/specs/01-demo.md", cwd=linked)
        self.git("commit", "-m", "test: record delivery status in the specification", cwd=linked)
        self.assert_completion(0)
        self.assertEqual(self.delivery()["items"], ["T-01"])
        self.git("worktree", "remove", str(linked))
        self.git("branch", "-f", "integration", "combined")
        self.git("branch", "--set-upstream-to", "integration", "combined")
        self.git("branch", "-d", "combined")
        self.assert_completion(0)
        self.assertEqual(self.delivery()["items"], ["T-01"])
        self.git("branch", "combined", self.base)
        self.assert_gates_refuse()
        with self.subTest(composite_capture="Git no-base symbolic link"):
            self.assert_symlink_dependency_binding(capture_argv, native)
        based_links = self.root / "based links checkout"
        self.git("worktree", "add", "-b", "based-links", str(based_links), self.head)
        self.mark_based_composite_links(capture_argv, state, based_links)

    def mark_based_composite_links(self, argv: list[str], state: str, checkout: Path) -> None:
        def capture() -> subprocess.CompletedProcess:
            return subprocess.run(argv, cwd=self.repo, env=self.env, text=True, capture_output=True, timeout=20)

        def bind(marker: str, source: str) -> str:
            current = re.sub(r"(  notes: integration validation passed[^\n]*)",
                             lambda match: match[1] + "; " + marker, source, count=1)
            self.write(TASK / "state.md", current)
            return current

        based = ("spec_path: .ai/specs/01-demo.md\n" + state).replace(
            f"  children: T-01, {self.withdrawn_id}\n",
            f"  children: T-01, {self.withdrawn_id}\n  branch: based-links\n"
        )
        (checkout / ".gitignore").write_text("/ignored/\n")
        selected = checkout / "src/a.py"
        selected.unlink()
        selected.symlink_to("../ignored/dependency.txt")
        ignored = checkout / "ignored/dependency.txt"
        ignored.parent.mkdir()
        ignored.write_text("reviewed source\n")
        self.git("add", "--", ".gitignore", "src/a.py", cwd=checkout)
        self.git("commit", "-m", "test: record a selected symbolic link", cwd=checkout)
        with self.subTest(composite_capture="recorded Git base and ignored effective dependency"):
            check = [sys.executable, "-I", "-c",
                     "from pathlib import Path; raise SystemExit(Path('src/a.py').read_text() != 'reviewed source\\n')"]
            observed = subprocess.run(check, cwd=checkout, env=self.env, capture_output=True, timeout=20)
            self.assertEqual(observed.returncode, 0, observed.stderr)
            self.write(TASK / "state.md", based)
            snapshot_result = capture()
            self.assertIn(snapshot_result.returncode, (0, 1), snapshot_result.stderr)
            if snapshot_result.returncode == 0:
                bind(json.loads(snapshot_result.stdout)["binding"], based)
                self.assert_completion(0)
                ignored.write_text("changed source\n")
                stale = subprocess.run(check, cwd=checkout, env=self.env, capture_output=True, timeout=20)
                self.assertEqual(stale.returncode, 1, stale.stderr)
                self.assert_gates_refuse()
            else:
                self.assertIn("composite-incomplete", snapshot_result.stderr)
        ignored.unlink()
        selected.unlink()
        selected.symlink_to("intermediate.py")
        intermediate = checkout / "src/intermediate.py"
        intermediate.symlink_to("b.py")
        self.git("add", "--", "src/a.py", "src/intermediate.py", cwd=checkout)
        self.git("commit", "-m", "test: bind tracked transitive link targets", cwd=checkout)
        tip = self.git("rev-parse", "HEAD", cwd=checkout).strip()
        based = based.replace("  branch: based-links\n", f"  branch: based-links\n  commits: {tip}\n")
        self.write(TASK / "state.md", based)
        linked = capture()
        self.assertEqual(linked.returncode, 0, linked.stderr)
        binding = json.loads(linked.stdout)["binding"]
        current = bind(binding, based)
        self.assert_completion(0)
        dependency = checkout / "src/b.py"
        with self.subTest(composite_capture="recorded Git base and tracked effective dependency"):
            dependency.write_text("B = 2\n")
            self.assert_gates_refuse()
            dependency.write_text("B = 1\n")
            self.assert_completion(0)
        (checkout / ".ai/specs/01-demo.md").write_text("# Demo\n\nDelivery status.\n")
        self.git("add", "--", ".ai/specs/01-demo.md", cwd=checkout)
        self.git("commit", "-m", "test: record link review delivery status", cwd=checkout)
        self.assert_completion(0)
        self.assertEqual(self.delivery()["items"], ["T-01"])
        self.git("worktree", "remove", str(checkout))
        self.assert_completion(0)
        self.assertEqual(self.delivery()["items"], ["T-01"])
        self.git("branch", "-f", "integration", "based-links")
        self.git("branch", "--set-upstream-to", "integration", "based-links")
        self.git("branch", "-d", "based-links")
        self.assert_completion(0)
        self.assertEqual((self.task / "state.md").read_text(), current)

    def test_new_active_mapping_can_replace_a_withdrawn_mixed_group_without_erasing_it(self) -> None:
        state = self.withdraw(mixed=True)
        self.assert_completion(0)
        result = self.delivery()
        self.assertEqual(result["items"], ["T-01", "T-04-fix-current"])
        self.assertIn(f"Created: {self.withdrawn_id}, T-04-fix-current", state)
        self.assertIn(f"| #1 Retired repair | important | pass | pass | pass | pass | shared | {self.withdrawn_id} |", state)
        self.assertIn("| #1 Retained repair | important | pass | pass | pass | pass | shared | T-04-fix-current |", state)
        self.assertEqual((self.task / "state.md").read_text(), state)

        description = self.task / "T-04-fix-current/description.md"
        for condition, content in (("absent", None), ("incomplete", "## Goal\nRepair the approved issue.\n")):
            with self.subTest(description=condition):
                if content is None:
                    description.unlink()
                else:
                    description.write_text(content)
                self.assert_gates_refuse()
        description.write_text(FIX_DESCRIPTION)
        self.approved = "None"
        self.deferred = "1. Retained repair\n   Reason: Current approval revoked.\n2. Removed behavior."
        self.stamp(self.render())
        with self.subTest(approval="revoked from reviewed assignment"):
            self.assert_gates_refuse()

        self.created.remove(self.withdrawn_id)
        self.plan_rows = [row for row in self.plan_rows if self.withdrawn_id not in row]
        self.fix_block = ""
        self.classification = ""
        self.deferred = "None"
        for approved in ("1. Retained repair.", "None"):
            with self.subTest(unclassified_created_fix=approved):
                self.approved = approved
                description.unlink(missing_ok=True)
                self.render()
                self.assert_gates_refuse()

    def test_fresh_last_notes_entry_supersedes_old_context_without_changing_lifecycle(self) -> None:
        state = self.withdraw()
        changed = state.replace("current authoritative approval withdrawn", "current authoritative approval withdrawn with updated reason")
        self.stamp(changed)
        self.assert_completion(0)
        self.assertEqual(self.delivery()["items"], ["T-01"])


class ReviewCompatibilityInstructionTests(unittest.TestCase):
    """The producers expose evidence their existing completion consumers can verify."""

    source = ReviewWorkflowContractTests.source
    workflow = ReviewWorkflowContractTests.workflow
    section = ReviewWorkflowContractTests.section
    contains = ReviewWorkflowContractTests.contains
    ordered = ReviewWorkflowContractTests.ordered
    paragraph = ReviewRefreshGateTests.paragraph

    def test_withdrawal_producer_binds_notes_to_current_authoritative_decisions(self) -> None:
        text = self.workflow("validation-execute-fixes")
        self.contains(text, "verification: withdrawn <fix-id> sha256:<approval-context>", "canonical JSON",
                      "## Issue List", "### Fix Classification", "## Integration Issues", "not-started")
        self.paragraph(text, "notes", "after", "classification", "SHA-256")
        self.paragraph(text, "no", "commits", "PR", "TDD", "target_files:")

    def test_classifier_appends_current_unassigned_work_without_reusing_mixed_history(self) -> None:
        text = self.workflow("validation-classify-fixes")
        guard = self.section(text, "## Guard")
        self.contains(guard, "current approval readiness", "currently authorized assignment")
        self.assertNotIn("classify only newly approved issues", " ".join(guard.split()))
        self.paragraph(text, "historical mapping", "new mapping", "distinct", "still-approved")
        self.paragraph(text, "append", "preserve", "mixed", "description")

    def test_composite_done_persists_subject_and_active_children_before_final_review_entry(self) -> None:
        text = self.workflow("composite-validation")
        close = self.section(text, "## Step 2 — Verdict and close / fix")
        done = close.split("**If DONE:**", 1)[1].split("**If NEEDS WORK:**", 1)[0]
        self.contains(done, "subject_digest", "active_children", "recordless", "snapshot", "paths", "modes", "bytes")
        self.ordered(done, "Persist", "subject_digest", "active_children", "DM-8")
        guard = self.section(text, "## Guard")
        self.contains(guard, "persisted", "subject_digest", "active_children", "recompute", "recordless")


class WithdrawalApprovalBoundaryTests(unittest.TestCase):
    def fixture(self) -> InactiveFixConsumerTests:
        fixture = InactiveFixConsumerTests()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        return fixture

    def test_a_successful_empty_approval_refresh_can_withdraw_a_never_started_fix(self) -> None:
        fixture = self.fixture()
        fixture.withdraw()
        fixture.approved = "None"
        fixture.deferred = "None"
        state = fixture.stamp(fixture.render())
        fixture.assert_completion(0)
        self.assertEqual(fixture.delivery(validate=True)["items"], ["T-01"])
        self.assertEqual((fixture.task / "state.md").read_text(), state)

    def test_an_unrelated_composite_approval_does_not_reauthorize_the_same_task_issue_number(self) -> None:
        fixture = self.fixture()
        fixture.withdraw(composite=True)
        active_id = "T-03a-fix-integration"
        fixture.created.append(active_id)
        fixture.plan_rows.append(f"| {active_id} | Active integration repair | leaf | reviewed |")
        fixture.classification += (
            f"\n| #1 Separate integration repair | important | pass | pass | pass | pass | shared | {active_id} |"
        )
        fixture.extra_blocks = fixture.extra_blocks.replace(
            f"  children: T-01, {fixture.withdrawn_id}", f"  children: T-01, {active_id}"
        ) + fixture.active.replace("T-01 | active product", f"{active_id} | active integration repair")
        fixture.integration_decisions = (
            "## Integration Issues (T-03)\n### Approved\n1. Separate integration repair\n### Deferred\nNone\n"
        )
        fixture.write(TASK / active_id / "description.md", FIX_DESCRIPTION)
        state = fixture.bind_composite(fixture.stamp(fixture.render()), ("T-01", active_id))
        fixture.assert_completion(0)
        self.assertEqual(fixture.delivery(validate=True)["items"], ["T-01", active_id])
        self.assertEqual((fixture.task / "state.md").read_text(), state)


class FixApprovalSourceTests(unittest.TestCase):
    def test_task_approved_fix_can_remain_an_active_composite_child(self) -> None:
        fixture = WithdrawalApprovalBoundaryTests.fixture(self)
        fixture.withdraw(mixed=True, composite=True)
        previous_id = "T-04-fix-current"
        active_id = "T-03a-fix-current"
        fixture.created = [value.replace(previous_id, active_id) for value in fixture.created]
        fixture.plan_rows = [line.replace(previous_id, active_id) for line in fixture.plan_rows]
        fixture.classification = fixture.classification.replace(previous_id, active_id)
        fixture.extra_blocks = fixture.extra_blocks.replace(previous_id, active_id).replace(
            f"children: T-01, {fixture.withdrawn_id}", f"children: T-01, {active_id}"
        )
        (fixture.task / previous_id).rename(fixture.task / active_id)
        for integration_decisions in (
            "",
            "## Integration Issues (T-03)\n### Approved\nNone\n### Deferred\nNone\n",
        ):
            with self.subTest(integration_section=bool(integration_decisions)):
                fixture.integration_decisions = integration_decisions
                state = fixture.bind_composite(fixture.stamp(fixture.render()), ("T-01", active_id))
                fixture.assert_completion(0)
                self.assertEqual(fixture.delivery(validate=True)["items"], ["T-01", active_id])
                self.assertEqual((fixture.task / "state.md").read_text(), state)


class AllocationOnlyWithdrawalTests(unittest.TestCase):
    """Separate recorded allocation from executed work and delivery ownership."""

    fixture = WithdrawalApprovalBoundaryTests.fixture

    def allocation(self, fixture: InactiveFixConsumerTests, extra: str = "") -> str:
        fixture.withdraw()
        fixture.git("branch", "withdrawn-allocation", fixture.base)
        fixture.fix_block += (
            "  repo: .\n  branch: withdrawn-allocation\n  base_branch: integration\n"
            f"  base_commit: {fixture.base}\n" + extra
        )
        return fixture.stamp(fixture.render())

    def assert_excluded(self, fixture: InactiveFixConsumerTests) -> None:
        result = fixture.delivery()
        self.assertEqual(result["items"], ["T-01"])
        self.assertEqual([group["branch"] for group in result["groups"]], ["fixture"])
        self.assertEqual([member["leaf"] for group in result["groups"] for member in group["members"]],
                         ["T-01"])

    def test_repository_routing_alone_is_not_execution_evidence(self) -> None:
        fixture = self.fixture()
        fixture.withdraw()
        fixture.fix_block += "  repo: .\n"
        state = fixture.stamp(fixture.render())
        with self.subTest(reader="completion"):
            fixture.assert_completion(0)
        with self.subTest(reader="delivery"):
            self.assert_excluded(fixture)
        self.assertEqual((fixture.task / "state.md").read_text(), state)

    def test_local_allocation_at_base_is_preserved_outside_delivery_and_cleanup_groups(self) -> None:
        for label, fields in (("absent", ""), ("empty", "  commits:\n  pr:\n"),
                              ("local-only", "  commits:\n  pr: none\n")):
            with self.subTest(fields=label):
                fixture = self.fixture()
                state = self.allocation(fixture, fields)
                self.assertEqual(fixture.git("rev-parse", "refs/heads/withdrawn-allocation").strip(), fixture.base)
                with self.subTest(reader="completion"):
                    fixture.assert_completion(0)
                with self.subTest(reader="delivery"):
                    self.assert_excluded(fixture)
                self.assertEqual(fixture.git("rev-parse", "refs/heads/withdrawn-allocation").strip(), fixture.base)
                self.assertEqual((fixture.task / "state.md").read_text(), state)

    def test_before_completion_with_allocation_executes_no_git_or_network_operations(self) -> None:
        fixture = self.fixture()
        self.allocation(fixture, "  commits:\n  pr: none\n")
        program = r"""
import runpy, sys
from pathlib import Path
script, state = sys.argv[1:]
sys.path.insert(0, str(Path(script).parent))
def deny_external(event, arguments):
    if event.startswith('socket.') or event in {'subprocess.Popen', 'os.system', 'os.posix_spawn'}:
        raise RuntimeError('metadata-only completion attempted external operation: ' + event)
sys.addaudithook(deny_external)
sys.argv = [script, state, '--before-completion']
runpy.run_path(script, run_name='__main__')
"""
        before = snapshot(fixture.repo)
        result = subprocess.run([sys.executable, "-I", "-B", "-c", program,
                                 str(SOURCE / "scripts/finalization_evidence.py"), str(fixture.task / "state.md")],
                                cwd=fixture.repo, env=fixture.env, capture_output=True, text=True, timeout=20)
        self.assertEqual(snapshot(fixture.repo), before)
        self.assertNotIn("Traceback", result.stderr)
        self.assertNotIn("metadata-only completion attempted external operation", result.stderr)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout + result.stderr, "")

    def test_named_repository_routing_is_validated_before_excluding_allocation(self) -> None:
        fixture = self.fixture()
        self.allocation(fixture, "  commits:\n  pr: none\n")
        fixture.active += "  repo: service\n"
        fixture.fix_block = fixture.fix_block.replace("  repo: .\n", "  repo: service\n")
        state = fixture.render().replace("## Phases\n", "## Repositories\n- repo: service | base_branch: integration\n## Phases\n")
        fixture.stamp(state)
        umbrella = fixture.root / "umbrella"
        umbrella.mkdir()
        service = umbrella / "service"
        fixture.repo.rename(service)
        fixture.repo, fixture.task = service, service / TASK
        with self.subTest(reader="completion"):
            fixture.assert_completion(0)
        # The delivery reader's work root is the umbrella; its task still belongs to service.
        fixture.repo = umbrella
        try:
            with self.subTest(reader="delivery"):
                result = fixture.delivery()
                self.assertEqual(result["repositories"], ["service"])
                self.assertEqual(result["items"], ["T-01"])
                self.assertEqual([group["branch"] for group in result["groups"]], ["fixture"])
        finally:
            fixture.repo = service
        self.assertEqual(fixture.git("rev-parse", "refs/heads/withdrawn-allocation").strip(), fixture.base)

    def test_delivery_refuses_an_allocated_branch_that_moved_or_disappeared(self) -> None:
        for condition in ("diverged", "missing"):
            with self.subTest(branch=condition):
                fixture = self.fixture()
                self.allocation(fixture)
                if condition == "diverged":
                    fixture.git("branch", "-f", "withdrawn-allocation", fixture.head)
                else:
                    fixture.git("branch", "-D", "withdrawn-allocation")
                fixture.delivery(status=1)

    def test_incomplete_or_invalid_allocation_and_routing_are_not_silently_excluded(self) -> None:
        fixture = self.fixture()
        state = self.allocation(fixture)
        variants = {
            "missing base": state.replace(f"  base_commit: {fixture.base}\n## Contract Check", "## Contract Check"),
            "missing base branch": state.replace("  branch: withdrawn-allocation\n  base_branch: integration\n",
                                                  "  branch: withdrawn-allocation\n"),
            "short base": state.replace(f"  base_commit: {fixture.base}\n## Contract Check",
                                        f"  base_commit: {fixture.base[:12]}\n## Contract Check"),
            "invalid branch": state.replace("  branch: withdrawn-allocation\n", "  branch: ../outside\n"),
            "invalid base branch": state.replace("  branch: withdrawn-allocation\n  base_branch: integration\n",
                                                   "  branch: withdrawn-allocation\n  base_branch: ../outside\n"),
            "unknown repo": state.replace("  repo: .\n", "  repo: unknown\n"),
            "empty repo": state.replace("  repo: .\n", "  repo:\n"),
            "escaping repo": state.replace("  repo: .\n", "  repo: ../outside\n"),
            "duplicate repo": state.replace("  repo: .\n", "  repo: .\n  repo: .\n"),
        }
        for label, changed in variants.items():
            with self.subTest(metadata=label):
                self.assertNotEqual(changed, state, "The negative fixture must change its allocation metadata")
                fixture.write(TASK / "state.md", changed)
                with self.subTest(reader="completion"):
                    fixture.assert_completion(1)
                with self.subTest(reader="delivery"):
                    fixture.delivery(status=1)

    def test_allocation_does_not_hide_recorded_or_actual_execution_artifacts(self) -> None:
        fixture = self.fixture()
        state = self.allocation(fixture)
        fixture.write("src/withdrawn.py", "value = 'executed'\n")
        variants = {
            "commit": state.replace("  branch: withdrawn-allocation\n",
                                    f"  branch: withdrawn-allocation\n  commits: {fixture.head}\n"),
            "PR": state.replace("  branch: withdrawn-allocation\n",
                                "  branch: withdrawn-allocation\n  pr: https://github.com/example/project/pull/1\n"),
            "source": state.replace("  target_files:\n", "  target_files: src/withdrawn.py\n"),
            "test result": state.replace("  branch: withdrawn-allocation\n",
                                         "  branch: withdrawn-allocation\n  test_result: PASS\n"),
        }
        for label, changed in variants.items():
            with self.subTest(evidence=label):
                fixture.write(TASK / "state.md", changed)
                with self.subTest(reader="completion"):
                    fixture.assert_completion(1)
                with self.subTest(reader="delivery"):
                    fixture.delivery(status=1)


class UniqueCurrentFixAssignmentTests(unittest.TestCase):
    """A current issue has one reviewed assignment within its own authority scope."""

    fixture = WithdrawalApprovalBoundaryTests.fixture

    def assignments(self, fixture: InactiveFixConsumerTests, *, composite: bool, history: bool) -> None:
        if history:
            fixture.withdraw()
        fixture.approved = "None" if composite else "1. Current repair"
        title = "Current repair"
        rows = []
        for identifier in ("T-04-fix-current", "T-05-fix-duplicate"):
            fixture.created.append(identifier)
            fixture.plan_rows.append(f"| {identifier} | Current repair | leaf | reviewed |")
            fixture.extra_blocks += fixture.active.replace("T-01 | active product", f"{identifier} | current repair")
            rows.append(f"| #1 {title} | important | pass | pass | pass | pass | shared | {identifier} |")
            fixture.write(TASK / identifier / "description.md", FIX_DESCRIPTION)
        if not fixture.classification:
            fixture.classification = ("| Issue | Severity | Gate 1 | Gate 2 | Gate 3 | Gate 4 | Grouping | Branch |\n"
                                      "|---|---|---|---|---|---|---|---|")
        fixture.classification += "\n" + "\n".join(rows)
        if composite:
            fixture.extra_blocks += (
                "[composite] T-03 | integration product | integration-validation: complete | rollup: done\n"
                "  children: T-01, T-04-fix-current, T-05-fix-duplicate\n"
                "  blocker: none\n  notes: integration validation passed\n"
            )
            fixture.plan_rows.append("| T-03 | Integration product | composite | reviewed |")
            fixture.integration_decisions = ("## Integration Issues (T-03)\n### Approved\n1. Current repair\n"
                                             "### Deferred\nNone\n")
        elif history:
            fixture.deferred = "None"
        state = fixture.render()
        if history:
            fixture.stamp(state)

    def test_duplicate_reviewed_task_assignments_refuse_with_or_without_withdrawal_history(self) -> None:
        for history in (False, True):
            with self.subTest(history=history):
                fixture = self.fixture()
                self.assignments(fixture, composite=False, history=history)
                with self.subTest(reader="completion"):
                    fixture.assert_completion(1)
                with self.subTest(reader="delivery"):
                    fixture.delivery(status=1)

    def test_duplicate_reviewed_composite_assignments_refuse_with_or_without_withdrawal_history(self) -> None:
        for history in (False, True):
            with self.subTest(history=history):
                fixture = self.fixture()
                self.assignments(fixture, composite=True, history=history)
                with self.subTest(reader="completion"):
                    fixture.assert_completion(1)
                with self.subTest(reader="delivery"):
                    fixture.delivery(status=1)

    def test_same_ordinal_in_distinct_task_and_composite_issues_remains_valid(self) -> None:
        fixture = self.fixture()
        self.assignments(fixture, composite=True, history=True)
        fixture.approved = "1. Task repair"
        fixture.deferred = "None"
        fixture.classification = fixture.classification.replace(
            "#1 Current repair | important | pass | pass | pass | pass | shared | T-04-fix-current",
            "#1 Task repair | important | pass | pass | pass | pass | shared | T-04-fix-current")
        fixture.extra_blocks = fixture.extra_blocks.replace(
            "children: T-01, T-04-fix-current, T-05-fix-duplicate", "children: T-01, T-05-fix-duplicate")
        state = fixture.bind_composite(fixture.stamp(fixture.render()), ("T-01", "T-05-fix-duplicate"))
        fixture.assert_completion(0)
        self.assertEqual(fixture.delivery(validate=True)["items"],
                         ["T-01", "T-04-fix-current", "T-05-fix-duplicate"])
        self.assertEqual((fixture.task / "state.md").read_text(), state)

        for separator in ("-", "–", "—"):
            with self.subTest(title_separator=separator):
                original_classification = fixture.classification
                fixture.approved = f"1. Cache routing {separator} service behavior\n   Reason: Approved by the owner."
                fixture.classification = fixture.classification.replace(
                    "#1 Task repair", f"#1 Cache routing {separator} command behavior")
                fixture.bind_composite(fixture.stamp(fixture.render()), ("T-01", "T-05-fix-duplicate"))
                with self.subTest(reader="completion"):
                    fixture.assert_completion(1)
                with self.subTest(reader="delivery"):
                    fixture.delivery(status=1)
                fixture.classification = fixture.classification.replace(
                    f"#1 Cache routing {separator} command behavior", f"#1 Cache routing {separator} service behavior")
                fixture.bind_composite(fixture.stamp(fixture.render()), ("T-01", "T-05-fix-duplicate"))
                fixture.assert_completion(0)
                fixture.delivery(validate=True)
                fixture.classification = original_classification

        for classified, approved in (
            ("Handle the `CACHE_KEY` entry", "Handle the `cache_key` entry"),
            ("Resolve the cache entry!", "Resolve the cache entry?"),
            ("Finish the cache entry.", "Finish the cache entry"),
            ("Complete the cache entry", "Complete the cache entry."),
        ):
            with self.subTest(classified_title=classified):
                original_classification = fixture.classification
                fixture.approved = f"1. {approved}\n   Reason: Approved by the owner."
                fixture.classification = fixture.classification.replace("#1 Task repair", f"#1 {classified}")
                fixture.bind_composite(fixture.stamp(fixture.render()), ("T-01", "T-05-fix-duplicate"))
                with self.subTest(reader="completion"):
                    fixture.assert_completion(1)
                with self.subTest(reader="delivery"):
                    fixture.delivery(status=1)
                fixture.approved = f"1. {classified}\n   Reason: Approved by the owner."
                fixture.bind_composite(fixture.stamp(fixture.render()), ("T-01", "T-05-fix-duplicate"))
                fixture.assert_completion(0)
                fixture.delivery(validate=True)
                fixture.classification = original_classification
        fixture.approved = "1. Complete the cache entry."
        fixture.classification = fixture.classification.replace("#1 Task repair", "#1 Complete the cache entry")
        fixture.bind_composite(fixture.stamp(fixture.render()), ("T-01", "T-05-fix-duplicate"))
        with self.subTest(current_title="legacy-looking row without a reason"):
            with self.subTest(reader="completion"):
                fixture.assert_completion(1)
            with self.subTest(reader="delivery"):
                fixture.delivery(status=1)


class ArchivedApprovalCompatibilityTests(unittest.TestCase):
    """Historical review summaries may abbreviate completed repair assignments."""

    def historical_approval(self) -> tuple[InactiveFixConsumerTests, str]:
        fixture = WithdrawalApprovalBoundaryTests.fixture(self)
        identifier = "T-04-fix-current"
        fixture.approved = "1. Preserve the approved case identity — approved and resolved."
        fixture.created = [identifier]
        fixture.plan_rows.append(f"| {identifier} | Verify the recorded fingerprint | leaf | reviewed |")
        fixture.extra_blocks = fixture.active.replace("T-01 | active product", f"{identifier} | repair")
        fixture.classification = (
            "| Issue | Severity | Gate 1 | Gate 2 | Gate 3 | Gate 4 | Grouping | Branch |\n"
            "| --- | --- | --- | --- | --- | --- | --- | --- |\n"
            f"| #1 Verify the recorded fingerprint | important | pass | pass | pass | pass | shared | {identifier} |"
        )
        fixture.write(TASK / identifier / "description.md", "## Goal\nVerify the recorded fingerprint.\n")
        return fixture, fixture.render()

    def test_archived_review_accepts_the_preserved_pre_verification_issue_wording(self) -> None:
        fixture, pending = self.historical_approval()
        pending_task = fixture.task
        fixture.assert_completion(1)
        fixture.delivery(status=1)

        archived = pending_task.parent.parent / "completed" / pending_task.name
        archived.parent.mkdir()
        pending_task.rename(archived)
        state_path = archived / "state.md"
        argv = [sys.executable, "-B", str(SOURCE / "scripts/finalization_evidence.py"), str(state_path), "--canonical"]
        completed = pending.replace("- validation: in-progress", "- validation: complete")
        finalized = completed.replace("- validation: complete", "- validation: complete\n- finalization: complete")
        modern = finalized.replace("## Issue List\n", "verification: review task review none — unavailable\n"
                                   "## Issue List\n")
        ambiguous = finalized.replace("- finalization: complete\n",
                                      "- finalization: complete\n- finalization: in progress\n")
        for condition, evidence, status in (("unfinished", completed, 1), ("historical", finalized, 0),
                                             ("modern", modern, 1), ("ambiguous", ambiguous, 1)):
            with self.subTest(archive=condition):
                state_path.write_text(evidence, encoding="utf-8")
                result = subprocess.run(argv, cwd=fixture.repo, env=fixture.env, text=True,
                                        capture_output=True, timeout=20)
                self.assertEqual(result.returncode, status, result.stderr)
                self.assertEqual(state_path.read_text(encoding="utf-8"), evidence)

    def test_archive_audit_accepts_a_relative_path_from_its_archive_directory(self) -> None:
        fixture, pending = self.historical_approval()
        archived = fixture.task.parent.parent / "completed" / fixture.task.name
        archived.parent.mkdir()
        fixture.task.rename(archived)
        finalized = pending.replace("- validation: in-progress", "- validation: complete\n- finalization: complete")
        state_path = archived / "state.md"
        state_path.write_text(finalized, encoding="utf-8")
        result = subprocess.run([sys.executable, "-B", str(SOURCE / "scripts/finalization_evidence.py"),
                                 str(state_path.relative_to(archived.parent)), "--canonical"],
                                cwd=archived.parent, env=fixture.env, text=True, capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(state_path.read_text(encoding="utf-8"), finalized)


class LinkedWithdrawalCheckoutTests(unittest.TestCase):
    def test_a_base_ref_does_not_hide_source_edits_in_its_linked_checkout(self) -> None:
        fixture = AllocationOnlyWithdrawalTests.fixture(self)
        state = AllocationOnlyWithdrawalTests.allocation(self, fixture)
        worktree = fixture.root / "withdrawn-checkout"
        fixture.git("worktree", "add", str(worktree), "withdrawn-allocation")
        self.assertEqual(fixture.delivery()["items"], ["T-01"])
        for relative in ("src/a.py", "src/unfinished.py"):
            with self.subTest(path=relative):
                modified = worktree / relative
                original = modified.read_bytes() if modified.exists() else None
                edited = (original or b"") + b"\n# Uncommitted repair in the allocated checkout.\n"
                modified.write_bytes(edited)
                try:
                    fixture.assert_completion(0)
                    fixture.delivery(status=1)
                    self.assertEqual(modified.read_bytes(), edited)
                    self.assertEqual((fixture.task / "state.md").read_text(), state)
                    self.assertEqual(fixture.git("rev-parse", "refs/heads/withdrawn-allocation").strip(),
                                     fixture.base)
                finally:
                    if original is None:
                        modified.unlink()
                    else:
                        modified.write_bytes(original)


class DeliveryGuidanceContractTests(unittest.TestCase):
    """Operators can configure, inspect and retire the delivered review evidence."""

    source = ReviewWorkflowContractTests.source

    def mentions(self, text: str, patterns: tuple[str, ...]) -> None:
        flat = " ".join(text.casefold().split())
        for pattern in patterns:
            with self.subTest(topic=pattern):
                self.assertIsNotNone(re.search(pattern, flat), f"Missing guidance: {pattern}")

    def test_operating_references_cover_provenance_reuse_and_recovery(self) -> None:
        requirements = {
            "docs/USAGE.md": (
                r"scoped-verification\.py", r"contract-verification",
                r"reusable:", r"receipt", r"finding-led", r"full.review",
                r"orchestrail-verification/", r"verification/reviews/",
                r"worktree", r"(?:content|input).*(?:digest|hash|bound)",
            ),
            "docs/PIPELINE.md": (
                r"contract-verification", r"(?:receipt|review record)",
                r"finding-led", r"full.review", r"\]\([^)]*usage\.md(?:#[^)]*)?\)",
            ),
            "scripts/README.md": (
                r"scoped-verification\.py", r"check-scoped-verification\.py",
                r"receipt", r"reus", r"\]\([^)]*usage\.md(?:#[^)]*)?\)",
            ),
        }
        for path, patterns in requirements.items():
            with self.subTest(path=path):
                self.mentions(self.source(path), patterns)
        self.mentions(self.source(".ai/context/runbook.md"), (
            r"python3 -i scripts/check-scoped-verification\.py",
            r"orchestrail_scoped_verification=off", r"full.review",
            r"orchestrail-verification/", r"verification/",
            r"(?:remov|delet|clean)", r"(?:no|not|stop|inactive).*review",
        ))

    def test_vocabulary_and_inventory_describe_the_delivered_components(self) -> None:
        vocabulary = self.source(".ai/principles/domain.md")
        for term in ("Review record", "Check receipt", "Coverage plan", "Obligation",
                     "Finding-led recheck", "Fix diff", "Scope"):
            with self.subTest(term=term):
                self.assertIsNotNone(re.search(r"(?mi)^\|\s*\*\*" + re.escape(term)
                                               + r"\*\*\s*\|\s*\S.+\|", vocabulary), term)
        architecture = self.source(".ai/memory/architecture.md")
        for name in ("scoped-verification.py", "check-scoped-verification.py"):
            with self.subTest(script=name):
                self.assertIn("scripts/" + name, architecture)
        counts = re.search(r"Current inventory: (\d+) workflows, (\d+) rules, (\d+) principles, "
                           r"(\d+) shell and (\d+) Python files", architecture)
        self.assertIsNotNone(counts, "Architecture must report its source inventory")
        actual = [len(list((SOURCE / directory).glob(pattern))) for directory, pattern in (
            ("workflows", "*.md"), ("rules", "*.md"), ("principles", "*.md"),
            ("scripts", "*.sh"), ("scripts", "*.py"))]
        self.assertEqual([int(value) for value in counts.groups()], actual)

    def test_accepted_decision_records_design_and_each_assigned_audit_disposition(self) -> None:
        index = self.source(".ai/adr/index.md")
        rows = [line for line in index.splitlines()
                if "scoped-verification" in line and "Accepted" in line]
        self.assertEqual(len(rows), 1, "Index must identify one Accepted scoped verification decision")
        links = re.findall(r"\]\(([^)]+\.md)\)", rows[0])
        self.assertEqual(len(links), 1)
        decision = self.source(".ai/adr/" + links[0])
        self.mentions(decision, (
            r"accepted", r"content.bound", r"opt.in", r"review.side",
            r"whole.tree", r"worktree root", r"finding-led", r"expan",
            r"composite.*full", r"standard", r"write.once", r"shared",
            r"/\.ai/tasks/\*/\*/verification/", r"orchestrail_scoped_verification",
        ))
        assessment = SOURCE / "docs/audits/2026-11-17-rules-workflows-audit.assessment.json"
        if not assessment.exists():
            self.mentions(decision, (r"no audit proposal was available",))
            return
        findings = json.loads(assessment.read_text(encoding="utf-8"))["findings"]
        for finding in findings:
            if finding["owner"] != "15":
                continue
            with self.subTest(proposal=finding["id"]):
                entries = [line for line in decision.splitlines() if finding["id"] in line]
                self.assertEqual(len(entries), 1, "Each assigned proposal needs one disposition")
                self.assertRegex(entries[0].casefold(), r"(?:implemented|declined).+\w")


if __name__ == "__main__":
    unittest.main(verbosity=2)
