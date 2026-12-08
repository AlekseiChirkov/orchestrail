#!/usr/bin/env python3
"""Check review preparation through its public CLI in disposable Git fixtures.

Run: python3 -I scripts/check-scoped-verification.py. Requires Python 3.11+
and Git; exits zero only when every unittest passes. Fixture processes use
isolated home and Git configuration and never write to the source checkout.
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SOURCE = Path(__file__).resolve().parents[1]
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
