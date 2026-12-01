#!/usr/bin/env python3
"""Offline tests for the golden-run cases and evaluator."""

import ast
import hashlib
from importlib.util import find_spec
import json
import re
import shlex
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from textwrap import dedent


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


def main() -> int:
    result = unittest.main(exit=False).result
    if pytest is None:
        from golden_cases import PYTEST_PROVISIONING

        print(f"pytest is unavailable. Provision it with {PYTEST_PROVISIONING}", file=sys.stderr)
        return 3
    return int(not result.wasSuccessful())


if __name__ == "__main__":
    sys.exit(main())
