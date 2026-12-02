#!/usr/bin/env python3
"""Exercise instruction loading contracts against disposable source trees."""

from pathlib import Path
import runpy
import tempfile
import unittest


SOURCE = Path(__file__).resolve().parents[1]
ENGINE = SOURCE / "scripts/measure-context.py"
CITATION = "Load the sources in `loads:` per `contract-loads → ## Runtime resolution`."
RUNTIME_LINES = (
    "Runtime resolution: load every mandatory entry before the Guard; after the Guard, evaluate each conditional entry and load it when its condition is true or unknown; apply the same to the declaration of every loaded rule.",
    "Unknown condition: load the target.",
    "Name resolution: rules/<stem>.md is rule-<stem>, rules/reference/<stem>.md is ref-<stem>, principles/<stem>.md is principle-<stem>.",
    'Missing or unreadable declaration: load in full every top-level rule and every principle, then report "loads: fallback-full — <reason>".',
    'Unavailable mandatory target: **stop**: "Required instruction <name> is unavailable. Deploy with scripts/sync.sh and re-run."',
    "Standalone or fresh worker: load the complete mandatory closure yourself; a parent's report or receipt is not loaded content.",
    "Child in the same session: reuse an already loaded source only while its content is in context and unchanged.",
    'Load report: after resolution, report "Loaded: <names>; conditions: <condition_id>=true|false|unknown".',
    "Sections: an entry with sections loads its whole skill; the named sections are the part this workflow must apply.",
)
FEATURE_LINES = (
    "Condition feature task.flow: `full` | `quick`",
    "Condition feature leaf.type: `leaf` | `composite`",
    "Condition feature leaf.atomic-tests: status values for `atomic-tests` | `absent`",
    "Condition feature leaf.atomic-execution: status values for atomic-execution / atomic-validation | `absent`",
    "Condition feature invocation.mode: `standalone` | `child`",
    "Condition feature run.orchestrator: `none` | `pipeline` | `spec-run`",
    "Condition feature flag.characterize: `yes` | `no`",
)
LOADS = (
    "loads:\n"
    "  schema_version: 1\n"
    "  mandatory:\n"
    "    - path: rules/contract-target.md\n"
    '      sections: ["## Policy"]\n'
    "  conditional:\n"
    "    - condition_id: detailed\n"
    '      condition: "task.flow == full and leaf.type != composite"\n'
    "      path: principles/quality.md\n"
    "      on_unknown: load\n"
)


def workflow(loads: str = LOADS, citation: str = CITATION) -> str:
    """Keep scalar metadata on both sides of the extension block."""
    return (
        "---\ndescription: Validate instruction loading\nphase: entry\n"
        + loads + 'step: "-"\n---\nInvocation: `/demo`\n' + citation + "\n"
    )


def runtime_rule() -> str:
    return (
        "---\ndescription: Resolve declared instruction sources\nload: always\n---\n"
        "## Schema\nDeclare mandatory and conditional sources.\n\n## Condition features\n"
        + "\n".join(FEATURE_LINES) + "\n\n## Runtime resolution\n"
        + "\n".join(RUNTIME_LINES) + "\n"
    )


