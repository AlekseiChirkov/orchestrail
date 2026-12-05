"""Enumerate the runtime test identities each host-dependent skip site guards.

Loads each source without running its tests (bytecode writing disabled) and resolves
guard specifications to the test identities unittest would run:
  ("method", Class, name)  - a test method defined on Class, in every loaded class inheriting it
  ("setup", Class)         - every test of Class and its subclasses (setUp or class decorator)
  ("caller", function)     - every test method whose body calls the named helper
Usage: python3 -B enumerate_guards.py <repo root> <output json>
"""
from __future__ import annotations

import ast
import importlib.util
import json
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2])


def load(path: str, name: str, argv: list[str] | None = None):
    sys.argv = argv or [str(ROOT / path)]
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def classes_of(module) -> list[type]:
    return [value for value in vars(module).values()
            if isinstance(value, type) and issubclass(value, unittest.TestCase)]


def tests_of(cls: type) -> list[str]:
    return list(unittest.defaultTestLoader.getTestCaseNames(cls))


def callers(path: str, function: str) -> list[tuple[str, str]]:
    tree = ast.parse((ROOT / path).read_text(encoding="utf-8"))
    found = []
    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue
        for item in node.body:
            if isinstance(item, ast.FunctionDef):
                for call in ast.walk(item):
                    if isinstance(call, ast.Call):
                        callee = call.func
                        name = callee.attr if isinstance(callee, ast.Attribute) else getattr(callee, "id", None)
                        if name == function:
                            found.append((node.name, item.name))
                            break
    return found


def resolve(module, specs) -> list[str]:
    classes = classes_of(module)
    identities: list[str] = []
    for spec in specs:
        if spec[0] == "caller":
            expanded = [("method", c, m) for c, m in callers(spec[1], spec[2])]
        else:
            expanded = [spec]
        for kind, *rest in expanded:
            if kind == "method":
                owner, method = rest
                function = vars(getattr(module, owner))[method]
                for cls in classes:
                    if method in tests_of(cls) and getattr(cls, method) is function:
                        identities.append(f"{cls.__qualname__}.{method}")
            elif kind == "setup":
                base = getattr(module, rest[0])
                for cls in classes:
                    if issubclass(cls, base):
                        identities.extend(f"{cls.__qualname__}.{name}" for name in tests_of(cls))
    return sorted(set(identities))


result: dict = {"identities": {}, "groups": {}}

AUDIT = "scripts/check-audit-instructions.py"
audit = load(AUDIT, "audit_suite")
result["identities"]["audit-instructions-suite"] = {
    "effective-user-root": resolve(audit, [
        ("setup", "UnreadableRootTests"),
        ("method", "VerifyMigrationSpecificationTests",
         "test_unreadable_or_undecodable_migration_specification_is_spec09_unavailable"),
        ("method", "RenderWriteTests",
         "test_render_write_into_a_directory_without_write_permission_leaves_no_file"),
        ("method", "AdapterFileLookupTests",
         "test_adapter_file_below_an_unsearchable_templates_directory_refuses_the_root"),
        ("method", "ReaderWalkTests",
         "test_unreadable_directory_that_cannot_hold_a_reader_does_not_refuse_the_root"),
    ]),
    "locale-c-utf8": resolve(audit, [
        ("method", "VerifyOutputBoundaryTreeTests",
         "test_report_path_with_a_byte_that_is_not_utf8_is_escaped_in_every_locale"),
        ("method", "RenderCommandTests", "test_region_is_utf8_in_every_locale_and_equals_the_written_region"),
    ]),
    "locale-en-us-utf8": resolve(audit, [
        ("method", "VerifyOutputBoundaryTreeTests",
         "test_report_path_with_a_byte_that_is_not_utf8_is_escaped_in_every_locale"),
        ("method", "RenderCommandTests", "test_region_is_utf8_in_every_locale_and_equals_the_written_region"),
    ]),
    "require_git": callers(AUDIT, "require_git"),
    "require_git_below": callers(AUDIT, "require_git_below"),
    "git-overlong-attribute-filter": resolve(audit, [
        ("method", "GitIsolationResidualTests",
         "test_overlong_information_attribute_line_runs_its_filter_on_a_git_without_limits")]),
    "dev-null-character-device": resolve(audit, [
        ("method", "GitMetadataReadTests", "test_link_to_a_device_node_is_never_opened")]),
    "dev-full-present": resolve(audit, [
        ("method", "OutputFailureTests", "test_full_device_as_standard_output_exits_two_with_one_error_line")]),
}
for name, spec in (("git-2-41-or-later", (2, 41)), ("git-2-45-or-later", (2, 45))):
    methods = []
    tree = ast.parse((ROOT / AUDIT).read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, ast.FunctionDef):
                    for call in ast.walk(item):
                        if (isinstance(call, ast.Call) and getattr(call.func, "id", None) == "require_git"
                                and ast.literal_eval(call.args[1]) == spec):
                            methods.append(("setup", node.name) if item.name == "setUp"
                                           else ("method", node.name, item.name))
    result["identities"]["audit-instructions-suite"][name] = resolve(audit, methods)
