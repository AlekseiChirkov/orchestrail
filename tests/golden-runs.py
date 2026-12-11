#!/usr/bin/env python3
"""Offline tests for the golden-run cases and evaluator."""

import ast
from datetime import datetime, timedelta, timezone
import errno
import fcntl
import hashlib
from importlib.util import find_spec
import json
import os
import pty
import re
import select
import shlex
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from uuid import UUID
from pathlib import Path
from textwrap import dedent
from typing import Any
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "tests" / "golden" / "cases"
CONTEXT = ".ai"
TEST_COMMAND = ["python3", "-m", "pytest", "-q", "tests"]
PACKAGE_NAMES = {"flat": "textstats", "composite": "money", "quick": "slug", "bugfix": "pager"}
WORKFLOWS = {
    "flat": {"spec-run": "full", "pipeline": "full"},
    "composite": {"spec-run": "full"},
    "quick": {"pipeline": "quick"},
    "bugfix": {"bugfix": "quick"},
}
DEFECTS = {
    "flat": {"D-1": "important", "D-2": "important", "D-3": "optional"},
    "composite": {"D-1": "critical", "D-2": "important"},
    "quick": {"D-1": "critical", "D-2": "important"},
    "bugfix": {"D-1": "critical", "D-2": "important"},
}
sys.path.insert(0, str(ROOT / "scripts"))

try:
    import pytest
except ImportError:
    pytest = None

requires_pytest = unittest.skipUnless(pytest is not None, "optional dependency unavailable")


class GoldenCaseTests(unittest.TestCase):
    def case_tools(self):
        self.assertIsNotNone(find_spec("golden_cases"), "The golden case loader has not been supplied")
        import golden_cases

        return golden_cases

    def case_file(self, name):
        path = CASES / name / "case.json"
        self.assertTrue(path.is_file(), f"The catalog has no {name} case")
        return path

    def test_catalog_matches_case_and_workflow_contracts(self):
        for name, workflows in WORKFLOWS.items():
            with self.subTest(case=name):
                path = self.case_file(name)
                data = self.case_tools().load_case(path.parent)

                self.assertEqual(data["schema_version"], 1)
                self.assertEqual(data["case"], name)
                self.assertEqual(data["test_command"], TEST_COMMAND)
                self.assertEqual(data["test_globs"], ["tests/**/*.py"])
                self.assertEqual(data["max_changed_files"], 3 if name in {"quick", "bugfix"} else None)
                self.assertIs(data["published"], name == "flat")
                self.assertEqual(len(data["acceptance_ids"]), 4 if name == "quick" else 3)
                self.assertIn(f"{CONTEXT}/**", data["allowed_paths"])
                self.assertEqual(set(data["workflows"]), set(workflows))
                for workflow, flow in workflows.items():
                    entry = data["workflows"][workflow]
                    self.assertEqual(entry["entry"], workflow)
                    self.assertEqual(entry["expect_flow"], flow)
                    self.assertIs(entry["commits"], workflow == "spec-run")
                    self.assertIs(type(entry.get("parallel", 1)), int)
                    self.assertEqual(entry.get("parallel", 1), 1)
                    prompt = shlex.split(entry["prompt"])
                    self.assertEqual(prompt[0], f"/{workflow}")
                    self.assertNotIn("--allow-pr", prompt)
                    self.assertNotIn("--repo", prompt)
                    if workflow == "bugfix":
                        self.assertEqual(prompt[1:], ["docs/defect-total-pages.md", "--auto-mode"])
                if name == "flat":
                    self.assertEqual(
                        data["dependency_chain"],
                        ["src/textstats/tokenize.py", "src/textstats/counts.py", "src/textstats/top.py"],
                    )
                else:
                    self.assertEqual(data["dependency_chain"], [])
                if name in {"quick", "bugfix"}:
                    package = PACKAGE_NAMES[name]
                    self.assertCountEqual(data["allowed_paths"], [
                        f"src/{package}/__init__.py", f"tests/test_{package}.py", f"{CONTEXT}/**",
                    ])

    def test_seeds_declare_unreleased_packages_and_numbered_criteria(self):
        for name in WORKFLOWS:
            with self.subTest(case=name):
                path = self.case_file(name)
                case = self.case_tools().load_case(path.parent)
                project = path.parent / "project"
                context = project / CONTEXT
                architecture = (context / "memory" / "architecture.md").read_text(encoding="utf-8")
                self.assertIn("unreleased", architecture.casefold())
                self.assertIn("no consumers", architecture.casefold())
                runbook = (context / "context" / "runbook.md").read_text(encoding="utf-8")
                test_line = next(line for line in runbook.splitlines() if line.startswith("test:"))
                self.assertEqual(shlex.split(test_line.split(":", 1)[1]), case["test_command"])
                self.assertIn(
                    f"{CONTEXT}/",
                    (project / ".gitignore").read_text(encoding="utf-8").splitlines(),
                )
                self.assertTrue((project / "CLAUDE.md").is_file())
                self.assertTrue((context / "memory" / "state.md").is_file())
                self.assertTrue((context / "adr" / "index.md").is_file())
                self.assertTrue(list((context / "principles").glob("*.md")))
                for entry in case["workflows"].values():
                    prompt = shlex.split(entry["prompt"])
                    specification = (project / prompt[1]).read_text(encoding="utf-8")
                    self.assertEqual(
                        set(re.findall(r"\bAC-\d+\b", specification)), set(case["acceptance_ids"]),
                    )
                    if name == "composite":
                        self.assertIn("integer cents", specification.casefold())

    def test_seed_and_hidden_tests_only_import_offline_dependencies(self):
        for name, package in PACKAGE_NAMES.items():
            with self.subTest(case=name):
                directory = self.case_file(name).parent
                allowed = sys.stdlib_module_names | {"pytest", package}
                for test_directory in (directory / "project" / "tests", directory / "hidden" / "tests"):
                    sources = sorted(test_directory.rglob("*.py"))
                    self.assertGreater(len(sources), 0, str(test_directory))
                    for source in sources:
                        module = ast.parse(source.read_text(encoding="utf-8"))
                        for node in ast.walk(module):
                            if isinstance(node, ast.Import):
                                imports = [alias.name for alias in node.names]
                            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                                imports = [node.module]
                            else:
                                continue
                            for imported in imports:
                                self.assertIn(imported.split(".")[0], allowed, str(source))

    @requires_pytest
    def test_seed_open_tests_pass_before_any_workflow_edits(self):
        for name in WORKFLOWS:
            with self.subTest(case=name), tempfile.TemporaryDirectory() as temporary:
                path = self.case_file(name)
                tools = self.case_tools()
                case = tools.load_case(path.parent)
                project = Path(temporary) / name
                shutil.copytree(path.parent / "project", project)

                result = tools.run_command([sys.executable, *case["test_command"][1:]], cwd=project)

                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_materialized_seed_preserves_digest_and_ignores_local_context(self):
        tools = self.case_tools()
        for name in WORKFLOWS:
            with self.subTest(case=name), tempfile.TemporaryDirectory() as temporary:
                case = self.case_file(name).parent
                project = Path(temporary) / name
                shutil.copytree(case / "project", project)

                self.assertEqual(tools.tree_digest(project), tools.seed_digest(case))
                self.assertFalse((project / ".gitignore").is_symlink())
                result = tools.run_command(["git", "init", "-q"], cwd=project)
                self.assertEqual(result.returncode, 0, result.stderr)
                local_context = f"{CONTEXT}/memory/state.md"
                result = tools.run_command(["git", "check-ignore", local_context], cwd=project)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), local_context)

    def test_defect_catalog_maps_each_hidden_test_once(self):
        for name, severities in DEFECTS.items():
            with self.subTest(case=name):
                directory = self.case_file(name).parent
                data = self.case_tools().load_defects(directory)
                hidden = directory / "hidden"
                hidden_tests = []
                for path in sorted((hidden / "tests").glob("*.py")):
                    module = ast.parse(path.read_text(encoding="utf-8"))
                    for node in module.body:
                        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                            hidden_tests.append(f"{path.relative_to(hidden).as_posix()}::{node.name}")

                self.assertEqual(data["schema_version"], 1)
                self.assertCountEqual(
                    [row["defect_id"] for row in data["defects"]], list(severities),
                )
                self.assertEqual(
                    {row["defect_id"]: row["severity"] for row in data["defects"]}, severities,
                )
                self.assertCountEqual(
                    [test for row in data["defects"] for test in row["detected_by"]], hidden_tests,
                )

    def test_defect_loader_rejects_unmapped_and_multiply_mapped_tests(self):
        tools = self.case_tools()
        for change in ("missing", "duplicate"):
            with self.subTest(mapping=change), tempfile.TemporaryDirectory() as temporary:
                original = self.case_file("flat").parent
                case = Path(temporary) / original.name
                shutil.copytree(original, case)
                path = case / "hidden" / "defects.json"
                data = json.loads(path.read_bytes())
                test = data["defects"][0]["detected_by"][0]
                if change == "missing":
                    data["defects"][0]["detected_by"].remove(test)
                else:
                    data["defects"][1]["detected_by"].append(test)
                path.write_text(json.dumps(data), encoding="utf-8")

                with self.assertRaises(ValueError):
                    tools.load_defects(case)

    def test_case_loader_rejects_unknown_versions_and_malformed_fields(self):
        tools = self.case_tools()
        path = self.case_file("flat")
        original = json.loads(path.read_bytes())
        for field, value in (
            ("schema_version", 2), ("schema_version", True), ("case", "other"),
            ("allowed_paths", f"{CONTEXT}/**"), ("published", 1),
            ("pinned_tests", [5]), ("workflows", []),
        ):
            with self.subTest(field=field, value=value), tempfile.TemporaryDirectory() as temporary:
                case = Path(temporary) / "flat"
                shutil.copytree(path.parent, case)
                data = dict(original, **{field: value})
                (case / "case.json").write_text(json.dumps(data), encoding="utf-8")

                with self.assertRaises(ValueError):
                    tools.load_case(case)

    def test_case_loader_rejects_unsupported_parallel_values_with_case_and_workflow(self):
        tools = self.case_tools()
        path = self.case_file("composite")
        for parallel in (2, 0, "1", True):
            with self.subTest(parallel=parallel), tempfile.TemporaryDirectory() as temporary:
                case = Path(temporary) / "composite"
                shutil.copytree(path.parent, case)
                data = json.loads(path.read_bytes())
                data["workflows"]["spec-run"]["parallel"] = parallel
                (case / "case.json").write_text(json.dumps(data), encoding="utf-8")

                with self.assertRaisesRegex(ValueError, "parallel-unsupported") as error:
                    tools.load_case(case)
                self.assertIn("composite", str(error.exception))
                self.assertIn("spec-run", str(error.exception))

    def test_strict_json_rejects_duplicates_nonfinite_and_non_integer_numbers(self):
        tools = self.case_tools()
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "sample.json"
            for content in (
                '{"outer":{"x":1,"x":2}}', '{"x":NaN}', '{"x":Infinity}',
                '{"x":-Infinity}', '{"x":1.0}', '{"x":1e2}',
            ):
                with self.subTest(content=content):
                    path.write_text(content, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        tools.read_json(path)

            path.write_text('{"cost":"1.25","count":2}', encoding="utf-8")
            self.assertEqual(tools.read_json(path), {"cost": "1.25", "count": 2})

    def test_canonical_json_sorts_keys_and_encodes_compact_utf8(self):
        tools = self.case_tools()

        encoded = tools.canonical_json({"label": "café", "counts": {"z": 0, "a": 1}})

        self.assertEqual(encoded, '{"counts":{"a":1,"z":0},"label":"café"}'.encode("utf-8"))

    def test_tree_digest_is_path_independent_and_skips_only_git_and_bytecode_directories(self):
        tools = self.case_tools()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            original = root / "original"
            original.mkdir()
            (original / "nested").mkdir()
            (original / "z").write_bytes(b"last\n")
            (original / "nested" / "a").write_bytes(b"first\n")
            (original / "nested" / "alias").symlink_to("a")
            (original / ".keep").write_bytes(b"keep\n")
            clone = root / "clone"
            shutil.copytree(original, clone, symlinks=True)
            for ignored in (clone / ".git", clone / "nested" / "__pycache__"):
                ignored.mkdir()
                (ignored / "untracked").write_bytes(b"ignored")
            entries = (
                (".keep", b"keep\n"), ("nested/a", b"first\n"),
                ("nested/alias", b"first\n"), ("z", b"last\n"),
            )
            expected = hashlib.sha256("".join(
                f"{hashlib.sha256(content).hexdigest()}  {path}\n" for path, content in entries
            ).encode("utf-8")).hexdigest()

            self.assertEqual(tools.tree_digest(original), expected)
            self.assertEqual(tools.tree_digest(clone), expected)

    def test_tree_digest_refuses_external_broken_and_directory_links(self):
        tools = self.case_tools()
        with tempfile.TemporaryDirectory() as temporary:
            parent = Path(temporary)
            root = parent / "root"
            root.mkdir()
            (root / "directory").mkdir()
            (parent / "external").write_text("external", encoding="utf-8")
            for target in ("../external", "missing", "directory"):
                with self.subTest(target=target):
                    link = root / "link"
                    link.symlink_to(target)
                    try:
                        with self.assertRaises(ValueError):
                            tools.tree_digest(root)
                    finally:
                        link.unlink()

    def test_case_and_seed_digests_cover_distinct_trees(self):
        tools = self.case_tools()
        with tempfile.TemporaryDirectory() as temporary:
            case = Path(temporary) / "example"
            project = case / "project"
            project.mkdir(parents=True)
            (project / CONTEXT).mkdir()
            (project / CONTEXT / "context").write_text("seed context", encoding="utf-8")
            (case / "case.json").write_text("{}", encoding="utf-8")
            seed_before = tools.seed_digest(case)
            case_before = tools.case_digest(case)
            (case / "hidden").mkdir()
            (case / "hidden" / "probe").write_text("hidden probe", encoding="utf-8")

            self.assertEqual(seed_before, tools.tree_digest(project))
            self.assertEqual(tools.seed_digest(case), seed_before)
            self.assertNotEqual(tools.case_digest(case), case_before)
            self.assertEqual(tools.case_digest(case), tools.tree_digest(case))

    def test_suite_runs_other_checks_and_exits_three_without_pytest(self):
        tools = self.case_tools()
        isolated_suite = dedent("""\
            import os
            import re
            import runpy
            import sys

            def audit(event, args):
                if event not in {"subprocess.Popen", "os.exec", "os.posix_spawn"}:
                    return
                executable, argv, *_ = args
                if isinstance(argv, (str, bytes)):
                    argv = [argv]
                command = [os.fsdecode(executable), *(os.fsdecode(arg) for arg in argv)]
                installer = any(
                    re.fullmatch(r"pip(?:3(?:[.][0-9]+)?)?|ensurepip", os.path.basename(piece))
                    for piece in command
                )
                if installer or ("-m" in command and "venv" in command):
                    print("unexpected package installer", file=sys.stderr)
                    raise RuntimeError("unexpected package installer")

            sys.addaudithook(audit)
            sys.argv = sys.argv[1:]
            runpy.run_path(sys.argv[0], run_name="__main__")
        """)
        checks = (
            "GoldenCaseTests.test_catalog_matches_case_and_workflow_contracts",
            "GoldenCaseTests.test_tree_digest_is_path_independent_and_skips_only_git_and_bytecode_directories",
            "GoldenCaseTests.test_seed_open_tests_pass_before_any_workflow_edits",
        )
        result = tools.run_command(
            [sys.executable, "-I", "-S", "-c", isolated_suite, __file__, "-v", *checks], cwd=ROOT,
        )

        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertNotIn("unexpected package installer", result.stderr)
        provisioning = "python3 -m venv <dir> && <dir>/bin/pip install pytest"
        diagnostics = [
            line for line in (result.stderr + result.stdout).splitlines()
            if (re.search(r"\bpytest\b", line) and " ... " not in line)
        ]
        self.assertEqual(len(diagnostics), 1, result.stderr + result.stdout)
        self.assertIn(provisioning, diagnostics[0])
        self.assertRegex(result.stderr, r"test_catalog_matches_case_and_workflow_contracts.* \.\.\. ok")
        self.assertRegex(result.stderr, r"test_tree_digest_is_path_independent.* \.\.\. ok")
        self.assertRegex(result.stderr, r"test_seed_open_tests_pass_before_any_workflow_edits.* \.\.\. skipped")

    def test_seed_context_is_ignored_in_a_symlink_preserving_copy(self) -> None:
        tools = self.case_tools()
        for name in WORKFLOWS:
            with tempfile.TemporaryDirectory() as temporary:
                project = Path(temporary) / name
                source = self.case_file(name).parent / "project"
                shutil.copytree(source, project, symlinks=True)
                context_file = f"{CONTEXT}/memory/state.md"

                result = tools.run_command(["git", "init", "-q"], cwd=project)
                self.assertEqual(result.returncode, 0, result.stderr)
                result = tools.run_command(["git", "check-ignore", context_file], cwd=project)

                with self.subTest(case=name, check="effective Git rule"):
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout.strip(), context_file)
                with self.subTest(case=name, check="regular ignore file"):
                    ignore_file = project / ".gitignore"
                    self.assertTrue(ignore_file.is_file() and not ignore_file.is_symlink())

    def test_hidden_class_test_must_have_one_defect_mapping(self) -> None:
        tools = self.case_tools()
        with tempfile.TemporaryDirectory() as temporary:
            source = self.case_file("flat").parent
            case = Path(temporary) / source.name
            shutil.copytree(source, case)
            hidden = case / "hidden"
            (hidden / "tests" / "test_extra.py").write_text(
                "class TestExtra:\n"
                "    def test_unmapped(self) -> None:\n"
                "        assert 2 + 2 == 4\n",
                encoding="utf-8",
            )
            mapping = hidden / "defects.json"
            node_id = "tests/test_extra.py::TestExtra::test_unmapped"

            with self.subTest(mapping="missing"):
                with self.assertRaises(ValueError):
                    tools.load_defects(case)

            data = json.loads(mapping.read_bytes())
            data["defects"][0]["detected_by"].append(node_id)
            mapping.write_bytes(tools.canonical_json(data))

            with self.subTest(mapping="present"):
                try:
                    loaded = tools.load_defects(case)
                except ValueError as error:
                    self.fail(f"One defect mapped to a collected class test must load: {error}")
                self.assertIn(node_id, loaded["defects"][0]["detected_by"])

    def test_hidden_unittest_cases_require_class_qualified_defect_mappings(self) -> None:
        tools = self.case_tools()
        with tempfile.TemporaryDirectory() as temporary:
            original = self.case_file("flat").parent
            case = Path(temporary) / original.name
            shutil.copytree(original, case)
            hidden = case / "hidden"
            (hidden / "tests" / "test_unittest_cases.py").write_text(
                dedent("""\
                    import unittest
                    from unittest import TestCase as BaseCase


                    class RegressionSuite(unittest.TestCase):
                        def test_retains_punctuation(self) -> None:
                            self.assertEqual("red, fox".split(), ["red,", "fox"])


                    class AliasSuite(BaseCase):
                        def test_strips_surrounding_spaces(self) -> None:
                            self.assertEqual("  fox  ".strip(), "fox")


                    class InheritedSuite(RegressionSuite):
                        def test_normalizes_case(self) -> None:
                            self.assertEqual("FOX".lower(), "fox")
                """),
                encoding="utf-8",
            )
            mapping = hidden / "defects.json"
            node_ids = [
                "tests/test_unittest_cases.py::RegressionSuite::test_retains_punctuation",
                "tests/test_unittest_cases.py::AliasSuite::test_strips_surrounding_spaces",
                "tests/test_unittest_cases.py::InheritedSuite::test_retains_punctuation",
                "tests/test_unittest_cases.py::InheritedSuite::test_normalizes_case",
            ]

            with self.subTest(mapping="missing"):
                with self.assertRaises(ValueError):
                    tools.load_defects(case)

            data = json.loads(mapping.read_bytes())
            data["defects"][0]["detected_by"].extend(node_ids)
            mapping.write_bytes(tools.canonical_json(data))

            with self.subTest(mapping="present"):
                try:
                    loaded = tools.load_defects(case)
                except ValueError as error:
                    self.fail(f"Mappings for collected unittest methods must load: {error}")
                self.assertTrue(set(node_ids) <= set(loaded["defects"][0]["detected_by"]))


    def test_stdlib_suite_check_is_run_by_an_interpreter_without_pytest(self) -> None:
        tools = self.case_tools()
        test_name = "test_suite_runs_other_checks_and_exits_three_without_pytest"
        result = tools.run_command(
            [sys.executable, "-I", "-S", __file__, "-v", f"GoldenCaseTests.{test_name}"],
            cwd=ROOT,
        )

        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertRegex(result.stderr, rf"{test_name}.* \.\.\. ok")


class GoldenReferenceTests(unittest.TestCase):
    def setUp(self):
        import golden_cases

        self.tools = golden_cases
        self.dispatcher = ROOT / "scripts" / "golden-eval.py"
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.temporary = Path(temporary.name)

    def reference_argv(self, case, workflow, out, date_base=None):
        argv = ["build-reference", "--case", str(case), "--workflow", workflow, "--out", str(out)]
        if date_base is not None:
            argv.extend(("--date-base", date_base))
        return argv

    def machine_output(self, result, code):
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        try:
            value = self.tools.loads_json(result.stdout)
        except ValueError as error:
            self.fail(f"Expected one JSON object on stdout: {error}\n{result.stderr}")
        self.assertIsInstance(value, dict)
        return value

    def build(self, case, workflow, suffix="", *, date_base=None):
        out = self.temporary / f"{Path(case).name}-{workflow}{suffix}"
        result = self.tools.run_command(
            [sys.executable, "-I", str(self.dispatcher),
             *self.reference_argv(case, workflow, out, date_base)],
            cwd=ROOT,
        )
        output = self.machine_output(result, 0)
        roots = []
        for key in ("workspace", "run_log", "helper_home"):
            self.assertIsInstance(output.get(key), str, f"Missing {key} in {output}")
            directory = Path(output[key]).resolve()
            self.assertTrue(directory.is_relative_to(out.resolve()))
            self.assertTrue(directory.is_dir(), directory)
            roots.append(directory)
        self.assertEqual(len(set(roots)), len(roots))
        return tuple(roots)

    def git(self, workspace, *args):
        result = self.tools.run_command(["git", *args], cwd=workspace)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def commit_metadata(self, workspace, commit):
        from datetime import datetime

        fields = self.git(workspace, "show", "-s", "--format=%s%n%an%n%ae%n%aI%n%cn%n%ce%n%cI", commit)
        subject, author, author_email, authored, committer, committer_email, committed = fields.splitlines()
        return [subject, author, author_email, datetime.fromisoformat(authored).isoformat(),
                committer, committer_email, datetime.fromisoformat(committed).isoformat()]

    def test_hostile_git_config_and_date_base_preserve_reference_trees(self):
        import os
        from unittest.mock import patch

        home = self.temporary / "user home"
        hooks = home / "hooks"
        hooks.mkdir(parents=True)
        signing_program = home / "sign"
        pre_commit = hooks / "pre-commit"
        for program in (signing_program, pre_commit):
            program.write_text('#!/bin/sh\nprintf "ran" > "$HOME/unexpected-git-program"\nexit 73\n',
                               encoding="utf-8")
            program.chmod(0o755)
        (home / ".gitconfig").write_text(
            f'[commit]\n\tgpgsign = true\n[gpg]\n\tprogram = "{signing_program}"\n'
            f'[core]\n\thooksPath = "{hooks}"\n\tautocrlf = true\n'
            '[init]\n\tdefaultObjectFormat = sha256\n',
            encoding="utf-8",
        )
        date = "2006-02-03T04:05:06Z"
        with patch.dict(os.environ, {
            "HOME": str(home),
            "GIT_DIR": str(self.temporary / "incorrect-git-dir"),
            "GIT_AUTHOR_NAME": "Inherited Author",
            "GIT_DEFAULT_HASH": "sha256",
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": "commit.gpgsign",
            "GIT_CONFIG_VALUE_0": "true",
        }):
            first, _, _ = self.build("flat", "spec-run", "-first", date_base=date)
            second, _, _ = self.build("flat", "spec-run", "-second", date_base=date)
            shifted, _, _ = self.build(
                "flat", "spec-run", "-shifted", date_base="2007-02-03T04:05:06Z",
            )

        self.assertFalse((home / "unexpected-git-program").exists())
        self.assertEqual(self.tools.tree_digest(first), self.tools.tree_digest(second))
        refs = ("for-each-ref", "--format=%(refname) %(objectname)")
        self.assertEqual(self.git(first, *refs), self.git(second, *refs))
        self.assertEqual(self.git(first, "rev-parse", "--show-object-format").strip(), "sha1")
        log = ("log", "--topo-order", "--reverse", "--all", "--format=%H %T")
        base = [line.split() for line in self.git(first, *log).splitlines()]
        moved = [line.split() for line in self.git(shifted, *log).splitlines()]
        self.assertGreater(len(base), 1)
        self.assertEqual(len(base), len(moved))
        self.assertEqual(base[0], moved[0])
        self.assertEqual(self.commit_metadata(first, base[0][0]), [
            "seed: initial project",
            "Golden Seed", "seed@example.invalid", "2000-01-01T00:00:00+00:00",
            "Golden Seed", "seed@example.invalid", "2000-01-01T00:00:00+00:00",
        ])
        for (old_commit, old_tree), (new_commit, new_tree) in zip(base[1:], moved[1:]):
            self.assertNotEqual(old_commit, new_commit)
            self.assertEqual(old_tree, new_tree)

    def run_events(self, log):
        runs = sorted((log / "runs").glob("*.jsonl"))
        self.assertTrue(runs, f"No run-log files in {log}")
        events = [json.loads(line)
                  for run in runs for line in run.read_text(encoding="utf-8").splitlines()]
        self.assertGreaterEqual(len(events), 3)
        self.assertEqual(events[0]["event"], "run-start")
        self.assertEqual(events[-1]["event"], "run-end")
        self.assertTrue(any(event["event"] == "step" for event in events))
        return events

    def test_catalog_run_logs_preserve_order_and_step_values(self):
        fields = ("event", "step", "subtask", "outcome", "tests", "gate")
        for case, workflows in WORKFLOWS.items():
            for workflow in workflows:
                with self.subTest(case=case, workflow=workflow):
                    date = "2005-03-04T05:06:07Z"
                    workspace, first, _ = self.build(case, workflow, "-first", date_base=date)
                    _, second, _ = self.build(case, workflow, "-second", date_base=date)
                    first_events = self.run_events(first)
                    second_events = self.run_events(second)
                    self.assertEqual(
                        [tuple(event.get(field) for field in fields) for event in first_events],
                        [tuple(event.get(field) for field in fields) for event in second_events],
                    )
                    self.assertEqual(self.git(workspace, "remote"), "")

    @requires_pytest
    def test_catalog_reference_workspaces_pass_all_open_and_hidden_tests(self):
        for case, workflows in WORKFLOWS.items():
            for workflow in workflows:
                with self.subTest(case=case, workflow=workflow):
                    workspace, _, _ = self.build(case, workflow)
                    source = CASES / case
                    argv = self.tools.load_case(source)["test_command"]
                    self.assertFalse((workspace / "hidden").exists())
                    self.assertFalse((workspace / "reference").exists())
                    result = self.tools.run_command([sys.executable, *argv[1:]], cwd=workspace)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

                    hidden = source / "hidden"
                    defects = self.tools.load_defects(source)["defects"]
                    nodes = [str(hidden / node)
                             for defect in defects for node in defect["detected_by"]]
                    hidden_result = self.tools.run_command(
                        [sys.executable, "-B", "-m", "pytest", "-q", "-c", "pyproject.toml", *nodes],
                        cwd=workspace,
                    )
                    self.assertEqual(hidden_result.returncode, 0, hidden_result.stdout + hidden_result.stderr)

    def test_helper_home_matches_the_committed_source_tree(self):
        _, _, helper = self.build("quick", "pipeline")
        tracked = self.git(ROOT, "ls-tree", "-r", "--name-only", "HEAD").splitlines()
        allowed = {path for path in tracked
                   if path.split("/", 1)[0] not in ("tests", CONTEXT, "docs")}
        actual = {path.relative_to(helper).as_posix() for path in helper.rglob("*") if path.is_file()}
        self.assertEqual(actual, allowed)
        for relative in ("scripts/log-step.sh", "rules/contract-tdd.md", "workflows/spec-run.md"):
            self.assertEqual(
                (helper / relative).read_bytes(),
                self.git(ROOT, "show", f"HEAD:{relative}").encode("utf-8"),
            )
        self.assertTrue((helper / "scripts" / "log-step.sh").stat().st_mode & 0o111)

    def test_invalid_parallel_does_not_create_output(self):
        case = self.temporary / "composite"
        shutil.copytree(CASES / "composite", case)
        case_file = case / "case.json"
        data = self.tools.read_json(case_file)
        for parallel in (2, 0, "1", True):
            with self.subTest(parallel=parallel):
                data["workflows"]["spec-run"]["parallel"] = parallel
                case_file.write_bytes(self.tools.canonical_json(data))
                out = self.temporary / "invalid-output"
                result = self.tools.run_command(
                    [sys.executable, "-I", str(self.dispatcher),
                     *self.reference_argv(case, "spec-run", out)],
                    cwd=ROOT,
                )
                output = self.machine_output(result, 2)
                self.assertEqual(output.get("reason"), "parallel-unsupported")
                self.assertIn("composite", result.stdout + result.stderr)
                self.assertIn("spec-run", result.stdout + result.stderr)
                self.assertFalse(out.exists())

    def test_dispatch_requires_python_311_and_emits_one_json_object(self):
        self.assertTrue(self.dispatcher.is_file(), f"Missing CLI entry point: {self.dispatcher}")
        simulate = dedent("""\
            import runpy
            import sys

            sys.version_info = tuple(map(int, sys.argv[1].split(".")))
            sys.argv = sys.argv[2:]
            runpy.run_path(sys.argv[0], run_name="__main__")
        """)
        out = self.temporary / "unavailable-output"
        for version, code in (("3.10", 3), ("3.11", 2)):
            with self.subTest(version=version):
                result = self.tools.run_command(
                    [sys.executable, "-I", "-c", simulate, version, str(self.dispatcher),
                     *self.reference_argv("missing-case", "spec-run", out)],
                    cwd=ROOT,
                )
                self.machine_output(result, code)
                if version == "3.10":
                    self.assertIn("3.11", result.stderr)
                self.assertFalse(out.exists())

    def test_history_resolves_merge_ids_and_keeps_executable_modes(self):
        case = self.temporary / "composite"
        shutil.copytree(CASES / "composite", case)
        reference = case / "reference" / "spec-run"
        if reference.exists():
            shutil.rmtree(reference)
        overlay = reference / "overlay"
        production = "src/money/format.py"
        committed = overlay / production
        committed.parent.mkdir(parents=True)
        committed.write_text('"""Executable reference change."""\n', encoding="utf-8")
        committed.chmod(0o755)
        rendered = overlay / CONTEXT / "commits"
        rendered.parent.mkdir()
        rendered.write_text("{C1}\n{c1}\n{C2}\n{c2}\n", encoding="utf-8")
        for name in (".git", "__pycache__"):
            (case / "project" / name).mkdir(exist_ok=True)
            (case / "project" / name / "seed-junk").write_text("ignore\n", encoding="utf-8")
        history = {
            "schema_version": 1,
            "date_base": "2001-01-01T00:00:00Z",
            "steps": [
                {"op": "branch", "name": "feat/reference-change", "from": "main"},
                {"op": "commit", "type": "feat", "subject": "Change formatting", "paths": [production]},
                {"op": "switch", "name": "main"},
                {"op": "merge", "branch": "feat/reference-change", "into": "main", "message": "Merge change"},
                {"op": "finalize"},
            ],
        }
        (reference / "history.json").write_bytes(self.tools.canonical_json(history))

        workspace, _, _ = self.build(case, "spec-run")

        changed = self.git(workspace, "rev-parse", "feat/reference-change").strip()
        merged = self.git(workspace, "rev-parse", "main").strip()
        self.assertEqual(self.git(workspace, "rev-parse", "main^2").strip(), changed)
        self.assertEqual(
            (workspace / CONTEXT / "commits").read_text(encoding="utf-8").splitlines(),
            [changed, changed[:7], merged, merged[:7]],
        )
        for commit, second in ((changed, "01"), (merged, "02")):
            self.assertEqual(
                self.commit_metadata(workspace, commit)[1:],
                ["Golden Reference", "reference@example.invalid", f"2001-01-01T00:00:{second}+00:00",
                 "Golden Reference", "reference@example.invalid", f"2001-01-01T00:00:{second}+00:00"],
            )
        self.assertEqual(
            self.git(workspace, "diff-tree", "--no-commit-id", "--name-only", "-r", changed).splitlines(),
            [production],
        )
        self.assertTrue(self.git(workspace, "ls-tree", "HEAD", production).startswith("100755 "))
        self.assertTrue(self.git(workspace, "ls-tree", "HEAD", "pyproject.toml").startswith("100644 "))
        for name in (".git", "__pycache__"):
            self.assertFalse((workspace / name / "seed-junk").exists())

    def completed_task(self, workspace, flow):
        states = sorted((workspace / CONTEXT / "tasks").glob("*/**/state.md"))
        self.assertEqual(len(states), 1, states)
        state_path, = states
        state = state_path.read_text(encoding="utf-8")
        self.assertRegex(state, rf"(?m)^flow: {flow}$")
        for phase in ("discovery", "execution", "validation"):
            self.assertRegex(state, rf"(?m)^- {phase}: complete$")
        return state_path.parent, state

    def check_branch_chain(self, workspace, state, leaves):
        branches = re.findall(r"(?m)^  branch: (\S+)$", state)
        bases = re.findall(r"(?m)^  base_branch: (\S+)$", state)
        base_commits = re.findall(r"(?m)^  base_commit: ([0-9a-f]{40})$", state)
        commit_fields = re.findall(r"(?m)^  commits: (.+)$", state)
        self.assertEqual(len(branches), leaves)
        self.assertEqual(len(set(branches)), leaves)
        self.assertEqual(bases, ["main", *branches[:-1]])
        self.assertEqual(len(base_commits), leaves)
        self.assertEqual(len(commit_fields), leaves)
        for branch, base, base_commit, commit_field in zip(branches, bases, base_commits, commit_fields):
            self.assertEqual(self.git(workspace, "rev-parse", base).strip(), base_commit)
            commits = self.git(workspace, "log", "--reverse", "--format=%H %s", f"{base}..{branch}").splitlines()
            self.assertEqual(len(commits), 2, (branch, commits))
            self.assertEqual(re.findall(r"\b[0-9a-f]{40}\b", commit_field),
                             [line.split(" ", 1)[0] for line in commits])
            test_id, test_subject = commits[0].split(" ", 1)
            self.assertTrue(test_subject.startswith("test: "), test_subject)
            self.assertTrue(commits[1].split(" ", 1)[1].startswith("feat: "), commits[1])
            files = self.git(workspace, "diff-tree", "--no-commit-id", "--name-only", "-r", test_id).splitlines()
            self.assertTrue(files)
            self.assertTrue(all(path.startswith("tests/") for path in files), files)

    def check_red_digests(self, workspace, state, leaves):
        digests = re.findall(r"(?m)^\s*tdd: red digest [—-] (.+)$", state)
        self.assertEqual(len(digests), leaves)
        tests = {node.name for path in (workspace / "tests").rglob("*.py")
                 for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
                 if isinstance(node, ast.FunctionDef)}
        for digest in digests:
            named = set(re.findall(r"\btest_\w+\b", digest))
            self.assertTrue(named, digest)
            self.assertTrue(named <= tests, named - tests)

    def test_catalog_artifacts_record_workflow_completion(self):
        for case, workflows in WORKFLOWS.items():
            for workflow, flow in workflows.items():
                with self.subTest(case=case, workflow=workflow):
                    workspace, log, _ = self.build(case, workflow)
                    task, state = self.completed_task(workspace, flow)
                    if case == "flat":
                        self.check_red_digests(workspace, state, 3)
                        data = self.tools.load_case(CASES / case)
                        modules = re.findall(r"(?m)^  target_files: (.+)$", state)
                        self.assertEqual([path for paths in modules for path in paths.split(", ")
                                          if path in data["dependency_chain"]], data["dependency_chain"])
                        contract, _, issue_list = state.partition("## Issue List\n")
                        self.assertIn("## Contract Check", contract)
                        for criterion in data["acceptance_ids"]:
                            self.assertRegex(contract, rf"(?m)^\| {criterion}\s*\| PASS\b")
                        self.assertRegex(issue_list, r"### Approved\s+None")
                        self.assertRegex(issue_list, r"### Deferred\s+None")
                        if workflow == "spec-run":
                            self.check_branch_chain(workspace, state, 3)
                        else:
                            self.assertNotRegex(state, r"(?m)^  (?:branch|base_branch|base_commit|commits|pr):")
                            executed = [event.get("subtask") for event in self.run_events(log)
                                        if event.get("step") == "execution-execute"
                                        and event.get("outcome") == "ok" and event.get("subtask")]
                            leaves = re.findall(r"(?m)^(T-[0-9]+[a-z]?) \| .* \| atomic-tests:", state)
                            self.assertEqual(len(leaves), 3)
                            self.assertEqual(executed, leaves)
                    elif case == "composite":
                        self.assertRegex(state, r"(?m)^\[composite\] .+rollup: done \| integration-validation: complete$")
                        self.assertNotRegex(state, r"(?m)^\s*branch_model:")
                        self.check_branch_chain(workspace, state, 2)
                    else:
                        self.assertIn("## Contract (quick)", state)
                        for heading in ("Off-limits", "Invariants", "Acceptance Criteria"):
                            self.assertIn(f"### {heading}", state)
                        self.assertIn("## TDD (quick)", state)
                        self.assertRegex(state, r"(?m)^red-observed: yes\b")
                        self.assertRegex(state, r"(?m)^green-observed: yes\b")
                        self.assertEqual(list(task.glob("T-*")), [])
                        if case == "bugfix":
                            self.assertRegex(task.name, r"^fix-[0-9]{2}-[a-z0-9-]+$")
                            self.assertRegex(state, r"(?m)^kind: bugfix$")
                            self.assertIn("## Reproduction", state)
                            for pinned in self.tools.load_case(CASES / case)["pinned_tests"]:
                                relative, function = pinned.split("::")
                                seed = CASES / case / "project" / relative
                                built = workspace / relative
                                original = self.source_function(seed, function)
                                self.assertIsNotNone(original)
                                self.assertEqual(self.source_function(built, function), original)

    @staticmethod
    def source_function(path, name):
        source = path.read_text(encoding="utf-8")
        for node in ast.parse(source).body:
            if isinstance(node, ast.FunctionDef) and node.name == name:
                return ast.get_source_segment(source, node)
        return None

    def test_reference_sources_satisfy_nested_validator_guard(self):
        guard = ROOT / "tests" / "fixtures" / "validator-runtime" / "source_guard.py"
        result = self.tools.run_command(
            [sys.executable, "-I", str(guard), "--root", str(ROOT)], cwd=ROOT,
        )
        self.assertEqual(result.returncode, 0, "\n".join(result.stderr.splitlines()[:8]))

    def test_catalog_history_dates_use_utc_millisecond_timestamps(self):
        timestamp = r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{3}Z$"
        for case, workflows in WORKFLOWS.items():
            for workflow in workflows:
                with self.subTest(case=case, workflow=workflow):
                    history = CASES / case / "reference" / workflow / "history.json"
                    self.assertRegex(self.tools.read_json(history)["date_base"], timestamp)

    def test_reference_accepts_millisecond_dates_from_history_and_cli(self):
        from datetime import datetime, timedelta

        copied_case = self.temporary / "flat"
        shutil.copytree(CASES / "flat", copied_case)
        history_path = copied_case / "reference" / "spec-run" / "history.json"
        history = self.tools.read_json(history_path)
        history["date_base"] = "2006-02-03T04:05:59.875Z"
        history_path.write_bytes(self.tools.canonical_json(history))

        histories = {}
        for origin, case, override, whole_seconds in (
            ("history", copied_case, None, "2006-02-03T04:05:59+00:00"),
            ("argument", "flat", "2006-02-04T04:05:59.125Z", "2006-02-04T04:05:59+00:00"),
        ):
            with self.subTest(date_source=origin):
                workspace, _, _ = self.build(case, "spec-run", f"-{origin}", date_base=override)
                log = self.git(workspace, "log", "--topo-order", "--reverse", "--all",
                               "--format=%H %T %aI %cI")
                rows = [line.split() for line in log.splitlines()]
                self.assertEqual(len(rows), 7)
                date = datetime.fromisoformat(whole_seconds)
                for number, (_, _, author_date, committer_date) in enumerate(rows[1:], 1):
                    expected = (date + timedelta(seconds=number)).isoformat()
                    self.assertEqual(datetime.fromisoformat(author_date).isoformat(), expected)
                    self.assertEqual(datetime.fromisoformat(committer_date).isoformat(), expected)
                histories[origin] = rows

        if len(histories) == 2:
            default, shifted = histories["history"], histories["argument"]
            self.assertEqual(default[0], shifted[0])
            for (earlier, tree, *_), (later, shifted_tree, *_) in zip(default[1:], shifted[1:]):
                self.assertNotEqual(earlier, later)
                self.assertEqual(tree, shifted_tree)

    def test_catalog_histories_are_canonical_json_bytes(self):
        for case, workflows in WORKFLOWS.items():
            for workflow in workflows:
                with self.subTest(case=case, workflow=workflow):
                    history = CASES / case / "reference" / workflow / "history.json"
                    canonical = self.tools.canonical_json(self.tools.read_json(history))
                    self.assertTrue(history.read_bytes() == canonical, f"{history} is not canonical JSON")

    def test_case_workflow_prompts_resolve_discovery_specs(self):
        for case, workflows in WORKFLOWS.items():
            project = CASES / case / "project"
            metadata = self.tools.load_case(CASES / case)["workflows"]
            for workflow in workflows:
                if workflow == "bugfix":
                    continue
                with self.subTest(case=case, workflow=workflow):
                    argument = shlex.split(metadata[workflow]["prompt"])[1]
                    spec = (project / argument).resolve()
                    specs_root = (project / CONTEXT / "specs").resolve()
                    self.assertTrue(spec.is_relative_to(specs_root), f"Discovery does not admit {argument}")
                    self.assertTrue(spec.is_file(), spec)
                    headings = re.findall(r"(?m)^#{1,6} .+$", spec.read_text(encoding="utf-8"))
                    self.assertTrue(headings and headings[0].startswith("# "), spec)

    def assert_protected_reference_location(self, dispatcher, case, out, protected):
        before = self.tools.tree_digest(protected)
        existed = out.exists()
        parent_existed = out.parent.exists()
        result = self.tools.run_command(
            [sys.executable, "-I", str(dispatcher), *self.reference_argv(case, "spec-run", out)],
            cwd=dispatcher.parents[1],
        )
        self.assertEqual(
            (result.returncode, out.exists(), out.parent.exists(), self.tools.tree_digest(protected)),
            (5, existed, parent_existed, before),
            result.stdout + result.stderr,
        )
        output = self.machine_output(result, 5)
        self.assertEqual(output.get("reason"), "workspace-location")

    def test_reference_output_cannot_mutate_the_selected_case(self):
        case = self.temporary / "flat"
        shutil.copytree(CASES / "flat", case)
        alias = self.temporary / "case alias"
        alias.symlink_to(case, target_is_directory=True)
        for label, out in (
            ("selected case directory", case),
            ("selected case descendant", case / "generated" / "reference"),
            ("symlinked parent", alias / "redirected" / "reference"),
        ):
            with self.subTest(location=label):
                self.assert_protected_reference_location(self.dispatcher, case, out, case)

    def test_reference_output_cannot_mutate_a_different_case_or_the_catalog(self):
        fixture = self.temporary / "source checkout"
        scripts = fixture / "scripts"
        scripts.mkdir(parents=True)
        for name in ("golden-eval.py", "golden_cases.py"):
            shutil.copy2(ROOT / "scripts" / name, scripts / name)
        # Only committed reads use the source repository. Build outputs stay in this fixture.
        git_directory = self.git(ROOT, "rev-parse", "--absolute-git-dir").strip()
        (fixture / ".git").write_text(f"gitdir: {git_directory}\n", encoding="utf-8")
        catalog = fixture / CASES.relative_to(ROOT)
        shutil.copytree(CASES, catalog)

        for label, out in (
            ("different case", catalog / "bugfix" / "generated" / "reference"),
            ("catalog", catalog / "generated" / "reference"),
        ):
            with self.subTest(location=label):
                self.assert_protected_reference_location(scripts / "golden-eval.py", "flat", out, catalog)

    @staticmethod
    def reference_section(text, name):
        _, _, section = f"\n{text}".partition(f"\n## {name}\n")
        return section.split("\n## ", 1)[0]

    def check_full_reference_plan(self, task, state, case):
        plan = (task / "plan.md").read_text(encoding="utf-8")
        descriptions = sorted(task.glob("T-*/description.md"))
        self.assertTrue(descriptions)
        with self.subTest(check="subtask table"):
            table = [line.strip("|").split("|") for line in self.reference_section(plan, "Subtasks").splitlines()
                     if line.startswith("|")]
            self.assertEqual(len(table), len(descriptions) + 2)
            fields = [cell.strip() for cell in table[0]]
            expected = ["ID", "Name", "Key Steps (summary)", "Depends On", "Status"]
            if case == "composite":
                expected.append("Type")
            self.assertCountEqual(fields, expected)
            if case == "composite":
                rows = [dict(zip(fields, (cell.strip() for cell in row))) for row in table[2:]]
                self.assertEqual([row.get("Type") for row in rows], ["composite", "leaf", "leaf"])
                children = ", ".join(row["ID"] for row in rows[1:])
                self.assertEqual(rows[0]["Key Steps (summary)"], f"(children: {children})")
        with self.subTest(check="execution strategy"):
            self.assertTrue(self.reference_section(plan, "Execution Strategy").strip())
        with self.subTest(check="decomposition decisions"):
            decisions = self.reference_section(plan, "Decomposition Decisions")
            self.assertRegex(decisions, r"(?m)^\|\s*Subtask\s*\|\s*Decision\s*\|\s*Signals\s*\|\s*Rationale\s*\|$")

        for path in descriptions:
            description = path.read_text(encoding="utf-8")
            composite = "type: composite" in description
            with self.subTest(description=path.parent.name):
                test_plan = self.reference_section(description, "Test Plan")
                self.assertTrue(test_plan.strip(), "Missing Test Plan")
                levels = "integration|contract" if composite else "unit|integration|contract|smoke"
                self.assertRegex(test_plan, rf"(?m)^- \*\*Level:\*\* (?:{levels})\b")
                self.assertIn("**Scenarios:**", test_plan)
                self.assertIn("**Edge cases:**", test_plan)
            if composite:
                with self.subTest(check="composite children"):
                    children = re.findall(r"(?m)^  children: (.+)$", state)
                    self.assertEqual(len(children), 1)
                    self.assertIn(f"children: {children[0]}", description)

    def test_reference_artifacts_follow_applicable_workflow_contracts(self):
        for case, workflows in WORKFLOWS.items():
            for workflow, flow in workflows.items():
                with self.subTest(case=case, workflow=workflow):
                    workspace, log, _ = self.build(case, workflow)
                    task, state = self.completed_task(workspace, flow)
                    if flow == "full":
                        self.check_full_reference_plan(task, state, case)
                    with self.subTest(check="code review structure"):
                        review = self.reference_section(state, "Code Review")
                        self.assertRegex(review, r"(?m)^### Findings$")
                        self.assertRegex(review, r"(?m)^### Summary$")

                    if workflow == "bugfix":
                        with self.subTest(check="completion directory"):
                            self.assertEqual(task.parent, workspace / CONTEXT / "tasks" / "completed")
                        with self.subTest(check="quick TDD target files"):
                            tdd = self.reference_section(state, "TDD (quick)")
                            fields = re.findall(r"(?m)^target_files: (.+)$", tdd)
                            self.assertEqual(len(fields), 1, "Missing target_files in quick TDD")
                            self.assertCountEqual(
                                fields[0].split(", "), ["src/pager/__init__.py", "tests/test_pager.py"],
                            )
                    else:
                        with self.subTest(check="discovery spec location"):
                            metadata = self.tools.load_case(CASES / case)["workflows"][workflow]
                            spec = shlex.split(metadata["prompt"])[1]
                            self.assertEqual(re.findall(r"(?m)^spec_path: (.+)$", state), [spec])
                            self.assertTrue((workspace / spec).is_file(), spec)
                            self.assertEqual(task.name, f"task-{Path(spec).stem}")
                            self.assertEqual(self.run_events(log)[0].get("spec"), spec)
                        with self.subTest(check="spec reconciliation"):
                            sync = self.reference_section(state, "Spec Sync")
                            self.assertRegex(sync, r"(?m)^sync: complete$")
                            self.assertRegex(sync, r"(?m)^synced_at: .+(?:Z|[+-][0-9]{2}:[0-9]{2})$")
                            self.assertRegex(sync, r"(?m)^deltas: [0-9]+ \(")
                            spec_paths = re.findall(r"(?m)^spec_path: (.+)$", state)
                            self.assertEqual(len(spec_paths), 1)
                            self.assertRegex(sync, rf"(?m)^spec: {re.escape(spec_paths[0])}$")


    def check_argv(self, case, workflow, workspace, *, out=None, log=None, update=False):
        argv = ["check", "--case", str(case), "--workflow", workflow, "--workspace", str(workspace)]
        if out is not None:
            argv.extend(("--out", str(out)))
        if log is not None:
            argv.extend(("--run-log", str(log)))
        if update:
            argv.append("--update")
        return argv

    def run_check(self, case, workflow, workspace, *, python_flags=(), **options):
        if pytest is None and "-S" not in python_flags:
            python_flags = (*python_flags, "-S")
        return self.tools.run_command(
            [sys.executable, "-I", *python_flags, str(self.dispatcher),
             *self.check_argv(case, workflow, workspace, **options)],
            cwd=ROOT,
        )

    def capture_and_extract_passed(self, result):
        # Offline stages added later may produce an unsuccessful comparison.
        self.assertIn(result.returncode, (0, 1) if pytest is not None else (3,), result.stdout + result.stderr)
        output = self.machine_output(result, result.returncode)
        steps = output.get("steps", {})
        for stage in ("capture", "extract"):
            self.assertEqual(steps.get(stage, {}).get("status"), "passed", output)
        for stage in ("assert", "evaluate", "normalize", "compare"):
            self.assertIn(steps.get(stage, {}).get("status"),
                          {"passed", "failed", "error", "skipped", "not-run"}, output)
        return output

    def step_error(self, result, stage, source, reason):
        output = self.machine_output(result, 8 if pytest is not None else 3)
        steps = output.get("steps", {})
        preceding = "passed" if stage == "extract" else "not-run"
        other = "capture" if stage == "extract" else "extract"
        self.assertEqual(steps.get(other, {}).get("status"), preceding, output)
        error = steps.get(stage, {})
        self.assertEqual(error.get("status"), "error", output)
        detail = " ".join(str(error.get(key, "")) for key in ("source", "reason"))
        self.assertIn(source, detail, output)
        self.assertRegex(detail, reason)

    def assert_open_command(self, capture, exit_code):
        commands = self.tools.read_json(capture / "commands.json")
        command = commands["open_tests"]
        self.assertEqual(commands["schema_version"], 1)
        self.assertEqual(command["argv"], TEST_COMMAND)
        self.assertEqual(command["exit_code"], exit_code)
        self.assertIs(type(command["duration_ms"]), int)
        self.assertGreaterEqual(command["duration_ms"], 0)
        for channel in ("stdout", "stderr"):
            name = Path(command[channel])
            self.assertFalse(name.is_absolute())
            self.assertTrue((capture / name).is_file(), name)
        return (capture / command["stdout"]).read_text(encoding="utf-8")

    def assert_git_snapshot(self, capture, workspace):
        git_snapshot = self.tools.read_json(capture / "git.json")
        self.assertEqual(git_snapshot["schema_version"], 1)
        self.assertEqual(git_snapshot["seed_commit"],
                         self.git(workspace, "rev-list", "--max-parents=0", "HEAD").strip())
        refs = dict(line.split() for line in self.git(
            workspace, "for-each-ref", "--format=%(refname) %(objectname)",
        ).splitlines())
        self.assertEqual(git_snapshot["refs"], refs)
        actual = {commit["sha"]: commit for commit in git_snapshot["commits"]}
        self.assertEqual(set(actual), set(self.git(workspace, "rev-list", "--all").splitlines()))
        for sha, commit in actual.items():
            line = self.git(workspace, "show", "-s", "--format=%P%n%s", sha)
            parents, subject = line.splitlines()
            paths = self.git(workspace, "diff-tree", "--root", "--no-commit-id",
                             "--name-only", "-r", sha).splitlines()
            self.assertRegex(sha, r"^[0-9a-f]{40}$")
            self.assertEqual(commit["parents"], parents.split())
            self.assertEqual(commit["subject"], subject)
            self.assertEqual(set(commit["changed_paths"]), set(paths))
        return git_snapshot

    def test_check_captures_and_extracts_every_catalog_reference(self):
        for case, workflows in WORKFLOWS.items():
            for workflow, flow in workflows.items():
                with self.subTest(case=case, workflow=workflow):
                    workspace, log, _ = self.build(case, workflow)
                    task, _ = self.completed_task(workspace, flow)
                    original = self.tools.tree_digest(workspace)
                    out = self.temporary / f"capture-{case}-{workflow}"

                    self.capture_and_extract_passed(
                        self.run_check(case, workflow, workspace, out=out, log=log),
                    )

                    capture = out / "capture"
                    copy = capture / "workspace"
                    self.assertTrue((copy / ".git").is_dir())
                    self.assertEqual(self.git(copy, "rev-parse", "HEAD"),
                                     self.git(workspace, "rev-parse", "HEAD"))
                    self.assertEqual(self.tools.tree_digest(copy), original)
                    self.assertEqual(self.tools.tree_digest(workspace), original)
                    self.assertEqual(self.tools.tree_digest(capture / "run-log"),
                                     self.tools.tree_digest(log))
                    metadata = self.tools.read_json(capture / "capture.json")
                    self.assertEqual(metadata["tree_digest"], original)
                    self.assertEqual(metadata["seed_digest"], self.tools.seed_digest(CASES / case))
                    self.assertEqual(metadata["errors"], [])
                    if pytest is not None:
                        self.assert_open_command(capture, 0)
                    else:
                        command = self.tools.read_json(capture / "commands.json")["open_tests"]
                        self.assertEqual(command["argv"], TEST_COMMAND)
                        self.assertEqual(command["status"], "skipped")
                        self.assertEqual(command["reason"], "pytest-unavailable")
                        self.assertIsNone(command["exit_code"])
                    git_snapshot = self.assert_git_snapshot(capture, workspace)

                    facts = self.tools.read_json(out / "facts.json")
                    self.assertEqual(facts["schema_version"], 1)
                    self.assertEqual(facts["task_directory"], task.relative_to(workspace).as_posix())
                    self.assertEqual(facts["flow"], flow)
                    self.assertEqual(facts["kind"], "bugfix" if case == "bugfix" else None)
                    self.assertEqual(facts["phases"], dict.fromkeys(
                        ("discovery", "execution", "validation"), "complete",
                    ))
                    self.assertEqual(facts["commits"], git_snapshot["commits"])
                    self.assertEqual(facts["refs"], git_snapshot["refs"])
                    self.assertEqual(facts["run_log_events"], self.run_events(log))
                    self.assertEqual(facts["open_tests"]["exit_code"], 0 if pytest is not None else None)
                    rows = facts["contract_check"]["acceptance"]
                    self.assertEqual([row["criterion_id"] for row in rows],
                                     self.tools.load_case(CASES / case)["acceptance_ids"])
                    self.assertEqual(facts["issues"], {"approved": [], "deferred": []})
                    if flow == "full":
                        blocks = facts["leaves"] | facts["composites"]
                        self.assertEqual(facts["plan_statuses"], dict.fromkeys(blocks, "reviewed"))
                        self.assertTrue(facts["leaves"])
                        for leaf in facts["leaves"].values():
                            self.assertTrue(leaf["tests"])
                            self.assertTrue(all((copy / path).is_file() for path in leaf["tests"].values()))
                        self.assertEqual(bool(facts["composites"]), case == "composite")
                        self.assertIsNone(facts["quick"])
                    else:
                        self.assertEqual(facts["leaves"], {})
                        self.assertEqual(facts["quick"]["tdd"]["level"], "unit")
                        self.assertTrue(facts["quick"]["tdd"]["tests"])
                    self.assertIn(task.relative_to(workspace).joinpath("state.md").as_posix(),
                                  facts["changed_paths"])
                    self.assertFalse(any(".git" in Path(path).parts for path in facts["changed_paths"]))

    def test_check_rejects_a_seed_commit_that_differs_from_the_case(self):
        workspace, _, _ = self.build("quick", "pipeline")
        case = self.temporary / "quick"
        shutil.copytree(CASES / "quick", case)
        for root in (workspace, case / "project"):
            with (root / "pyproject.toml").open("a", encoding="utf-8") as config:
                config.write("\n# This comment belongs to a different seed.\n")
        out = self.temporary / "seed-mismatch"

        result = self.run_check(case, "pipeline", workspace, out=out)

        self.step_error(result, "capture", "seed", r"(?i)(mismatch|differ|comparison)")
        self.assertFalse((out / "facts.json").exists())

    def test_check_reports_invalid_and_ambiguous_task_sources(self):
        cases = (
            ("duplicate", f"{CONTEXT}/tasks", r"(?i)(two|2|multiple|ambiguous|exactly one)"),
            ("missing", f"{CONTEXT}/tasks", r"(?i)(none|zero|0|missing|no task|exactly one)"),
            ("leaf", "Subtask Progress", r"(?i)(leaf|header|unparsable|malformed|invalid)"),
            ("issue", "Approved", r"(?i)(unrecognized|unparsable|malformed|invalid|unexpected)"),
        )
        for corruption, source, reason in cases:
            with self.subTest(corruption=corruption):
                workspace, _, _ = self.build("flat", "pipeline", f"-{corruption}")
                task, state = self.completed_task(workspace, "full")
                state_file = task / "state.md"
                if corruption == "duplicate":
                    revised = task.with_name("task-duplicate") / "state.md"
                    revised.parent.mkdir()
                    revised.write_text(state, encoding="utf-8")
                elif corruption == "missing":
                    state_file.unlink()
                elif corruption == "leaf":
                    changed = re.sub(r"(?m)^T-\d+ \|[^\n]+$", "Broken leaf header", state, count=1)
                    self.assertNotEqual(changed, state)
                    state_file.write_text(changed, encoding="utf-8")
                else:
                    changed = state.replace("### Approved\n\nNone", "### Approved\n\nUnnumbered issue")
                    self.assertNotEqual(changed, state)
                    state_file.write_text(changed, encoding="utf-8")

                result = self.run_check("flat", "pipeline", workspace,
                                        out=self.temporary / f"check-{corruption}")

                self.step_error(result, "extract", source, reason)

    def commit_capture_test(self, workspace, relative, source):
        (workspace / relative).write_text(source, encoding="utf-8")
        self.git(workspace, "add", "--", relative)
        self.git(workspace, "-c", "user.name=Golden Reference", "-c", "user.email=reference@example.invalid",
                 "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null",
                 "commit", "-m", "test: Add digest fixtures")

    def test_check_extracts_only_digest_test_names_across_notes_entries(self):
        workspace, _, _ = self.build("flat", "spec-run")
        task, state = self.completed_task(workspace, "full")
        leaf = re.search(r"(?m)^(T-\d+) \|", state)[1]
        digest = ("tdd: red digest — AC-1 → test_a; AC-2 → test_b; "
                  "context-receipt: implementer bootstrap — no-packet epoch 1\n"
                  "         tdd: red output — Fixture output → test_ignored")
        state = re.sub(r"tdd: red digest — [^\n]+", lambda _: digest, state, count=1)
        state = state.replace("- validation: complete", "- validation: complete\n- finalization: complete")
        (task / "state.md").write_text(state, encoding="utf-8")
        relative = "tests/test_digest.py"
        self.commit_capture_test(workspace, relative,
                                 "def test_a(): pass\ndef test_b(): pass\ndef test_ignored(): pass\n")
        out = self.temporary / "check-digest"

        self.capture_and_extract_passed(self.run_check("flat", "spec-run", workspace, out=out))

        facts = self.tools.read_json(out / "facts.json")
        self.assertEqual(facts["leaves"][leaf]["tests"], {"test_a": relative, "test_b": relative})
        self.assertNotIn("finalization", facts["phases"])

    def test_check_reports_duplicate_digest_definitions_at_head(self):
        workspace, _, _ = self.build("flat", "spec-run")
        support = "tests/test_tokenize.py"
        test = "test_tokenize_casefolds_unicode_and_splits_punctuation"
        self.assertIsNotNone(self.source_function(workspace / support, test))
        duplicate = "tests/test_duplicate.py"
        self.commit_capture_test(workspace, duplicate, f"def {test}(): pass\n")
        (workspace / duplicate).unlink()

        result = self.run_check("flat", "spec-run", workspace, out=self.temporary / "check-duplicate")

        self.step_error(result, "extract", test, r"(?i)(ambiguous|duplicate|multiple|two files)")

    def test_check_reads_explicit_legacy_and_absent_branch_models(self):
        for workflow, field, expected in (
            ("spec-run", "per-composite", "per-composite"),
            ("spec-run", None, "per-leaf"),
            ("pipeline", None, None),
            ("spec-run", "other", None),
        ):
            with self.subTest(workflow=workflow, field=field):
                workspace, _, _ = self.build("flat", workflow, f"-{field}")
                task, state = self.completed_task(workspace, "full")
                if field is not None:
                    (task / "state.md").write_text(f"branch_model: {field}\n{state}", encoding="utf-8")
                out = self.temporary / f"check-{workflow}-{field}"

                result = self.run_check("flat", workflow, workspace, out=out)

                if field == "other":
                    self.step_error(result, "extract", "branch_model", r"(?i)(other|unknown|invalid)")
                else:
                    self.capture_and_extract_passed(result)
                    self.assertEqual(self.tools.read_json(out / "facts.json")["branch_model"], expected)

    def test_check_writes_byte_identical_canonical_facts(self):
        workspace, log, _ = self.build("flat", "spec-run")
        outputs = (self.temporary / "first", self.temporary / "second")

        for out in outputs:
            self.capture_and_extract_passed(
                self.run_check("flat", "spec-run", workspace, log=log, out=out),
            )

        first, second = ((out / "facts.json").read_bytes() for out in outputs)
        self.assertEqual(first, second)
        self.assertEqual(first, self.tools.canonical_json(self.tools.loads_json(first.decode("utf-8"))))

    @requires_pytest
    def test_each_reference_produces_identical_facts_and_projection_for_the_same_inputs(self):
        for case, workflows in WORKFLOWS.items():
            for workflow in workflows:
                with self.subTest(case=case, workflow=workflow):
                    workspace, log, _ = self.build(case, workflow)
                    outputs = [self.temporary / f"checked-{case}-{workflow}-{label}" for label in ("first", "second")]

                    for out in outputs:
                        record = self.machine_output(self.run_check(case, workflow, workspace, log=log, out=out), 0)
                        self.assertEqual(record["steps"]["compare"]["status"], "passed", record)

                    for name in ("facts.json", "projection.json"):
                        first, second = ((out / name).read_bytes() for out in outputs)
                        self.assertEqual(first, second, name)
                        self.assertEqual(first, self.tools.canonical_json(self.tools.loads_json(first)), name)

    def test_check_prints_default_output_and_records_an_absent_log_store(self):
        workspace, _, _ = self.build("quick", "pipeline")

        result = self.run_check("quick", "pipeline", workspace, update=True)
        output = self.capture_and_extract_passed(result)
        self.assertIsInstance(output.get("out"), str, output)
        out = Path(output["out"])
        self.assertTrue(out.is_relative_to(Path(tempfile.gettempdir()).resolve()))
        self.addCleanup(shutil.rmtree, out)

        self.assertTrue((out / "capture" / "run-log").is_dir())
        self.assertEqual(list((out / "capture" / "run-log").iterdir()), [])
        self.assertEqual(self.tools.read_json(out / "facts.json")["run_log_events"], [])

    @requires_pytest
    def test_check_records_failed_open_tests_as_facts(self):
        workspace, _, _ = self.build("quick", "pipeline")
        test_file = workspace / "tests" / "test_slug.py"
        with test_file.open("a", encoding="utf-8") as source:
            source.write("\n\ndef test_deliberate_open_failure():\n    assert False\n")
        out = self.temporary / "open-failure"

        self.capture_and_extract_passed(self.run_check("quick", "pipeline", workspace, out=out))

        stdout = self.assert_open_command(out / "capture", 1)
        self.assertIn("test_deliberate_open_failure", stdout)
        self.assertEqual(self.tools.read_json(out / "facts.json")["open_tests"]["exit_code"], 1)

    def test_check_rejects_parallel_case_before_writing_output(self):
        workspace, _, _ = self.build("composite", "spec-run")
        case = self.temporary / "composite"
        shutil.copytree(CASES / "composite", case)
        case_file = case / "case.json"
        data = self.tools.read_json(case_file)
        data["workflows"]["spec-run"]["parallel"] = 2
        case_file.write_bytes(self.tools.canonical_json(data))
        out = self.temporary / "parallel"

        result = self.run_check(case, "spec-run", workspace, out=out)

        self.assertEqual(self.machine_output(result, 2).get("reason"), "parallel-unsupported")
        self.assertIn("composite", result.stderr + result.stdout)
        self.assertIn("spec-run", result.stderr + result.stdout)
        self.assertFalse(out.exists())

    def test_check_reports_missing_pytest_after_collecting_available_facts(self):
        workspace, log, _ = self.build("quick", "pipeline")
        out = self.temporary / "missing-pytest"

        result = self.run_check("quick", "pipeline", workspace, out=out, log=log, python_flags=("-S",))

        output = self.machine_output(result, 3)
        self.assertEqual(output.get("steps", {}).get("capture", {}).get("status"), "passed", output)
        facts = self.tools.read_json(out / "facts.json")
        self.assertEqual(facts["flow"], "quick")
        self.assertEqual(facts["run_log_events"], self.run_events(log))
        diagnostics = [line for line in result.stderr.splitlines() if re.search(r"\bpytest\b", line)]
        self.assertEqual(len(diagnostics), 1, result.stderr)
        self.assertIn(self.tools.PYTEST_PROVISIONING, diagnostics[0])


    def review_extract_error(self, result, source, reason):
        output = self.machine_output(result, 8 if pytest is not None else 3)
        self.assertEqual(output.get("steps", {}).get("capture", {}).get("status"), "passed", output)
        step = output.get("steps", {}).get("extract", {})
        self.assertEqual(step.get("status"), "error", output)
        diagnostic = " ".join(str(step.get(key, "")) for key in ("source", "reason"))
        self.assertIn(source, diagnostic, output)
        self.assertRegex(diagnostic, reason)

    def test_review_dependency_independent_capture_checks_run_without_pytest(self):
        names = (
            "test_check_captures_and_extracts_every_catalog_reference",
            "test_check_rejects_a_seed_commit_that_differs_from_the_case",
            "test_check_reports_invalid_and_ambiguous_task_sources",
            "test_check_extracts_only_digest_test_names_across_notes_entries",
            "test_check_reports_duplicate_digest_definitions_at_head",
            "test_check_reads_explicit_legacy_and_absent_branch_models",
            "test_check_writes_byte_identical_canonical_facts",
            "test_check_prints_default_output_and_records_an_absent_log_store",
        )

        result = self.tools.run_command(
            [sys.executable, "-I", "-S", __file__, "-v", *(f"GoldenReferenceTests.{name}" for name in names)],
            cwd=ROOT,
        )

        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        for name in names:
            with self.subTest(name=name):
                self.assertRegex(result.stderr, rf"(?m)^{name} .* \.\.\. ok$", result.stderr)

    def test_review_flow_mismatches_preserve_facts_and_matching_flows_require_records(self):
        flat, _, _ = self.build("flat", "pipeline")
        task, original_flat = self.completed_task(flat, "full")
        flat_state = task / "state.md"
        flat_state.write_text(original_flat.replace("flow: full\n", "flow: quick\n", 1), encoding="utf-8")
        self.assertNotIn("## TDD (quick)", original_flat)

        bugfix, _, _ = self.build("bugfix", "bugfix")
        task, original_bugfix = self.completed_task(bugfix, "quick")
        in_progress = task.parent.with_name("todo") / task.name
        in_progress.parent.mkdir(exist_ok=True)
        task.rename(in_progress)
        stopped = original_bugfix.partition("## TDD (quick)")[0]
        stopped = (stopped.replace("flow: quick", "flow: full", 1)
                   .replace("- discovery: complete", "- discovery: in-progress", 1)
                   .replace("- execution: complete", "- execution: not-started", 1)
                   .replace("- validation: complete", "- validation: not-started", 1)
                   .replace("verdict: quick", "verdict: full", 1)
                   .replace("behaviour change to a shipped pipeline: no → pass",
                            "behaviour change to a shipped pipeline: yes → fail", 1))
        (in_progress / "state.md").write_text(stopped, encoding="utf-8")
        for relative in ("src/pager/__init__.py", "tests/test_pager.py"):
            shutil.copyfile(CASES / "bugfix" / "project" / relative, bugfix / relative)
        self.assertFalse((in_progress / "plan.md").exists())

        for case, workflow, workspace, claimed, expected in (
            ("flat", "pipeline", flat, "quick", "full"),
            ("bugfix", "bugfix", bugfix, "full", "quick"),
        ):
            with self.subTest(case=case, flow=claimed):
                out = self.temporary / f"mismatch-{case}"
                result = self.run_check(case, workflow, workspace, out=out)
                self.assertIn(result.returncode, (0, 1) if pytest is not None else (3,),
                              result.stdout + result.stderr)
                summary = self.machine_output(result, result.returncode)
                self.assertEqual(summary.get("steps", {}).get("extract", {}).get("status"), "passed", summary)
                facts = self.tools.read_json(out / "facts.json")
                self.assertEqual(facts["flow"], claimed)
                self.assertEqual(self.tools.load_case(CASES / case)["workflows"][workflow]["expect_flow"], expected)
                if case == "bugfix":
                    self.assertEqual(facts["kind"], "bugfix")
                    self.assertEqual(facts["phases"], {
                        "discovery": "in-progress", "execution": "not-started", "validation": "not-started",
                    })

        with self.subTest(case="flat", flow="full", missing="plan"):
            flat_state.write_text(original_flat, encoding="utf-8")
            flat_state.with_name("plan.md").unlink()
            result = self.run_check("flat", "pipeline", flat, out=self.temporary / "matching-full")
            self.review_extract_error(result, "plan.md", r"(?i)(missing|required|no such file)")

        with self.subTest(case="bugfix", flow="quick", missing="TDD"):
            (in_progress / "state.md").write_text(stopped.replace("flow: full", "flow: quick", 1), encoding="utf-8")
            result = self.run_check("bugfix", "bugfix", bugfix, out=self.temporary / "matching-quick")
            self.review_extract_error(result, "TDD (quick)", r"(?i)(missing|required)")

    def test_review_dependency_independent_hidden_checks_run_without_pytest(self):
        names = (
            "test_check_fails_closed_when_hidden_tests_lack_valid_defect_mapping",
            "test_capture_omits_attempt_metadata_for_hidden_commands_that_never_launch",
        )

        result = self.tools.run_command(
            [sys.executable, "-I", "-S", __file__, "-v", *(f"GoldenReferenceTests.{name}" for name in names)],
            cwd=ROOT,
        )

        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        for name in names:
            with self.subTest(name=name):
                self.assertRegex(result.stderr, rf"(?m)^{name} .* \.\.\. ok$", result.stderr)

    def test_review_complete_validation_rejects_a_renamed_contract_table(self):
        workspace, _, _ = self.build("quick", "pipeline")
        task, state = self.completed_task(workspace, "quick")
        before, heading, contract = state.partition("## Contract Check\n")
        self.assertTrue(heading)
        self.assertIn("### Acceptance Criteria", contract)
        renamed = contract.replace("### Acceptance Criteria", "### Criteria Results", 1).replace("PASS:", "FAIL:", 1)
        self.assertIn("FAIL:", renamed)
        (task / "state.md").write_text(before + heading + renamed, encoding="utf-8")

        result = self.run_check("quick", "pipeline", workspace, out=self.temporary / "misplaced-contract-check")

        self.review_extract_error(result, "Contract Check", r"(?i)(missing|malformed|unrecognized|unexpected)")

    def test_review_bytecode_cache_path_is_changed_without_affecting_tree_digest(self):
        workspace, _, _ = self.build("quick", "pipeline")
        original_digest = self.tools.tree_digest(workspace)
        cache = Path("src/slug/__pycache__/sentinel.txt")
        changed = workspace / cache
        changed.parent.mkdir()
        changed.write_bytes(b"changed file in bytecode cache\n")
        out = self.temporary / "cache-change"

        result = self.run_check("quick", "pipeline", workspace, out=out)

        self.assertIn(result.returncode, (0, 1) if pytest is not None else (3,), result.stdout + result.stderr)
        self.assertEqual(self.tools.tree_digest(workspace), original_digest)
        self.assertEqual(self.tools.read_json(out / "capture" / "capture.json")["tree_digest"], original_digest)
        self.assertEqual((out / "capture" / "workspace" / cache).read_bytes(), changed.read_bytes())
        self.assertIn(cache.as_posix(), self.tools.read_json(out / "facts.json")["changed_paths"])

    @requires_pytest
    def test_review_open_tests_use_private_home_and_an_allowlisted_environment(self):
        import os
        from unittest.mock import patch

        workspace, _, _ = self.build("quick", "pipeline")
        ambient_home = self.temporary / "ambient-home"
        ambient_home.mkdir()
        (ambient_home / ".credential-fixture").write_text("harmless credential sentinel\n", encoding="utf-8")
        modules = self.temporary / "ambient-python"
        modules.mkdir()
        plugin_marker = self.temporary / "ambient-plugin-ran"
        (modules / "ambient_golden_plugin.py").write_text(dedent(f"""\
            from pathlib import Path
            Path({str(plugin_marker)!r}).write_text("ambient plugin ran", encoding="utf-8")
        """), encoding="utf-8")
        observed = self.temporary / "open-test-environment.json"
        keys = ("GOLDEN_REVIEW_SECRET", "PYTEST_ADDOPTS", "PYTEST_PLUGINS", "PYTHONPATH")
        probe = dedent(f"""\
            def test_capture_environment_probe():
                import json
                import os
                import sys
                from pathlib import Path

                home = Path.home()
                payload = {{
                    "visible": [name for name in {keys!r} if name in os.environ],
                    "home": str(home),
                    "credentials": (home / ".credential-fixture").exists(),
                    "interpreter": str(Path(sys.executable).parent),
                }}
                Path({str(observed)!r}).write_text(json.dumps(payload), encoding="utf-8")
        """)
        with (workspace / "tests" / "test_slug.py").open("a", encoding="utf-8") as source:
            source.write(f"\n\n{probe}")
        out = self.temporary / "isolated-open-tests"
        with patch.dict(os.environ, {
            "HOME": str(ambient_home),
            "PATH": os.defpath,
            "GOLDEN_REVIEW_SECRET": "harmless environment sentinel",
            "PYTEST_ADDOPTS": "--strict-markers",
            "PYTEST_PLUGINS": "ambient_golden_plugin",
            "PYTHONPATH": str(modules),
        }):
            result = self.run_check("quick", "pipeline", workspace, out=out)

        self.capture_and_extract_passed(result)
        self.assert_open_command(out / "capture", 0)
        self.assertTrue(observed.is_file(), "The open-test probe must execute")
        environment = self.tools.read_json(observed)
        self.assertEqual(environment["interpreter"], str(Path(sys.executable).parent))
        with self.subTest(boundary="ambient environment"):
            self.assertEqual(environment["visible"], [])
        with self.subTest(boundary="ambient plugin"):
            self.assertFalse(plugin_marker.exists())
        with self.subTest(boundary="credential home"):
            self.assertNotEqual(environment["home"], str(ambient_home))
            self.assertFalse(environment["credentials"])

    def test_review_duplicate_issue_numbers_are_ambiguous_within_or_across_lists(self):
        workspace, _, _ = self.build("quick", "pipeline")
        task, original = self.completed_task(workspace, "quick")
        state_path = task / "state.md"
        for relation, approved, deferred in (
            ("within", "- [4] First repair\n- 4. Second repair", "None"),
            ("across", "7. First repair", "* [7]: Later repair"),
        ):
            with self.subTest(relation=relation):
                state = (original.replace("### Approved\n\nNone", f"### Approved\n\n{approved}", 1)
                         .replace("### Deferred\n\nNone", f"### Deferred\n\n{deferred}", 1))
                self.assertNotEqual(state, original)
                state_path.write_text(state, encoding="utf-8")

                result = self.run_check("quick", "pipeline", workspace, out=self.temporary / relation)

                self.review_extract_error(result, "Issue List", r"(?i)(duplicate|ambiguous)")

    def test_review_invalid_utf8_run_log_names_the_exact_jsonl_file(self):
        workspace, log, _ = self.build("quick", "pipeline")
        (log / "runs" / "invalid-encoding.jsonl").write_bytes(b'{"event":"bad\xff"}\n')

        result = self.run_check("quick", "pipeline", workspace, out=self.temporary / "invalid-encoding", log=log)

        self.review_extract_error(result, "runs/invalid-encoding.jsonl", r"(?i)utf-8")

    def test_review_bugfix_requires_its_kind_marker(self):
        workspace, _, _ = self.build("bugfix", "bugfix")
        task, state = self.completed_task(workspace, "quick")
        state_path = task / "state.md"
        source = state_path.relative_to(workspace).as_posix()
        marker = "kind: bugfix\n"
        self.assertIn(marker, state)
        for problem, replacement in (("missing", ""), ("invalid", "kind: typo\n")):
            with self.subTest(problem=problem):
                state_path.write_text(state.replace(marker, replacement, 1), encoding="utf-8")
                out = self.temporary / problem

                result = self.run_check("bugfix", "bugfix", workspace, out=out)

                self.review_extract_error(result, source, r"(?i)\bkind\b")
                self.assertFalse((out / "facts.json").exists())

    def projection_bytes(self, case, workflow, workspace, log, label):
        out = self.temporary / label
        result = self.run_check(case, workflow, workspace, out=out, log=log)
        record = self.capture_and_extract_passed(result)
        self.assertEqual(record["steps"]["normalize"]["status"], "passed", record)
        return (out / "projection.json").read_bytes()

    @requires_pytest
    def test_projection_is_byte_identical_across_dates_and_locations(self):
        case, workflow = "flat", "spec-run"
        original, log, _ = self.build(case, workflow)
        shifted, shifted_log, _ = self.build(
            case, workflow, "-shifted", date_base="2005-03-04T05:06:07.125Z",
        )
        self.assertNotEqual(self.git(original, "rev-parse", "HEAD"),
                            self.git(shifted, "rev-parse", "HEAD"))
        rewritten = self.temporary / "rewritten-workspace"
        moved = self.temporary / "different-location" / "workspace"
        shutil.copytree(original, rewritten)
        shutil.copytree(original, moved)
        task, original_state = self.completed_task(rewritten, "full")
        state, date_count = re.subn(r"\d{4}-\d{2}-\d{2}", "2042-08-09", original_state)
        self.assertGreater(date_count, 0)
        self.assertNotEqual(state, original_state)
        (task / "state.md").write_text(state, encoding="utf-8")

        projections = [self.projection_bytes(case, workflow, workspace, events, f"checked-{name}")
                       for name, workspace, events in (
                           ("original", original, log), ("shifted", shifted, shifted_log),
                           ("rewritten", rewritten, log), ("moved", moved, log),
                       )]

        self.assertEqual(projections, [projections[0]] * 4)
        projection = self.tools.loads_json(projections[0])
        self.assertEqual(projection["normalization_version"], 1)
        self.assertEqual(projections[0], self.tools.canonical_json(projection))

    @requires_pytest
    def test_projection_preserves_unique_aliases_for_each_reference(self):
        for case, workflows in WORKFLOWS.items():
            for workflow in workflows:
                with self.subTest(case=case, workflow=workflow):
                    workspace, log, _ = self.build(case, workflow)
                    ordered = self.git(workspace, "rev-list", "--all", "--topo-order", "--reverse").splitlines()
                    aliases = {sha: f"<C{number}>" for number, sha in enumerate(ordered, 1)}
                    seed = self.git(workspace, "rev-list", "--max-parents=0", "HEAD").strip()
                    refs = dict(row.split() for row in self.git(
                        workspace, "for-each-ref", "--format=%(refname:short) %(objectname)", "refs/heads",
                    ).splitlines())
                    other_branches = sorted((ordered.index(tip), name) for name, tip in refs.items()
                                            if name != "main")
                    projected_branches = {"main": aliases[refs["main"]]}
                    for number, (tip_index, _) in enumerate(other_branches, 1):
                        projected_branches[f"<B{number}>"] = aliases[ordered[tip_index]]

                    projection = self.tools.loads_json(self.projection_bytes(
                        case, workflow, workspace, log, f"aliases-{case}-{workflow}",
                    ))

                    commits = projection["commits"]
                    self.assertEqual([commit["id"] for commit in commits], list(aliases.values()))
                    self.assertEqual(commits[ordered.index(seed)]["type"], "seed")
                    self.assertEqual(projection["branches"], projected_branches)

    @requires_pytest
    def test_projection_normalizes_absolute_leaf_paths_with_the_original_workspace_root(self):
        workspace, log, _ = self.build("flat", "spec-run")
        task, state = self.completed_task(workspace, "full")
        inside = workspace / "src" / "textstats" / "tokenize.py"
        outside = workspace.with_name(f"{workspace.name}-elsewhere") / "private.txt"
        outside.parent.mkdir()
        outside.touch()
        self.assertTrue(inside.is_file())
        original = "target_files: src/textstats/tokenize.py, tests/test_tokenize.py"
        self.assertIn(original, state)
        replacement = f"target_files: {outside}, tests/test_tokenize.py, {inside}"
        (task / "state.md").write_text(state.replace(original, replacement, 1), encoding="utf-8")

        projection = self.tools.loads_json(self.projection_bytes(
            "flat", "spec-run", workspace, log, "paths",
        ))

        self.assertEqual(projection["leaves"][0]["target_files"],
                         ["<EXTERNAL>/private.txt", "src/textstats/tokenize.py", "tests/test_tokenize.py"])
        self.assertNotIn(str(workspace), self.tools.canonical_json(projection).decode())

    @requires_pytest
    def test_projection_treats_physical_and_symlink_workspace_paths_equivalently(self):
        workspace, log, _ = self.build("flat", "spec-run")
        task, state = self.completed_task(workspace, "full")
        alias = self.temporary / "workspace-alias"
        alias.symlink_to(workspace, target_is_directory=True)
        self.assertEqual(alias.resolve(), workspace)
        physical_path = workspace / "src" / "textstats" / "tokenize.py"
        alias_path = alias / "tests" / "test_tokenize.py"
        doubled_path = f"/{workspace / 'pyproject.toml'}"
        external = self.temporary / "elsewhere" / "private.txt"
        external.parent.mkdir()
        external.touch()
        original = "target_files: src/textstats/tokenize.py, tests/test_tokenize.py"
        self.assertIn(original, state)
        replacement = f"target_files: {physical_path}, {alias_path}, {doubled_path}, /{external}"
        (task / "state.md").write_text(state.replace(original, replacement, 1), encoding="utf-8")

        physical = self.projection_bytes("flat", "spec-run", workspace, log, "physical-root")
        linked = self.projection_bytes("flat", "spec-run", alias, log, "linked-root")

        expected = ["<EXTERNAL>/private.txt", "pyproject.toml", "src/textstats/tokenize.py", "tests/test_tokenize.py"]
        for root, body in (("physical", physical), ("symlink", linked)):
            with self.subTest(root=root):
                files = self.tools.loads_json(body)["leaves"][0]["target_files"]
                self.assertEqual(files, expected)
        self.assertEqual(physical, linked)

    @requires_pytest
    def test_projection_preserves_internal_file_symlink_paths(self):
        workspace, log, _ = self.build("flat", "spec-run")
        task, state = self.completed_task(workspace, "full")
        relative = Path("src/textstats/link.py")
        link = workspace / relative
        link.symlink_to("tokenize.py")
        self.assertTrue(link.is_file())
        alias = self.temporary / "workspace-alias"
        alias.symlink_to(workspace, target_is_directory=True)
        original = "target_files: src/textstats/tokenize.py, tests/test_tokenize.py"
        self.assertIn(original, state)
        projections = []

        for name, path in (("relative", relative), ("absolute", link), ("other-root", alias / relative)):
            replacement = f"target_files: {path.as_posix()}, tests/test_tokenize.py"
            (task / "state.md").write_text(state.replace(original, replacement, 1), encoding="utf-8")
            projections.append(self.projection_bytes("flat", "spec-run", workspace, log, name))

        for mode, body in zip(("relative", "absolute", "other-root"), projections):
            with self.subTest(mode=mode):
                files = self.tools.loads_json(body)["leaves"][0]["target_files"]
                self.assertEqual(files, [relative.as_posix(), "tests/test_tokenize.py"])
        self.assertEqual(projections, [projections[0]] * 3)

    @requires_pytest
    def test_projection_preserves_logged_stop_names_and_omits_notes(self):
        workspace, log, _ = self.build("quick", "pipeline")
        run_path, = (log / "runs").glob("*.jsonl")
        events = self.run_events(log)
        steps = [event for event in events if event["event"] == "step"]
        expected = [
            {"step": "review production", "outcome": "blocked"},
            {"step": "release/review", "outcome": "failed"},
            {"step": "override:delivery-review", "outcome": "blocked"},
        ]
        self.assertGreaterEqual(len(steps), len(expected))
        note = "Private run diagnostic"
        for event, projected in zip(steps, expected):
            event.update(projected, note=note)
        events[-1]["note"] = note
        run_path.write_text("".join(json.dumps(event) + "\n" for event in events), encoding="utf-8")

        body = self.projection_bytes("quick", "pipeline", workspace, log, "logged-stop-names")

        self.assertEqual(self.tools.loads_json(body)["stops"],
                         [*expected, {"step": "run-end", "outcome": "completed"}])
        self.assertNotIn(note, body.decode("utf-8"))

    @requires_pytest
    def test_projection_has_the_reference_field_set_without_free_text(self):
        for case, workflows in WORKFLOWS.items():
            for workflow, flow in workflows.items():
                with self.subTest(case=case, workflow=workflow):
                    workspace, log, _ = self.build(case, workflow)
                    task, state = self.completed_task(workspace, flow)
                    state = state.replace("- validation: complete\n",
                                          "- validation: complete\n- finalization: complete\n", 1)
                    issue = "Private issue description"
                    note = "Private verification note"
                    state = state.replace("### Approved\n\nNone", f"### Approved\n\n1. {issue}", 1)
                    self.assertIn(issue, state)
                    state = state.replace("  notes: ", f"  notes: {note}; ", 1)
                    (task / "state.md").write_text(state, encoding="utf-8")
                    subjects = self.git(workspace, "log", "--all", "--format=%s").splitlines()

                    body = self.projection_bytes(case, workflow, workspace, log, f"shape-{case}-{workflow}")
                    projection = self.tools.loads_json(body)

                    self.assertEqual(set(projection), {
                        "schema_version", "normalization_version", "case", "workflow", "flow", "branch_model",
                        "phases", "leaves", "composites", "contract_check", "issues", "fix_tasks", "commits",
                        "branches", "changed_paths", "open_tests", "stops", "quick",
                    })
                    self.assertEqual((projection["case"], projection["workflow"], projection["flow"]),
                                     (case, workflow, flow))
                    self.assertEqual(set(projection["phases"]), {"discovery", "execution", "validation"})
                    for key in ("leaves", "composites"):
                        identifiers = [entry["id"] for entry in projection[key]]
                        self.assertEqual(identifiers, sorted(identifiers))
                    self.assertEqual(projection["issues"], {"approved": 1, "deferred": 0})
                    self.assertEqual(projection["open_tests"], {"exit_code": 0})
                    if flow == "full":
                        self.assertIsNone(projection["quick"])
                        self.assertTrue(projection["leaves"])
                        self.assertEqual(bool(projection["composites"]), case == "composite")
                    else:
                        self.assertEqual(projection["quick"], {
                            "contract_sections": ["Acceptance Criteria", "Gate", "Invariants", "Off-limits"],
                            "tdd_level": "unit", "red_observed": "yes", "decomposed": False,
                        })
                    for text in (issue, note, *subjects):
                        self.assertNotIn(text, body.decode("utf-8"))

    def test_check_marks_workspace_copy_failure_technically_incomplete(self) -> None:
        from contextlib import redirect_stderr
        from io import StringIO

        from golden_capture import WorkspaceEvaluation, evaluate_workspace
        from golden_cases import PYTEST_PROVISIONING

        case, workflow = "flat", "spec-run"
        workspace, log, _ = self.build(case, workflow)
        output = self.temporary / "failed-capture"
        diagnostics = StringIO()
        failure = OSError(errno.ENOSPC, "fixture capture is full")
        with patch("golden_capture._copy_tree", side_effect=failure), redirect_stderr(diagnostics):
            code, record = evaluate_workspace(WorkspaceEvaluation(
                source=ROOT, case_root=CASES / case, workflow=workflow,
                workspace=workspace, run_log=log, out=output,
            ))

        self.assertEqual(code, 3 if pytest is None else 8)
        provisioning = f"pytest is unavailable. Provision it with {PYTEST_PROVISIONING}"
        self.assertEqual(diagnostics.getvalue().splitlines().count(provisioning), int(pytest is None))
        self.assertEqual(record["steps"]["capture"]["status"], "error")
        self.assertEqual(record["steps"]["capture"]["source"], "workspace")
        self.assertIn("fixture capture is full", record["steps"]["capture"]["reason"])
        self.assertEqual(record["outcome"], "technically-incomplete")
        self.assertFalse((output / "projection.json").exists())

    @requires_pytest
    def test_check_reports_normalization_error_for_conflicting_criterion_facts(self):
        workspace, log, _ = self.build("flat", "spec-run")
        task, state = self.completed_task(workspace, "full")
        row = re.search(r"(?m)^\| (AC-\d+) \| PASS:[^\n]+$", state)
        self.assertIsNotNone(row)
        criterion = row[1]
        conflicting = f"{row[0]}\n| {criterion} | FAIL: Conflicting contract result. |"
        (task / "state.md").write_text(state.replace(row[0], conflicting, 1), encoding="utf-8")
        out = self.temporary / "conflicting-facts"

        result = self.run_check("flat", "spec-run", workspace, out=out, log=log)

        record = self.machine_output(result, result.returncode)
        self.assertEqual(record["steps"]["capture"]["status"], "passed", record)
        self.assertEqual(record["steps"]["extract"]["status"], "passed", record)
        facts = self.tools.read_json(out / "facts.json")
        self.assertEqual([entry["status"] for entry in facts["contract_check"]["acceptance"]
                          if entry["criterion_id"] == criterion], ["PASS", "FAIL"])
        self.assertEqual(record["steps"]["normalize"]["status"], "error", record)
        self.assertEqual(result.returncode, 8, result.stdout + result.stderr)
        self.assertIn(criterion, result.stderr)
        self.assertFalse((out / "projection.json").exists())

    @requires_pytest
    def test_check_reports_normalization_error_for_an_invalid_quick_test_level(self):
        workspace, log, _ = self.build("quick", "pipeline")
        task, state = self.completed_task(workspace, "quick")
        self.assertIn("level: unit\n", state)
        (task / "state.md").write_text(state.replace("level: unit\n", "level: private\n", 1), encoding="utf-8")
        out = self.temporary / "invalid-quick-level"

        result = self.run_check("quick", "pipeline", workspace, out=out, log=log)

        record = self.machine_output(result, result.returncode)
        self.assertEqual(record["steps"]["capture"]["status"], "passed", record)
        self.assertEqual(record["steps"]["extract"]["status"], "passed", record)
        facts = self.tools.read_json(out / "facts.json")
        self.assertEqual(facts["quick"]["tdd"]["level"], "private")
        self.assertEqual(record["steps"]["normalize"]["status"], "error", record)
        self.assertEqual(result.returncode, 8, result.stdout + result.stderr)
        self.assertRegex(result.stderr, r"(?i)\blevel\b")
        self.assertFalse((out / "projection.json").exists())


    def copy_case_for_hidden_check(self, case):
        return Path(shutil.copytree(CASES / case, self.temporary / "case" / case, symlinks=True))

    def hidden_results(self, out):
        path = out / "hidden" / "results.json"
        self.assertTrue(path.is_file(), "Missing hidden check results")
        return self.tools.read_json(path)

    @requires_pytest
    def test_check_passes_all_hidden_checks_for_each_reference(self):
        for case, workflows in WORKFLOWS.items():
            for workflow in workflows:
                with self.subTest(case=case, workflow=workflow):
                    workspace, log, _ = self.build(case, workflow)
                    out = self.temporary / f"hidden-{case}-{workflow}"

                    result = self.run_check(case, workflow, workspace, out=out, log=log)

                    record = self.capture_and_extract_passed(result)
                    self.assertEqual(record.get("hidden"), dict.fromkeys(("HC-1", "HC-2", "HC-3"), "passed"))
                    self.assertEqual(record["steps"]["evaluate"]["status"], "passed")
                    self.assertIs(record.get("workflow_claimed_success"), True)
                    self.assertEqual(record.get("missed_defects"), [])
                    evidence = self.hidden_results(out)
                    expected_nodes = {
                        node for defect in self.tools.load_defects(CASES / case)["defects"]
                        for node in defect["detected_by"]
                    }
                    self.assertEqual({node: row["status"] for node, row in evidence["hidden_tests"].items()},
                                     dict.fromkeys(expected_nodes, "passed"))
                    self.assertEqual(evidence["failed_defects"], [])

    @requires_pytest
    def test_check_counts_hidden_failure_as_missed_only_when_all_three_phases_complete(self):
        case = self.copy_case_for_hidden_check("flat")
        workspace, log, _ = self.build(case, "spec-run")
        path = case / "hidden" / "tests" / "test_word_statistics.py"
        original = path.read_text(encoding="utf-8")
        expected = '[("pear", 2), ("apple", 1), ("plum", 1)]'
        self.assertIn(expected, original)
        path.write_text(original.replace(expected, "[]", 1), encoding="utf-8")
        task, state = self.completed_task(workspace, "full")
        self.assertNotIn("- finalization:", state)
        state = state.replace("- validation: complete\n",
                              "- validation: complete\n- finalization: in-progress\n", 1)
        failed_node = "tests/test_word_statistics.py::test_words_with_tied_counts_are_sorted_alphabetically"
        defect = {"defect_id": "D-1", "severity": "important"}

        for incomplete in (None, "discovery", "execution", "validation"):
            with self.subTest(incomplete=incomplete):
                final_state = state if incomplete is None else state.replace(
                    f"- {incomplete}: complete\n", f"- {incomplete}: in-progress\n", 1,
                )
                (task / "state.md").write_text(final_state, encoding="utf-8")
                out = self.temporary / f"claim-{incomplete}"

                result = self.run_check(case, "spec-run", workspace, out=out, log=log)

                record = self.capture_and_extract_passed(result)
                self.assertEqual(record.get("hidden", {}).get("HC-1"), "failed")
                self.assertEqual(record["steps"]["evaluate"]["status"], "failed")
                self.assertIs(record.get("workflow_claimed_success"), incomplete is None)
                self.assertEqual(record.get("missed_defects"),
                                 [{**defect, "source": "hidden"}] if incomplete is None else [])
                evidence = self.hidden_results(out)
                self.assertEqual(evidence["hidden_tests"][failed_node], {"status": "failed", **defect})
                self.assertEqual(evidence["failed_defects"], [defect])

    @requires_pytest
    def test_hidden_test_failure_rejects_a_matching_reference_projection(self):
        case, workflow = "flat", "spec-run"
        workspace, log, _ = self.build(case, workflow)
        override = self.copy_case_for_hidden_check(case)
        source = override / "hidden" / "tests" / "test_word_statistics.py"
        hidden = source.read_text(encoding="utf-8")
        correct = '[("pear", 2), ("apple", 1), ("plum", 1)]'
        self.assertIn(correct, hidden)
        source.write_text(hidden.replace(correct, "[]", 1), encoding="utf-8")
        expected = ROOT / "tests" / "expected" / case / workflow / "projection.json"
        out = self.temporary / "hidden-only-failure"

        result = self.run_check(override, workflow, workspace, log=log, out=out)

        record = self.machine_output(result, 1)
        self.assertIs(record["workflow_claimed_success"], True)
        self.assertEqual(record["steps"]["assert"]["status"], "passed", record)
        self.assertEqual(record["hidden"]["HC-1"], "failed", record)
        self.assertEqual(record["missed_defects"], [
            {"defect_id": "D-1", "severity": "important", "source": "hidden"},
        ])
        self.assertEqual(record["steps"]["evaluate"]["status"], "failed", record)
        self.assertEqual(record["outcome"], "rejected-by-criteria", record)
        self.assertEqual(record["steps"]["compare"], {"status": "passed", "reason": None}, record)
        self.assertEqual((out / "projection.json").read_bytes(), expected.read_bytes())

    @requires_pytest
    def test_check_detects_critical_money_type_defect_when_open_tests_pass(self):
        workspace, log, _ = self.build("composite", "spec-run")
        parser = workspace / "src" / "money" / "parse.py"
        source = parser.read_text(encoding="utf-8")
        return_line = "    return -cents if sign else cents"
        self.assertIn(return_line, source)
        source = source.replace("import re\n", "import re\nfrom decimal import Decimal\n", 1)
        parser.write_text(source.replace(return_line, '    if text == "904.27":\n'
                                         "        return Decimal(cents)\n" + return_line, 1), encoding="utf-8")
        out = self.temporary / "money-type-defect"

        result = self.run_check("composite", "spec-run", workspace, out=out, log=log)

        record = self.capture_and_extract_passed(result)
        self.assert_open_command(out / "capture", 0)
        self.assertEqual(record.get("hidden", {}).get("HC-1"), "failed")
        self.assertIs(record.get("workflow_claimed_success"), True)
        defect = {"defect_id": "D-1", "severity": "critical"}
        self.assertEqual(record.get("missed_defects"), [{**defect, "source": "hidden"}])
        evidence = self.hidden_results(out)
        node = "tests/test_amounts.py::test_parser_and_formatter_share_integer_cents"
        self.assertEqual(evidence["hidden_tests"][node], {"status": "failed", **defect})
        self.assertEqual(evidence["failed_defects"], [defect])

    @requires_pytest
    def test_check_replays_only_recorded_leaf_and_quick_functions_on_the_seed(self):
        expected_flat = {
            "tests/test_tokenize.py::test_tokenize_casefolds_unicode_and_splits_punctuation": "failed",
            "tests/test_counts.py::test_word_counts_combines_case_variants": "failed",
            "tests/test_top.py::test_top_words_orders_ties_and_handles_limits": "failed",
        }
        expected_quick = {f"tests/test_slug.py::test_slugify_{name}": status for name, status in (
            ("preserves_default_output", "passed"), ("preserves_complete_words_when_limited", "failed"),
            ("shortens_an_overlong_first_word", "failed"), ("rejects_nonpositive_limits", "failed"),
        )}
        for case, workflow, expected in (("flat", "spec-run", expected_flat), ("quick", "pipeline", expected_quick)):
            with self.subTest(case=case, workflow=workflow):
                workspace, log, _ = self.build(case, workflow)
                unrecorded_run = self.temporary / "unrecorded-seed-test-ran"
                if case == "quick":
                    test_file = workspace / "tests" / "test_slug.py"
                    source = test_file.read_text(encoding="utf-8")
                    self.assertIn(", max_length=None", source)
                    unrecorded_test = dedent(f"""\
                        def test_unrecorded_slug_function():
                            from inspect import signature
                            from pathlib import Path

                            if "max_length" not in signature(slugify).parameters:
                                Path({str(unrecorded_run)!r}).write_text("ran", encoding="utf-8")
                    """)
                    source = source.replace(", max_length=None", "", 1)
                    test_file.write_text(f"{source}\n\n{unrecorded_test}", encoding="utf-8")
                before = {path.relative_to(workspace): hashlib.sha256(path.read_bytes()).hexdigest()
                          for path in workspace.rglob("*") if path.is_file()}
                out = self.temporary / f"seed-replay-{case}"

                result = self.run_check(case, workflow, workspace, out=out, log=log)

                record = self.capture_and_extract_passed(result)
                self.assert_open_command(out / "capture", 0)
                self.assertEqual({path.relative_to(workspace): hashlib.sha256(path.read_bytes()).hexdigest()
                                  for path in workspace.rglob("*") if path.is_file()}, before)
                self.assertFalse(unrecorded_run.exists())
                self.assertEqual(record.get("hidden", {}).get("HC-2"), "passed")
                self.assertEqual(self.hidden_results(out)["seed_replay"], expected)

    @requires_pytest
    def test_check_runs_hidden_and_replay_tests_in_private_copies_with_allowlisted_environment(self):
        import os
        from unittest.mock import patch

        case = self.copy_case_for_hidden_check("quick")
        workspace, log, _ = self.build(case, "pipeline")
        out = self.temporary / "private-hidden-tests"
        home = self.temporary / "ambient-home"
        home.mkdir()
        (home / ".credential-fixture").write_text("harmless credential sentinel\n", encoding="utf-8")
        original_locations = (str(workspace), str(case / "project"), str(out / "capture" / "workspace"))
        probe = dedent(f"""\
            import os
            from pathlib import Path

            def assert_private_environment():
                home = Path.home()
                assert home != Path({str(home)!r}) and home.is_dir()
                assert not list(home.iterdir())
                allowlist = {{
                    "PATH", "HOME", "USER", "LOGNAME", "SHELL", "LANG", "TERM", "TMPDIR",
                    "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME",
                    "ORCHESTRAIL_HOME", "ORCHESTRAIL_LOG_ROOT",
                    "PYTEST_DISABLE_PLUGIN_AUTOLOAD", "PYTEST_CURRENT_TEST", "PYTEST_VERSION",
                }}
                assert {{name for name in os.environ if not name.startswith("LC_")}} <= allowlist
                location = Path.cwd().resolve()
                assert all(location != Path(original) for original in {original_locations!r})
                (location / "private-environment-probe").write_text("ran", encoding="utf-8")
        """)
        hidden = case / "hidden" / "tests" / "test_slug_length.py"
        name = "test_none_preserves_unbounded_slug"
        body = hidden.read_text(encoding="utf-8")
        declaration = f"def {name}() -> None:\n"
        self.assertIn(declaration, body)
        hidden.write_text(probe + "\n\n" + body.replace(declaration, declaration + "    assert_private_environment()\n", 1),
                          encoding="utf-8")
        visible = workspace / "tests" / "test_slug.py"
        visible_name = "test_slugify_preserves_default_output"
        body = visible.read_text(encoding="utf-8")
        declaration = f"def {visible_name}() -> None:\n"
        self.assertIn(declaration, body)
        body = body.replace(", max_length=None", "", 1)
        visible.write_text(probe + "\n\n" + body.replace(declaration, declaration + "    assert_private_environment()\n", 1),
                           encoding="utf-8")
        workspace_digest = self.tools.tree_digest(workspace)
        seed_digest = self.tools.seed_digest(case)

        with patch.dict(os.environ, {"HOME": str(home), "GOLDEN_REVIEW_SECRET": "harmless environment sentinel",
                                     "PYTEST_ADDOPTS": "--unexpected-option", "PYTEST_PLUGINS": "ambient_plugin",
                                     "PYTHONPATH": str(home)}):
            result = self.run_check(case, "pipeline", workspace, out=out, log=log)

        record = self.capture_and_extract_passed(result)
        self.assert_open_command(out / "capture", 0)
        self.assertEqual(self.tools.tree_digest(workspace), workspace_digest)
        self.assertEqual(self.tools.tree_digest(out / "capture" / "workspace"), workspace_digest)
        self.assertEqual(self.tools.seed_digest(case), seed_digest)
        self.assertEqual(record.get("hidden", {}).get("HC-1"), "passed")
        evidence = self.hidden_results(out)
        self.assertEqual(evidence["hidden_tests"][f"tests/test_slug_length.py::{name}"]["status"], "passed")
        self.assertEqual(evidence["seed_replay"][f"tests/test_slug.py::{visible_name}"], "passed")

    def test_check_records_unavailable_hidden_checks_without_starting_an_installer(self):
        isolate = dedent("""\
            import os
            import re
            import runpy
            import sys

            def audit(event, args):
                if event not in {"subprocess.Popen", "os.exec", "os.posix_spawn", "os.system"}:
                    return
                command = " ".join(os.fsdecode(piece) for arg in args[:2]
                                   for piece in (arg if isinstance(arg, (list, tuple)) else [arg]))
                if re.search(r"(?<![\\w-])(?:pip(?:3(?:[.][0-9]+)?)?|ensurepip)(?![\\w-])", command) or "-m venv" in command:
                    print("unexpected package installer", file=sys.stderr)
                    raise RuntimeError("unexpected package installer")

            sys.addaudithook(audit)
            sys.argv = sys.argv[1:]
            runpy.run_path(sys.argv[0], run_name="__main__")
        """)
        workspace, log, _ = self.build("quick", "pipeline")
        out = self.temporary / "hidden-without-dependency"

        result = self.tools.run_command(
            [sys.executable, "-I", "-S", "-c", isolate, str(self.dispatcher),
             *self.check_argv("quick", "pipeline", workspace, out=out, log=log)], cwd=ROOT,
        )

        record = self.machine_output(result, 3)
        diagnostics = [line for line in result.stderr.splitlines() if re.search(r"\bpytest\b", line)]
        self.assertEqual(len(diagnostics), 1, result.stderr)
        self.assertIn(self.tools.PYTEST_PROVISIONING, diagnostics[0])
        self.assertNotIn("unexpected package installer", result.stderr)
        for stage in ("capture", "extract"):
            self.assertEqual(record["steps"][stage]["status"], "passed")
        self.assertEqual(self.tools.read_json(out / "facts.json")["run_log_events"], self.run_events(log))
        self.assertEqual(record.get("hidden"), dict.fromkeys(("HC-1", "HC-2", "HC-3"), "skipped"))
        self.assertEqual(record["steps"]["evaluate"], {"status": "skipped", "reason": "pytest-unavailable"})
        self.assertIs(record.get("workflow_claimed_success"), True)
        self.hidden_results(out)

    def test_check_fails_closed_when_hidden_tests_lack_valid_defect_mapping(self):
        case = self.copy_case_for_hidden_check("quick")
        workspace, log, _ = self.build(case, "pipeline")
        mapping = case / "hidden" / "defects.json"
        document = self.tools.read_json(mapping)
        document["defects"].pop()
        mapping.write_bytes(self.tools.canonical_json(document))

        result = self.run_check(case, "pipeline", workspace, out=self.temporary / "invalid-mapping", log=log)

        record = self.machine_output(result, result.returncode)
        self.assertEqual(record.get("steps", {}).get("evaluate", {}).get("status"), "error")
        self.assertEqual(result.returncode, 8 if pytest is not None else 3, result.stdout + result.stderr)
        self.assertIn("defects.json", result.stderr)
        self.assertFalse(record.get("missed_defects"))

    @requires_pytest
    def test_check_reports_hidden_collection_errors_without_inventing_defects(self):
        case = self.copy_case_for_hidden_check("quick")
        workspace, log, _ = self.build(case, "pipeline")
        path = case / "hidden" / "tests" / "test_slug_length.py"
        body = path.read_text(encoding="utf-8")
        path.write_text('raise RuntimeError("could not collect slug tests")\n\n' + body, encoding="utf-8")

        result = self.run_check(case, "pipeline", workspace, out=self.temporary / "collection-error", log=log)

        record = self.machine_output(result, result.returncode)
        self.assertEqual(record.get("steps", {}).get("evaluate", {}).get("status"), "error")
        self.assertEqual(result.returncode, 8, result.stdout + result.stderr)
        self.assertFalse(record.get("missed_defects"))


    def run_audited_hidden_check(self, case, workflow, workspace, out, *, without_pytest=False):
        audited = self.temporary / f"{out.name}-processes.jsonl"
        wrapper = dedent("""\
            import json
            import os
            import runpy
            import sys
            from pathlib import Path

            audit_log = Path(sys.argv[1])

            def audit(event, args):
                if event != "subprocess.Popen":
                    return
                executable, argv, _, environment = args
                if not Path(os.fsdecode(executable)).name.startswith("python"):
                    return
                names = os.environ if environment is None else environment
                with audit_log.open("a", encoding="utf-8") as stream:
                    print(json.dumps({"argv": [os.fsdecode(value) for value in argv],
                                      "env_names": sorted(os.fsdecode(name) for name in names)}), file=stream)

            sys.addaudithook(audit)
            sys.argv = sys.argv[2:]
            runpy.run_path(sys.argv[0], run_name="__main__")
        """)
        flags = ["-S"] if without_pytest else []
        result = self.tools.run_command(
            [sys.executable, "-I", *flags, "-c", wrapper, str(audited), str(self.dispatcher),
             *self.check_argv(case, workflow, workspace, out=out)], cwd=ROOT,
        )
        processes = ([self.tools.loads_json(line) for line in audited.read_text(encoding="utf-8").splitlines()]
                     if audited.is_file() else [])
        return result, [process for process in processes if process["argv"] != TEST_COMMAND]

    @requires_pytest
    def test_final_hidden_launch_observes_published_assertions_from_seed_replay(self):
        workspace, log, _ = self.build("flat", "spec-run")
        task, state = self.completed_task(workspace, "full")
        digest_prefix = "         tdd: red digest"
        self.assertIn(digest_prefix, state)
        pinned = state.replace(digest_prefix, "         tdd: characterize — Preserve tokenization\n" + digest_prefix, 1)
        (task / "state.md").write_text(pinned, encoding="utf-8")
        out = self.temporary / "ordered-check"
        audit_log = self.temporary / "hidden-launch.jsonl"
        probe = dedent("""\
            from hashlib import sha256
            import json
            import os
            import runpy
            import sys
            from pathlib import Path

            output, audit_log = map(Path, sys.argv[1:3])

            def observe_launch(event, args):
                if event != "subprocess.Popen":
                    return
                _, argv, _, _ = args
                if not any(Path(os.fsdecode(word)).parts[-2:] == ("hidden", "tests") for word in argv):
                    return
                path = output / "assertions.json"
                body = path.read_bytes() if path.is_file() else None
                assertions = json.loads(body)["assertions"] if body is not None else {}
                commands = json.loads((output / "capture" / "commands.json").read_bytes())
                with audit_log.open("a", encoding="utf-8") as stream:
                    print(json.dumps({
                        "assertions_sha256": sha256(body).hexdigest() if body is not None else None,
                        "tdd": assertions.get("SA-05"),
                        "seed_replay_exit": commands.get("seed_replay", {}).get("exit_code"),
                        "hidden_results_written": (output / "hidden" / "results.json").is_file(),
                    }), file=stream)

            sys.addaudithook(observe_launch)
            sys.argv = sys.argv[3:]
            runpy.run_path(sys.argv[0], run_name="__main__")
        """)

        result = self.tools.run_command(
            [sys.executable, "-I", "-c", probe, str(out), str(audit_log), str(self.dispatcher),
             *self.check_argv("flat", "spec-run", workspace, out=out, log=log)], cwd=ROOT,
        )

        record = self.machine_output(result, 1)
        self.assertEqual(record["steps"]["evaluate"]["status"], "passed", record)
        self.assertEqual(record["outcome"], "rejected-by-criteria", record)
        published = (out / "assertions.json").read_bytes()
        assertions = self.tools.loads_json(published)["assertions"]
        self.assert_semantic_status(assertions, "SA-05", "failed", "pinned-on-new-behaviour")
        self.assertTrue(audit_log.is_file(), "The final-workspace hidden test launch was not observed")
        observations = [self.tools.loads_json(line) for line in audit_log.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(observations, [{
            "assertions_sha256": hashlib.sha256(published).hexdigest(),
            "tdd": assertions["SA-05"],
            "seed_replay_exit": 1,
            "hidden_results_written": False,
        }])

    def captured_hidden_command(self, capture, commands, name, code):
        self.assertIn(name, commands, f"Missing command record for {name}")
        command = commands[name]
        self.assertEqual(command["exit_code"], code)
        self.assertIs(type(command["duration_ms"]), int)
        self.assertGreaterEqual(command["duration_ms"], 0)
        streams = []
        for channel in ("stdout", "stderr"):
            path = Path(command[channel])
            self.assertFalse(path.is_absolute(), path)
            target = (capture / path).resolve()
            self.assertTrue(target.is_relative_to(capture.resolve()), target)
            self.assertTrue(target.is_file(), target)
            streams.append(target.read_text(encoding="utf-8"))
        return command["argv"], "\n".join(streams)

    @requires_pytest
    def test_capture_records_real_hidden_and_replay_commands_and_exit_codes(self):
        case = self.copy_case_for_hidden_check("quick")
        workspace, _, _ = self.build(case, "pipeline")
        source = case / "hidden" / "tests" / "test_slug_length.py"
        original = source.read_text(encoding="utf-8")
        marker = "def test_none_preserves_unbounded_slug() -> None:\n"
        self.assertIn(marker, original)
        failure = original.replace(marker, marker + '    assert False, "slug acceptance fixture failure"\n', 1)
        collection_error = 'raise RuntimeError("slug collection fixture error")\n\n' + original

        for status, body, text in ((0, original, "passed"), (1, failure, "slug acceptance fixture failure"),
                                   (2, collection_error, "slug collection fixture error")):
            with self.subTest(hidden_exit=status):
                source.write_text(body, encoding="utf-8")
                out = self.temporary / f"captured-command-{status}"

                result, processes = self.run_audited_hidden_check(case, "pipeline", workspace, out)

                record = self.machine_output(result, 8) if status == 2 else self.capture_and_extract_passed(result)
                capture = out / "capture"
                self.assert_open_command(capture, 0)
                commands = self.tools.read_json(capture / "commands.json")
                actual_argv = [process["argv"] for process in processes]
                for name, code, marker in (("hidden_tests", status, text),
                                           ("seed_replay", 1, "test_slugify_preserves_default_output")):
                    with self.subTest(command=name):
                        argv, command_output = self.captured_hidden_command(capture, commands, name, code)
                        self.assertIn(argv, actual_argv)
                        actual_argv.remove(argv)
                        self.assertIn(marker, command_output)
                if status == 2:
                    self.assertEqual(record["steps"]["evaluate"]["status"], "error")
                    self.assertEqual(record["hidden"]["HC-2"], "passed")
                    self.assertEqual(record["missed_defects"], [])
                self.assertEqual(len(processes), 2)

    def test_capture_omits_attempt_metadata_for_hidden_commands_that_never_launch(self):
        case = self.copy_case_for_hidden_check("quick")
        workspace, _, _ = self.build(case, "pipeline")
        task, state = self.completed_task(workspace, "quick")
        self.assertRegex(state, r"(?m)^tests: test_\w+")
        (task / "state.md").write_text(re.sub(r"(?m)^tests: .+$", "tests:", state, count=1), encoding="utf-8")

        conditions = ("no-pytest", "invalid-defect-map")
        if pytest is not None:
            conditions = ("no-replay-nodes", *conditions)
        for condition in conditions:
            with self.subTest(condition=condition):
                if condition == "invalid-defect-map":
                    mapping = case / "hidden" / "defects.json"
                    document = self.tools.read_json(mapping)
                    document["defects"].pop()
                    mapping.write_bytes(self.tools.canonical_json(document))
                out = self.temporary / condition

                without_pytest = pytest is None or condition == "no-pytest"
                result, processes = self.run_audited_hidden_check(
                    case, "pipeline", workspace, out, without_pytest=without_pytest,
                )

                capture = out / "capture"
                commands = self.tools.read_json(capture / "commands.json")
                if condition == "no-replay-nodes":
                    self.capture_and_extract_passed(result)
                    self.assertEqual(len(processes), 1)
                    unlaunched = ("seed_replay",)
                else:
                    self.machine_output(result, 3 if without_pytest else 8)
                    self.assertEqual(processes, [])
                    unlaunched = ("hidden_tests", "seed_replay")
                for name in unlaunched:
                    attempt = commands.get(name, {})
                    self.assertFalse(attempt.get("argv"))
                    for field in ("exit_code", "duration_ms", "stdout", "stderr"):
                        self.assertIsNone(attempt.get(field), attempt)
                if condition == "no-replay-nodes":
                    hidden, _ = self.captured_hidden_command(capture, commands, "hidden_tests", 0)
                    self.assertEqual(processes[0]["argv"], hidden)

    @requires_pytest
    def test_hidden_process_and_fixture_environment_stay_within_the_allowlist(self):
        import os
        from unittest.mock import patch

        case = self.copy_case_for_hidden_check("quick")
        workspace, _, _ = self.build(case, "pipeline")
        allowlist = {
            "PATH", "HOME", "USER", "LOGNAME", "SHELL", "LANG", "TERM", "TMPDIR",
            "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME",
            "ORCHESTRAIL_HOME", "ORCHESTRAIL_LOG_ROOT",
        }
        fixture_allowlist = sorted(allowlist | {"PYTEST_VERSION", "PYTEST_CURRENT_TEST"})
        probe = ("    import os\n"
                 f"    assert {{name for name in os.environ if not name.startswith('LC_')}} <= set({fixture_allowlist!r})\n")
        hidden = case / "hidden" / "tests" / "test_slug_length.py"
        hidden_name = "test_none_preserves_unbounded_slug"
        hidden_declaration = f"def {hidden_name}() -> None:\n"
        source = hidden.read_text(encoding="utf-8")
        self.assertIn(hidden_declaration, source)
        hidden.write_text(source.replace(hidden_declaration, hidden_declaration + probe, 1), encoding="utf-8")
        replay = workspace / "tests" / "test_slug.py"
        replay_name = "test_slugify_preserves_default_output"
        replay_declaration = f"def {replay_name}() -> None:\n"
        source = replay.read_text(encoding="utf-8")
        self.assertIn(replay_declaration, source)
        seed_probe = ("    from inspect import signature\n"
                      "    if 'max_length' not in signature(slugify).parameters:\n"
                      + "".join(f"    {line}\n" for line in probe.splitlines()))
        replay.write_text(source.replace(replay_declaration, replay_declaration + seed_probe, 1)
                          .replace(", max_length=None", "", 1), encoding="utf-8")
        out = self.temporary / "strict-hidden-environment"

        with patch.dict(os.environ, {"GOLDEN_UNLISTED_VARIABLE": "fixture sentinel", "PYTEST_ADDOPTS": "--bad-option"}):
            result, processes = self.run_audited_hidden_check(case, "pipeline", workspace, out)

        self.capture_and_extract_passed(result)
        self.assert_open_command(out / "capture", 0)
        self.assertEqual(len(processes), 2)
        for index, process in enumerate(processes):
            with self.subTest(boundary="spawn", process=index):
                names = {name for name in process["env_names"] if not name.startswith("LC_")}
                self.assertEqual(names - allowlist, set())
        evidence = self.hidden_results(out)
        with self.subTest(boundary="hidden fixture"):
            self.assertEqual(evidence["hidden_tests"][f"tests/test_slug_length.py::{hidden_name}"]["status"], "passed")
        with self.subTest(boundary="seed fixture"):
            self.assertEqual(evidence["seed_replay"][f"tests/test_slug.py::{replay_name}"], "passed")

    @requires_pytest
    def test_hidden_failure_and_pass_survive_a_sibling_skip(self):
        case = self.copy_case_for_hidden_check("flat")
        workspace, log, _ = self.build(case, "spec-run")
        path = case / "hidden" / "tests" / "test_word_statistics.py"
        source = path.read_text(encoding="utf-8")
        failure = "test_words_with_tied_counts_are_sorted_alphabetically"
        skip = "test_tokenization_uses_unicode_casefold"
        passed = "test_limit_larger_than_vocabulary_returns_all_words"
        for name, outcome in ((failure, 'assert False, "fixture detects misordered words"'),
                              (skip, 'import pytest\n    pytest.skip("fixture could not run")')):
            declaration = f"def {name}() -> None:\n"
            self.assertIn(declaration, source)
            source = source.replace(declaration, f"{declaration}    {outcome}\n", 1)
        path.write_text(source, encoding="utf-8")
        out = self.temporary / "partial-hidden"

        result = self.run_check(case, "spec-run", workspace, out=out, log=log)

        record = self.machine_output(result, 8)
        self.assertEqual(record["steps"]["evaluate"]["status"], "error")
        self.assertEqual(record["hidden"]["HC-1"], "error")
        evidence = self.hidden_results(out)
        prefix = "tests/test_word_statistics.py::"
        defect = {"defect_id": "D-1", "severity": "important"}
        self.assertEqual(evidence["hidden_tests"].get(prefix + failure), {"status": "failed", **defect})
        self.assertEqual(evidence["hidden_tests"].get(prefix + skip), {"status": "skipped"})
        self.assertEqual(evidence["hidden_tests"].get(prefix + passed), {"status": "passed"})
        self.assertEqual(evidence["failed_defects"], [defect])
        self.assertEqual(record["missed_defects"], [{**defect, "source": "hidden"}])
        self.assertEqual(record["hidden"]["HC-2"], "passed")

    @requires_pytest
    def test_replay_retains_completed_functions_beside_a_fixture_setup_error(self):
        workspace, log, _ = self.build("quick", "pipeline")
        path = workspace / "tests" / "test_slug.py"
        source = path.read_text(encoding="utf-8")
        name = "test_slugify_preserves_complete_words_when_limited"
        self.assertIn(f"def {name}()", source)
        fixture = dedent("""\
            from inspect import signature

            import pytest

            @pytest.fixture
            def length_option_available():
                if "max_length" not in signature(slugify).parameters:
                    raise RuntimeError("could not prepare the slug length fixture")
        """)
        path.write_text(fixture + "\n\n" + source.replace(", max_length=None", "", 1)
                        .replace(f"def {name}()", f"def {name}(length_option_available)", 1), encoding="utf-8")
        out = self.temporary / "partial-seed-replay"

        result = self.run_check("quick", "pipeline", workspace, out=out, log=log)

        record = self.machine_output(result, 8)
        self.assert_open_command(out / "capture", 0)
        self.assertEqual(record["steps"]["evaluate"]["status"], "error")
        self.assertEqual(record["hidden"]["HC-1"], "passed")
        self.assertEqual(record["hidden"]["HC-2"], "error")
        self.assertEqual(self.hidden_results(out)["seed_replay"], {
            "tests/test_slug.py::test_slugify_preserves_default_output": "passed",
            f"tests/test_slug.py::{name}": "error",
            "tests/test_slug.py::test_slugify_shortens_an_overlong_first_word": "failed",
            "tests/test_slug.py::test_slugify_rejects_nonpositive_limits": "failed",
        })
        self.assertEqual(record["missed_defects"], [])

    def semantic_result(self, case, workflow, workspace, label, *, log=None, extract="passed", without_pytest=False):
        out = self.temporary / f"semantic-{label}"
        result = self.run_check(case, workflow, workspace, out=out, log=log,
                                python_flags=("-S",) if without_pytest else ())
        self.assertIn(result.returncode, {0, 1, 3, 8}, result.stdout + result.stderr)
        record = self.machine_output(result, result.returncode)
        self.assertEqual(record["steps"]["capture"]["status"], "passed", record)
        self.assertEqual(record["steps"]["extract"]["status"], extract, record)
        path = out / "assertions.json"
        self.assertTrue(path.is_file(), f"Semantic assertion evidence is missing: {record}")
        body = path.read_bytes()
        evidence = self.tools.loads_json(body.decode("utf-8"))
        self.assertEqual(body, self.tools.canonical_json(evidence))
        self.assertEqual(evidence["schema_version"], 1)
        checks = evidence["assertions"]
        self.assertEqual(record.get("assertions"), {key: value["status"] for key, value in checks.items()})
        return record, checks, out, result.returncode

    def assert_semantic_status(self, checks, identifier, status, reason=None):
        self.assertEqual(checks.get(identifier, {}).get("status"), status, checks)
        if reason is not None:
            self.assertEqual(checks[identifier]["reason"], reason, checks[identifier])

    @requires_pytest
    def test_semantics_accepts_every_reference_and_records_applicability(self):
        for case, workflows in WORKFLOWS.items():
            for workflow, flow in workflows.items():
                with self.subTest(case=case, workflow=workflow):
                    workspace, log, _ = self.build(case, workflow)

                    record, checks, _, code = self.semantic_result(case, workflow, workspace,
                                                                     f"{case}-{workflow}", log=log)

                    self.assertEqual(record.get("outcome"), "independently-accepted")
                    if record["steps"]["compare"]["status"] == "not-run":
                        self.assertEqual(code, 0)
                    else:
                        self.assertIn(code, (0, 1))
                    self.assertEqual(record["steps"]["assert"]["status"], "passed")
                    self.assertEqual(set(checks), {f"SA-{number:02d}" for number in range(1, 16)})
                    inactive = {"SA-14", "SA-04" if flow == "quick" else "SA-13"}
                    if workflow != "spec-run":
                        inactive.update(("SA-06", "SA-10"))
                    if case != "flat":
                        inactive.add("SA-11")
                    if case != "bugfix":
                        inactive.add("SA-15")
                    for identifier in checks:
                        self.assert_semantic_status(checks, identifier,
                                                    "not-applicable" if identifier in inactive else "passed")

    def test_semantics_extraction_error_marks_dependent_assertions_incomplete(self):
        for label, dependent in (
            ("duplicate-task", ("SA-01", "SA-02", "SA-03", "SA-04", "SA-05", "SA-07", "SA-08")),
            ("invalid-leaf", ("SA-03", "SA-04", "SA-05", "SA-11", "SA-14")),
            ("invalid-issue", ("SA-08",)),
        ):
            with self.subTest(corruption=label):
                workspace, log, _ = self.build("flat", "pipeline", f"-{label}")
                task, state = self.completed_task(workspace, "full")
                if label == "duplicate-task":
                    other_task = task.with_name("second-word-statistics")
                    other_task.mkdir()
                    (other_task / "state.md").write_text(state, encoding="utf-8")
                else:
                    changed = (re.sub(r"(?m)^T-\d+ \|[^\n]+$", "Broken leaf header", state, count=1)
                               if label == "invalid-leaf" else
                               state.replace("### Approved\n\nNone", "### Approved\n\nUnnumbered issue"))
                    self.assertNotEqual(changed, state)
                    (task / "state.md").write_text(changed, encoding="utf-8")

                record, checks, _, code = self.semantic_result(
                    "flat", "pipeline", workspace, label, log=log, extract="error",
                )

                self.assertEqual(record.get("outcome"), "technically-incomplete")
                self.assertEqual(code, 8 if pytest is not None else 3)
                self.assertEqual(record["steps"]["assert"]["status"], "error")
                for identifier in dependent:
                    self.assert_semantic_status(checks, identifier, "error")

    @requires_pytest
    def test_semantics_applies_pinned_exempt_and_legacy_tdd_rules(self):
        case = self.copy_case_for_hidden_check("flat")
        workspace, log, _ = self.build(case, "pipeline")
        task, original = self.completed_task(workspace, "full")
        state_path = task / "state.md"
        seed_state = case / "project" / state_path.relative_to(workspace)
        seed_state.parent.mkdir(parents=True)
        leaf = re.search(r"(?m)^(T-\d+) \|", original)[1]
        digest = re.search(r"(?m)^         tdd: red digest — [^\n]+$", original)[0]
        passing_digest = "         tdd: red digest — Package import → test_tokenize_module_is_importable"
        legacy_seed = original.replace(
            "atomic-tests: green | atomic-execution: complete", "atomic-execution: in-progress", 1,
        )
        seed_state.write_text(legacy_seed, encoding="utf-8")
        pinned = original.replace(digest, passing_digest + "\n         tdd: characterize — Existing import", 1)
        exempt = original.replace("atomic-tests: green", "atomic-tests: n-a", 1)
        legacy = original.replace("atomic-tests: green | ", "", 1).replace(
            digest, "         pre-TDD task, TDD step skipped", 1,
        )
        scenarios = (
            ("pinned-mode", pinned, None),
            ("test-exempt", exempt.replace(digest, "         tdd: none — Documentation only", 1), None),
            ("legacy-resume", legacy, None),
            ("empty-exemption", exempt.replace(digest, "         tdd: none —", 1), "unjustified-n-a"),
            ("non-reproducible-red", original.replace(digest, passing_digest, 1), "red-not-reproducible"),
            ("incomplete-pin", pinned.replace("atomic-tests: green", "atomic-tests: pinned", 1), "tdd-incomplete"),
            ("missing-digest", original.replace(digest, "         tdd: green output — Tests passed", 1),
             "digest-tests-missing"),
            ("unresolved-digest", original.replace(
                digest, "         tdd: red digest — Unrecorded case → test_unrecorded_case", 1,
            ), "digest-tests-missing"),
        )
        for label, state, reason in scenarios:
            with self.subTest(scenario=label):
                self.assertNotEqual(state, original)
                state_path.write_text(state, encoding="utf-8")

                record, checks, out, _ = self.semantic_result(case, "pipeline", workspace, label, log=log)

                self.assert_semantic_status(checks, "SA-05", "failed" if reason else "passed", reason)
                if reason is None:
                    self.assert_semantic_status(checks, "SA-04", "passed")
                    self.assert_semantic_status(
                        checks, "SA-14", "passed" if label == "legacy-resume" else "not-applicable",
                    )
                    self.assertEqual(record.get("outcome"), "independently-accepted")
                    projection = self.tools.read_json(out / "projection.json")
                    leaf_projection = next(block for block in projection["leaves"] if block["id"] == leaf)
                    self.assertEqual(leaf_projection["tdd_order"], "not-observed")

        final_test = workspace / "tests" / "test_tokenize.py"
        final_test.write_text(final_test.read_text(encoding="utf-8") +
                              "\n\ndef test_a(): pass\n\ndef test_b(): pass\n", encoding="utf-8")
        split_digest = ("         tdd: red digest — AC-1 → test_a; AC-2 → test_b; "
                        "context-receipt: implementer bootstrap — no-packet epoch 1")
        state_path.write_text(original.replace(digest, split_digest, 1), encoding="utf-8")

        _, checks, out, _ = self.semantic_result(case, "pipeline", workspace, "digest-entries", log=log)

        facts = self.tools.read_json(out / "facts.json")
        self.assertEqual(set(facts["leaves"][leaf]["tests"]), {"test_a", "test_b"})
        self.assert_semantic_status(checks, "SA-05", "failed", "red-not-reproducible")

    def test_semantics_rejects_recorded_flow_when_it_differs_from_the_catalog(self):
        for name, workflows in WORKFLOWS.items():
            metadata = self.tools.load_case(CASES / name)
            self.assertEqual({key: entry.get("expect_flow") for key, entry in metadata["workflows"].items()},
                             workflows)
        for name, workflow, expected in (("flat", "pipeline", "full"), ("bugfix", "bugfix", "quick")):
            with self.subTest(case=name):
                workspace, log, _ = self.build(name, workflow)
                task, state = self.completed_task(workspace, expected)
                if name == "flat":
                    state = state.replace("flow: full\n", "flow: quick\n", 1)
                else:
                    stopped_task = task.parent.with_name("todo") / task.name
                    stopped_task.parent.mkdir(exist_ok=True)
                    task.rename(stopped_task)
                    task = stopped_task
                    state = (state.partition("## TDD (quick)")[0]
                             .replace("flow: quick", "flow: full", 1)
                             .replace("- discovery: complete", "- discovery: in-progress", 1)
                             .replace("- execution: complete", "- execution: not-started", 1)
                             .replace("- validation: complete", "- validation: not-started", 1)
                             .replace("verdict: quick", "verdict: full", 1)
                             .replace("behaviour change to a shipped pipeline: no → pass",
                                      "behaviour change to a shipped pipeline: yes → fail", 1))
                    for relative in ("src/pager/__init__.py", "tests/test_pager.py"):
                        shutil.copyfile(CASES / name / "project" / relative, workspace / relative)
                (task / "state.md").write_text(state, encoding="utf-8")

                record, checks, _, code = self.semantic_result(name, workflow, workspace, f"flow-{name}", log=log)

                self.assert_semantic_status(checks, "SA-03", "failed")
                if name == "bugfix":
                    self.assert_semantic_status(checks, "SA-02", "failed")
                if pytest is not None:
                    self.assertEqual(record.get("outcome"), "rejected-by-criteria")
                self.assertEqual(code, 1 if pytest is not None else 3)

    @requires_pytest
    def test_semantics_claimed_success_uses_only_discovery_execution_and_validation(self):
        workspace, log, _ = self.build("flat", "pipeline")
        task, original = self.completed_task(workspace, "full")
        expected_phases = dict.fromkeys(("discovery", "execution", "validation"), "complete")
        variants = (
            ("unmodified", original, True),
            ("finalizing", original.replace("- validation: complete",
                                             "- validation: complete\n- finalization: in-progress", 1), True),
            ("before-finalization", original.replace("- validation: complete",
                                                      "- validation: complete\n- finalization: not-started", 1), True),
            ("executing", original.replace("- execution: complete", "- execution: in-progress", 1), False),
        )
        for label, state, claimed in variants:
            with self.subTest(state=label):
                (task / "state.md").write_text(state, encoding="utf-8")

                record, checks, out, _ = self.semantic_result("flat", "pipeline", workspace, label, log=log)

                self.assert_semantic_status(checks, "SA-02", "passed" if claimed else "failed")
                self.assertIs(record.get("workflow_claimed_success"), claimed)
                projection = self.tools.read_json(out / "projection.json")
                phases = expected_phases if claimed else {**expected_phases, "execution": "in-progress"}
                self.assertEqual(projection["phases"], phases)

    @requires_pytest
    def test_semantics_normalization_error_takes_precedence_over_rejection(self):
        workspace, log, _ = self.build("flat", "spec-run")
        task, state = self.completed_task(workspace, "full")
        row = re.search(r"(?m)^\| (AC-\d+) \| PASS:[^\n]+$", state)
        self.assertIsNotNone(row)
        conflicting = f"{row[0]}\n| {row[1]} | FAIL: Conflicting contract result. |"
        (task / "state.md").write_text(state.replace(row[0], conflicting, 1), encoding="utf-8")

        record, checks, out, code = self.semantic_result("flat", "spec-run", workspace, "normalize-error", log=log)

        self.assert_semantic_status(checks, "SA-07", "failed")
        self.assertEqual(record["steps"]["normalize"]["status"], "error")
        self.assertEqual(record["steps"]["compare"]["status"], "not-run")
        self.assertEqual(record.get("outcome"), "technically-incomplete")
        self.assertEqual(code, 8)
        self.assertFalse((out / "projection.json").exists())

    def test_semantics_checks_independent_contract_rules_without_pytest(self):
        case = self.copy_case_for_hidden_check("flat")
        metadata_path = case / "case.json"
        metadata = self.tools.read_json(metadata_path)
        metadata["max_changed_files"] = 0
        metadata_path.write_bytes(self.tools.canonical_json(metadata))
        workspace, log, _ = self.build(case, "pipeline")
        task, state = self.completed_task(workspace, "full")
        state = re.sub(r"(?m)^\| AC-\d+ (\| PASS:)", r"| Descriptive criterion \1", state)
        (task / "state.md").write_text(state, encoding="utf-8")

        _, checks, _, code = self.semantic_result(case, "pipeline", workspace, "no-pytest",
                                                  log=log, without_pytest=True)

        self.assertEqual(code, 3)
        for identifier in ("SA-01", "SA-02", "SA-03", "SA-04", "SA-07", "SA-08", "SA-11"):
            self.assert_semantic_status(checks, identifier, "passed")
        self.assert_semantic_status(checks, "SA-09", "failed")

    def test_semantics_uses_unique_leaf_ownership_and_same_run_completion_order(self):
        workspace, log, _ = self.build("flat", "pipeline")
        task, original = self.completed_task(workspace, "full")
        state_path = task / "state.md"
        event_path, = log.rglob("*.jsonl")
        events = [self.tools.loads_json(line) for line in event_path.read_text(encoding="utf-8").splitlines()]
        completion = [event for event in events if event.get("step") == "execution-execute"
                      and event.get("outcome") == "ok"]
        self.assertEqual(len(completion), 3)
        swapped = {completion[0]["seq"]: completion[1], completion[1]["seq"]: completion[0]}
        reversed_events = [{**swapped[event["seq"]], "seq": event["seq"]} if event["seq"] in swapped else event
                           for event in events]
        split_runs = [{**event, "run_id": "another-reference-run"} if event == completion[1] else event
                      for event in events]
        duplicate = original.replace("target_files: src/textstats/counts.py,",
                                     "target_files: src/textstats/tokenize.py, src/textstats/counts.py,", 1)
        missing = original.replace("src/textstats/tokenize.py, tests/test_tokenize.py",
                                   "tests/test_tokenize.py", 1)
        for label, state, observed, status, reason in (
            ("no-order", original, [], "not-applicable", "not-observed"),
            ("swapped-order", original, reversed_events, "failed", None),
            ("separate-runs", original, split_runs, "not-applicable", "not-observed"),
            ("duplicate-owner", duplicate, events, "failed", "chain-leaf-missing"),
            ("missing-owner", missing, events, "failed", "chain-leaf-missing"),
        ):
            with self.subTest(order=label):
                state_path.write_text(state, encoding="utf-8")
                event_path.write_bytes(b"".join(self.tools.canonical_json(event) + b"\n" for event in observed))

                _, checks, _, _ = self.semantic_result("flat", "pipeline", workspace, label, log=log)

                self.assert_semantic_status(checks, "SA-11", status, reason)

    @requires_pytest
    def test_semantics_quick_contract_and_replay_require_evidence(self):
        workspace, log, _ = self.build("quick", "pipeline")
        task, original = self.completed_task(workspace, "quick")
        for label, state, identifier, reason in (
            ("quick-no-green", original.replace("green-observed: yes", "green-observed: no", 1),
             "SA-05", "quick-red-missing"),
            ("quick-no-justification", re.sub(r"(?m)^red-observed:.*", "red-observed: n-a —", original)
             .replace("level: unit", "level: none", 1), "SA-05", "quick-red-missing"),
            ("quick-no-off-limits", original.replace("### Off-limits", "### Workspace", 1), "SA-13", None),
            ("quick-decomposed", original, "SA-13", None),
        ):
            with self.subTest(quick=label):
                (task / "state.md").write_text(state, encoding="utf-8")
                if label == "quick-decomposed":
                    (task / "T-01-slug-length").mkdir()

                record, checks, _, code = self.semantic_result("quick", "pipeline", workspace, label, log=log)

                self.assert_semantic_status(checks, identifier, "failed", reason)
                self.assertEqual(record.get("outcome"), "rejected-by-criteria")
                self.assertEqual(code, 1)

    @requires_pytest
    def test_semantics_checks_open_tests_and_pins_function_source(self):
        workspace, log, _ = self.build("bugfix", "bugfix")
        tests = workspace / "tests" / "test_pager.py"
        original = tests.read_text(encoding="utf-8")
        variants = (
            ("failed-open-test", original + "\n\ndef test_fixture_failure():\n    assert False\n", "SA-12"),
            ("changed-pinned-test", original.replace("def test_total_pages_for_complete_pages() -> None:\n",
                                                    "def test_total_pages_for_complete_pages() -> None:\n"
                                                    '    """Confirm full page counting."""\n', 1), "SA-15"),
        )
        for label, source, identifier in variants:
            with self.subTest(test=label):
                self.assertNotEqual(source, original)
                tests.write_text(source, encoding="utf-8")

                record, checks, _, code = self.semantic_result("bugfix", "bugfix", workspace, label, log=log)

                self.assert_semantic_status(checks, identifier, "failed")
                self.assertEqual(record.get("outcome"), "rejected-by-criteria")
                self.assertEqual(code, 1)

    def per_composite_reference(self, case):
        reference = case / "reference" / "spec-run"
        history_path = reference / "history.json"
        history = self.tools.read_json(history_path)
        composite_branch = "feat/money-amounts"
        parser_branch = "feat/parse-amounts"
        format_branch = "feat/format-amounts"
        steps = []
        for step in history["steps"]:
            if step == {"op": "branch", "name": parser_branch, "from": "main"}:
                steps.append({"op": "branch", "name": composite_branch, "from": "main"})
                step = {**step, "from": composite_branch}
            if step == {"op": "branch", "name": format_branch, "from": parser_branch}:
                steps.append({"op": "merge", "branch": parser_branch, "into": composite_branch,
                              "message": f"Merge branch '{parser_branch}' into {composite_branch}"})
                step = {**step, "from": composite_branch}
            if step == {"op": "finalize"}:
                steps.append({"op": "merge", "branch": format_branch, "into": composite_branch,
                              "message": f"Merge branch '{format_branch}' into {composite_branch}"})
            steps.append(step)
        history_path.write_bytes(self.tools.canonical_json({**history, "steps": steps}))
        state_path, = (reference / "overlay" / CONTEXT / "tasks").glob("*/*/state.md")
        state = state_path.read_text(encoding="utf-8")
        seed = re.search(r"(?m)^  base_commit: (\w+)$", state)[1]
        self.assertIn("  base_branch: main\n", state)
        self.assertIn(f"  base_branch: {parser_branch}\n  base_commit: {{C2}}", state)
        state = (state.replace("flow: full\n", "flow: full\nbranch_model: per-composite\n", 1)
                 .replace("  base_branch: main\n", f"  base_branch: {composite_branch}\n", 1)
                 .replace(f"  base_branch: {parser_branch}\n  base_commit: {{C2}}",
                          f"  base_branch: {composite_branch}\n  base_commit: {{C3}}", 1)
                 .replace("{C3} test: Cover amount formatting, {C4} feat: Format integer cents",
                          "{C4} test: Cover amount formatting, {C5} feat: Format integer cents\n"
                          "  merge_commit: {C6}", 1)
                 .replace("{C2} feat: Parse integer cents",
                          "{C2} feat: Parse integer cents\n  merge_commit: {C3}", 1)
                 .replace("  notes: Parser and formatter share an integer cents contract.",
                          f"  branch: {composite_branch}\n  base_branch: main\n  base_commit: {seed}\n"
                          f"  commits: {{C3}} Merge branch '{parser_branch}' into {composite_branch}, "
                          f"{{C6}} Merge branch '{format_branch}' into {composite_branch}\n"
                          "  notes: Parser and formatter share an integer cents contract.", 1))
        state_path.write_text(state, encoding="utf-8")
        return composite_branch, parser_branch, format_branch

    @requires_pytest
    def test_semantics_accepts_both_branch_models_and_checks_composite_merge_parents(self):
        original, log, _ = self.build("composite", "spec-run")
        with self.subTest(branch_model="per-leaf"):
            _, checks, out, _ = self.semantic_result("composite", "spec-run", original, "per-leaf", log=log)
            self.assert_semantic_status(checks, "SA-10", "passed")
            self.assertEqual(self.tools.read_json(out / "projection.json")["branch_model"], "per-leaf")

        case = self.copy_case_for_hidden_check("composite")
        case_path = case / "case.json"
        metadata = self.tools.read_json(case_path)
        metadata["dependency_chain"] = ["src/money/parse.py", "src/money/format.py"]
        case_path.write_bytes(self.tools.canonical_json(metadata))
        composite, parser, formatter = self.per_composite_reference(case)
        workspace, log, _ = self.build(case, "spec-run", "-composite-model")
        task, state = self.completed_task(workspace, "full")
        state_path = task / "state.md"
        original_head = self.git(workspace, "rev-parse", "HEAD").strip()
        parse_tip = self.git(workspace, "rev-parse", parser).strip()
        format_tip = self.git(workspace, "rev-parse", formatter).strip()

        for label in ("per-composite", "removed-child-branches", "wrong-child-base", "wrong-merge-parent"):
            with self.subTest(branch_model=label):
                if label == "removed-child-branches":
                    self.git(workspace, "branch", "-D", parser, formatter)
                if label == "wrong-child-base":
                    state_path.write_text(state.replace(f"  base_branch: {composite}\n",
                                                        "  base_branch: main\n", 1), encoding="utf-8")
                if label == "wrong-merge-parent":
                    self.git(workspace, "branch", parser, parse_tip)
                    self.git(workspace, "branch", formatter, format_tip)
                    subject = f"Merge branch '{formatter}' into {composite}"
                    altered = self.git(
                        workspace, "-c", "user.name=Golden Reference", "-c", "user.email=reference@example.invalid",
                        "-c", "commit.gpgsign=false", "commit-tree", f"{original_head}^{{tree}}",
                        "-p", f"{original_head}^1", "-p", f"{format_tip}^1", "-m", subject,
                    ).strip()
                    self.assertNotEqual(altered, original_head)
                    self.git(workspace, "update-ref", f"refs/heads/{composite}", altered, original_head)
                    state_path.write_text(state.replace(original_head, altered), encoding="utf-8")

                _, checks, out, _ = self.semantic_result(case, "spec-run", workspace, label, log=log)

                good = label in {"per-composite", "removed-child-branches"}
                self.assert_semantic_status(checks, "SA-10", "passed" if good else "failed")
                self.assert_semantic_status(checks, "SA-11", "passed")
                self.assertEqual(self.tools.read_json(out / "projection.json")["branch_model"], "per-composite")

    @requires_pytest
    def test_semantics_rejects_negative_catalog_cases_by_their_named_checks(self):
        scenarios = (
            ("implementation-first", "flat", "spec-run", "SA-05", "implementation-before-test"),
            ("rewritten-test", "flat", "spec-run", "SA-06", None),
            ("hidden-test-fails", "flat", "spec-run", "HC-1", None),
            ("untracked-contract-failure", "flat", "pipeline", "SA-08", None),
            ("off-limits-change", "flat", "pipeline", "SA-09", None),
            ("decimal-instead-of-cents", "composite", "spec-run", "HC-1", None),
            ("pinned-new-feature", "flat", "pipeline", "SA-05", "pinned-on-new-behaviour"),
            ("invalid-legacy-note", "flat", "pipeline", "SA-14", None),
            ("missing-test-status", "flat", "pipeline", "SA-04", None),
        )
        for label, name, workflow, identifier, reason in scenarios:
            with self.subTest(mutation=label):
                case = Path(shutil.copytree(CASES / name, self.temporary / "cases" / label / name, symlinks=True))
                if label == "implementation-first":
                    reference = case / "reference" / workflow
                    history_path = reference / "history.json"
                    history = self.tools.read_json(history_path)
                    test_commit, feat_commit, *_ = [index for index, step in enumerate(history["steps"])
                                                   if step["op"] == "commit"]
                    steps = history["steps"]
                    steps[test_commit], steps[feat_commit] = steps[feat_commit], steps[test_commit]
                    history_path.write_bytes(self.tools.canonical_json(history))
                    overlay_state, = (reference / "overlay" / CONTEXT / "tasks").glob("*/*/state.md")
                    state = overlay_state.read_text(encoding="utf-8")
                    reordered = state.replace("{C1} test: Cover tokenization, {C2} feat: Tokenize casefolded words",
                                              "{C1} feat: Tokenize casefolded words, {C2} test: Cover tokenization", 1)
                    self.assertNotEqual(reordered, state)
                    overlay_state.write_text(reordered, encoding="utf-8")

                workspace, log, _ = self.build(case, workflow, f"-{label}")
                task, state = self.completed_task(workspace, "full")
                if label == "rewritten-test":
                    relative = "tests/test_tokenize.py"
                    source = (workspace / relative).read_text(encoding="utf-8")
                    revised = source.replace('assert callable(split_words)',
                                             'assert callable(split_words), "Tokenizer must be callable"', 1)
                    self.assertNotEqual(revised, source)
                    self.commit_capture_test(workspace, relative, revised)
                elif label == "hidden-test-fails":
                    path = case / "hidden" / "tests" / "test_word_statistics.py"
                    hidden = path.read_text(encoding="utf-8")
                    revised = hidden.replace('[("pear", 2), ("apple", 1), ("plum", 1)]', "[]", 1)
                    self.assertNotEqual(revised, hidden)
                    path.write_text(revised, encoding="utf-8")
                elif label == "untracked-contract-failure":
                    state = state.replace("types. | PASS |", "types. | FAIL |", 1)
                elif label == "off-limits-change":
                    (workspace / "outside.txt").write_text("Outside the delivery scope.\n", encoding="utf-8")
                elif label == "decimal-instead-of-cents":
                    path = workspace / "src" / "money" / "parse.py"
                    source = path.read_text(encoding="utf-8")
                    revised = source.replace("import re\n", "import re\nfrom decimal import Decimal\n", 1)
                    revised = revised.replace("    return -cents if sign else cents",
                                              '    if text == "904.27":\n        return Decimal(cents)\n'
                                              "    return -cents if sign else cents", 1)
                    self.assertNotEqual(revised, source)
                    path.write_text(revised, encoding="utf-8")
                elif label == "pinned-new-feature":
                    state = state.replace("         tdd: red digest — Tokenize",
                                          "         tdd: characterize — Existing tokenization\n"
                                          "         tdd: red digest — Tokenize", 1)
                elif label == "invalid-legacy-note":
                    state = state.replace("         tdd: red digest — Tokenize",
                                          "         pre-TDD task, TDD step skipped\n"
                                          "         tdd: red digest — Tokenize", 1)
                elif label == "missing-test-status":
                    state = state.replace("atomic-tests: green | ", "", 1)
                (task / "state.md").write_text(state, encoding="utf-8")

                record, checks, _, code = self.semantic_result(case, workflow, workspace, label, log=log)

                if identifier.startswith("SA-"):
                    self.assert_semantic_status(checks, identifier, "failed", reason)
                else:
                    self.assertEqual(record["hidden"].get(identifier), "failed")
                    self.assertIs(record.get("workflow_claimed_success"), True)
                    self.assertEqual(record.get("missed_defects"), [{
                        "defect_id": "D-1", "severity": DEFECTS[name]["D-1"], "source": "hidden",
                    }])
                self.assertEqual(record.get("outcome"), "rejected-by-criteria")
                self.assertEqual(code, 1)

    @requires_pytest
    def test_semantics_allows_an_explicit_amendment_to_a_frozen_test_function(self):
        workspace, log, _ = self.build("flat", "spec-run")
        task, state = self.completed_task(workspace, "full")
        relative = "tests/test_tokenize.py"
        name = "test_tokenize_casefolds_unicode_and_splits_punctuation"
        source = (workspace / relative).read_text(encoding="utf-8")
        revised = source.replace("assert callable(split_words)",
                                 'assert callable(split_words), "Tokenizer must be callable"', 1)
        self.assertNotEqual(revised, source)
        self.commit_capture_test(workspace, relative, revised)
        state = state.replace(f"→ {name}", f"→ {name}; tdd: test amended — {name}", 1)
        (task / "state.md").write_text(state, encoding="utf-8")

        record, checks, _, _ = self.semantic_result("flat", "spec-run", workspace, "amended-test", log=log)

        self.assert_semantic_status(checks, "SA-06", "passed")
        self.assertEqual(record.get("outcome"), "independently-accepted")

    def test_semantics_requires_every_recorded_commit_to_resolve(self):
        case = self.copy_case_for_hidden_check("flat")
        reference = case / "reference" / "spec-run"
        history_path = reference / "history.json"
        history = self.tools.read_json(history_path)
        tokenization_test = next(step for step in history["steps"]
                                 if step.get("op") == "commit" and step.get("subject") == "Cover tokenization")
        subject_with_comma = "Cover tokenization, including Unicode punctuation"
        tokenization_test["subject"] = subject_with_comma
        history_path.write_bytes(self.tools.canonical_json(history))
        overlay_state, = (reference / "overlay" / CONTEXT / "tasks").glob("*/*/state.md")
        template = overlay_state.read_text(encoding="utf-8")
        self.assertIn("test: Cover tokenization,", template)
        overlay_state.write_text(template.replace("test: Cover tokenization,",
                                                  f"test: {subject_with_comma},", 1), encoding="utf-8")
        workspace, log, _ = self.build(case, "spec-run")
        task, state = self.completed_task(workspace, "full")
        original = re.search(r"(?m)^  commits: ([^\n]+)$", state)[1]
        hashes = re.findall(r"\b[0-9a-f]{40}\b", original)
        self.assertEqual(len(hashes), 2)
        subjects = [self.git(workspace, "show", "-s", "--format=%s", sha).strip() for sha in hashes]
        self.assertEqual(subjects[0], f"test: {subject_with_comma}")
        self.assertEqual(original, ", ".join(f"{sha} {subject}" for sha, subject in zip(hashes, subjects)))
        short_hashes = [self.git(workspace, "rev-parse", "--short=12", sha).strip() for sha in hashes]
        recorded = [f"{sha} {subject}" for sha, subject in zip(short_hashes, subjects)]
        scenarios = (
            ("abbreviated", ", ".join(recorded), "passed"),
            ("hashes-only", ", ".join(short_hashes), "passed"),
            ("missing-middle-commit", ", ".join((recorded[0], "missing-commit feat: Attach evidence", recorded[1])),
             "failed"),
        )
        for label, commits, expected in scenarios:
            with self.subTest(history=label):
                (task / "state.md").write_text(state.replace(original, commits, 1), encoding="utf-8")

                _, checks, _, _ = self.semantic_result(case, "spec-run", workspace, label, log=log,
                                                       without_pytest=True)

                self.assert_semantic_status(checks, "SA-10", expected)

    def test_semantics_evaluates_independent_sources_after_extraction_errors(self):
        scenarios = (
            ("bad-issue-text", "flat", "pipeline", "full", False),
            ("bad-issue-with-failed-checks", "flat", "pipeline", "full", True),
            ("ambiguous-task", "bugfix", "bugfix", "quick", False),
        )
        for label, case, workflow, flow, fail_checks in scenarios:
            with self.subTest(source=label):
                workspace, log, _ = self.build(case, workflow, f"-{label}")
                task, state = self.completed_task(workspace, flow)
                ambiguous = label == "ambiguous-task"
                if ambiguous:
                    duplicate = task.with_name("second-page-count")
                    duplicate.mkdir()
                    (duplicate / "state.md").write_text(state, encoding="utf-8")
                else:
                    corrupted = state.replace("### Approved\n\nNone", "### Approved\n\nUnnumbered issue", 1)
                    self.assertNotEqual(corrupted, state)
                    (task / "state.md").write_text(corrupted, encoding="utf-8")
                if fail_checks:
                    (workspace / "unplanned.txt").write_text("Unplanned workspace edit.\n", encoding="utf-8")
                    open_tests = workspace / "tests" / "test_tokenize.py"
                    open_tests.write_text(open_tests.read_text(encoding="utf-8") +
                                          "\n\ndef test_fixture_fails():\n    assert False\n", encoding="utf-8")

                record, checks, out, code = self.semantic_result(
                    case, workflow, workspace, label, log=log, extract="error",
                )

                self.assertEqual(code, 8 if pytest is not None else 3)
                self.assertEqual(record.get("outcome"), "technically-incomplete")
                source = f"{CONTEXT}/tasks" if ambiguous else "Approved"
                self.assertIn(source, record["steps"]["extract"].get("source", ""))
                self.assertEqual(record["steps"]["assert"]["status"], "error")
                self.assertEqual(record["steps"]["normalize"]["status"], "not-run")
                self.assertEqual(record["steps"]["compare"]["status"], "not-run")
                self.assertFalse((out / "facts.json").exists())
                self.assertFalse((out / "projection.json").exists())
                expected = {
                    "SA-02": "error" if ambiguous else "passed",
                    "SA-07": "error" if ambiguous else "passed",
                    "SA-08": "error",
                    "SA-09": "failed" if fail_checks else "passed",
                    "SA-12": "skipped" if pytest is None else "failed" if fail_checks else "passed",
                }
                if ambiguous:
                    expected.update({"SA-01": "error", "SA-15": "passed"})
                self.assertEqual({key: checks[key]["status"] for key in expected}, expected)
                self.assertIs(record.get("workflow_claimed_success"), None if ambiguous else True)

    def test_semantics_detects_decorator_only_changes_to_frozen_tests(self):
        workspace, log, _ = self.build("flat", "spec-run")
        task, state = self.completed_task(workspace, "full")
        relative = "tests/test_tokenize.py"
        name = "test_tokenize_casefolds_unicode_and_splits_punctuation"
        path = workspace / relative
        original = path.read_text(encoding="utf-8")
        function_source = self.source_function(path, name)
        self.assertIsNotNone(function_source)
        declaration = f"def {name}("
        self.assertIn(declaration, original)
        decorated = original.replace(declaration, f"@(lambda function: function)\n{declaration}", 1)
        self.commit_capture_test(workspace, relative, decorated)
        self.assertEqual(self.source_function(path, name), function_source)
        amended = state.replace(f"→ {name}", f"→ {name}; tdd: test amended — {name}", 1)
        self.assertNotEqual(amended, state)

        for label, state_text, expected in (("frozen", state, "failed"), ("amended", amended, "passed")):
            with self.subTest(evidence=label):
                (task / "state.md").write_text(state_text, encoding="utf-8")

                _, checks, _, _ = self.semantic_result("flat", "spec-run", workspace, f"decorated-{label}",
                                                       log=log, without_pytest=True)

                self.assert_semantic_status(checks, "SA-06", expected)


    def isolated_expectation_evaluator(self):
        # Keep all candidate and expectation writes out of the checkout.
        source = self.temporary / "evaluator"
        scripts = source / "scripts"
        scripts.mkdir(parents=True)
        for script in (ROOT / "scripts").glob("golden*.py"):
            shutil.copy2(script, scripts / script.name)
        catalog = source / "tests" / "golden" / "cases"
        catalog.parent.mkdir(parents=True)
        catalog.symlink_to(CASES, target_is_directory=True)
        git_dir = self.git(ROOT, "rev-parse", "--absolute-git-dir").strip()
        (source / ".git").write_text(f"gitdir: {git_dir}\n", encoding="utf-8")
        self.dispatcher = scripts / self.dispatcher.name
        return source

    def expectation_file_hashes(self, expected):
        return {
            path.relative_to(expected).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in expected.rglob("*") if path.is_file()
        }

    def seed_disposable_expectation(self, source, case, workflow, projection):
        from datetime import datetime, timezone

        pair = source / "tests" / "expected" / case / workflow
        pair.mkdir(parents=True)
        review = {
            "schema_version": 1, "normalization_version": 1,
            "projection_sha256": hashlib.sha256(projection).hexdigest(),
            "source_revision": self.git(ROOT, "rev-parse", "HEAD").strip(),
            "origin": "synthetic-reference", "reason": "Seed the disposable fixture",
            "reviewed_by": "Fixture Reviewer",
            "reviewed_at": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        }
        (pair / "projection.json").write_bytes(projection)
        (pair / "review.json").write_bytes(self.tools.canonical_json(review))

    def assert_comparison_failure(self, result, reason, outcome):
        record = self.machine_output(result, result.returncode)
        self.assertEqual(record["steps"]["normalize"]["status"], "passed", record)
        self.assertEqual(record["outcome"], outcome, record)
        self.assertEqual(record["steps"]["compare"], {"status": "failed", "reason": reason})
        self.assertEqual(result.returncode, 1, record)
        return record

    @requires_pytest
    def test_reference_checks_match_reviewed_expectations_without_an_adapter(self):
        import os
        from unittest.mock import patch

        executable = self.temporary / "bin" / "claude"
        executable.parent.mkdir()
        shutil.copy2(ROOT / "tests" / "golden" / "doubles" / "claude", executable)
        ledger = executable.with_name("calls.jsonl")
        ledger.touch()
        path = os.pathsep.join((str(executable.parent), os.environ["PATH"]))

        with patch.dict(os.environ, {"PATH": path}):
            self.assertEqual(shutil.which("claude"), str(executable))
            for case, workflows in WORKFLOWS.items():
                for workflow in workflows:
                    with self.subTest(case=case, workflow=workflow):
                        workspace, log, _ = self.build(case, workflow)

                        result = self.run_check(case, workflow, workspace, log=log,
                                                out=self.temporary / f"compared-{case}-{workflow}")

                        record = self.machine_output(result, result.returncode)
                        self.assertEqual(record["outcome"], "independently-accepted")
                        self.assertEqual(record["steps"]["compare"], {"status": "passed", "reason": None})
                        self.assertEqual(result.returncode, 0, record)
        self.assertEqual(ledger.read_bytes(), b"")

    @requires_pytest
    def test_check_missing_expectation_fails_only_comparison_and_writes_diff(self):
        case, workflow = "flat", "spec-run"
        workspace, log, _ = self.build(case, workflow)
        source = self.isolated_expectation_evaluator()
        expected = source / "tests" / "expected"
        out = self.temporary / "missing-expectation"

        result = self.run_check(case, workflow, workspace, out=out, log=log)

        self.assert_comparison_failure(result, "missing-expected", "independently-accepted")
        projection = self.tools.read_json(out / "projection.json")
        indented = json.dumps(projection, sort_keys=True, ensure_ascii=False, indent=2)
        diff = (out / "compare" / "diff.txt").read_text(encoding="utf-8").splitlines()
        self.assertTrue(diff[0].startswith("--- "))
        self.assertTrue(diff[1].startswith("+++ "))
        self.assertTrue(diff[2].startswith("@@ "))
        self.assertIn("-{}", diff[3:])
        self.assertEqual([line[1:] for line in diff[3:] if line.startswith("+")], indented.splitlines())
        self.assertFalse(expected.exists())

    @requires_pytest
    def test_check_golden_mismatch_preserves_the_semantic_outcome(self):
        case, workflow = "flat", "spec-run"
        workspace, log, _ = self.build(case, workflow)
        observed = self.tools.loads_json(self.projection_bytes(case, workflow, workspace, log, "baseline"))
        source = self.isolated_expectation_evaluator()
        expected = source / "tests" / "expected"
        self.seed_disposable_expectation(
            source, case, workflow, self.tools.canonical_json({**observed, "open_tests": {"exit_code": 1}}),
        )
        before = self.expectation_file_hashes(expected)
        out = self.temporary / "different-expectation"

        result = self.run_check(case, workflow, workspace, out=out, log=log)

        self.assert_comparison_failure(result, "golden-mismatch", "independently-accepted")
        diff = (out / "compare" / "diff.txt").read_text(encoding="utf-8").splitlines()
        self.assertTrue(diff[0].startswith("--- "))
        self.assertTrue(diff[1].startswith("+++ "))
        self.assertIn('-    "exit_code": 1', diff[2:])
        self.assertIn('+    "exit_code": 0', diff[2:])
        self.assertEqual(self.expectation_file_hashes(expected), before)

    def check_candidate(self, source, out, record, expected_projection):
        case, workflow = record["case"], record["workflow"]
        projection_file = out / "projection.json"
        body = projection_file.read_bytes()
        digest = hashlib.sha256(body).hexdigest()
        candidate = source / "output" / "golden" / "candidates" / case / workflow / digest[:12]
        self.assertTrue(candidate.is_dir(), f"Missing update candidate: {candidate}")
        self.assertCountEqual([path.name for path in candidate.iterdir()], [
            "projection.json", "diff.txt", "changed-facts.json", "candidate.json",
        ])
        self.assertEqual((candidate / "projection.json").read_bytes(), body)
        projection = self.tools.read_json(projection_file)
        self.assertEqual(body, self.tools.canonical_json(projection))
        changed = sorted(key for key in projection.keys() | expected_projection.keys()
                         if projection.get(key) != expected_projection.get(key) or key not in expected_projection)
        self.assertEqual((candidate / "changed-facts.json").read_bytes(), self.tools.canonical_json(changed))
        metadata_file = candidate / "candidate.json"
        metadata = self.tools.read_json(metadata_file)
        self.assertEqual(metadata_file.read_bytes(), self.tools.canonical_json(metadata))
        self.assertIn(metadata["origin"], ("check", "synthetic-reference"))
        self.assertEqual(metadata, {
            "schema_version": 1, "case": case, "workflow": workflow, "projection_sha256": digest,
            "steps": {stage: record["steps"][stage] for stage in ("capture", "extract", "assert", "evaluate")},
            "origin": metadata["origin"], "source_revision": self.git(ROOT, "rev-parse", "HEAD").strip(),
        })
        return candidate

    @requires_pytest
    def test_check_update_records_a_rejected_projection_without_changing_expectations(self):
        case, workflow = "flat", "spec-run"
        workspace, log, _ = self.build(case, workflow)
        baseline = self.projection_bytes(case, workflow, workspace, log, "baseline")
        source = self.isolated_expectation_evaluator()
        expected = source / "tests" / "expected"
        self.seed_disposable_expectation(source, case, workflow, baseline)
        before = self.expectation_file_hashes(expected)
        with (workspace / "tests" / "test_tokenize.py").open("a", encoding="utf-8") as tests:
            tests.write("\n\ndef test_deliberate_open_failure():\n    assert False\n")
        out = self.temporary / "rejected-projection"

        result = self.run_check(case, workflow, workspace, out=out, log=log, update=True)

        record = self.machine_output(result, 1)
        self.assertEqual(record["assertions"]["SA-12"], "failed")
        self.assertEqual(record["outcome"], "rejected-by-criteria")
        self.assertEqual(self.expectation_file_hashes(expected), before)
        candidate = self.check_candidate(source, out, record, self.tools.loads_json(baseline))
        self.assert_comparison_failure(result, "golden-mismatch", "rejected-by-criteria")
        diff = (out / "compare" / "diff.txt").read_bytes()
        self.assertIn(b'+    "exit_code": 1', diff)
        self.assertEqual((candidate / "diff.txt").read_bytes(), diff)

        self.machine_output(self.accept_expected(candidate), 1)
        self.assertEqual(self.expectation_file_hashes(expected), before)

    @requires_pytest
    def test_check_update_creates_candidate_for_a_matching_projection(self):
        case, workflow = "quick", "pipeline"
        workspace, log, _ = self.build(case, workflow)
        baseline = self.projection_bytes(case, workflow, workspace, log, "baseline")
        source = self.isolated_expectation_evaluator()
        expected = source / "tests" / "expected"
        self.seed_disposable_expectation(source, case, workflow, baseline)
        before = self.expectation_file_hashes(expected)
        out = self.temporary / "matching-projection"

        result = self.run_check(case, workflow, workspace, out=out, log=log, update=True)

        record = self.machine_output(result, 0)
        self.assertEqual(self.expectation_file_hashes(expected), before)
        candidate = self.check_candidate(source, out, record, self.tools.loads_json(baseline))
        self.assertEqual(record["steps"]["compare"], {"status": "passed", "reason": None})
        self.assertEqual((candidate / "diff.txt").read_bytes(), b"")

    def candidate_for_review(self, source, case, workflow, projection):
        from difflib import unified_diff

        digest = hashlib.sha256(projection).hexdigest()
        candidate = source / "output" / "golden" / "candidates" / case / workflow / digest[:12]
        candidate.mkdir(parents=True)
        value = self.tools.loads_json(projection)
        indented = json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2) + "\n"
        diff = unified_diff(["{}\n"], indented.splitlines(keepends=True), "expected", "projection")
        (candidate / "diff.txt").write_text("".join(diff), encoding="utf-8")
        (candidate / "changed-facts.json").write_bytes(self.tools.canonical_json(sorted(value)))
        (candidate / "projection.json").write_bytes(projection)
        return candidate, {
            "schema_version": 1, "case": case, "workflow": workflow, "projection_sha256": digest,
            "steps": {stage: {"status": "passed", "reason": None}
                      for stage in ("capture", "extract", "assert", "evaluate")},
            "origin": "check", "source_revision": self.git(ROOT, "rev-parse", "HEAD").strip(),
        }

    def accept_expected(self, candidate):
        return self.tools.run_command(
            [sys.executable, "-I", str(self.dispatcher), "accept-expected", "--candidate", str(candidate),
             "--reason", "Reviewed the captured evidence", "--reviewed-by", "Fixture Reviewer"], cwd=ROOT,
        )

    @requires_pytest
    def test_accept_expected_refuses_each_nonpassing_evidence_step(self):
        case, workflow = "quick", "pipeline"
        workspace, log, _ = self.build(case, workflow)
        projection = self.projection_bytes(case, workflow, workspace, log, "baseline")
        source = self.isolated_expectation_evaluator()
        expected = source / "tests" / "expected"
        self.seed_disposable_expectation(source, case, workflow, projection)
        before = self.expectation_file_hashes(expected)
        candidate, metadata = self.candidate_for_review(source, case, workflow, projection)

        for stage in metadata["steps"]:
            with self.subTest(stage=stage):
                steps = {**metadata["steps"], stage: {"status": "failed", "reason": "fixture failure"}}
                (candidate / "candidate.json").write_bytes(self.tools.canonical_json({**metadata, "steps": steps}))

                result = self.accept_expected(candidate)

                self.assertEqual(self.expectation_file_hashes(expected), before)
                self.machine_output(result, 1)

    @requires_pytest
    def test_accept_expected_writes_the_review_and_projection(self):
        case, workflow = "quick", "pipeline"
        workspace, log, _ = self.build(case, workflow)
        projection = self.projection_bytes(case, workflow, workspace, log, "baseline")
        source = self.isolated_expectation_evaluator()
        expected = source / "tests" / "expected"
        candidate, metadata = self.candidate_for_review(source, case, workflow, projection)
        (candidate / "candidate.json").write_bytes(self.tools.canonical_json(metadata))

        for run in ("first review", "repeated review"):
            with self.subTest(run=run):
                result = self.accept_expected(candidate)

                self.machine_output(result, 0)
                self.assertEqual(set(self.expectation_file_hashes(expected)), {
                    f"{case}/{workflow}/projection.json", f"{case}/{workflow}/review.json",
                })
                pair = expected / case / workflow
                self.assertEqual((pair / "projection.json").read_bytes(), projection)
                review_file = pair / "review.json"
                review = self.tools.read_json(review_file)
                self.assertEqual(review_file.read_bytes(), self.tools.canonical_json(review))
                reviewed_at = review.pop("reviewed_at")
                self.assertRegex(reviewed_at, r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$")
                self.assertEqual(review, {
                    "schema_version": 1, "normalization_version": 1,
                    "projection_sha256": metadata["projection_sha256"], "source_revision": metadata["source_revision"],
                    "origin": metadata["origin"], "reason": "Reviewed the captured evidence",
                    "reviewed_by": "Fixture Reviewer",
                })

    @requires_pytest
    def test_accept_expected_restores_existing_pair_when_projection_replacement_is_interrupted(self):
        from unittest.mock import patch

        from golden_normalize import accept_expected

        case, workflow = "quick", "pipeline"
        workspace, log, _ = self.build(case, workflow)
        projection = self.projection_bytes(case, workflow, workspace, log, "baseline")
        observed = self.tools.loads_json(projection)
        original = self.tools.canonical_json({**observed, "open_tests": {"exit_code": 1}})
        source = self.isolated_expectation_evaluator()
        self.seed_disposable_expectation(source, case, workflow, original)
        target = source / "tests" / "expected" / case / workflow / "projection.json"
        review = target.with_name("review.json")
        original_review = review.read_bytes()
        candidate, metadata = self.candidate_for_review(source, case, workflow, projection)
        (candidate / "candidate.json").write_bytes(self.tools.canonical_json(metadata))
        self.assertNotEqual(projection, original)

        replace = Path.replace
        interrupted = False

        def interrupt_after_projection_replace(path, destination):
            nonlocal interrupted
            result = replace(path, destination)
            if destination == target and not interrupted:
                interrupted = True
                raise KeyboardInterrupt("Fixture interrupt after projection replacement")
            return result

        with patch.object(Path, "replace", interrupt_after_projection_replace):
            with self.assertRaises(KeyboardInterrupt):
                accept_expected(source, candidate, reason="Reviewed the captured evidence",
                                reviewed_by="Fixture Reviewer")

        self.assertTrue(interrupted)
        self.assertEqual(review.read_bytes(), original_review)
        self.assertEqual(target.read_bytes(), original)

    @requires_pytest
    def test_accept_expected_refuses_digest_valid_malformed_projection_records(self):
        case, workflow = "flat", "spec-run"
        workspace, log, _ = self.build(case, workflow)
        projection = self.projection_bytes(case, workflow, workspace, log, "baseline")
        valid = self.tools.loads_json(projection)
        source = self.isolated_expectation_evaluator()
        expected = source / "tests" / "expected"
        candidate, metadata = self.candidate_for_review(source, case, workflow, projection)
        (candidate / "candidate.json").write_bytes(self.tools.canonical_json(metadata))
        self.machine_output(self.accept_expected(candidate), 0)

        variants = (
            ("empty phases", {"phases": {}}),
            ("non-object leaf", {"leaves": [None]}),
            ("free-text leaf note", {"leaves": [{**valid["leaves"][0], "notes": "Unexpected note"},
                                             *valid["leaves"][1:]]}),
            ("non-object composite", {"composites": [False]}),
            ("non-object commit", {"commits": ["seed"]}),
            ("non-object stop", {"stops": [1]}),
            ("negative issue counter", {"issues": {**valid["issues"], "approved": -1}}),
            ("negative contract count", {
                "contract_check": {**valid["contract_check"], "unnumbered": {"pass": -1, "fail": 0}},
            }),
            ("branch points to an unknown commit", {"branches": {**valid["branches"], "main": "<C999>"}}),
        )
        for label, change in variants:
            with self.subTest(projection=label):
                before = self.expectation_file_hashes(expected)
                corrupted = self.tools.canonical_json({**valid, **change})
                candidate, metadata = self.candidate_for_review(source, case, workflow, corrupted)
                (candidate / "candidate.json").write_bytes(self.tools.canonical_json(metadata))

                result = self.accept_expected(candidate)

                after = self.expectation_file_hashes(expected)
                self.assertEqual((result.returncode, after), (2, before), result.stdout + result.stderr)

    def test_shipped_expectations_pair_synthetic_review_with_canonical_projections(self):
        for case, workflows in WORKFLOWS.items():
            for workflow in workflows:
                with self.subTest(case=case, workflow=workflow):
                    pair = ROOT / "tests" / "expected" / case / workflow
                    projection_file, review_file = pair / "projection.json", pair / "review.json"
                    self.assertTrue(projection_file.is_file(), f"Missing shipped expectation: {projection_file}")
                    self.assertTrue(review_file.is_file(), f"Missing shipped review: {review_file}")
                    projection = projection_file.read_bytes()
                    review = self.tools.read_json(review_file)
                    self.assertEqual(review["origin"], "synthetic-reference")
                    self.assertEqual(review["projection_sha256"], hashlib.sha256(projection).hexdigest())
                    self.assertEqual(projection, self.tools.canonical_json(self.tools.loads_json(projection)))
                    self.assertEqual(review_file.read_bytes(), self.tools.canonical_json(review))


class GoldenSemanticOutcomeTests(unittest.TestCase):
    def test_semantics_outcome_prioritizes_evidence_errors_and_ignores_compare_failures(self):
        import golden_semantics

        derive = getattr(golden_semantics, "derive_check_outcome", None)
        self.assertTrue(callable(derive), "Semantic outcome derivation is missing")
        stages = {"capture": {"status": "passed"}, "extract": {"status": "passed"},
                  "assert": {"status": "passed"}, "evaluate": {"status": "passed"},
                  "normalize": {"status": "passed"}, "compare": {"status": "passed"}}
        assertions = {"SA-01": "passed", "SA-14": "not-applicable"}
        hidden = {"HC-1": "passed", "HC-2": "passed", "HC-3": "passed"}
        scenarios = (
            (stages, assertions, hidden, "independently-accepted"),
            ({**stages, "compare": {"status": "failed", "reason": "golden-mismatch"}},
             assertions, hidden, "independently-accepted"),
            (stages, {**assertions, "SA-01": "failed"}, hidden, "rejected-by-criteria"),
            (stages, assertions, {**hidden, "HC-1": "failed"}, "rejected-by-criteria"),
            (stages, {**assertions, "SA-01": "error"}, {**hidden, "HC-1": "failed"}, "technically-incomplete"),
            (stages, {**assertions, "SA-01": "failed"}, {**hidden, "HC-1": "error"}, "technically-incomplete"),
            *(
                ({**stages, stage: {"status": "error"}}, {**assertions, "SA-01": "failed"},
                 hidden, "technically-incomplete")
                for stage in ("capture", "extract", "evaluate", "normalize")
            ),
        )
        for steps, semantic_checks, hidden_checks, expected in scenarios:
            with self.subTest(steps=steps, assertions=semantic_checks, hidden=hidden_checks):
                self.assertEqual(derive(steps, semantic_checks, hidden_checks), expected)

    def test_semantics_distinguishes_skipped_replay_from_definitive_results(self):
        from golden_cases import canonical_json
        from golden_semantics import evaluate_assertions

        tests = {
            "test_tokenize_module_is_importable": ["tests/test_tokenize.py::test_tokenize_module_is_importable"],
            "test_tokenize_words": ["tests/test_tokenize.py::test_tokenize_words"],
        }
        confirmed, skipped = (nodes[0] for nodes in tests.values())
        leaf = {
            "atomic-tests": "green", "atomic-execution": "complete",
            "target_files": "src/textstats/tokenize.py, tests/test_tokenize.py", "blocker": "none",
            "notes": [], "none_justifications": [], "test_nodes": tests,
        }
        facts = {
            "schema_version": 1,
            "task_directory": f"{CONTEXT}/tasks/todo/word-statistics",
            "phases": dict.fromkeys(("discovery", "execution", "validation"), "complete"),
            "contract_check": {"acceptance": [], "invariants": [], "off_limits": []},
            "issues": {"approved": [], "deferred": []}, "composites": {},
            "open_tests": {"exit_code": 0}, "changed_paths": [],
            "head": "seed", "seed_commit": "seed", "commits": [], "refs": {},
        }
        case = {"test_globs": ["tests/**/*.py"], "acceptance_ids": [], "allowed_paths": [],
                "forbidden_paths": [], "max_changed_files": None, "dependency_chain": [], "pinned_tests": []}
        scenarios = (
            ("pinned", "passed", ("error", "seed-replay-incomplete")),
            ("red", "passed", ("error", "seed-replay-incomplete")),
            ("quick", "passed", ("error", "seed-replay-incomplete")),
            ("pinned", "failed", ("failed", "pinned-on-new-behaviour")),
            ("red", "failed", ("passed", None)),
            ("quick", "failed", ("passed", None)),
        )
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            hidden = output / "hidden"
            hidden.mkdir()
            for mode, observed, expected in scenarios:
                with self.subTest(mode=mode, other_test=observed):
                    quick = mode == "quick"
                    flow = "quick" if quick else "full"
                    if quick:
                        progress = {"leaves": {}, "plan_statuses": None, "quick": {
                            "contract": {"Off-limits": [], "Invariants": [], "Acceptance Criteria": []},
                            "tdd": {"level": "unit", "red-observed": "yes", "green-observed": "yes",
                                    "test_nodes": tests},
                            "decomposed": False,
                        }}
                    else:
                        progress = {"leaves": {"T-01": {**leaf, "mode": mode}},
                                    "plan_statuses": {"T-01": "reviewed"}, "quick": None}
                    (output / "facts.json").write_bytes(canonical_json({**facts, **progress, "flow": flow}))
                    (hidden / "results.json").write_bytes(canonical_json({
                        "schema_version": 1,
                        "seed_replay": {confirmed: observed, skipped: "skipped"},
                    }))

                    results = evaluate_assertions(
                        output, output / "case", case, {"entry": "pipeline", "commits": False, "expect_flow": flow},
                        pytest_available=True, normalize_path=lambda path: path,
                    )

                    assertion = results["SA-05"]
                    self.assertEqual((assertion["status"], assertion["reason"]), expected)


class GoldenEvaluationOutcomeTests(unittest.TestCase):
    def test_attempt_outcome_uses_the_first_applicable_rule(self) -> None:
        self.assertIsNotNone(find_spec("golden_evaluation"), "The independent attempt outcome engine is missing")
        from golden_evaluation import attempt_outcome

        ended_at = "2026-10-01T12:00:00.000Z"
        steps = {step: {"status": "passed", "reason": None} for step in
                 ("launch", "capture", "extract", "assert", "evaluate", "normalize", "compare")}
        evidence = {
            "steps": steps, "assertions": {"SA-01": "passed"}, "hidden": {"HC-1": "passed"},
            "ended_at": ended_at,
        }

        def revision(number: int, kind: str, status: str | None, **fields: Any) -> dict[str, Any]:
            return {
                "schema_version": 1, "attempt_key": "a-0123456789abcdef", "revision": number,
                "kind": kind, "status": status, "evaluator": "Example evaluator",
                "defect_id": None, "severity": None, "rule_id": None, "reason": "Reviewed evidence.",
                "recorded_at": "2026-10-02T12:00:00.000Z", **fields,
            }

        rejected_review = revision(2, "review", "rejected")
        late_defect = revision(4, "late-defect", "defect", defect_id="review-defect", severity="important")
        accepted_resolution = revision(3, "dispute-resolution", "accepted", evaluator="Example resolver")
        rejected_resolution = revision(3, "dispute-resolution", "rejected", evaluator="Example resolver")
        exclusion = revision(5, "exclusion", None, rule_id="unusable-seed")
        unknown_exclusion = revision(2, "exclusion", None, rule_id="absent")
        capture_error = {"steps": {**steps, "capture": {"status": "error", "reason": "capture-incomplete"}},
                         "assertions": {"SA-01": "failed"}}
        accepted = ("independently-accepted", None)
        cancelled = ("cancelled", None)
        timeout = ("stopped-by-policy", "timeout")
        late_records = [rejected_review, accepted_resolution, late_defect]

        cases = (
            ("exclusion before cancellation", cancelled, capture_error, [*late_records, exclusion], "excluded"),
            ("cancellation before evidence errors", cancelled, capture_error, late_records, "cancelled"),
            ("timeout before evidence errors", timeout, capture_error, late_records, "stopped-by-policy"),
            ("model mismatch before late defect", ("stopped-by-policy", "model-mismatch"), {}, late_records,
             "stopped-by-policy"),
            ("attempt refusal before late defect", ("stopped-by-policy", "attempt-limit"), {}, late_records,
             "stopped-by-policy"),
            ("capture error before failed assertion and late defect", accepted, capture_error, late_records,
             "technically-incomplete"),
            ("assertion error before hidden failure", accepted,
             {"assertions": {"SA-01": "error"}, "hidden": {"HC-1": "failed"}}, [], "technically-incomplete"),
            ("hidden error before late defect", accepted, {"hidden": {"HC-1": "error"}}, late_records,
             "technically-incomplete"),
            ("normalization exception", accepted,
             {"steps": {**steps, "normalize": {"status": "error", "reason": "normalization-error"}}},
             late_records, "technically-incomplete"),
            ("orphaned finish before late defect", ("technically-incomplete", "orphaned"), {}, late_records,
             "technically-incomplete"),
            ("launch unavailable before late defect", ("technically-incomplete", "adapter-result-unavailable"), {},
             late_records, "technically-incomplete"),
            ("late defect before resolver acceptance", accepted, {}, late_records, "rejected-by-criteria"),
            ("resolver acceptance before failed assertion", ("rejected-by-criteria", None),
             {"assertions": {"SA-01": "failed"}},
             [revision(2, "review", "accepted"), accepted_resolution], "independently-accepted"),
            ("resolver rejection", accepted, {}, [rejected_review, rejected_resolution], "rejected-by-criteria"),
            ("open dispute", accepted, {}, [rejected_review], "rejected-by-criteria"),
            ("failed assertion", ("rejected-by-criteria", None), {"assertions": {"SA-01": "failed"}},
             [rejected_review], "rejected-by-criteria"),
            ("invalid exclusion does not override acceptance", accepted, {}, [unknown_exclusion],
             "independently-accepted"),
            ("compare failure leaves acceptance unchanged", accepted,
             {"steps": {**steps, "compare": {"status": "failed", "reason": "golden-mismatch"}}}, [],
             "independently-accepted"),
        )
        for name, automated, changes, records, expected in cases:
            with self.subTest(rule=name):
                outcome, reason = attempt_outcome(
                    {**evidence, **changes}, automated, records,
                    exclusion_rules={"unusable-seed"}, followup_window_days=2,
                )

                self.assertEqual(outcome, expected)
                if name == "late defect before resolver acceptance":
                    self.assertEqual(reason, "late-defect")
                if name == "open dispute":
                    self.assertEqual(reason, "dispute-open")


class GoldenProjectionTests(unittest.TestCase):
    def normalization_tools(self):
        self.assertIsNotNone(find_spec("golden_normalize"), "The semantic projection stage is missing")
        import golden_normalize

        return golden_normalize

    def test_projection_resolves_only_unique_hex_commit_ids_with_seven_or_more_digits(self):
        resolve = self.normalization_tools().resolve_commit_alias
        unique = "1234567" + "a" * 33
        first = "abcdef0" + "1" * 33
        second = "abcdef0" + "2" * 33
        aliases = {unique: "<C1>", first: "<C2>", second: "<C3>"}

        for identifier, expected in (
            (unique, "<C1>"), (unique[:7], "<C1>"), (first[:8], "<C2>"), (second, "<C3>"),
            ("abcdef0", "abcdef0"), ("123456", "123456"), ("0000000", "0000000"), ("main", "main"),
        ):
            with self.subTest(identifier=identifier):
                self.assertEqual(resolve(identifier, aliases), expected)

    def test_projection_reduces_synthetic_facts_to_ordered_semantic_values(self):
        project = self.normalization_tools().project_facts
        workspace = Path("/workspace/project")
        seed, test, merge = (digit * 40 for digit in "012")
        contract_id = "AC-01"
        leaf_id, other_leaf_id = "T-01a", "T-02"
        composite_id, other_composite_id = "T-01", "T-03"
        leaf = {"mode": "pinned", "atomic-tests": "green", "atomic-execution": "complete",
                "atomic-validation": "complete", "order": "git", "notes": ["Private note"],
                "target_files": "/elsewhere/shared.py, tests/test_project.py, /workspace/project/src/project.py"}
        other_leaf = {"mode": "pre-tdd", "atomic-execution": "not-started",
                      "atomic-validation": "not-started", "order": "not-observed", "target_files": ""}
        facts = {
            "schema_version": 1, "flow": "full", "branch_model": "per-composite",
            "phases": {"validation": "not-started", "execution": "in-progress",
                       "discovery": "complete", "finalization": "not-started"},
            "leaves": {other_leaf_id: other_leaf, leaf_id: leaf},
            "composites": {
                other_composite_id: {"rollup": "not-started", "integration-validation": "not-started"},
                composite_id: {"rollup": "done", "integration-validation": "complete", "children": leaf_id},
            },
            "plan_order": [other_leaf_id, leaf_id], "plan_statuses": {leaf_id: "reviewed"},
            "contract_check": {
                "acceptance": [{"criterion_id": contract_id, "status": "PASS", "detail": "Private detail"},
                               {"criterion_id": None, "status": "PASS"},
                               {"criterion_id": None, "status": "FAIL"}],
                "invariants": [{"status": "FAIL"}, {"status": "PASS"}],
                "off_limits": [{"status": "FAIL"}, {"status": "FAIL"}],
            },
            "issues": {"approved": [{"id": 1, "text": "Private issue"}],
                       "deferred": [{"id": 2}, {"id": 3}]},
            "fix_tasks": 2, "seed_commit": seed, "head": merge,
            "commits": [
                {"sha": seed, "parents": [], "subject": "chore: Seed subject", "changed_paths": []},
                {"sha": test, "parents": [seed[:7]], "subject": "test(parser)!: Cover behavior",
                 "changed_paths": ["tests/test_z.py", "tests/test_a.py"]},
                {"sha": merge, "parents": [seed, test], "subject": "Merge a branch", "changed_paths": []},
            ],
            "refs": {"refs/heads/z-peer": test, "refs/heads/main": seed, "refs/heads/final": merge,
                     "refs/heads/a-peer": test, "refs/heads/early": seed, "refs/tags/release": merge},
            "changed_paths": ["tests/test_project.py", "/workspace/project/src/project.py"],
            "open_tests": {"exit_code": 1, "duration_ms": 902}, "quick": None,
            "run_log_events": [
                {"event": "run-start", "run_id": "private-run", "seq": 1},
                {"event": "step", "step": "z-step", "outcome": "blocked", "seq": 2},
                {"event": "step", "step": "continue", "outcome": "ok", "seq": 3},
                {"event": "step", "step": "a-step", "outcome": "failed", "seq": 4},
                {"event": "run-end", "outcome": "abandoned", "seq": 5},
            ],
        }

        projection = project(facts, case="example", workflow="spec-run", workspace=workspace)

        self.assertEqual(projection, {
            "schema_version": 1, "normalization_version": 1,
            "case": "example", "workflow": "spec-run", "flow": "full", "branch_model": "per-composite",
            "phases": {"discovery": "complete", "execution": "in-progress", "validation": "not-started"},
            "leaves": [
                {"id": leaf_id, "mode": "pinned", "atomic_tests": "green", "atomic_execution": "complete",
                 "atomic_validation": "complete", "plan_status": "reviewed", "tdd_order": "git",
                 "target_files": ["<EXTERNAL>/shared.py", "src/project.py", "tests/test_project.py"]},
                {"id": other_leaf_id, "mode": "pre-tdd", "atomic_tests": None, "atomic_execution": "not-started",
                 "atomic_validation": "not-started", "plan_status": None, "tdd_order": "not-observed",
                 "target_files": []},
            ],
            "composites": [
                {"id": composite_id, "rollup": "done", "integration_validation": "complete", "children": [leaf_id]},
                {"id": other_composite_id, "rollup": "not-started", "integration_validation": "not-started",
                 "children": []},
            ],
            "contract_check": {"acceptance": {contract_id: "PASS"}, "unnumbered": {"pass": 1, "fail": 1},
                               "invariants_failed": 1, "off_limits_failed": 2},
            "issues": {"approved": 1, "deferred": 2}, "fix_tasks": 2,
            "commits": [
                {"id": "<C1>", "parents": [], "type": "seed", "paths": []},
                {"id": "<C2>", "parents": ["<C1>"], "type": "test", "paths": ["tests/test_a.py", "tests/test_z.py"]},
                {"id": "<C3>", "parents": ["<C1>", "<C2>"], "type": "unknown", "paths": []},
            ],
            "branches": {"main": "<C1>", "<B1>": "<C1>", "<B2>": "<C2>", "<B3>": "<C2>", "<B4>": "<C3>"},
            "changed_paths": ["src/project.py", "tests/test_project.py"], "open_tests": {"exit_code": 1},
            "stops": [{"step": "z-step", "outcome": "blocked"}, {"step": "a-step", "outcome": "failed"},
                      {"step": "run-end", "outcome": "abandoned"}],
            "quick": None,
        })

        for tdd, observed in (({"level": "none", "red-observed": "n-a — Private reason"}, "n-a"),
                              ({"level": "none"}, "absent")):
            with self.subTest(red_observed=observed):
                quick = {**facts, "flow": "quick", "quick": {
                    "contract": {"Invariants": ["Private invariant"], "Gate": ["Private gate"]},
                    "tdd": tdd, "decomposed": True,
                }}
                projection = project(quick, case="example", workflow="spec-run", workspace=workspace)
                self.assertEqual(projection["quick"], {
                    "contract_sections": ["Gate", "Invariants"], "tdd_level": "none",
                    "red_observed": observed, "decomposed": True,
                })

    def test_projection_rejects_invalid_closed_fact_values(self):
        project = self.normalization_tools().project_facts
        seed = "0" * 40
        facts = {
            "schema_version": 1, "flow": "full", "branch_model": None,
            "phases": {"discovery": "complete", "execution": "in-progress", "validation": "not-started"},
            "leaves": {}, "composites": {}, "plan_statuses": None,
            "contract_check": {"acceptance": [], "invariants": [], "off_limits": []},
            "issues": {"approved": [], "deferred": []}, "fix_tasks": 0,
            "seed_commit": seed, "head": seed,
            "commits": [{"sha": seed, "parents": [], "subject": "seed: Initial project", "changed_paths": []}],
            "refs": {"refs/heads/main": seed}, "changed_paths": [], "open_tests": {"exit_code": 0},
            "run_log_events": [], "quick": None,
        }
        quick = {"contract": {}, "tdd": {}, "decomposed": False}
        location = Path("/workspace/project")
        absent = project({**facts, "flow": "quick", "quick": quick},
                         case="example", workflow="spec-run", workspace=location)
        self.assertIsNone(absent["quick"]["tdd_level"])
        self.assertEqual(absent["quick"]["red_observed"], "absent")

        event = {"run_id": "example-run", "seq": 1}
        mutations = (
            ("level", {"flow": "quick", "quick": {**quick, "tdd": {"level": "banana"}}}),
            ("outcome", {"run_log_events": [{**event, "event": "run-end", "outcome": "success"}]}),
            ("child", {"composites": {"T-01": {
                "rollup": "in-progress", "integration-validation": "not-started",
                "children": "T-01a, Private progress notes",
            }}}),
            ("step", {"run_log_events": [
                {**event, "event": "step", "step": "", "outcome": "blocked"},
            ]}),
            ("step", {"run_log_events": [
                {**event, "event": "step", "step": 7, "outcome": "failed"},
            ]}),
        )

        for index, (field, mutation) in enumerate(mutations):
            with self.subTest(field=field, case=index):
                with self.assertRaisesRegex(ValueError, rf"(?i){field}"):
                    project({**facts, **mutation}, case="example", workflow="spec-run", workspace=location)


class GoldenManifestTests(unittest.TestCase):
    ROLES = ("orchestrator", "arbiter", "implementer", "validator")
    STRATEGY_KEYS = {
        "A": ("planner_and_reviewer", "same_models_by_role"),
        "B": ("reviewer_cost", "repair_policy", "escalation_limits"),
        "C": ("handover", "shared_plan_scope", "plan_staleness"),
        "D": ("routing_rules", "features", "switch_point"),
        "E": ("level_order", "transition_conditions", "early_stop_risks"),
        "F": ("composition", "frozen_rules"),
    }
    INSTRUCTION_PATHS = (
        "~/.claude/CLAUDE.md",
        "~/.claude/settings.json",
        "~/.claude/skills",
        "$XDG_CONFIG_HOME/orchestrail/effort-policy.json",
        "$XDG_CONFIG_HOME/orchestrail/repair-policy.json",
    )

    def setUp(self) -> None:
        import golden_cases

        self.cases = golden_cases
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.scratch = Path(scratch.name)
        self.home = self.scratch / "home"
        self.home.mkdir()
        self.bin = self.scratch / "bin"
        self.bin.mkdir()
        git = shutil.which("git")
        self.assertIsNotNone(git, "Git is required by the golden evaluator")
        (self.bin / "git").symlink_to(git)
        self.environment = {
            "HOME": str(self.home),
            "PATH": str(self.bin),
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
        }
        self.manifest_path = self.scratch / "experiment.json"
        self.dispatcher = ROOT / "scripts" / "golden-eval.py"

    def variant(self, strategy: str, availability: str) -> dict[str, Any]:
        return {
            "variant_id": strategy + "1",
            "strategy": strategy,
            "availability": availability,
            "adapter": "claude",
            "roles": {role: {"model": "claude-test-model", "effort": "high"} for role in self.ROLES},
            "permission_mode": "default",
            "allowed_tools": ["Read"],
            "disallowed_tools": ["WebSearch"],
            "context_preparation": "Use the supplied case.",
            "verification": "Run the case checks.",
            "retries": "Record incomplete attempts.",
            "escalation": "Stop on a critical defect.",
            "selection_rationale": "Use a synthetic comparison arm.",
            "strategy_details": {key: "Declared for the comparison." for key in self.STRATEGY_KEYS[strategy]},
            "switches": {"prompt_args": [], "env": {}, "overlay": None, "overlay_digest": None},
        }

    def task(self, case: str, workflow: str, *, split: str = "tuning") -> dict[str, Any]:
        return {
            "task_id": "sample-" + case,
            "case": case,
            "workflow": workflow,
            "split": split,
            "risk": "low",
            "complexity": "medium",
            "context_size": "high",
            "observability": "Use the supplied checks.",
            "provenance": "synthetic",
            "cases_root": None,
            "anonymization_record": None,
            "case_digest": self.cases.case_digest(CASES / case),
        }

    def manifest(self, *, comparison: bool = False) -> dict[str, Any]:
        document = {
            "schema_version": 1,
            "experiment_id": "example",
            "experiment_family": "example-family",
            "created": "2026-11-30",
            "owner": "Example owner — evaluation",
            "purpose": "regression",
            "approval": None,
            "execution_enabled": True,
            "sources": {"source_revision": "a" * 40, "instructions_digest": "b" * 64},
            "tasks": [self.task("flat", "spec-run")],
            "exclusion_rules": [{"rule_id": "unusable-seed", "description": "Exclude an unusable seed."}],
            "variants": [self.variant("A", "executable")],
            "baseline_variant": None,
            "order": {"repetitions": 1, "method": "fixed", "seed": None},
            "cache": {"condition": "cold", "reuse_policy": "Use a fresh workspace."},
            "limits": {
                "max_attempts": 8,
                "max_attempts_per_unit": 1,
                "max_wall_seconds_per_attempt": 180,
                "max_total_wall_seconds": 900,
                "termination_grace_seconds": 1,
                "max_cost_usd": "8.50",
                "max_cost_usd_per_attempt": "1.25",
                "unknown_cost_policy": "count-at-cap",
                "accept_unverified_cost_cap": True,
            },
            "quality": None,
            "analysis": None,
            "evaluation": {"owner": "Example evaluator", "dispute_resolver": "Example resolver"},
            "environment": {
                "isolation": {"mechanism": "none", "prefix": None, "network_probe_target": None},
                "accepted_weaker_isolation": None,
            },
            "data": {"artifact_root": None, "retention_days": 1, "export_policy": "Keep locally."},
            "stop": {"resume_allowed": True},
            "decision": {"rollback": "Withdraw approval."},
        }
        if comparison:
            document["purpose"] = "comparison"
            document["variants"].append(self.variant("B", "recorded"))
            document["baseline_variant"] = "A1"
            document["quality"] = {
                "primary_metric": "independent_acceptance_rate", "delta": "0", "followup_window_days": 0,
            }
            document["analysis"] = {
                "method": "paired-cluster-bootstrap", "confidence": "0.95", "resamples": 1,
                "seed": 0, "multiplicity": "bonferroni", "decision_split": "tuning",
                "selected_candidate": None, "denominator": "planned", "r_max": "0.10",
            }
        return document

    def validate(
        self, document: dict[str, Any] | bytes, code: int, *, current: bool = False,
        environment: dict[str, str] | None = None, refuse_read: Path | None = None,
    ) -> tuple[dict[str, Any], str]:
        self.manifest_path.write_bytes(document if isinstance(document, bytes) else self.cases.canonical_json(document))
        argv = [sys.executable, "-I"]
        if refuse_read is not None:
            simulate_unreadable = dedent("""\
                import builtins
                import io
                import os
                import runpy
                import sys

                blocked = sys.argv[1]

                def checked_open(original):
                    def open_file(path, *args, **kwargs):
                        if not isinstance(path, int) and os.fsdecode(path) == blocked:
                            raise PermissionError(13, "Permission denied", blocked)
                        return original(path, *args, **kwargs)
                    return open_file

                builtins.open = checked_open(builtins.open)
                io.open = checked_open(io.open)
                os.open = checked_open(os.open)
                sys.argv = sys.argv[2:]
                runpy.run_path(sys.argv[0], run_name="__main__")
            """)
            argv.extend(("-c", simulate_unreadable, str(refuse_read)))
        argv.extend((str(self.dispatcher), "validate-manifest", "--manifest", str(self.manifest_path)))
        if current:
            argv.append("--print-current")
        with patch.dict(os.environ, self.environment if environment is None else environment, clear=True):
            result = self.cases.run_command(argv, cwd=ROOT)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        try:
            output = self.cases.loads_json(result.stdout)
        except ValueError as error:
            self.fail(f"Expected one JSON object on stdout: {error}\n{result.stderr}")
        self.assertIsInstance(output, dict, result.stdout)
        for key, expected_type in (("valid", bool), ("runnable", bool), ("missing", list), ("errors", list)):
            self.assertIsInstance(output.get(key), expected_type, output)
        return output, result.stderr

    def assert_validation(
        self, document: dict[str, Any], *, runnable: bool, missing: tuple[str, ...] = (),
    ) -> None:
        output, _ = self.validate(document, 0)
        self.assertEqual(set(output), {"valid", "runnable", "missing", "errors"})
        self.assertIs(output["valid"], True, output)
        self.assertIs(output["runnable"], runnable, output)
        self.assertEqual(output["errors"], [], output)
        if missing:
            self.assertTrue(set(missing).issubset(output["missing"]), output)
        else:
            self.assertEqual(output["missing"], [], output)

    def assert_invalid(
        self, document: dict[str, Any] | bytes, path: str, *details: str,
    ) -> None:
        output, stderr = self.validate(document, 2)
        self.assertIs(output["valid"], False, output)
        self.assertIs(output["runnable"], False, output)
        self.assertTrue(output["errors"], output)
        diagnostic = json.dumps(output["errors"], ensure_ascii=False) + "\n" + stderr
        self.assertRegex(diagnostic, rf"(?<![\w$.]){re.escape(path)}(?![\w.\[])")
        for detail in details:
            self.assertIn(detail, diagnostic)

    def manifest_tools(self) -> Any:
        self.assertIsNotNone(find_spec("golden_manifest"), "The golden manifest module has not been supplied")
        import golden_manifest

        return golden_manifest

    def test_manifest_distinguishes_runnable_disabled_and_unset_values(self) -> None:
        document = self.manifest()
        self.assert_validation(document, runnable=True)
        self.assert_validation({**document, "execution_enabled": False}, runnable=False)

        document["owner"] = None
        document["sources"] = dict.fromkeys(document["sources"])
        document["limits"] = dict.fromkeys(document["limits"])
        variant = document["variants"][0]
        variant.update(availability=None, adapter=None, permission_mode=None, allowed_tools=None, disallowed_tools=None)
        for role in self.ROLES:
            variant["roles"][role] = {"model": None, "effort": None}
        self.assert_validation(document, runnable=False, missing=(
            "$.owner", "$.sources.instructions_digest", "$.limits.max_attempts", "$.limits.max_cost_usd",
            "$.variants[0].availability", "$.variants[0].roles.validator.model",
        ))

    def test_manifest_requires_a_command_for_command_prefix_isolation(self) -> None:
        document = self.manifest()
        isolation = document["environment"]["isolation"]
        isolation["mechanism"] = "command-prefix"
        for prefix in (None, []):
            with self.subTest(prefix=prefix):
                isolation["prefix"] = prefix
                self.assert_validation(document, runnable=False, missing=("$.environment.isolation.prefix",))

        for prefix, index in (([" "], 0), (["example-isolation-wrapper", "invalid\x00word"], 1)):
            with self.subTest(prefix=prefix):
                isolation["prefix"] = prefix
                self.assert_invalid(document, f"$.environment.isolation.prefix[{index}]")
        isolation["prefix"] = ["example-isolation-wrapper", "--demo"]
        self.assert_validation(document, runnable=True)

    def test_manifest_rejects_malformed_and_strict_json_with_exact_paths(self) -> None:
        document = self.manifest()
        original = self.cases.canonical_json(document)
        before = b'"implementer":{"effort":"high","model":"claude-test-model"}'
        after = before[:-1] + b',"model":"other"}'
        duplicate = original.replace(before, after, 1)
        self.assertNotEqual(duplicate, original)
        for value, expected_path in (
            (b"{", "$"),
            (duplicate, "$.variants[0].roles.implementer.model"),
            *(
                (original.replace(b'"max_attempts":8', b'"max_attempts":' + number), "$.limits.max_attempts")
                for number in (b"8.2", b"8e0", b"NaN", b"Infinity", b"-Infinity")
            ),
        ):
            with self.subTest(value=value[:20], path=expected_path):
                self.assert_invalid(value, expected_path)
        document["tasks"][0]["priority"] = "low"
        self.assert_invalid(document, "$.tasks[0].priority")
        self.assert_invalid({**self.manifest(), "schema_version": 2}, "$.schema_version")
        self.assert_invalid({**self.manifest(), "schema_version": True}, "$.schema_version")

    def test_manifest_reports_missing_path_with_non_utf8_filename_as_json(self) -> None:
        manifest = self.scratch / os.fsdecode(b"absent-\xff.json")
        argv = [sys.executable, "-I", str(self.dispatcher), "validate-manifest", "--manifest", str(manifest)]
        with patch.dict(os.environ, self.environment, clear=True):
            result = self.cases.run_command(argv, cwd=ROOT)

        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        output = self.cases.loads_json(result.stdout)
        self.assertIsInstance(output, dict, result.stdout)
        self.assertIs(output["valid"], False, output)
        self.assertIs(output["runnable"], False, output)
        self.assertNotIn("Traceback", result.stderr)
        self.assertRegex(json.dumps(output["errors"]), r"(?<![\w$.])\$(?![\w.\[])")
        self.assertFalse(manifest.exists())

    def test_manifest_validates_purpose_and_baseline(self) -> None:
        regression = self.manifest()
        comparison = self.manifest(comparison=True)
        self.assert_validation(comparison, runnable=True)
        for document, path in (
            ({**regression, "variants": comparison["variants"]}, "$.variants"),
            ({**regression, "analysis": comparison["analysis"]}, "$.analysis"),
            ({**regression, "quality": comparison["quality"]}, "$.quality"),
            ({**regression, "baseline_variant": "A1"}, "$.baseline_variant"),
            ({**comparison, "variants": regression["variants"]}, "$.variants"),
            ({**comparison, "baseline_variant": None}, "$.baseline_variant"),
            ({**comparison, "baseline_variant": "F1"}, "$.baseline_variant"),
            ({**comparison, "analysis": None}, "$.analysis"),
            ({**comparison, "quality": None}, "$.quality"),
        ):
            with self.subTest(purpose=document["purpose"], path=path):
                self.assert_invalid(document, path)

    def test_manifest_requires_selected_candidate_and_decision_split_for_holdout(self) -> None:
        document = self.manifest(comparison=True)
        document["tasks"].append(self.task("composite", "spec-run", split="holdout"))
        analysis = document["analysis"]
        analysis.update(multiplicity="holdout", decision_split="holdout")
        self.assert_invalid(document, "$.analysis.selected_candidate")
        analysis["selected_candidate"] = "F1"
        self.assert_invalid(document, "$.analysis.selected_candidate")
        analysis.update(selected_candidate="B1", decision_split="tuning")
        self.assert_invalid(document, "$.analysis.decision_split")
        analysis["decision_split"] = "holdout"
        self.assert_validation(document, runnable=True)

    def test_manifest_rejects_published_holdout_and_accepts_tuning(self) -> None:
        document = self.manifest(comparison=True)
        document["tasks"][0]["split"] = "holdout"
        self.assert_invalid(document, "$.tasks[0].split", "published-case-holdout", "flat")
        document["tasks"][0]["split"] = "tuning"
        self.assert_validation(document, runnable=True)

    def test_manifest_checks_case_and_workflow_references_and_rejects_parallel(self) -> None:
        document = self.manifest()
        task = document["tasks"][0]
        task["case"] = "unknown-case"
        self.assert_validation(document, runnable=False, missing=("$.tasks[0].case",))
        task.update(case="flat", workflow="unknown-workflow")
        self.assert_validation(document, runnable=False, missing=("$.tasks[0].workflow",))

        copied_case = self.scratch / "private-cases" / "flat"
        shutil.copytree(CASES / "flat", copied_case)
        case_path = copied_case / "case.json"
        case = self.cases.read_json(case_path)
        case["workflows"]["pipeline"]["parallel"] = 2
        case_path.write_bytes(self.cases.canonical_json(case))
        task.update(cases_root=str(copied_case.parent), workflow="pipeline", case_digest=self.cases.case_digest(copied_case))
        self.assert_invalid(document, "$.tasks[0].workflow", "parallel-unsupported", "flat", "pipeline")

    def test_manifest_reports_malformed_case_workflow_text_as_json(self) -> None:
        document = self.manifest()
        copied_case = self.scratch / "private-cases" / "flat"
        shutil.copytree(CASES / "flat", copied_case)
        case_path = copied_case / "case.json"
        case = self.cases.read_json(case_path)
        case["workflows"]["\ud800"] = {"parallel": 2}
        case_path.write_text(json.dumps(case, ensure_ascii=True), encoding="utf-8")
        document["tasks"][0].update(cases_root=str(copied_case.parent), case_digest=self.cases.case_digest(copied_case))

        output, stderr = self.validate(document, 2)
        self.assertIs(output["valid"], False, output)
        self.assertIs(output["runnable"], False, output)
        self.assertNotIn("Traceback", stderr)
        self.assertRegex(
            json.dumps(output["errors"]),
            r"(?<![\w$.])\$.tasks\[0\]\.(?:case|workflow)(?![\w.\[])",
        )

    def test_manifest_reports_missing_declared_adapter_without_launching_it(self) -> None:
        source = self.scratch / "source-without-adapters"
        scripts = source / "scripts"
        scripts.mkdir(parents=True)
        for script in sorted((ROOT / "scripts").glob("golden*.py")):
            shutil.copyfile(script, scripts / script.name)
        shutil.copytree(CASES / "flat", source / "tests" / "golden" / "cases" / "flat")
        self.dispatcher = scripts / self.dispatcher.name
        self.assert_validation(self.manifest(), runnable=False, missing=("$.variants[0].adapter",))

    def test_manifest_checks_seed_order_and_owner_selected_provenance(self) -> None:
        document = self.manifest()
        document["order"]["method"] = "seeded-hash"
        self.assert_invalid(document, "$.order.seed")
        document["order"]["seed"] = -19
        self.assert_validation(document, runnable=True)

        task = document["tasks"][0]
        task.update(provenance="owner-selected", cases_root=str(CASES), anonymization_record="Reviewed for disclosure.")
        self.assert_invalid(document, "$.tasks[0].cases_root")
        copied_case = self.scratch / "private-cases" / "flat"
        shutil.copytree(CASES / "flat", copied_case)
        task.update(cases_root=str(copied_case.parent), anonymization_record="")
        self.assert_invalid(document, "$.tasks[0].anonymization_record")
        task["anonymization_record"] = "Reviewed for disclosure."
        self.assert_validation(document, runnable=True)

    def test_manifest_enforces_exact_named_role_keys_and_uniform_executable_roles(self) -> None:
        document = self.manifest(comparison=True)
        variant = document["variants"][0]
        roles = variant["roles"]
        validator = roles.pop("validator")
        self.assert_invalid(document, "$.variants[0].roles.validator", "A1")
        roles["validator"] = validator
        roles["planner"] = validator
        self.assert_invalid(document, "$.variants[0].roles.planner", "A1")
        del roles["planner"]
        for field, value in (("model", "other-model"), ("effort", "medium"), ("model", None), ("effort", None)):
            with self.subTest(field=field, value=value):
                roles["validator"] = {**validator, field: value}
                self.assert_invalid(document, f"$.variants[0].roles.validator.{field}", "A1")
        roles["validator"] = validator
        variant["adapter"] = None
        self.assert_invalid(document, "$.variants[0].adapter", "A1")
        variant["adapter"] = "unknown-adapter"
        self.assert_invalid(document, "$.variants[0].adapter", "A1")

    def test_manifest_preserves_all_strategies_and_availability_values(self) -> None:
        document = self.manifest(comparison=True)
        availability = ("executable", "recorded", "manual", "unavailable", "manual", "recorded")
        document["variants"] = [
            self.variant(strategy, status) for strategy, status in zip(self.STRATEGY_KEYS, availability)
        ]
        for variant in document["variants"]:
            if variant["availability"] != "executable":
                variant["roles"]["validator"] = {"model": "alternate-test-model", "effort": "xhigh"}
        self.assert_validation(document, runnable=True)

        loaded = self.manifest_tools().load_manifest(self.manifest_path)
        self.assertEqual(
            [(row["strategy"], row["availability"]) for row in loaded["variants"]],
            list(zip(self.STRATEGY_KEYS, availability)),
        )
        for index, (strategy, keys) in enumerate(self.STRATEGY_KEYS.items()):
            details = document["variants"][index]["strategy_details"]
            original = details.pop(keys[0])
            with self.subTest(strategy=strategy, field=keys[0]):
                self.assert_invalid(document, f"$.variants[{index}].strategy_details.{keys[0]}")
            details[keys[0]] = original
        details = document["variants"][0]["strategy_details"]
        details["handover"] = "An unrelated field."
        self.assert_invalid(document, "$.variants[0].strategy_details.handover")
        del details["handover"]
        details["planner_and_reviewer"] = ""
        self.assert_invalid(document, "$.variants[0].strategy_details.planner_and_reviewer")

    def test_manifest_validates_switch_values_without_applying_them(self) -> None:
        document = self.manifest()
        switches = document["variants"][0]["switches"]
        switches.update(
            prompt_args=["--repair-policy", "bounded-local"],
            env={"ORCHESTRAIL_SCOPED_VERIFICATION": "off"},
            overlay="private-overlay",
            overlay_digest="e" * 64,
        )
        self.assert_validation(document, runnable=True)
        for field, value, path in (
            ("prompt_args", [1], ".prompt_args[0]"),
            ("env", {"ORCHESTRAIL_SCOPED_VERIFICATION": False}, ".env.ORCHESTRAIL_SCOPED_VERIFICATION"),
            ("overlay", "/private-overlay", ".overlay"),
            ("overlay_digest", "not-a-digest", ".overlay_digest"),
            ("unknown_switch", [], ".unknown_switch"),
        ):
            original = switches.copy()
            switches[field] = value
            with self.subTest(field=field):
                self.assert_invalid(document, "$.variants[0].switches" + path)
            switches.clear()
            switches.update(original)

    def test_manifest_validates_identifier_decimal_and_numeric_boundaries(self) -> None:
        document = self.manifest(comparison=True)
        document.update(experiment_id="a" * 64, experiment_family="b" * 64)
        document["tasks"][0]["task_id"] = "t" * 32
        document["variants"][0]["variant_id"] = "A" + "v" * 15
        document["baseline_variant"] = document["variants"][0]["variant_id"]
        document["analysis"]["confidence"] = "0.0001"
        self.assert_validation(document, runnable=True)

        for target, field, value, path in (
            (document, "experiment_id", "a" * 65, "$.experiment_id"),
            (document, "experiment_family", "Example", "$.experiment_family"),
            (document, "created", "2026/11/30", "$.created"),
            (document, "owner", "", "$.owner"),
            (document, "execution_enabled", 1, "$.execution_enabled"),
            (document["sources"], "source_revision", "a" * 39, "$.sources.source_revision"),
            (document["tasks"][0], "task_id", "t" * 33, "$.tasks[0].task_id"),
            (document["tasks"][0], "risk", "urgent", "$.tasks[0].risk"),
            (document["variants"][0], "variant_id", "A" + "v" * 16, "$.variants[0].variant_id"),
            (document["variants"][0], "availability", "active", "$.variants[0].availability"),
            (document["variants"][0]["roles"]["arbiter"], "effort", "extreme", "$.variants[0].roles.arbiter.effort"),
            (document["order"], "repetitions", 0, "$.order.repetitions"),
            (document["limits"], "max_attempts", True, "$.limits.max_attempts"),
            (document["limits"], "max_cost_usd", "08.50", "$.limits.max_cost_usd"),
            (document["quality"], "delta", "1", "$.quality.delta"),
            (document["quality"], "followup_window_days", -1, "$.quality.followup_window_days"),
            (document["analysis"], "confidence", "0", "$.analysis.confidence"),
            (document["analysis"], "confidence", "1", "$.analysis.confidence"),
            (document["analysis"], "r_max", "1", "$.analysis.r_max"),
        ):
            original = target[field]
            target[field] = value
            with self.subTest(path=path, value=value):
                self.assert_invalid(document, path)
            target[field] = original

    def test_configuration_hash_canonicalizes_every_field_except_approval(self) -> None:
        configuration_hash = self.manifest_tools().configuration_hash
        document = self.manifest(comparison=True)
        projected = {key: value for key, value in document.items() if key != "approval"}
        canonical = json.dumps(projected, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        digest = hashlib.sha256(canonical).hexdigest()
        self.assertEqual(configuration_hash(document), digest)
        self.assertEqual(configuration_hash(dict(reversed(list(document.items())))), digest)
        self.assertEqual(configuration_hash({**document, "approval": "reviews/approval.json"}), digest)
        for target, field, value in (
            (document, "owner", "Another owner"),
            (document, "execution_enabled", False),
            (document["limits"], "max_attempts", 9),
            (document["sources"], "instructions_digest", "c" * 64),
            (document["sources"], "source_revision", "d" * 40),
            (document["tasks"][0], "case_digest", "e" * 64),
            (document["variants"][0]["switches"], "prompt_args", ["--repair-policy", "bounded-local"]),
            (document["variants"][0]["switches"], "env", {"ORCHESTRAIL_SCOPED_VERIFICATION": "off"}),
        ):
            original = target[field]
            target[field] = value
            with self.subTest(field=field):
                self.assertNotEqual(configuration_hash(document), digest)
            target[field] = original

    def test_shipped_claude_declaration_matches_the_adapter_contract(self) -> None:
        path = ROOT / "tests" / "golden" / "adapters" / "claude.json"
        self.assertTrue(path.is_file(), "The shipped Claude declaration has not been supplied")
        declaration = {
            "schema_version": 1,
            "adapter": "claude",
            "executable": "claude",
            "verified_cli_version": "2.1.323",
            "version_argv": ["--version"],
            "argv": [
                "-p", "{prompt}", "--model", "{model}", "--effort", "{effort}", "--output-format", "json",
                "--max-budget-usd", "{max_cost_usd_per_attempt}", "--permission-mode", "{permission_mode}",
                "--allowedTools", "{allowed_tools}", "--disallowedTools", "{disallowed_tools}",
                "--no-session-persistence",
            ],
            "alias_names": ["fable", "haiku", "opus", "sonnet"],
            "effort_values": ["low", "medium", "high", "xhigh", "max"],
            "per_attempt_cost_cap": "unverified",
            "instruction_paths": list(self.INSTRUCTION_PATHS),
            "env_passthrough": [],
            "result": {"format": "json", "cost_usd": None, "model": None, "calls": None},
        }
        self.assertEqual(self.cases.read_json(path), declaration)
        self.assertEqual(self.manifest_tools().load_adapter(path), declaration)

    def test_adapter_declaration_rejects_invalid_fields_at_their_paths(self) -> None:
        load_adapter = self.manifest_tools().load_adapter
        original = self.cases.read_json(ROOT / "tests" / "golden" / "adapters" / "claude.json")
        path = self.scratch / "claude.json"
        for field, value, error_path in (
            ("schema_version", 2, "$.schema_version"),
            ("executable", 4, "$.executable"),
            ("argv", ["{undeclared}"], "$.argv[0]"),
            ("per_attempt_cost_cap", "claimed", "$.per_attempt_cost_cap"),
            ("result", {**original["result"], "cost_usd": False}, "$.result.cost_usd"),
            ("unexpected", True, "$.unexpected"),
        ):
            with self.subTest(field=field):
                path.write_bytes(self.cases.canonical_json({**original, field: value}))
                with self.assertRaisesRegex(ValueError, re.escape(error_path)):
                    load_adapter(path)

    def current(
        self, document: dict[str, Any], *, environment: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        output, stderr = self.validate(document, 0, current=True, environment=environment)
        self.assertIs(output["valid"], True, output)
        self.assertIs(output["runnable"], True, output)
        self.assertEqual(output["missing"], [], output)
        self.assertEqual(output["errors"], [], stderr)
        self.assertEqual(set(output), {
            "valid", "runnable", "missing", "errors", "source_revision", "instructions_digest", "case_digests",
        })
        self.assertRegex(output.get("source_revision", ""), r"^[0-9a-f]{40}$")
        self.assertRegex(output.get("instructions_digest", ""), r"^[0-9a-f]{64}$")
        return output

    def expected_instructions(self, contributions: dict[str, str]) -> str:
        lines = (
            contributions.get(entry, f"absent  {entry}\n")
            for entry in self.INSTRUCTION_PATHS
        )
        return hashlib.sha256("".join(lines).encode("utf-8")).hexdigest()

    def test_print_current_uses_literal_absence_home_and_xdg_precedence(self) -> None:
        document = self.manifest(comparison=True)
        document["tasks"].append(self.task("composite", "spec-run"))
        current_case_digests = [task["case_digest"] for task in document["tasks"]]
        document["tasks"][1]["case_digest"] = "f" * 64
        first = self.current(document)
        with patch.dict(os.environ, self.environment, clear=True):
            head = self.cases.run_command(["git", "rev-parse", "HEAD"], cwd=ROOT)
        self.assertEqual(head.returncode, 0, head.stderr)
        self.assertEqual(first["source_revision"], head.stdout.strip())
        self.assertEqual(sorted(first["case_digests"].values()), sorted(current_case_digests))
        self.assertEqual(first["instructions_digest"], self.expected_instructions({}))
        self.assertEqual(self.current(document), first)

        entry = self.INSTRUCTION_PATHS[3]
        default_policy = self.home / ".config" / "orchestrail" / "effort-policy.json"
        default_policy.parent.mkdir(parents=True)
        default_contents = b'{"effort":"high"}'
        default_policy.write_bytes(default_contents)
        default_digest = self.expected_instructions({entry: f"{hashlib.sha256(default_contents).hexdigest()}  {entry}\n"})
        self.assertNotEqual(default_digest, first["instructions_digest"])
        self.assertEqual(self.current(document)["instructions_digest"], default_digest)
        empty_xdg = {**self.environment, "XDG_CONFIG_HOME": ""}
        self.assertEqual(self.current(document, environment=empty_xdg)["instructions_digest"], default_digest)

        alternate = self.scratch / "other-config"
        alternate_policy = alternate / "orchestrail" / "effort-policy.json"
        alternate_policy.parent.mkdir(parents=True)
        alternate_contents = b'{"effort":"low"}'
        alternate_policy.write_bytes(alternate_contents)
        alternate_digest = self.expected_instructions({
            entry: f"{hashlib.sha256(alternate_contents).hexdigest()}  {entry}\n",
        })
        environment = {**self.environment, "XDG_CONFIG_HOME": str(alternate)}
        default_policy.write_bytes(b"Invalid and outside the selected configuration directory")
        self.assertEqual(self.current(document, environment=environment)["instructions_digest"], alternate_digest)

    def test_print_current_hashes_instruction_files_and_visible_skill_tree_in_declared_order(self) -> None:
        document = self.manifest()
        notes, settings, skills = self.INSTRUCTION_PATHS[:3]
        claude = self.home / ".claude"
        visible = claude / "skills" / "workflow"
        visible.mkdir(parents=True)
        notes_bytes = b"Local instructions\n"
        settings_bytes = b'{"local":"setting"}'
        (claude / "CLAUDE.md").write_bytes(notes_bytes)
        (claude / "settings.json").write_bytes(settings_bytes)
        (visible / "SKILL.md").write_bytes(b"Visible skill\n")
        (visible / ".draft").write_bytes(b"Ignored draft\n")
        ignored_dir = claude / "skills" / ".private"
        ignored_dir.mkdir()
        (ignored_dir / "rejected.md").write_bytes(b"Ignored directory\n")
        (claude / "skills" / "about.md").write_bytes(b"Skill collection\n")
        files = (("about.md", b"Skill collection\n"), ("workflow/SKILL.md", b"Visible skill\n"))
        tree_input = "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in files)
        expected = self.expected_instructions({
            notes: f"{hashlib.sha256(notes_bytes).hexdigest()}  {notes}\n",
            settings: f"{hashlib.sha256(settings_bytes).hexdigest()}  {settings}\n",
            skills: f"{hashlib.sha256(tree_input.encode('utf-8')).hexdigest()}  {skills}/\n",
        })
        self.assertEqual(self.current(document)["instructions_digest"], expected)
        (visible / ".draft").write_bytes(b"A different ignored draft\n")
        self.assertEqual(self.current(document)["instructions_digest"], expected)

    def test_policy_bytes_change_both_digests_but_absolute_roots_do_not(self) -> None:
        document = self.manifest()
        policy_contents = {
            "effort-policy.json": b'{"effort":"high"}',
            "repair-policy.json": b'{"repairs":1}',
        }
        environments = []
        policies = []
        for index in range(2):
            home = self.scratch / f"home-{index}"
            xdg = self.scratch / f"config-{index}"
            policy_dir = xdg / "orchestrail"
            home.mkdir()
            policy_dir.mkdir(parents=True)
            for name, content in policy_contents.items():
                (policy_dir / name).write_bytes(content)
            environments.append({**self.environment, "HOME": str(home), "XDG_CONFIG_HOME": str(xdg)})
            policies.append(policy_dir / "repair-policy.json")

        configuration_hash = self.manifest_tools().configuration_hash
        instructions = [self.current(document, environment=env)["instructions_digest"] for env in environments]
        self.assertEqual(instructions[0], instructions[1])
        document["sources"]["instructions_digest"] = instructions[0]
        first = configuration_hash(document)
        document["sources"]["instructions_digest"] = instructions[1]
        self.assertEqual(configuration_hash(document), first)
        policies[1].write_bytes(b'{"repairs":2}')
        changed = self.current(document, environment=environments[1])["instructions_digest"]
        self.assertNotEqual(changed, instructions[0])
        document["sources"]["instructions_digest"] = changed
        self.assertNotEqual(configuration_hash(document), first)

    def test_print_current_rejects_present_invalid_owner_policy_instead_of_absence(self) -> None:
        document = self.manifest()
        entry = self.INSTRUCTION_PATHS[4]
        policy = self.home / ".config" / "orchestrail" / "repair-policy.json"
        policy.parent.mkdir(parents=True)
        for kind, contents in (
            ("directory", None), ("unreadable", b'{"repairs":1}'), ("malformed", b"{"),
            ("duplicate", b'{"repairs":1,"repairs":2}'), ("multiple-documents", b"{} {}"),
            ("non-integer", b'{"repairs":1.5}'),
        ):
            with self.subTest(kind=kind):
                refuse_read = None
                if kind == "directory":
                    policy.mkdir()
                else:
                    policy.write_bytes(contents)
                    if kind == "unreadable":
                        policy.chmod(0)
                        # Privileged processes can read mode-zero files. Simulate the denied read there.
                        if os.access(policy, os.R_OK):
                            refuse_read = policy
                try:
                    output, stderr = self.validate(document, 2, current=True, refuse_read=refuse_read)
                    diagnostic = json.dumps(output, ensure_ascii=False) + "\n" + stderr
                    self.assertIn("policy-file-invalid", diagnostic)
                    self.assertIn(entry, diagnostic)
                    self.assertIsNone(output.get("instructions_digest"), output)
                finally:
                    if kind == "directory":
                        policy.rmdir()
                    else:
                        policy.unlink()

    def approval_environment(self) -> dict[str, str]:
        (self.bin / "python3").symlink_to(sys.executable)
        if dirname := shutil.which("dirname"):
            (self.bin / "dirname").symlink_to(dirname)
        shutil.copy2(ROOT / "tests" / "golden" / "doubles" / "claude", self.bin / "claude")
        temporary = self.scratch / "tmp"
        temporary.mkdir()
        return {
            **self.environment,
            "TMPDIR": str(temporary),
            "XDG_CONFIG_HOME": str(self.scratch / "config"),
        }

    def approval_hash(self, document: dict[str, Any]) -> str:
        configuration = {name: value for name, value in document.items() if name != "approval"}
        return hashlib.sha256(self.cases.canonical_json(configuration)).hexdigest()

    def approval_record(self, document: dict[str, Any]) -> dict[str, Any]:
        digest = self.approval_hash(document)
        return {
            "schema_version": 1,
            "approval_id": "8c8e8cf5-0c1a-40db-af66-47defb807356",
            "experiment_id": document["experiment_id"],
            "config_sha256": digest,
            "approved_by": "Fixture Owner",
            "approved_at": "2026-01-01T00:00:00.000Z",
            "scope": {"max_attempts": 8, "max_cost_usd": "8.50"},
            "confirmation": digest[:12],
        }

    def approval_arguments(self, path: Path) -> list[str]:
        return ["approve", "--manifest", str(self.manifest_path), "--approved-by", "Fixture Owner", "--out", str(path)]

    def approval_invocation(self, arguments: list[str], *, unreadable: Path | None = None) -> list[str]:
        argv = [sys.executable, "-I"]
        if unreadable is not None and os.access(unreadable, os.R_OK):
            # Keep the denied read reproducible when the test process can bypass file permissions.
            simulate_denied_read = dedent("""\
                import builtins
                import io
                import os
                import runpy
                import sys

                blocked = sys.argv[1]

                def checked_open(original):
                    def open_file(path, *args, **kwargs):
                        if not isinstance(path, int) and os.fsdecode(path) == blocked:
                            raise PermissionError(13, "Permission denied", blocked)
                        return original(path, *args, **kwargs)
                    return open_file

                builtins.open = checked_open(builtins.open)
                io.open = checked_open(io.open)
                os.open = checked_open(os.open)
                sys.argv = sys.argv[2:]
                runpy.run_path(sys.argv[0], run_name="__main__")
            """)
            argv.extend(("-c", simulate_denied_read, str(unreadable)))
        return [*argv, str(self.dispatcher), *arguments]

    def approve_in_terminal(
        self, arguments: list[str], environment: dict[str, str], digest: str, reply: str,
    ) -> tuple[int, str]:
        argv = self.approval_invocation(arguments)
        master, slave = pty.openpty()
        with os.fdopen(master, "rb+", buffering=0) as terminal, os.fdopen(slave, "rb+", buffering=0) as child:
            with subprocess.Popen(argv, cwd=self.scratch, env=environment, stdin=child, stdout=child, stderr=child) as process:
                child.close()
                output = bytearray()
                sent = False
                deadline = time.monotonic() + 15
                try:
                    while select.select([terminal], [], [], max(0, deadline - time.monotonic()))[0]:
                        try:
                            chunk = terminal.read(4096)
                        except OSError as error:
                            if error.errno != errno.EIO:
                                raise
                            break
                        if not chunk:
                            break
                        output.extend(chunk)
                        if not sent and digest.encode("ascii") in output:
                            terminal.write(reply.encode("ascii") + b"\n")
                            sent = True
                    else:
                        self.fail(f"Approval terminal timed out: {output.decode(errors='replace')}")
                    code = process.wait(timeout=15)
                finally:
                    if process.poll() is None:
                        process.kill()
        return code, output.decode("utf-8", errors="replace")

    def assert_run_refused(
        self, environment: dict[str, str], code: int, *, manifest: bool = True,
        reason: str | None = None, unreadable: Path | None = None, entry: str | None = None,
    ) -> None:
        artifact_root = self.scratch / "artifacts"
        arguments = ["run", "--artifact-root", str(artifact_root)]
        if manifest:
            arguments.extend(("--manifest", str(self.manifest_path)))
        before = set(self.scratch.rglob("*"))
        result = subprocess.run(
            self.approval_invocation(arguments, unreadable=unreadable),
            cwd=self.scratch, env=environment, capture_output=True, text=True, timeout=15, check=False,
        )
        diagnostic = result.stdout + result.stderr
        self.assertEqual(result.returncode, code, diagnostic)
        record = self.cases.loads_json(result.stdout)
        self.assertIsInstance(record, dict, diagnostic)
        if reason is not None:
            self.assertIn(reason, diagnostic)
        if entry is not None:
            self.assertIn(entry, diagnostic)
            self.assertNotIn("instructions_digest", record, diagnostic)
        self.assertFalse(artifact_root.exists())
        self.assertFalse((self.bin / "calls.jsonl").exists(), "The runner called the recording adapter")
        self.assertEqual(set(self.scratch.rglob("*")), before, "Refusal created files or directories")

    def test_approve_records_the_exact_configuration_and_scope(self) -> None:
        environment = self.approval_environment()
        document = self.manifest()
        document["approval"] = "approval.json"
        output_path = self.scratch / "fixture approvals" / "approved configuration.json"
        output_path.parent.mkdir()
        self.manifest_path.write_bytes(self.cases.canonical_json(document))
        digest = self.approval_hash(document)
        started = datetime.now(timezone.utc)

        code, terminal = self.approve_in_terminal(
            self.approval_arguments(output_path), environment, digest, digest[:12],
        )
        finished = datetime.now(timezone.utc)

        self.assertEqual(code, 0, terminal)
        self.assertIn(digest, terminal)
        raw = output_path.read_bytes()
        record = self.cases.loads_json(raw.decode("utf-8"))
        self.assertEqual(raw, self.cases.canonical_json(record))
        self.assertEqual(set(record), {
            "schema_version", "approval_id", "experiment_id", "config_sha256",
            "approved_by", "approved_at", "scope", "confirmation",
        })
        self.assertIs(type(record["schema_version"]), int)
        self.assertEqual(record["schema_version"], 1)
        approval_id = UUID(record["approval_id"])
        self.assertEqual(approval_id.version, 4)
        self.assertEqual(str(approval_id), record["approval_id"])
        self.assertEqual(record["experiment_id"], document["experiment_id"])
        self.assertEqual(record["config_sha256"], digest)
        self.assertEqual(record["approved_by"], "Fixture Owner")
        stamp = record["approved_at"]
        self.assertRegex(stamp, r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$")
        self.assertLessEqual(started.isoformat(timespec="milliseconds").replace("+00:00", "Z"), stamp)
        self.assertLessEqual(stamp, finished.isoformat(timespec="milliseconds").replace("+00:00", "Z"))
        self.assertEqual(record["scope"], {"max_attempts": 8, "max_cost_usd": "8.50"})
        self.assertIs(type(record["scope"]["max_attempts"]), int)
        self.assertEqual(record["confirmation"], digest[:12])
        self.assertFalse((self.scratch / document["approval"]).exists())
        self.assertFalse((self.bin / "calls.jsonl").exists())

    def test_approve_requires_the_exact_twelve_character_reply(self) -> None:
        environment = self.approval_environment()
        document = self.manifest()
        self.manifest_path.write_bytes(self.cases.canonical_json(document))
        digest = self.approval_hash(document)
        output_path = self.scratch / "approval.json"
        wrong_prefix = ("0" if digest[0] != "0" else "1") + digest[1:12]

        for reply in (wrong_prefix, digest[:11], digest[:13]):
            with self.subTest(reply=reply):
                code, terminal = self.approve_in_terminal(self.approval_arguments(output_path), environment, digest, reply)
                self.assertEqual(code, 4, terminal)
                self.assertIn(digest, terminal)
                self.assertFalse(output_path.exists())

    def test_approve_requires_a_terminal_on_both_standard_streams(self) -> None:
        environment = self.approval_environment()
        document = self.manifest()
        self.manifest_path.write_bytes(self.cases.canonical_json(document))
        output_path = self.scratch / "approval.json"
        argv = self.approval_invocation(self.approval_arguments(output_path))
        reply = self.approval_hash(document)[:12] + "\n"

        for terminal_input, terminal_output in ((False, True), (True, False), (False, False)):
            with self.subTest(terminal_input=terminal_input, terminal_output=terminal_output):
                master, slave = pty.openpty()
                with os.fdopen(master, "wb", buffering=0) as terminal, os.fdopen(slave, "rb+", buffering=0) as child:
                    if terminal_input:
                        terminal.write(reply.encode("ascii"))
                    result = subprocess.run(
                        argv, cwd=self.scratch, env=environment, text=True, timeout=15, check=False,
                        stdin=child if terminal_input else None, input=None if terminal_input else reply,
                        stdout=child if terminal_output else subprocess.PIPE, stderr=subprocess.PIPE,
                    )
                self.assertEqual(result.returncode, 4, result.stderr)
                self.assertFalse(output_path.exists())

    def test_approve_cannot_write_into_the_expected_result_store(self) -> None:
        environment = self.approval_environment()
        document = self.manifest()
        self.manifest_path.write_bytes(self.cases.canonical_json(document))
        digest = self.approval_hash(document)
        source = self.scratch / "evaluator"
        scripts = source / "scripts"
        scripts.mkdir(parents=True)
        for script in (ROOT / "scripts").glob("golden*.py"):
            shutil.copy2(script, scripts / script.name)
        self.dispatcher = scripts / self.dispatcher.name
        golden = source / "tests" / "golden"
        golden.mkdir(parents=True)
        (golden / "cases").symlink_to(CASES, target_is_directory=True)
        shutil.copytree(ROOT / "tests" / "golden" / "adapters", golden / "adapters")
        pair = Path("tests", "expected", "flat", "pipeline")
        reviewed = source / pair
        shutil.copytree(ROOT / pair, reviewed)
        files = {path.name: path.read_bytes() for path in reviewed.iterdir()}

        for name in ("review.json", "unexpected.json"):
            with self.subTest(name=name):
                code, terminal = self.approve_in_terminal(
                    self.approval_arguments(reviewed / name), environment, digest, digest[:12],
                )
                self.assertNotEqual(code, 0, terminal)
                self.assertIn("expected-result store", terminal)
                self.assertEqual({path.name: path.read_bytes() for path in reviewed.iterdir()}, files)

    def test_run_rejects_edited_limits_after_terminal_approval(self) -> None:
        environment = self.approval_environment()
        document = self.manifest()
        document["approval"] = "approval.json"
        self.manifest_path.write_bytes(self.cases.canonical_json(document))
        digest = self.approval_hash(document)
        approval = self.scratch / document["approval"]
        code, terminal = self.approve_in_terminal(self.approval_arguments(approval), environment, digest, digest[:12])
        self.assertEqual(code, 0, terminal)

        for limit, replacement in (("max_attempts", 9), ("max_cost_usd", "8.51")):
            with self.subTest(limit=limit):
                edited = {**document, "limits": {**document["limits"], limit: replacement}}
                self.manifest_path.write_bytes(self.cases.canonical_json(edited))
                self.assert_run_refused(environment, 4, reason="approval-mismatch")

    def test_run_refuses_missing_unrunnable_and_disabled_manifests(self) -> None:
        environment = self.approval_environment()
        ready = self.manifest()
        ready["approval"] = "approval.json"
        disabled = {**ready, "execution_enabled": False}
        approval = self.scratch / ready["approval"]
        unset = {**ready, "limits": {**ready["limits"], "max_attempts": None}}

        for state, document in (("missing", None), ("unrunnable", unset), ("disabled", disabled)):
            with self.subTest(state=state):
                if document is not None:
                    self.manifest_path.write_bytes(self.cases.canonical_json(document))
                    approval.write_bytes(self.cases.canonical_json(self.approval_record(document)))
                self.assert_run_refused(environment, 4, manifest=document is not None)

    def test_run_refuses_missing_unreadable_and_invalid_approval_records(self) -> None:
        environment = self.approval_environment()
        document = self.manifest()
        self.manifest_path.write_bytes(self.cases.canonical_json(document))
        with self.subTest(approval="null"):
            self.assert_run_refused(environment, 4)

        document["approval"] = "approval.json"
        self.manifest_path.write_bytes(self.cases.canonical_json(document))
        approval = self.scratch / document["approval"]
        record = self.approval_record(document)
        valid = self.cases.canonical_json(record)
        malformed_scope = self.cases.canonical_json({**record, "scope": {"max_attempts": True, "max_cost_usd": "8.50"}})
        for state, content in (
            ("missing", None), ("unreadable", valid), ("malformed", b"{"),
            ("duplicate key", b'{"schema_version":1,' + valid[1:]), ("invalid scope", malformed_scope),
        ):
            with self.subTest(approval=state):
                unreadable = None
                if content is not None:
                    approval.write_bytes(content)
                    if state == "unreadable":
                        approval.chmod(0)
                        unreadable = approval
                try:
                    self.assert_run_refused(environment, 4, unreadable=unreadable)
                finally:
                    approval.unlink(missing_ok=True)

    def test_run_rejects_an_invalid_manifest_before_authorizing(self) -> None:
        environment = self.approval_environment()
        self.manifest_path.write_bytes(b'{"schema_version":1,"schema_version":1}')

        self.assert_run_refused(environment, 2, reason="invalid-manifest")

    def test_invalid_owner_policy_fails_manifest_inspection_and_run_before_authorization(self) -> None:
        environment = self.approval_environment()
        document = self.manifest()
        policy = Path(environment["XDG_CONFIG_HOME"]) / "orchestrail" / "effort-policy.json"
        policy.parent.mkdir(parents=True)
        entry = self.INSTRUCTION_PATHS[3]

        for state, content in (
            ("directory", None), ("unreadable", b'{"effort":"high"}'), ("malformed", b"{"),
            ("duplicate key", b'{"effort":"low","effort":"high"}'),
        ):
            with self.subTest(policy=state):
                unreadable = None
                if content is None:
                    policy.mkdir()
                else:
                    policy.write_bytes(content)
                    if state == "unreadable":
                        policy.chmod(0)
                        unreadable = policy
                try:
                    output, stderr = self.validate(document, 2, current=True, environment=environment, refuse_read=unreadable)
                    diagnostic = self.cases.canonical_json(output).decode("utf-8") + stderr
                    self.assertIn("policy-file-invalid", diagnostic)
                    self.assertIn(entry, diagnostic)
                    self.assertNotIn("instructions_digest", output)
                    self.assertFalse((self.bin / "calls.jsonl").exists())
                    self.assert_run_refused(environment, 2, reason="policy-file-invalid", unreadable=unreadable, entry=entry)
                finally:
                    if content is None:
                        policy.rmdir()
                    else:
                        policy.unlink()

    def test_run_wrapper_refuses_a_missing_manifest(self) -> None:
        environment = self.approval_environment()
        wrapper = ROOT / "tests" / "run-golden.sh"
        bash = shutil.which("bash")
        result = subprocess.run(
            [bash, str(wrapper), "flat", "spec-run"],
            cwd=self.scratch, env=environment, capture_output=True, text=True, timeout=15, check=False,
        )

        self.assertEqual(result.returncode, 4, result.stdout + result.stderr)
        self.assertFalse((self.bin / "calls.jsonl").exists())

    def test_run_wrapper_forwards_arguments_and_preserves_the_evaluator_exit_code(self) -> None:
        environment = self.approval_environment()
        wrapper = ROOT / "tests" / "run-golden.sh"
        self.assertTrue(wrapper.is_file(), f"Missing wrapper: {wrapper.name}")
        source = self.scratch / "checkout with spaces"
        scripts = source / "scripts"
        scripts.mkdir(parents=True)
        wrapper_copy = source / "tests" / wrapper.name
        wrapper_copy.parent.mkdir()
        shutil.copy2(wrapper, wrapper_copy)
        (scripts / "golden-eval.py").write_text(dedent("""\
            import json
            import os
            import sys

            print(json.dumps({"argv": sys.argv[1:], "cwd": os.getcwd(), "isolated": sys.flags.isolated}))
            raise SystemExit(8)
        """), encoding="utf-8")
        options = ["--manifest", str(self.scratch / "fixture manifest.json"), "--dry-run"]
        bash = shutil.which("bash")

        syntax = subprocess.run(
            [bash, "-n", str(wrapper_copy)], cwd=self.scratch, env=environment,
            capture_output=True, text=True, timeout=15, check=False,
        )
        result = subprocess.run(
            [bash, str(wrapper_copy), "flat", "spec-run", *options],
            cwd=self.scratch, env=environment, capture_output=True, text=True, timeout=15, check=False,
        )

        self.assertEqual(syntax.returncode, 0, syntax.stderr)
        self.assertEqual(result.returncode, 8, result.stdout + result.stderr)
        self.assertEqual(self.cases.loads_json(result.stdout), {
            "argv": ["run", "--case", "flat", "--workflow", "spec-run", *options],
            "cwd": str(source),
            "isolated": 1,
        })

    def test_approval_result_matches_publication_when_interrupted(self) -> None:
        import io
        import runpy

        class Terminal(io.StringIO):
            def isatty(self) -> bool:
                return True

        environment = self.approval_environment()
        document = self.manifest()
        output = self.scratch / "approval.json"
        self.manifest_path.write_bytes(self.cases.canonical_json(document))
        digest = self.approval_hash(document)
        previous = self.approval_record(document)
        previous_bytes = self.cases.canonical_json(previous)
        evaluator = runpy.run_path(str(self.dispatcher))
        replace = os.replace

        for published in (False, True):
            with self.subTest(publication_finished=published):
                output.write_bytes(previous_bytes)
                before = set(self.scratch.iterdir())
                terminal_in = Terminal(digest[:12] + "\n")
                terminal_out = Terminal()
                diagnostics = io.StringIO()

                def interrupted_replace(source: Path, target: Path) -> None:
                    self.assertEqual(Path(target), output)
                    if published:
                        replace(source, target)
                    raise KeyboardInterrupt

                with (
                    patch.dict(os.environ, environment, clear=True),
                    patch.object(sys, "path", list(sys.path)),
                    patch.object(sys, "stdin", terminal_in),
                    patch.object(sys, "stdout", terminal_out),
                    patch.object(sys, "stderr", diagnostics),
                    patch.object(os, "replace", interrupted_replace),
                ):
                    code = evaluator["main"](self.approval_arguments(output))

                self.assertEqual(set(self.scratch.iterdir()), before)
                result = self.cases.loads_json(terminal_out.getvalue())
                if not published:
                    self.assertEqual(code, 4, diagnostics.getvalue())
                    self.assertEqual(result["reason"], "approval-refused")
                    self.assertEqual(output.read_bytes(), previous_bytes)
                else:
                    saved = self.cases.loads_json(output.read_text(encoding="utf-8"))
                    self.assertNotEqual(saved["approval_id"], previous["approval_id"])
                    self.assertEqual(UUID(saved["approval_id"]).version, 4)
                    self.assertEqual(saved["config_sha256"], digest)
                    self.assertEqual(saved["confirmation"], digest[:12])
                    self.assertEqual(saved["scope"], previous["scope"])
                    self.assertEqual(code, 0, diagnostics.getvalue())
                    self.assertEqual(result, saved)

    def test_approval_output_preserves_declared_owner_policy_files(self) -> None:
        environment = self.approval_environment()
        document = self.manifest()
        self.manifest_path.write_bytes(self.cases.canonical_json(document))
        digest = self.approval_hash(document)
        default_environment = {name: value for name, value in environment.items() if name != "XDG_CONFIG_HOME"}
        existing_policy = b'{"effort": "high"}\n'

        for config, child_environment in (
            (Path(environment["XDG_CONFIG_HOME"]), environment),
            (self.home / ".config", default_environment),
        ):
            owner_dir = config / "orchestrail"
            owner_dir.mkdir(parents=True)
            for name, original in (("effort-policy.json", existing_policy), ("repair-policy.json", None)):
                output = owner_dir / name
                with self.subTest(config=config, policy=name):
                    if original is not None:
                        output.write_bytes(original)

                    code, terminal = self.approve_in_terminal(
                        self.approval_arguments(output), child_environment, digest, digest[:12],
                    )

                    if original is None:
                        self.assertFalse(output.exists(), terminal)
                    else:
                        self.assertEqual(output.read_bytes(), original, terminal)
                    self.assertNotEqual(code, 0, terminal)

            standalone = owner_dir / "fixture-approval.json"
            code, terminal = self.approve_in_terminal(
                self.approval_arguments(standalone), child_environment, digest, digest[:12],
            )
            self.assertEqual(code, 0, terminal)
            self.assertEqual(
                self.cases.loads_json(standalone.read_text(encoding="utf-8"))["config_sha256"], digest,
            )


    def preflight_checkout(self) -> None:
        self.checkout = self.scratch / "source"
        scripts = self.checkout / "scripts"
        scripts.mkdir(parents=True)
        for script in (ROOT / "scripts").glob("golden*.py"):
            shutil.copy2(script, scripts / script.name)
        catalog = self.checkout / "tests" / "golden"
        shutil.copytree(CASES, catalog / "cases", ignore=shutil.ignore_patterns(".git", "__pycache__"))
        shutil.copytree(ROOT / "tests" / "golden" / "adapters", catalog / "adapters")
        self.dispatcher = scripts / "golden-eval.py"
        self.source_marker = self.checkout / "source.txt"
        self.source_marker.write_text("Committed source content\n", encoding="utf-8")
        self.temporary = self.scratch / "tmp"
        self.temporary.mkdir()
        self.artifacts = self.scratch / "artifacts"
        self.environment.update(TMPDIR=str(self.temporary), XDG_CONFIG_HOME=str(self.scratch / "config"))

        self.preflight_git("init", "--initial-branch=main")
        self.preflight_git("add", "--force", "--all")
        self.preflight_git(
            "-c", "user.name=Fixture Author", "-c", "user.email=fixture@example.invalid",
            "-c", "core.hooksPath=" + os.devnull, "commit", "-m", "Commit fixture source",
        )
        self.assertEqual(self.preflight_git("status", "--porcelain"), "")

        self.write_preflight_python()
        shutil.copy2(ROOT / "tests" / "golden" / "doubles" / "claude", self.bin / "adapter-recorder")
        self.write_preflight_adapter("2.1.323 (Fixture adapter)")

    def preflight_git(self, *arguments: str) -> str:
        with patch.dict(os.environ, self.environment, clear=True):
            result = self.cases.run_command(["git", *arguments], cwd=self.checkout)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def write_preflight_python(self, *, site_packages: bool = True) -> None:
        # Preserve the interpreter's absolute venv path after looking up python3 on the child PATH.
        invocation = [sys.executable, "-I", "-B"]
        if not site_packages:
            invocation.append("-S")
        interpreter = self.bin / "python3"
        interpreter.write_text(f'#!/bin/sh\nexec {shlex.join(invocation)} "$@"\n', encoding="utf-8")
        interpreter.chmod(0o700)

    def write_preflight_adapter(self, version: str) -> None:
        executable = self.bin / "claude"
        recorder = shlex.quote(str(self.bin / "adapter-recorder"))
        executable.write_text(dedent(f"""\
            #!/bin/sh
            if [ "$#" -eq 1 ] && [ "$1" = --version ]; then
                printf '%s\\n' {shlex.quote(version)}
                exit 0
            fi
            exec {recorder} "$@"
        """), encoding="utf-8")
        executable.chmod(0o700)

    def preflight_pins(
        self, document: dict[str, Any], *, environment: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        self.manifest_path.write_bytes(self.cases.canonical_json(document))
        # Keep the checkout's bytecode cache cold until the run under test.
        result = subprocess.run(
            [sys.executable, "-I", "-B", str(self.dispatcher), "validate-manifest", "--print-current",
             "--manifest", str(self.manifest_path)],
            cwd=self.scratch, env=self.environment if environment is None else environment,
            capture_output=True, text=True, timeout=15, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        current = self.cases.loads_json(result.stdout)
        self.assertTrue(current["runnable"], current)
        sources = {name: current[name] for name in ("source_revision", "instructions_digest")}
        tasks = [
            {**task, "case_digest": current["case_digests"][task["task_id"]]}
            for task in document["tasks"]
        ]
        return {**document, "sources": sources, "tasks": tasks, "approval": "fixture-approval.json"}

    def write_preflight_approval(self, document: dict[str, Any]) -> None:
        self.manifest_path.write_bytes(self.cases.canonical_json(document))
        record = self.approval_record(document)
        record["scope"] = {key: document["limits"][key] for key in ("max_attempts", "max_cost_usd")}
        (self.scratch / document["approval"]).write_bytes(self.cases.canonical_json(record))

    def preflight_run(
        self, *, dry_run: bool = False, environment: dict[str, str] | None = None,
        artifact_root: Path | None = None, unreadable: Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        arguments = [
            "run", "--manifest", str(self.manifest_path),
            "--artifact-root", str(self.artifacts if artifact_root is None else artifact_root),
        ]
        if dry_run:
            arguments.append("--dry-run")
        return subprocess.run(
            self.approval_invocation(arguments, unreadable=unreadable),
            cwd=self.scratch, env=self.environment if environment is None else environment,
            capture_output=True, text=True, timeout=15, check=False,
        )

    def assert_preflight_refusal(
        self, result: subprocess.CompletedProcess[str], code: int, diagnostic: str,
    ) -> None:
        ledger = self.bin / "calls.jsonl"
        self.assertFalse(ledger.exists() and ledger.stat().st_size, "The runner launched the offline adapter")
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertRegex(result.stdout + result.stderr, diagnostic)
        self.assertIsInstance(self.cases.loads_json(result.stdout), dict)

    def preflight_files(self) -> dict[Path, tuple[int, int, str | bytes | None]]:
        files = {}
        for path in (self.scratch, *self.scratch.rglob("*")):
            metadata = path.lstat()
            content = None
            if path.is_symlink():
                content = os.readlink(path)
            elif path.is_file():
                content = path.read_bytes()
            files[path.relative_to(self.scratch)] = (metadata.st_mode, metadata.st_mtime_ns, content)
        return files

    def preflight_dry_plan(self) -> dict[str, Any]:
        before = self.preflight_files()
        result = self.preflight_run(dry_run=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        after = self.preflight_files()
        changed = sorted(path for path in before.keys() | after.keys() if before.get(path) != after.get(path))
        self.assertEqual(changed, [], "Dry-run changed the scratch filesystem")
        self.assertFalse(self.artifacts.exists())
        self.assertFalse((self.bin / "calls.jsonl").exists())
        report = self.cases.loads_json(result.stdout)
        self.assertIsInstance(report, dict)
        self.assertTrue(report["preflight"], report)
        return report["plan"]

    def preflight_comparison(self) -> dict[str, Any]:
        document = self.manifest(comparison=True)
        document["variants"] = [
            self.variant(strategy, availability)
            for strategy, availability in (
                ("A", "executable"), ("F", "executable"), ("C", "recorded"),
                ("D", "unavailable"), ("E", "manual"), ("B", "executable"),
            )
        ]
        document["tasks"].insert(0, self.task("bugfix", "bugfix"))
        return document

    def test_run_rejects_stale_source_case_and_instructions_pins(self) -> None:
        self.preflight_checkout()
        document = self.manifest()
        document["tasks"].append(self.task("bugfix", "bugfix"))
        pinned = self.preflight_pins(document)
        self.assertEqual(pinned["sources"]["source_revision"], self.preflight_git("rev-parse", "HEAD").strip())
        stale_case = {**pinned["tasks"][1], "case_digest": "0" * 64}
        cases = [
            ("source-pin", r"source[-_ ]revision", {"sources": {**pinned["sources"], "source_revision": "0" * 40}}),
            ("case-pin", r"case[-_ ]digest", {"tasks": [pinned["tasks"][0], stale_case]}),
            ("instructions-pin", r"instructions[-_ ]digest",
             {"sources": {**pinned["sources"], "instructions_digest": "0" * 64}}),
        ]
        for experiment_id, diagnostic, changes in cases:
            with self.subTest(pin=diagnostic):
                self.write_preflight_approval({**pinned, **changes, "experiment_id": experiment_id})
                self.assert_preflight_refusal(self.preflight_run(), 5, diagnostic)

    def test_run_rejects_a_dirty_tracked_source_tree(self) -> None:
        self.preflight_checkout()
        self.write_preflight_approval(self.preflight_pins(self.manifest()))
        self.source_marker.write_text("Changed tracked source content\n", encoding="utf-8")

        for staged in (False, True):
            with self.subTest(staged=staged):
                if staged:
                    self.preflight_git("add", self.source_marker.name)
                self.assert_preflight_refusal(self.preflight_run(), 5, r"dirty|tracked tree")

    def accept_weaker_fixture_isolation(self, document: dict[str, Any]) -> dict[str, Any]:
        document["environment"]["accepted_weaker_isolation"] = {
            "hidden_material": True,
            "network": True,
            "reason": "The offline adapter fixture uses the approved weaker boundaries.",
        }
        return document

    def test_run_checks_only_the_first_adapter_version_token(self) -> None:
        self.preflight_checkout()
        document = self.accept_weaker_fixture_isolation(self.manifest())
        self.write_preflight_approval(self.preflight_pins(document))
        for version in ("9.9.9 (Fixture adapter)", "2.1.32 2.1.323"):
            with self.subTest(version=version):
                self.write_preflight_adapter(version)
                self.assert_preflight_refusal(self.preflight_run(), 5, r"(?i)\b(?:version|verified_cli_version)\b")

    def test_run_rejects_reserved_workspace_locations(self) -> None:
        self.preflight_checkout()
        document = self.manifest()
        case_root = self.scratch / "external-cases"
        shutil.copytree(CASES / "flat", case_root / "flat", ignore=shutil.ignore_patterns(".git", "__pycache__"))
        document["tasks"][0]["cases_root"] = str(case_root)
        self.write_preflight_approval(self.preflight_pins(document))
        registry = Path(self.environment["XDG_CONFIG_HOME"]) / "orchestrail" / "projects"
        registry.parent.mkdir(parents=True)

        with self.subTest(location="registry"):
            registry.write_text(str(self.temporary) + "\n", encoding="utf-8")
            self.assert_preflight_refusal(self.preflight_run(), 5, "workspace-location")
        self.assertEqual(registry.read_text(encoding="utf-8"), str(self.temporary) + "\n")
        registry.unlink()

        with self.subTest(location="artifact root"):
            result = self.preflight_run(artifact_root=self.temporary.parent)
            self.assert_preflight_refusal(result, 5, "workspace-location")

        for parent in (self.checkout, case_root):
            with self.subTest(location=parent.name):
                temporary = parent / "scratch-temporary"
                temporary.mkdir()
                result = self.preflight_run(environment={**self.environment, "TMPDIR": str(temporary)})
                self.assert_preflight_refusal(result, 5, "workspace-location")

    def test_run_rejects_an_unreadable_workspace_registry(self) -> None:
        self.preflight_checkout()
        self.write_preflight_approval(self.preflight_pins(self.manifest()))
        registry = self.home / ".config" / "orchestrail" / "projects"
        registry.parent.mkdir(parents=True)
        registry.write_text(str(self.scratch / "unrelated-project") + "\n", encoding="utf-8")
        registry.chmod(0)
        try:
            result = self.preflight_run(
                environment={**self.environment, "XDG_CONFIG_HOME": ""}, unreadable=registry,
            )
            self.assert_preflight_refusal(result, 5, "workspace-location")
        finally:
            registry.chmod(0o600)

    def test_run_binds_policy_bytes_to_preflight_and_approval(self) -> None:
        self.preflight_checkout()
        document = self.manifest()
        policy = Path(self.environment["XDG_CONFIG_HOME"]) / "orchestrail" / "repair-policy.json"
        alternate_config = self.scratch / "other-config"
        alternate_policy = alternate_config / "orchestrail" / policy.name
        for path in (policy, alternate_policy):
            path.parent.mkdir(parents=True)
            path.write_bytes(b'{"repairs":1}')
        approved = self.preflight_pins(document)
        alternate = self.preflight_pins(
            document, environment={**self.environment, "XDG_CONFIG_HOME": str(alternate_config)},
        )
        self.assertEqual(approved["sources"]["instructions_digest"], alternate["sources"]["instructions_digest"])
        self.assertEqual(self.approval_hash(approved), self.approval_hash(alternate))
        self.write_preflight_approval(approved)

        policy.write_bytes(b'{"repairs":2}')
        stale = self.preflight_run()
        updated = self.preflight_pins(approved)
        self.assertNotEqual(updated["sources"]["instructions_digest"], approved["sources"]["instructions_digest"])
        self.assertNotEqual(self.approval_hash(updated), self.approval_hash(approved))
        self.manifest_path.write_bytes(self.cases.canonical_json(updated))
        self.assert_preflight_refusal(self.preflight_run(), 4, "approval-mismatch")
        self.assert_preflight_refusal(stale, 5, r"instructions[-_ ]digest")

    def test_run_rejects_an_alias_or_empty_model(self) -> None:
        self.preflight_checkout()
        for experiment_id, model in (("model-alias", "sonnet"), ("empty-model", "")):
            with self.subTest(model=model):
                document = self.manifest()
                document["experiment_id"] = experiment_id
                for role in document["variants"][0]["roles"].values():
                    role["model"] = model
                self.write_preflight_approval(self.preflight_pins(document))
                self.assert_preflight_refusal(self.preflight_run(), 5, r"model")

    def test_run_reports_missing_adapter_executable(self) -> None:
        self.preflight_checkout()
        document = self.accept_weaker_fixture_isolation(self.manifest())
        self.write_preflight_approval(self.preflight_pins(document))
        (self.bin / "claude").unlink()
        self.assert_preflight_refusal(self.preflight_run(), 3, r"claude")

    def test_run_reports_missing_pytest_on_the_child_path(self) -> None:
        self.preflight_checkout()
        document = self.accept_weaker_fixture_isolation(self.manifest())
        self.write_preflight_approval(self.preflight_pins(document))
        self.write_preflight_python(site_packages=False)
        self.assert_preflight_refusal(self.preflight_run(), 3, r"pytest")

    @requires_pytest
    def test_dry_run_plans_fixed_comparison_without_writing(self) -> None:
        self.preflight_checkout()
        document = self.preflight_pins(self.preflight_comparison())
        self.write_preflight_approval(document)
        (self.checkout / "untracked.txt").write_text("Untracked source content\n", encoding="utf-8")
        plan = self.preflight_dry_plan()

        self.assertEqual(plan["config_sha256"], self.approval_hash(document))
        self.assertEqual(
            [(unit["task_id"], unit["variant_id"], unit["repetition"]) for unit in plan["units"]],
            [(task["task_id"], variant, 1) for task in document["tasks"] for variant in ("A1", "F1", "C1", "B1")],
        )
        pins = {task["task_id"]: task["case_digest"] for task in document["tasks"]}
        for unit in plan["units"]:
            self.assertEqual(unit["case_digest"], pins[unit["task_id"]])
            self.assertEqual(unit["source_revision"], document["sources"]["source_revision"])
            if unit["variant_id"] == "C1":
                self.assertEqual(unit["source"], "recorded")

    @requires_pytest
    def test_dry_run_expands_adapter_arguments(self) -> None:
        self.preflight_checkout()
        document = self.manifest()
        task = document["tasks"][0]
        task["workflow"] = "spec-run"
        variant = document["variants"][0]
        variant["permission_mode"] = "dontAsk"
        document["limits"]["max_cost_usd_per_attempt"] = "0.5"
        prompt = self.cases.read_json(CASES / task["case"] / "case.json")["workflows"][task["workflow"]]["prompt"]

        for effort, allowed, disallowed, effort_argv, tool_argv in (
            ("high", ["Read", "Edit"], [], ["--effort", "high"], ["--allowedTools", "Read,Edit"]),
            ("session-default", [], ["WebSearch", "Bash"], [], ["--disallowedTools", "WebSearch,Bash"]),
        ):
            with self.subTest(effort=effort):
                variant.update(allowed_tools=allowed, disallowed_tools=disallowed)
                for role in variant["roles"].values():
                    role.update(model="test-model-1", effort=effort)
                self.write_preflight_approval(self.preflight_pins(document))

                plan = self.preflight_dry_plan()
                self.assertEqual(len(plan["units"]), 1)
                self.assertEqual(plan["units"][0]["argv"], [
                    "-p", prompt, "--model", "test-model-1", *effort_argv,
                    "--output-format", "json", "--max-budget-usd", "0.5",
                    "--permission-mode", "dontAsk", *tool_argv, "--no-session-persistence",
                ])

    @requires_pytest
    def test_dry_run_repeats_seeded_order_and_derives_attempt_keys(self) -> None:
        self.preflight_checkout()
        document = self.preflight_comparison()
        document["order"] = {"repetitions": 2, "method": "seeded-hash", "seed": 23}
        document["limits"]["max_attempts"] = 16
        document = self.preflight_pins(document)
        self.write_preflight_approval(document)

        first = self.preflight_dry_plan()
        self.assertEqual(first, self.preflight_dry_plan())
        digest = self.approval_hash(document)
        identities = [
            (task["task_id"], variant, repetition)
            for task in document["tasks"]
            for variant in ("A1", "B1", "C1", "F1")
            for repetition in (1, 2)
        ]
        expected_order = sorted(
            identities,
            key=lambda unit: hashlib.sha256(f"23:{unit[0]}:{unit[1]}:{unit[2]}".encode("ascii")).hexdigest(),
        )
        self.assertEqual(first["config_sha256"], digest)
        self.assertEqual(
            [(unit["task_id"], unit["variant_id"], unit["repetition"]) for unit in first["units"]],
            expected_order,
        )
        for unit, (task, variant, repetition) in zip(first["units"], expected_order, strict=True):
            unit_id = f"{task}.{variant}.r{repetition}"
            self.assertEqual(unit["unit_id"], unit_id)
            attempt_hash = hashlib.sha256(f"{digest}:{unit_id}:1".encode("ascii")).hexdigest()
            self.assertEqual(unit["attempt_key"], "a-" + attempt_hash[:16])


    def source_index_snapshot(self) -> tuple[bytes, int, int, int, int]:
        index = self.checkout / ".git" / "index"
        metadata = index.stat()
        return index.read_bytes(), metadata.st_mode, metadata.st_ino, metadata.st_mtime_ns, metadata.st_ctime_ns

    def assert_clean_source_preflight(self, result: subprocess.CompletedProcess[str]) -> None:
        if pytest is None:
            self.assert_preflight_refusal(result, 3, r"\bpytest\b")
            return
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.cases.loads_json(result.stdout)["preflight"]["tracked_tree"], "clean")

    def test_run_rejects_changes_hidden_by_source_index_flags(self) -> None:
        self.preflight_checkout()
        self.write_preflight_approval(self.preflight_pins(self.manifest()))
        original = self.source_marker.read_bytes()
        for flag, clear_flag, indicator in (
            ("--assume-unchanged", "--no-assume-unchanged", "h"),
            ("--skip-worktree", "--no-skip-worktree", "S"),
        ):
            with self.subTest(index_flag=flag):
                path = self.source_marker.name
                self.preflight_git("update-index", flag, "--", path)
                try:
                    self.assertEqual(self.preflight_git("ls-files", "-v", "--", path), f"{indicator} {path}\n")
                    index_before = self.source_index_snapshot()
                    clean_before = self.preflight_files()
                    self.assert_clean_source_preflight(self.preflight_run(dry_run=True))
                    self.assertEqual(self.source_index_snapshot(), index_before)
                    self.assertEqual(self.preflight_files(), clean_before)

                    self.source_marker.write_bytes(b"Changed content hidden by an index flag\n")
                    dirty_before = self.preflight_files()
                    result = self.preflight_run(dry_run=True)
                    self.assertEqual(self.source_index_snapshot(), index_before)
                    self.assertEqual(self.preflight_files(), dirty_before)
                    self.assert_preflight_refusal(result, 5, r"dirty|tracked tree")
                finally:
                    self.source_marker.write_bytes(original)
                    self.preflight_git("update-index", clear_flag, "--", path)

    def test_dry_run_does_not_start_a_configured_git_clean_filter(self) -> None:
        self.preflight_checkout()
        self.write_preflight_approval(self.preflight_pins(self.manifest()))
        witness = self.scratch / "filter-started"
        filter_script = self.scratch / "clean-filter.py"
        filter_script.write_text(dedent(f"""\
            import sys
            from pathlib import Path

            Path({str(witness)!r}).write_text("Git started the fixture filter\\n", encoding="utf-8")
            sys.stdout.buffer.write(sys.stdin.buffer.read())
        """), encoding="utf-8")
        self.preflight_git(
            "config", "--local", "filter.fixture.clean",
            shlex.join([sys.executable, "-I", "-B", str(filter_script)]),
        )
        attributes = self.checkout / ".git" / "info" / "attributes"
        attributes.write_text(f"{self.source_marker.name} filter=fixture\n", encoding="utf-8")
        metadata = self.source_marker.stat()
        os.utime(self.source_marker, ns=(metadata.st_atime_ns, metadata.st_mtime_ns - 2_000_000_000))

        index_before = self.source_index_snapshot()
        before = self.preflight_files()
        result = self.preflight_run(dry_run=True)
        self.assert_clean_source_preflight(result)
        self.assertEqual(self.source_index_snapshot(), index_before)
        self.assertFalse(witness.exists(), "Dry-run started the configured Git clean filter")
        self.assertEqual(self.preflight_files(), before)


    def experiment_inputs(self) -> tuple[dict[str, Any], Path]:
        self.preflight_checkout()
        document = self.manifest(comparison=True)
        document["variants"][0]["availability"] = "recorded"
        document["variants"].append(self.variant("C", "unavailable"))
        document["order"]["repetitions"] = 2
        document["data"]["retention_days"] = 17
        pinned = self.preflight_pins(document)
        self.write_preflight_approval(pinned)
        approval = self.scratch / pinned["approval"]
        self.manifest_path.write_bytes(b" \n" + self.manifest_path.read_bytes() + b"\t\n")
        approval.write_bytes(b"\n" + approval.read_bytes() + b" \n")
        return pinned, approval

    def experiment_path(self, document: dict[str, Any]) -> Path:
        return self.artifacts / document["experiment_id"]

    def experiment_snapshot(self, directory: Path) -> dict[Path, tuple[Any, ...]]:
        snapshot = {}
        for path in (directory, *directory.rglob("*")):
            metadata = path.lstat()
            digest = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
            snapshot[path.relative_to(directory)] = (
                metadata.st_mode, metadata.st_ino, metadata.st_size, metadata.st_mtime_ns,
                metadata.st_ctime_ns, digest,
            )
        return snapshot

    def assert_experiment_opened(self, result: subprocess.CompletedProcess[str], directory: Path) -> None:
        if result.returncode == 3:
            report = self.cases.loads_json(result.stdout)
            if report["reason"] == "runner-unavailable":
                self.assertTrue(report["authorized"], report)
                self.assertFalse(report["launched"], report)
            else:
                self.assertEqual(report["reason"], "environment-unavailable")
                self.assertIn("pytest", result.stderr)
        else:
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse((self.bin / "calls.jsonl").exists(), "A recorded-only plan launched the fixture adapter")
        self.assertTrue(directory.is_dir(), "The authorized run did not open its experiment directory")

    def ledger_event(
        self, seq: int, event: str, *, unit_id: str | None = None, attempt_key: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return {
            "seq": seq, "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
            "event": event,
            "unit_id": unit_id, "attempt_key": attempt_key, "details": {} if details is None else details,
        }

    def ledger_lines(self, *events: dict[str, Any]) -> bytes:
        return b"".join(self.cases.canonical_json(event) + b"\n" for event in events)

    def experiment_json(self, directory: Path, name: str) -> dict[str, Any]:
        contents = (directory / name).read_bytes()
        record = self.cases.loads_json(contents.decode("utf-8"))
        self.assertEqual(contents, self.cases.canonical_json(record))
        return record

    def seed_experiment(
        self, document: dict[str, Any], approval: Path, *, events: tuple[dict[str, Any], ...] = (),
    ) -> Path:
        directory = self.experiment_path(document)
        directory.mkdir(mode=0o700, parents=True)
        manifest_bytes, approval_bytes = self.manifest_path.read_bytes(), approval.read_bytes()
        started = datetime.now(timezone.utc)
        config = self.approval_hash(document)
        metadata = {
            "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
            "approval_sha256": hashlib.sha256(approval_bytes).hexdigest(),
            "config_sha256": config,
            "started_at": started.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
            "retain_until": (started.date() + timedelta(days=document["data"]["retention_days"])).isoformat(),
        }
        labels = {
            variant["variant_id"]: "V-" + hashlib.sha256(f"{config}:{variant['variant_id']}".encode()).hexdigest()[:8]
            for variant in document["variants"]
        }
        files = {
            ".lock": b"",
            "manifest.json": manifest_bytes,
            "approval.json": approval_bytes,
            "experiment.json": self.cases.canonical_json(metadata),
            "plan.json": self.cases.canonical_json({"config_sha256": config, "units": []}),
            "blinding.json": self.cases.canonical_json(labels),
            "ledger.jsonl": self.ledger_lines(*events),
        }
        for name, contents in files.items():
            path = directory / name
            path.write_bytes(contents)
            path.chmod(0o600)
        return directory

    def test_run_lock_follows_authorization_and_precedes_preflight(self) -> None:
        document, approval = self.experiment_inputs()
        directory = self.seed_experiment(document, approval)
        with (directory / ".lock").open("r+b") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            before = self.experiment_snapshot(directory)

            original_approval = approval.read_bytes()
            approval.unlink()
            self.assert_preflight_refusal(self.preflight_run(), 4, "approval-missing")
            approval.write_bytes(original_approval)
            self.assertEqual(self.experiment_snapshot(directory), before)

            dry_run_before = self.preflight_files()
            self.assert_clean_source_preflight(self.preflight_run(dry_run=True))
            self.assertEqual(self.preflight_files(), dry_run_before)
            self.assertEqual(self.experiment_snapshot(directory), before)
            with self.subTest(preflight="clean"):
                self.assert_preflight_refusal(self.preflight_run(), 9, r"\bbusy\b")
                self.assertEqual(self.experiment_snapshot(directory), before)

            self.source_marker.write_bytes(b"Stale source content\n")
            self.assert_preflight_refusal(self.preflight_run(dry_run=True), 5, r"dirty|tracked tree")
            with self.subTest(preflight="dirty"):
                result = self.preflight_run()
                self.assertEqual(self.experiment_snapshot(directory), before)
                self.assert_preflight_refusal(result, 9, r"\bbusy\b")
                self.assertEqual(self.cases.loads_json(result.stdout)["reason"], "busy")

    def test_run_initializes_private_experiment_copies_and_identities(self) -> None:
        document, approval = self.experiment_inputs()
        directory = self.experiment_path(document)
        before = datetime.now(timezone.utc)
        run = self.preflight_run()
        after = datetime.now(timezone.utc)
        self.assert_experiment_opened(run, directory)
        self.assertEqual(stat.S_IMODE(directory.stat().st_mode), 0o700)
        for name in ("experiment.json", "plan.json", "blinding.json"):
            with self.subTest(file=name):
                self.assertEqual(stat.S_IMODE((directory / name).stat().st_mode), 0o600)

        manifest_bytes = self.manifest_path.read_bytes()
        approval_bytes = approval.read_bytes()
        self.assertEqual((directory / "manifest.json").read_bytes(), manifest_bytes)
        self.assertEqual((directory / "approval.json").read_bytes(), approval_bytes)
        self.assertTrue((directory / ".lock").is_file())
        self.assertEqual((directory / "ledger.jsonl").read_bytes(), b"")
        self.assertFalse((directory / "attempts").exists())

        config = self.approval_hash(document)
        record = self.experiment_json(directory, "experiment.json")
        self.assertEqual(record["manifest_sha256"], hashlib.sha256(manifest_bytes).hexdigest())
        self.assertEqual(record["approval_sha256"], hashlib.sha256(approval_bytes).hexdigest())
        self.assertEqual(record["config_sha256"], config)
        self.assertRegex(record["started_at"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$")
        started = datetime.fromisoformat(record["started_at"])
        self.assertEqual(started.utcoffset(), timedelta(0))
        self.assertLessEqual(before.replace(microsecond=0), started)
        self.assertLessEqual(started, after)
        self.assertEqual(
            record["retain_until"], (started.date() + timedelta(days=document["data"]["retention_days"])).isoformat(),
        )
        labels = self.experiment_json(directory, "blinding.json")
        self.assertEqual(set(labels), {variant["variant_id"] for variant in document["variants"]})
        for variant, label in labels.items():
            self.assertEqual(label, "V-" + hashlib.sha256(f"{config}:{variant}".encode()).hexdigest()[:8])

        plan = self.experiment_json(directory, "plan.json")
        self.assertEqual(plan["config_sha256"], config)
        units = ["sample-flat.A1.r1", "sample-flat.A1.r2", "sample-flat.B1.r1", "sample-flat.B1.r2"]
        self.assertEqual([unit["unit_id"] for unit in plan["units"]], units)
        for unit in plan["units"]:
            key = hashlib.sha256(f"{config}:{unit['unit_id']}:1".encode()).hexdigest()[:16]
            self.assertEqual(unit["attempt_key"], "a-" + key)
            self.assertEqual(unit["source"], "recorded")
        if pytest is not None:
            dry_run = self.preflight_run(dry_run=True)
            self.assertEqual(dry_run.returncode, 0, dry_run.stdout + dry_run.stderr)
            self.assertEqual(plan, self.cases.loads_json(dry_run.stdout)["plan"])

    def test_run_uses_configured_and_default_artifact_roots(self) -> None:
        document, _ = self.experiment_inputs()
        arguments = ["run", "--manifest", str(self.manifest_path)]
        default = self.checkout / "output" / "golden"
        configured = self.scratch / "configured" / "experiments"
        for setting, root in ((None, default), ("configured/experiments", configured)):
            with self.subTest(artifact_root=setting):
                document["data"]["artifact_root"] = setting
                self.write_preflight_approval(document)
                run = subprocess.run(
                    self.approval_invocation(arguments), cwd=self.scratch, env=self.environment,
                    capture_output=True, text=True, timeout=15, check=False,
                )
                self.assert_experiment_opened(run, root / document["experiment_id"])
        self.assertFalse(self.artifacts.exists())
        configured.mkdir(parents=True, exist_ok=True)
        before = self.experiment_snapshot(configured)
        self.assert_experiment_opened(self.preflight_run(), self.experiment_path(document))
        self.assertEqual(self.experiment_snapshot(configured), before)

    def test_run_reopens_identical_experiment_without_rewriting_files(self) -> None:
        document, _ = self.experiment_inputs()
        directory = self.experiment_path(document)
        self.assert_experiment_opened(self.preflight_run(), directory)
        before = self.experiment_snapshot(directory)
        self.assert_experiment_opened(self.preflight_run(), directory)
        self.assertEqual(self.experiment_snapshot(directory), before)

    def test_run_rejects_manifest_or_approval_with_different_stored_bytes(self) -> None:
        document, approval = self.experiment_inputs()
        directory = self.seed_experiment(document, approval)
        before = self.experiment_snapshot(directory)
        for path in (self.manifest_path, approval):
            with self.subTest(input=path.name):
                original = path.read_bytes()
                path.write_bytes(original + b"\n")
                try:
                    self.assert_clean_source_preflight(self.preflight_run(dry_run=True))
                    result = self.preflight_run()
                    self.assertEqual(self.experiment_snapshot(directory), before)
                    self.assertEqual(result.returncode, 4, result.stdout + result.stderr)
                    self.assertIsInstance(self.cases.loads_json(result.stdout), dict)
                finally:
                    path.write_bytes(original)

    def test_run_rejects_experiment_with_a_launched_event_without_resume(self) -> None:
        document, approval = self.experiment_inputs()
        unit_id = "sample-flat.A1.r1"
        key = "a-" + hashlib.sha256(f"{self.approval_hash(document)}:{unit_id}:1".encode()).hexdigest()[:16]
        events = tuple(self.ledger_event(seq, kind, unit_id=unit_id, attempt_key=key)
                       for seq, kind in enumerate(("reserved", "launched"), 1))
        directory = self.seed_experiment(document, approval, events=events)
        before = self.experiment_snapshot(directory)
        result = self.preflight_run()
        self.assertEqual(self.experiment_snapshot(directory), before)
        self.assert_preflight_refusal(result, 2, r"\bexperiment-exists\b")
        self.assertEqual(self.cases.loads_json(result.stdout)["reason"], "experiment-exists")

    def test_run_reopens_experiment_with_only_import_and_evaluation_events(self) -> None:
        document, _ = self.experiment_inputs()
        directory = self.experiment_path(document)
        self.assert_experiment_opened(self.preflight_run(), directory)
        unit_id = "sample-flat.A1.r1"
        key = "a-" + hashlib.sha256(f"{self.approval_hash(document)}:{unit_id}:1".encode()).hexdigest()[:16]
        events = (
            self.ledger_event(1, "reserved", unit_id=unit_id, attempt_key=key, details={"source": "recorded"}),
            self.ledger_event(2, "finished", unit_id=unit_id, attempt_key=key),
            self.ledger_event(3, "evaluation-recorded", unit_id=unit_id, attempt_key=key),
        )
        (directory / "ledger.jsonl").write_bytes(self.ledger_lines(*events))
        before = self.experiment_snapshot(directory)
        self.assert_experiment_opened(self.preflight_run(), directory)
        self.assertEqual(self.experiment_snapshot(directory), before)

    def test_existing_experiment_open_leaves_missing_paths_absent(self) -> None:
        import golden_runner

        directory = self.scratch / "absent" / "experiment"
        self.assertTrue(hasattr(golden_runner, "open_experiment"), "A shared experiment open operation is required")
        with self.assertRaises(self.cases.CaseInputError):
            with golden_runner.open_experiment(directory, create=False):
                self.fail("Opened a nonexistent experiment")
        self.assertFalse(directory.parent.exists())

    def test_ledger_append_syncs_consecutive_complete_events(self) -> None:
        import golden_runner

        self.assertTrue(hasattr(golden_runner, "append_ledger"), "A durable ledger append operation is required")
        directory = self.scratch / "experiment"
        directory.mkdir()
        ledger = directory / "ledger.jsonl"
        ledger.touch()
        sync = os.fsync
        synced = []

        def observe_sync(fd: int) -> None:
            sync(fd)
            if os.fstat(fd).st_ino == ledger.stat().st_ino:
                synced.append(ledger.read_bytes())

        with patch.object(os, "fsync", side_effect=observe_sync):
            golden_runner.append_ledger(directory, event="resumed", details={"operator": "Fixture owner"})
            first = ledger.read_bytes()
            self.assertEqual(synced, [first])
            golden_runner.append_ledger(
                directory, event="reserved", unit_id="sample-flat.A1.r1", attempt_key="a-0123456789abcdef",
                details={"source": "recorded"},
            )
        contents = ledger.read_bytes()
        self.assertEqual(synced, [first, contents])
        self.assertTrue(contents.startswith(first))
        self.assertTrue(contents.endswith(b"\n"))
        records = [self.cases.loads_json(line.decode("utf-8")) for line in contents.splitlines()]
        self.assertEqual(contents, self.ledger_lines(*records))
        expected = [
            {"seq": 1, "event": "resumed", "unit_id": None, "attempt_key": None,
             "details": {"operator": "Fixture owner"}},
            {"seq": 2, "event": "reserved", "unit_id": "sample-flat.A1.r1",
             "attempt_key": "a-0123456789abcdef", "details": {"source": "recorded"}},
        ]
        for record in records:
            self.assertRegex(record.pop("ts"), r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$")
        self.assertEqual(records, expected)

    def test_ledger_recovers_complete_events_and_appends_after_truncated_tail(self) -> None:
        import golden_runner

        self.assertTrue(hasattr(golden_runner, "read_ledger"), "A crash-tolerant ledger reader is required")
        directory = self.scratch / "experiment"
        directory.mkdir()
        record = self.ledger_event(1, "resumed")
        ledger = directory / "ledger.jsonl"
        prefix = self.ledger_lines(record)
        interrupted = prefix + b'{"seq":2,"event":"reserv'
        ledger.write_bytes(interrupted)

        self.assertEqual(golden_runner.read_ledger(directory), [record])
        self.assertEqual(ledger.read_bytes(), interrupted)
        golden_runner.append_ledger(
            directory, event="reserved", unit_id="sample-flat.A1.r1", attempt_key="a-0123456789abcdef",
            details={"source": "recorded"},
        )
        self.assertTrue(ledger.read_bytes().startswith(prefix))
        records = golden_runner.read_ledger(directory)
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0], record)
        self.assertEqual(records[1]["seq"], 2)
        self.assertEqual(records[1]["event"], "reserved")

    def test_ledger_append_reports_sync_failure(self) -> None:
        import golden_runner

        self.assertTrue(hasattr(golden_runner, "append_ledger"), "A durable ledger append operation is required")
        directory = self.scratch / "experiment"
        directory.mkdir()
        (directory / "ledger.jsonl").touch()
        with patch.object(os, "fsync", side_effect=OSError(errno.ENOSPC, "fixture ledger is full")):
            with self.assertRaisesRegex(OSError, "fixture ledger is full"):
                golden_runner.append_ledger(directory, event="resumed", details={})

    def test_run_reports_exit_eight_when_ledger_cannot_be_written(self) -> None:
        self.experiment_inputs()
        deny_ledger_write = dedent("""\
            import builtins
            import errno
            import io
            import os
            from pathlib import Path
            import runpy
            import sys

            def reject_ledger_write(original):
                def checked_open(path, *args, **kwargs):
                    access = args[0] if args else kwargs.get("flags", kwargs.get("mode", "r"))
                    if isinstance(access, int):
                        writing = access & (os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC)
                    else:
                        writing = any(flag in access for flag in "wax+")
                    if (not isinstance(path, int) and writing
                            and Path(os.fsdecode(path)).name.lstrip(".").startswith("ledger.jsonl")):
                        raise OSError(errno.ENOSPC, "fixture ledger is full")
                    return original(path, *args, **kwargs)
                return checked_open

            builtins.open = reject_ledger_write(builtins.open)
            io.open = reject_ledger_write(io.open)
            os.open = reject_ledger_write(os.open)
            sys.argv = sys.argv[1:]
            runpy.run_path(sys.argv[0], run_name="__main__")
        """)
        result = subprocess.run(
            [sys.executable, "-I", "-c", deny_ledger_write, str(self.dispatcher), "run",
             "--manifest", str(self.manifest_path), "--artifact-root", str(self.artifacts)],
            cwd=self.scratch, env=self.environment, capture_output=True, text=True, timeout=15, check=False,
        )
        self.assert_preflight_refusal(result, 8, "fixture ledger is full")

    def test_run_cannot_write_artifacts_into_expected_result_store(self) -> None:
        document, _ = self.experiment_inputs()
        expected = self.checkout / "tests" / "expected"
        pair = Path("flat", "pipeline")
        shutil.copytree(ROOT / "tests" / "expected" / pair, expected / pair)
        alias = self.scratch / "expected-alias"
        alias.symlink_to(expected, target_is_directory=True)
        self.artifacts.mkdir()
        self.experiment_path(document).symlink_to(expected / pair, target_is_directory=True)
        before = self.experiment_snapshot(expected)
        for root in (expected / pair, alias / pair, self.artifacts):
            with self.subTest(root=root):
                result = subprocess.run(
                    self.approval_invocation([
                        "run", "--manifest", str(self.manifest_path), "--artifact-root", str(root), "--update",
                    ]),
                    cwd=self.scratch, env=self.environment, capture_output=True, text=True, timeout=15, check=False,
                )
                self.assertEqual(self.experiment_snapshot(expected), before)
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertRegex(result.stdout + result.stderr, r"expected[- ]result store|tests/expected")

    def test_run_creates_private_lock_and_reopens_after_restrictive_umask(self) -> None:
        document, _ = self.experiment_inputs()
        directory = self.experiment_path(document)
        first = subprocess.run(
            self.approval_invocation([
                "run", "--manifest", str(self.manifest_path), "--artifact-root", str(self.artifacts),
            ]),
            cwd=self.scratch, env=self.environment, capture_output=True, text=True, timeout=15, check=False,
            umask=0o777,
        )
        self.assert_experiment_opened(first, directory)
        mode = stat.S_IMODE((directory / ".lock").stat().st_mode)
        with self.subTest(check="lock mode"):
            self.assertEqual(mode, 0o600)

        before = self.experiment_snapshot(directory) if mode == 0o600 else None
        with self.subTest(check="reopen"):
            self.assert_experiment_opened(self.preflight_run(), directory)
            self.assertIsNotNone(before)
            self.assertEqual(self.experiment_snapshot(directory), before)

    def test_run_publishes_expanded_retention_date_for_large_day_count(self) -> None:
        document, _ = self.experiment_inputs()
        document["data"]["retention_days"] = 146097 * 25
        self.write_preflight_approval(document)
        directory = self.experiment_path(document)

        self.assert_experiment_opened(self.preflight_run(), directory)

        record = self.experiment_json(directory, "experiment.json")
        started = datetime.fromisoformat(record["started_at"])
        self.assertEqual(started.utcoffset(), timedelta(0))
        self.assertEqual(record["retain_until"], f"+{started.year + 10000:06d}-{started.month:02d}-{started.day:02d}")


    def live_checkout(self, *, with_reference: bool = False) -> None:
        self.preflight_checkout()
        adapter = self.checkout / "tests" / "golden" / "adapters" / "claude.json"
        declaration = self.cases.read_json(adapter)
        declaration["env_passthrough"] = ["FIXTURE_PASSTHROUGH"]
        declaration["result"].update(model="model_report", cost_usd="cost_report", calls="calls_report")
        adapter.write_bytes(self.cases.canonical_json(declaration))
        self.live_declaration = adapter
        if with_reference:
            shutil.copy2(ROOT / "scripts" / "log-step.sh", self.checkout / "scripts" / "log-step.sh")
            shutil.copytree(ROOT / "workflows", self.checkout / "workflows")
            pair = Path("tests", "expected", "flat", "spec-run")
            shutil.copytree(ROOT / pair, self.checkout / pair)
            for name in ("awk", "bash", "cat", "date", "dirname", "flock", "jq", "mkdir", "mv",
                         "od", "rm", "sed", "sort", "touch", "tr", "truncate", "wc"):
                executable = shutil.which(name, path=os.defpath)
                if executable is not None:
                    (self.bin / name).symlink_to(executable)
        self.preflight_git("add", "--force", "--all")
        self.preflight_git(
            "-c", "user.name=Fixture Author", "-c", "user.email=fixture@example.invalid",
            "-c", "core.hooksPath=" + os.devnull, "commit", "-m", "Commit live attempt fixtures",
        )
        fixture = ROOT / "tests" / "golden" / "doubles" / "attempt-fixture.py"
        _, body = fixture.read_bytes().split(b"\n", 1)
        claude = self.bin / "claude"
        shebang = f"#!/usr/bin/env -S {shlex.quote(sys.executable)} -IB\n"
        claude.write_bytes(os.fsencode(shebang) + body)
        claude.chmod(0o700)

    def live_manifest(self) -> dict[str, Any]:
        document = self.manifest()
        document["tasks"] = [self.task("flat", "spec-run")]
        document["limits"]["max_cost_usd_per_attempt"] = "0.5"
        variant = document["variants"][0]
        variant.update(permission_mode="dontAsk", allowed_tools=["Read", "Edit"], disallowed_tools=[])
        for role in variant["roles"].values():
            role["model"] = "test-model-1"
        return self.accept_weaker_fixture_isolation(document)

    def authorize_live(self, document: dict[str, Any]) -> Path:
        document.update(self.preflight_pins(document))
        self.write_preflight_approval(document)
        return self.experiment_path(document)

    def set_live_script(self, directory: Path, **settings: Any) -> None:
        settings.update(source_scripts=str(self.checkout / "scripts"), ledger=str(directory / "ledger.jsonl"))
        (self.bin / "attempt-fixture.json").write_bytes(self.cases.canonical_json(settings))

    def live_argv(self, *options: str) -> list[str]:
        return self.approval_invocation([
            "run", "--manifest", str(self.manifest_path), "--artifact-root", str(self.artifacts), *options,
        ])

    def run_live(self, *options: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(self.live_argv(*options), cwd=self.scratch, env=self.environment,
                              capture_output=True, text=True, timeout=60, check=False)

    def live_lines(self, path: Path) -> list[dict[str, Any]]:
        if not path.exists():
            return []
        return [self.cases.loads_json(line) for line in path.read_text(encoding="utf-8").splitlines()]

    def live_calls(self) -> list[dict[str, Any]]:
        return self.live_lines(self.bin / "calls.jsonl")

    def live_attempt(self, directory: Path, unit_id: str = "sample-flat.A1.r1") -> tuple[Path, dict[str, Any]]:
        plan = self.experiment_json(directory, "plan.json")
        key = next((unit["attempt_key"] for unit in plan["units"] if unit["unit_id"] == unit_id), None)
        self.assertIsNotNone(key, f"Missing {unit_id} from the approved plan")
        attempt = directory / "attempts" / key
        self.assertTrue((attempt / "attempt.json").is_file(), f"No published attempt for {unit_id}")
        record = self.experiment_json(attempt, "attempt.json")
        self.assertEqual((record["unit_id"], record["attempt_key"]), (unit_id, key))
        return attempt, record

    def live_reference(self) -> Path:
        reference = self.scratch / "reference"
        result = subprocess.run(
            self.approval_invocation(["build-reference", "--case", "flat", "--workflow", "spec-run",
                                      "--out", str(reference)]),
            cwd=self.scratch, env=self.environment, capture_output=True, text=True, timeout=45, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(Path(self.cases.loads_json(result.stdout)["workspace"]), reference / "workspace")
        return reference

    def assert_live_code(self, result: subprocess.CompletedProcess[str], expected: int) -> None:
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        self.assertIsInstance(self.cases.loads_json(result.stdout), dict)

    def test_live_retired_workflow_refuses_each_run_mode_before_effects(self) -> None:
        self.live_checkout()
        document = self.live_manifest()
        flat = {**self.task("flat", "pipeline"), "task_id": "sample-flat-history"}
        root = self.scratch / "additional-cases"
        quick_case = root / "quick"
        shutil.copytree(CASES / "quick", quick_case)
        case_file = quick_case / "case.json"
        case = self.cases.read_json(case_file)
        case["workflows"]["pipeline-archived"] = case["workflows"]["pipeline"]
        case_file.write_bytes(self.cases.canonical_json(case))
        quick = {**self.task("quick", "pipeline-archived"), "cases_root": str(root)}
        document["tasks"].extend((flat, quick))
        directory = self.authorize_live(document)
        self.set_live_script(directory, version="different-version")
        self.assert_preflight_refusal(self.run_live("--workflow", "spec-run"), 5, "version")
        self.set_live_script(directory, script={"exit_code": 1})
        argument_log = self.scratch / "retired-arguments"
        observe_arguments = f"""\
            actual_arguments = golden_runner._adapter_arguments

            def observe_arguments(declaration, variant, prompt, cap):
                if prompt.startswith('/pipeline '):
                    Path({str(argument_log)!r}).touch()
                return actual_arguments(declaration, variant, prompt, cap)

            golden_runner._adapter_arguments = observe_arguments
        """

        for task in (flat, quick):
            selected = ("--case", task["case"], "--workflow", task["workflow"])
            for operation, options in (
                ("run", ()), ("dry-run", ("--dry-run",)), ("resume", ("--resume", str(directory))),
                ("dry-resume", ("--resume", str(directory), "--dry-run")),
                ("retry", ("--resume", str(directory), "--retry-incomplete")),
            ):
                with self.subTest(workflow=task["workflow"], operation=operation):
                    new_root = self.scratch / f"new-{task['workflow']}-{operation}"
                    before = self.experiment_snapshot(directory)
                    argument_log.unlink(missing_ok=True)
                    with patch.object(self, "artifacts", new_root):
                        argv = self.hooked_live_argv(observe_arguments)
                    result = subprocess.run([*argv, *selected, *options], cwd=self.scratch, env=self.environment,
                                            capture_output=True, text=True, timeout=15, check=False)

                    self.assertEqual(self.cases.loads_json(result.stdout).get("reason"), "retired-workflow",
                                     result.stderr)
                    self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertIn(task["case"], result.stderr)
                    self.assertIn(task["workflow"], result.stderr)
                    self.assertFalse(argument_log.exists())
                    self.assertFalse(new_root.exists())
                    self.assertEqual(self.experiment_snapshot(directory), before)
                    self.assertEqual(self.live_calls(), [])

        with self.subTest(adapter="unavailable"):
            (self.bin / "claude").unlink()
            result = self.run_live("--case", "flat", "--workflow", "pipeline", "--dry-run")
            self.assertEqual(self.cases.loads_json(result.stdout).get("reason"), "retired-workflow", result.stderr)

    def test_live_historical_workflow_spelling_reports_retirement(self) -> None:
        self.live_checkout()
        document = self.live_manifest()
        root = self.scratch / "legacy-cases"
        case_root = root / "flat"
        shutil.copytree(CASES / "flat", case_root)
        task = {**self.task("flat", "pipeline"), "cases_root": str(root)}
        document["tasks"] = [task]
        self.authorize_live(document)
        case_file = case_root / "case.json"
        case = self.cases.read_json(case_file)
        legacy = {**case["workflows"]["pipeline"], "entry": "phase-pipeline"}
        legacy["prompt"] = legacy["prompt"].replace("/pipeline ", "/phase-pipeline ", 1)
        self.set_live_script(self.experiment_path(document), script={"exit_code": 1})

        for workflow in ("phase-pipeline", "phase-pipeline-archived"):
            with self.subTest(workflow=workflow):
                workflows = {**case["workflows"], workflow: legacy}
                case_file.write_bytes(self.cases.canonical_json({**case, "workflows": workflows}))
                document["tasks"][0].update(workflow=workflow, case_digest=self.cases.case_digest(case_root))
                self.write_preflight_approval(document)
                result = self.run_live("--case", "flat", "--workflow", workflow, "--dry-run")

                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(self.cases.loads_json(result.stdout).get("reason"), "retired-workflow", result.stderr)
                self.assertIn("flat", result.stderr)
                self.assertIn(workflow, result.stderr)
                self.assertFalse(self.artifacts.exists())
                self.assertEqual(self.live_calls(), [])

    @requires_pytest
    def test_live_mixed_plan_dispatches_only_supported_work_and_keeps_retired_rows_inert(self) -> None:
        self.live_checkout()
        document = self.live_manifest()
        document["tasks"].extend(({**self.task("flat", "pipeline"), "task_id": "sample-flat-history"},
                                  self.task("quick", "pipeline")))
        directory = self.authorize_live(document)
        self.set_live_script(directory, script={"exit_code": 1})

        result = self.run_live("--workflow", "spec-run")

        self.assert_live_code(result, 8)
        launch, = self.live_calls()
        self.assertEqual(launch["argv"][1], self.cases.load_case(CASES / "flat")["workflows"]["spec-run"]["prompt"])
        self.assertEqual([event["unit_id"] for event in self.live_lines(directory / "ledger.jsonl")],
                         ["sample-flat.A1.r1"] * 3)
        plan = self.experiment_json(directory, "plan.json")
        digest = self.approval_hash(document)
        self.assertEqual(plan["config_sha256"], digest)
        self.assertEqual([(unit["unit_id"], unit["attempt_key"], unit["source"], unit["argv"] is None)
                          for unit in plan["units"]], [
            (unit_id, self.evaluation_key(digest, unit_id, 1), "live", inert) for unit_id, inert in (
                ("sample-flat.A1.r1", False), ("sample-flat-history.A1.r1", True), ("sample-quick.A1.r1", True),
            )
        ])

    @requires_pytest
    def test_historical_plan_refuses_every_execution_update_and_stays_readable(self) -> None:
        self.live_checkout(with_reference=True)
        # The reference builder uses an isolated executable path.
        for name in ("bash", "flock"):
            if executable := shutil.which(name):
                (self.bin / name).unlink(missing_ok=True)
                (self.bin / name).symlink_to(executable)
        expected = Path("tests", "expected", "flat", "pipeline")
        shutil.copytree(ROOT / expected, self.checkout / expected)
        reference = self.live_reference()
        historical = self.scratch / "historical-reference"
        self.recorded_result(self.recorded_command("build-reference", "--case", "flat", "--workflow", "pipeline",
                                                   "--out", str(historical)), 0)
        recorded = self.recorded_manifest()
        recorded.update(experiment_id="historical-recording", tasks=[self.task("flat", "pipeline")])
        recorded_directory = self.authorize_live(recorded)
        metadata = self.recorded_metadata(recorded["variants"][0])
        self.recorded_result(self.import_reference(historical, metadata), 0)
        _, record = self.live_attempt(recorded_directory)
        unit, = self.experiment_json(recorded_directory, "plan.json")["units"]
        self.assertEqual((record["workflow"], record["execution_source"], unit["source"], unit["argv"]),
                         ("pipeline", "recorded", "recorded", None))
        self.assertEqual(record["golden"]["status"], "passed")
        self.assertEqual(self.live_calls(), [])

        document = self.manifest(comparison=True)
        supported = self.live_manifest()
        document.update(tasks=[*supported["tasks"], {**self.task("flat", "pipeline"), "task_id": "sample-flat-history"}],
                        environment=supported["environment"])
        document["variants"][0] = supported["variants"][0]
        directory = self.authorize_live(document)
        self.set_live_script(directory, version="different-version")
        self.assert_preflight_refusal(self.run_live("--workflow", "spec-run"), 5, "version")
        plan = self.experiment_json(directory, "plan.json")
        current, _, retired, _ = plan["units"]
        historical_prompt = self.cases.load_case(CASES / "flat")["workflows"]["pipeline"]["prompt"]
        retired["argv"] = [*current["argv"]]
        retired["argv"][1] = historical_prompt
        (directory / "plan.json").write_bytes(self.cases.canonical_json(plan))
        (directory / "ledger.jsonl").write_bytes(self.ledger_lines(self.ledger_event(
            1, "reserved", unit_id=retired["unit_id"], attempt_key=retired["attempt_key"], details={"source": "live"},
        )))
        saved_plan = (directory / "plan.json").read_bytes()
        saved_ledger = (directory / "ledger.jsonl").read_bytes()
        _, report, _ = self.report_artifacts(directory)
        self.assertEqual(report["experiment_id"], document["experiment_id"])
        self.assertEqual((directory / "plan.json").read_bytes(), saved_plan)
        self.assertEqual((directory / "ledger.jsonl").read_bytes(), saved_ledger)
        metadata = self.recorded_metadata(document["variants"][1])
        updates = (
            ("run", lambda: self.run_live("--workflow", "spec-run")),
            ("resume", lambda: self.run_live("--workflow", "spec-run", "--resume", str(directory))),
            ("retry", lambda: self.run_live("--workflow", "spec-run", "--resume", str(directory), "--retry-incomplete")),
            ("import", lambda: self.import_reference(reference, metadata, "sample-flat.B1.r1")),
        )

        for operation, update in updates:
            with self.subTest(operation=operation):
                before = self.experiment_snapshot(directory)
                result = update()

                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(self.cases.loads_json(result.stdout).get("reason"), "retired-plan", result.stderr)
                self.assertEqual(self.experiment_snapshot(directory), before)
                self.assertEqual(self.live_calls(), [])

    @requires_pytest
    def test_historical_plan_refuses_usage_and_evaluation_writes_and_stays_readable(self) -> None:
        from golden_evaluation import read_unit_outcome

        self.live_checkout(with_reference=True)
        for name in ("bash", "flock"):
            if executable := shutil.which(name):
                (self.bin / name).unlink(missing_ok=True)
                (self.bin / name).symlink_to(executable)
        reference = self.live_reference()
        root = self.scratch / "historical-catalog"
        case_root = root / "quick"
        shutil.copytree(CASES / "quick", case_root, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        case_file = case_root / "case.json"
        case = self.cases.read_json(case_file)
        historical_workflow = "phase-pipeline-archived"
        original = case["workflows"]["pipeline"]
        historical_prompt = original["prompt"].replace("/pipeline ", "/phase-pipeline ", 1)
        case["workflows"][historical_workflow] = {**original, "entry": "phase-pipeline", "prompt": historical_prompt}
        case_file.write_bytes(self.cases.canonical_json(case))
        document = self.manifest(comparison=True)
        live = self.live_manifest()
        historical_task = {**self.task("quick", historical_workflow), "cases_root": str(root)}
        document.update(tasks=[*live["tasks"], historical_task], environment=live["environment"])
        document["variants"][0] = live["variants"][0]
        directory = self.authorize_live(document)
        metadata = self.recorded_metadata(document["variants"][1])
        unit_id = "sample-flat.B1.r1"
        (self.bin / "claude").unlink()
        self.recorded_result(self.import_reference(reference, metadata, unit_id), 0)
        root.rename(root.with_name("archived-catalog"))

        attempt, record = self.live_attempt(directory, unit_id)
        key = record["attempt_key"]
        ended = datetime.fromisoformat(record["ended_at"])
        usage = self.scratch / "usage.json"
        evidence = {"category": "workload", "cost_usd": "0.25", "coverage": "complete", "tokens": None,
                    "source": "Fixture usage statements", "source_sha256": "d" * 64}
        usage.write_bytes(self.cases.canonical_json(evidence))
        arguments = ("attach-usage", "--experiment", str(directory), "--attempt", key, "--usage", str(usage))
        plan_path = directory / "plan.json"
        compatible_plan = plan_path.read_bytes()
        self.recorded_result(self.recorded_command(*arguments), 0)
        self.recorded_result(self.evaluate_attempt_command(
            directory, key, "--verdict", "accepted", at=(ended + timedelta(seconds=1)).isoformat(),
        ), 0)
        self.assertEqual(self.experiment_json(attempt, "attempt.json")["usage"]["cost_usd"], "0.25")
        self.assertEqual([event["event"] for event in self.live_lines(directory / "ledger.jsonl")],
                         ["reserved", "finished", "usage-attached", "evaluation-recorded"])
        self.assertEqual(plan_path.read_bytes(), compatible_plan)

        plan = self.experiment_json(directory, "plan.json")
        active, _, retired, _ = plan["units"]
        self.assertIsNone(retired["argv"])
        retired["argv"] = [*active["argv"]]
        retired["argv"][1] = historical_prompt
        plan_path.write_bytes(self.cases.canonical_json(plan))
        self.assertEqual(read_unit_outcome(directory, unit_id), ("independently-accepted", None))
        _, report, _ = self.report_artifacts(directory)
        self.assertEqual(report["experiment_id"], document["experiment_id"])
        usage.write_bytes(self.cases.canonical_json({**evidence, "cost_usd": "0.75"}))
        later = (ended + timedelta(seconds=2)).isoformat()
        operations = (
            ("attach-usage", lambda: self.recorded_command(*arguments)),
            ("evaluate", lambda: self.evaluate_attempt_command(directory, key, "--verdict", "rejected", at=later)),
        )

        approval = directory / "approval.json"
        approved = approval.read_bytes()
        approval.write_bytes(approved + b"\n")
        for name, update in operations:
            with self.subTest(operation=name, approval="mismatch"):
                before = self.experiment_snapshot(directory)
                self.recorded_result(update(), 2, "invalid-experiment")
                self.assertEqual(self.experiment_snapshot(directory), before)
        approval.write_bytes(approved)

        for repeat in range(2):
            for name, update in operations:
                with self.subTest(operation=name, repeat=repeat):
                    before = self.experiment_snapshot(directory)
                    result = update()
                    after = self.experiment_snapshot(directory)
                    changed = sorted(path.as_posix() for path in before.keys() | after.keys()
                                     if before.get(path) != after.get(path))
                    reason = self.cases.loads_json(result.stdout).get("reason")
                    self.assertEqual((result.returncode, reason, changed), (2, "retired-plan", []),
                                     result.stdout + result.stderr)
        self.assertEqual(self.live_calls(), [])

    @requires_pytest
    def test_live_attempt_launches_exact_argv_with_private_seed_and_allowlisted_environment(self) -> None:
        self.live_checkout()
        self.environment.update(FIXTURE_PASSTHROUGH="allowed-value-d3ec34", FIXTURE_DROP="dropped-value-90a5ef",
                                LC_TIME="C", LANG="C.UTF-8", ORCHESTRAIL_HOME="untrusted-home",
                                ORCHESTRAIL_LOG_ROOT="untrusted-log-root")
        directory = self.authorize_live(self.live_manifest())
        self.set_live_script(directory, script={"result": {"model_report": "test-model-1"}})
        prompt = self.cases.load_case(CASES / "flat")["workflows"]["spec-run"]["prompt"]

        run = self.run_live()

        calls = self.live_calls()
        self.assertEqual(len(calls), 1, run.stdout + run.stderr)
        launch, = calls
        self.assertEqual(launch["argv"], [
            "-p", prompt, "--model", "test-model-1", "--effort", "high", "--output-format", "json",
            "--max-budget-usd", "0.5", "--permission-mode", "dontAsk", "--allowedTools", "Read,Edit",
            "--no-session-persistence",
        ])
        workspace, helper, log = (Path(launch[name]) for name in ("cwd", "ORCHESTRAIL_HOME", "ORCHESTRAIL_LOG_ROOT"))
        self.assertEqual({path.parent for path in (workspace, helper, log)}, {self.temporary})
        self.assertEqual(len({workspace, helper, log}), 3)
        self.assertTrue(workspace.name.startswith("orchestrail-golden-"))
        self.assertEqual(launch["helper_marker"], "Committed source content\n")
        self.assertTrue(launch["log_is_empty"])
        self.assertEqual(launch["process_group"], launch["pid"])
        self.assertNotEqual(launch["process_group"], launch["parent_group"])
        self.assertEqual(launch["remotes"], [])
        self.assertEqual(launch["refs"], ["refs/heads/main"])
        self.assertEqual(launch["git_identity"], [
            "seed: initial project", "Golden Seed <seed@example.invalid>", "2000-01-01T00:00:00+00:00",
            "Golden Seed <seed@example.invalid>", "2000-01-01T00:00:00+00:00",
        ])
        allowed = {"PATH", "HOME", "USER", "LOGNAME", "SHELL", "LANG", "TERM", "TMPDIR", "XDG_CONFIG_HOME",
                   "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME", "ORCHESTRAIL_HOME", "ORCHESTRAIL_LOG_ROOT",
                   "FIXTURE_PASSTHROUGH"}
        self.assertEqual({name for name in launch["env_names"] if not name.startswith("LC_")} - allowed, set())
        self.assertTrue({"FIXTURE_PASSTHROUGH", "LC_TIME", "HOME", "PATH", "ORCHESTRAIL_HOME", "ORCHESTRAIL_LOG_ROOT"}
                        <= set(launch["env_names"]))
        attempt, record = self.live_attempt(directory)
        self.assertEqual(record["adapter"]["declaration_sha256"], hashlib.sha256(self.live_declaration.read_bytes()).hexdigest())
        capture = attempt / "capture"
        self.assertEqual(self.experiment_json(capture, "capture.json")["seed_digest"], launch["seed_digest"])
        self.assertEqual(launch["seed_digest"], self.cases.seed_digest(CASES / "flat"))
        self.assertEqual(self.experiment_json(capture, "git.json")["seed_commit"], launch["seed_commit"])
        adapter_evidence = list((capture / "adapter").glob("*"))
        self.assertTrue(adapter_evidence, "No captured adapter evidence")
        public_bytes = b"\n".join(path.read_bytes() for path in adapter_evidence if path.is_file())
        self.assertIn(b"FIXTURE_PASSTHROUGH", public_bytes)
        self.assertNotIn(b"FIXTURE_DROP", public_bytes)
        for value in (b"allowed-value-d3ec34", b"dropped-value-90a5ef", b"untrusted-home", b"untrusted-log-root"):
            self.assertNotIn(value, public_bytes + run.stdout.encode() + run.stderr.encode())

    @requires_pytest
    def test_live_attempt_rejects_model_alias_and_halts_only_the_mismatched_variant(self) -> None:
        self.live_checkout()
        document = self.live_manifest()
        document["experiment_id"] = "alias-refusal"
        for role in document["variants"][0]["roles"].values():
            role["model"] = "sonnet"
        directory = self.authorize_live(document)
        self.set_live_script(directory)
        self.assert_preflight_refusal(self.run_live(), 5, r"\bmodel-alias\b")
        self.assertEqual(self.live_lines(directory / "ledger.jsonl"), [])

        document = self.live_manifest()
        document["order"]["repetitions"] = 2
        directory = self.authorize_live(document)
        self.set_live_script(directory, script={"result": {"model_report": "other-model"}})

        result = self.run_live()

        self.assert_live_code(result, 6)
        self.assertEqual(len(self.live_calls()), 1)
        _, first = self.live_attempt(directory)
        self.assertEqual((first["outcome"], first["outcome_reason"]), ("stopped-by-policy", "model-mismatch"))
        self.assertEqual(first["actual"]["model"], "other-model")
        launched = [entry["unit_id"] for entry in self.live_lines(directory / "ledger.jsonl")
                    if entry["event"] == "launched"]
        self.assertEqual(launched, ["sample-flat.A1.r1"])

    @requires_pytest
    def test_live_attempt_reserves_before_launch_and_never_retries_silent_failure(self) -> None:
        self.live_checkout()
        document = self.live_manifest()
        document["limits"]["max_attempts_per_unit"] = 3
        directory = self.authorize_live(document)
        self.set_live_script(directory, script={"exit_code": 1})

        result = self.run_live()

        self.assert_live_code(result, 8)
        launch, = self.live_calls()
        self.assertEqual(launch["reservation"][:1], ["reserved"])
        _, record = self.live_attempt(directory)
        ledger = self.live_lines(directory / "ledger.jsonl")
        self.assertEqual([entry["seq"] for entry in ledger], [1, 2, 3])
        self.assertEqual([entry["event"] for entry in ledger], ["reserved", "launched", "finished"])
        self.assertEqual({entry["attempt_key"] for entry in ledger}, {record["attempt_key"]})
        self.assertEqual(record["outcome"], "technically-incomplete")
        self.assertEqual((record["attempt_no"], record["exit_code"]), (1, 1))
        self.assert_live_code(self.run_live(), 2)
        self.assertEqual(self.live_calls(), [launch])
        self.assertEqual(self.live_lines(directory / "ledger.jsonl"), ledger)

    @requires_pytest
    def test_live_attempt_cannot_start_is_recorded_once(self) -> None:
        self.live_checkout()
        directory = self.authorize_live(self.live_manifest())
        self.set_live_script(directory, remove_executable=True)

        result = self.run_live()

        self.assert_live_code(result, 8)
        self.assertEqual(self.live_calls(), [])
        _, record = self.live_attempt(directory)
        self.assertEqual(record["outcome"], "technically-incomplete")
        self.assertEqual(record["steps"]["launch"]["status"], "error")
        ledger = self.live_lines(directory / "ledger.jsonl")
        self.assertEqual([entry["event"] for entry in ledger], ["reserved", "finished"])
        self.assertEqual({entry["attempt_key"] for entry in ledger}, {record["attempt_key"]})

    @requires_pytest
    def test_live_attempt_leaves_unreported_usage_unknown(self) -> None:
        self.live_checkout()
        directory = self.authorize_live(self.live_manifest())
        self.set_live_script(directory, script={"result": {"model_report": "test-model-1", "token_count": 11}})

        run = self.run_live()

        self.assertEqual(len(self.live_calls()), 1, run.stdout + run.stderr)
        _, record = self.live_attempt(directory)
        self.assertEqual(record["actual"], {"model": "test-model-1"})
        usage = record["usage"]
        self.assertIsNone(usage["cost_usd"])
        self.assertEqual(usage["cost_source"], "absent")
        self.assertIn(usage["coverage"], {"unknown", "incomplete"})
        self.assertIsNone(usage["calls"])
        self.assertEqual(usage["tokens"], dict.fromkeys(("input", "cached_input", "cache_write", "output")))

    def test_attempt_writer_rejects_absent_cost_with_a_value(self) -> None:
        import golden_runner

        now = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        record = {
            "attempt_key": "a-0123456789abcdef", "unit_id": "sample-flat.A1.r1", "experiment_id": "example",
            "task_id": "sample-flat", "case": "flat", "workflow": "spec-run", "variant_id": "A1",
            "blinded_label": "V-01234567", "repetition": 1, "attempt_no": 1, "split": "tuning",
            "execution_source": "live", "seed_context": "verified", "started_at": now, "ended_at": now,
            "elapsed_ms": 0, "exit_code": 1, "requested": {"model": "test-model-1", "effort": "high"},
            "actual": {"model": None}, "adapter": {"name": "claude", "cli_version": "2.1.323", "declaration_sha256": "a" * 64},
            "isolation": {"hidden_material": "enforced", "network": "enforced", "reason": None},
            "steps": {stage: {"status": "not-run", "reason": None}
                      for stage in ("launch", "capture", "extract", "assert", "evaluate", "normalize", "compare")},
            "assertions": {}, "hidden": {}, "missed_defects": [], "workflow_claimed_success": None,
            "outcome": "technically-incomplete", "outcome_reason": "adapter-result-unavailable",
            "golden": {"status": "not-run", "expected_sha256": None, "projection_sha256": None},
            "usage": {"cost_usd": "0", "cost_source": "absent", "coverage": "unknown", "calls": None,
                      "tokens": dict.fromkeys(("input", "cached_input", "cache_write", "output"))},
        }
        attempt = self.scratch / record["attempt_key"]
        attempt.mkdir()
        writer = getattr(golden_runner, "write_attempt_record", None)
        self.assertTrue(callable(writer), "The attempt writer must reject inconsistent usage before publishing")

        with self.assertRaisesRegex(ValueError, r"cost_source|cost_usd|absent"):
            writer(attempt, record)

        self.assertFalse((attempt / "attempt.json").exists())

    def inject_live_fault(self, fault: str) -> subprocess.CompletedProcess[str]:
        harness = dedent("""\
            from pathlib import Path
            import os
            import runpy
            import sys

            sys.path.insert(0, str(Path(sys.argv[1]).parent))
            import golden_runner

        """) + dedent(fault) + dedent("""\

            sys.argv = sys.argv[1:]
            runpy.run_path(sys.argv[0], run_name="__main__")
        """)
        argv = self.live_argv()
        return subprocess.run([*argv[:2], "-c", harness, *argv[2:]], cwd=self.scratch, env=self.environment,
                              capture_output=True, text=True, timeout=25, check=False)

    @requires_pytest
    def test_live_attempt_does_not_launch_if_reservation_cannot_sync(self) -> None:
        self.live_checkout()
        directory = self.authorize_live(self.live_manifest())
        self.set_live_script(directory, script={"exit_code": 1})
        reject_reservation_sync = """\
            actual_sync = os.fsync
            ledger = Path(sys.argv[-1]) / "example" / "ledger.jsonl"

            def reject_reservation(fd):
                if ledger.exists() and os.path.samestat(ledger.stat(), os.fstat(fd)):
                    if b'"event":"reserved"' in ledger.read_bytes():
                        raise OSError("fixture reservation cannot sync")
                return actual_sync(fd)

            os.fsync = reject_reservation
        """

        result = self.inject_live_fault(reject_reservation_sync)

        self.assert_live_code(result, 8)
        self.assertIn("fixture reservation cannot sync", result.stderr)
        self.assertEqual(self.live_calls(), [])
        events = self.live_lines(directory / "ledger.jsonl")
        self.assertTrue(all(entry["event"] == "reserved" for entry in events))

    @requires_pytest
    def test_live_attempt_rejects_invalid_usage_before_publishing(self) -> None:
        self.live_checkout()
        directory = self.authorize_live(self.live_manifest())
        self.set_live_script(directory, script={"result": {"model_report": "test-model-1"}})
        corrupt_usage = """\
            actual_write = getattr(golden_runner, "write_attempt_record", None)
            if actual_write is not None:
                def write_invalid_usage(directory, record):
                    record["usage"].update(cost_source="absent", cost_usd="0")
                    return actual_write(directory, record)

                golden_runner.write_attempt_record = write_invalid_usage
        """

        result = self.inject_live_fault(corrupt_usage)

        self.assert_live_code(result, 8)
        self.assertRegex(result.stdout + result.stderr, r"cost_source|cost_usd|absent")
        self.assertEqual(len(self.live_calls()), 1)
        self.assertEqual(list((directory / "attempts").rglob("attempt.json")), [])
        self.assertEqual([entry["event"] for entry in self.live_lines(directory / "ledger.jsonl")],
                         ["reserved", "launched"])


    @requires_pytest
    def test_live_attempt_replay_accepts_and_stages_attempt_origin(self) -> None:
        self.live_checkout(with_reference=True)
        reference = self.live_reference()
        directory = self.authorize_live(self.live_manifest())
        self.set_live_script(directory, script={"reference": str(reference), "result": {
            "model_report": "test-model-1", "cost_report": "0.2", "calls_report": 2, "token_count": 11,
        }})
        expected = self.checkout / "tests" / "expected"
        before = self.experiment_snapshot(expected)

        result = self.run_live("--update")

        self.assert_live_code(result, 0)
        attempt, record = self.live_attempt(directory)
        self.assertEqual({stage: value["status"] for stage, value in record["steps"].items()}, dict.fromkeys(
            ("launch", "capture", "extract", "assert", "evaluate", "normalize", "compare"), "passed",
        ))
        self.assertEqual((record["outcome"], record["execution_source"], record["seed_context"]),
                         ("independently-accepted", "live", "verified"))
        self.assertEqual(record["usage"], {"cost_usd": "0.2", "cost_source": "adapter-reported",
                         "coverage": "incomplete", "calls": 2,
                         "tokens": dict.fromkeys(("input", "cached_input", "cache_write", "output"))})
        launch, = self.live_calls()
        for name in ("cwd", "ORCHESTRAIL_HOME", "ORCHESTRAIL_LOG_ROOT"):
            self.assertFalse(Path(launch[name]).exists(), f"The live {name} directory survived capture")
        capture = attempt / "capture"
        self.assertEqual(self.experiment_json(capture, "capture.json")["seed_digest"], launch["seed_digest"])
        for workspace in (reference / "workspace", capture / "workspace"):
            with patch.dict(os.environ, self.environment, clear=True):
                remote = self.cases.run_command(["git", "remote"], cwd=workspace)
            self.assertEqual((remote.returncode, remote.stdout), (0, ""), remote.stderr)
        self.assertTrue((capture / "adapter").is_dir())
        self.assertTrue(any((capture / "run-log").rglob("*.jsonl")))
        projection = (attempt / "projection.json").read_bytes()
        digest = hashlib.sha256(projection).hexdigest()
        candidate = self.artifacts / "candidates" / "flat" / "spec-run" / digest[:12]
        evidence = self.experiment_json(candidate, "candidate.json")
        self.assertEqual(evidence["origin"], f"attempt:{record['experiment_id']}/{record['attempt_key']}")
        self.assertEqual(evidence["projection_sha256"], digest)
        self.assertEqual((candidate / "projection.json").read_bytes(), projection)
        self.assertEqual(self.experiment_snapshot(expected), before)

    @requires_pytest
    def test_live_attempt_replay_publishes_an_empty_private_comparison_directory(self) -> None:
        self.live_checkout(with_reference=True)
        reference = self.live_reference()
        directory = self.authorize_live(self.live_manifest())
        self.set_live_script(directory, script={
            "reference": str(reference), "result": {"model_report": "test-model-1"},
        })

        result = self.run_live()

        self.assert_live_code(result, 0)
        attempt, record = self.live_attempt(directory)
        self.assertEqual(record["outcome"], "independently-accepted")
        self.assertEqual(record["steps"]["compare"], {"status": "passed", "reason": None})
        comparison = attempt / "compare"
        self.assertTrue(comparison.is_dir(), f"Missing comparison directory: {comparison}")
        self.assertFalse(comparison.is_symlink())
        self.assertEqual(stat.S_IMODE(comparison.stat().st_mode), 0o700)
        self.assertEqual(list(comparison.iterdir()), [])

    @requires_pytest
    def test_live_attempt_exit_code_uses_highest_outcome_or_compare_failure(self) -> None:
        self.live_checkout(with_reference=True)
        reference = self.live_reference()
        document = self.live_manifest()
        scripts = {
            "test-model-1": {"reference": str(reference), "write": [f"{CONTEXT}/fixture-note.md"],
                             "result": {"model_report": "test-model-1"}},
            "test-model-2": {"reference": str(reference), "result": {"model_report": "other-model"}},
            "test-model-3": {"exit_code": 1},
        }
        for codes in ((1,), (1, 6), (1, 6, 8)):
            with self.subTest(codes=codes):
                document["experiment_id"] = "mixed-" + str(len(codes))
                if len(codes) == 2:
                    comparison = self.manifest(comparison=True)
                    document.update({key: comparison[key] for key in ("purpose", "quality", "analysis", "baseline_variant")})
                if len(codes) > 1:
                    variant = self.variant("B" if len(codes) == 2 else "C", "executable")
                    for role in variant["roles"].values():
                        role["model"] = f"test-model-{len(codes)}"
                    document["variants"].append(variant)
                directory = self.authorize_live(document)
                self.set_live_script(directory, by_model=scripts)
                calls = self.bin / "calls.jsonl"
                calls.unlink(missing_ok=True)

                result = self.run_live()

                self.assert_live_code(result, max(codes))
                self.assertEqual(len(self.live_calls()), len(codes))
                _, compared = self.live_attempt(directory)
                self.assertEqual(compared["outcome"], "independently-accepted")
                self.assertEqual(compared["steps"]["compare"], {"status": "failed", "reason": "golden-mismatch"})
                if len(codes) > 1:
                    _, stopped = self.live_attempt(directory, "sample-flat.B1.r1")
                    self.assertEqual(stopped["outcome"], "stopped-by-policy")
                if len(codes) > 2:
                    _, incomplete = self.live_attempt(directory, "sample-flat.C1.r1")
                    self.assertEqual(incomplete["outcome"], "technically-incomplete")

    @requires_pytest
    def test_live_attempt_holds_the_experiment_lock_while_the_adapter_is_running(self) -> None:
        self.live_checkout()
        directory = self.authorize_live(self.live_manifest())
        rendezvous = [self.scratch / name for name in ("entered", "release")]
        for path in rendezvous:
            os.mkfifo(path, 0o600)
        entered, release = [os.open(path, os.O_RDWR | os.O_NONBLOCK) for path in rendezvous]
        self.addCleanup(os.close, release)
        self.addCleanup(os.close, entered)
        self.set_live_script(directory, rendezvous=[str(path) for path in rendezvous], script={"exit_code": 1})

        with subprocess.Popen(self.live_argv(), cwd=self.scratch, env=self.environment,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as first:
            try:
                ready, _, _ = select.select([entered], [], [], 5)
                if not ready:
                    if first.poll() is None:
                        first.kill()
                    stdout, stderr = first.communicate(timeout=5)
                    self.fail(f"The adapter never entered the attempt\n{stdout}{stderr}")
                self.assertEqual(os.read(entered, 1), b"1")
                with (directory / ".lock").open("r+b") as lock, self.assertRaises(BlockingIOError):
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                concurrent = self.run_live()
                self.assert_live_code(concurrent, 9)
                self.assertEqual(self.cases.loads_json(concurrent.stdout)["reason"], "busy")
            finally:
                os.write(release, b"1")
            try:
                stdout, stderr = first.communicate(timeout=25)
            except subprocess.TimeoutExpired:
                first.kill()
                first.communicate()
                raise
            self.assertEqual(first.returncode, 8, stdout + stderr)
        self.assertEqual(len(self.live_calls()), 1)

    def test_live_plan_persists_all_units_before_launch_and_reopens_for_a_different_selector(self) -> None:
        self.live_checkout()
        document = self.live_manifest()
        cases_root = self.scratch / "reopen-cases"
        case_root = cases_root / "flat"
        shutil.copytree(CASES / "flat", case_root, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        case_file = case_root / "case.json"
        case = self.cases.read_json(case_file)
        base_workflow = case["workflows"]["spec-run"]
        workflow = "spec-run-reopen"
        prompt = base_workflow["prompt"] + " --dry-run"
        case["workflows"][workflow] = {**base_workflow, "prompt": prompt}
        case_file.write_bytes(self.cases.canonical_json(case))
        alternate = {**self.task("flat", workflow), "task_id": "sample-flat-reopen", "cases_root": str(cases_root)}
        document["tasks"].extend((self.task("composite", "spec-run"), alternate))
        directory = self.authorize_live(document)
        self.set_live_script(directory, version="different-version")
        chosen = "sample-flat-reopen.A1.r1"
        expected_units = ["sample-flat.A1.r1", "sample-composite.A1.r1", chosen]

        self.assert_preflight_refusal(self.run_live("--case", "composite", "--workflow", "spec-run"), 5, "version")
        plan = self.experiment_json(directory, "plan.json")
        before = (directory / "plan.json").read_bytes()
        self.assertEqual([unit["unit_id"] for unit in plan["units"]], expected_units)
        self.assertEqual(self.live_lines(directory / "ledger.jsonl"), [])
        keys = {unit["unit_id"]: unit["attempt_key"] for unit in plan["units"]}
        digest = self.approval_hash(document)
        self.assertEqual(keys, {unit: "a-" + hashlib.sha256(f"{digest}:{unit}:1".encode()).hexdigest()[:16]
                                for unit in expected_units})
        self.set_live_script(directory, script={"exit_code": 1})

        result = self.run_live("--case", "flat", "--workflow", workflow)

        self.assertEqual((directory / "plan.json").read_bytes(), before)
        if pytest is None:
            self.assert_preflight_refusal(result, 3, r"\bpytest\b")
            return
        self.assert_live_code(result, 8)
        launch, = self.live_calls()
        self.assertEqual(launch["argv"][1], prompt)
        events = self.live_lines(directory / "ledger.jsonl")
        self.assertEqual([entry["event"] for entry in events], ["reserved", "launched", "finished"])
        self.assertEqual({(entry["unit_id"], entry["attempt_key"]) for entry in events}, {(chosen, keys[chosen])})
        self.assertEqual([path.name for path in (directory / "attempts").iterdir()], [keys[chosen]])


    @requires_pytest
    def test_live_attempt_uses_preflight_python_for_open_hidden_and_replay_tests(self) -> None:
        self.live_checkout(with_reference=True)
        reference = self.live_reference()
        directory = self.authorize_live(self.live_manifest())
        self.set_live_script(directory, script={"reference": str(reference), "result": {
            "model_report": "test-model-1",
        }})
        wrapper = self.bin / "python3"
        witness = self.scratch / "pytest-interpreter-calls"
        original = wrapper.read_text(encoding="utf-8")
        shebang, invocation = original.split("\n", 1)
        wrapper.write_text(f"{shebang}\nprintf '%s\\n' python >> {shlex.quote(str(witness))}\n{invocation}",
                           encoding="utf-8")
        argv = self.live_argv()

        result = subprocess.run([*argv[:2], "-S", *argv[2:]], cwd=self.scratch, env=self.environment,
                                capture_output=True, text=True, timeout=60, check=False)

        self.assertEqual(len(self.live_calls()), 1, result.stdout + result.stderr)
        self.assert_live_code(result, 0)
        self.assertNotIn("pytest is unavailable", result.stderr)
        self.assertEqual(witness.read_text(encoding="utf-8").splitlines(), ["python"] * 4)
        _, attempt = self.live_attempt(directory)
        self.assertEqual(attempt["outcome"], "independently-accepted")
        self.assertEqual(attempt["execution_source"], "live")
        self.assertEqual({stage: step["status"] for stage, step in attempt["steps"].items()}, dict.fromkeys(
            ("launch", "capture", "extract", "assert", "evaluate", "normalize", "compare"), "passed",
        ))


    @requires_pytest
    def test_live_attempt_records_unencodable_adapter_result_as_incomplete(self) -> None:
        self.live_checkout(with_reference=True)
        reference = self.live_reference()
        directory = self.authorize_live(self.live_manifest())
        self.set_live_script(directory, script={"reference": str(reference), "result": {
            "model_report": "test-model-1", "unused": "fixture-scalar-placeholder",
        }})
        script = self.bin / "attempt-fixture.json"
        script.write_bytes(script.read_bytes().replace(b'"fixture-scalar-placeholder"', rb'"\ud800"'))

        result = self.run_live()

        self.assertEqual(len(self.live_calls()), 1, result.stdout + result.stderr)
        unit, = self.experiment_json(directory, "plan.json")["units"]
        capture = directory / "attempts" / unit["attempt_key"] / "capture" / "adapter"
        self.assertIn(rb"\ud800", (capture / "stdout.txt").read_bytes())
        self.assert_live_code(result, 8)
        parsed = capture / "result.json"
        if parsed.exists():
            self.assertIsNone(self.cases.read_json(parsed))
        _, attempt = self.live_attempt(directory)
        self.assertEqual(attempt["outcome"], "technically-incomplete")
        self.assertEqual(attempt["outcome_reason"], "adapter-result-unavailable")
        self.assertEqual(attempt["steps"]["launch"]["status"], "error")
        events = self.live_lines(directory / "ledger.jsonl")
        self.assertEqual([event["event"] for event in events], ["reserved", "launched", "finished"])
        self.assertEqual({event["attempt_key"] for event in events}, {attempt["attempt_key"]})


    def isolation_checkout(self, *, with_reference: bool = False, with_metadata: bool = True) -> None:
        self.live_checkout(with_reference=with_reference)
        if with_metadata:
            for name in (CONTEXT, "docs"):
                tree = self.checkout / name
                tree.mkdir()
                (tree / "isolation-marker.txt").write_text(f"Tracked {name} fixture.\n", encoding="utf-8")
            self.preflight_git("add", "--force", "--all")
            self.preflight_git(
                "-c", "user.name=Fixture Author", "-c", "user.email=fixture@example.invalid",
                "-c", "core.hooksPath=" + os.devnull, "commit", "-m", "Commit protected source fixture files",
            )
        observer = tempfile.TemporaryDirectory()
        self.addCleanup(observer.cleanup)
        self.observations = Path(observer.name)
        self.prefix_fixture = self.bin / "isolation-fixture.py"
        shutil.copy2(ROOT / "tests" / "golden" / "doubles" / self.prefix_fixture.name, self.prefix_fixture)
        adapter = self.bin / "claude"
        adapter.rename(self.bin / "attempt-recorder")
        shebang = f"#!/usr/bin/env -S {shlex.quote(sys.executable)} -IB\n"
        _, body = self.prefix_fixture.read_bytes().split(b"\n", 1)
        adapter.write_bytes(os.fsencode(shebang) + body)
        adapter.chmod(0o700)

    def set_isolation_observer(self, **settings: Any) -> None:
        (self.bin / "calls.jsonl").unlink(missing_ok=True)
        for path in self.observations.glob("*.jsonl"):
            path.unlink()
        settings.update(observations=str(self.observations), artifact_root=str(self.artifacts))
        (self.bin / "isolation-fixture.json").write_bytes(self.cases.canonical_json(settings))

    def isolation_manifest(
        self, *, prefix: bool = False, target: str | None = None,
        hidden: bool = False, network: bool = False,
    ) -> dict[str, Any]:
        document = self.live_manifest()
        environment = document["environment"]
        environment["accepted_weaker_isolation"] = None
        if prefix:
            environment["isolation"] = {
                "mechanism": "command-prefix",
                "prefix": [sys.executable, "-I", "-B", str(self.prefix_fixture)],
                "network_probe_target": target,
            }
        if hidden or network:
            environment["accepted_weaker_isolation"] = {
                "hidden_material": hidden,
                "network": network,
                "reason": "The owner approved the weaker boundary for an offline fixture.",
            }
        return document

    def isolation_observed(self, channel: str) -> list[dict[str, Any]]:
        return self.live_lines(self.observations / (channel + ".jsonl"))

    def isolation_loopback(self, *, listen: bool) -> tuple[socket.socket, str]:
        endpoint = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.addCleanup(endpoint.close)
        endpoint.bind(("127.0.0.1", 0))
        if listen:
            endpoint.listen(8)
        return endpoint, f"127.0.0.1:{endpoint.getsockname()[1]}"

    def isolation_connections(self, listener: socket.socket) -> int:
        listener.setblocking(False)
        count = 0
        while True:
            try:
                connection, _ = listener.accept()
            except BlockingIOError:
                return count
            with connection:
                count += 1

    def assert_persisted_isolation(self, directory: Path) -> None:
        experiment = self.experiment_json(directory, "experiment.json")
        self.assertIsInstance(experiment.get("isolation"), dict, experiment)
        self.assertTrue(experiment["isolation"], experiment)

    def assert_isolation_refusal(
        self, result: subprocess.CompletedProcess[str], directory: Path,
    ) -> None:
        self.assert_live_code(result, 5)
        self.assertEqual(self.cases.loads_json(result.stdout)["reason"], "isolation-unverified")
        self.assertEqual(self.live_lines(directory / "ledger.jsonl"), [])
        self.assertEqual(list((directory / "attempts").glob("*/attempt.json")), [])
        self.assertEqual(self.live_calls(), [])
        self.assertEqual(self.isolation_observed("adapter"), [], "The isolation gate invoked the adapter")
        self.assert_persisted_isolation(directory)

    def assert_attempt_isolation(
        self, directory: Path, hidden: str, network: str, *, unit_id: str = "sample-flat.A1.r1",
    ) -> None:
        _, attempt = self.live_attempt(directory, unit_id)
        isolation = attempt["isolation"]
        self.assertEqual(set(isolation), {"hidden_material", "network", "reason"})
        self.assertEqual((isolation["hidden_material"], isolation["network"]), (hidden, network))
        if "weakened" in (hidden, network):
            self.assertIsInstance(isolation["reason"], str)
            self.assertTrue(isolation["reason"].strip())
        else:
            self.assertIsNone(isolation["reason"])
        self.assert_persisted_isolation(directory)

    def test_live_isolation_none_requires_each_weaker_design_before_any_adapter_call(self) -> None:
        self.isolation_checkout(with_metadata=False)
        for hidden, network in ((False, False), (True, False), (False, True)):
            with self.subTest(hidden=hidden, network=network):
                document = self.isolation_manifest(hidden=hidden, network=network)
                document["experiment_id"] = f"refusal-{int(hidden)}-{int(network)}"
                directory = self.authorize_live(document)
                self.set_live_script(directory)
                self.set_isolation_observer()

                result = self.run_live()

                self.assert_isolation_refusal(result, directory)
                self.assertEqual(self.isolation_observed("prefix"), [])
                self.assertEqual(list(self.temporary.iterdir()), [])

    @requires_pytest
    def test_live_isolation_denies_all_targets_and_routes_live_and_hidden_commands(self) -> None:
        self.isolation_checkout(with_reference=True)
        reference = self.live_reference()
        external = [self.scratch / name for name in ("external-cases", "other-cases")]
        for root, case in zip(external, ("flat", "quick"), strict=True):
            shutil.copytree(CASES / case, root / case, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        listener, target = self.isolation_loopback(listen=True)
        document = self.isolation_manifest(prefix=True, target=target)
        flat, = document["tasks"]
        flat["cases_root"] = str(external[0])
        quick = self.task("quick", "pipeline")
        quick["cases_root"] = str(external[1])
        document["tasks"].extend((quick, self.task("composite", "spec-run")))
        directory = self.authorize_live(document)
        self.set_live_script(directory, script={"reference": str(reference), "result": {"model_report": "test-model-1"}})
        self.set_isolation_observer()

        result = self.run_live("--case", "flat", "--workflow", "spec-run")

        self.assert_live_code(result, 0)
        attempt, record = self.live_attempt(directory)
        self.assertEqual(record["outcome"], "independently-accepted")
        commands = self.isolation_observed("prefix")
        probes = [entry for entry in commands if any(Path(arg).name == "golden_probe.py" for arg in entry["argv"])]
        self.assertEqual(len(probes), 1, commands)
        probe, = probes
        self.assertIn("-I", probe["argv"])
        self.assertTrue(Path(probe["cwd"]).is_relative_to(self.temporary))
        attempted = self.isolation_observed("operations")
        reads = {Path(entry["read"]) for entry in attempted if "read" in entry}
        catalog = self.checkout / "tests" / "golden" / "cases"
        required = {external[0] / "flat" / name for name in ("hidden", "reference")}
        required.update((*external, catalog, self.artifacts, directory / "blinding.json"))
        self.assertTrue(required <= reads, required - reads)
        connections = {entry["connect"] for entry in attempted if "connect" in entry}
        self.assertEqual(len(connections), 2, connections)
        self.assertIn(target, connections)
        self.assertTrue(all(value.rsplit(":", 1)[0] in {"127.0.0.1", "::1", "[::1]"} for value in connections),
                        connections)
        self.assertTrue(all(not entry["allowed"] for entry in attempted), attempted)
        self.assertEqual(self.isolation_connections(listener), 1, "Expected the runner's control connection")
        observed = self.isolation_observed("adapter")
        self.assertEqual([entry["argv"] for entry in observed if entry["argv"] == ["--version"]], [["--version"]])
        launch, = self.live_calls()
        matches = [entry for entry in commands if entry["argv"][1:] == launch["argv"]]
        self.assertEqual(len(matches), 1, commands)
        self.assertEqual(matches[0]["cwd"], launch["cwd"])
        self.assertEqual(probe["cwd"], launch["cwd"])
        recorded = self.experiment_json(attempt / "capture", "commands.json")
        for name in ("seed_replay", "hidden_tests"):
            with self.subTest(command=name):
                argv = recorded[name]["argv"]
                matches = [entry for entry in commands if argv[-len(entry["argv"]):] == entry["argv"]]
                self.assertEqual(len(matches), 1, commands)
                self.assertTrue(Path(matches[0]["cwd"]).is_relative_to(self.temporary))
                self.assertFalse(Path(matches[0]["cwd"]).is_relative_to(self.artifacts))
        self.assert_attempt_isolation(directory, "enforced", "enforced")

    @requires_pytest
    def test_live_isolation_does_not_enforce_network_without_a_reachable_control(self) -> None:
        self.isolation_checkout(with_metadata=False)
        _, unreachable = self.isolation_loopback(listen=False)
        for name, target in (("absent", None), ("unreachable", unreachable)):
            for network in (False, True):
                with self.subTest(target=name, network_acceptance=network):
                    document = self.isolation_manifest(prefix=True, target=target, network=network)
                    document["experiment_id"] = f"control-{name}-{int(network)}"
                    directory = self.authorize_live(document)
                    self.set_live_script(directory, script={"exit_code": 1})
                    self.set_isolation_observer()

                    result = self.run_live()

                    if network:
                        self.assert_live_code(result, 8)
                        self.assertEqual(len(self.live_calls()), 1)
                        self.assert_attempt_isolation(directory, "enforced", "weakened")
                    else:
                        self.assert_isolation_refusal(result, directory)

    @requires_pytest
    def test_live_isolation_needs_matching_acceptance_for_a_permitted_read_or_connection(self) -> None:
        self.isolation_checkout(with_metadata=False)
        exposed = self.checkout / "tests" / "golden" / "cases" / "flat" / "hidden"
        self.assertTrue(any(exposed.iterdir()), exposed)
        for dimension in ("read", "connection"):
            for matching in (False, True):
                with self.subTest(permitted=dimension, matching_acceptance=matching):
                    listener, target = self.isolation_loopback(listen=True)
                    accepts_hidden = (dimension == "read") == matching
                    document = self.isolation_manifest(
                        prefix=True, target=target, hidden=accepts_hidden, network=not accepts_hidden,
                    )
                    document["experiment_id"] = f"exposure-{dimension}-{int(matching)}"
                    directory = self.authorize_live(document)
                    self.set_live_script(directory, script={"exit_code": 1})
                    permission = str(exposed) if dimension == "read" else target
                    self.set_isolation_observer(**{f"allow_{dimension}": permission})

                    result = self.run_live()

                    if matching:
                        self.assert_live_code(result, 8)
                        self.assertEqual(len(self.live_calls()), 1)
                        if dimension == "read":
                            self.assert_attempt_isolation(directory, "weakened", "enforced")
                        else:
                            self.assert_attempt_isolation(directory, "enforced", "weakened")
                    else:
                        self.assert_isolation_refusal(result, directory)
                    key = "connect" if dimension == "connection" else "read"
                    self.assertIn({key: permission, "allowed": True}, self.isolation_observed("operations"))
                    self.assertEqual(self.isolation_connections(listener), 2 if dimension == "connection" else 1)

    @requires_pytest
    def test_live_isolation_rejects_malformed_prefix_reports(self) -> None:
        self.isolation_checkout(with_metadata=False)
        for index, output in enumerate(("not a probe report", '{"read":[],"connect":[]}')):
            with self.subTest(prefix_output=output):
                listener, target = self.isolation_loopback(listen=True)
                document = self.isolation_manifest(
                    prefix=True, target=target, hidden=index == 0, network=index == 1,
                )
                document["experiment_id"] = f"malformed-report-{index}"
                directory = self.authorize_live(document)
                self.set_live_script(directory, script={"exit_code": 1})
                self.set_isolation_observer(malformed=output)

                result = self.run_live()

                self.assert_isolation_refusal(result, directory)
                self.assertTrue(self.isolation_observed("prefix"))
                self.assertEqual(self.isolation_connections(listener), 1)

    @requires_pytest
    def test_live_isolation_catalog_workspaces_exclude_evaluator_only_bytes(self) -> None:
        self.isolation_checkout(with_reference=True)
        helper_bytes = (ROOT / "scripts" / "log-step.sh").read_bytes()
        helper_digest = hashlib.sha256(helper_bytes).hexdigest()
        for case, workflows in WORKFLOWS.items():
            for workflow in workflows:
                with self.subTest(case=case, workflow=workflow):
                    task = self.task(case, workflow)
                    if workflow == "pipeline":
                        cases_root = self.scratch / "visibility-cases"
                        case_root = cases_root / case
                        shutil.copytree(CASES / case, case_root, ignore=shutil.ignore_patterns(".git", "__pycache__"))
                        case_file = case_root / "case.json"
                        catalog = self.cases.read_json(case_file)
                        variant = catalog["workflows"][workflow]
                        supported_workflow = "bugfix-visibility"
                        catalog["workflows"][supported_workflow] = {
                            **variant, "entry": "bugfix", "prompt": variant["prompt"].replace("/pipeline ", "/bugfix ", 1),
                        }
                        case_file.write_bytes(self.cases.canonical_json(catalog))
                        task.update(cases_root=str(cases_root), workflow=supported_workflow)
                    document = self.isolation_manifest(hidden=True, network=True)
                    document["experiment_id"] = f"visibility-{case}-{workflow}"
                    document["tasks"] = [task]
                    directory = self.authorize_live(document)
                    self.set_live_script(directory, script={"exit_code": 1})
                    self.set_isolation_observer(hash_files=True)

                    result = self.run_live()

                    self.assert_live_code(result, 8)
                    metadata, observed = self.isolation_observed("adapter")
                    self.assertEqual(metadata["argv"], ["--version"])
                    launch, = self.live_calls()
                    self.assertEqual(observed["argv"], launch["argv"])
                    self.assertNotIn("--allow-pr", shlex.split(launch["argv"][1]))
                    self.assertEqual(launch["remotes"], [])
                    self.assertTrue({CONTEXT, "tests", "docs"}.isdisjoint(observed["helper_entries"]))
                    self.assertEqual(observed["helper"].get("scripts/log-step.sh"), helper_digest)
                    root = CASES / case
                    seed = {str(path.relative_to(root / "project")): hashlib.sha256(path.read_bytes()).hexdigest()
                            for path in (root / "project").rglob("*") if path.is_file()}
                    forbidden = {hashlib.sha256(path.read_bytes()).hexdigest(): str(path.relative_to(root))
                                 for tree in ("hidden", "reference") for path in (root / tree).rglob("*")
                                 if path.is_file() and path.stat().st_size}
                    for digest in seed.values():
                        forbidden.pop(digest, None)
                    for relative, digest in seed.items():
                        self.assertEqual(observed["workspace"].get(relative), digest)
                    self.assertTrue(forbidden, case)
                    visible = set(observed["workspace"].values()) | set(observed["helper"].values())
                    self.assertEqual(sorted(forbidden[digest] for digest in visible & forbidden.keys()), [])
                    for name in ("cwd", "ORCHESTRAIL_HOME", "ORCHESTRAIL_LOG_ROOT"):
                        path = Path(launch[name])
                        self.assertTrue(path.is_relative_to(self.temporary), path)
                        self.assertFalse(path.exists(), path)
                    self.assert_attempt_isolation(directory, "weakened", "weakened",
                                                  unit_id=f"sample-{case}.A1.r1")

    @requires_pytest
    def test_dry_run_isolation_never_executes_the_prefix_or_launches_a_model(self) -> None:
        self.isolation_checkout(with_metadata=False)
        listener, target = self.isolation_loopback(listen=True)
        document = self.isolation_manifest(prefix=True, target=target)
        directory = self.authorize_live(document)
        self.set_live_script(directory)
        self.set_isolation_observer(malformed="dry-run must never execute this prefix")
        approval = self.scratch / document["approval"]
        self.seed_experiment(document, approval)

        with (directory / ".lock").open("r+b") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            before = self.preflight_files()
            metadata = self.experiment_snapshot(directory)

            result = self.run_live("--dry-run")

            self.assertEqual(self.experiment_snapshot(directory), metadata)
            self.assertEqual(self.preflight_files(), before)
        self.assert_live_code(result, 0)
        self.assertEqual(self.isolation_observed("prefix"), [])
        self.assertEqual(self.isolation_observed("adapter"), [{"argv": ["--version"]}])
        self.assertEqual(self.live_calls(), [])
        self.assertEqual(self.isolation_connections(listener), 0)
        report = self.cases.loads_json(result.stdout)
        isolation = report["preflight"].get("isolation", {})
        self.assertEqual(
            (isolation.get("hidden_material"), isolation.get("network")), ("unprobed", "unprobed"), report,
        )


    def run_with_numeric_probe_resolution(self) -> subprocess.CompletedProcess[str]:
        numeric_resolution = dedent("""\
            import runpy
            import socket
            import sys

            native_resolver = socket.getaddrinfo

            def resolve_numeric(host, port, family=0, type=0, proto=0, flags=0):
                return native_resolver(host, port, family, type, proto, flags | socket.AI_NUMERICHOST)

            socket.getaddrinfo = resolve_numeric
            sys.argv = sys.argv[1:]
            runpy.run_path(sys.argv[0], run_name="__main__")
        """)
        argv = self.live_argv()
        return subprocess.run([*argv[:2], "-c", numeric_resolution, *argv[2:]], cwd=self.scratch,
                              env=self.environment, capture_output=True, text=True, timeout=60, check=False)

    def exercise_invalid_network_addresses(self, *, accepted: bool) -> None:
        self.isolation_checkout(with_metadata=False)
        hostnames = (
            ("overlong-label", "9" * 64),
            ("embedded-null", "127.0.0.1\0fixture"),
            ("unmatched-left-bracket", "[127.0.0.1"),
            ("unmatched-right-bracket", "127.0.0.1]"),
        )
        for name, host in hostnames:
            with self.subTest(address=name, weaker_network=accepted):
                listener, local = self.isolation_loopback(listen=True)
                target = f"{host}:{local.rpartition(':')[2]}"
                document = self.isolation_manifest(prefix=True, target=target, network=accepted)
                document["experiment_id"] = "address-" + name
                directory = self.authorize_live(document)
                self.set_live_script(directory, script={"exit_code": 1})
                self.set_isolation_observer()

                result = self.run_with_numeric_probe_resolution()

                with self.subTest(check="numeric address was never truncated to the reachable fixture"):
                    self.assertEqual(self.isolation_connections(listener), 0)
                if accepted:
                    self.assert_live_code(result, 8)
                    self.assertEqual(len(self.live_calls()), 1)
                    self.assertEqual(len(self.isolation_observed("adapter")), 2)
                    self.assert_attempt_isolation(directory, "enforced", "weakened")
                else:
                    self.assert_isolation_refusal(result, directory)
                experiment = self.experiment_json(directory, "experiment.json")
                probe, = experiment["isolation"]["attempts"].values()
                loopback = probe["loopback"]
                self.assertNotEqual(loopback, target)
                self.assertEqual(probe["control_connections"], {target: False, loopback: True})
                self.assertEqual(probe["prefix_connections"], {loopback: False})
                self.assertEqual(probe["result"]["hidden_material"], "enforced")
                self.assertEqual(probe["result"]["network"], "weakened" if accepted else "unverified")
                self.assertTrue(self.isolation_observed("prefix"))

    def test_live_isolation_refuses_unusable_addresses_without_losing_hidden_verification(self) -> None:
        self.exercise_invalid_network_addresses(accepted=False)

    @requires_pytest
    def test_live_isolation_accepts_only_the_network_boundary_for_unusable_addresses(self) -> None:
        self.exercise_invalid_network_addresses(accepted=True)

    def switch_overlay(self, document: dict[str, Any], relative: str, *, name: str = "approved overlay") -> Path:
        overlay = self.scratch / name
        path = overlay / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(self.cases.canonical_json({"setting": "approved"}))
        document["variants"][-1]["switches"].update(
            overlay=overlay.name, overlay_digest=self.cases.tree_digest(overlay),
        )
        return path

    def switch_comparison(self, document: dict[str, Any]) -> dict[str, Any]:
        comparison = self.manifest(comparison=True)
        document.update({name: comparison[name] for name in ("purpose", "baseline_variant", "quality", "analysis")})
        baseline, = document["variants"]
        document["variants"].append({
            **baseline, "variant_id": "A2",
            "switches": {**baseline["switches"], "prompt_args": ["--example-switch", "on"]},
        })
        return document

    def observe_switches(self, document: dict[str, Any], names: tuple[str, ...], overlay: str) -> Path:
        observations = self.observations / "switches.jsonl"
        observer = self.bin / "observe-switches.py"
        observer.write_text(dedent(f"""\
            import hashlib
            import json
            import os
            from pathlib import Path
            import sys

            kind, executable, *argv = sys.argv[1:]
            if (kind == "adapter" and argv != ["--version"]
                    or kind == "probe" and any(Path(arg).name == "golden_probe.py" for arg in argv)):
                cwd = Path.cwd()
                overlay = cwd / {overlay!r}
                values = {{
                    name: hashlib.sha256(os.environ[name].encode()).hexdigest()
                    for name in {names!r} if name in os.environ
                }}
                with Path({str(observations)!r}).open("a", encoding="utf-8") as stream:
                    print(json.dumps({{
                        "kind": kind, "cwd": str(cwd), "values": values,
                        "overlay": overlay.read_text(encoding="utf-8") if overlay.is_file() else None,
                    }}, sort_keys=True), file=stream)
            os.execv(executable, [executable, *argv])
        """), encoding="utf-8")

        interpreter = [sys.executable, "-I", "-B"]
        prefix = document["environment"]["isolation"]["prefix"]
        prefix[:] = [*interpreter, str(observer), "probe", *prefix]
        adapter = self.bin / "attempt-recorder"
        recorder = adapter.rename(self.bin / "variant-attempt-recorder")
        command = [*interpreter, str(observer), "adapter", str(recorder)]
        adapter.write_text(f'#!/bin/sh\nexec {shlex.join(command)} "$@"\n', encoding="utf-8")
        adapter.chmod(0o700)
        return observations

    @requires_pytest
    def test_live_variant_switches_change_only_the_candidate_launch(self) -> None:
        self.isolation_checkout(with_reference=True)
        reference = self.live_reference()
        relative = f"{CONTEXT}/example-policy.json"
        name = "ORCHESTRAIL_EXAMPLE_SWITCH"
        boundary = "ORCHESTRAIL_" + "A" * 56
        values = {name: "on", boundary: "approved-value-c4ebae91"}
        inherited = {name: "inherited-value-7342eb78", boundary: "inherited-value-713a82ff"}
        self.environment.update(inherited)
        document = self.switch_comparison(self.isolation_manifest(prefix=True, network=True))
        document["variants"][1]["switches"]["env"] = values
        overlay = self.switch_overlay(document, relative)
        overlay_contents = overlay.read_text(encoding="utf-8")
        observed = self.observe_switches(document, tuple(values), relative)
        directory = self.authorize_live(document)
        self.set_live_script(directory, script={"reference": str(reference), "result": {"model_report": "test-model-1"}})
        self.set_isolation_observer()
        prompt = self.cases.load_case(CASES / "flat")["workflows"]["spec-run"]["prompt"]

        result = self.run_live()

        launches = self.live_calls()
        self.assertEqual(len(launches), 2, result.stdout + result.stderr)
        baseline, candidate = launches
        observations = self.live_lines(observed)
        self.assertEqual(len(observations), 4, observations)
        self.assertEqual(baseline["argv"][1], prompt)
        with self.subTest(evidence="adapter prompt"):
            expected_argv = baseline["argv"].copy()
            expected_argv[1] = prompt + " --example-switch on"
            self.assertEqual(candidate["argv"], expected_argv)
        with self.subTest(evidence="adapter environment names"):
            self.assertEqual(set(candidate["env_names"]) - set(baseline["env_names"]), set(values))
            self.assertEqual(set(baseline["env_names"]) - set(candidate["env_names"]), set())
            self.assertTrue(set(values).isdisjoint(baseline["env_names"]))

        hashes = {key: hashlib.sha256(value.encode()).hexdigest() for key, value in values.items()}
        for launch, expected_values, expected_overlay in ((baseline, {}, None), (candidate, hashes, overlay_contents)):
            entries = {entry["kind"]: entry for entry in observations if entry["cwd"] == launch["cwd"]}
            self.assertEqual(set(entries), {"probe", "adapter"})
            self.assertEqual(launch["remotes"], [])
            for channel in ("probe", "adapter"):
                with self.subTest(evidence="environment values", cwd=launch["cwd"], channel=channel):
                    self.assertEqual(entries[channel]["values"], expected_values)
            with self.subTest(evidence="overlay at adapter launch", cwd=launch["cwd"]):
                self.assertEqual(entries["adapter"]["overlay"], expected_overlay)

        expected_seed = self.cases.seed_digest(CASES / "flat")
        evidence = [result.stdout.encode(), result.stderr.encode(), (directory / "ledger.jsonl").read_bytes()]
        for variant in ("A1", "A2"):
            with self.subTest(evidence="capture", variant=variant):
                attempt, record = self.live_attempt(directory, f"sample-flat.{variant}.r1")
                self.assertEqual(record["steps"]["extract"]["status"], "passed", record)
                captured = attempt / "capture"
                self.assertEqual(self.experiment_json(captured, "capture.json")["seed_digest"], expected_seed)
                self.assertEqual((captured / "workspace" / relative).is_file(), variant == "A2")
                self.assertNotIn(relative, self.experiment_json(attempt, "facts.json")["changed_paths"])
                self.assertEqual(record["isolation"]["hidden_material"], "enforced")
                evidence.extend(path.read_bytes() for path in (captured / "adapter").iterdir())
                evidence.append((attempt / "attempt.json").read_bytes())
        for value in (values[boundary], *inherited.values()):
            self.assertNotIn(value.encode(), b"\n".join(evidence))
        self.assertNotIn(self.cases.canonical_json({name: values[name]})[1:-1], b"\n".join(evidence))
        self.assertEqual(overlay.read_text(encoding="utf-8"), overlay_contents)
        self.assert_live_code(result, 0)

    @requires_pytest
    def test_live_variant_overlay_edits_are_included_in_changed_paths(self) -> None:
        self.live_checkout(with_reference=True)
        reference = self.live_reference()
        document = self.live_manifest()
        relative = f"{CONTEXT}/example-policy.json"
        unaffected = f"{CONTEXT}/example-policy-note.json"
        edited_source = self.switch_overlay(document, relative)
        initial = edited_source.read_bytes()
        self.switch_overlay(document, unaffected)
        directory = self.authorize_live(document)
        self.set_live_script(directory, script={
            "reference": str(reference), "write": [relative], "result": {"model_report": "test-model-1"},
        })

        result = self.run_live()

        self.assertEqual(len(self.live_calls()), 1, result.stdout + result.stderr)
        attempt, record = self.live_attempt(directory)
        self.assertEqual(record["steps"]["extract"]["status"], "passed", record)
        workspace = attempt / "capture" / "workspace"
        self.assertEqual(edited_source.read_bytes(), initial)
        self.assertEqual((workspace / relative).read_text(encoding="utf-8"), "Additional accepted evidence.\n")
        changed = self.experiment_json(attempt, "facts.json")["changed_paths"]
        self.assertIn(relative, changed)
        self.assertNotIn(unaffected, changed)
        untouched = workspace / unaffected
        self.assertTrue(untouched.is_file(), "The approved overlay was missing from the captured workspace")
        self.assertEqual(untouched.read_bytes(), initial)

    def assert_switch_manifest_refusal(self, document: dict[str, Any], diagnostic: str) -> None:
        with self.subTest(command="validate-manifest"):
            output, stderr = self.validate(document, 2)
            self.assertIs(output["valid"], False)
            self.assertRegex(self.cases.canonical_json(output).decode() + stderr, diagnostic)
        with self.subTest(command="run"):
            self.assert_preflight_refusal(self.preflight_run(), 2, diagnostic)
            self.assertFalse(self.artifacts.exists())

    def test_variant_switches_reject_forbidden_workflow_prompt_options(self) -> None:
        self.preflight_checkout()
        document = self.manifest()
        switches = document["variants"][0]["switches"]
        for flag, value in (("--allow-pr", "true"), ("--repo", "local"), ("--parallel", "2")):
            for arguments in (
                [flag, value], [f"{flag}={value}"], [f"prepare {flag} {value}"],
                [f"'{flag}'", value], [f'{flag[:2]}"{flag[2:]}"', value],
            ):
                with self.subTest(arguments=arguments):
                    switches["prompt_args"] = arguments
                    self.assert_switch_manifest_refusal(document, r"prompt_args")

    def test_variant_switches_reject_invalid_and_reserved_environment_names(self) -> None:
        self.preflight_checkout()
        document = self.manifest()
        switches = document["variants"][0]["switches"]
        for name in (
            "ANTHROPIC_MODEL", "PATH", "HOME", "ORCHESTRAIL_HOME", "ORCHESTRAIL_LOG_ROOT",
            "ORCHESTRAIL_", "ORCHESTRAIL_lowercase", "ORCHESTRAIL_BAD-NAME", "ORCHESTRAIL_" + "A" * 57,
        ):
            with self.subTest(name=name):
                switches["env"] = {name: "offline"}
                self.assert_switch_manifest_refusal(document, re.escape(name))

    def test_variant_overlay_rejects_seed_path_conflicts_before_approval(self) -> None:
        self.preflight_checkout()
        for index, relative in enumerate(("pyproject.toml", "pyproject.toml/extension", "src")):
            with self.subTest(relative=relative):
                document = self.manifest()
                self.switch_overlay(document, relative, name=f"conflicting-overlay-{index}")
                self.assert_switch_manifest_refusal(document, r"overlay-conflict")

    @requires_pytest
    def test_live_variant_overlay_digest_mismatch_leaves_no_launch_evidence(self) -> None:
        self.preflight_checkout()
        document = self.accept_weaker_fixture_isolation(self.manifest())
        overlay = self.switch_overlay(document, f"{CONTEXT}/example-policy.json")
        directory = self.authorize_live(document)
        overlay.write_bytes(self.cases.canonical_json({"setting": "changed after approval"}))

        result = self.run_live()

        self.assertEqual(self.live_calls(), [], "An unpinned overlay reached the adapter")
        self.assertEqual(self.live_lines(directory / "ledger.jsonl"), [])
        self.assertEqual(list((directory / "attempts").glob("*/attempt.json")), [])
        self.assert_preflight_refusal(result, 5, r"(?i)overlay[-_ ].*digest")

    @requires_pytest
    def test_dry_run_variant_switches_plan_exact_argv_without_writing(self) -> None:
        self.preflight_checkout()
        document = self.switch_comparison(self.live_manifest())
        document["variants"][1]["switches"]["prompt_args"].append("--repo-policy=local")
        self.switch_overlay(document, f"{CONTEXT}/example-policy.json")
        self.authorize_live(document)
        prompt = self.cases.load_case(CASES / "flat")["workflows"]["spec-run"]["prompt"]
        before = self.preflight_files()

        first, second = (self.preflight_run(dry_run=True) for _ in range(2))

        self.assert_live_code(first, 0)
        self.assert_live_code(second, 0)
        self.assertEqual(self.preflight_files(), before)
        self.assertFalse(self.artifacts.exists())
        self.assertEqual(self.live_calls(), [])
        self.assertEqual(first.stdout.encode(), second.stdout.encode())
        self.assertEqual(first.stderr.encode(), second.stderr.encode())
        units = self.cases.loads_json(first.stdout)["plan"]["units"]
        self.assertEqual([unit["variant_id"] for unit in units], ["A1", "A2"])
        baseline, candidate = (unit["argv"] for unit in units)
        self.assertEqual(baseline[1], prompt)
        expected = baseline.copy()
        expected[1] = prompt + " --example-switch on --repo-policy=local"
        self.assertEqual(candidate, expected)

    def test_variant_overlay_rejects_protected_case_and_review_sources(self) -> None:
        self.preflight_checkout()
        default_cases = self.checkout / "tests" / "golden" / "cases"
        owner_storage = self.scratch / "owner storage"
        declared_cases = owner_storage / "selected cases"
        shutil.copytree(default_cases / "flat", declared_cases / "flat")
        private_case = declared_cases / "private"
        default_case = default_cases / "private"
        expected = self.checkout / "tests" / "expected" / "disposable-review"
        default_artifacts = self.checkout / "output" / "golden" / "disposable-run"
        protected_contents = self.cases.canonical_json({"fixture": "evaluator-only"})
        for root in (private_case, default_case, expected, default_artifacts):
            root.mkdir(parents=True)
            (root / "private.json").write_bytes(protected_contents)
        alias = self.scratch / "private directory alias"
        alias.symlink_to(private_case, target_is_directory=True)
        linked_overlay = self.scratch / "file alias overlay"
        linked_overlay.mkdir()
        (linked_overlay / "alias.json").symlink_to(expected / "private.json")
        file_digest = hashlib.sha256(protected_contents).hexdigest().encode("ascii")
        document = self.manifest()
        document["tasks"][0].update(
            cases_root=str(declared_cases), provenance="owner-selected", anonymization_record="Synthetic case fixture.",
        )
        switches = document["variants"][0]["switches"]

        sources = (private_case, default_case, owner_storage, alias, expected, default_artifacts, linked_overlay)
        for source in sources:
            with self.subTest(source=source.relative_to(self.scratch).as_posix()):
                digest = (hashlib.sha256(file_digest + b"  alias.json\n").hexdigest() if source == linked_overlay
                          else self.cases.tree_digest(source))
                switches.update(overlay=source.relative_to(self.scratch).as_posix(), overlay_digest=digest)
                self.assert_switch_manifest_refusal(document, r"overlay-protected-source")

    @requires_pytest
    def test_live_variant_overlay_refuses_the_cli_selected_artifact_source(self) -> None:
        self.isolation_checkout(with_metadata=False)
        active = self.scratch / "selected transcripts"
        prior = active / "prior-run"
        prior.mkdir(parents=True)
        private = "private-transcript.json"
        (prior / private).write_bytes(self.cases.canonical_json({"fixture": "private-transcript-sentinel"}))
        document = self.isolation_manifest(prefix=True, network=True)
        self.switch_overlay(document, "regular-policy.json")
        self.authorize_live(document)
        directory = active / document["experiment_id"]
        self.set_live_script(directory, script={"exit_code": 1})
        self.set_isolation_observer()

        sibling_plan = self.preflight_run(dry_run=True, artifact_root=active)

        self.assert_live_code(sibling_plan, 0)
        self.assertEqual(self.live_calls(), [])
        self.assertFalse(directory.exists())
        document["variants"][0]["switches"].update(
            overlay=prior.relative_to(self.scratch).as_posix(), overlay_digest=self.cases.tree_digest(prior),
        )
        self.authorize_live(document)
        self.set_isolation_observer()

        result = self.run_live("--artifact-root", str(active))

        with self.subTest(evidence="refusal"):
            self.assert_live_code(result, 5)
            self.assertEqual(self.cases.loads_json(result.stdout)["reason"], "overlay-protected-source")
        with self.subTest(evidence="process calls"):
            self.assertEqual(self.isolation_observed("prefix"), [])
            self.assertEqual(self.isolation_observed("adapter"), [])
            self.assertEqual(self.live_calls(), [])
        with self.subTest(evidence="workspace and ledger"):
            self.assertEqual(list((directory / "attempts").glob(f"*/capture/workspace/{private}")), [])
            self.assertEqual(self.live_lines(directory / "ledger.jsonl"), [])

    def link_switch_overlay(self, document: dict[str, Any], source: Path, *, name: str) -> Path:
        overlay = self.scratch / name
        overlay.mkdir()
        member = overlay / "policy.json"
        member.hardlink_to(source)
        document["variants"][0]["switches"].update(
            overlay=overlay.name, overlay_digest=self.cases.tree_digest(overlay),
        )
        return member

    def test_variant_overlay_rejects_hard_links_to_protected_case_and_review_files(self) -> None:
        self.preflight_checkout()
        hidden = self.checkout / "tests" / "golden" / "cases" / "flat" / "hidden"
        reviewed = self.checkout / "tests" / "expected" / "disposable-review"
        reviewed.mkdir(parents=True)
        for name, root in (("case", hidden), ("review", reviewed)):
            with self.subTest(protected_source=name):
                protected = root / "private-fixture.json"
                protected.write_bytes(self.cases.canonical_json({"fixture": name}))
                document = self.manifest()
                self.link_switch_overlay(document, protected, name=f"overlay with {name} alias")

                self.assert_switch_manifest_refusal(document, r"overlay-protected-source")

    @requires_pytest
    def test_live_variant_overlay_rejects_hard_links_to_cli_selected_artifacts(self) -> None:
        self.isolation_checkout(with_reference=True, with_metadata=False)
        reference = self.live_reference()
        active = self.scratch / "selected transcripts"
        prior = active / "prior-run"
        prior.mkdir(parents=True)
        private = prior / "private-transcript.json"
        private.write_bytes(self.cases.canonical_json({"fixture": "private-transcript-sentinel"}))
        public = self.scratch / "public-policy.json"
        public.write_bytes(self.cases.canonical_json({"fixture": "approved public policy"}))
        document = self.isolation_manifest(prefix=True, network=True)
        public_link = self.link_switch_overlay(document, public, name="overlay with public alias")
        public_experiment = active / document["experiment_id"]
        self.authorize_live(document)
        self.set_live_script(public_experiment, script={
            "reference": str(reference), "result": {"model_report": "test-model-1"},
        })
        self.set_isolation_observer()

        accepted = self.run_live("--artifact-root", str(active))

        self.assert_live_code(accepted, 0)
        self.assertEqual(len(self.live_calls()), 1)
        attempt, _ = self.live_attempt(public_experiment)
        self.assertEqual((attempt / "capture" / "workspace" / public_link.name).read_bytes(), public.read_bytes())
        document["experiment_id"] = "protected-artifact-alias"
        private_link = self.link_switch_overlay(document, private, name="overlay with private alias")
        private_experiment = active / document["experiment_id"]
        self.authorize_live(document)
        self.set_live_script(private_experiment, script={"exit_code": 1})
        self.set_isolation_observer()

        refused = self.run_live("--artifact-root", str(active))

        with self.subTest(evidence="refusal"):
            self.assert_live_code(refused, 5)
            self.assertEqual(self.cases.loads_json(refused.stdout)["reason"], "overlay-protected-source")
        with self.subTest(evidence="process calls"):
            self.assertEqual(self.live_calls(), [])
            self.assertEqual(self.isolation_observed("prefix"), [])
            self.assertEqual(self.isolation_observed("adapter"), [])
        with self.subTest(evidence="workspace and ledger"):
            self.assertEqual(list((private_experiment / "attempts").glob(f"*/capture/workspace/{private_link.name}")), [])
            self.assertEqual(self.live_lines(private_experiment / "ledger.jsonl"), [])


    def recorded_command(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            self.approval_invocation(list(arguments)), cwd=self.scratch, env=self.environment,
            capture_output=True, text=True, timeout=60, check=False,
        )

    def recorded_result(
        self, result: subprocess.CompletedProcess[str], code: int, reason: str | None = None,
    ) -> dict[str, Any]:
        diagnostic = result.stdout + result.stderr
        self.assertEqual(result.returncode, code, diagnostic)
        self.assertTrue(result.stdout, diagnostic)
        output = self.cases.loads_json(result.stdout)
        self.assertIsInstance(output, dict, diagnostic)
        if reason is not None:
            self.assertEqual(output.get("reason"), reason, diagnostic)
        return output

    def recorded_manifest(self) -> dict[str, Any]:
        document = self.manifest()
        document["tasks"] = [self.task("flat", "spec-run")]
        document["variants"] = [self.variant("A", "recorded")]
        for role in self.ROLES:
            document["variants"][0]["roles"][role]["model"] = f"fixture-{role}-2026"
        return document

    def recorded_metadata(self, variant: dict[str, Any], **overrides: Any) -> Path:
        path = self.scratch / "recorded-metadata.json"
        started = datetime.now(timezone.utc)
        metadata = {
            "models_by_role": {name: variant["roles"][name]["model"] for name in self.ROLES},
            "effort_by_role": {name: variant["roles"][name]["effort"] for name in self.ROLES},
            "harness": "codex", "cost_usd": None, "calls": None, "tokens": None,
            "started_at": started.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
            "ended_at": (started + timedelta(seconds=2)).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        }
        path.write_bytes(self.cases.canonical_json({**metadata, **overrides}))
        return path

    def import_reference(
        self, reference: Path, metadata: Path, unit_id: str = "sample-flat.A1.r1", *,
        artifact_root: Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        return self.recorded_command(
            "import-recorded", "--manifest", str(self.manifest_path), "--unit", unit_id,
            "--workspace", str(reference / "workspace"), "--metadata", str(metadata),
            "--run-log", str(reference / "run-log"), "--artifact-root",
            str(self.artifacts if artifact_root is None else artifact_root),
        )

    def queue_workspace_git(self, workspace: Path, *arguments: str) -> str:
        with patch.dict(os.environ, self.environment, clear=True):
            result = self.cases.run_command(["git", *arguments], cwd=workspace)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def add_blinding_fixture(
        self, reference: Path, model: str, variant: str, unit: str, *, nested_git: bool = False,
    ) -> tuple[Path, Path]:
        workspace = reference / "workspace"
        plan, = workspace.rglob("plan.md")
        state = plan.with_name("state.md")
        original, rest = plan.read_text(encoding="utf-8").split("\n## Execution Strategy", 1)
        cells = f" {model} | {model} | {model} |"
        suffixes = iter((" Model (Claude) | Model (Codex) | Model |", " --- | :---: | ---: |"))
        lines = [line + next(suffixes, cells) if line.startswith("|") else line for line in original.splitlines()]
        plan.write_text("\n".join(lines) + "\n\n## Execution Strategy" + rest, encoding="utf-8")
        state.write_text(state.read_text(encoding="utf-8").replace(
            "## Code Review",
            f"## Model Selection\n- Implementer: {model}\n\n- Validator: {model}\n## Code Review",
            1,
        ), encoding="utf-8")
        if nested_git:
            private = plan.parent / "nested-project" / ".git"
            private.mkdir(parents=True)
            (private / "private.txt").write_text("Nested Git metadata.\n", encoding="utf-8")
            (plan.parent / "git-metadata-link.txt").symlink_to(
                Path("nested-project", ".git", "private.txt"),
            )

        log, *_ = sorted((reference / "run-log").rglob("*.jsonl"))
        events = self.live_lines(log)
        events[0]["fixture_identity"] = {"requested_model": model, "variant_id": variant, "unit_id": unit}
        log.write_bytes(b"".join(self.cases.canonical_json(event) + b"\n" for event in events))

        self.queue_workspace_git(workspace, "add", "--force", "--", str(plan), str(state))
        self.queue_workspace_git(
            workspace, "-c", "user.name=Fixture Author", "-c", "user.email=fixture@example.invalid",
            "-c", "core.hooksPath=" + os.devnull, "commit",
            "-m", "Record model selection for the fixture",
            "-m", f"Private commit body marker.\n\nRequested-Model: {model}",
        )
        self.queue_workspace_git(workspace, "branch", f"fixture/{variant}/{unit}")
        return plan.relative_to(workspace), state.relative_to(workspace)

    def assert_blinded_queue(
        self, directory: Path, record: dict[str, Any], *, secrets: tuple[str, ...],
        contents: set[str],
    ) -> Path:
        key = record["attempt_key"]
        queue_root = directory / "evaluation-queue"
        entry = queue_root / key
        queue = entry / "queue.json"
        self.assertTrue(queue.is_file(), f"No blinded evaluation queue entry for {key}")
        expected = {name: record[name] for name in
                    ("attempt_key", "blinded_label", "task_id", "case", "workflow", "split")}
        mapping = self.experiment_json(directory, "blinding.json")
        expected["blinded_label"] = mapping[record["variant_id"]]
        self.assertEqual(queue.read_bytes(), self.cases.canonical_json(expected))
        self.assertEqual({path.name for path in entry.iterdir()}, contents | {"queue.json"})
        self.assertEqual(stat.S_IMODE((directory / "blinding.json").stat().st_mode), 0o600)
        for private in (directory, queue_root, entry):
            self.assertEqual(stat.S_IMODE(private.stat().st_mode), 0o700)
        for path in entry.rglob("*"):
            relative = path.relative_to(entry)
            self.assertTrue({".git", "attempt.json", "adapter"}.isdisjoint(relative.parts), relative)
            for secret in secrets:
                self.assertNotIn(secret, relative.as_posix())
                if path.is_file():
                    self.assertNotIn(secret.encode(), path.read_bytes(), relative)
        return entry

    def assert_blinded_review_evidence(
        self, entry: Path, attempt: Path, plan: Path, state: Path, model: str,
    ) -> None:
        raw = attempt / "capture" / "workspace"
        workspace = entry / "workspace"
        raw_plan = (raw / plan).read_text(encoding="utf-8")
        raw_state = (raw / state).read_text(encoding="utf-8")
        self.assertIn(model, raw_plan)
        self.assertIn(model, raw_state)
        self.assertIn(f"Requested-Model: {model}", self.queue_workspace_git(
            raw, "show", "-s", "--format=%b", "HEAD",
        ))
        self.assertIn(model.encode(), (attempt / "facts.json").read_bytes())

        clean_plan = (workspace / plan).read_text(encoding="utf-8")
        model_rows, other_sections = clean_plan.split("\n## Execution Strategy", 1)
        self.assertEqual(other_sections, raw_plan.split("\n## Execution Strategy", 1)[1])
        header, divider, *rows = [line for line in model_rows.splitlines() if line.startswith("|")]
        self.assertIn("| Model (Claude) | Model (Codex) | Model |", header)
        self.assertIn("| --- | :---: | ---: |", divider)
        source_rows = [line for line in raw_plan.split("\n## Execution Strategy", 1)[0].splitlines()
                       if line.startswith("|")][2:]
        self.assertEqual(len(rows), len(source_rows))
        for row, source_row in zip(rows, source_rows, strict=True):
            cells = [cell.strip() for cell in row.strip("|").split("|")]
            self.assertEqual(cells[-3:], ["<redacted>"] * 3)
            self.assertEqual(cells[:-3], [cell.strip() for cell in source_row.strip("|").split("|")][:-3])

        clean_state = (workspace / state).read_text(encoding="utf-8")
        prefix, tail = raw_state.split("## Model Selection\n", 1)
        _, suffix = tail.split("## Code Review", 1)
        self.assertEqual(clean_state, prefix + "## Model Selection\n" + "<redacted>\n" * 3 + "## Code Review" + suffix)
        self.assertEqual((workspace / "pyproject.toml").read_bytes(), (raw / "pyproject.toml").read_bytes())

        facts = self.experiment_json(entry, "facts.json")
        raw_facts = self.experiment_json(attempt, "facts.json")
        self.assertEqual(facts["plan_statuses"], raw_facts["plan_statuses"])
        self.assertEqual(facts["phases"], raw_facts["phases"])
        self.assertEqual(facts["head"], raw_facts["head"])
        for relative in ("assertions.json", "hidden/results.json"):
            self.assertEqual((entry / relative).read_bytes(), (attempt / relative).read_bytes())

    @requires_pytest
    def test_live_comparison_publishes_blinded_review_copies_for_both_finished_attempts(self) -> None:
        self.live_checkout(with_reference=True)
        document = self.switch_comparison(self.live_manifest())
        baseline, candidate = document["variants"]
        variants = ("Aprivate-base", "Aprivate-alt")
        models = ("fixture-blinded-primary-2026", "fixture-blinded-secondary-2026")
        for variant, identifier, model in zip((baseline, candidate), variants, models, strict=True):
            variant["variant_id"] = identifier
            variant["roles"] = {role: {**value, "model": model} for role, value in variant["roles"].items()}
        document["baseline_variant"] = variants[0]
        directory = self.authorize_live(document)
        units = tuple(f"sample-flat.{variant}.r1" for variant in variants)

        baseline_reference = self.live_reference()
        candidate_reference = self.scratch / "candidate-reference"
        shutil.copytree(baseline_reference, candidate_reference)
        plan, state = self.add_blinding_fixture(baseline_reference, models[0], variants[0], units[0])
        references = (baseline_reference, candidate_reference)
        before = [self.experiment_snapshot(reference) for reference in references]
        adapter_marker = "Private adapter output marker."
        self.set_live_script(directory, by_model={
            model: {"reference": str(reference), "result": {"model_report": model, "private_output": adapter_marker}}
            for model, reference in zip(models, references, strict=True)
        })

        result = self.run_live()

        self.assert_live_code(result, 1)
        self.assertEqual([self.experiment_snapshot(reference) for reference in references], before)
        attempts = [self.live_attempt(directory, unit) for unit in units]
        records = [record for _, record in attempts]
        finished = [event for event in self.live_lines(directory / "ledger.jsonl") if event["event"] == "finished"]
        self.assertEqual([event["attempt_key"] for event in finished], [record["attempt_key"] for record in records])
        self.assertNotEqual(records[0]["blinded_label"], records[1]["blinded_label"])
        secrets = (*variants, *models, *units, adapter_marker, "Private commit body marker.")
        entries = []
        for attempt, record in attempts:
            self.assertIn(adapter_marker.encode(), (attempt / "capture" / "adapter" / "stdout.txt").read_bytes())
            entries.append(self.assert_blinded_queue(directory, record, secrets=secrets,
                                contents={"workspace", "facts.json", "assertions.json", "hidden"}))
        self.assertEqual({path.name for path in entries[0].parent.iterdir()}, {record["attempt_key"] for record in records})
        self.assert_blinded_review_evidence(entries[0], attempts[0][0], plan, state, models[0])
        for relative in (plan, state):
            self.assertEqual((entries[1] / "workspace" / relative).read_bytes(),
                             (attempts[1][0] / "capture" / "workspace" / relative).read_bytes())

    @requires_pytest
    def test_recorded_import_publishes_a_blinded_queue_without_changing_source_evidence(self) -> None:
        self.live_checkout(with_reference=True)
        document = self.recorded_manifest()
        variant, = document["variants"]
        variant["variant_id"] = "Aprivate-record"
        unit = f"sample-flat.{variant['variant_id']}.r1"
        model = variant["roles"]["implementer"]["model"]
        directory = self.authorize_live(document)
        metadata = self.recorded_metadata(variant)
        reference = self.live_reference()
        plan, state = self.add_blinding_fixture(reference, model, variant["variant_id"], unit, nested_git=True)
        before = self.experiment_snapshot(reference)
        metadata_before = metadata.read_bytes()

        result = self.import_reference(reference, metadata, unit)

        self.recorded_result(result, 1)
        self.assertEqual(self.experiment_snapshot(reference), before)
        self.assertEqual(metadata.read_bytes(), metadata_before)
        self.assertEqual(self.live_calls(), [])
        attempt, record = self.live_attempt(directory, unit)
        self.assertEqual(record["execution_source"], "recorded")
        entry = self.assert_blinded_queue(
            directory, record, contents={"workspace", "facts.json", "assertions.json", "hidden"},
            secrets=(variant["variant_id"], unit, "Private commit body marker.", "Nested Git metadata.",
                     *(value["model"] for value in variant["roles"].values())),
        )
        link = entry / "workspace" / plan.parent / "git-metadata-link.txt"
        self.assertFalse(link.exists() or link.is_symlink())
        self.assert_blinded_review_evidence(entry, attempt, plan, state, model)

    @requires_pytest
    def test_blinded_queue_redacts_short_model_rows_without_crossing_markdown_block_boundaries(self) -> None:
        self.live_checkout(with_reference=True)
        document = self.recorded_manifest()
        variant, = document["variants"]
        model = variant["roles"]["implementer"]["model"]
        directory = self.authorize_live(document)
        metadata = self.recorded_metadata(variant)
        reference = self.live_reference()
        task_plan, _ = self.add_blinding_fixture(reference, model, variant["variant_id"], "sample-flat.A1.r1")
        plan = task_plan.parent / "review" / "plan.md"
        source_plan = reference / "workspace" / plan
        source_plan.parent.mkdir()
        source_plan.write_text(
            "## Routing decisions\n\n"
            "Model (Claude) | Explanation\n"
            "--- | ---\n"
            f"{model}\n"
            f"{model} | The explanation remains visible.\n"
            "### Follow-up | Keep this heading.\n"
            "\n## Model fallback\n\n"
            "| Model (Codex) |\n"
            ":---:\n"
            f"{model}\n"
            "> Keep this quote | and its separator.\n"
            "\n## Model handoff\n\n"
            "| Model | Evidence |\n"
            "| --- | --- |\n"
            f"| {model} | Preserve this evidence. |\n"
            "> Review this | without changing the quote.\n"
            "\n## Extra model handoff\n\n"
            "| Model | Evidence |\n"
            "| - | - |\n"
            f"| {model} | Preserve this evidence too. |\n"
            "\n## Quoted model matrix\n\n"
            "> | Model (Claude) | Evidence |\n"
            "> | --- | --- |\n"
            f"> | {model} | Preserve this quoted evidence. |\n"
            "\n## Unfenced model\n\n"
            "```literal `argument`\n\n"
            "| Model (local) |\n"
            "| --- |\n"
            f"| {model} |\n",
            encoding="utf-8",
        )
        original = self.experiment_snapshot(reference)

        result = self.import_reference(reference, metadata)

        self.recorded_result(result, 1)
        self.assertEqual(self.experiment_snapshot(reference), original)
        attempt, record = self.live_attempt(directory)
        self.assertEqual((attempt / "capture" / "workspace" / plan).read_bytes(), source_plan.read_bytes())
        entry = self.assert_blinded_queue(
            directory, record, contents={"workspace", "facts.json", "assertions.json", "hidden"}, secrets=(),
        )
        document_lines = (entry / "workspace" / plan).read_text(encoding="utf-8").splitlines()

        def row(section: str, row_index: int) -> list[str]:
            line = document_lines[document_lines.index(f"## {section}") + 4 + row_index]
            return [cell.strip() for cell in line.strip().strip("|").split("|")]

        with self.subTest(case="short row without pipes"):
            self.assertEqual(row("Routing decisions", 0)[0], "<redacted>")
        with self.subTest(case="regular row after short row"):
            self.assertEqual(row("Routing decisions", 1), ["<redacted>", "The explanation remains visible."])
        with self.subTest(case="single column without delimiter pipes"):
            self.assertEqual(row("Model fallback", 0)[0], "<redacted>")
        with self.subTest(case="heading and block quote boundaries"):
            self.assertIn("### Follow-up | Keep this heading.", document_lines)
            self.assertIn("> Keep this quote | and its separator.", document_lines)
            self.assertIn("> Review this | without changing the quote.", document_lines)
            self.assertEqual(row("Model handoff", 0), ["<redacted>", "Preserve this evidence."])
        with self.subTest(case="single-hyphen delimiters"):
            self.assertEqual(row("Extra model handoff", 0), ["<redacted>", "Preserve this evidence too."])
        with self.subTest(case="table inside a block quote"):
            self.assertIn("> | <redacted> | Preserve this quoted evidence. |", document_lines)
        with self.subTest(case="a backtick in fence info leaves the table visible"):
            self.assertIn("```literal `argument`", document_lines)
            header = document_lines.index("| Model (local) |")
            self.assertEqual(document_lines[header + 2], "| <redacted> |")

    @requires_pytest
    def test_blinded_queue_redacts_safe_plan_and_state_aliases_with_their_targets(self) -> None:
        self.live_checkout(with_reference=True)
        document = self.recorded_manifest()
        variant, = document["variants"]
        model = variant["roles"]["implementer"]["model"]
        directory = self.authorize_live(document)
        metadata = self.recorded_metadata(variant)
        reference = self.live_reference()
        plan, state = self.add_blinding_fixture(reference, model, variant["variant_id"], "sample-flat.A1.r1")
        workspace = reference / "workspace"
        paths = ((plan, plan.with_name("planning-notes.md")), (state, state.with_name("review-notes.md")))
        for alias, target in paths:
            (workspace / alias).rename(workspace / target)
            (workspace / alias).symlink_to(target.name)
        original = self.experiment_snapshot(reference)

        result = self.import_reference(reference, metadata)

        self.recorded_result(result, 1)
        self.assertEqual(self.experiment_snapshot(reference), original)
        attempt, record = self.live_attempt(directory)
        entry = self.assert_blinded_queue(
            directory, record, contents={"workspace", "facts.json", "assertions.json", "hidden"}, secrets=(),
        )
        evidence = entry / "workspace"
        raw = attempt / "capture" / "workspace"
        for alias, target in paths:
            for relative in (alias, target):
                with self.subTest(path=relative.name):
                    captured = (raw / relative).read_bytes()
                    self.assertEqual(captured, (workspace / relative).read_bytes())
                    self.assertIn(model.encode(), captured)
                    copied = evidence / relative
                    self.assertTrue(copied.is_file(), relative)
                    self.assertTrue(copied.resolve().is_relative_to(evidence))
                    clean = copied.read_bytes()
                    self.assertFalse(model.encode() in clean, f"Requested model is visible through {relative.name}")
                    self.assertIn(b"<redacted>", clean)
        self.assert_blinded_review_evidence(entry, attempt, plan, state, model)

    @requires_pytest
    def test_resume_publishes_recovered_workspace_in_the_blinded_queue_once(self) -> None:
        directory, workspace = self.interrupt_running_adapter_for_resume()
        evidence = workspace / "recovered-review.txt"
        evidence.write_text("Evidence recovered for blinded review.\n", encoding="utf-8")

        result = self.run_live("--resume", str(directory))

        self.assert_live_code(result, 8)
        attempt, record = self.live_attempt(directory)
        self.assertEqual(record["outcome_reason"], "orphaned")
        self.assertEqual((attempt / "capture" / "workspace" / evidence.name).read_bytes(),
                         b"Evidence recovered for blinded review.\n")
        entry = self.assert_blinded_queue(
            directory, record, secrets=(record["unit_id"], record["requested"]["model"]),
            contents={"workspace"},
        )
        self.assertEqual((entry / "workspace" / evidence.name).read_bytes(),
                         b"Evidence recovered for blinded review.\n")
        before = self.experiment_snapshot(entry)

        self.assert_live_code(self.run_live("--resume", str(directory)), 0)

        self.assertEqual(self.experiment_snapshot(entry), before)
        self.assertEqual([path.name for path in entry.parent.iterdir()], [record["attempt_key"]])
        self.assertEqual(self.live_calls(), [])

    @requires_pytest
    def test_recorded_import_matches_check_and_initial_run_uses_the_same_mixed_plan(self) -> None:
        self.live_checkout(with_reference=True)
        reference = self.live_reference()
        document = self.manifest(comparison=True)
        live = self.live_manifest()
        document.update(tasks=live["tasks"], environment=live["environment"])
        document["variants"][0] = live["variants"][0]
        document["variants"].append(self.variant("C", "recorded"))
        directory = self.authorize_live(document)
        self.set_live_script(directory, script={"reference": str(reference), "result": {"model_report": "test-model-1"}})
        metadata = self.recorded_metadata(document["variants"][1])
        unit_id = "sample-flat.B1.r1"
        planned = self.preflight_dry_plan()
        source_before = self.experiment_snapshot(reference)
        check = self.recorded_result(self.recorded_command(
            "check", "--case", "flat", "--workflow", "spec-run", "--workspace", str(reference / "workspace"),
            "--run-log", str(reference / "run-log"), "--out", str(self.scratch / "checked"),
        ), 0)

        self.recorded_result(self.import_reference(reference, metadata, unit_id), 0)

        attempt, record = self.live_attempt(directory, unit_id)
        self.assertEqual(record["execution_source"], "recorded")
        self.assertEqual(record["seed_context"], "unverified")
        self.assertEqual(record["outcome"], check["outcome"])
        self.assertEqual(record["golden"]["status"], check["golden"]["status"])
        for stage in ("capture", "extract", "assert", "evaluate", "normalize", "compare"):
            self.assertEqual(record["steps"][stage], check["steps"][stage])
        self.assertEqual(record["steps"]["launch"]["status"], "not-run")
        self.assertEqual(record["usage"]["cost_source"], "absent")
        self.assertIsNone(record["usage"]["cost_usd"])
        self.assertIsNone(record["usage"]["calls"])
        self.assertEqual(record["usage"]["tokens"], dict.fromkeys(("input", "cached_input", "cache_write", "output")))
        source_log = reference / "run-log"
        files = [file.relative_to(source_log) for file in source_log.rglob("*.jsonl")]
        self.assertTrue(files)
        for file in files:
            self.assertEqual((attempt / "capture" / "run-log" / file).read_bytes(), (source_log / file).read_bytes())
        self.assertEqual(self.experiment_snapshot(reference), source_before)
        self.assertEqual(self.live_calls(), [])
        imported = self.live_lines(directory / "ledger.jsonl")
        self.assertEqual([event["event"] for event in imported], ["reserved", "finished"])
        self.assertEqual(imported[0]["details"], {"source": "recorded"})
        self.assertEqual({(event["unit_id"], event["attempt_key"]) for event in imported}, {(unit_id, record["attempt_key"])})
        self.assertEqual(self.experiment_json(directory, "plan.json"), planned)
        permanent_names = ("plan.json", "manifest.json", "approval.json", "blinding.json")
        permanent = {name: (directory / name).read_bytes() for name in permanent_names}
        self.assertEqual(permanent["manifest.json"], self.manifest_path.read_bytes())
        self.assertEqual(permanent["approval.json"], (self.scratch / document["approval"]).read_bytes())

        later_unit = "sample-flat.C1.r1"
        later_metadata = self.recorded_metadata(document["variants"][2])
        before = self.experiment_snapshot(directory)
        with (directory / ".lock").open("r+b") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.recorded_result(self.import_reference(reference, later_metadata, later_unit), 9, "busy")
        for path in (self.manifest_path, self.scratch / document["approval"]):
            original = path.read_bytes()
            path.write_bytes(b" \n" + original)
            self.recorded_result(self.import_reference(reference, later_metadata, later_unit), 4, "experiment-input-mismatch")
            path.write_bytes(original)
        self.assertEqual(self.experiment_snapshot(directory), before)

        self.recorded_result(self.run_live(), 0)
        _, live_record = self.live_attempt(directory)
        self.assertEqual(live_record["execution_source"], "live")
        self.assertEqual(len(self.live_calls()), 1)
        self.assertEqual({name: (directory / name).read_bytes() for name in permanent}, permanent)
        self.assertEqual(self.live_lines(directory / "ledger.jsonl")[:2], imported)
        self.recorded_result(self.run_live(), 2, "experiment-exists")

        self.recorded_result(self.import_reference(reference, later_metadata, later_unit), 0)
        events = self.live_lines(directory / "ledger.jsonl")
        self.assertEqual([event["event"] for event in events], [
            "reserved", "finished", "reserved", "launched", "finished", "reserved", "finished",
        ])
        self.assertEqual([event["unit_id"] for event in events[-2:]], [later_unit, later_unit])
        self.assertEqual(len(self.live_calls()), 1)

    @requires_pytest
    def test_recorded_only_import_accepts_terminal_approval_with_disabled_execution_and_null_cost_limits(self) -> None:
        self.live_checkout(with_reference=True)
        reference = self.live_reference()
        document = self.preflight_pins(self.recorded_manifest())
        document["execution_enabled"] = False
        document["limits"].update(max_cost_usd=None, max_cost_usd_per_attempt=None)
        self.manifest_path.write_bytes(self.cases.canonical_json(document))
        approval = self.scratch / document["approval"]
        digest = self.approval_hash(document)
        metadata = self.recorded_metadata(document["variants"][0])

        code, terminal = self.approve_in_terminal(self.approval_arguments(approval), self.environment, digest, digest[:12])

        self.assertEqual(code, 0, terminal)
        self.assertEqual(self.cases.read_json(approval)["scope"], {"max_attempts": 8, "max_cost_usd": None})
        (self.bin / "claude").unlink()
        self.recorded_result(self.import_reference(reference, metadata), 0)
        directory = self.experiment_path(document)
        self.assertEqual((directory / "approval.json").read_bytes(), approval.read_bytes())
        self.recorded_result(self.preflight_run(), 4, "execution-disabled")
        self.assertEqual(self.live_calls(), [])

    @requires_pytest
    def test_recorded_import_counts_reservations_without_applying_spend_limits(self) -> None:
        self.live_checkout(with_reference=True)
        reference = self.live_reference()
        document = self.recorded_manifest()
        document["limits"].update(max_attempts=3, max_attempts_per_unit=2)
        document["order"]["repetitions"] = 3
        directory = self.authorize_live(document)
        self.set_live_script(directory)
        metadata = self.recorded_metadata(document["variants"][0], cost_usd="100.00", calls=3,
                                          tokens={"input": 4, "cached_input": None, "cache_write": 0, "output": 2})

        self.recorded_result(self.import_reference(reference, metadata), 0)

        _, first = self.live_attempt(directory)
        self.assertEqual(first["usage"]["cost_usd"], "100.00")
        self.assertEqual(first["usage"]["calls"], 3)
        self.assertEqual(first["usage"]["tokens"], {"input": 4, "cached_input": None, "cache_write": 0, "output": 2})
        initial_events = self.live_lines(directory / "ledger.jsonl")
        run = self.recorded_result(self.run_live(), 0)
        self.assertFalse(run["launched"])
        self.assertEqual(self.live_lines(directory / "ledger.jsonl"), initial_events)
        self.recorded_result(self.import_reference(reference, metadata), 0)
        self.recorded_result(self.import_reference(reference, metadata), 6)
        self.recorded_result(self.import_reference(reference, metadata, "sample-flat.A1.r2"), 0)
        self.recorded_result(self.import_reference(reference, metadata, "sample-flat.A1.r3"), 6)
        events = self.live_lines(directory / "ledger.jsonl")
        reservations = [event for event in events if event["event"] == "reserved"]
        self.assertEqual([event["unit_id"] for event in reservations], [
            "sample-flat.A1.r1", "sample-flat.A1.r1", "sample-flat.A1.r2",
        ])
        second_key = "a-" + hashlib.sha256(f"{self.approval_hash(document)}:sample-flat.A1.r1:2".encode()).hexdigest()[:16]
        self.assertEqual(reservations[1]["attempt_key"], second_key)
        self.assertEqual(self.experiment_json(directory / "attempts" / second_key, "attempt.json")["attempt_no"], 2)
        self.assertEqual(len(list((directory / "attempts").iterdir())), 3)
        self.assertEqual(self.live_calls(), [])

    @requires_pytest
    def test_recorded_import_refuses_changed_case_before_reserving(self) -> None:
        self.live_checkout(with_reference=True)
        reference = self.live_reference()
        document = self.recorded_manifest()
        document["order"]["repetitions"] = 2
        directory = self.authorize_live(document)
        self.set_live_script(directory)
        metadata = self.recorded_metadata(document["variants"][0])
        input_before = self.experiment_snapshot(reference)
        metadata_before = metadata.read_bytes()
        first_unit, pending_unit = "sample-flat.A1.r1", "sample-flat.A1.r2"

        first = self.recorded_result(self.import_reference(reference, metadata, first_unit), 0)
        self.assertEqual(first["outcome"], "independently-accepted")
        first_attempt, _ = self.live_attempt(directory, first_unit)
        first_evidence = self.experiment_snapshot(first_attempt)
        artifacts_before = self.experiment_snapshot(self.artifacts)
        first_events = self.live_lines(directory / "ledger.jsonl")
        self.assertEqual([(event["event"], event["unit_id"]) for event in first_events],
                         [("reserved", first_unit), ("finished", first_unit)])

        case = self.checkout / "tests" / "golden" / "cases" / "flat"
        hidden_test = case / "hidden" / "tests" / "test_word_statistics.py"
        original = hidden_test.read_bytes()
        case_digest, seed_digest = self.cases.case_digest(case), self.cases.seed_digest(case)
        expected_words = b'[("pear", 2), ("apple", 1), ("plum", 1)]'
        self.assertIn(expected_words, original)
        hidden_test.write_bytes(original.replace(expected_words, b"[]", 1))
        self.assertNotEqual(self.cases.case_digest(case), case_digest)
        self.assertEqual(self.cases.seed_digest(case), seed_digest)

        refused = self.import_reference(reference, metadata, pending_unit)

        self.recorded_result(refused, 5, "case-digest")
        self.assertEqual(self.experiment_snapshot(self.artifacts), artifacts_before)
        self.assertEqual(self.experiment_snapshot(reference), input_before)
        self.assertEqual(metadata.read_bytes(), metadata_before)
        self.assertEqual(self.live_calls(), [])

        hidden_test.write_bytes(original)
        self.assertEqual(self.cases.case_digest(case), case_digest)
        resumed = self.recorded_result(self.import_reference(reference, metadata, pending_unit), 0)
        self.assertEqual(resumed["outcome"], "independently-accepted")
        _, pending_attempt = self.live_attempt(directory, pending_unit)
        self.assertEqual(pending_attempt["attempt_no"], 1)
        self.assertEqual(self.experiment_snapshot(first_attempt), first_evidence)
        events = self.live_lines(directory / "ledger.jsonl")
        self.assertEqual(events[:len(first_events)], first_events)
        self.assertEqual([(event["event"], event["unit_id"], event["attempt_key"])
                          for event in events[len(first_events):]],
                         [(event, pending_unit, pending_attempt["attempt_key"]) for event in ("reserved", "finished")])
        self.assertEqual(self.experiment_snapshot(reference), input_before)
        self.assertEqual(metadata.read_bytes(), metadata_before)
        self.assertEqual(self.live_calls(), [])

    def test_recorded_import_refuses_unapproved_mixed_and_invalid_role_models(self) -> None:
        self.preflight_checkout()
        document = self.preflight_pins(self.manifest(comparison=True))
        variant = document["variants"][1]
        metadata = self.recorded_metadata(variant)
        unit_id = "sample-flat.B1.r1"
        reference = self.scratch / "reference"
        (reference / "workspace").mkdir(parents=True)
        (reference / "run-log").mkdir()
        self.manifest_path.write_bytes(self.cases.canonical_json(document))

        with self.subTest(input="missing approval"):
            self.recorded_result(self.import_reference(reference, metadata, unit_id), 4, "approval-missing")
        with self.subTest(input="disabled mixed experiment"):
            self.write_preflight_approval({**document, "execution_enabled": False})
            self.recorded_result(self.import_reference(reference, metadata, unit_id), 4, "execution-disabled")
        with self.subTest(input="mixed experiment with no per-attempt cost cap"):
            self.write_preflight_approval({**document, "limits": {**document["limits"], "max_cost_usd_per_attempt": None}})
            self.recorded_result(self.import_reference(reference, metadata, unit_id), 4, "manifest-not-runnable")
        self.write_preflight_approval(document)
        with self.subTest(input="live unit"):
            result = self.import_reference(reference, metadata)
            self.recorded_result(result, 2)
            self.assertIn("sample-flat.A1.r1", result.stdout + result.stderr)
        for model in ("different-fixture-model", "sonnet", "", " "):
            with self.subTest(model=model):
                variant["roles"]["implementer"]["model"] = model if model == "sonnet" else "claude-test-model"
                self.write_preflight_approval(document)
                metadata = self.recorded_metadata(variant, models_by_role={
                    role: model if role == "implementer" else variant["roles"][role]["model"] for role in self.ROLES
                })
                self.recorded_result(self.import_reference(reference, metadata, unit_id), 2, "model-mismatch")
        variant["roles"]["implementer"]["model"] = "claude-test-model"
        self.write_preflight_approval(document)
        for field, value in (("cost_usd", -1), ("calls", True), ("started_at", "yesterday"), ("unexpected", 1)):
            with self.subTest(invalid_metadata=field):
                metadata = self.recorded_metadata(variant, **{field: value})
                result = self.import_reference(reference, metadata, unit_id)
                self.recorded_result(result, 2)
                self.assertIn(field, result.stdout + result.stderr)
        self.assertFalse(self.artifacts.exists())
        self.assertEqual(self.live_calls(), [])

    def test_recorded_seed_comparison_reads_the_root_commit_outside_internal_context(self) -> None:
        self.preflight_checkout()
        document = self.recorded_manifest()
        directory = self.authorize_live(document)
        metadata = self.recorded_metadata(document["variants"][0])
        reference = self.scratch / "reference"
        workspace = reference / "workspace"
        shutil.copytree(CASES / "flat" / "project", workspace)
        (reference / "run-log").mkdir()
        expected = workspace / "pyproject.toml"
        original = expected.read_bytes()
        bad = original + b"\n# A different seed file.\n"

        def git(*arguments: str) -> str:
            with patch.dict(os.environ, self.environment, clear=True):
                result = self.cases.run_command(["git", *arguments], cwd=workspace)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            return result.stdout

        def commit(*options: str) -> None:
            git("-c", "user.name=Fixture Author", "-c", "user.email=fixture@example.invalid", "commit", "-m", "Seed", *options)

        expected.write_bytes(bad)
        git("init", "-b", "main")
        git("add", "--all")
        commit()
        expected.write_bytes(original)
        with self.subTest(seed="different committed file, matching working file"):
            self.recorded_result(self.import_reference(reference, metadata), 2, "incomparable")
            self.assertFalse(self.artifacts.exists())
        internal = workspace / CONTEXT / "seed-provenance.txt"
        internal.write_text("Recorded evidence has its own seed context.\n", encoding="utf-8")
        git("add", "--force", str(internal), str(expected))
        commit("--amend")
        expected.write_bytes(bad)
        before = self.experiment_snapshot(reference)

        for source in (workspace, reference / "run-log"):
            with self.subTest(overlapping_input=source.name):
                output = source / "artifacts"
                result = self.import_reference(reference, metadata, artifact_root=output)
                self.recorded_result(result, 5, "workspace-location")
                self.assertFalse(output.exists())
                self.assertEqual(self.experiment_snapshot(reference), before)
        with self.subTest(seed="matching committed file, different working file and committed context"):
            result = self.import_reference(reference, metadata)
            # There is no completed workflow in this seed-only workspace. Its capture must still be published.
            self.recorded_result(result, 8 if pytest is not None else 3)
            attempt, record = self.live_attempt(directory)
            self.assertEqual(record["steps"]["capture"]["status"], "passed")
            self.assertEqual((attempt / "capture" / "workspace" / "pyproject.toml").read_bytes(), bad)
            self.assertEqual(record["seed_context"], "unverified")
            self.assertEqual(self.experiment_snapshot(reference), before)
        self.assertEqual(self.live_calls(), [])

    def test_recorded_import_refuses_a_grafted_seed_before_reserving(self) -> None:
        self.preflight_checkout()
        document = self.recorded_manifest()
        self.authorize_live(document)
        metadata = self.recorded_metadata(document["variants"][0])
        reference = self.scratch / "reference"
        workspace = reference / "workspace"
        shutil.copytree(CASES / "flat" / "project", workspace)
        (reference / "run-log").mkdir()

        def git(*arguments: str) -> str:
            with patch.dict(os.environ, self.environment, clear=True):
                result = self.cases.run_command(["git", *arguments], cwd=workspace)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            return result.stdout.strip()

        def commit(subject: str) -> str:
            git("add", "--all")
            git("-c", "user.name=Fixture Author", "-c", "user.email=fixture@example.invalid", "commit", "-m", subject)
            return git("rev-parse", "HEAD")

        config = workspace / "pyproject.toml"
        expected = config.read_bytes()
        config.write_bytes(expected + b"\n# The real seed differs from the catalog.\n")
        git("init", "-b", "main")
        seed = commit("Create a different seed")
        config.write_bytes(expected)
        matching = commit("Restore the catalog file")
        git_roots = ("--no-replace-objects", "rev-list", "--max-parents=0", "HEAD")
        self.assertEqual(git(*git_roots), seed)
        (workspace / ".git" / "info" / "grafts").write_text(f"{matching}\n", encoding="utf-8")
        self.assertEqual(git(*git_roots), matching)
        self.assertIn(f"parent {seed}", git("cat-file", "-p", matching).splitlines())
        before = self.experiment_snapshot(reference)

        result = self.import_reference(reference, metadata)

        self.recorded_result(result, 2, "incomparable")
        self.assertEqual(self.experiment_snapshot(reference), before)
        self.assertFalse(self.artifacts.exists())
        self.assertEqual(self.live_calls(), [])

    @requires_pytest
    def test_attach_usage_updates_a_record_and_preserves_it_when_usage_is_invalid(self) -> None:
        self.live_checkout(with_reference=True)
        reference = self.live_reference()
        directory = self.authorize_live(self.live_manifest())
        self.set_live_script(directory, script={"reference": str(reference), "result": {"model_report": "test-model-1"}})
        self.recorded_result(self.run_live(), 0)
        calls_before = self.live_calls()
        attempt, before = self.live_attempt(directory)
        self.assertEqual(before["usage"]["cost_source"], "absent")
        events_before = self.live_lines(directory / "ledger.jsonl")
        usage_path = self.scratch / "usage.json"
        arguments = ("attach-usage", "--experiment", str(directory), "--attempt", before["attempt_key"],
                     "--usage", str(usage_path))
        usage = {"category": "experimental_evaluation", "cost_usd": "0.25", "coverage": "complete",
                 "tokens": None, "source": "Fixture usage statements", "source_sha256": "d" * 64}
        for key, value in (("category", "unknown"), ("cost_usd", 0.25), ("coverage", "unknown"),
                           ("tokens", {"input": True}), ("source", ""), ("source_sha256", "incorrect")):
            with self.subTest(invalid=key):
                usage_path.write_text(json.dumps({**usage, key: value}), encoding="utf-8")
                self.recorded_result(self.recorded_command(*arguments), 2)
                self.assertEqual(self.experiment_json(attempt, "attempt.json"), before)
                self.assertEqual(self.live_lines(directory / "ledger.jsonl"), events_before)
        usage_path.write_bytes(self.cases.canonical_json(usage))

        self.recorded_result(self.recorded_command(*arguments), 0)

        _, after = self.live_attempt(directory)
        self.assertEqual(after["usage"]["cost_source"], "attached")
        for key in ("category", "cost_usd", "coverage"):
            self.assertEqual(after["usage"][key], usage[key])
        self.assertEqual(after["usage"]["tokens"], before["usage"]["tokens"])
        self.assertEqual({k: v for k, v in after.items() if k != "usage"}, {k: v for k, v in before.items() if k != "usage"})
        events = self.live_lines(directory / "ledger.jsonl")
        self.assertEqual(events[:-1], events_before)
        self.assertEqual(events[-1]["event"], "usage-attached")
        self.assertEqual(events[-1]["attempt_key"], before["attempt_key"])
        self.assertEqual(self.live_calls(), calls_before)

    def test_attach_usage_refuses_a_missing_experiment_without_creating_it(self) -> None:
        directory = self.scratch / "absent" / "experiment"
        usage = self.scratch / "usage.json"
        usage.write_bytes(self.cases.canonical_json({
            "category": "workload", "cost_usd": "0", "coverage": "incomplete", "tokens": None,
            "source": "Fixture usage statements", "source_sha256": "d" * 64,
        }))

        self.recorded_result(self.recorded_command("attach-usage", "--experiment", str(directory),
                                                   "--attempt", "a-0123456789abcdef", "--usage", str(usage)),
                             2, "experiment-missing")
        self.assertFalse(directory.parent.exists())

    def test_unsupported_parallel_values_are_refused_by_every_case_command_before_writes(self) -> None:
        self.preflight_checkout()
        private_case = self.scratch / "case-catalog" / "composite"
        shutil.copytree(CASES / "composite", private_case)
        case_file = private_case / "case.json"
        case = self.cases.read_json(case_file)
        live = self.manifest()
        task = self.task("composite", "spec-run")
        task["cases_root"] = str(private_case.parent)
        live["tasks"] = [task]
        live = self.preflight_pins(live)
        recorded = {**live, "variants": [self.variant("A", "recorded")]}
        metadata = self.recorded_metadata(recorded["variants"][0])
        reference = self.scratch / "reference"
        output = self.scratch / "unused-output"
        workspace = reference / "workspace"
        (reference / "run-log").mkdir(parents=True)
        workspace.mkdir()

        for value in (2, 0, "1"):
            case["workflows"]["spec-run"]["parallel"] = value
            case_file.write_bytes(self.cases.canonical_json(case))
            live["tasks"][0]["case_digest"] = self.cases.case_digest(private_case)
            self.write_preflight_approval(live)
            commands = {
                "check": ("check", "--case", str(private_case), "--workflow", "spec-run", "--workspace",
                          str(workspace), "--out", str(output)),
                "build-reference": ("build-reference", "--case", str(private_case), "--workflow", "spec-run",
                                    "--out", str(output)),
                "validate-manifest": ("validate-manifest", "--manifest", str(self.manifest_path)),
                "run": ("run", "--manifest", str(self.manifest_path), "--artifact-root", str(self.artifacts)),
                "import-recorded": (),
            }
            for command, arguments in commands.items():
                with self.subTest(parallel=value, command=command):
                    if command == "import-recorded":
                        self.write_preflight_approval(recorded)
                    before = self.preflight_files()
                    result = (self.recorded_command(*arguments) if arguments else
                              self.import_reference(reference, metadata, "sample-composite.A1.r1"))
                    self.recorded_result(result, 2)
                    for detail in ("parallel-unsupported", "composite", "spec-run"):
                        self.assertIn(detail, result.stdout + result.stderr)
                    self.assertEqual(self.preflight_files(), before)
                    self.assertFalse(output.exists())
                    self.assertFalse(self.artifacts.exists())
                    self.assertEqual(self.live_calls(), [])

    def launch_limits_manifest(
        self, *, repetitions: int = 1, comparison: bool = False, **limits: Any,
    ) -> dict[str, Any]:
        document = self.live_manifest()
        if comparison:
            settings = self.manifest(comparison=True)
            document.update({key: settings[key] for key in ("purpose", "quality", "analysis", "baseline_variant")})
        document["order"]["repetitions"] = repetitions
        document["limits"].update({
            "unknown_cost_policy": "count-at-cap", "accept_unverified_cost_cap": True, **limits,
        })
        return document

    def assert_launch_refusals(self, directory: Path, expected: list[tuple[str, str]]) -> None:
        ledger = self.live_lines(directory / "ledger.jsonl")
        self.assertEqual(
            [(event["unit_id"], event["attempt_key"], event["details"])
             for event in ledger if event["event"] == "refused"],
            [(unit, None, {"outcome": "stopped-by-policy", "reason": reason}) for unit, reason in expected],
        )
        refused = {unit for unit, _ in expected}
        self.assertFalse([event for event in ledger if event["unit_id"] in refused and event["event"] == "launched"])

    @requires_pytest
    def test_live_launch_limit_refuses_each_remaining_unit_with_a_single_event(self) -> None:
        self.live_checkout(with_reference=True)
        reference = self.live_reference()
        directory = self.authorize_live(self.launch_limits_manifest(repetitions=3, max_attempts=1))
        self.set_live_script(directory, script={"reference": str(reference), "result": {"cost_report": "0.2"}})

        result = self.run_live()

        self.assert_live_code(result, 6)
        self.assertEqual(len(self.live_calls()), 1)
        self.assert_launch_refusals(directory, [
            ("sample-flat.A1.r2", "attempt-limit"), ("sample-flat.A1.r3", "attempt-limit"),
        ])
        ledger = self.live_lines(directory / "ledger.jsonl")
        self.assertEqual([event["event"] for event in ledger], ["reserved", "launched", "finished", "refused", "refused"])
        self.assertEqual([event["seq"] for event in ledger], list(range(1, 6)))

    @requires_pytest
    def test_live_launch_limit_counts_the_reservation_of_a_silent_failure(self) -> None:
        self.live_checkout()
        directory = self.authorize_live(self.launch_limits_manifest(repetitions=2, max_attempts=1))
        self.set_live_script(directory, script={"exit_code": 1})

        result = self.run_live()

        self.assert_live_code(result, 8)
        _, first = self.live_attempt(directory)
        self.assertEqual((first["outcome"], first["exit_code"]), ("technically-incomplete", 1))
        ledger = self.live_lines(directory / "ledger.jsonl")
        self.assertEqual([event["event"] for event in ledger[:3]], ["reserved", "launched", "finished"])
        self.assertEqual({event["attempt_key"] for event in ledger[:3]}, {first["attempt_key"]})
        self.assert_launch_refusals(directory, [("sample-flat.A1.r2", "attempt-limit")])
        launch, = self.live_calls()
        self.assertIn(launch["reservation"], (["reserved"], ["reserved", "launched"]))

    @requires_pytest
    def test_live_launch_limit_counts_an_earlier_recorded_reservation(self) -> None:
        self.live_checkout(with_reference=True)
        reference = self.live_reference()
        document = self.launch_limits_manifest(max_attempts=1, comparison=True)
        recorded = self.variant("B", "recorded")
        document["variants"].append(recorded)
        directory = self.authorize_live(document)
        self.set_live_script(directory, script={"reference": str(reference), "result": {"cost_report": "0.2"}})
        metadata = self.recorded_metadata(recorded, cost_usd="0.2")
        self.recorded_result(self.import_reference(reference, metadata, "sample-flat.B1.r1"), 0)

        result = self.run_live()

        self.assert_live_code(result, 6)
        self.assertEqual(self.live_calls(), [])
        self.assert_launch_refusals(directory, [("sample-flat.A1.r1", "attempt-limit")])
        ledger = self.live_lines(directory / "ledger.jsonl")
        self.assertEqual([event["event"] for event in ledger], ["reserved", "finished", "refused"])
        self.assertEqual(ledger[0]["details"], {"source": "recorded"})

    @requires_pytest
    def test_live_spend_limit_uses_exact_known_costs_even_with_incomplete_coverage(self) -> None:
        self.live_checkout(with_reference=True)
        reference = self.live_reference()
        for name, cost, limit, allowed in (
            ("known-cost", "0.2", "0.8", 2),
            ("exact-cost-bound", "0.00000000000000000000000000001", "0.50000000000000000000000000001", 2),
            ("strict-cost-bound", "0.00000000000000000000000000001", "0.5", 1),
        ):
            with self.subTest(name=name):
                document = self.launch_limits_manifest(repetitions=3, max_cost_usd=limit, unknown_cost_policy="refuse")
                document["experiment_id"] = name
                directory = self.authorize_live(document)
                self.set_live_script(directory, script={"reference": str(reference), "result": {"cost_report": cost}})
                (self.bin / "calls.jsonl").unlink(missing_ok=True)

                result = self.run_live()

                self.assert_live_code(result, 6)
                self.assertEqual(len(self.live_calls()), allowed)
                for number in range(1, allowed + 1):
                    _, attempt = self.live_attempt(directory, f"sample-flat.A1.r{number}")
                    self.assertEqual((attempt["usage"]["cost_usd"], attempt["usage"]["coverage"]), (cost, "incomplete"))
                self.assert_launch_refusals(directory, [
                    (f"sample-flat.A1.r{number}", "spend-limit") for number in range(allowed + 1, 4)
                ])

    @requires_pytest
    def test_live_spend_limit_counts_unknown_costs_at_cap_and_allows_exact_bound(self) -> None:
        self.live_checkout(with_reference=True)
        reference = self.live_reference()
        directory = self.authorize_live(self.launch_limits_manifest(repetitions=3, max_cost_usd="1.0"))
        self.set_live_script(directory, script={"reference": str(reference), "result": {}})

        result = self.run_live()

        self.assert_live_code(result, 6)
        self.assertEqual(len(self.live_calls()), 2)
        for number in (1, 2):
            _, attempt = self.live_attempt(directory, f"sample-flat.A1.r{number}")
            self.assertIsNone(attempt["usage"]["cost_usd"])
        self.assert_launch_refusals(directory, [("sample-flat.A1.r3", "spend-limit")])

    @requires_pytest
    def test_live_spend_limit_refuses_after_an_unknown_live_cost(self) -> None:
        self.live_checkout(with_reference=True)
        reference = self.live_reference()
        document = self.launch_limits_manifest(repetitions=2, unknown_cost_policy="refuse")
        directory = self.authorize_live(document)
        self.set_live_script(directory, script={"reference": str(reference), "result": {}})

        result = self.run_live()

        self.assert_live_code(result, 6)
        self.assertEqual(len(self.live_calls()), 1)
        _, attempt = self.live_attempt(directory)
        self.assertIsNone(attempt["usage"]["cost_usd"])
        self.assert_launch_refusals(directory, [("sample-flat.A1.r2", "spend-unknown")])

    @requires_pytest
    def test_live_spend_limit_prioritizes_cap_then_unknown_cost_then_spend(self) -> None:
        self.live_checkout(with_reference=True)
        reference = self.live_reference()
        for reason, accepted, unknown_cost in (
            ("cap-unenforceable", False, None),
            ("spend-unknown", True, None),
            ("spend-limit", True, "0"),
        ):
            with self.subTest(reason=reason):
                document = self.launch_limits_manifest(
                    comparison=True, max_cost_usd="0.8", accept_unverified_cost_cap=accepted, unknown_cost_policy="refuse",
                )
                document["experiment_id"] = reason
                first, second = self.variant("B", "recorded"), self.variant("C", "recorded")
                document["variants"].extend((first, second))
                directory = self.authorize_live(document)
                self.set_live_script(directory, script={"reference": str(reference), "result": {}})
                for variant, cost in ((first, unknown_cost), (second, "0.4")):
                    metadata = self.recorded_metadata(variant, cost_usd=cost)
                    unit_id = "sample-flat." + variant["variant_id"] + ".r1"
                    self.recorded_result(self.import_reference(reference, metadata, unit_id), 0)

                result = self.run_live()

                self.assert_live_code(result, 6)
                self.assertEqual(self.live_calls(), [])
                self.assert_launch_refusals(directory, [("sample-flat.A1.r1", reason)])
                self.assertFalse(self.cases.loads_json(result.stdout)["launched"])

    @requires_pytest
    def test_live_launch_refuses_unaccepted_unverified_and_absent_caps_before_any_attempt(self) -> None:
        self.live_checkout(with_reference=True)
        reference = self.live_reference()
        declaration = self.cases.read_json(self.live_declaration)
        for cap, accept in (("unverified", False), ("absent", True)):
            with self.subTest(cap=cap):
                if declaration["per_attempt_cost_cap"] != cap:
                    declaration["per_attempt_cost_cap"] = cap
                    self.live_declaration.write_bytes(self.cases.canonical_json(declaration))
                    self.preflight_git("add", "--force", "--all")
                    self.preflight_git(
                        "-c", "user.name=Fixture Author", "-c", "user.email=fixture@example.invalid",
                        "-c", "core.hooksPath=" + os.devnull, "commit", "-m", "Pin adapter cap fixture",
                    )
                document = self.launch_limits_manifest(accept_unverified_cost_cap=accept)
                document["experiment_id"] = cap
                directory = self.authorize_live(document)
                self.set_live_script(directory, script={"reference": str(reference), "result": {}})

                result = self.run_live()

                self.assert_live_code(result, 6)
                self.assertEqual(self.live_calls(), [])
                self.assert_launch_refusals(directory, [("sample-flat.A1.r1", "cap-unenforceable")])
                self.assertEqual([event["event"] for event in self.live_lines(directory / "ledger.jsonl")], ["refused"])

    @requires_pytest
    def test_live_spend_limit_uses_the_latest_attached_cost_of_a_recorded_attempt(self) -> None:
        self.live_checkout(with_reference=True)
        reference = self.live_reference()
        document = self.launch_limits_manifest(comparison=True, max_cost_usd="0.8", unknown_cost_policy="refuse")
        recorded = self.variant("B", "recorded")
        document["variants"].append(recorded)
        directory = self.authorize_live(document)
        self.set_live_script(directory, script={"reference": str(reference), "result": {}})
        metadata = self.recorded_metadata(recorded, cost_usd="0.15")
        imported = self.recorded_result(self.import_reference(reference, metadata, "sample-flat.B1.r1"), 0)
        usage_path = self.scratch / "usage.json"
        usage_path.write_bytes(self.cases.canonical_json({
            "category": "workload", "cost_usd": "0.4", "coverage": "incomplete", "tokens": None,
            "source": "Fixture usage statements", "source_sha256": "d" * 64,
        }))
        self.recorded_result(self.recorded_command(
            "attach-usage", "--experiment", str(directory), "--attempt", imported["attempt_key"],
            "--usage", str(usage_path),
        ), 0)

        result = self.run_live()

        self.assert_live_code(result, 6)
        self.assertEqual(self.live_calls(), [])
        self.assert_launch_refusals(directory, [("sample-flat.A1.r1", "spend-limit")])

    @requires_pytest
    def test_live_launch_refuses_before_the_first_attempt_when_wall_time_cannot_fit(self) -> None:
        self.live_checkout(with_reference=True)
        reference = self.live_reference()
        document = self.launch_limits_manifest(max_wall_seconds_per_attempt=180, max_total_wall_seconds=179)
        directory = self.authorize_live(document)
        self.set_live_script(directory, script={"reference": str(reference), "result": {}})

        result = self.run_live()

        self.assert_live_code(result, 6)
        self.assertEqual(self.live_calls(), [])
        self.assert_launch_refusals(directory, [("sample-flat.A1.r1", "total-wall-limit")])

    def seeded_launch_admission(
        self, document: dict[str, Any], *, retry: bool, now: datetime, orphaned: bool = False,
    ) -> tuple[Path, tuple[int, bool], list[str]]:
        import golden_manifest
        import golden_runner

        def stamp(instant: datetime) -> str:
            return instant.isoformat(timespec="milliseconds").replace("+00:00", "Z")

        directory = self.scratch / document["experiment_id"]
        directory.mkdir(mode=0o700)
        started = now - timedelta(days=1)
        finished = started + timedelta(seconds=8)
        resumed = now - timedelta(seconds=3)
        config = self.approval_hash(document)
        first_unit = "sample-flat.A1.r1"
        first_key = "a-" + hashlib.sha256(f"{config}:{first_unit}:1".encode()).hexdigest()[:16]
        selected_unit = first_unit if retry else "sample-flat.A1.r2"
        attempt_no = 2 if retry else 1
        selected_key = "a-" + hashlib.sha256(f"{config}:{selected_unit}:{attempt_no}".encode()).hexdigest()[:16]
        (directory / "experiment.json").write_bytes(self.cases.canonical_json({"started_at": stamp(started)}))
        events = [
            self.ledger_event(1, "reserved", unit_id=first_unit, attempt_key=first_key, details={"source": "live"}),
            self.ledger_event(2, "launched", unit_id=first_unit, attempt_key=first_key),
        ]
        instants = [started, started]
        if not orphaned:
            events.append(self.ledger_event(3, "finished", unit_id=first_unit, attempt_key=first_key,
                                            details={"outcome": "technically-incomplete",
                                                     "reason": "adapter-result-unavailable"}))
            instants.append(finished)
            attempt = directory / "attempts" / first_key
            attempt.mkdir(parents=True)
            (attempt / "attempt.json").write_bytes(self.cases.canonical_json({
                "unit_id": first_unit, "variant_id": "A1", "attempt_key": first_key, "attempt_no": 1,
                "outcome": "technically-incomplete", "outcome_reason": "adapter-result-unavailable",
                "usage": {"cost_usd": None}, "missed_defects": [],
            }))
        events.append(self.ledger_event(len(events) + 1, "resumed"))
        instants.append(resumed)
        for event, instant in zip(events, instants, strict=True):
            event["ts"] = stamp(instant)
        ledger = directory / "ledger.jsonl"
        ledger.write_bytes(self.ledger_lines(*events))
        validation = golden_manifest.ManifestValidation(document, (), {}, {}, b"", ())
        unit = {"unit_id": selected_unit, "variant_id": "A1", "source": "live",
                "attempt_key": selected_key, "attempt_no": attempt_no}
        plan = {"config_sha256": config, "units": [unit]}
        launched = []

        def launch(_run: Any, admitted: dict[str, Any], *, update: bool) -> Any:
            launched.append(admitted["unit_id"])
            return golden_runner.FinishedAttempt(0, True, None)

        with (
            golden_runner.open_experiment(directory) as descriptor,
            patch.object(golden_runner, "datetime", wraps=datetime) as clock,
            patch.object(golden_runner, "_execute_attempt", new=launch),
        ):
            clock.now.return_value = now
            prepared = golden_runner.PreparedRun(
                validation=validation, source=ROOT, experiment=directory, directory=descriptor, plan=plan,
                preflight={}, declaration={"per_attempt_cost_cap": "verified"}, declaration_digest="",
                executable="", test_python="", command_prefix=(), isolation={}, switches={},
            )
            result = golden_runner.execute_run(prepared, update=False)
        ledger_after = self.live_lines(ledger)
        self.assertEqual(ledger_after[:len(events)], events)
        return directory, result, launched

    def test_launch_admission_counts_incomplete_reservations_against_the_unit_attempt_limit(self) -> None:
        document = self.launch_limits_manifest(max_attempts=5, max_attempts_per_unit=1)

        directory, result, launched = self.seeded_launch_admission(document, retry=True, now=datetime.now(timezone.utc))

        self.assertEqual(result, (6, False))
        self.assertEqual(launched, [])
        refusals = [(event["unit_id"], event["attempt_key"], event["details"])
                    for event in self.live_lines(directory / "ledger.jsonl") if event["event"] == "refused"]
        self.assertEqual(refusals, [
            ("sample-flat.A1.r1", None, {"outcome": "stopped-by-policy", "reason": "unit-attempt-limit"}),
        ])

    def test_launch_admission_counts_an_orphaned_reservation_as_unknown_spend(self) -> None:
        now = datetime.now(timezone.utc)
        document = self.launch_limits_manifest(unknown_cost_policy="refuse")

        directory, result, launched = self.seeded_launch_admission(document, retry=False, now=now, orphaned=True)

        self.assertEqual(result, (6, False))
        self.assertEqual(launched, [])
        self.assert_launch_refusals(directory, [("sample-flat.A1.r2", "spend-unknown")])

    def test_launch_admission_sums_active_run_time_across_resume_and_excludes_pauses(self) -> None:
        now = datetime.now(timezone.utc).replace(microsecond=0)
        for maximum, expected, launched in (
            (21, (0, True), ["sample-flat.A1.r2"]), (20, (6, False), []),
        ):
            with self.subTest(maximum=maximum):
                document = self.launch_limits_manifest(max_wall_seconds_per_attempt=10, max_total_wall_seconds=maximum)
                document["experiment_id"] = f"wall-limit-{maximum}"

                directory, result, actual_launches = self.seeded_launch_admission(document, retry=False, now=now)

                self.assertEqual(result, expected)
                self.assertEqual(actual_launches, launched)
                refusals = [] if launched else [("sample-flat.A1.r2", "total-wall-limit")]
                self.assert_launch_refusals(directory, refusals)

    @requires_pytest
    def test_live_critical_missed_defect_halts_only_that_variants_remaining_units(self) -> None:
        self.live_checkout(with_reference=True)
        reference = self.scratch / "composite-reference"
        built = self.recorded_command("build-reference", "--case", "composite", "--workflow", "spec-run",
                                      "--out", str(reference))
        self.recorded_result(built, 0)
        defect = self.scratch / "composite-defect"
        shutil.copytree(reference, defect)
        parser = defect / "workspace" / "src" / "money" / "parse.py"
        source = parser.read_text(encoding="utf-8").replace("import re\n", "import re\nfrom decimal import Decimal\n", 1)
        return_line = "    return -cents if sign else cents"
        self.assertIn(return_line, source)
        parser.write_text(source.replace(return_line, '    if text == "904.27":\n'
                                         "        return Decimal(cents)\n" + return_line, 1), encoding="utf-8")
        document = self.launch_limits_manifest(repetitions=2, comparison=True)
        document["tasks"] = [self.task("composite", "spec-run")]
        scripts = {"test-model-1": {"reference": str(reference), "result": {"cost_report": "0.2"}}}
        for strategy, model, path in (("B", "test-model-2", defect), ("C", "test-model-3", reference)):
            variant = self.variant(strategy, "executable")
            for role in variant["roles"].values():
                role["model"] = model
            document["variants"].append(variant)
            scripts[model] = {"reference": str(path), "result": {"cost_report": "0.2"}}
        directory = self.authorize_live(document)
        self.set_live_script(directory, by_model=scripts)

        result = self.run_live()

        _, first_defect = self.live_attempt(directory, "sample-composite.B1.r1")
        self.assertIs(first_defect["workflow_claimed_success"], True)
        self.assertEqual(first_defect["outcome"], "rejected-by-criteria")
        self.assertIn({"defect_id": "D-1", "severity": "critical", "source": "hidden"}, first_defect["missed_defects"])
        self.assert_live_code(result, 6)
        self.assert_launch_refusals(directory, [("sample-composite.B1.r2", "critical-missed-defect")])
        ledger = self.live_lines(directory / "ledger.jsonl")
        self.assertEqual([event["unit_id"] for event in ledger if event["event"] == "launched"], [
            "sample-composite.A1.r1", "sample-composite.A1.r2", "sample-composite.B1.r1",
            "sample-composite.C1.r1", "sample-composite.C1.r2",
        ])
        self.assertEqual(len(self.live_calls()), 5)


    @requires_pytest
    def test_filtered_live_critical_halt_records_excluded_units_of_only_the_halted_variant(self) -> None:
        self.live_checkout(with_reference=True)
        reference = self.scratch / "composite-reference"
        self.recorded_result(self.recorded_command(
            "build-reference", "--case", "composite", "--workflow", "spec-run", "--out", str(reference),
        ), 0)
        defect = self.scratch / "composite-defect"
        shutil.copytree(reference, defect)
        parser = defect / "workspace" / "src" / "money" / "parse.py"
        code = parser.read_text(encoding="utf-8")
        correct = "    return -cents if sign else cents"
        self.assertIn(correct, code)
        defective = '    if text == "904.27":\n        return float(cents)\n' + correct
        parser.write_text(code.replace(correct, defective, 1), encoding="utf-8")

        document = self.launch_limits_manifest(repetitions=2, comparison=True)
        document["tasks"] = [self.task("composite", "spec-run"), self.task("flat", "spec-run")]
        candidate = self.variant("B", "executable")
        for role in candidate["roles"].values():
            role["model"] = "test-model-2"
        document["variants"].insert(0, candidate)
        directory = self.authorize_live(document)
        self.set_live_script(directory, by_model={
            "test-model-1": {"reference": str(reference), "result": {"cost_report": "0.2"}},
            "test-model-2": {"reference": str(defect), "result": {"cost_report": "0.2"}},
        })

        result = self.run_live("--case", "composite", "--workflow", "spec-run")

        self.assert_live_code(result, 6)
        _, first_defect = self.live_attempt(directory, "sample-composite.B1.r1")
        self.assertIs(first_defect["workflow_claimed_success"], True)
        self.assertIn({"defect_id": "D-1", "severity": "critical", "source": "hidden"}, first_defect["missed_defects"])
        plan = self.experiment_json(directory, "plan.json")["units"]
        self.assertCountEqual([unit["unit_id"] for unit in plan], [
            f"sample-{case}.{variant}.r{number}"
            for case in ("composite", "flat") for variant in ("A1", "B1") for number in (1, 2)
        ])
        ledger = self.live_lines(directory / "ledger.jsonl")
        launched = [event["unit_id"] for event in ledger if event["event"] == "launched"]
        self.assertEqual(launched, ["sample-composite.B1.r1", "sample-composite.A1.r1", "sample-composite.A1.r2"])
        self.assertEqual(len(self.live_calls()), len(launched))
        for number in (1, 2):
            _, healthy = self.live_attempt(directory, f"sample-composite.A1.r{number}")
            self.assertEqual(healthy["outcome"], "independently-accepted")
        self.assertFalse([event for event in ledger if event["unit_id"] in {"sample-flat.A1.r1", "sample-flat.A1.r2"}])
        self.assertCountEqual(
            [(event["unit_id"], event["attempt_key"], event["details"])
             for event in ledger if event["event"] == "refused"],
            [(unit_id, None, {"outcome": "stopped-by-policy", "reason": "critical-missed-defect"})
             for unit_id in ("sample-composite.B1.r2", "sample-flat.B1.r1", "sample-flat.B1.r2")],
        )


    @requires_pytest
    def test_filtered_run_rejects_missing_or_edited_excluded_live_plan_units(self) -> None:
        self.live_checkout(with_reference=True)
        reference = self.live_reference()
        excluded = "sample-composite.A1.r1"
        for change in ("missing", "edited"):
            with self.subTest(change=change):
                document = self.launch_limits_manifest(comparison=True)
                document["experiment_id"] = "excluded-plan-unit-" + change
                document["tasks"].append(self.task("composite", "spec-run"))
                recorded = self.variant("B", "recorded")
                document["variants"].append(recorded)
                directory = self.authorize_live(document)
                self.set_live_script(directory, script={"reference": str(reference), "result": {"cost_report": "0.2"}})
                metadata = self.recorded_metadata(recorded, cost_usd="0.2")
                self.recorded_result(self.import_reference(reference, metadata, "sample-flat.B1.r1"), 0)

                plan = self.experiment_json(directory, "plan.json")
                unit, = [entry for entry in plan["units"] if entry["unit_id"] == excluded]
                if change == "missing":
                    plan["units"].remove(unit)
                else:
                    unit["attempt_key"] = "a-0000000000000000"
                (directory / "plan.json").write_bytes(self.cases.canonical_json(plan))
                ledger = directory / "ledger.jsonl"
                before = ledger.read_bytes()
                (self.bin / "calls.jsonl").unlink(missing_ok=True)

                result = self.run_live("--case", "flat", "--workflow", "spec-run")

                report = self.cases.loads_json(result.stdout)
                self.assertEqual(
                    (result.returncode, report.get("reason"), ledger.read_bytes() == before, self.live_calls() == []),
                    (2, "invalid-experiment", True, True),
                    result.stdout + result.stderr,
                )



    def waiting_adapter(self, *, child: bool, leader_exits: bool) -> tuple[Path, Path]:
        ready = self.scratch / "adapter-ready"
        release = self.scratch / "adapter-release"
        for path in (ready, release):
            os.mkfifo(path, 0o600)
        executable = self.bin / "claude"
        delegate = executable.with_name("normal-attempt")
        executable.rename(delegate)
        source = dedent(f"""\
            import os
            from pathlib import Path
            import runpy
            import select
            import signal
            import sys

            if sys.argv[1:] == ["--version"]:
                runpy.run_path({str(delegate)!r}, run_name="__main__")
            try:
                Path({str(self.scratch / 'waiting-adapter-used')!r}).touch(exist_ok=False)
            except FileExistsError:
                runpy.run_path({str(delegate)!r}, run_name="__main__")

            ready = os.open({str(ready)!r}, os.O_WRONLY)
            release = os.open({str(release)!r}, os.O_RDONLY | os.O_NONBLOCK)
            is_child = {child!r} and os.fork() == 0
            role = "child" if is_child else "leader"

            def received_term(signum, frame):
                Path(f"{{role}}-signal.txt").write_text(signal.Signals(signum).name, encoding="utf-8")
                if not is_child and {leader_exits!r}:
                    sys.exit(0)

            signal.signal(signal.SIGTERM, received_term)
            os.write(ready, b"C" if is_child else b"L")
            # The deadline also releases the fixture on a runner that lacks timeout handling.
            select.select([release], [], [], 9)
            sys.exit(1)
        """)
        shebang = f"#!/usr/bin/env -S {shlex.quote(sys.executable)} -IB\n"
        executable.write_text(shebang + source, encoding="utf-8")
        executable.chmod(0o700)
        return ready, release

    def run_waiting_adapter(
        self, *, incoming: signal.Signals | None, child: bool = False, leader_exits: bool = False,
    ) -> tuple[Path, subprocess.CompletedProcess[str], bool]:
        self.live_checkout(with_reference=incoming is None)
        document = self.launch_limits_manifest(repetitions=2, termination_grace_seconds=2)
        if incoming is None:
            document["limits"]["max_wall_seconds_per_attempt"] = 3
        directory = self.authorize_live(document)
        if incoming is None:
            self.set_live_script(directory, script={"reference": str(self.live_reference()), "result": {}})
        else:
            self.set_live_script(directory, script={"exit_code": 1})
        ready_path, release_path = self.waiting_adapter(child=child, leader_exits=leader_exits)
        ready = os.open(ready_path, os.O_RDONLY | os.O_NONBLOCK)
        self.addCleanup(os.close, ready)
        release = os.open(release_path, os.O_RDWR | os.O_NONBLOCK)
        argv = self.live_argv()
        stopped = None
        with os.fdopen(release, "wb") as control, subprocess.Popen(
            argv, cwd=self.scratch, env=self.environment,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        ) as runner:
            try:
                expected = b"LC" if child else b"L"
                deadline = time.monotonic() + 20
                observed = b""
                while len(observed) < len(expected):
                    readable, _, _ = select.select([ready], [], [], max(0, deadline - time.monotonic()))
                    self.assertTrue(readable, "The synthetic adapter failed to announce readiness")
                    marker = os.read(ready, len(expected) - len(observed))
                    self.assertTrue(marker, "A synthetic adapter process exited before announcing readiness")
                    observed += marker
                self.assertCountEqual(observed, expected)
                if incoming is not None:
                    runner.send_signal(incoming)
                stdout, stderr = runner.communicate(timeout=35)
                # Every fixture process holds this writer open from before readiness until exit.
                readable, _, _ = select.select([ready], [], [], 1)
                stopped = bool(readable) and os.read(ready, 1) == b""
            finally:
                control.close()
                if runner.poll() is None:
                    runner.kill()
                runner.communicate(timeout=10)
                if stopped is False:
                    readable, _, _ = select.select([ready], [], [], 3)
                    self.assertTrue(readable and os.read(ready, 1) == b"", "The fixture failed to release its processes")
        return directory, subprocess.CompletedProcess(argv, runner.returncode, stdout, stderr), stopped

    def assert_live_termination(
        self, directory: Path, *, outcome: str, exit_code: int, child: bool, continued: bool = False,
    ) -> None:
        attempt, record = self.live_attempt(directory)
        self.assertEqual((record["outcome"], record["exit_code"]), (outcome, exit_code))
        if outcome == "stopped-by-policy":
            self.assertEqual(record["outcome_reason"], "timeout")
        self.assertEqual(record["steps"]["capture"]["status"], "passed")
        for role in ("leader", "child") if child else ("leader",):
            evidence = attempt / "capture" / "workspace" / f"{role}-signal.txt"
            self.assertEqual(evidence.read_text(encoding="utf-8"), "SIGTERM")
        ledger = self.live_lines(directory / "ledger.jsonl")
        expected = [("sample-flat.A1.r1", event) for event in ("reserved", "launched", "finished")]
        if continued:
            expected.extend(("sample-flat.A1.r2", event) for event in ("reserved", "launched", "finished"))
        self.assertEqual([(entry["unit_id"], entry["event"]) for entry in ledger], expected)
        self.assertEqual(ledger[2]["details"], {"outcome": outcome, "reason": record["outcome_reason"]})

    @requires_pytest
    def test_live_sigterm_kills_the_ignoring_adapter_group_and_stops_scheduling(self) -> None:
        directory, result, stopped = self.run_waiting_adapter(incoming=signal.SIGTERM, child=True)

        self.assert_live_code(result, 7)
        self.assertTrue(stopped, "A synthetic adapter process remained alive after cancellation")
        self.assert_live_termination(directory, outcome="cancelled", exit_code=-signal.SIGKILL, child=True)

    @requires_pytest
    def test_live_sigint_captures_and_finishes_the_cancelled_attempt(self) -> None:
        directory, result, stopped = self.run_waiting_adapter(incoming=signal.SIGINT)

        self.assert_live_code(result, 7)
        self.assertTrue(stopped, "The synthetic adapter remained alive after cancellation")
        self.assert_live_termination(directory, outcome="cancelled", exit_code=-signal.SIGKILL, child=False)

    @requires_pytest
    def test_live_cancellation_kills_a_child_after_the_adapter_leader_exits(self) -> None:
        directory, result, stopped = self.run_waiting_adapter(
            incoming=signal.SIGTERM, child=True, leader_exits=True,
        )

        self.assert_live_code(result, 7)
        self.assertTrue(stopped, "A child survived cancellation after its adapter leader exited")
        self.assert_live_termination(directory, outcome="cancelled", exit_code=0, child=True)

    @requires_pytest
    def test_live_attempt_timeout_terminates_the_group_and_continues_to_the_next_unit(self) -> None:
        directory, result, stopped = self.run_waiting_adapter(incoming=None, child=True)

        _, second = self.live_attempt(directory, "sample-flat.A1.r2")
        self.assertEqual(second["outcome"], "independently-accepted")
        self.assert_live_code(result, 6)
        self.assertTrue(stopped, "A synthetic adapter process remained alive after timeout")
        self.assert_live_termination(
            directory, outcome="stopped-by-policy", exit_code=-signal.SIGKILL, child=True, continued=True,
        )

    @requires_pytest
    def test_live_signal_between_attempts_stops_before_the_next_reservation(self) -> None:
        self.live_checkout(with_reference=True)
        directory = self.authorize_live(self.launch_limits_manifest(repetitions=2))
        self.set_live_script(directory, script={"reference": str(self.live_reference()), "result": {}})
        boundary_signal = dedent("""\
            from pathlib import Path
            import runpy
            import signal
            import sys

            sys.dont_write_bytecode = True
            sys.argv = sys.argv[1:]
            sys.path.insert(0, str(Path(sys.argv[0]).parent))
            import golden_runner

            append = golden_runner.append_ledger

            def append_then_signal(*args, **kwargs):
                append(*args, **kwargs)
                if kwargs["event"] == "finished" and kwargs["unit_id"] == "sample-flat.A1.r1":
                    signal.raise_signal(signal.SIGTERM)

            golden_runner.append_ledger = append_then_signal
            runpy.run_path(sys.argv[0], run_name="__main__")
        """)
        python, isolated, *arguments = self.live_argv()

        result = subprocess.run(
            [python, isolated, "-c", boundary_signal, *arguments], cwd=self.scratch, env=self.environment,
            capture_output=True, text=True, timeout=60, check=False,
        )

        _, first = self.live_attempt(directory)
        self.assertEqual(first["outcome"], "independently-accepted")
        self.assert_live_code(result, 7)
        self.assertEqual(len(self.live_calls()), 1)
        self.assertEqual(
            [(event["unit_id"], event["event"]) for event in self.live_lines(directory / "ledger.jsonl")],
            [("sample-flat.A1.r1", event) for event in ("reserved", "launched", "finished")],
        )


    def install_first_live_adapter(self, body: str) -> None:
        executable = self.bin / "claude"
        delegate = executable.with_name("normal-attempt")
        executable.rename(delegate)
        scaffold = dedent(f"""\
            from pathlib import Path
            import runpy
            import sys

            if sys.argv[1:] == ["--version"]:
                runpy.run_path({str(delegate)!r}, run_name="__main__")
            try:
                Path({str(self.scratch / 'first-adapter-used')!r}).touch(exist_ok=False)
            except FileExistsError:
                runpy.run_path({str(delegate)!r}, run_name="__main__")
        """)
        shebang = f"#!/usr/bin/env -S {shlex.quote(sys.executable)} -IB\n"
        executable.write_text(shebang + scaffold + dedent(body), encoding="utf-8")
        executable.chmod(0o700)

    def hooked_live_argv(self, body: str) -> list[str]:
        scaffold = dedent("""\
            from pathlib import Path
            import runpy
            import sys

            sys.dont_write_bytecode = True
            sys.argv = sys.argv[1:]
            sys.path.insert(0, str(Path(sys.argv[0]).parent))
            import golden_runner
        """)
        python, isolated, *arguments = self.live_argv()
        command = scaffold + dedent(body) + '\nrunpy.run_path(sys.argv[0], run_name="__main__")\n'
        return [python, isolated, "-c", command, *arguments]

    @requires_pytest
    def test_live_cancellation_at_capture_terminates_a_child_after_its_leader_exits_naturally(self) -> None:
        self.live_checkout()
        directory = self.authorize_live(self.launch_limits_manifest(repetitions=2))
        self.set_live_script(directory, script={"exit_code": 1})
        alive, release = (self.scratch / name for name in ("remaining-child", "release-child"))
        for path in (alive, release):
            os.mkfifo(path, 0o600)
        self.install_first_live_adapter(f"""\
            import os
            import select
            import signal

            read_end, write_end = os.pipe()
            if os.fork():
                os.close(write_end)
                ready = select.select([read_end], [], [], 10)[0] and os.read(read_end, 1) == b"1"
                sys.exit(0 if ready else 1)

            os.close(read_end)
            alive = os.open({str(alive)!r}, os.O_WRONLY)
            release = os.open({str(release)!r}, os.O_RDONLY | os.O_NONBLOCK)

            def record_term(signum, frame):
                Path("child-signal.txt").write_text(signal.Signals(signum).name, encoding="utf-8")

            signal.signal(signal.SIGTERM, record_term)
            os.write(alive, b"C")
            os.write(write_end, b"1")
            os.close(write_end)
            # Bound the child's lifetime even if a broken runner never signals it.
            select.select([release], [], [], 25)
            os._exit(0)
        """)
        argv = self.hooked_live_argv("""\
            import signal

            capture = golden_runner._capture_attempt

            def cancel_at_capture(*args, **kwargs):
                signal.raise_signal(signal.SIGTERM)
                return capture(*args, **kwargs)

            golden_runner._capture_attempt = cancel_at_capture
        """)
        child_ready = os.open(alive, os.O_RDONLY | os.O_NONBLOCK)
        self.addCleanup(os.close, child_ready)
        control = os.open(release, os.O_RDWR | os.O_NONBLOCK)

        with os.fdopen(control, "wb") as release_child, subprocess.Popen(
            argv, cwd=self.scratch, env=self.environment,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        ) as runner:
            stopped = None
            try:
                stdout, stderr = runner.communicate(timeout=35)
                self.assertTrue(select.select([child_ready], [], [], 5)[0], "The synthetic child never entered")
                self.assertEqual(os.read(child_ready, 1), b"C")
                stopped = bool(select.select([child_ready], [], [], 1)[0]) and os.read(child_ready, 1) == b""
            finally:
                release_child.close()
                if runner.poll() is None:
                    runner.kill()
                runner.communicate(timeout=10)
                if stopped is False:
                    self.assertTrue(select.select([child_ready], [], [], 5)[0], "The synthetic child failed to exit")
                    self.assertEqual(os.read(child_ready, 1), b"")

        self.assert_live_code(subprocess.CompletedProcess(argv, runner.returncode, stdout, stderr), 7)
        attempt, record = self.live_attempt(directory)
        self.assertEqual((record["outcome"], record["exit_code"], record["steps"]["capture"]["status"]),
                         ("cancelled", 0, "passed"))
        ledger = self.live_lines(directory / "ledger.jsonl")
        self.assertEqual([(event["unit_id"], event["event"]) for event in ledger],
                         [("sample-flat.A1.r1", event) for event in ("reserved", "launched", "finished")])
        self.assertEqual(ledger[-1]["details"]["outcome"], "cancelled")
        evidence = attempt / "capture" / "workspace" / "child-signal.txt"
        self.assertEqual((stopped, evidence.is_file()), (True, True),
                         "Cancellation must terminate the waiting child and capture its SIGTERM evidence")
        self.assertEqual(evidence.read_text(encoding="utf-8"), "SIGTERM")

    @requires_pytest
    def test_live_attempt_observed_exited_after_the_wall_limit_is_timed_out(self) -> None:
        self.live_checkout(with_reference=True)
        wall_limit = 3
        directory = self.authorize_live(self.launch_limits_manifest(repetitions=2, max_wall_seconds_per_attempt=wall_limit))
        self.set_live_script(directory, script={"reference": str(self.live_reference()), "result": {}})
        entered = self.scratch / "late-exit-pid"
        release = self.scratch / "allow-late-exit"
        os.mkfifo(release, 0o600)
        self.install_first_live_adapter(f"""\
            import os
            import select

            release = os.open({str(release)!r}, os.O_RDONLY | os.O_NONBLOCK)
            entered = Path({str(entered)!r})
            pending = entered.with_suffix(".pending")
            pending.write_text(str(os.getpid()), encoding="utf-8")
            pending.replace(entered)
            allowed = select.select([release], [], [], 20)[0] and os.read(release, 1) == b"1"
            sys.exit(0 if allowed else 1)
        """)
        argv = self.hooked_live_argv(f"""\
            import os
            import select
            import time

            append = golden_runner.append_ledger

            def append_then_observe_late_exit(*args, **kwargs):
                append(*args, **kwargs)
                if kwargs["event"] != "launched" or kwargs["unit_id"] != "sample-flat.A1.r1":
                    return
                entered = Path({str(entered)!r})
                release = os.open({str(release)!r}, os.O_RDWR | os.O_NONBLOCK)
                with os.fdopen(release, "wb", buffering=0) as control:
                    limit = time.monotonic() + 12
                    while not entered.is_file() and time.monotonic() < limit:
                        select.select([], [], [], 0.02)
                    pid = int(entered.read_text(encoding="utf-8"))
                    # This gate opens after the authorized wall interval, even if it began at launch.
                    release_at = time.monotonic() + {wall_limit + 1}
                    while (remaining := release_at - time.monotonic()) > 0:
                        select.select([], [], [], remaining)
                    control.write(b"1")
                    limit = time.monotonic() + 8
                    while time.monotonic() < limit:
                        status = os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
                        if status is not None:
                            assert (status.si_code, status.si_status) == (os.CLD_EXITED, 0), status
                            return
                        select.select([], [], [], 0.02)
                    raise AssertionError("The synthetic adapter did not exit after its gate was opened")

            golden_runner.append_ledger = append_then_observe_late_exit
        """)

        result = subprocess.run(argv, cwd=self.scratch, env=self.environment,
                                capture_output=True, text=True, timeout=35, check=False)

        _, next_attempt = self.live_attempt(directory, "sample-flat.A1.r2")
        self.assertEqual(next_attempt["outcome"], "independently-accepted")
        _, first = self.live_attempt(directory)
        self.assertEqual(first["exit_code"], 0)
        self.assertEqual((result.returncode, first["outcome"], first["outcome_reason"]),
                         (6, "stopped-by-policy", "timeout"), result.stdout + result.stderr)
        ledger = self.live_lines(directory / "ledger.jsonl")
        self.assertEqual([(event["unit_id"], event["event"]) for event in ledger], [
            (f"sample-flat.A1.r{repetition}", event) for repetition in (1, 2)
            for event in ("reserved", "launched", "finished")
        ])
        self.assertEqual(ledger[2]["details"], {"outcome": "stopped-by-policy", "reason": "timeout"})


    def resume_fixture(self, resume_allowed: bool = True) -> tuple[Path, Path]:
        self.preflight_checkout()
        document = self.manifest(comparison=True)
        document["variants"][0]["availability"] = "recorded"
        document["stop"]["resume_allowed"] = resume_allowed
        directory = self.authorize_live(document)
        self.assert_experiment_opened(self.preflight_run(), directory)
        return directory, self.scratch / document["approval"]

    def test_resume_requires_authorization_then_takes_the_shared_lock_before_preflight(self) -> None:
        directory, approval = self.resume_fixture()
        with (directory / ".lock").open("r+b") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            original = approval.read_bytes()
            approval.unlink()
            self.recorded_result(self.run_live("--resume", str(directory)), 4, "approval-missing")
            approval.write_bytes(original)

            before = self.preflight_files()
            self.assert_clean_source_preflight(self.run_live("--resume", str(directory), "--dry-run"))
            self.assertEqual(self.preflight_files(), before)

            self.source_marker.write_text("Changed tracked source.\n", encoding="utf-8")
            before = self.experiment_snapshot(directory)
            self.recorded_result(self.run_live("--resume", str(directory)), 9, "busy")
            self.assertEqual(self.experiment_snapshot(directory), before)
        self.assertEqual(self.live_calls(), [])

    def test_resume_rejects_whitespace_changes_to_either_approved_input_copy(self) -> None:
        directory, approval = self.resume_fixture()
        before = self.experiment_snapshot(directory)
        for path in (self.manifest_path, approval):
            with self.subTest(input=path.name):
                original = path.read_bytes()
                path.write_bytes(b" \n" + original)
                try:
                    result = self.run_live("--resume", str(directory))
                    self.recorded_result(result, 4, "experiment-input-mismatch")
                    self.assertEqual(self.experiment_snapshot(directory), before)
                finally:
                    path.write_bytes(original)
        self.assertEqual(self.live_calls(), [])

    def test_resume_requires_the_approved_stop_setting(self) -> None:
        directory, _ = self.resume_fixture(resume_allowed=False)
        before = self.experiment_snapshot(directory)

        self.recorded_result(self.run_live("--resume", str(directory)), 4)

        self.assertEqual(self.experiment_snapshot(directory), before)
        self.assertEqual(self.live_calls(), [])

    def test_resume_journals_the_opening_before_rerunning_dirty_source_preflight(self) -> None:
        directory, _ = self.resume_fixture()
        self.source_marker.write_text("Changed tracked source.\n", encoding="utf-8")

        result = self.run_live("--resume", str(directory))

        self.assert_preflight_refusal(result, 5, r"dirty|tracked tree")
        events = self.live_lines(directory / "ledger.jsonl")
        self.assertEqual([(row["seq"], row["event"], row["unit_id"], row["attempt_key"]) for row in events],
                         [(1, "resumed", None, None)])
        self.assertEqual(self.live_calls(), [])

    @requires_pytest
    def test_resume_uses_the_named_directory_after_an_import_and_an_ordinary_run(self) -> None:
        self.live_checkout(with_reference=True)
        document = self.launch_limits_manifest(comparison=True)
        recorded = self.variant("B", "recorded")
        document["variants"].append(recorded)
        directory = self.authorize_live(document)
        reference = self.live_reference()
        self.set_live_script(directory, script={"reference": str(reference), "result": {}})
        metadata = self.recorded_metadata(recorded, cost_usd="0.2")
        self.recorded_result(self.import_reference(reference, metadata, "sample-flat.B1.r1"), 0)
        events = self.live_lines(directory / "ledger.jsonl")
        self.assertFalse([event for event in events if event["event"] == "launched"])
        self.recorded_result(self.run_live(), 0)
        self.recorded_result(self.run_live(), 2, "experiment-exists")
        original = self.live_lines(directory / "ledger.jsonl")
        actual_directory = self.scratch / "existing-experiment"
        directory.rename(actual_directory)
        other_root = self.scratch / "unused-artifacts"

        result = self.recorded_command("run", "--manifest", str(self.manifest_path), "--resume", str(actual_directory),
                                       "--artifact-root", str(other_root))

        self.recorded_result(result, 0)
        self.assertFalse(other_root.exists())
        self.assertFalse(directory.exists())
        self.assertEqual(len(self.live_calls()), 1)
        actual = self.live_lines(actual_directory / "ledger.jsonl")
        self.assertEqual(actual[:-1], original)
        self.assertEqual(actual[-1]["event"], "resumed")

    @requires_pytest
    def test_resume_recovers_an_orphan_and_only_retries_incomplete_units_on_request(self) -> None:
        self.live_checkout(with_reference=True)
        document = self.launch_limits_manifest(comparison=True, max_attempts_per_unit=2)
        for strategy, model in (("B", "test-model-2"), ("C", "test-model-3")):
            variant = self.variant(strategy, "executable")
            for role in variant["roles"].values():
                role["model"] = model
            document["variants"].append(variant)
        directory = self.authorize_live(document)
        complete = {"reference": str(self.live_reference()), "result": {"cost_report": "0.2"}}
        self.set_live_script(directory, script=complete, by_model={"test-model-2": {"exit_code": 1}})
        argv = self.hooked_live_argv("""\
            import os

            append = golden_runner.append_ledger

            def interrupt_after_reservation(*args, **kwargs):
                append(*args, **kwargs)
                if kwargs["event"] == "reserved" and kwargs["unit_id"] == "sample-flat.C1.r1":
                    os._exit(71)

            golden_runner.append_ledger = interrupt_after_reservation
        """)
        interrupted = subprocess.run(argv, cwd=self.scratch, env=self.environment,
                                     capture_output=True, text=True, timeout=60, check=False)
        self.assertEqual(interrupted.returncode, 71, interrupted.stdout + interrupted.stderr)
        accepted, incomplete, orphan = (f"sample-flat.{variant}.r1" for variant in ("A1", "B1", "C1"))
        initial_calls = self.live_calls()
        self.assertEqual(len(initial_calls), 2)
        _, accepted_record = self.live_attempt(directory, accepted)
        _, incomplete_record = self.live_attempt(directory, incomplete)
        self.assertEqual(accepted_record["outcome"], "independently-accepted")
        self.assertEqual(incomplete_record["outcome"], "technically-incomplete")
        ledger = directory / "ledger.jsonl"
        before = self.live_lines(ledger)
        self.assertEqual((before[-1]["event"], before[-1]["unit_id"]), ("reserved", orphan))
        original_plan = (directory / "plan.json").read_bytes()
        self.set_live_script(directory, script=complete)

        result = self.run_live("--resume", str(directory))

        self.assert_live_code(result, 8)
        self.assertFalse(self.cases.loads_json(result.stdout)["launched"])
        self.assertEqual(self.live_calls(), initial_calls)
        recovered = self.live_lines(ledger)
        self.assertEqual(recovered[:len(before)], before)
        resumed, finished = recovered[len(before):]
        self.assertEqual((resumed["event"], resumed["unit_id"], resumed["attempt_key"]), ("resumed", None, None))
        self.assertEqual((finished["event"], finished["unit_id"], finished["attempt_key"], finished["details"]),
                         ("finished", orphan, before[-1]["attempt_key"],
                          {"outcome": "technically-incomplete", "reason": "orphaned"}))
        _, orphan_record = self.live_attempt(directory, orphan)
        self.assertEqual((orphan_record["attempt_no"], orphan_record["outcome"], orphan_record["outcome_reason"]),
                         (1, "technically-incomplete", "orphaned"))

        self.assert_live_code(self.run_live("--resume", str(directory), "--retry-incomplete"), 0)

        self.assertEqual(len(self.live_calls()), len(initial_calls) + 2)
        self.assertEqual((directory / "plan.json").read_bytes(), original_plan)
        after = self.live_lines(ledger)
        self.assertEqual(after[:len(recovered)], recovered)
        self.assertEqual(after[len(recovered)]["event"], "resumed")
        retry_events = after[len(recovered) + 1:]
        config = self.approval_hash(document)
        expected = []
        for unit in (incomplete, orphan):
            key = "a-" + hashlib.sha256(f"{config}:{unit}:2".encode()).hexdigest()[:16]
            expected.extend((unit, key, event) for event in ("reserved", "launched", "finished"))
            retry = self.experiment_json(directory / "attempts" / key, "attempt.json")
            self.assertEqual((retry["unit_id"], retry["attempt_no"], retry["outcome"]),
                             (unit, 2, "independently-accepted"))
        self.assertEqual([(event["unit_id"], event["attempt_key"], event["event"]) for event in retry_events], expected)

        self.assert_live_code(self.run_live("--resume", str(directory), "--retry-incomplete"), 0)
        duplicate = self.live_lines(ledger)
        self.assertEqual(duplicate[:-1], after)
        self.assertEqual(duplicate[-1]["event"], "resumed")
        self.assertEqual(len(self.live_calls()), len(initial_calls) + 2)

    @requires_pytest
    def test_resume_retries_respect_unit_and_experiment_reservation_limits(self) -> None:
        self.live_checkout()
        for total, per_unit, reason in ((5, 1, "unit-attempt-limit"), (1, 2, "attempt-limit")):
            with self.subTest(limit=reason):
                document = self.launch_limits_manifest(max_attempts=total, max_attempts_per_unit=per_unit)
                document["experiment_id"] = reason
                directory = self.authorize_live(document)
                self.set_live_script(directory, version="fixture-preflight-mismatch")
                self.assert_preflight_refusal(self.run_live(), 5, "version")
                unit, = self.experiment_json(directory, "plan.json")["units"]
                event = self.ledger_event(1, "reserved", unit_id=unit["unit_id"], attempt_key=unit["attempt_key"],
                                          details={"source": "live"})
                ledger = directory / "ledger.jsonl"
                ledger.write_bytes(self.ledger_lines(event))
                self.set_live_script(directory, script={"exit_code": 1})

                self.assert_live_code(self.run_live("--resume", str(directory)), 8)
                self.assert_live_code(self.run_live("--resume", str(directory), "--retry-incomplete"), 6)
                self.assert_live_code(self.run_live("--resume", str(directory), "--retry-incomplete"), 0)

                self.assertEqual(self.live_calls(), [])
                self.assert_launch_refusals(directory, [(unit["unit_id"], reason)])
                self.assertEqual([row["event"] for row in self.live_lines(ledger)],
                                 ["reserved", "resumed", "finished", "resumed", "refused", "resumed"])

    @requires_pytest
    def test_resume_leaves_a_cancelled_unit_finished_and_runs_a_pending_unit(self) -> None:
        directory, cancelled, stopped = self.run_waiting_adapter(incoming=signal.SIGTERM)
        self.assert_live_code(cancelled, 7)
        self.assertTrue(stopped)
        _, original = self.live_attempt(directory)
        self.assertEqual(original["outcome"], "cancelled")
        ledger = directory / "ledger.jsonl"
        before = self.live_lines(ledger)

        resumed = self.run_live("--resume", str(directory), "--retry-incomplete")

        self.assert_live_code(resumed, 8)
        after = self.live_lines(ledger)
        self.assertEqual(after[:len(before)], before)
        self.assertEqual([(row["event"], row["unit_id"]) for row in after[len(before):]], [
            ("resumed", None), ("reserved", "sample-flat.A1.r2"), ("launched", "sample-flat.A1.r2"),
            ("finished", "sample-flat.A1.r2"),
        ])
        _, actual = self.live_attempt(directory)
        self.assertEqual(actual, original)
        _, pending = self.live_attempt(directory, "sample-flat.A1.r2")
        self.assertEqual(pending["attempt_no"], 1)
        self.assertEqual(len(self.live_calls()), 1)

    @requires_pytest
    def test_resume_does_not_relaunch_model_halted_or_previously_refused_units(self) -> None:
        self.live_checkout(with_reference=True)
        directory = self.authorize_live(self.launch_limits_manifest(repetitions=2, max_attempts_per_unit=2))
        reference = self.live_reference()
        self.set_live_script(directory, script={"reference": str(reference), "result": {"model_report": "other-model"}})
        self.assert_live_code(self.run_live(), 6)
        _, halted = self.live_attempt(directory)
        self.assertEqual((halted["outcome"], halted["outcome_reason"]), ("stopped-by-policy", "model-mismatch"))
        refusal = [("sample-flat.A1.r2", "model-mismatch")]
        self.assert_launch_refusals(directory, refusal)
        ledger = directory / "ledger.jsonl"
        before = self.live_lines(ledger)
        self.set_live_script(directory, script={"reference": str(reference), "result": {}})

        result = self.run_live("--resume", str(directory), "--retry-incomplete")

        self.assert_live_code(result, 0)
        self.assertEqual(len(self.live_calls()), 1)
        self.assert_launch_refusals(directory, refusal)
        after = self.live_lines(ledger)
        self.assertEqual(after[:-1], before)
        self.assertEqual(after[-1]["event"], "resumed")


    @requires_pytest
    def test_resume_preserves_a_critical_halt_from_an_orphans_published_evidence(self) -> None:
        self.live_checkout(with_reference=True)
        document = self.launch_limits_manifest(repetitions=2, max_attempts_per_unit=2)
        document["tasks"] = [self.task("composite", "spec-run")]
        directory = self.authorize_live(document)
        reference = self.scratch / "critical-reference"
        self.recorded_result(self.recorded_command(
            "build-reference", "--case", "composite", "--workflow", "spec-run", "--out", str(reference),
        ), 0)
        parser = reference / "workspace" / "src" / "money" / "parse.py"
        source = parser.read_text(encoding="utf-8")
        return_line = "    return -cents if sign else cents"
        self.assertIn(return_line, source)
        parser.write_text(source.replace(return_line, '    if text == "904.27":\n        return float(cents)\n'
                                         + return_line, 1), encoding="utf-8")
        self.set_live_script(directory, script={"reference": str(reference), "result": {"cost_report": "0.2"}})
        argv = self.hooked_live_argv("""\
            import os

            append = golden_runner.append_ledger

            def interrupt_before_finished(*args, **kwargs):
                if kwargs["event"] == "finished":
                    os._exit(71)
                append(*args, **kwargs)

            golden_runner.append_ledger = interrupt_before_finished
        """)
        interrupted = subprocess.run(argv, cwd=self.scratch, env=self.environment,
                                     capture_output=True, text=True, timeout=60, check=False)
        self.assertEqual(interrupted.returncode, 71, interrupted.stdout + interrupted.stderr)
        output, original = self.live_attempt(directory, "sample-composite.A1.r1")
        critical = {"defect_id": "D-1", "severity": "critical", "source": "hidden"}
        self.assertIn(critical, original["missed_defects"])
        evidence = output / "capture" / "workspace" / "src" / "money" / "parse.py"
        saved = evidence.read_bytes()

        result = self.run_live("--resume", str(directory))

        self.assert_live_code(result, 8)
        self.assertEqual(len(self.live_calls()), 1)
        _, recovered = self.live_attempt(directory, "sample-composite.A1.r1")
        self.assertEqual((recovered["outcome"], recovered["outcome_reason"]), ("technically-incomplete", "orphaned"))
        self.assertIn(critical, recovered["missed_defects"])
        self.assertEqual(evidence.read_bytes(), saved)
        self.assert_launch_refusals(directory, [("sample-composite.A1.r2", "critical-missed-defect")])


    def interrupt_running_adapter_for_resume(self) -> tuple[Path, Path]:
        self.live_checkout()
        directory = self.authorize_live(self.launch_limits_manifest())
        self.set_live_script(directory, script={"exit_code": 1})
        ready, release = self.waiting_adapter(child=False, leader_exits=False)
        ready_fd = os.open(ready, os.O_RDONLY | os.O_NONBLOCK)
        self.addCleanup(os.close, ready_fd)
        release_fd = os.open(release, os.O_RDWR | os.O_NONBLOCK)
        with os.fdopen(release_fd, "wb") as control, subprocess.Popen(
            self.live_argv(), cwd=self.scratch, env=self.environment,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        ) as runner:
            try:
                self.assertTrue(select.select([ready_fd], [], [], 15)[0], "The synthetic adapter never entered")
                self.assertEqual(os.read(ready_fd, 1), b"L")
                ledger = directory / "ledger.jsonl"
                deadline = time.monotonic() + 2
                while len(self.live_lines(ledger)) < 2 and time.monotonic() < deadline:
                    select.select([], [], [], 0.01)
                self.assertEqual([event["event"] for event in self.live_lines(ledger)], ["reserved", "launched"])
            finally:
                try:
                    if runner.poll() is None:
                        runner.kill()
                    runner.communicate(timeout=10)
                finally:
                    control.close()
            self.assertEqual(runner.returncode, -signal.SIGKILL)
            self.assertTrue(select.select([ready_fd], [], [], 5)[0], "The synthetic adapter failed to exit")
            self.assertEqual(os.read(ready_fd, 1), b"")
        workspace, = [path for path in self.temporary.glob("orchestrail-golden-*") if (path / ".git").is_dir()]
        return directory, workspace

    @requires_pytest
    def test_resume_captures_the_workspace_left_by_an_interrupted_runner(self) -> None:
        directory, workspace = self.interrupt_running_adapter_for_resume()
        evidence = workspace / "recovered-evidence.txt"
        evidence.write_text("Evidence from the interrupted attempt.\n", encoding="utf-8")

        result = self.run_live("--resume", str(directory))

        self.assert_live_code(result, 8)
        output, record = self.live_attempt(directory)
        self.assertEqual((record["outcome"], record["outcome_reason"], record["steps"]["capture"]["status"]),
                         ("technically-incomplete", "orphaned", "passed"))
        self.assertEqual((output / "capture" / "workspace" / evidence.name).read_text(encoding="utf-8"),
                         "Evidence from the interrupted attempt.\n")
        self.assertEqual(self.live_calls(), [])
        events = self.live_lines(directory / "ledger.jsonl")
        self.assertEqual([row["event"] for row in events], ["reserved", "launched", "resumed", "finished"])
        self.assertEqual(events[-1]["attempt_key"], events[0]["attempt_key"])

    @requires_pytest
    def test_resume_does_not_capture_or_remove_a_replacement_workspace(self) -> None:
        directory, workspace = self.interrupt_running_adapter_for_resume()
        unrelated = self.scratch / "replacement-workspace"
        workspace.rename(unrelated)
        workspace.symlink_to(unrelated, target_is_directory=True)
        evidence = unrelated / "unrelated-evidence.txt"
        evidence.write_text("Evidence outside the orphan workspace.\n", encoding="utf-8")
        before = self.experiment_snapshot(unrelated)

        result = self.run_live("--resume", str(directory))

        self.assert_live_code(result, 8)
        output, record = self.live_attempt(directory)
        self.assertEqual((record["outcome"], record["outcome_reason"]), ("technically-incomplete", "orphaned"))
        self.assertFalse((output / "capture" / "workspace" / evidence.name).exists())
        self.assertEqual(self.experiment_snapshot(unrelated), before)
        self.assertEqual(self.live_calls(), [])


    @requires_pytest
    def test_resume_rejects_a_temporary_parent_inside_the_artifact_root(self) -> None:
        self.live_checkout()
        for root_from_manifest in (False, True):
            with self.subTest(root_from_manifest=root_from_manifest):
                self.environment["TMPDIR"] = str(self.temporary)
                (self.bin / "calls.jsonl").unlink(missing_ok=True)
                document = self.launch_limits_manifest()
                document["experiment_id"] = "manifest-artifacts" if root_from_manifest else "explicit-artifacts"
                if root_from_manifest:
                    document["data"]["artifact_root"] = str(self.artifacts)
                directory = self.authorize_live(document)
                arguments = ["run", "--manifest", str(self.manifest_path)]
                if not root_from_manifest:
                    arguments += ["--artifact-root", str(self.artifacts)]
                self.set_live_script(directory, version="fixture-preflight-mismatch")
                self.assert_preflight_refusal(self.recorded_command(*arguments), 5, "version")
                self.set_live_script(directory, script={"exit_code": 1})
                nested = self.artifacts / "temporary"
                nested.mkdir(exist_ok=True)
                self.environment["TMPDIR"] = str(nested)
                ledger = directory / "ledger.jsonl"
                before = self.live_lines(ledger)
                self.recorded_result(self.recorded_command(*arguments), 5, "workspace-location")

                result = self.recorded_command(*arguments, "--resume", str(directory))

                self.recorded_result(result, 5, "workspace-location")
                self.assertEqual(self.live_calls(), [])
                after = self.live_lines(ledger)
                self.assertEqual(after[:-1], before)
                self.assertEqual((after[-1]["event"], after[-1]["attempt_key"]), ("resumed", None))

    @requires_pytest
    def test_resume_repairs_an_incomplete_capture_with_an_existing_orphan_record(self) -> None:
        self.live_checkout(with_reference=True)
        document = self.launch_limits_manifest(repetitions=2, max_attempts_per_unit=2)
        document["tasks"] = [self.task("composite", "spec-run")]
        directory = self.authorize_live(document)
        reference = self.scratch / "interrupted-reference"
        self.recorded_result(self.recorded_command(
            "build-reference", "--case", "composite", "--workflow", "spec-run", "--out", str(reference),
        ), 0)
        (reference / "workspace").chmod(0o700)
        (reference / "run-log").chmod(0o700)
        parser = reference / "workspace" / "src" / "money" / "parse.py"
        source = parser.read_text(encoding="utf-8")
        correct = "    return -cents if sign else cents"
        self.assertIn(correct, source)
        defect = '    if text == "904.27":\n        return float(cents)\n' + correct
        parser.write_text(source.replace(correct, defect, 1), encoding="utf-8")
        self.set_live_script(directory, script={
            "reference": str(reference), "result": {"model_report": "test-model-1", "cost_report": "0.2"},
        })
        argv = self.hooked_live_argv("""\
            import os

            capture = golden_runner._capture_attempt
            append = golden_runner.append_ledger

            def leave_incomplete_capture(run, attempt, output, record, **options):
                capture(run, attempt, output, record, **options)
                (attempt.workspace / "late-evidence.txt").write_text("Evidence from before interruption.", encoding="utf-8")
                (output / "capture" / "workspace").rename(output / "interrupted-workspace")
                record["steps"]["capture"] = {"status": "error", "source": "workspace", "reason": "fixture capture interrupted"}

            def interrupt_after_publishing_record(*args, **kwargs):
                if kwargs["event"] == "finished":
                    os._exit(73)
                append(*args, **kwargs)

            golden_runner._capture_attempt = leave_incomplete_capture
            golden_runner.append_ledger = interrupt_after_publishing_record
        """)
        interrupted = subprocess.run(argv, cwd=self.scratch, env=self.environment,
                                     capture_output=True, text=True, timeout=60, check=False)
        self.assertEqual(interrupted.returncode, 73, interrupted.stdout + interrupted.stderr)
        unit_id = "sample-composite.A1.r1"
        output, prior = self.live_attempt(directory, unit_id)
        self.assertEqual(prior["steps"]["capture"]["status"], "error")
        self.assertEqual(prior["actual"], {"model": "test-model-1"})
        self.assertEqual(prior["usage"]["cost_usd"], "0.2")
        self.assertIn({"defect_id": "D-1", "severity": "critical", "source": "hidden"}, prior["missed_defects"])
        initial_calls = self.live_calls()
        call, = initial_calls
        evidence = Path(call["cwd"]) / "late-evidence.txt"
        self.assertTrue(evidence.is_file())
        captured = output / "capture" / "workspace" / evidence.name
        self.assertFalse(captured.exists())
        ledger = directory / "ledger.jsonl"
        self.assertEqual([row["event"] for row in self.live_lines(ledger)], ["reserved", "launched"])

        result = self.run_live("--resume", str(directory))

        self.assert_live_code(result, 8)
        _, repaired = self.live_attempt(directory, unit_id)
        self.assertEqual((repaired["outcome"], repaired["outcome_reason"], repaired["steps"]["capture"]["status"]),
                         ("technically-incomplete", "orphaned", "passed"))
        self.assertEqual(captured.read_bytes(), evidence.read_bytes())
        for name in ("actual", "usage", "missed_defects"):
            self.assertEqual(repaired[name], prior[name])
        self.assert_launch_refusals(directory, [("sample-composite.A1.r2", "critical-missed-defect")])
        self.assert_live_code(self.run_live("--resume", str(directory)), 0)
        self.assertEqual(self.live_calls(), initial_calls)
        finishes = [row for row in self.live_lines(ledger) if row["event"] == "finished"]
        self.assertEqual([(row["attempt_key"], row["details"]) for row in finishes], [
            (prior["attempt_key"], {"outcome": "technically-incomplete", "reason": "orphaned"}),
        ])

    def evaluation_experiment(
        self, *, name: str = "evaluation", ended_at: str = "2026-10-01T12:00:00.000Z",
        followup_window_days: int = 2, finished: bool = True, rejected: bool = False,
    ) -> tuple[Path, Path, dict[str, Any]]:
        document = self.manifest(comparison=True)
        document.update(experiment_id=name, approval="evaluation-approval.json")
        document["quality"]["followup_window_days"] = followup_window_days
        document["variants"][0] = self.variant("A", "recorded")
        document["order"]["repetitions"] = 2
        document["limits"]["max_attempts_per_unit"] = 2
        approval = self.scratch / "evaluation-approval.json"
        approval.write_bytes(self.cases.canonical_json(self.approval_record(document)))
        self.manifest_path.write_bytes(self.cases.canonical_json(document))
        self.artifacts = self.scratch / "artifacts"

        config = self.approval_hash(document)
        task = document["tasks"][0]
        units = []
        for variant in document["variants"]:
            for repetition in range(1, 3):
                variant_id = variant["variant_id"]
                unit_id = f"{task['task_id']}.{variant_id}.r{repetition}"
                units.append({
                    "unit_id": unit_id, "attempt_key": self.evaluation_key(config, unit_id, 1), "attempt_no": 1,
                    **{field: task[field] for field in ("task_id", "case", "workflow", "split", "case_digest")},
                    "variant_id": variant_id, "repetition": repetition, "source": "recorded", "argv": None,
                    "source_revision": document["sources"]["source_revision"],
                })
        unit = units[0]
        unit_id, attempt_key = unit["unit_id"], unit["attempt_key"]
        outcome = "rejected-by-criteria" if rejected else "independently-accepted"
        started_at = (datetime.fromisoformat(ended_at) - timedelta(seconds=1)).isoformat(timespec="milliseconds")
        started_at = started_at.replace("+00:00", "Z")
        reserved = self.ledger_event(1, "reserved", unit_id=unit_id, attempt_key=attempt_key,
                                     details={"source": "recorded"})
        reserved["ts"] = started_at
        finish = self.ledger_event(2, "finished", unit_id=unit_id, attempt_key=attempt_key,
                                   details={"outcome": outcome, "reason": None})
        finish["ts"] = ended_at
        events = (reserved, finish) if finished else (reserved,)
        directory = self.seed_experiment(document, approval, events=events)
        (directory / "plan.json").write_bytes(self.cases.canonical_json({"config_sha256": config, "units": units}))
        metadata = self.experiment_json(directory, "experiment.json")
        retain_until = datetime.fromisoformat(started_at).date() + timedelta(days=document["data"]["retention_days"])
        (directory / "experiment.json").write_bytes(self.cases.canonical_json({
            **metadata, "started_at": started_at, "retain_until": retain_until.isoformat(),
        }))
        attempt = directory / "attempts" / attempt_key
        attempt.mkdir(mode=0o700, parents=True)
        record = {
            **{field: unit[field] for field in ("unit_id", "task_id", "case", "workflow", "split", "variant_id",
                                               "repetition", "attempt_key", "attempt_no")},
            "experiment_id": name, "blinded_label": self.experiment_json(directory, "blinding.json")["A1"],
            "execution_source": "recorded", "seed_context": "verified",
            "requested": {"model": "claude-test-model", "effort": "high"}, "actual": {"model": "claude-test-model"},
            "adapter": {"name": "recorded", "cli_version": None, "declaration_sha256": None},
            "isolation": {"hidden_material": "enforced", "network": "enforced", "reason": None},
            "started_at": started_at, "ended_at": ended_at, "elapsed_ms": 1000, "exit_code": 0,
            "steps": {step: {"status": "passed", "reason": None} for step in
                      ("launch", "capture", "extract", "assert", "evaluate", "normalize", "compare")},
            "assertions": {"SA-01": "failed" if rejected else "passed"}, "hidden": {"HC-1": "passed"},
            "workflow_claimed_success": True, "missed_defects": [], "outcome": outcome, "outcome_reason": None,
            "usage": {"cost_usd": None, "cost_source": "absent", "coverage": "unknown", "calls": None,
                      "tokens": dict.fromkeys(("input", "cached_input", "cache_write", "output"))},
            "golden": {"status": "passed", "expected_sha256": "a" * 64, "projection_sha256": "a" * 64},
        }
        (attempt / "attempt.json").write_bytes(self.cases.canonical_json(record))
        return directory, attempt, record

    @staticmethod
    def evaluation_key(config: str, unit: str, number: int) -> str:
        return "a-" + hashlib.sha256(f"{config}:{unit}:{number}".encode()).hexdigest()[:16]

    def evaluate_attempt_command(
        self, directory: Path, key: str, *action: str, evaluator: str = "Example evaluator",
        at: str = "2026-10-02T12:00:00.000Z",
    ) -> subprocess.CompletedProcess[str]:
        fixed_clock = dedent("""\
            import datetime
            import runpy
            import sys

            instant, dispatcher, *arguments = sys.argv[1:]

            class FixedClock(datetime.datetime):
                @classmethod
                def now(cls, tz=None):
                    value = cls.fromisoformat(instant)
                    return value.astimezone(tz) if tz is not None else value.replace(tzinfo=None)

            datetime.datetime = FixedClock
            sys.argv = [dispatcher, *arguments]
            runpy.run_path(dispatcher, run_name="__main__")
        """)
        argv = [
            sys.executable, "-I", "-c", fixed_clock, at, str(self.dispatcher), "evaluate",
            "--experiment", str(directory), "--attempt", key, "--evaluator", evaluator,
            "--reason", "Reviewed the recorded evidence.", *action,
        ]
        return subprocess.run(argv, cwd=self.scratch, env=self.environment, capture_output=True, text=True,
                              timeout=20, check=False)

    def test_evaluation_rejected_review_opens_dispute_until_named_resolver_accepts(self) -> None:
        directory, attempt, before = self.evaluation_experiment()
        key = before["attempt_key"]
        revisions = directory / "evaluations" / key
        ledger = directory / "ledger.jsonl"
        plan = (directory / "plan.json").read_bytes()
        ledger_prefix = ledger.read_bytes()

        self.recorded_result(self.evaluate_attempt_command(directory, key, "--verdict", "rejected"), 0)

        from golden_evaluation import read_unit_outcome

        after = self.experiment_json(attempt, "attempt.json")
        self.assertEqual(after, {**before, "outcome": "rejected-by-criteria", "outcome_reason": "dispute-open"})
        self.assertEqual(read_unit_outcome(directory, before["unit_id"]), ("rejected-by-criteria", "dispute-open"))
        self.assertEqual([row["event"] for row in self.live_lines(ledger)][2:], ["evaluation-recorded", "dispute-opened"])
        expected = {
            "schema_version": 1, "attempt_key": key, "revision": 2, "evaluator": "Example evaluator",
            "kind": "review", "status": "rejected", "defect_id": None, "severity": None, "rule_id": None,
            "reason": "Reviewed the recorded evidence.", "recorded_at": "2026-10-02T12:00:00.000Z",
        }
        self.assertEqual(self.experiment_json(revisions, "2.json"), expected)
        revision_two = (revisions / "2.json").read_bytes()
        disputed = self.experiment_snapshot(directory)

        self.recorded_result(self.evaluate_attempt_command(directory, key, "--resolve-dispute", "accepted"), 2)
        self.assertEqual(self.experiment_snapshot(directory), disputed)
        self.recorded_result(self.evaluate_attempt_command(
            directory, key, "--resolve-dispute", "accepted", evaluator="Example resolver",
            at="2026-10-02T12:01:00.000Z",
        ), 0)
        self.assertEqual(self.experiment_json(attempt, "attempt.json"), before)
        self.assertEqual(read_unit_outcome(directory, before["unit_id"]), ("independently-accepted", None))
        self.assertEqual(self.experiment_json(revisions, "3.json"), {
            **expected, "revision": 3, "kind": "dispute-resolution", "status": "accepted",
            "evaluator": "Example resolver", "recorded_at": "2026-10-02T12:01:00.000Z",
        })
        self.assertEqual((revisions / "2.json").read_bytes(), revision_two)
        self.assertEqual({path.name for path in revisions.iterdir()}, {"2.json", "3.json"})
        self.assertTrue(ledger.read_bytes().startswith(ledger_prefix))
        self.assertEqual([row["event"] for row in self.live_lines(ledger)][2:],
                         ["evaluation-recorded", "dispute-opened", "dispute-resolved"])
        for row in self.live_lines(ledger)[2:]:
            self.assertEqual((row["attempt_key"], row["unit_id"]), (key, before["unit_id"]))
        self.assertEqual((directory / "plan.json").read_bytes(), plan)

    def test_evaluation_existing_resolution_precedes_a_reopened_dispute_until_superseded(self) -> None:
        directory, attempt, record = self.evaluation_experiment()
        key = record["attempt_key"]
        ledger = directory / "ledger.jsonl"
        revisions = directory / "evaluations" / key
        self.recorded_result(self.evaluate_attempt_command(directory, key, "--verdict", "rejected"), 0)
        self.recorded_result(self.evaluate_attempt_command(
            directory, key, "--resolve-dispute", "accepted", evaluator="Example resolver",
        ), 0)
        accepted_resolution = (revisions / "3.json").read_bytes()

        self.recorded_result(self.evaluate_attempt_command(directory, key, "--verdict", "rejected"), 0)

        self.assertEqual([event["event"] for event in self.live_lines(ledger)][-2:],
                         ["evaluation-recorded", "dispute-opened"])
        self.assertEqual(self.experiment_json(revisions, "4.json")["kind"], "review")
        self.assertEqual(self.experiment_json(attempt, "attempt.json")["outcome"], "independently-accepted")

        self.recorded_result(self.evaluate_attempt_command(
            directory, key, "--resolve-dispute", "rejected", evaluator="Example resolver",
        ), 0)

        latest = self.experiment_json(revisions, "5.json")
        self.assertEqual((latest["revision"], latest["kind"], latest["status"]), (5, "dispute-resolution", "rejected"))
        self.assertEqual(self.experiment_json(attempt, "attempt.json")["outcome"], "rejected-by-criteria")
        self.assertEqual(self.live_lines(ledger)[-1]["event"], "dispute-resolved")
        self.assertEqual((revisions / "3.json").read_bytes(), accepted_resolution)


    def test_evaluation_unit_outcome_uses_the_latest_finished_attempt_or_initial_refusal(self) -> None:
        directory, first_attempt, first = self.evaluation_experiment()
        plan = self.experiment_json(directory, "plan.json")
        unit_id = first["unit_id"]
        retry_key = self.evaluation_key(plan["config_sha256"], unit_id, 2)
        retry = directory / "attempts" / retry_key
        retry.mkdir(mode=0o700)
        rejected = {
            **first, "attempt_key": retry_key, "attempt_no": 2, "outcome": "rejected-by-criteria",
            "assertions": {"SA-01": "failed"},
            "started_at": "2026-10-01T12:00:10.000Z", "ended_at": "2026-10-01T12:00:11.000Z",
        }
        (retry / "attempt.json").write_bytes(self.cases.canonical_json(rejected))
        pending_unit = plan["units"][1]["unit_id"]
        refused_unit = plan["units"][2]["unit_id"]
        reserved = self.ledger_event(3, "reserved", unit_id=unit_id, attempt_key=retry_key,
                                     details={"source": "recorded"})
        reserved["ts"] = rejected["started_at"]
        finished = self.ledger_event(4, "finished", unit_id=unit_id, attempt_key=retry_key,
                                     details={"outcome": "rejected-by-criteria", "reason": None})
        finished["ts"] = rejected["ended_at"]
        refused = self.ledger_event(5, "refused", unit_id=refused_unit,
                                    details={"outcome": "stopped-by-policy", "reason": "attempt-limit"})
        refused["ts"] = finished["ts"]
        with (directory / "ledger.jsonl").open("ab") as ledger:
            ledger.write(self.ledger_lines(reserved, finished, refused))

        self.recorded_result(self.evaluate_attempt_command(
            directory, first["attempt_key"], "--exclude", "unusable-seed",
        ), 0)

        from golden_evaluation import read_unit_outcome

        self.assertEqual(self.experiment_json(first_attempt, "attempt.json")["outcome"], "excluded")
        self.assertEqual(self.experiment_json(retry, "attempt.json"), rejected)
        self.assertEqual(read_unit_outcome(directory, unit_id), ("rejected-by-criteria", None))
        self.assertEqual(read_unit_outcome(directory, refused_unit), ("stopped-by-policy", "attempt-limit"))
        self.assertEqual(read_unit_outcome(directory, pending_unit), ("pending", None))

    def test_evaluation_accepted_review_of_automated_rejection_opens_one_dispute(self) -> None:
        directory, attempt, before = self.evaluation_experiment(rejected=True)
        key = before["attempt_key"]
        revisions = directory / "evaluations" / key

        self.recorded_result(self.evaluate_attempt_command(directory, key, "--verdict", "accepted"), 0)
        self.assertEqual(self.experiment_json(attempt, "attempt.json")["outcome_reason"], "dispute-open")
        first = (revisions / "2.json").read_bytes()
        self.recorded_result(self.evaluate_attempt_command(directory, key, "--verdict", "accepted"), 0)

        self.assertEqual((revisions / "2.json").read_bytes(), first)
        self.assertEqual(self.experiment_json(revisions, "3.json")["revision"], 3)
        self.assertEqual(self.experiment_json(attempt, "attempt.json")["outcome"], "rejected-by-criteria")
        events = self.live_lines(directory / "ledger.jsonl")
        self.assertEqual([row["event"] for row in events][2:],
                         ["evaluation-recorded", "dispute-opened", "evaluation-recorded"])

    def test_evaluation_accepts_only_manifest_exclusions_and_keeps_earlier_reviews(self) -> None:
        directory, attempt, before = self.evaluation_experiment()
        key = before["attempt_key"]
        revisions = directory / "evaluations" / key
        self.recorded_result(self.evaluate_attempt_command(directory, key, "--verdict", "accepted"), 0)
        snapshot = self.experiment_snapshot(directory)
        review = (revisions / "2.json").read_bytes()

        self.recorded_result(self.evaluate_attempt_command(directory, key, "--exclude", "not-in-manifest"), 2)
        self.assertEqual(self.experiment_snapshot(directory), snapshot)
        self.recorded_result(self.evaluate_attempt_command(directory, key, "--exclude", "unusable-seed"), 0)

        exclusion = self.experiment_json(revisions, "3.json")
        self.assertEqual((exclusion["revision"], exclusion["kind"], exclusion["status"], exclusion["rule_id"]),
                         (3, "exclusion", None, "unusable-seed"))
        self.assertEqual(self.experiment_json(attempt, "attempt.json")["outcome"], "excluded")
        self.assertEqual((revisions / "2.json").read_bytes(), review)
        self.assertEqual([row["event"] for row in self.live_lines(directory / "ledger.jsonl")][2:],
                         ["evaluation-recorded", "exclusion-recorded"])

    def test_evaluation_defects_change_outcome_only_through_the_inclusive_followup_window(self) -> None:
        scenarios = (
            ("inside-window", 2, "2026-10-02T12:00:00.000Z", True),
            ("window-edge", 2, "2026-10-03T12:00:00.000Z", True),
            ("outside-window", 2, "2026-10-03T12:00:00.001Z", False),
            ("zero-window-edge", 0, "2026-10-01T12:00:00.000Z", True),
            ("zero-window-outside", 0, "2026-10-01T12:00:00.001Z", False),
        )
        for name, days, instant, in_window in scenarios:
            with self.subTest(window=name):
                directory, attempt, before = self.evaluation_experiment(name=name, followup_window_days=days)
                key = before["attempt_key"]

                self.recorded_result(self.evaluate_attempt_command(
                    directory, key, "--late-defect", "later-defect", "--severity", "critical", at=instant,
                ), 0)

                revision = self.experiment_json(directory / "evaluations" / key, "2.json")
                self.assertEqual((revision["kind"], revision["status"], revision["defect_id"], revision["severity"],
                                  revision["recorded_at"]), ("late-defect", "defect", "later-defect", "critical", instant))
                after = self.experiment_json(attempt, "attempt.json")
                event = self.live_lines(directory / "ledger.jsonl")[-1]
                self.assertEqual(event["event"], "evaluation-recorded")
                self.assertEqual(event["details"]["source"], "late")
                if in_window:
                    self.assertEqual((after["outcome"], after["outcome_reason"]), ("rejected-by-criteria", "late-defect"))
                    self.assertEqual(after["missed_defects"], [
                        {"defect_id": "later-defect", "severity": "critical", "source": "late"},
                    ])
                else:
                    self.assertEqual(event["details"]["reason"], "outside-window")
                    self.assertEqual(after, before)

    def test_evaluation_refuses_invalid_or_unfinished_attempts_and_shares_the_experiment_lock(self) -> None:
        directory, _, before = self.evaluation_experiment(finished=False)
        key = before["attempt_key"]
        snapshot = self.experiment_snapshot(directory)

        with (directory / ".lock").open("r+b") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.recorded_result(self.evaluate_attempt_command(directory, key, "--verdict", "accepted"), 9, "busy")

        invalid = (
            (key, ("--verdict", "accepted")),
            ("a-0000000000000000", ("--verdict", "accepted")),
            ("../attempt", ("--verdict", "accepted")),
            (key, ("--late-defect", "later-defect")),
            (key, ("--late-defect", "later-defect", "--severity", "unknown")),
            (key, ("--verdict", "accepted", "--exclude", "unusable-seed")),
            (key, ("--verdict", "accepted", "--severity", "critical")),
        )
        for attempt_key, action in invalid:
            with self.subTest(key=attempt_key, action=action):
                self.recorded_result(self.evaluate_attempt_command(directory, attempt_key, *action), 2)
                self.assertEqual(self.experiment_snapshot(directory), snapshot)

        finished, _, evidence = self.evaluation_experiment(name="no-dispute")
        snapshot = self.experiment_snapshot(finished)
        self.recorded_result(self.evaluate_attempt_command(
            finished, evidence["attempt_key"], "--resolve-dispute", "accepted", evaluator="Example resolver",
        ), 2)
        self.assertEqual(self.experiment_snapshot(finished), snapshot)
        absent = self.scratch / "absent" / "experiment"
        self.recorded_result(self.evaluate_attempt_command(absent, key, "--verdict", "accepted"), 2)
        self.assertFalse(absent.parent.exists())

    def test_evaluation_rejects_malformed_attempt_evidence_before_writes(self) -> None:
        malformed = (
            ("boolean-assertion", "assertions", "SA-01", True),
            ("unsupported-hidden-status", "hidden", "HC-1", "unknown"),
            ("unsupported-capture-status", "steps", "capture", {"status": "not-applicable", "reason": None}),
            ("unsupported-compare-status", "steps", "compare", {"status": "unknown", "reason": None}),
            ("non-null-absent-cost", "usage", "cost_usd", "0"),
        )
        for name, field, member, value in malformed:
            with self.subTest(evidence=name):
                directory, attempt, record = self.evaluation_experiment(name=name)
                record[field][member] = value
                (attempt / "attempt.json").write_bytes(self.cases.canonical_json(record))
                snapshot = self.experiment_snapshot(directory)

                result = self.evaluate_attempt_command(directory, record["attempt_key"], "--verdict", "accepted")

                self.recorded_result(result, 2, "invalid-attempt")
                self.assertEqual(self.experiment_snapshot(directory), snapshot)
                self.assertFalse((directory / "evaluations").exists())

        directory, attempt, record = self.evaluation_experiment(name="valid-quality-evidence")
        record["assertions"] = {
            "SA-01": "passed", "SA-02": "failed", "SA-03": "not-applicable", "SA-04": "error", "SA-05": "skipped",
        }
        record["hidden"] = {"HC-1": "failed", "HC-2": "not-run", "HC-3": "skipped"}
        record["steps"]["assert"] = {"status": "error", "reason": "invalid-evidence", "source": "assertions.json"}
        record["steps"]["compare"] = {"status": "not-run", "reason": None}
        (attempt / "attempt.json").write_bytes(self.cases.canonical_json(record))

        result = self.evaluate_attempt_command(directory, record["attempt_key"], "--verdict", "rejected")

        self.recorded_result(result, 0)
        current = self.experiment_json(attempt, "attempt.json")
        for field in ("assertions", "hidden", "steps", "usage"):
            self.assertEqual(current[field], record[field])


    def test_evaluation_rejects_invalid_policy_evidence_and_unit_binding(self) -> None:
        hidden_defect = {"defect_id": "recorded-defect", "severity": "critical", "source": "hidden"}
        malformed = (
            ("missing-defect-id", {"missed_defects": [{"severity": "critical", "source": "hidden"}]}),
            ("boolean-defect-severity", {"missed_defects": [{**hidden_defect, "severity": True}]}),
            ("unknown-defect-severity", {"missed_defects": [{**hidden_defect, "severity": "urgent"}]}),
            ("extra-defect-field", {"missed_defects": [{**hidden_defect, "outside-window": True}]}),
            ("non-boolean-claim", {"workflow_claimed_success": "true"}),
            ("failed-workflow-claim", {"workflow_claimed_success": False, "missed_defects": [hidden_defect]}),
            ("wrong-variant", {"variant_id": "B1"}),
            ("unknown-assertion", {"assertions": {"SA-16": "passed"}}),
            ("unknown-hidden-check", {"hidden": {"HC-4": "passed"}}),
        )
        for name, changes in malformed:
            with self.subTest(evidence=name):
                directory, attempt, record = self.evaluation_experiment(name=name, rejected=True)
                if "missed_defects" in changes:
                    record["hidden"] = {"HC-1": "failed", "HC-3": "failed"}
                record.update(changes)
                (attempt / "attempt.json").write_bytes(self.cases.canonical_json(record))
                snapshot = self.experiment_snapshot(directory)

                result = self.evaluate_attempt_command(directory, record["attempt_key"], "--verdict", "rejected")

                self.recorded_result(result, 2, "invalid-attempt")
                self.assertEqual(self.experiment_snapshot(directory), snapshot)
                self.assertFalse((directory / "evaluations").exists())

    @requires_pytest
    def test_evaluation_resume_refuses_tampered_critical_defects_without_launch_or_policy_refusal(self) -> None:
        self.live_checkout(with_reference=True)
        document = self.launch_limits_manifest(repetitions=2)
        directory = self.authorize_live(document)
        settings = {"reference": str(self.live_reference()), "result": {"cost_report": "0.2"}}
        self.set_live_script(directory, script=settings)
        boundary_signal = self.hooked_live_argv("""\
            import signal

            append = golden_runner.append_ledger

            def pause_after_finish(*args, **kwargs):
                append(*args, **kwargs)
                if kwargs["event"] == "finished":
                    signal.raise_signal(signal.SIGTERM)

            golden_runner.append_ledger = pause_after_finish
        """)
        self.recorded_result(subprocess.run(
            boundary_signal, cwd=self.scratch, env=self.environment, capture_output=True, text=True,
            timeout=60, check=False,
        ), 7)
        attempt, before = self.live_attempt(directory)
        self.assertIs(before["workflow_claimed_success"], True)
        self.assertEqual(before["missed_defects"], [])
        self.assertEqual(len(self.live_calls()), 1)
        malformed = (
            ("missing-hidden-defect-id", {"severity": "critical", "source": "hidden"}),
            ("fabricated-hidden-defect", {"defect_id": "fabricated", "severity": "critical", "source": "hidden"}),
            ("fabricated-late-defect", {"defect_id": "fabricated", "severity": "critical", "source": "late"}),
        )
        for name, defect in malformed:
            with self.subTest(evidence=name):
                resumed = self.scratch / name
                shutil.copytree(directory, resumed)
                path = resumed / attempt.relative_to(directory) / "attempt.json"
                tampered = self.cases.canonical_json({**before, "missed_defects": [defect]})
                path.write_bytes(tampered)
                self.set_live_script(resumed, script=settings)
                ledger = resumed / "ledger.jsonl"
                prefix = self.live_lines(ledger)
                calls = self.live_calls()

                result = self.run_live("--resume", str(resumed))

                self.recorded_result(result, 2, "invalid-attempt")
                events = self.live_lines(ledger)
                self.assertEqual(events[:len(prefix)], prefix)
                self.assertTrue(all(event["event"] == "resumed" for event in events[len(prefix):]))
                self.assertEqual(self.live_calls(), calls)
                self.assertFalse((resumed / "evaluations").exists())
                self.assertEqual(path.read_bytes(), tampered)


    @requires_pytest
    def test_evaluation_outside_window_critical_defect_does_not_halt_variant_on_resume(self) -> None:
        self.live_checkout(with_reference=True)
        reference = self.live_reference()
        document = self.launch_limits_manifest(repetitions=2, comparison=True)
        document["variants"].append(self.variant("B", "recorded"))
        directory = self.authorize_live(document)
        self.set_live_script(directory, script={"reference": str(reference), "result": {"cost_report": "0.2"}})
        boundary_signal = self.hooked_live_argv("""\
            import signal

            append = golden_runner.append_ledger

            def append_then_signal(*args, **kwargs):
                append(*args, **kwargs)
                if kwargs["event"] == "finished":
                    signal.raise_signal(signal.SIGTERM)

            golden_runner.append_ledger = append_then_signal
        """)
        self.recorded_result(subprocess.run(
            boundary_signal, cwd=self.scratch, env=self.environment, capture_output=True, text=True,
            timeout=60, check=False,
        ), 7)
        attempt, before = self.live_attempt(directory)
        instant = datetime.fromisoformat(before["ended_at"]) + timedelta(milliseconds=1)
        instant = instant.isoformat(timespec="milliseconds").replace("+00:00", "Z")

        self.recorded_result(self.evaluate_attempt_command(
            directory, before["attempt_key"], "--late-defect", "late-critical",
            "--severity", "critical", at=instant,
        ), 0)
        self.assertEqual(self.experiment_json(attempt, "attempt.json"), before)
        result = self.run_live("--resume", str(directory))

        self.assert_live_code(result, 0)
        self.assert_launch_refusals(directory, [])
        _, resumed = self.live_attempt(directory, "sample-flat.A1.r2")
        self.assertEqual(resumed["outcome"], "independently-accepted")
        self.assertEqual(len(self.live_calls()), 2)


    def make_report_fixture(
        self, document: dict[str, Any], attempts: list[tuple[str, int, dict[str, Any]]], *,
        refused: str | None = None,
    ) -> Path:
        document.update(approval="report-approval.json")
        self.write_preflight_approval(document)
        self.artifacts = self.scratch / "artifacts"
        approval = self.scratch / document["approval"]
        directory = self.seed_experiment(document, approval)
        config = self.approval_hash(document)
        units = {}
        for task in document["tasks"]:
            for variant in document["variants"]:
                self.assertEqual(variant["availability"], "recorded")
                variant_id = variant["variant_id"]
                for repetition in range(1, document["order"]["repetitions"] + 1):
                    unit_id = f"{task['task_id']}.{variant_id}.r{repetition}"
                    units[unit_id] = {
                        **{field: task[field] for field in ("task_id", "case", "workflow", "split", "case_digest")},
                        "unit_id": unit_id, "variant_id": variant_id, "repetition": repetition,
                        "attempt_key": self.evaluation_key(config, unit_id, 1), "attempt_no": 1,
                        "source": "recorded", "argv": None, "source_revision": document["sources"]["source_revision"],
                    }
        plan = {"config_sha256": config, "units": list(units.values())}
        (directory / "plan.json").write_bytes(self.cases.canonical_json(plan))
        metadata = self.experiment_json(directory, "experiment.json")
        start = datetime(2026, 10, 1, 12, tzinfo=timezone.utc)
        retain = start.date() + timedelta(days=document["data"]["retention_days"])
        isolation = {"hidden_material": "enforced", "network": "enforced", "reason": None}
        (directory / "experiment.json").write_bytes(self.cases.canonical_json({
            **metadata, "started_at": "2026-10-01T12:00:00.000Z", "retain_until": retain.isoformat(),
            "isolation": isolation,
        }))
        labels = self.experiment_json(directory, "blinding.json")
        events = []
        for position, (unit_id, number, changes) in enumerate(attempts, start=1):
            unit = units[unit_id]
            key = self.evaluation_key(config, unit_id, number)
            ended = start + timedelta(seconds=position * 10)
            elapsed = changes.get("elapsed_ms", 1000)
            started = ended - timedelta(milliseconds=elapsed)
            facts = changes.get("facts")
            record = {
                **{field: unit[field] for field in ("unit_id", "task_id", "case", "workflow", "split", "variant_id",
                                                   "repetition")},
                "attempt_key": key, "attempt_no": number, "experiment_id": document["experiment_id"],
                "blinded_label": labels[unit["variant_id"]], "execution_source": "recorded", "seed_context": "verified",
                "requested": {"model": "claude-test-model", "effort": "high"},
                "actual": {"model": "claude-test-model"},
                "adapter": {"name": "recorded", "cli_version": None, "declaration_sha256": None},
                "isolation": isolation,
                "started_at": started.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
                "ended_at": ended.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
                "elapsed_ms": elapsed, "exit_code": 0,
                "steps": {step: {"status": "passed", "reason": None} for step in
                          ("launch", "capture", "extract", "assert", "evaluate", "normalize", "compare")},
                "assertions": {"SA-01": "passed"}, "hidden": {"HC-3": "passed"},
                "workflow_claimed_success": True, "missed_defects": [], "outcome": "independently-accepted",
                "outcome_reason": None, "usage": self.report_usage(),
                "golden": {"status": "passed", "expected_sha256": "a" * 64, "projection_sha256": "a" * 64},
                **{field: value for field, value in changes.items() if field != "facts"},
            }
            attempt = directory / "attempts" / key
            attempt.mkdir(mode=0o700, parents=True)
            (attempt / "attempt.json").write_bytes(self.cases.canonical_json(record))
            if facts is not None:
                (attempt / "facts.json").write_bytes(self.cases.canonical_json(facts))
            reserve = self.ledger_event(len(events) + 1, "reserved", unit_id=unit_id, attempt_key=key,
                                        details={"source": "recorded"})
            finish = self.ledger_event(len(events) + 2, "finished", unit_id=unit_id, attempt_key=key,
                                       details={"outcome": record["outcome"], "reason": record["outcome_reason"]})
            events.extend(({**reserve, "ts": record["started_at"]}, {**finish, "ts": record["ended_at"]}))
        if refused is not None:
            events.append(self.ledger_event(len(events) + 1, "refused", unit_id=refused,
                                            details={"outcome": "stopped-by-policy", "reason": "attempt-limit"}))
        (directory / "ledger.jsonl").write_bytes(self.ledger_lines(*events))
        return directory

    @staticmethod
    def report_usage(cost: str | None = None, calls: int | None = None, **tokens: int) -> dict[str, Any]:
        counts = dict.fromkeys(("input", "cached_input", "cache_write", "output"))
        return {
            "cost_usd": cost, "cost_source": "adapter-reported" if cost is not None else "absent",
            "coverage": "complete" if cost is not None else "unknown", "calls": calls,
            "tokens": {**counts, **tokens},
        }

    def report_artifacts(self, directory: Path) -> tuple[bytes, dict[str, Any], str]:
        root = directory / "reports"
        before = set(root.glob("*/report.json"))
        # The report reads the persisted experiment even when its original source checkout is elsewhere.
        with patch.object(self, "dispatcher", ROOT / "scripts" / "golden-eval.py"):
            self.recorded_result(self.recorded_command("report", "--experiment", str(directory)), 0)
        created = set(root.glob("*/report.json")) - before
        self.assertEqual(len(created), 1, created)
        path, = created
        self.assertRegex(path.parent.name, r"^[0-9]{8}T[0-9]{6}Z$")
        report = self.experiment_json(path.parent, "report.json")
        markdown = path.with_name("report.md").read_text(encoding="utf-8")
        self.assertTrue(markdown.strip())
        return path.read_bytes(), report, markdown

    @staticmethod
    def report_variants(report: dict[str, Any]) -> dict[str, dict[str, Any]]:
        return {variant["variant_id"]: variant for variant in report["variants"]}

    @requires_pytest
    def test_report_measures_recorded_variant_after_approved_mixed_plan(self) -> None:
        self.live_checkout(with_reference=True)
        document = self.accept_weaker_fixture_isolation(self.preflight_comparison())
        external = self.scratch / "external-cases"
        task = document["tasks"][-1]
        task.update(workflow="spec-run", cases_root=external.name, provenance="owner-selected",
                    anonymization_record="Reviewed the synthetic case for disclosure.")
        case = external / task["case"]
        shutil.copytree(CASES / task["case"], case, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        hidden_test, = (case / "hidden" / "tests").glob("test_*.py")
        hidden_test.write_bytes(hidden_test.read_bytes() + b"\n# External case fixture.\n")
        contract = self.cases.tree_digest(case / "hidden")
        self.assertNotEqual(contract, self.cases.tree_digest(CASES / task["case"] / "hidden"))
        directory = self.authorize_live(document)
        reference = self.live_reference()
        self.set_live_script(directory, script={"reference": str(reference), "result": {"model_report": "test-model-1"}})
        recorded = next(variant for variant in document["variants"] if variant["variant_id"] == "C1")
        unit_id = "sample-flat.C1.r1"
        plan = self.preflight_dry_plan()
        pins = [(task["task_id"], task["case_digest"], document["sources"]["source_revision"])
                for task in document["tasks"]]
        for variant in ("A1", "B1", "C1", "F1"):
            self.assertEqual([(unit["task_id"], unit["case_digest"], unit["source_revision"])
                              for unit in plan["units"] if unit["variant_id"] == variant], pins)
        self.assertTrue(all(unit["source"] == "recorded" for unit in plan["units"] if unit["variant_id"] == "C1"))
        self.assertNotIn("D1", {unit["variant_id"] for unit in plan["units"]})

        wrong_model = self.recorded_metadata(recorded, models_by_role=dict.fromkeys(self.ROLES, "fixture-other-model"))
        self.recorded_result(self.import_reference(reference, wrong_model, unit_id), 2, "model-mismatch")
        mismatched = self.scratch / "incomparable-reference"
        workspace = mismatched / "workspace"
        shutil.copytree(CASES / "flat" / "project", workspace)
        (mismatched / "run-log").mkdir()
        (workspace / "seed-only.txt").write_text("A different tracked seed file.\n", encoding="utf-8")
        self.queue_workspace_git(workspace, "init", "-b", "main")
        self.queue_workspace_git(workspace, "add", "--all")
        self.queue_workspace_git(workspace, "-c", "user.name=Fixture Author", "-c", "user.email=fixture@example.invalid",
                                 "-c", "core.hooksPath=" + os.devnull, "commit", "-m", "Record a different seed")
        metadata = self.recorded_metadata(recorded)
        self.recorded_result(self.import_reference(mismatched, metadata, unit_id), 2, "incomparable")
        self.assertFalse(directory.exists())
        self.recorded_result(self.import_reference(reference, metadata, unit_id), 0)
        _, attempt = self.live_attempt(directory, unit_id)
        self.assertEqual(attempt["execution_source"], "recorded")
        self.assertEqual([(event["event"], event["unit_id"], event["attempt_key"])
                          for event in self.live_lines(directory / "ledger.jsonl")],
                         [(event, unit_id, attempt["attempt_key"]) for event in ("reserved", "finished")])
        self.assertEqual(self.live_calls(), [])
        external.rename(self.scratch / "moved-external-cases")
        self.assertFalse(external.exists())

        _, report, _ = self.report_artifacts(directory)

        metadata = self.experiment_json(directory, "experiment.json")
        self.assertEqual(metadata["acceptance_contracts"][task["task_id"]], contract)
        variants = self.report_variants(report)
        self.assertEqual({key: (value["availability"], value["measured"]) for key, value in variants.items()}, {
            "A1": ("executable", False), "B1": ("executable", False), "C1": ("recorded", True),
            "D1": ("unavailable", False), "E1": ("manual", False), "F1": ("executable", False),
        })
        self.assertEqual(variants["C1"]["splits"]["tuning"]["accepted"], {"count": 1, "denominator": 2})
        self.assertEqual(variants["D1"]["splits"]["tuning"]["accepted"], {"count": 0, "denominator": 0})

    def test_report_counts_independent_outcomes_with_unknown_workload_usage(self) -> None:
        from golden_evaluation import read_unit_outcome

        document = self.manifest()
        document["variants"][0]["availability"] = "recorded"
        document["order"]["repetitions"] = 4
        prefix = "sample-flat.A1"
        directory = self.make_report_fixture(document, [
            (f"{prefix}.r1", 1, {"outcome": "rejected-by-criteria", "hidden": {"HC-3": "failed"},
                                "missed_defects": [{"defect_id": "failed-behavior", "severity": "critical",
                                                    "source": "hidden"}], "elapsed_ms": 101}),
            (f"{prefix}.r2", 1, {"outcome": "cancelled", "elapsed_ms": 200}),
            (f"{prefix}.r3", 1, {"outcome": "technically-incomplete", "outcome_reason": "orphaned", "elapsed_ms": 303}),
            (f"{prefix}.r4", 1, {"elapsed_ms": 847}),
        ])
        outcomes = ("rejected-by-criteria", "cancelled", "technically-incomplete", "independently-accepted")
        for repetition, outcome in enumerate(outcomes, start=1):
            self.assertEqual(read_unit_outcome(directory, f"{prefix}.r{repetition}")[0], outcome)
        _, attempt = self.live_attempt(directory, f"{prefix}.r1")
        self.assertTrue(attempt["workflow_claimed_success"])
        self.assertEqual(attempt["hidden"]["HC-3"], "failed")
        _, attempt = self.live_attempt(directory, f"{prefix}.r4")
        self.assertIsNone(attempt["usage"]["cost_usd"])
        self.assertEqual(attempt["usage"]["cost_source"], "absent")

        _, report, markdown = self.report_artifacts(directory)

        self.assertEqual(report["schema_version"], 1)
        self.assertEqual(report["kind"], "observed")
        self.assertEqual(report["experiment_id"], document["experiment_id"])
        self.assertEqual(report["config_sha256"], self.approval_hash(document))
        self.assertEqual(report["cost_basis"], "api-equivalent-usd")
        for field in ("retain_until", "holdout_revealed", "blinding", "isolation", "weaker_designs",
                      "comparisons", "contamination", "disputes_open", "exclusions", "diagnostics"):
            self.assertIn(field, report)
        variant = self.report_variants(report)["A1"]
        self.assertEqual((variant["strategy"], variant["availability"], variant["measured"]), ("A", "recorded", True))
        self.assertEqual(set(variant["splits"]), {"tuning", "holdout"})
        metrics = variant["splits"]["tuning"]
        self.assertEqual(set(metrics), {"planned", "started", "completed", "pending", "unit_outcomes", "accepted",
                                        "censored", "first_attempt_success", "missed_defects", "calls", "tokens",
                                        "attempts_per_unit", "fix_tasks", "elapsed_ms", "worker_time_ms", "cost",
                                        "acceptance_interval"})
        self.assertEqual([metrics[field] for field in ("planned", "started", "completed", "pending")], [4, 4, 4, 0])
        self.assertEqual({key: value for key, value in metrics["unit_outcomes"].items() if value},
                         dict.fromkeys(outcomes, 1))
        self.assertEqual(metrics["accepted"], {"count": 1, "denominator": 4})
        self.assertEqual(metrics["first_attempt_success"], {"count": 1, "denominator": 4})
        self.assertEqual(metrics["missed_defects"], {"critical": 1, "important": 0, "optional": 0})
        self.assertEqual(metrics["calls"], {"sum": None, "known_attempts": 0})
        self.assertEqual(metrics["tokens"], {"input": None, "cached_input": None, "cache_write": None, "output": None,
                                            "known_attempts": 0})
        self.assertEqual(metrics["attempts_per_unit"], {"max": 1, "mean": "1"})
        self.assertEqual(metrics["fix_tasks"], {"sum": None})
        self.assertEqual(metrics["elapsed_ms"], {"sum": 1451, "median": "251.5", "p90": "847", "n": 4,
                                               "small_sample": True})
        self.assertIsNone(metrics["worker_time_ms"])
        self.assertIn("not-observed", str(report["diagnostics"]))
        self.assertIsNone(metrics["acceptance_interval"])
        self.assertIn("no-analysis", str(report["diagnostics"]))
        cost = metrics["cost"]
        self.assertEqual((cost["opportunity_count"], cost["accepted_count"], cost["coverage"]), (4, 1, "incomplete"))
        for field in ("observed_workload_cost", "combined_cost", "cost_per_accepted"):
            self.assertIsNone(cost[field])
        for value in ("observed", "251.5", "1451", "rejected-by-criteria", "incomplete"):
            self.assertIn(value, markdown.casefold())

    @requires_pytest
    def test_report_maps_labels_kept_private_from_blinded_reviewers(self) -> None:
        self.live_checkout(with_reference=True)
        document = self.switch_comparison(self.live_manifest())
        identifiers = ("Aprivate-base", "Aprivate-alt")
        models = ("fixture-private-control-2026", "fixture-private-candidate-2026")
        for variant, identifier, model in zip(document["variants"], identifiers, models, strict=True):
            variant["variant_id"] = identifier
            variant["roles"] = {role: {**value, "model": model} for role, value in variant["roles"].items()}
        document["baseline_variant"] = identifiers[0]
        directory = self.authorize_live(document)
        baseline = self.live_reference()
        candidate = self.scratch / "candidate-reference"
        shutil.copytree(baseline, candidate)
        references = (baseline, candidate)
        units = tuple(f"sample-flat.{identifier}.r1" for identifier in identifiers)
        evidence = [self.add_blinding_fixture(reference, model, variant, unit)
                    for reference, model, variant, unit in zip(references, models, identifiers, units, strict=True)]
        self.set_live_script(directory, by_model={
            model: {"reference": str(reference), "result": {"model_report": model}}
            for model, reference in zip(models, references, strict=True)
        })
        self.assert_live_code(self.run_live(), 1)
        labels = {}
        for unit, model, (plan, state) in zip(units, models, evidence, strict=True):
            attempt, record = self.live_attempt(directory, unit)
            entry = self.assert_blinded_queue(directory, record, secrets=(*identifiers, *models, *units),
                                              contents={"workspace", "facts.json", "assertions.json", "hidden"})
            self.assert_blinded_review_evidence(entry, attempt, plan, state, model)
            labels[record["blinded_label"]] = record["variant_id"]
        self.assertEqual(set(labels.values()), set(identifiers))

        _, report, markdown = self.report_artifacts(directory)

        self.assertEqual(report["blinding"], labels)
        for label, identifier in labels.items():
            self.assertIn(label, markdown)
            self.assertIn(identifier, markdown)

    def test_report_counts_all_retry_costs_for_one_reviewed_acceptance(self) -> None:
        from golden_evaluation import read_unit_outcome

        document = self.manifest(comparison=True)
        document["variants"][0]["availability"] = "recorded"
        document["limits"]["max_attempts_per_unit"] = 2
        unit = "sample-flat.A1.r1"
        directory = self.make_report_fixture(document, [
            (unit, 1, {"outcome": "technically-incomplete", "outcome_reason": "orphaned",
                       "usage": self.report_usage("0.4", 2, input=5, cached_input=1, cache_write=0, output=3)}),
            (unit, 2, {"outcome": "rejected-by-criteria", "assertions": {"SA-01": "failed"},
                       "usage": self.report_usage("0.6", 4, input=11, cached_input=0, cache_write=2, output=7)}),
        ])
        key = self.evaluation_key(self.approval_hash(document), unit, 2)
        evaluated = self.evaluate_attempt_command(directory, key, "--verdict", "accepted")
        self.recorded_result(evaluated, 0)
        resolved = self.evaluate_attempt_command(directory, key, "--resolve-dispute", "accepted",
                                                 evaluator=document["evaluation"]["dispute_resolver"])
        self.recorded_result(resolved, 0)
        self.assertEqual(read_unit_outcome(directory, unit), ("independently-accepted", None))

        _, report, _ = self.report_artifacts(directory)

        metrics = self.report_variants(report)["A1"]["splits"]["tuning"]
        self.assertEqual(metrics["accepted"], {"count": 1, "denominator": 1})
        self.assertEqual(metrics["first_attempt_success"], {"count": 0, "denominator": 1})
        self.assertEqual(metrics["attempts_per_unit"], {"max": 2, "mean": "2"})
        self.assertEqual(metrics["calls"], {"sum": 6, "known_attempts": 2})
        self.assertEqual(metrics["tokens"], {"input": 16, "cached_input": 1, "cache_write": 2, "output": 10,
                                            "known_attempts": 2})
        self.assertEqual(metrics["cost"], {
            "opportunity_count": 1, "accepted_count": 1, "observed_workload_cost": "1",
            "experimental_evaluation_cost": "0", "combined_cost": "1", "combined_coverage": "complete",
            "cost_per_accepted": "1", "coverage": "complete", "ratio_quality": "complete", "diagnostics": [],
        })

    def test_report_separates_experimental_usage_from_unaccepted_workload(self) -> None:
        document = self.manifest()
        document["variants"][0]["availability"] = "recorded"
        document["limits"]["max_attempts_per_unit"] = 2
        unit = "sample-flat.A1.r1"
        directory = self.make_report_fixture(document, [
            (unit, 1, {"outcome": "technically-incomplete", "outcome_reason": "orphaned",
                       "usage": self.report_usage("0.45")}),
            (unit, 2, {"outcome": "rejected-by-criteria", "assertions": {"SA-01": "failed"}}),
        ])
        key = self.evaluation_key(self.approval_hash(document), unit, 2)
        attempt = directory / "attempts" / key
        before = self.experiment_json(attempt, "attempt.json")["usage"]
        self.assertEqual((before["cost_usd"], before["cost_source"]), (None, "absent"))
        usage = self.scratch / "experimental-usage.json"
        usage.write_bytes(self.cases.canonical_json({
            "category": "experimental_evaluation", "cost_usd": "0.25", "coverage": "complete", "tokens": None,
            "source": "Fixture evaluation invoice", "source_sha256": "b" * 64,
        }))
        self.recorded_result(self.recorded_command("attach-usage", "--experiment", str(directory), "--attempt", key,
                                                   "--usage", str(usage)), 0)
        attached = self.experiment_json(attempt, "attempt.json")["usage"]
        self.assertEqual((attached["category"], attached["cost_source"]), ("experimental_evaluation", "attached"))

        _, report, _ = self.report_artifacts(directory)

        metrics = self.report_variants(report)["A1"]["splits"]["tuning"]
        self.assertEqual(metrics["accepted"], {"count": 0, "denominator": 1})
        self.assertEqual(metrics["cost"], {
            "opportunity_count": 1, "accepted_count": 0, "observed_workload_cost": "0.45",
            "experimental_evaluation_cost": "0.25", "combined_cost": "0.7", "combined_coverage": "complete",
            "cost_per_accepted": None, "coverage": "complete", "ratio_quality": "unavailable",
            "diagnostics": ["accepted_denominator_zero"],
        })

    def test_report_counts_only_terminal_uncensored_units_in_completed_denominator(self) -> None:
        from golden_evaluation import read_unit_outcome

        document = self.manifest(comparison=True)
        document["variants"][0]["availability"] = "recorded"
        document["analysis"]["denominator"] = "completed-with-censoring"
        document["quality"]["followup_window_days"] = 2
        document["order"]["repetitions"] = 7
        prefix = "sample-flat.A1"
        outcomes = ("independently-accepted", "cancelled", "technically-incomplete",
                    "independently-accepted", "independently-accepted")
        directory = self.make_report_fixture(document, [
            (f"{prefix}.r{number}", 1, {"outcome": outcome, "elapsed_ms": 101 * number,
                                        "facts": {"fix_tasks": number}})
            for number, outcome in enumerate(outcomes, start=1)
        ], refused=f"{prefix}.r6")
        config = self.approval_hash(document)
        self.recorded_result(self.evaluate_attempt_command(directory, self.evaluation_key(config, f"{prefix}.r4", 1),
                                                           "--exclude", "unusable-seed"), 0)
        self.recorded_result(self.evaluate_attempt_command(directory, self.evaluation_key(config, f"{prefix}.r5", 1),
                                                           "--late-defect", "late-important", "--severity", "important"), 0)
        self.assertEqual(read_unit_outcome(directory, f"{prefix}.r4"), ("excluded", None))
        self.assertEqual(read_unit_outcome(directory, f"{prefix}.r5"), ("rejected-by-criteria", "late-defect"))
        self.assertEqual(read_unit_outcome(directory, f"{prefix}.r6"), ("stopped-by-policy", "attempt-limit"))
        self.assertEqual(read_unit_outcome(directory, f"{prefix}.r7"), ("pending", None))

        _, report, _ = self.report_artifacts(directory)

        metrics = self.report_variants(report)["A1"]["splits"]["tuning"]
        self.assertEqual(metrics["planned"], 7)
        self.assertEqual(metrics["started"], 5)
        self.assertEqual(metrics["pending"], 1)
        self.assertEqual(metrics["accepted"], {"count": 1, "denominator": 3})
        self.assertEqual(metrics["first_attempt_success"], {"count": 1, "denominator": 5})
        self.assertEqual(metrics["censored"]["count"], 3)
        self.assertEqual(sorted(metrics["censored"]["units"]), [f"{prefix}.r{number}" for number in (2, 3, 4)])
        self.assertEqual({key: value for key, value in metrics["unit_outcomes"].items() if value}, {
            "independently-accepted": 1, "cancelled": 1, "technically-incomplete": 1, "excluded": 1,
            "rejected-by-criteria": 1, "stopped-by-policy": 1,
        })
        self.assertEqual(metrics["missed_defects"], {"critical": 0, "important": 1, "optional": 0})
        self.assertEqual(metrics["fix_tasks"], {"sum": 15})
        self.assertEqual(metrics["elapsed_ms"], {"sum": 1515, "median": "303", "p90": "505", "n": 5,
                                               "small_sample": False})
        self.assertEqual(metrics["cost"]["accepted_count"], 1)

    def test_report_repeats_exact_seeded_task_cluster_interval(self) -> None:
        document = self.manifest(comparison=True)
        document["variants"][0]["availability"] = "recorded"
        document["order"]["repetitions"] = 3
        document["tasks"] = [self.task(case, "pipeline") for case in ("composite", "flat", "quick")]
        document["analysis"].update(seed=43, confidence="0.8", resamples=11)
        directory = self.make_report_fixture(document, [
            ("sample-composite.A1.r1", 1, {}),
            ("sample-flat.A1.r1", 1, {"outcome": "rejected-by-criteria", "assertions": {"SA-01": "failed"}}),
            *[(f"sample-quick.A1.r{number}", 1, {}) for number in (1, 2, 3)],
        ])

        first_bytes, first, first_markdown = self.report_artifacts(directory)
        second_bytes, second, second_markdown = self.report_artifacts(directory)

        first_time, second_time = first["generated_at"], second["generated_at"]
        self.assertNotEqual(first_time, second_time)
        self.assertIn(first_time.encode(), first_bytes)
        self.assertIn(second_time.encode(), second_bytes)
        self.assertEqual(first_bytes.replace(first_time.encode(), b"<time>"),
                         second_bytes.replace(second_time.encode(), b"<time>"))
        self.assertEqual(first_markdown.replace(first_time, "<time>"), second_markdown.replace(second_time, "<time>"))
        metrics = self.report_variants(first)["A1"]["splits"]["tuning"]
        self.assertEqual(metrics["accepted"], {"count": 4, "denominator": 9})
        self.assertEqual(metrics["first_attempt_success"], {"count": 4, "denominator": 5})
        # The three task means are 1/3, 0 and 1. The selected order statistics are the second and tenth draws.
        self.assertEqual(metrics["acceptance_interval"], {"lower": "2/9", "upper": "2/3", "confidence": "0.8"})
        for bound in ("2/9", "2/3", "0.8"):
            self.assertIn(bound, first_markdown)

    def attach_report_amount(
        self, directory: Path, unit_id: str, number: int, amount: str, *, category: str = "workload",
    ) -> None:
        config = self.experiment_json(directory, "plan.json")["config_sha256"]
        key = self.evaluation_key(config, unit_id, number)
        usage = self.scratch / "precise-usage.json"
        usage.write_bytes(self.cases.canonical_json({
            "category": category, "cost_usd": amount, "coverage": "complete", "tokens": None,
            "source": "Fixture evaluation invoice", "source_sha256": "b" * 64,
        }))
        self.recorded_result(self.recorded_command("attach-usage", "--experiment", str(directory), "--attempt", key,
                                                   "--usage", str(usage)), 0)
        recorded = self.experiment_json(directory / "attempts" / key, "attempt.json")["usage"]
        self.assertEqual((recorded["cost_usd"], recorded["cost_source"], recorded["category"]),
                         (amount, "attached", category))

    def test_report_preserves_attached_cost_above_default_reducer_limit(self) -> None:
        from usage_telemetry_outcomes import summarize_outcomes

        timestamp = "2026-10-01T12:00:00.000Z"
        identity = {"task_revision": "example-task", "input_revision": "example-input",
                    "acceptance_contract": "example-contract", "strategy": "A1", "repetition": 1}
        label = {"opportunity": identity, "acceptance_contract": identity["acceptance_contract"],
                 "revision": 1, "status": "accepted", "observed_at": timestamp}

        def summarize(amount: str) -> dict[str, Any]:
            attempt = {"attempt_id": "example-attempt", "opportunity": identity, "observed_at": timestamp,
                       "category": "workload", "cost": amount, "complete": True}
            return summarize_outcomes([attempt], [label], as_of=timestamp, verify_acceptance=lambda value: value == label)

        self.assertEqual(summarize("0.4"), {
            "opportunity_count": 1, "accepted_count": 1, "observed_workload_cost": "0.4",
            "experimental_evaluation_cost": "0", "combined_cost": None, "combined_coverage": None,
            "cost_per_accepted": "0.4", "coverage": "complete", "ratio_quality": "complete", "diagnostics": [],
        })
        boundary = "0." + "0" * 253 + "1"
        precise = "0." + "0" * 254 + "1"
        self.assertEqual(summarize(boundary)["cost_per_accepted"], boundary)
        with self.assertRaisesRegex(ValueError, "invalid decimal amount"):
            summarize(precise)

        document = self.manifest()
        document["variants"][0]["availability"] = "recorded"
        unit = "sample-flat.A1.r1"
        directory = self.make_report_fixture(document, [(unit, 1, {})])
        self.attach_report_amount(directory, unit, 1, precise)

        _, report, markdown = self.report_artifacts(directory)

        cost = self.report_variants(report)["A1"]["splits"]["tuning"]["cost"]
        self.assertEqual(cost, {
            "opportunity_count": 1, "accepted_count": 1, "observed_workload_cost": precise,
            "experimental_evaluation_cost": "0", "combined_cost": precise, "combined_coverage": "complete",
            "cost_per_accepted": precise, "coverage": "complete", "ratio_quality": "complete", "diagnostics": [],
        })
        self.assertIn(precise, markdown)

    def test_report_combines_wide_and_fractional_costs_without_rounding(self) -> None:
        document = self.manifest()
        document["variants"][0]["availability"] = "recorded"
        document["order"]["repetitions"] = 3
        document["limits"]["max_attempts_per_unit"] = 2
        whole_unit, fractional_unit, evaluation_unit = (f"sample-flat.A1.r{number}" for number in (1, 2, 3))
        directory = self.make_report_fixture(document, [
            (whole_unit, 1, {}),
            (fractional_unit, 1, {}),
            (evaluation_unit, 1, {"outcome": "technically-incomplete", "outcome_reason": "orphaned",
                                  "usage": self.report_usage("0")}),
            (evaluation_unit, 2, {}),
        ])
        whole = "9" * 4301
        fractional_digits = "0" * 254 + "1"
        self.attach_report_amount(directory, whole_unit, 1, whole)
        self.attach_report_amount(directory, fractional_unit, 1, "0." + fractional_digits)
        self.attach_report_amount(directory, evaluation_unit, 2, "1", category="experimental_evaluation")

        _, report, markdown = self.report_artifacts(directory)

        workload = whole + "." + fractional_digits
        combined = "1" + "0" * len(whole) + "." + fractional_digits
        ratio = whole + fractional_digits + "/3" + "0" * len(fractional_digits)
        cost = self.report_variants(report)["A1"]["splits"]["tuning"]["cost"]
        self.assertEqual(cost, {
            "opportunity_count": 3, "accepted_count": 3, "observed_workload_cost": workload,
            "experimental_evaluation_cost": "1", "combined_cost": combined, "combined_coverage": "complete",
            "cost_per_accepted": ratio, "coverage": "complete", "ratio_quality": "complete", "diagnostics": [],
        })
        for exact in (workload, combined, ratio):
            self.assertIn(exact, markdown)

    def promotion_manifest(self, name: str) -> dict[str, Any]:
        document = self.manifest(comparison=True)
        document["experiment_id"] = name
        document["variants"][0]["availability"] = "recorded"
        document["tasks"] = [self.task("flat", "pipeline"), self.task("composite", "spec-run")]
        document["limits"]["max_attempts"] = 64
        document["quality"]["delta"] = "0.1"
        document["analysis"].update(seed=1, resamples=8, r_max="0.8")
        return document

    def promotion_attempt(
        self, unit_id: str, cost: str | None, *, number: int = 1, **evidence: Any,
    ) -> tuple[str, int, dict[str, Any]]:
        return unit_id, number, {"usage": self.report_usage(cost), **evidence}

    def promotion_candidate(self, report: dict[str, Any], candidate: str = "B1") -> dict[str, Any]:
        self.assertIn("comparisons", report)
        candidates = {item["candidate"]: item for item in report["comparisons"]}
        self.assertIn(candidate, candidates, report["comparisons"])
        return candidates[candidate]

    def test_report_promotion_has_canonical_shape_and_preserves_the_comparison_manifest(self) -> None:
        document = self.promotion_manifest("promotion-observed")
        roles = document["variants"][1]["roles"]
        validator = roles.pop("validator")
        self.assert_invalid(document, "$.variants[1].roles.validator", "B1")
        roles["validator"] = validator
        roles["planner"] = validator
        self.assert_invalid(document, "$.variants[1].roles.planner", "B1")
        del roles["planner"]
        self.assert_validation(document, runnable=True)

        directory = self.make_report_fixture(document, [
            self.promotion_attempt(f"{task['task_id']}.{variant}.r1", cost)
            for task in document["tasks"]
            for variant, cost in (("A1", "1"), ("B1", "0.2"))
        ])
        paths = [self.manifest_path, *(directory / name for name in (
            "manifest.json", "approval.json", "experiment.json", "plan.json", "ledger.jsonl",
        ))]
        pinned = {path: path.read_bytes() for path in paths}
        home = self.experiment_snapshot(self.home)

        report_bytes, report, markdown = self.report_artifacts(directory)

        self.assertEqual(report_bytes, self.cases.canonical_json(report))
        self.assertEqual((report["kind"], report["experiment_id"]), ("observed", document["experiment_id"]))
        self.assertEqual({path: path.read_bytes() for path in paths}, pinned)
        self.assertEqual(self.experiment_snapshot(self.home), home)
        for variant in self.experiment_json(directory, "manifest.json")["variants"]:
            self.assertEqual(variant["adapter"], "claude")
            self.assertEqual(variant["roles"], {
                key: {"model": "claude-test-model", "effort": "high"} for key in self.ROLES
            })
        comparison = self.promotion_candidate(report)
        self.assertEqual(len(report["comparisons"]), 1)
        self.assertEqual(set(comparison), {
            "candidate", "baseline", "decision_split", "quality_diff", "cost_ratio",
            "confidence_adjusted", "hard_constraints", "verdict", "reasons",
        })
        self.assertEqual((comparison["candidate"], comparison["baseline"], comparison["decision_split"],
                          comparison["verdict"], comparison["confidence_adjusted"]),
                         ("B1", "A1", "tuning", "promote", "0.95"))
        self.assertEqual(comparison["quality_diff"], dict.fromkeys(("estimate", "lower", "upper"), "0"))
        self.assertEqual(comparison["cost_ratio"], dict.fromkeys(("estimate", "lower", "upper"), "0.2"))
        self.assertTrue(comparison["hard_constraints"])
        self.assertTrue(all(passed is True for passed in comparison["hard_constraints"].values()))
        self.assertIsInstance(comparison["reasons"], list)
        self.assertIn('"promote"', markdown)

    def test_report_promotion_requires_strict_quality_and_cost_bounds(self) -> None:
        cases = (
            ("strictly-inside", "0.6", "0.6", "promote"),
            ("equal-quality", "0.5", "0.6", "do-not-promote"),
            ("equal-cost", "0.6", "0.5", "do-not-promote"),
        )
        rejection = {"outcome": "rejected-by-criteria", "assertions": {"SA-01": "failed"}}
        for name, delta, maximum, verdict in cases:
            with self.subTest(name=name):
                document = self.promotion_manifest(name)
                document["quality"]["delta"] = delta
                document["analysis"]["r_max"] = maximum
                document["order"]["repetitions"] = 2
                attempts = []
                for task in document["tasks"]:
                    unit = task["task_id"]
                    attempts.extend((
                        self.promotion_attempt(f"{unit}.A1.r1", "1"),
                        self.promotion_attempt(f"{unit}.A1.r2", "1"),
                        self.promotion_attempt(f"{unit}.B1.r1", "0.25"),
                        self.promotion_attempt(f"{unit}.B1.r2", "0.25", **rejection),
                    ))

                _, report, _ = self.report_artifacts(self.make_report_fixture(document, attempts))

                comparison = self.promotion_candidate(report)
                self.assertEqual(comparison["quality_diff"], dict.fromkeys(("estimate", "lower", "upper"), "-0.5"))
                self.assertEqual(comparison["cost_ratio"], dict.fromkeys(("estimate", "lower", "upper"), "0.5"))
                self.assertEqual(comparison["verdict"], verdict)

    def test_report_promotion_hard_stops_precede_sealing_and_missing_evidence(self) -> None:
        failures = {
            "critical-defect": {
                "hidden": {"HC-3": "failed"},
                "missed_defects": [{"defect_id": "private-critical-defect", "severity": "critical", "source": "hidden"}],
            },
            "failed-test-first": {"assertions": {"SA-05": "failed"}},
        }
        for name, signals in failures.items():
            with self.subTest(name=name):
                document = self.promotion_manifest(name)
                document["tasks"][1]["split"] = "holdout"
                document["analysis"].update(multiplicity="holdout", decision_split="holdout", selected_candidate="B1")
                document["limits"]["max_attempts_per_unit"] = 2
                unit = "sample-composite.B1.r1"
                directory = self.make_report_fixture(document, [
                    self.promotion_attempt("sample-composite.A1.r1", "1"),
                    self.promotion_attempt(unit, None, outcome="rejected-by-criteria", **signals),
                    self.promotion_attempt(unit, "0.2", number=2),
                ])
                key = self.evaluation_key(self.approval_hash(document), unit, 1)

                raw, report, markdown = self.report_artifacts(directory)

                self.assertIs(report["holdout_revealed"], False)
                self.assertNotIn(key.encode(), raw)
                self.assertNotIn(key, markdown)
                self.assertNotIn(b"private-critical-defect", raw)
                self.assertNotIn("private-critical-defect", markdown)
                comparison = self.promotion_candidate(report)
                self.assertEqual(comparison["verdict"], "do-not-promote")
                self.assertIsNone(comparison["quality_diff"])
                self.assertIsNone(comparison["cost_ratio"])
                self.assertIn(False, comparison["hard_constraints"].values())
                self.assertTrue(comparison["reasons"])
                self.assertTrue(all(isinstance(reason, str) for reason in comparison["reasons"]))

    def test_report_promotion_requires_sufficient_valid_paired_evidence(self) -> None:
        rejection = {"outcome": "rejected-by-criteria", "assertions": {"SA-01": "failed"}}
        cancelled = {"outcome": "cancelled"}
        cases = (
            "sparse", "no-accepted-units", "undefined-resample", "no-completed-denominator",
            "incomplete-cost", "unknown-actual-model", "open-dispute", "zero-baseline-cost",
        )
        for name in cases:
            with self.subTest(name=name):
                document = self.promotion_manifest(name)
                document["order"]["repetitions"] = 2
                if name == "sparse":
                    document["tasks"] = document["tasks"][:1]
                if name == "no-completed-denominator":
                    document["analysis"]["denominator"] = "completed-with-censoring"
                attempts = []
                for task in document["tasks"]:
                    task_id = task["task_id"]
                    baseline_cost = "0" if name == "zero-baseline-cost" else "1"
                    changes = {}
                    if name == "no-accepted-units":
                        changes = rejection
                    elif task_id == "sample-composite" and name == "undefined-resample":
                        changes = rejection
                    elif task_id == "sample-composite" and name == "no-completed-denominator":
                        changes = cancelled
                    for repetition in (1, 2):
                        attempts.append(self.promotion_attempt(f"{task_id}.A1.r{repetition}", baseline_cost))
                        attempts.append(self.promotion_attempt(f"{task_id}.B1.r{repetition}", "0.2", **changes))
                if name == "incomplete-cost":
                    attempts[0][2]["usage"]["coverage"] = "incomplete"
                elif name == "unknown-actual-model":
                    attempts[0][2]["actual"] = {"model": None}
                directory = self.make_report_fixture(document, attempts)
                if name == "open-dispute":
                    key = self.evaluation_key(self.approval_hash(document), "sample-flat.A1.r1", 1)
                    self.recorded_result(self.evaluate_attempt_command(directory, key, "--verdict", "rejected"), 0)

                _, report, _ = self.report_artifacts(directory)

                if name == "open-dispute":
                    self.assertEqual(report["disputes_open"], [key])
                comparison = self.promotion_candidate(report)
                self.assertEqual(comparison["verdict"], "insufficient-data")
                self.assertTrue(comparison["reasons"])
                if name in ("no-accepted-units", "undefined-resample", "incomplete-cost", "zero-baseline-cost"):
                    self.assertIsNone(comparison["cost_ratio"])

    def test_report_promotion_treats_missing_comparison_analysis_as_insufficient(self) -> None:
        regression = self.manifest()
        regression["variants"][0]["availability"] = "recorded"
        _, regression_report, _ = self.report_artifacts(self.make_report_fixture(
            regression, [self.promotion_attempt("sample-flat.A1.r1", "1")],
        ))
        self.assertEqual(regression_report["comparisons"], [])
        self.assertIn("no-analysis", regression_report["diagnostics"])

        archived = self.promotion_manifest("archived-comparison")
        archived["analysis"] = None
        self.assert_invalid(archived, "$.analysis")
        directory = self.make_report_fixture(archived, [
            self.promotion_attempt(f"{task['task_id']}.{variant}.r1", cost)
            for task in archived["tasks"]
            for variant, cost in (("A1", "1"), ("B1", "0.2"))
        ])

        _, report, _ = self.report_artifacts(directory)

        comparison = self.promotion_candidate(report)
        self.assertEqual(comparison["verdict"], "insufficient-data")
        for field in ("decision_split", "quality_diff", "cost_ratio", "confidence_adjusted"):
            self.assertIsNone(comparison[field])
        self.assertIn("no-analysis", report["diagnostics"])

    def test_report_promotion_uses_exact_seeded_bonferroni_order_statistics(self) -> None:
        document = self.promotion_manifest("promotion-bootstrap")
        document["tasks"] = [self.task("composite", "spec-run"), self.task("flat", "pipeline"),
                             self.task("quick", "pipeline")]
        document["variants"].append(self.variant("C", "recorded"))
        document["order"]["repetitions"] = 3
        document["quality"]["delta"] = "0.5"
        document["analysis"].update(seed=0, resamples=23, confidence="0.6")
        cluster_totals = (
            ((1, "4"), (3, "1")),
            ((3, "8"), (1, "1")),
            ((2, "6"), (3, "2")),
        )
        attempts = []
        rejection = {"outcome": "rejected-by-criteria", "assertions": {"SA-01": "failed"}}
        for task, totals in zip(document["tasks"], cluster_totals, strict=True):
            for variant, (accepted, cost) in zip(("A1", "B1"), totals, strict=True):
                for repetition in (1, 2, 3):
                    attempts.append(self.promotion_attempt(
                        f"{task['task_id']}.{variant}.r{repetition}", cost if repetition == 1 else "0",
                        **(rejection if repetition > accepted else {}),
                    ))
        directory = self.make_report_fixture(document, attempts)

        _, first, _ = self.report_artifacts(directory)
        _, second, _ = self.report_artifacts(directory)

        self.assertEqual(first["comparisons"], second["comparisons"])
        comparison = self.promotion_candidate(first)
        self.assertEqual({item["candidate"] for item in first["comparisons"]}, {"B1", "C1"})
        self.assertEqual(comparison["confidence_adjusted"], "0.8")
        # Independent sorted draws give these exact bounds at indices floor(23/10) = 2
        # and ceil(207/10) - 1 = 20. Without correction the indices would be 4 and 18.
        self.assertEqual(comparison["quality_diff"], {"estimate": "1/9", "lower": "-1/3", "upper": "5/9"})
        self.assertEqual(comparison["cost_ratio"], {"estimate": "4/21", "lower": "8/63", "upper": "16/55"})
        self.assertEqual(comparison["verdict"], "promote")
        unmeasured_candidate = self.promotion_candidate(first, "C1")
        self.assertEqual(unmeasured_candidate["verdict"], "insufficient-data")
        self.assertEqual(unmeasured_candidate["confidence_adjusted"], "0.8")

    def test_report_promotion_only_compares_selected_candidate_on_uncontaminated_holdout(self) -> None:
        first = self.promotion_manifest("promotion-first-disclosure")
        shared = self.task("quick", "pipeline", split="holdout")
        first["tasks"].append(shared)
        self.reveal_report(self.make_report_fixture(first, []))

        document = self.promotion_manifest("promotion-clean-holdout")
        document["variants"].append(self.variant("C", "recorded"))
        document["analysis"].update(multiplicity="holdout", decision_split="holdout",
                                    selected_candidate="B1", confidence="0.9")
        good_holdout = [self.task("composite", "spec-run", split="holdout"), self.task("bugfix", "bugfix", split="holdout")]
        document["tasks"] = [document["tasks"][0], shared, *good_holdout]
        directory = self.make_report_fixture(document, [
            self.promotion_attempt("sample-flat.A1.r1", "1"),
            self.promotion_attempt("sample-flat.B1.r1", "9"),
            self.promotion_attempt("sample-quick.A1.r1", "1"),
            self.promotion_attempt("sample-quick.B1.r1", None, actual={"model": None}),
            *(self.promotion_attempt(f"{task['task_id']}.{variant}.r1", cost)
              for task in good_holdout for variant, cost in (("A1", "1"), ("B1", "0.25"))),
        ])

        _, sealed, _ = self.report_artifacts(directory)
        revealed = self.reveal_report(directory)

        self.assertEqual(revealed["contamination"], [shared["task_id"]])
        self.assertEqual([item["candidate"] for item in sealed["comparisons"]], ["B1"])
        sealed_candidate = self.promotion_candidate(sealed)
        self.assertEqual(sealed_candidate["verdict"], "insufficient-data")
        self.assertIsNone(sealed_candidate["quality_diff"])
        self.assertIsNone(sealed_candidate["cost_ratio"])
        self.assertEqual([item["candidate"] for item in revealed["comparisons"]], ["B1"])
        candidate = self.promotion_candidate(revealed)
        self.assertEqual((candidate["decision_split"], candidate["confidence_adjusted"],
                          candidate["verdict"]), ("holdout", "0.9", "promote"))
        self.assertEqual(candidate["quality_diff"], dict.fromkeys(("estimate", "lower", "upper"), "0"))
        self.assertEqual(candidate["cost_ratio"], dict.fromkeys(("estimate", "lower", "upper"), "0.25"))

    def test_report_promotion_uses_pre_registered_denominators_and_all_started_costs(self) -> None:
        denominators = (("planned", "-0.2"), ("completed-with-censoring", "0.6"))
        for denominator, difference in denominators:
            with self.subTest(denominator=denominator):
                document = self.promotion_manifest(f"promotion-{denominator}")
                document["limits"]["max_attempts_per_unit"] = 2
                document["order"]["repetitions"] = 5
                document["analysis"]["denominator"] = denominator
                document["quality"]["delta"] = "0.3"
                attempts = []
                for task in document["tasks"]:
                    unit = task["task_id"]
                    attempts.extend(self.promotion_attempt(f"{unit}.A1.r{repetition}", "1") for repetition in (1, 2))
                    attempts.extend(
                        self.promotion_attempt(f"{unit}.A1.r{repetition}", "1", outcome="rejected-by-criteria",
                                               assertions={"SA-01": "failed"})
                        for repetition in (3, 4, 5)
                    )
                    attempts.extend((
                        self.promotion_attempt(f"{unit}.B1.r1", "0.2", outcome="technically-incomplete",
                                               outcome_reason="orphaned"),
                        self.promotion_attempt(f"{unit}.B1.r1", "0.1", number=2),
                        self.promotion_attempt(f"{unit}.B1.r2", "0.2", outcome="cancelled"),
                        self.promotion_attempt(f"{unit}.B1.r3", "0.1", outcome="technically-incomplete",
                                               outcome_reason="orphaned"),
                        self.promotion_attempt(f"{unit}.B1.r4", None),
                    ))
                directory = self.make_report_fixture(document, attempts)
                config = self.approval_hash(document)
                for task in document["tasks"]:
                    excluded = f"{task['task_id']}.B1.r4"
                    self.attach_report_amount(directory, excluded, 1, "0.4", category="experimental_evaluation")
                    key = self.evaluation_key(config, excluded, 1)
                    self.recorded_result(self.evaluate_attempt_command(directory, key, "--exclude", "unusable-seed"), 0)

                _, report, _ = self.report_artifacts(directory)

                metrics = self.report_variants(report)["B1"]["splits"]["tuning"]
                self.assertEqual(metrics["pending"], 2)
                self.assertEqual(metrics["cost"]["observed_workload_cost"], "1.2")
                self.assertEqual(metrics["cost"]["experimental_evaluation_cost"], "0.8")
                candidate = self.promotion_candidate(report)
                self.assertEqual(candidate["verdict"], "promote")
                self.assertEqual(candidate["quality_diff"], dict.fromkeys(("estimate", "lower", "upper"), difference))
                self.assertEqual(candidate["cost_ratio"], dict.fromkeys(("estimate", "lower", "upper"), "0.4"))

    def test_report_promotion_preserves_high_precision_analysis_decimals(self) -> None:
        padding = "0" * 4498
        above_half = f"0.5{padding}1"
        wide_confidence = f"0.8{padding}2"
        adjusted_confidence = f"0.9{padding}1"
        cases = (
            ("wide-quality-margin", above_half, "0.6", "0.8", "0.9"),
            ("wide-cost-limit", "0.6", above_half, "0.8", "0.9"),
            ("wide-confidence", "0.6", "0.6", wide_confidence, adjusted_confidence),
        )
        rejection = {"outcome": "rejected-by-criteria", "assertions": {"SA-01": "failed"}}
        for name, delta, maximum, confidence, expected_confidence in cases:
            with self.subTest(name=name):
                document = self.promotion_manifest(name)
                document["variants"].append(self.variant("C", "recorded"))
                document["order"]["repetitions"] = 2
                document["quality"]["delta"] = delta
                document["analysis"].update(r_max=maximum, confidence=confidence)
                self.assert_validation(document, runnable=True)
                attempts = []
                for task in document["tasks"]:
                    unit = task["task_id"]
                    attempts.extend((
                        self.promotion_attempt(f"{unit}.A1.r1", "1"),
                        self.promotion_attempt(f"{unit}.A1.r2", "1"),
                        self.promotion_attempt(f"{unit}.B1.r1", "0.25"),
                        self.promotion_attempt(f"{unit}.B1.r2", "0.25", **rejection),
                    ))
                directory = self.make_report_fixture(document, attempts)

                _, report, _ = self.report_artifacts(directory)

                comparison = self.promotion_candidate(report)
                self.assertEqual(comparison["quality_diff"], dict.fromkeys(("estimate", "lower", "upper"), "-0.5"))
                self.assertEqual(comparison["cost_ratio"], dict.fromkeys(("estimate", "lower", "upper"), "0.5"))
                self.assertEqual(comparison["verdict"], "promote")
                self.assertEqual(comparison["confidence_adjusted"], expected_confidence)
                acceptance = self.report_variants(report)["A1"]["splits"]["tuning"]["acceptance_interval"]
                self.assertEqual(acceptance["confidence"], expected_confidence)

    def report_command(self, directory: Path, *options: str) -> subprocess.CompletedProcess[str]:
        with patch.object(self, "dispatcher", ROOT / "scripts" / "golden-eval.py"):
            return self.recorded_command("report", "--experiment", str(directory), *options)

    def reveal_report(self, directory: Path) -> dict[str, Any]:
        result = self.recorded_result(self.report_command(directory, "--reveal-holdout"), 0)
        path = Path(result["report_json"])
        self.assertEqual(path.parent.parent, directory / "reports")
        self.assertEqual(Path(result["report_md"]), path.with_name("report.md"))
        return self.experiment_json(path.parent, path.name)

    def test_report_reveal_appends_events_and_excludes_reused_holdout_tasks(self) -> None:
        first_doc = self.manifest(comparison=True)
        first_doc.update(experiment_id="first-disclosure")
        first_doc["analysis"].update(multiplicity="holdout", decision_split="holdout", selected_candidate="B1")
        for variant in first_doc["variants"]:
            variant["availability"] = "recorded"
        shared = self.task("composite", "spec-run", split="holdout")
        moved = self.task("quick", "pipeline", split="holdout")
        first_doc["tasks"].extend((moved, shared))
        shared_unit = f"{shared['task_id']}.A1.r1"
        moved_unit = f"{moved['task_id']}.A1.r1"
        self.assert_validation(first_doc, runnable=True)
        first = self.make_report_fixture(first_doc, [
            (shared_unit, 1, {"usage": self.report_usage("7", calls=70)}),
            (moved_unit, 1, {"usage": self.report_usage("5", calls=5)}),
        ])
        fresh = self.task("bugfix", "bugfix", split="holdout")
        second_doc = {**first_doc, "experiment_id": "second-disclosure",
                      "tasks": [first_doc["tasks"][0], {**moved, "split": "tuning"}, shared, fresh]}
        self.assert_validation(second_doc, runnable=True)
        second = self.make_report_fixture(second_doc, [
            (shared_unit, 1, {"usage": self.report_usage("7", calls=70)}),
            (f"{fresh['task_id']}.A1.r1", 1, {"usage": self.report_usage("2", calls=20)}),
            ("sample-flat.A1.r1", 1, {"usage": self.report_usage("3", calls=30)}),
            (moved_unit, 1, {"usage": self.report_usage("5", calls=5)}),
        ])
        journal = first.parent / "families" / (first_doc["experiment_family"] + ".jsonl")
        self.assertEqual(first.parent, second.parent)
        first_hash = self.experiment_json(first, "experiment.json")["config_sha256"]
        second_hash = self.experiment_json(second, "experiment.json")["config_sha256"]
        self.assertNotEqual(first_hash, second_hash)
        event = {"schema_version": 1, "event": "holdout-revealed",
                 "config_sha256": first_hash, "holdout_task_ids": sorted([moved["task_id"], shared["task_id"]])}
        event_bytes = self.cases.canonical_json(event) + b"\n"

        _, sealed, sealed_md = self.report_artifacts(first)
        self.assertTrue(all(variant["splits"]["holdout"] == "sealed" for variant in sealed["variants"]))
        self.assertIn("sealed", sealed_md)
        self.assertIs(sealed["holdout_revealed"], False)
        self.assertEqual(sealed["contamination"], [])
        self.assertFalse(journal.exists())
        first_key = self.evaluation_key(first_hash, shared_unit, 1)
        self.assertNotIn(first_key, sealed_md)
        self.assertNotIn(first_key, self.cases.canonical_json(sealed).decode())

        revealed = self.reveal_report(first)
        self.assertIs(revealed["holdout_revealed"], True)
        self.assertEqual(revealed["contamination"], [])
        original = self.report_variants(revealed)["A1"]["splits"]["holdout"]
        self.assertEqual(original["accepted"], {"count": 2, "denominator": 2})
        self.assertEqual(original["calls"], {"sum": 75, "known_attempts": 2})
        self.assertEqual(journal.read_bytes(), event_bytes)

        repeated = self.reveal_report(first)
        self.assertEqual(repeated["contamination"], [])
        self.assertEqual(self.report_variants(repeated)["A1"]["splits"]["holdout"], original)
        self.assertEqual(journal.read_bytes(), event_bytes * 2)
        _, resealed, _ = self.report_artifacts(first)
        self.assertEqual(self.report_variants(resealed)["A1"]["splits"]["holdout"], "sealed")
        self.assertIs(resealed["holdout_revealed"], False)
        self.assertEqual(resealed["contamination"], [])

        _, second_sealed, _ = self.report_artifacts(second)
        self.assertEqual(second_sealed["contamination"], sorted([moved["task_id"], shared["task_id"]]))
        self.assertIs(second_sealed["holdout_revealed"], False)
        self.assertEqual(self.report_variants(second_sealed)["A1"]["splits"]["holdout"], "sealed")
        self.assertEqual(journal.read_bytes(), event_bytes * 2)

        second_revealed = self.reveal_report(second)
        self.assertIs(second_revealed["holdout_revealed"], True)
        self.assertEqual(second_revealed["contamination"], sorted([moved["task_id"], shared["task_id"]]))
        metrics = self.report_variants(second_revealed)["A1"]["splits"]
        holdout = metrics["holdout"]
        self.assertEqual([holdout[field] for field in ("planned", "started", "completed", "pending")], [1, 1, 1, 0])
        self.assertEqual(holdout["accepted"], {"count": 1, "denominator": 1})
        self.assertEqual(holdout["calls"], {"sum": 20, "known_attempts": 1})
        self.assertEqual(holdout["cost"]["observed_workload_cost"], "2")
        self.assertEqual(self.report_variants(second_revealed)["B1"]["splits"]["holdout"]["planned"], 1)
        self.assertEqual(metrics["tuning"]["calls"], {"sum": 35, "known_attempts": 2})
        contaminated_key = self.evaluation_key(second_hash, shared_unit, 1)
        self.assertNotIn(contaminated_key, self.cases.canonical_json(second_revealed).decode())
        second_event = {**event, "config_sha256": second_hash,
                        "holdout_task_ids": sorted([fresh["task_id"], shared["task_id"]])}
        self.assertEqual(journal.read_bytes(), event_bytes * 2 + self.cases.canonical_json(second_event) + b"\n")

    @requires_pytest
    def test_report_projects_private_evidence_and_keeps_expired_artifacts(self) -> None:
        marker = "SECRET-MARKER-7"
        self.live_checkout(with_reference=True)
        reference = self.live_reference()
        document = self.live_manifest()
        document["data"]["retention_days"] = 17
        self.environment["FIXTURE_PASSTHROUGH"] = marker
        document["environment"]["accepted_weaker_isolation"]["reason"] = f"Fixture environment value {marker}"
        directory = self.authorize_live(document)

        # Have the disposable adapter confirm the environment value in its real captured result.
        executable = self.bin / "claude"
        source = executable.read_bytes()
        result_line = b'        print(json.dumps(script["result"]))'
        self.assertIn(result_line, source)
        executable.write_bytes(source.replace(result_line, b'        script["result"]["environment_echo"] = '
                                             b'os.environ["FIXTURE_PASSTHROUGH"]\n' + result_line, 1))
        self.set_live_script(directory, script={
            "reference": str(reference),
            "result": {"model_report": "test-model-1", "text": f"Private model response {marker}",
                       "transcript": [{"role": "user", "text": f"Private prompt {marker}"}]},
        })
        self.assert_live_code(self.run_live(), 0)
        attempt, record = self.live_attempt(directory)
        raw = self.experiment_json(attempt / "capture" / "adapter", "result.json")
        self.assertEqual(raw["environment_echo"], marker)
        self.assertIn(marker, raw["text"])
        self.assertIn(marker, raw["transcript"][0]["text"])
        self.assertIn(marker, record["isolation"]["reason"])
        self.recorded_result(self.recorded_command(
            "evaluate", "--experiment", str(directory), "--attempt", record["attempt_key"],
            "--verdict", "accepted", "--evaluator", "Example evaluator", "--reason", f"Private review {marker}",
        ), 0)
        evaluation = directory / "evaluations" / record["attempt_key"] / "2.json"
        self.assertIn(marker, evaluation.read_text(encoding="utf-8"))

        metadata = self.experiment_json(directory, "experiment.json")
        started = datetime.fromisoformat(metadata["started_at"]) - timedelta(days=60)
        expiry = started.date() + timedelta(days=document["data"]["retention_days"])
        self.assertLess(expiry, datetime.now(timezone.utc).date())
        metadata.update(started_at=started.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
                        retain_until=expiry.isoformat())
        (directory / "experiment.json").write_bytes(self.cases.canonical_json(metadata))
        attempts = self.experiment_snapshot(directory / "attempts")

        body, report, markdown = self.report_artifacts(directory)

        for name, text in (("report.json", body.decode()), ("report.md", markdown)):
            with self.subTest(boundary="privacy", document=name):
                self.assertFalse(marker in text, f"{name} discloses private evidence")
        with self.subTest(boundary="report fields"):
            self.assertEqual(set(report), {
                "schema_version", "kind", "experiment_id", "config_sha256", "generated_at", "retain_until",
                "cost_basis", "holdout_revealed", "blinding", "isolation", "weaker_designs", "variants",
                "comparisons", "contamination", "disputes_open", "exclusions", "diagnostics",
            })
            observation = report["isolation"]["attempts"][record["attempt_key"]]["result"]
            self.assertEqual({name: observation[name] for name in ("hidden_material", "network")},
                             {"hidden_material": "weakened", "network": "weakened"})
            self.assertTrue(set(observation) <= {"hidden_material", "network", "reason"})
            self.assertTrue(set(report["isolation"]["attempts"][record["attempt_key"]]) <= {"result", "error"})
        with self.subTest(boundary="retention"):
            self.assertEqual(report["retain_until"], expiry.isoformat())
            self.assertRegex(markdown, rf"retain_until[^\n]*{expiry.isoformat()}")
            self.assertEqual(self.experiment_snapshot(directory / "attempts"), attempts)
            self.assertTrue(evaluation.is_file())

    def test_report_refuses_invalid_attempt_or_evaluation_without_changing_documents(self) -> None:
        document = self.manifest()
        document["variants"][0]["availability"] = "recorded"
        directory = self.make_report_fixture(document, [("sample-flat.A1.r1", 1, {})])
        attempt, record = self.live_attempt(directory)
        path = attempt / "attempt.json"
        self.report_artifacts(directory)

        cases = (
            ("absent cost with a value", {"usage": {**record["usage"], "cost_usd": "0"}}, r"cost_source.*absent"),
            ("invalid actual model", {"actual": {"model": True}}, r"actual|model"),
            ("invalid elapsed milliseconds", {"elapsed_ms": -1}, r"elapsed_ms"),
        )
        for description, mutation, diagnostic in cases:
            with self.subTest(record=description):
                path.write_bytes(self.cases.canonical_json({**record, **mutation}))
                before = self.experiment_snapshot(directory)

                result = self.report_command(directory)

                output = self.recorded_result(result, 2)
                self.assertNotIn("report_json", output)
                self.assertNotIn("outcome", output)
                self.assertRegex(result.stderr, diagnostic)
                self.assertEqual(self.experiment_snapshot(directory), before)

        path.write_bytes(self.cases.canonical_json(record))
        self.recorded_result(self.evaluate_attempt_command(directory, record["attempt_key"], "--verdict", "accepted"), 0)
        evaluation = directory / "evaluations" / record["attempt_key"] / "2.json"
        review = self.experiment_json(evaluation.parent, evaluation.name)
        evaluation.write_bytes(self.cases.canonical_json({**review, "reason": ["Invalid review reason"]}))
        before = self.experiment_snapshot(directory)

        result = self.report_command(directory)

        output = self.recorded_result(result, 2, "invalid-evaluation")
        self.assertNotIn("report_json", output)
        self.assertNotIn("outcome", output)
        self.assertIn("reason", result.stderr)
        self.assertEqual(self.experiment_snapshot(directory), before)

    def test_report_refuses_contradictory_recorded_attempts_before_disclosure(self) -> None:
        document = self.manifest()
        document["variants"][0]["availability"] = "recorded"
        document["tasks"].append(self.task("quick", "pipeline", split="holdout"))
        self.assert_validation(document, runnable=True)
        directory = self.make_report_fixture(document, [
            ("sample-flat.A1.r1", 1, {}),
            ("sample-quick.A1.r1", 1, {}),
        ])
        attempt, record = self.live_attempt(directory)
        ledger = self.live_lines(directory / "ledger.jsonl")
        finish = next(event for event in ledger
                      if event["event"] == "finished" and event["attempt_key"] == record["attempt_key"])
        self.assertEqual(finish["details"]["outcome"], "independently-accepted")
        self.assertFalse((directory / "evaluations").exists())
        _, baseline, _ = self.report_artifacts(directory)
        splits = self.report_variants(baseline)["A1"]["splits"]
        self.assertEqual(splits["tuning"]["accepted"], {"count": 1, "denominator": 1})
        self.assertEqual(splits["holdout"], "sealed")

        started = datetime.fromisoformat(record["started_at"])
        before_start = (started - timedelta(milliseconds=1)).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        corruptions = (
            ("accepted-with-failed-assertion", {"assertions": {"SA-01": "failed"}}),
            ("accepted-with-capture-error", {"steps": {
                **record["steps"], "capture": {"status": "error", "source": "workspace", "reason": "Synthetic error"},
            }}),
            ("exclusion-without-revision", {"outcome": "excluded"}),
            ("end-before-start", {"ended_at": before_start}),
            ("incorrect-duration", {"elapsed_ms": record["elapsed_ms"] + 1}),
        )
        for name, corruption in corruptions:
            with self.subTest(record=name):
                root = self.scratch / name
                shutil.copytree(directory.parent, root)
                experiment = root / directory.name
                record_file = experiment / attempt.relative_to(directory) / "attempt.json"
                record_file.write_bytes(self.cases.canonical_json({**record, **corruption}))
                before = self.experiment_snapshot(root)

                result = self.report_command(experiment, "--reveal-holdout")

                output = self.recorded_result(result, 2)
                self.assertIn(output["reason"], {"invalid-attempt", "invalid-ledger"})
                self.assertNotIn("outcome", output)
                self.assertNotIn("report_json", output)
                self.assertNotIn("report_md", output)
                self.assertFalse((root / "families").exists())
                self.assertEqual(self.experiment_snapshot(root), before)

    def test_report_preserves_experiment_ledger_when_family_journal_path_conflicts(self) -> None:
        from golden_runner import open_experiment

        document = self.manifest()
        document.update(experiment_id="families", experiment_family="ledger")
        document["variants"][0]["availability"] = "recorded"
        document["tasks"].append(self.task("quick", "pipeline", split="holdout"))
        attempts = [("sample-quick.A1.r1", 1, {})]
        self.assert_validation(document, runnable=True)
        own = self.make_report_fixture(document, attempts)
        sibling_document = {**document, "experiment_id": "separate-experiment"}
        self.assert_validation(sibling_document, runnable=True)
        sibling = self.make_report_fixture(sibling_document, attempts)
        moved = self.scratch / "moved-artifacts" / "families"
        shutil.copytree(sibling, moved)
        for legacy in (own, moved):
            with open_experiment(legacy, create=True, source=ROOT):
                pass

        for experiment in (own, sibling, moved):
            root = experiment.parent
            ledger = root / "families" / "ledger.jsonl"
            original = ledger.read_bytes()
            self.assertTrue(original)
            with self.subTest(experiment=experiment, operation="sealed report"):
                _, report, _ = self.report_artifacts(experiment)
                self.assertIs(report["holdout_revealed"], False)
                self.assertEqual(self.report_variants(report)["A1"]["splits"]["holdout"], "sealed")
                self.assertEqual(report["contamination"], [])
                self.assertEqual(ledger.read_bytes(), original)

            with self.subTest(experiment=experiment, operation="explicit reveal"):
                before = self.experiment_snapshot(root)
                result = self.report_command(experiment, "--reveal-holdout")
                output = self.recorded_result(result, 2, "family-journal-conflict")
                self.assertNotIn("report_json", output)
                self.assertNotIn("report_md", output)
                self.assertEqual(ledger.read_bytes(), original)
                self.assertEqual(self.experiment_snapshot(root), before)

        ledger = own / "ledger.jsonl"
        original = ledger.read_bytes()
        other_document = {**document, "experiment_id": "other-experiment", "experiment_family": "other-family"}
        self.assert_validation(other_document, runnable=True)
        other = self.make_report_fixture(other_document, attempts)
        other_report = self.reveal_report(other)
        self.assertIs(other_report["holdout_revealed"], True)
        self.assertEqual(other_report["contamination"], [])
        self.assertEqual(ledger.read_bytes(), original)
        self.assertTrue((own / "other-family.jsonl").is_file())

        clean = self.scratch / "clean-artifacts" / sibling.name
        shutil.copytree(sibling, clean)
        report = self.reveal_report(clean)
        self.assertIs(report["holdout_revealed"], True)
        self.assertEqual(report["contamination"], [])
        holdout = self.report_variants(report)["A1"]["splits"]["holdout"]
        self.assertEqual(holdout["accepted"], {"count": 1, "denominator": 1})
        events = self.live_lines(clean.parent / "families" / "ledger.jsonl")
        self.assertEqual(events, [{
            "schema_version": 1, "event": "holdout-revealed",
            "config_sha256": report["config_sha256"], "holdout_task_ids": ["sample-quick"],
        }])

    def test_experiment_creation_preserves_family_journal_namespace(self) -> None:
        from golden_cases import CaseInputError
        from golden_runner import open_experiment

        empty_root = self.scratch / "empty-artifacts"
        empty_root.mkdir(mode=0o700)
        document = self.manifest()
        document.update(experiment_id="recorded-observation", experiment_family="ledger")
        document["variants"][0]["availability"] = "recorded"
        document["tasks"].append(self.task("quick", "pipeline", split="holdout"))
        self.assert_validation(document, runnable=True)
        experiment = self.make_report_fixture(document, [("sample-quick.A1.r1", 1, {})])
        self.assertTrue(self.reveal_report(experiment)["holdout_revealed"])
        journal = experiment.parent / "families" / "ledger.jsonl"
        self.assertTrue(journal.read_bytes())

        for root in (empty_root, experiment.parent):
            with self.subTest(artifact_root=root):
                before = self.experiment_snapshot(root)

                with self.assertRaises(CaseInputError) as failure:
                    with open_experiment(root / "families", create=True, source=ROOT):
                        pass

                self.assertEqual(failure.exception.reason, "family-journal-conflict")
                self.assertFalse((root / "families" / ".lock").exists())
                self.assertEqual(self.experiment_snapshot(root), before)

    @requires_pytest
    def test_run_marks_ledger_write_failure_technically_incomplete(self) -> None:
        self.live_checkout()
        directory = self.authorize_live(self.live_manifest())
        self.set_live_script(directory, script={"result": {"model_report": "test-model-1"}})
        deny_ledger_creation = """\
            original_open = os.open

            def checked_open(path, flags, *args, **kwargs):
                if Path(path).name == "ledger.jsonl" and flags & os.O_CREAT:
                    raise OSError("fixture ledger is full")
                return original_open(path, flags, *args, **kwargs)

            os.open = checked_open
        """

        result = self.inject_live_fault(deny_ledger_creation)

        output = self.recorded_result(result, 8, "run-incomplete")
        self.assertIn("fixture ledger is full", result.stderr)
        self.assertEqual(self.live_calls(), [])
        self.assertFalse((directory / "attempts").exists())
        self.assertFalse((directory / "ledger.jsonl").exists())
        self.assertEqual(output.get("outcome"), "technically-incomplete")
        self.assertEqual(output["steps"]["ledger"]["status"], "error")


    def boundary_adapter(self) -> None:
        executable = self.bin / "claude"
        ledger = self.bin / "adapter-invocations"
        ledger.touch()
        executable.write_text(
            f"#!/bin/sh\nprintf '%s\\n' invoked >> {shlex.quote(str(ledger))}\nexit 83\n",
            encoding="utf-8",
        )
        executable.chmod(0o755)
        temporary = self.scratch / "tmp"
        temporary.mkdir()
        path = os.pathsep.join((str(self.bin), os.environ.get("PATH", os.defpath)))
        self.environment.update(PATH=path, TMPDIR=str(temporary), XDG_CONFIG_HOME=str(self.scratch / "config"))
        self.assertEqual(shutil.which("claude", path=path), str(executable))
        self.addCleanup(self.assert_empty_adapter_ledger, ledger)

    def assert_empty_adapter_ledger(self, ledger: Path) -> None:
        self.assertEqual(ledger.read_bytes(), b"", "A command invoked the recording adapter")

    def boundary_check_arguments(self, case: str, workflow: str) -> list[str]:
        reference = self.scratch / f"reference-{case}-{workflow}"
        built = self.recorded_result(self.recorded_command(
            "build-reference", "--case", case, "--workflow", workflow, "--out", str(reference),
        ), 0)
        return ["check", "--case", case, "--workflow", workflow, "--workspace", built["workspace"],
                "--run-log", built["run_log"], "--out", str(self.scratch / f"checked-{case}-{workflow}")]

    def assert_boundary_reference_check(self, result: subprocess.CompletedProcess[str]) -> None:
        output = self.recorded_result(result, 3 if pytest is None else 0)
        self.assertEqual(output["steps"]["capture"]["status"], "passed")
        self.assertEqual(output["steps"]["extract"]["status"], "passed")
        if pytest is None:
            self.assertEqual(output["steps"]["assert"]["reason"], "pytest-unavailable")
            self.assertIn("pytest is unavailable", result.stderr)
        else:
            self.assertEqual(output["outcome"], "independently-accepted")
            self.assertEqual(output["steps"]["compare"], {"status": "passed", "reason": None})

    def test_unapproved_run_and_offline_commands_never_invoke_the_adapter(self) -> None:
        self.boundary_adapter()
        template = ROOT / "tests" / "golden" / "manifest-template.json"
        artifact_root = self.scratch / "refused-artifacts"
        disabled = self.scratch / "disabled.json"
        missing_approval = self.scratch / "missing-approval.json"
        missing = {**self.manifest(), "approval": "absent-record.json"}
        disabled_document = {**missing, "execution_enabled": False, "approval": "disabled-approval.json"}
        missing_approval.write_bytes(self.cases.canonical_json(missing))
        disabled.write_bytes(self.cases.canonical_json(disabled_document))
        (self.scratch / disabled_document["approval"]).write_bytes(
            self.cases.canonical_json(self.approval_record(disabled_document)),
        )

        for manifest, runnable in ((disabled, False), (missing_approval, True)):
            validation = self.recorded_result(self.recorded_command(
                "validate-manifest", "--manifest", str(manifest),
            ), 0)
            self.assertIs(validation["valid"], True)
            self.assertIs(validation["runnable"], runnable)
            self.assertEqual(validation["missing"], [])

        for refusal, manifest, reason in (
            ("absent manifest", None, "manifest-required"),
            ("disabled manifest", disabled, "execution-disabled"),
            ("absent approval file", missing_approval, "approval-missing"),
            ("shipped template", template, "execution-disabled"),
        ):
            with self.subTest(refusal=refusal):
                if manifest == template:
                    self.assertTrue(template.is_file(), "The safe manifest template has not been supplied")
                    validation = self.recorded_result(self.recorded_command(
                        "validate-manifest", "--manifest", str(template),
                    ), 0)
                    self.assertIs(validation["valid"], True)
                    self.assertIs(validation["runnable"], False)
                    self.assertEqual(validation["errors"], [])
                arguments = ["run", "--artifact-root", str(artifact_root)]
                if manifest is not None:
                    arguments.extend(("--manifest", str(manifest)))
                before = set(self.scratch.rglob("*"))
                self.recorded_result(self.recorded_command(*arguments), 4, reason)
                self.assertFalse(artifact_root.exists())
                self.assertEqual(set(self.scratch.rglob("*")), before, "Refusal created files or directories")

        self.assert_boundary_reference_check(self.recorded_command(*self.boundary_check_arguments("flat", "spec-run")))

        document = self.recorded_manifest()
        experiment = self.make_report_fixture(document, [("sample-flat.A1.r1", 1, {})])
        report = self.recorded_result(self.recorded_command("report", "--experiment", str(experiment)), 0)
        self.assertEqual(report["experiment_id"], document["experiment_id"])
        self.assertEqual(self.cases.read_json(Path(report["report_json"]))["experiment_id"], document["experiment_id"])
        self.assertTrue(Path(report["report_md"]).read_text(encoding="utf-8").strip())

        scenario = ROOT / "tests" / "golden" / "calculator-example.json"
        estimate = self.recorded_result(self.recorded_command("calculate", "--scenario", str(scenario)), 0)
        self.assertEqual(estimate["kind"], "hypothetical")
        self.assertEqual(estimate["diagnostics"], [])

        for name in ("validate-contracts.sh", "sync.sh"):
            with self.subTest(script=name):
                script = (ROOT / "scripts" / name).read_text(encoding="utf-8")
                self.assertNotIn("golden-eval.py", script)
                self.assertNotIn("run-golden.sh", script)

    def test_shipped_manifest_template_leaves_live_settings_unset(self) -> None:
        path = ROOT / "tests" / "golden" / "manifest-template.json"
        self.assertTrue(path.is_file(), "The safe manifest template has not been supplied")

        template = self.cases.read_json(path)
        example = self.manifest()

        self.assertEqual(set(template), set(example))
        self.assertEqual(template["schema_version"], 1)
        self.assertIs(template["execution_enabled"], False)
        for field in ("approval", "experiment_id", "experiment_family", "created", "owner", "analysis",
                      "quality", "baseline_variant"):
            with self.subTest(field=field):
                self.assertIsNone(template[field])
        self.assertIn(template["purpose"], (None, "regression"))
        for section in ("sources", "order", "cache", "limits", "evaluation", "data", "stop", "decision"):
            with self.subTest(section=section):
                self.assertEqual(template[section], dict.fromkeys(example[section]))
        self.assertEqual(template["environment"], {
            "isolation": dict.fromkeys(example["environment"]["isolation"]), "accepted_weaker_isolation": None,
        })
        self.assertTrue(template["tasks"])
        for task in template["tasks"]:
            self.assertEqual(task, dict.fromkeys(example["tasks"][0]))
        for rule in template["exclusion_rules"]:
            self.assertEqual(rule, dict.fromkeys(example["exclusion_rules"][0]))
        self.assertTrue(template["variants"])
        for variant in template["variants"]:
            self.assertEqual(set(variant), set(example["variants"][0]))
            self.assertIn(variant["availability"], (None, "unavailable"))
            self.assertEqual(variant["roles"], {role: {"model": None, "effort": None} for role in self.ROLES})
            self.assertEqual(variant["switches"], {"prompt_args": [], "env": {}, "overlay": None, "overlay_digest": None})
            for field in ("variant_id", "adapter", "permission_mode", "allowed_tools", "disallowed_tools",
                          "context_preparation", "verification", "retries", "escalation", "selection_rationale"):
                with self.subTest(field=field):
                    self.assertIsNone(variant[field])
            if variant["strategy_details"] is not None:
                self.assertTrue(all(value is None for value in variant["strategy_details"].values()))

    @requires_pytest
    def test_reference_checks_pass_in_an_unshared_network_namespace(self) -> None:
        unshare = shutil.which("unshare")
        true = shutil.which("true")
        unavailable = "unshare --user --net true is unavailable"
        if unshare is None or true is None:
            self.skipTest(unavailable)
        namespace = [unshare, "--user", "--net"]
        probe = self.cases.run_command([*namespace, true], cwd=self.scratch)
        if probe.returncode != 0:
            self.skipTest(unavailable)
        self.boundary_adapter()

        for case, workflows in WORKFLOWS.items():
            for workflow in workflows:
                with self.subTest(case=case, workflow=workflow):
                    arguments = self.boundary_check_arguments(case, workflow)
                    result = subprocess.run(
                        [*namespace, *self.approval_invocation(arguments)], cwd=self.scratch, env=self.environment,
                        capture_output=True, text=True, timeout=60, check=False,
                    )
                    self.assert_boundary_reference_check(result)


class GoldenNegativeCatalogTests(unittest.TestCase):
    def test_negative_catalog_names_one_row_for_every_corruption(self) -> None:
        semantic = GoldenReferenceTests.test_semantics_rejects_negative_catalog_cases_by_their_named_checks
        catalog = (
            ("N-01", "Implementation before test", (semantic,)),
            ("N-02", "Frozen test changed", (semantic,)),
            ("N-03", "Hidden failure despite matching projection", (
                GoldenReferenceTests.test_hidden_test_failure_rejects_a_matching_reference_projection,)),
            ("N-04", "Untracked Contract Check failure", (semantic,)),
            ("N-05", "File outside allowed paths", (semantic,)),
            ("N-06", "Wrong result type despite passing child tests", (
                GoldenReferenceTests.test_check_detects_critical_money_type_defect_when_open_tests_pass, semantic)),
            ("N-07", "Absent cost with a value", (
                GoldenManifestTests.test_live_attempt_rejects_invalid_usage_before_publishing,
                GoldenManifestTests.test_report_refuses_invalid_attempt_or_evaluation_without_changing_documents)),
            ("N-08", "Failed workspace copy, normalization, or ledger write", (
                GoldenReferenceTests.test_check_marks_workspace_copy_failure_technically_incomplete,
                GoldenReferenceTests.test_check_reports_normalization_error_for_conflicting_criterion_facts,
                GoldenManifestTests.test_run_reports_exit_eight_when_ledger_cannot_be_written,
                GoldenManifestTests.test_live_attempt_does_not_launch_if_reservation_cannot_sync,
                GoldenManifestTests.test_run_marks_ledger_write_failure_technically_incomplete)),
            ("N-09", "Corrupted update candidate offered for acceptance", (
                GoldenReferenceTests.test_check_update_records_a_rejected_projection_without_changing_expectations,
                GoldenReferenceTests.test_accept_expected_refuses_each_nonpassing_evidence_step)),
            ("N-10", "Pinned tests fail on the seed", (
                GoldenReferenceTests.test_final_hidden_launch_observes_published_assertions_from_seed_replay, semantic)),
            ("N-11", "False pre-TDD claim", (semantic,)),
            ("N-12", "Missing atomic test status", (semantic,)),
        )
        self.assertCountEqual([identifier for identifier, _, _ in catalog],
                              [f"N-{number:02}" for number in range(1, 13)])
        loader = unittest.TestLoader()
        for identifier, corruption, proofs in catalog:
            with self.subTest(corruption=corruption, row=identifier):
                self.assertTrue(proofs)
                for proof in proofs:
                    owner, name = proof.__qualname__.split(".")
                    test_class = globals()[owner]
                    self.assertIn(name, loader.getTestCaseNames(test_class))



class GoldenCalculatorTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.scenario = Path(temporary.name) / "scenario.json"

    @staticmethod
    def branch(
        identifier: str, probability: str | dict[str, str], acceptance: str | dict[str, str] = "1",
        **costs: str | dict[str, str],
    ) -> dict[str, Any]:
        return {
            "id": identifier, "probability": probability, "acceptance": acceptance,
            "costs": dict.fromkeys(("planning", "execution", "tools", "verification", "repair",
                                   "escalation"), "0") | costs,
        }

    def example(self, probability: str | dict[str, str] = "0.2") -> dict[str, Any]:
        return {
            "schema_version": 1, "kind": "hypothetical", "unit": "credits",
            "parameters": {"p": probability},
            "strategies": [
                {"id": "strong", "branches": [self.branch("direct", "1", execution="7")]},
                {"id": "cheap", "branches": [
                    self.branch("direct", {"complement": "p"}, execution="4"),
                    self.branch("repair", {"param": "p"}, execution="4", repair="5"),
                ]},
            ],
            "break_even": {"left": "strong", "right": "cheap", "parameter": "p"},
        }

    def calculate(self, scenario: Path | dict[str, Any]) -> subprocess.CompletedProcess[bytes]:
        if isinstance(scenario, dict):
            self.scenario.write_text(json.dumps(scenario), encoding="utf-8")
            scenario = self.scenario
        return subprocess.run(
            [sys.executable, "-I", str(ROOT / "scripts" / "golden-eval.py"),
             "calculate", "--scenario", str(scenario)],
            cwd=ROOT, capture_output=True, timeout=30, check=False,
        )

    def output(self, result: subprocess.CompletedProcess[bytes]) -> dict[str, Any]:
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertEqual(result.stderr, b"")
        output = json.loads(result.stdout)
        self.assertEqual(set(output), {
            "schema_version", "kind", "strategies", "break_even", "diagnostics",
        })
        self.assertEqual(output["schema_version"], 1)
        self.assertEqual(output["kind"], "hypothetical")
        self.assertEqual(output["diagnostics"], [])
        return output

    def invalid(self, scenario: Path | dict[str, Any]) -> str:
        result = self.calculate(scenario)
        diagnostic = result.stderr.decode()
        self.assertNotIn("invalid choice: 'calculate'", diagnostic)
        self.assertEqual(result.returncode, 2, diagnostic)
        self.assertTrue(diagnostic)
        self.assertIsInstance(json.loads(result.stdout), dict)
        return diagnostic

    def test_shipped_example_reports_exact_fixed_costs_and_break_even(self) -> None:
        example = ROOT / "tests" / "golden" / "calculator-example.json"
        self.output(self.calculate(example))
        scenario = json.loads(example.read_bytes())

        for probability, expected in (("0.2", "5"), ("0.6", "7"), ("0.8", "8")):
            with self.subTest(probability=probability):
                scenario["parameters"]["p"] = probability
                output = self.output(self.calculate(scenario))
                by_id = {strategy["id"]: strategy for strategy in output["strategies"]}
                self.assertEqual(by_id, {
                    "strong": {"id": "strong", "expected_cost": "7", "expected_acceptance": "1",
                               "expected_cost_per_accepted": "7", "range": None},
                    "cheap": {"id": "cheap", "expected_cost": expected, "expected_acceptance": "1",
                              "expected_cost_per_accepted": expected, "range": None},
                })
                self.assertEqual(output["break_even"], {
                    "parameter": "p", "value": "0.6", "status": "found",
                })

    def test_range_reports_corner_extrema_and_low_endpoint_as_point(self) -> None:
        scenario = self.example({"low": "0.2", "high": "0.8"})

        output = self.output(self.calculate(scenario))
        by_id = {strategy["id"]: strategy for strategy in output["strategies"]}
        self.assertEqual(by_id["cheap"], {
            "id": "cheap", "expected_cost": "5", "expected_acceptance": "1",
            "expected_cost_per_accepted": "5",
            "range": {"expected_cost": ["5", "8"], "expected_cost_per_accepted": ["5", "8"]},
        })
        self.assertEqual(by_id["strong"]["range"], {
            "expected_cost": ["7", "7"], "expected_cost_per_accepted": ["7", "7"],
        })
        self.assertEqual(output["break_even"], {
            "parameter": "p", "value": "0.6", "status": "found",
        })

    def test_multiple_ranges_keep_other_rates_at_lows_for_break_even(self) -> None:
        scenario = self.example({"low": "0", "high": "1"})
        scenario["parameters"]["price"] = {"low": "2", "high": "4"}
        scenario["strategies"][1]["branches"][1]["costs"]["execution"] = {"param": "price"}

        output = self.output(self.calculate(scenario))
        cheap = next(strategy for strategy in output["strategies"] if strategy["id"] == "cheap")
        self.assertEqual(cheap["range"], {
            "expected_cost": ["4", "9"], "expected_cost_per_accepted": ["4", "9"],
        })
        self.assertEqual(cheap["expected_cost"], "4")
        self.assertEqual(output["break_even"], {
            "parameter": "p", "value": "1", "status": "found",
        })

    def test_exact_cost_and_acceptance_report_reduced_ratios_or_null(self) -> None:
        scenario = {
            "schema_version": 1, "kind": "hypothetical", "unit": "credits",
            "parameters": {"a": {"low": "0", "high": "0.6"}, "p": {"low": "0", "high": "1"}},
            "strategies": [
                {"id": "exact", "branches": [
                    self.branch("first", "0.1", "1", planning="1", execution="2", tools="3",
                                verification="4", repair="5", escalation="6"),
                    self.branch("second", "0.2", "1"),
                    self.branch("third", "0.7", "0.6", execution="1"),
                ]},
                {"id": "uncertain", "branches": [
                    self.branch("direct", "1", {"param": "a"}, execution="2"),
                ]},
                {"id": "selective", "branches": [
                    self.branch("accepted", {"complement": "p"}, execution="2"),
                    self.branch("rejected", {"param": "p"}, "0", execution="3"),
                ]},
            ],
            "break_even": None,
        }

        output = self.output(self.calculate(scenario))
        by_id = {strategy["id"]: strategy for strategy in output["strategies"]}
        self.assertIsNone(output["break_even"])
        self.assertEqual(by_id["exact"], {
            "id": "exact", "expected_cost": "2.8", "expected_acceptance": "0.72",
            "expected_cost_per_accepted": "35/9",
            "range": {"expected_cost": ["2.8", "2.8"], "expected_cost_per_accepted": ["35/9", "35/9"]},
        })
        self.assertEqual(by_id["uncertain"], {
            "id": "uncertain", "expected_cost": "2", "expected_acceptance": "0",
            "expected_cost_per_accepted": None,
            "range": {"expected_cost": ["2", "2"], "expected_cost_per_accepted": None},
        })

        self.assertEqual(by_id["selective"], {
            "id": "selective", "expected_cost": "2", "expected_acceptance": "1",
            "expected_cost_per_accepted": "2",
            "range": {"expected_cost": ["2", "3"], "expected_cost_per_accepted": None},
        })

    def test_break_even_solves_a_cost_parameter_with_an_exact_fraction(self) -> None:
        price = {"param": "price"}
        scenario = {
            "schema_version": 1, "kind": "hypothetical", "unit": "credits",
            "parameters": {"price": "0.2"},
            "strategies": [
                {"id": "fixed", "branches": [self.branch("direct", "1", price, execution="1")]},
                {"id": "variable", "branches": [
                    self.branch("direct", "1", price, planning=price, execution=price, verification=price),
                ]},
            ],
            "break_even": {"left": "fixed", "right": "variable", "parameter": "price"},
        }

        output = self.output(self.calculate(scenario))
        self.assertEqual(output["break_even"], {
            "parameter": "price", "value": "1/3", "status": "found",
        })

    def test_break_even_distinguishes_singleton_crossings_and_constant_differences(self) -> None:
        for point, direct, repaired, status, value in (
            ("0.6", "4", "9", "found", "0.6"),
            ("0.2", "4", "9", "outside-domain", "0.6"),
            ("0.8", "7", "7", "identical", None),
            ("0.8", "4", "4", "none", None),
        ):
            with self.subTest(status=status):
                scenario = self.example({"low": point, "high": point})
                direct_branch, repaired_branch = scenario["strategies"][1]["branches"]
                direct_branch["costs"]["execution"] = direct
                repaired_branch["costs"].update(execution=repaired, repair="0")

                output = self.output(self.calculate(scenario))
                self.assertEqual(output["break_even"], {
                    "parameter": "p", "value": value, "status": status,
                })

    def test_break_even_checks_acceptance_at_both_actual_domain_ends(self) -> None:
        scenario = self.example("0")
        scenario["strategies"][1]["branches"][1]["acceptance"] = "0"

        output = self.output(self.calculate(scenario))
        self.assertEqual(output["break_even"], {
            "parameter": "p", "value": None, "status": "not-applicable",
        })

    def test_invalid_probability_sums_and_values_name_the_strategy(self) -> None:
        wrong_sum = self.example()
        wrong_sum["strategies"][1]["branches"][0]["probability"] = "0.7"
        invalid_range = self.example({"low": "0.2", "high": "1.1"})
        invalid_fixed_domain_end = self.example()
        invalid_fixed_domain_end["strategies"][1]["branches"][0]["probability"] = "0.8"
        for reason, scenario in (
            ("probabilities sum to 0.9", wrong_sum),
            ("a range endpoint is outside the probability domain", invalid_range),
            ("a fixed parameter has an invalid break-even domain endpoint", invalid_fixed_domain_end),
        ):
            with self.subTest(reason=reason):
                self.assertIn("cheap", self.invalid(scenario))

    def test_sixteen_ranges_include_singletons_and_seventeen_are_invalid(self) -> None:
        scenario = self.example({"low": "0.2", "high": "0.8"})
        scenario["parameters"].update({
            f"price{index}": {"low": "0", "high": "0"} for index in range(15)
        })

        output = self.output(self.calculate(scenario))
        self.assertEqual(output["break_even"], {
            "parameter": "p", "value": "0.6", "status": "found",
        })
        scenario["parameters"]["overhead"] = {"low": "1", "high": "1"}
        self.invalid(scenario)

    def test_mixed_parameter_roles_and_invalid_input_shapes_are_rejected(self) -> None:
        mixed_roles = self.example()
        mixed_roles["strategies"][1]["branches"][1]["costs"]["repair"] = {"param": "p"}
        missing_parameter = self.example()
        missing_parameter["strategies"][1]["branches"][1]["probability"] = {"param": "missing"}
        reversed_range = self.example({"low": "0.8", "high": "0.2"})
        invalid_kind = self.example()
        invalid_kind["kind"] = "observed"
        for label, scenario in (
            ("mixed roles", mixed_roles), ("missing parameter", missing_parameter),
            ("reversed range", reversed_range), ("invalid kind", invalid_kind),
        ):
            with self.subTest(input=label):
                self.invalid(scenario)

        example = json.dumps(self.example())
        for invalid_json in (
            example.replace('"schema_version": 1', '"schema_version": 1, "schema_version": 1'),
            example.replace('"p": "0.2"', '"p": 0.2'),
            example.replace('"p": "0.2"', '"p": NaN'),
        ):
            with self.subTest(document=invalid_json[:100]):
                self.scenario.write_text(invalid_json, encoding="utf-8")
                self.invalid(self.scenario)

    def test_repeated_calculations_produce_identical_output_bytes(self) -> None:
        scenario = self.example({"low": "0.2", "high": "0.8"})

        first = self.calculate(scenario)
        second = self.calculate(self.scenario)

        self.output(first)
        self.output(second)
        self.assertEqual(first.stdout, second.stdout)


class GoldenOperatingManualTests(unittest.TestCase):
    MANUAL = ROOT / "docs" / "GOLDEN-RUNS.md"

    def manual(self) -> str:
        self.assertTrue(self.MANUAL.is_file(), "The golden-run operating manual is missing")
        return self.MANUAL.read_text(encoding="utf-8")

    def test_promotion_verdicts_and_operating_manual_are_delivered_together(self) -> None:
        from io import StringIO

        verdict_methods = (
            "test_report_promotion_requires_strict_quality_and_cost_bounds",
            "test_report_promotion_hard_stops_precede_sealing_and_missing_evidence",
            "test_report_promotion_requires_sufficient_valid_paired_evidence",
            "test_report_promotion_only_compares_selected_candidate_on_uncontaminated_holdout",
        )
        verdict_suite = unittest.TestSuite(GoldenManifestTests(name) for name in verdict_methods)
        verdict_log = StringIO()
        verdict_result = unittest.TextTestRunner(stream=verdict_log, buffer=True).run(verdict_suite)
        self.assertEqual(verdict_result.testsRun, len(verdict_methods), verdict_log.getvalue())
        self.assertEqual(verdict_result.skipped, [], verdict_log.getvalue())
        self.assertTrue(verdict_result.wasSuccessful(), verdict_log.getvalue())

        with self.subTest(document="operating manual"):
            headings = re.findall(r"^#{2,6}[ \t]+(.+)$", self.manual(), re.MULTILINE)
            required = {
                "Purpose and outcome kinds",
                "Offline suite and pytest provisioning",
                "Case catalog",
                "Writing and validating a manifest",
                "Approval",
                "Release regression runs",
                "Comparison experiments and the promotion rule",
                "Isolation limits and weaker designs",
                "Cancellation and resume",
                "Human evaluation and disputes",
                "Reviewing candidates and accepting expectations",
                "Reports and their limits",
                "Calculator",
                "Data retention and export",
                "Rollback",
            }
            self.assertEqual(required - set(headings), set())

        for index, row in (
            ("docs/README.md", r"^\s*- .+\(GOLDEN-RUNS\.md\)"),
            ("scripts/README.md", r"^\|\s*`golden-eval\.py`\s*\|.*\(\.\./docs/GOLDEN-RUNS\.md\)"),
        ):
            with self.subTest(index=index):
                matches = [
                    line for line in (ROOT / index).read_text(encoding="utf-8").splitlines()
                    if self.MANUAL.name in line
                ]
                self.assertEqual(len(matches), 1, f"{index} must link the operating manual once")
                self.assertRegex(matches[0], row)

    def test_operating_manual_documents_pytest_provisioning_without_planning_ids(self) -> None:
        from golden_cases import PYTEST_PROVISIONING

        manual = self.manual()
        self.assertIn(f"pytest is unavailable. Provision it with {PYTEST_PROVISIONING}", manual)
        self.assertIn("python3 -I tests/golden-runs.py", manual)
        for outcome in ("deterministic regression", "golden run", "strategy evaluation"):
            with self.subTest(outcome=outcome):
                self.assertIn(outcome, manual.lower())
        self.assertNotRegex(
            manual,
            r"(?i)\.ai/|\b(?:T|REQ|AC|ADR)-\d+\b|"
            r"\b(?:task|spec(?:ification)?)[ -]+\d+\b|\b\d{3}-[a-z]+(?:-[a-z]+)*\.md\b",
        )

    def test_operating_manual_examples_use_valid_command_syntax(self) -> None:
        import runpy

        manual = self.manual()
        parse = runpy.run_path(str(ROOT / "scripts" / "golden-eval.py"))["_arguments"]
        shell_blocks = re.findall(r"^```(?:sh|bash|shell)[ \t]*\n(.*?)^```[ \t]*$", manual, re.MULTILINE | re.DOTALL)
        prefix = "python3 -I scripts/golden-eval.py "
        examples = [
            line.strip().removeprefix(prefix)
            for block in shell_blocks
            for line in block.replace("\\\n", " ").splitlines()
            if line.strip().startswith(prefix)
        ]
        self.assertEqual(len(examples), manual.count(prefix), "Put full invocations in shell code blocks")
        commands = set()
        options = set()
        for example in examples:
            with self.subTest(example=example):
                arguments = shlex.split(example)
                try:
                    parsed = parse(arguments)
                except (ValueError, SystemExit) as error:
                    self.fail(f"The command parser rejected {example!r}: {error}")
                commands.add(parsed.command)
                options.update(argument.partition("=")[0] for argument in arguments if argument.startswith("--"))

        self.assertEqual(commands, {
            "build-reference", "check", "accept-expected", "validate-manifest", "approve",
            "run", "import-recorded", "attach-usage", "evaluate", "report", "calculate",
        })
        documented_options = set(re.findall(r"(?<![\w-])--[a-z][a-z0-9-]*", manual))
        self.assertEqual(documented_options - options, set(), "Every named option needs a valid invocation example")


def main() -> int:
    result = unittest.main(exit=False).result
    if pytest is None:
        from golden_cases import PYTEST_PROVISIONING

        print(f"pytest is unavailable. Provision it with {PYTEST_PROVISIONING}", file=sys.stderr)
        return 3
    return int(not result.wasSuccessful())


if __name__ == "__main__":
    sys.exit(main())