class DeclarationFixture(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.write("rules/contract-loads.md", runtime_rule())
        self.write("rules/contract-target.md", "---\ndescription: Apply policy\nload: on-demand\n---\n## Policy\nApply policy.\n")
        self.write("rules/reference/alpha.md", "---\ndescription: Explain policy\n---\n## Why\nRationale.\n")
        self.write("principles/quality.md", "# Quality\nCheck the result.\n")
        self.write("rules/contract-phases.md", (
            "---\ndescription: Declare lifecycle status\nload: on-demand\n---\n"
            "## Canonical Status Formats\n"
            "Status values for atomic-execution / atomic-validation: `not-started` | `in-progress` | `complete` | `blocked` | `skipped` | `failed`.\n"
            "Status values for `atomic-tests`: `not-started` | `red` | `pinned` | `green` | `n-a` | `failed`.\n"
        ))
        self.write("workflows/demo.md", workflow())

    def write(self, relative: str, contents: str) -> None:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents, encoding="utf-8")

    def public_validator(self, name: str):
        # Assert the missing public contract without a collection/import failure.
        namespace = runpy.run_path(str(ENGINE)) if ENGINE.is_file() else {}
        validator = namespace.get(name)
        self.assertTrue(callable(validator), f"Missing shared validation API: {name}")
        return validator

    def assert_findings(self, findings: list[dict], codes: list[str], relative: str) -> None:
        self.assertEqual([item["code"] for item in findings], codes, findings)
        for item in findings:
            self.assertEqual(set(item), {"code", "path", "line", "detail"})
            self.assertEqual(item["path"], relative)
            self.assertTrue(item["line"] is None or type(item["line"]) is int)
            self.assertIsInstance(item["detail"], str)
            self.assertTrue(item["detail"].strip())

    def validate(self, relative: str = "workflows/demo.md") -> list[dict]:
        return self.public_validator("validate_load_declaration")(self.root, relative)


class LoadDeclarationTests(DeclarationFixture):
    def test_valid_declaration_ignores_surrounding_scalar_metadata(self) -> None:
        self.assert_findings(self.validate(), [], "workflows/demo.md")

    def test_empty_mandatory_and_absent_conditional_are_valid(self) -> None:
        self.write("workflows/demo.md", workflow("loads:\n  schema_version: 1\n  mandatory: []\n"))
        self.assert_findings(self.validate(), [], "workflows/demo.md")

    def test_optional_rule_declaration_can_be_absent(self) -> None:
        self.assert_findings(self.validate("rules/contract-target.md"), [], "rules/contract-target.md")

    def test_reference_path_and_repeated_target_regions_are_valid(self) -> None:
        loads = LOADS.replace("principles/quality.md", "rules/contract-target.md")
        loads = loads.replace("  conditional:\n", "    - path: rules/reference/alpha.md\n  conditional:\n")
        self.write("workflows/demo.md", workflow(loads))
        self.assert_findings(self.validate(), [], "workflows/demo.md")

    def test_principle_declaration_is_forbidden(self) -> None:
        self.write("principles/quality.md", "---\n" + LOADS + "---\n# Quality\n")
        self.assert_findings(self.validate("principles/quality.md"), ["loads-not-allowed"], "principles/quality.md")

    def test_symlink_to_workflow_is_outside_load_namespace(self) -> None:
        target = self.root / "rules/contract-target.md"
        target.unlink()
        target.symlink_to("../workflows/demo.md")
        self.assert_findings(self.validate(), ["symlink-escape"], "workflows/demo.md")

    def test_condition_vocabulary_comes_from_canonical_status_anchor(self) -> None:
        path = self.root / "rules/contract-phases.md"
        path.write_text(path.read_text().replace("`pinned`", "`approved`"), encoding="utf-8")
        loads = LOADS.replace("task.flow == full and leaf.type != composite", "leaf.atomic-tests == approved")
        self.write("workflows/demo.md", workflow(loads))
        self.assert_findings(self.validate(), [], "workflows/demo.md")
        self.write("workflows/demo.md", workflow(loads.replace("approved", "pinned")))
        self.assert_findings(self.validate(), ["condition-value-unknown"], "workflows/demo.md")

    def test_every_registered_feature_accepts_its_values(self) -> None:
        assignments = {
            "task.flow": ("full", "quick"), "leaf.type": ("leaf", "composite"),
            "leaf.atomic-tests": ("not-started", "red", "pinned", "green", "n-a", "failed", "absent"),
            "leaf.atomic-execution": ("not-started", "in-progress", "complete", "blocked", "skipped", "failed", "absent"),
            "invocation.mode": ("standalone", "child"), "run.orchestrator": ("none", "pipeline", "spec-run"),
            "flag.characterize": ("yes", "no"),
        }
        validator = self.public_validator("validate_load_declaration")
        for feature, values in assignments.items():
            for value in values:
                with self.subTest(feature=feature, value=value):
                    loads = LOADS.replace("task.flow == full and leaf.type != composite", f"{feature} == {value}")
                    self.write("workflows/demo.md", workflow(loads))
                    self.assert_findings(validator(self.root, "workflows/demo.md"), [], "workflows/demo.md")

    def test_condition_registry_rejects_external_vocabulary_symlink(self) -> None:
        engine = runpy.run_path(str(ENGINE))
        registry = engine["condition_registry"](self.root)
        self.assertEqual(registry["leaf.atomic-tests"],
                         {"not-started", "red", "pinned", "green", "n-a", "failed", "absent"})
        vocabulary = self.root / "rules/contract-phases.md"
        with tempfile.TemporaryDirectory() as directory:
            outside = Path(directory) / "contract-phases.md"
            outside.write_bytes(vocabulary.read_bytes())
            vocabulary.unlink()
            vocabulary.symlink_to(outside)

            with self.assertRaises(engine["LoadError"]) as rejected:
                engine["condition_registry"](self.root)

            self.assertEqual(rejected.exception.code, "symlink-escape")

    def test_condition_registry_rejects_cross_namespace_vocabulary_symlinks(self) -> None:
        engine = runpy.run_path(str(ENGINE))
        vocabulary = self.root / "rules/contract-phases.md"
        contents = vocabulary.read_bytes()
        for relative in ("workflows/demo.md", "rules/reference/status.md", "principles/status.md"):
            with self.subTest(target=relative):
                target = self.root / relative
                target.write_bytes(contents)
                vocabulary.unlink()
                vocabulary.symlink_to(target)

                with self.assertRaises(engine["LoadError"]) as rejected:
                    engine["condition_registry"](self.root)

                self.assertEqual(rejected.exception.code, "vocabulary-anchor-invalid")

    def test_condition_registry_counts_top_level_alias_owner_once(self) -> None:
        engine = runpy.run_path(str(ENGINE))
        expected = engine["condition_registry"](self.root)
        alias = self.root / "rules/contract-status-alias.md"
        alias.symlink_to("contract-phases.md")

        self.assert_findings(self.validate(), [], "workflows/demo.md")
        self.assertEqual(engine["condition_registry"](self.root), expected)