for name, spec in (("git-before-2-41", (2, 41, 0)), ("git-before-2-31", (2, 31, 0))):
    methods = []
    tree = ast.parse((ROOT / AUDIT).read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, ast.FunctionDef):
                    for call in ast.walk(item):
                        if (isinstance(call, ast.Call) and getattr(call.func, "id", None) == "require_git_below"
                                and ast.literal_eval(call.args[1]) == spec):
                            methods.append(("method", node.name, item.name))
    result["identities"]["audit-instructions-suite"][name] = resolve(audit, methods)
del result["identities"]["audit-instructions-suite"]["require_git"]
del result["identities"]["audit-instructions-suite"]["require_git_below"]

capture = load("scripts/check-capture-output.py", "capture_suite")
result["identities"]["capture-output"] = {
    "effective-user-root": resolve(capture, [("method", "RefusalTests", "test_read_only_common_directory_refuses")]),
    "unnamed-temporary-files": resolve(capture, [
        ("method", "RetrievalTests", "test_reader_killed_after_opening_its_response_leaves_no_store_entry")]),
}

pack = load("scripts/check-context-pack.py", "pack_suite")
result["identities"]["context-pack"] = {
    "effective-user-root": resolve(pack, [
        ("method", "StablePackTests", "test_unreadable_source_is_unknown_and_build_is_refused"),
        ("method", "StableBoundaryRegressionTests", "test_readable_sources_in_search_only_directory_remain_fresh"),
    ]),
    "search-only-directory-semantics": resolve(pack, [
        ("method", "StableBoundaryRegressionTests", "test_readable_sources_in_search_only_directory_remain_fresh"),
    ]),
}

lint = load("scripts/check-lint-instructions.py", "lint_suite")
result["identities"]["lint-instructions-suite"] = {
    "temporary-filesystem-case-insensitive": resolve(lint, [
        ("method", "InstructionMetadataTests", "test_reports_casefolded_installed_workflow_names")]),
}

golden = load("tests/golden-runs.py", "golden_suite")
owner = next(cls.__qualname__ for cls in classes_of(golden)
             if "test_reference_checks_pass_in_an_unshared_network_namespace" in vars(cls))
result["identities"]["golden-runs"] = {
    "unshare-user-network-namespace": resolve(golden, [
        ("method", owner, "test_reference_checks_pass_in_an_unshared_network_namespace")]),
}

# Validator groups: counts of guarded tests, generated cases counted individually.
state = load("tests/state-tool.py", "state_suite")
root_state = resolve(state, [
    ("method", "ValidateStructureTests", "test_unreadable_state_file_exits_7_io_error_for_get_and_validate"),
    ("method", "WritePathSafetyTests", "test_unwritable_task_directory_exits_7_with_the_file_unchanged"),
    ("setup", "UnwritableStateFileTests"),
])
result["groups"]["test_state_tool_acceptance"] = {"effective-user-root": root_state}

authority = load("tests/usage-authority-permit.py", "usage_authority_permit")
race = load("tests/usage-publication-run-race.py", "usage_publication_run_race")
close = load("tests/usage-publication-close-nonblocking.py", "usage_publication_close")
late = load("tests/usage-publication-late-import.py", "usage_publication_late")
ed = []
for module, cls in ((authority, "AuthorityPermitTests"), (race, "PublicationRunRaceTests"),
                    (close, "CloseDuringPublicationTests"), (late, "LateImportTests")):
    ed.extend(f"{module.__name__}:{name}" for name in resolve(module, [("setup", cls)]))
result["groups"]["test_usage_publication_acceptance"] = {"ed25519-verifier": ed}
result["groups"]["test_usage_report_acceptance"] = {
    "ed25519-verifier": ["usage-analyze-cli-evidence:test_optional_ed25519_authority"]}

OUT.write_text(json.dumps(result, indent=1, sort_keys=True), encoding="utf-8")
for section, units in result.items():
    for unit, conditions in units.items():
        for condition, items in conditions.items():
            print(section, unit, condition, len(items))