DECLARATION_DEFECTS = {
    "no_front_matter": (CITATION + "\n", "loads-missing"),
    "no_loads": (workflow(""), "loads-missing"),
    "unsupported_schema": (workflow(LOADS.replace("schema_version: 1", "schema_version: 2")), "schema-version-unsupported"),
    "unknown_key": (workflow(LOADS.replace("  mandatory:", "  extra: value\n  mandatory:")), "unknown-key"),
    "duplicate_key": (workflow(LOADS.replace("  schema_version: 1", "  schema_version: 1\n  schema_version: 1")), "duplicate-key"),
    "missing_on_unknown": (workflow(LOADS.replace("      on_unknown: load\n", "")), "required-key-missing"),
    "tab_indentation": (workflow(LOADS.replace("  schema_version", "\tschema_version")), "yaml-subset-invalid"),
    "single_quoted_scalar": (workflow(LOADS.replace("path: rules/contract-target.md", "path: 'rules/contract-target.md'")), "yaml-subset-invalid"),
    "inline_loads_list": (workflow(LOADS.replace("loads:\n", "loads: []\n")), "yaml-subset-invalid"),
    "absolute_path": (workflow(LOADS.replace("rules/contract-target.md", "/rules/contract-target.md")), "invalid-path"),
    "parent_path": (workflow(LOADS.replace("rules/contract-target.md", "rules/../contract-target.md")), "invalid-path"),
    "workflow_path": (workflow(LOADS.replace("rules/contract-target.md", "workflows/demo.md")), "invalid-path"),
    "missing_target": (workflow(LOADS.replace("rules/contract-target.md", "rules/contract-missing.md")), "target-missing"),
    "empty_sections": (workflow(LOADS.replace('["## Policy"]', "[]")), "sections-empty"),
    "unsupported_operator": (workflow(LOADS.replace("task.flow == full", "task.flow > full")), "condition-invalid"),
    "unknown_feature": (workflow(LOADS.replace("task.flow", "task.unknown")), "condition-feature-unknown"),
    "unknown_value": (workflow(LOADS.replace("task.flow == full", "task.flow == other")), "condition-value-unknown"),
    "duplicate_condition_id": (workflow(LOADS + LOADS.split("  conditional:\n")[1]), "condition-id-duplicate"),
    "unknown_skip": (workflow(LOADS.replace("on_unknown: load", "on_unknown: skip")), "on-unknown-invalid"),
    "missing_citation": (workflow(citation="Apply the declaration."), "loads-not-cited"),
    "missing_mandatory": (workflow("loads:\n  schema_version: 1\n"), "required-key-missing"),
    "missing_schema": (workflow(LOADS.replace("  schema_version: 1\n", "")), "schema-version-unsupported"),
    "comment": (workflow(LOADS.replace("schema_version: 1", "schema_version: 1 # comment")), "yaml-subset-invalid"),
    "json_trailing_text": (workflow(LOADS.replace('"## Policy"]', '"## Policy"] trailing')), "yaml-subset-invalid"),
    "condition_double_space": (workflow(LOADS.replace("task.flow ==", "task.flow  ==")), "condition-invalid"),
    "condition_disjunction": (workflow(LOADS.replace(" and ", " or ")), "condition-invalid"),
    "duplicate_item_key": (workflow(LOADS.replace("      on_unknown: load", "      on_unknown: load\n      on_unknown: load")), "duplicate-key"),
}


def declaration_defect_test(contents: str, code: str):
    def test(self: LoadDeclarationTests) -> None:
        self.write("workflows/demo.md", contents)
        self.assert_findings(self.validate(), [code], "workflows/demo.md")
    return test


for label, (contents, code) in DECLARATION_DEFECTS.items():
    setattr(LoadDeclarationTests, f"test_rejects_{label}", declaration_defect_test(contents, code))


class RuntimeContractTests(DeclarationFixture):
    def test_delivered_runtime_contract_has_exact_required_lines(self) -> None:
        path = SOURCE / "rules/contract-loads.md"
        self.assertTrue(path.is_file(), "Missing required runtime contract: rules/contract-loads.md")
        text = path.read_text(encoding="utf-8")
        self.assertIn("\nload: always\n", text.split("---", 2)[1])
        self.assertIn("\n## Runtime resolution\n", text)
        section = text.split("\n## Runtime resolution\n", 1)[1].split("\n## ", 1)[0]
        self.assertTrue(set(RUNTIME_LINES).issubset(section.splitlines()))

    def test_exact_runtime_contract_is_valid(self) -> None:
        findings = self.public_validator("validate_runtime_contract")(self.root)
        self.assert_findings(findings, [], "rules/contract-loads.md")

    def test_runtime_rule_must_be_always_loaded(self) -> None:
        self.write("rules/contract-loads.md", runtime_rule().replace("load: always", "load: on-demand"))
        findings = self.public_validator("validate_runtime_contract")(self.root)
        self.assert_findings(findings, ["loads-contract-anchor-invalid"], "rules/contract-loads.md")

    def test_runtime_anchors_outside_resolution_section_do_not_count(self) -> None:
        self.write("rules/contract-loads.md", runtime_rule().replace("## Runtime resolution", "## Other\n"))
        findings = self.public_validator("validate_runtime_contract")(self.root)
        self.assert_findings(findings, ["loads-contract-anchor-invalid"], "rules/contract-loads.md")


def runtime_line_test(line: str):
    def test(self: RuntimeContractTests) -> None:
        self.write("rules/contract-loads.md", runtime_rule().replace(line, line + " Changed."))
        findings = self.public_validator("validate_runtime_contract")(self.root)
        self.assert_findings(findings, ["loads-contract-anchor-invalid"], "rules/contract-loads.md")
    return test


for number, line in enumerate(RUNTIME_LINES, 1):
    setattr(RuntimeContractTests, f"test_runtime_line_{number}_must_match_verbatim", runtime_line_test(line))


if __name__ == "__main__":
    unittest.main(verbosity=2)
