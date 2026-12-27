#!/usr/bin/env python3
"""Exercise instruction loading contracts against disposable source trees."""

from pathlib import Path
import runpy
import sys
import tempfile
import unittest


SOURCE = Path(__file__).resolve().parents[1]
TOOLS = runpy.run_path(str(SOURCE / "scripts/fixture_interpreters.py"))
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
    "Condition feature run.orchestrator: `none` | `spec-run`",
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
            "invocation.mode": ("standalone", "child"), "run.orchestrator": ("none", "spec-run"),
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

    def test_condition_registry_rejects_the_retired_orchestrator(self) -> None:
        retired = LOADS.replace("task.flow == full and leaf.type != composite", "run.orchestrator == pipeline")
        self.write("workflows/demo.md", workflow(retired))
        self.assert_findings(self.validate(), ["condition-value-unknown"], "workflows/demo.md")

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


# Public command fixtures keep their expected records independent of the engine.
import copy
import hashlib
import json
import os
import subprocess


LAUNCHER = SOURCE / "scripts/measure-context.sh"
REPORT_FORMS = {
    "RED": "Boundary | Task | Outcome | Mode | Test level | Acceptance criteria | Tests | Command | Expected | Observed | Test commit | Findings | Blockers | Decisions needed | Evidence | Next",
    "GREEN": "Boundary | Task | Outcome | Changes | Frozen tests | Acceptance criteria | Checks | Uncovered criteria | Findings | Blockers | Decisions needed | Evidence | Next",
    "Check": "Boundary | Task | Outcome | Scope | Inputs | Acceptance criteria | Checks | Verified obligations | Unverified obligations | Findings | Verdict | Blockers | Decisions needed | Evidence | Next",
    "Completion": "Boundary | Task | Outcome | Last verified revision | Completed obligations | Remaining limitations | Branch | Pull request | Findings | Blockers | Decisions needed | Evidence | Next",
}
REPORT_SHARED = (
    "Report values: none | unknown — <reason> | not applicable — <reason>",
    "Never elide in a report: deltas, branch instructions, errors, acceptance evidence.",
    "Delta block: a fenced code block with info string delta, complete and unabridged; reject one that is unterminated, has a line that is only ... or …, or contains [truncated] or [omitted].",
    "Evidence reference: EVIDENCE <path> | <scope> | sha256:<64 lowercase hex> | format:<name>@<version>",
    "Evidence formats: text@1",
    "Unverified evidence: a reference that fails verification is unavailable evidence, never a pass; reload the original or re-run the check.",
    'Verify with: bash "$ORCHESTRAIL_HOME/scripts/measure-context.sh" evidence verify "<reference line>" --work <WORK_DIR> --task <task directory>',
    "Unavailable verifier: if the command cannot run or exits with any status other than 0, the evidence is unavailable.",
)
BOUNDARY_FORMS = {
    "atomic-execution-tests": "RED", "atomic-execution-implement": "GREEN",
    "atomic-validation-check": "Check", "atomic-validation-close": "Completion",
}
COUNT_KEYS = {f"{kind}_{unit}" for kind in (
    "always_on", "mandatory", "selected", "conditional", "upper_bound"
) for unit in ("words", "bytes")}
MEASUREMENT_KEYS = {
    "schema_version", "counter_version", "engine_sha256", "workflow_id",
    "source_revision", "source_dirty", "deployed_manifest_digest",
    "deployed_manifest_revision", "inputs_digest", "features", "complete",
    "findings", "cycles", "results",
}


def load_block(mandatory: tuple = (), conditional: tuple = ()) -> str:
    text = "loads:\n  schema_version: 1\n  mandatory:" + ("\n" if mandatory else " []\n")
    for path, sections in mandatory:
        text += f"    - path: {path}\n"
        if sections is not None:
            text += "      sections: " + json.dumps(sections, ensure_ascii=False) + "\n"
    if conditional:
        text += "  conditional:\n"
        for identifier, condition, path, sections in conditional:
            text += f"    - condition_id: {identifier}\n      condition: {json.dumps(condition)}\n      path: {path}\n"
            if sections is not None:
                text += "      sections: " + json.dumps(sections, ensure_ascii=False) + "\n"
            text += "      on_unknown: load\n"
    return text


def report_rule() -> str:
    text = "---\ndescription: Report complete evidence\nload: on-demand\n---\n"
    for boundary, fields in REPORT_FORMS.items():
        text += f"## {boundary} report\nReport fields — {boundary}: {fields}\n"
    return text + "## Consuming reports\n" + "\n".join(REPORT_SHARED) + "\n"


def sized_text(text: str, words: int) -> str:
    remaining = words - len(text.split())
    if remaining < 0:
        raise ValueError(f"Fixture has {len(text.split())} words, exceeding requested {words}.")
    return text + ("word " * remaining).rstrip() + ("\n" if remaining else "")


class LauncherFixture(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.root = self.directory / "source"
        self.root.mkdir()
        self.write("rules/contract-loads.md", runtime_rule())
        self.write("rules/contract-phases.md", (
            "---\ndescription: Declare lifecycle status\nload: on-demand\n---\n"
            "## Canonical Status Formats\n"
            "Status values for atomic-execution / atomic-validation: `not-started` | `in-progress` | `complete` | `blocked` | `skipped` | `failed`.\n"
            "Status values for `atomic-tests`: `not-started` | `red` | `pinned` | `green` | `n-a` | `failed`.\n"
        ))
        self.write("rules/contract-reports.md", report_rule())
        for identifier, boundary in BOUNDARY_FORMS.items():
            entries = [("rules/contract-reports.md", [f"## {boundary} report", "## Consuming reports"])]
            if boundary == "RED":
                entries.append(("rules/contract-phases.md", None))
            self.write_workflow(identifier, tuple(entries), body=(
                f"Apply `contract-reports → ## {boundary} report`.\n"
                "Apply `contract-reports → ## Consuming reports`.\n"
            ))
        self.write_workflow("spec-run", (("rules/contract-reports.md", ["## Consuming reports"]),),
                            body="Apply `contract-reports → ## Consuming reports`.\n")
        self.write("harness/claude/deploy.env", (
            "skills_dir=$HOME/.claude/skills\nalways_on_path=$HOME/.claude/CLAUDE.md\n"
            "project_skills_link_dir=.claude/skills\n"
        ))
        self.write("harness/claude/always-on.md", "Load `contract-loads` at session start.\n\nhooks: no\n")
        self.write("harness/claude/capabilities.md", "hooks: no\n")
        (self.root / "principles").mkdir()

    def write(self, relative: str, contents: str | bytes) -> None:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(contents.encode("utf-8") if isinstance(contents, str) else contents)

    def append(self, relative: str, text: str) -> None:
        path = self.root / relative
        self.write(relative, path.read_bytes() + text.encode("utf-8"))

    def write_workflow(self, identifier: str, mandatory: tuple = (), conditional: tuple = (),
                       body: str = "") -> None:
        self.write(f"workflows/{identifier}.md", workflow(load_block(mandatory, conditional)) + body)

    def write_rule(self, identifier: str, mandatory: tuple = (), conditional: tuple = (),
                   body: str = "## Policy\nApply policy.\n", load: str = "on-demand") -> None:
        declaration = load_block(mandatory, conditional) if mandatory or conditional else ""
        self.write(f"rules/{identifier}.md", (
            f"---\ndescription: Apply policy\nload: {load}\n{declaration}---\n{body}"
        ))

    def cli(self, *args: str, expected: int = 0, root: bool = True,
            environment: dict | None = None) -> subprocess.CompletedProcess:
        env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        env.update(PATH=TOOLS["RESTRICTED_PATH"], LC_ALL="C.UTF-8", PYTHONDONTWRITEBYTECODE="1",
                   HOME=str(self.directory / "home"), XDG_CONFIG_HOME=str(self.directory / "config"),
                   XDG_STATE_HOME=str(self.directory / "state"))
        if environment:
            env.update(environment)
        arguments = ["bash", str(LAUNCHER), *args]
        if root:
            arguments.extend(("--root", str(self.root)))
        try:
            result = subprocess.run(arguments, cwd=self.directory, env=env, capture_output=True,
                                    text=True, timeout=10, check=False)
        except subprocess.TimeoutExpired as error:
            self.fail(f"Read-only public command timed out, possibly reading an off-root FIFO: {error.cmd}")
        self.assertNotEqual(result.returncode, 127, "Public measure-context.sh launcher is not implemented.")
        self.assertEqual(result.returncode, expected, result.stderr + result.stdout)
        if root and expected in (0, 1):
            self.assertIn(f"root: {self.root.resolve()}\n", result.stderr)
        return result

    def document(self, *args: str, expected: int = 0, root: bool = True) -> dict:
        result = self.cli(*args, "--format", "json", expected=expected, root=root)
        try:
            document = json.loads(result.stdout)
        except ValueError:
            self.fail(f"Public command did not print one JSON document: {result.stdout!r}")
        self.assertIsInstance(document, dict)
        return document

    def check_codes(self, expected: list[str], path: str | None = None) -> dict:
        document = self.document("check", expected=int(bool(expected)))
        self.assertEqual(document["passed"], not expected)
        self.assertEqual(sorted(f["code"] for f in document["findings"]), sorted(expected), document)
        for finding in document["findings"]:
            self.assertEqual(set(finding), {"code", "path", "line", "detail"})
            self.assertTrue(finding["line"] is None or type(finding["line"]) is int)
            self.assertTrue(isinstance(finding["detail"], str) and finding["detail"].strip())
            if path is not None:
                self.assertEqual(finding["path"], path)
        return document

    def measure(self, identifier: str = "spec-run", *args: str, expected: int = 0) -> dict:
        return self.document("measure", "--workflow", identifier, *args, expected=expected)

    def file_record(self, document: dict, path: str, harness: str = "claude") -> dict:
        result = next(row for row in document["results"] if row["harness"] == harness)
        matches = [row for row in result["files"] if row["path"] == path]
        self.assertEqual(len(matches), 1, result)
        return matches[0]

    def assert_incomplete(self, document: dict, codes: list[str]) -> None:
        self.assertFalse(document["complete"])
        self.assertEqual(sorted(f["code"] for f in document["findings"]), sorted(codes), document)
        for result in document["results"]:
            for key in COUNT_KEYS:
                self.assertIsNone(result[key], key)


class GraphMeasurementTests(LauncherFixture):
    def test_embedded_capabilities_count_once(self) -> None:
        declaration = "word " * 500 + "\n"
        self.write("harness/claude/capabilities.md", declaration)
        self.append("harness/claude/always-on.md", declaration)
        expected = sum(len((self.root / path).read_text().split()) for path in
                       ("rules/contract-loads.md", "harness/claude/always-on.md"))
        self.assertEqual(self.check_codes([])["harnesses"][0]["always_on_words"], expected)

    def test_minimal_root_has_exact_check_schema_and_no_findings(self) -> None:
        document = self.check_codes([])
        self.assertEqual(set(document), {"schema_version", "counter_version", "source_revision",
                         "inputs_digest", "passed", "findings", "rules", "harnesses"})
        self.assertEqual(document["schema_version"], 1)
        self.assertEqual(document["counter_version"], 1)
        self.assertIsNone(document["source_revision"])
        self.assertRegex(document["inputs_digest"], r"^[0-9a-f]{64}$")
        self.assertEqual(document["rules"], [
            {"path": path, "load": mode, "words": len((self.root / path).read_text().split())}
            for path, mode in (("rules/contract-loads.md", "always"),
                               ("rules/contract-phases.md", "on-demand"),
                               ("rules/contract-reports.md", "on-demand"))
        ])
        self.assertEqual(document["harnesses"], [{"harness": "claude", "always_on_words":
            sum(len((self.root / path).read_text().split()) for path in (
                "rules/contract-loads.md", "harness/claude/always-on.md"))}])

    def test_overlapping_regions_duplicate_paths_and_features_count_whole_files_once(self) -> None:
        self.write_rule("x", load="always")
        self.append("harness/claude/always-on.md", "Load `x` for verification.\n")
        self.write("rules/a.md", sized_text("---\ndescription: Apply policy\nload: on-demand\n---\n## Policy\n", 40))
        self.write("rules/b.md", sized_text("---\ndescription: Apply policy\nload: on-demand\n---\n## X\n### Y\nNested.\n## Z\n", 50))
        self.write("rules/reference/c.md", sized_text("---\ndescription: Explain policy\n---\n## Rationale\n", 25))
        self.write_workflow("w", (("rules/a.md", None), ("rules/b.md", ["## X", "## X → ### Y"]),
                                  ("rules/a.md", None)), (
            ("quick", "task.flow == quick", "rules/b.md", ["## Z"]),
            ("composite", "leaf.type == composite", "rules/reference/c.md", None),
        ))
        # The complete declaration cannot fit in the illustrative 30-word workflow.
        workflow_words = len((self.root / "workflows/w.md").read_text().split())
        self.assertEqual(workflow_words, 70)
        always_paths = {"rules/contract-loads.md", "rules/x.md", "harness/claude/always-on.md"}
        always_words = sum(len((self.root / path).read_text().split()) for path in always_paths)
        self.assertEqual(always_words, 245)
        mandatory_paths = always_paths | {"workflows/w.md", "rules/a.md", "rules/b.md"}
        for feature, selected_extra, reason in ((None, 25, "conditional-unknown"),
                ("leaf.type=leaf", 0, "conditional-false"),
                ("leaf.type=composite", 25, "conditional-true")):
            with self.subTest(feature=feature):
                arguments = () if feature is None else ("--feature", feature)
                document = self.measure("w", "--harness", "claude", *arguments)
                self.assertEqual(set(document), MEASUREMENT_KEYS)
                self.assertEqual(document["schema_version"], 1)
                self.assertEqual(document["counter_version"], 1)
                self.assertEqual(document["workflow_id"], "w")
                self.assertEqual(document["engine_sha256"], hashlib.sha256(ENGINE.read_bytes()).hexdigest())
                self.assertIsNone(document["source_revision"])
                self.assertIsNone(document["source_dirty"])
                self.assertIsNone(document["deployed_manifest_digest"])
                self.assertIsNone(document["deployed_manifest_revision"])
                self.assertEqual(document["features"], {} if feature is None else {"leaf.type": feature.split("=")[1]})
                self.assertTrue(document["complete"])
                self.assertEqual(document["findings"], [])
                self.assertEqual(document["cycles"], [])
                self.assertEqual(len(document["results"]), 1)
                result = document["results"][0]
                self.assertEqual(set(result), COUNT_KEYS | {"harness", "files"})
                self.assertEqual(result["always_on_words"], always_words)
                self.assertEqual(result["mandatory_words"], always_words + workflow_words + 90)
                self.assertEqual(result["upper_bound_words"], always_words + workflow_words + 115)
                self.assertEqual(result["conditional_words"], 25)
                self.assertEqual(result["selected_words"], always_words + workflow_words + 90 + selected_extra)
                for name, paths in (("always_on", always_paths), ("mandatory", mandatory_paths),
                        ("upper_bound", mandatory_paths | {"rules/reference/c.md"}),
                        ("selected", mandatory_paths | ({"rules/reference/c.md"} if selected_extra else set()))):
                    self.assertEqual(result[f"{name}_bytes"], sum(len((self.root / p).read_bytes()) for p in paths))
                self.assertEqual(result["conditional_bytes"], len((self.root / "rules/reference/c.md").read_bytes()))
                self.assertEqual([row["path"] for row in result["files"]], sorted(mandatory_paths | {"rules/reference/c.md"}))
                for row in result["files"]:
                    self.assertEqual(set(row), {"path", "sha256", "bytes", "words", "reasons"})
                    content = (self.root / row["path"]).read_bytes()
                    self.assertEqual((row["sha256"], row["bytes"], row["words"]),
                                     (hashlib.sha256(content).hexdigest(), len(content), len(content.decode().split())))
                    for cause in row["reasons"]:
                        self.assertEqual(set(cause), {"kind", "from", "condition_id", "backing_lines"})
                self.assertEqual([r["kind"] for r in self.file_record(document, "rules/b.md")["reasons"]],
                                 ["mandatory", "conditional-unknown"])
                self.assertEqual(self.file_record(document, "rules/reference/c.md")["reasons"], [{
                    "kind": reason, "from": "workflows/w.md", "condition_id": "composite", "backing_lines": [],
                }])

    def test_conjunction_with_unknown_is_selected_but_false_term_excludes_branch(self) -> None:
        self.write_rule("conditional")
        self.write_workflow("w", conditional=(("composite", "task.flow == full and leaf.type == composite",
                                               "rules/conditional.md", None),))
        for feature, reason, included in (("task.flow=full", "conditional-unknown", True),
                                         ("task.flow=quick", "conditional-false", False)):
            with self.subTest(feature=feature):
                document = self.measure("w", "--feature", feature)
                target = self.file_record(document, "rules/conditional.md")
                self.assertEqual(target["reasons"][0]["kind"], reason)
                result = document["results"][0]
                self.assertEqual(result["selected_words"], result["mandatory_words"] + (target["words"] if included else 0))

    def test_always_on_declarations_expand_mandatory_and_conditional_closures(self) -> None:
        self.write_rule("always", (("rules/base.md", None),),
                        (("quick", "task.flow == quick", "rules/optional.md", None),), load="always")
        self.write_rule("base")
        self.write_rule("optional", (("rules/descendant.md", None),))
        self.write_rule("descendant")
        self.append("harness/claude/always-on.md", "Load `always`.\n")
        for feature, included in (("task.flow=full", False), ("task.flow=quick", True)):
            with self.subTest(feature=feature):
                document = self.measure("spec-run", "--feature", feature)
                result = document["results"][0]
                base = self.file_record(document, "rules/base.md")
                self.assertIn("mandatory", [reason["kind"] for reason in base["reasons"]])
                extra = sum(self.file_record(document, path)["words"] for path in
                            ("rules/optional.md", "rules/descendant.md"))
                self.assertEqual(result["conditional_words"], extra)
                self.assertEqual(result["selected_words"], result["mandatory_words"] + (extra if included else 0))

    def test_selected_rule_section_applies_its_whole_declaration(self) -> None:
        self.write_rule("parent", (("rules/child.md", None),), body="## A\nFirst.\n## B\nOther.\n")
        self.write_rule("child")
        self.write_workflow("w", (("rules/parent.md", ["## A"]),))
        document = self.measure("w")
        self.assertEqual(self.file_record(document, "rules/child.md")["reasons"], [{
            "kind": "mandatory", "from": "rules/parent.md", "condition_id": None, "backing_lines": [],
        }])

    def test_unconditional_reach_promotes_descendants_of_conditional_reach(self) -> None:
        self.write_rule("child", (("rules/grandchild.md", None),))
        self.write_rule("grandchild")
        self.write_rule("parent", (("rules/child.md", None),))
        self.write_workflow("w", (("rules/child.md", None),),
                            (("quick", "task.flow == quick", "rules/parent.md", None),))
        document = self.measure("w", "--feature", "task.flow=full")
        result = document["results"][0]
        self.assertEqual(result["conditional_words"], self.file_record(document, "rules/parent.md")["words"])
        self.assertEqual(result["selected_words"], result["mandatory_words"])
        self.assertIn("mandatory", [reason["kind"] for reason in self.file_record(document, "rules/grandchild.md")["reasons"]])

    def test_diamond_counts_shared_target_once(self) -> None:
        self.write_rule("a", (("rules/c.md", None),))
        self.write_rule("b", (("rules/c.md", None),))
        self.write_rule("c")
        self.write_workflow("w", (("rules/a.md", None), ("rules/b.md", None)))
        document = self.measure("w")
        result = document["results"][0]
        self.assertEqual(document["cycles"], [])
        self.assertEqual(result["mandatory_words"], sum(file["words"] for file in result["files"]))
        self.assertEqual({reason["from"] for reason in self.file_record(document, "rules/c.md")["reasons"]},
                         {"rules/a.md", "rules/b.md"})

    def test_cycle_and_self_loop_have_exact_paths_and_null_counts(self) -> None:
        for self_loop in (False, True):
            with self.subTest(self_loop=self_loop):
                self.write_rule("a", (("rules/a.md" if self_loop else "rules/b.md", None),))
                if not self_loop:
                    self.write_rule("b", (("rules/a.md", None),))
                self.write_workflow("w", (("rules/a.md", None),))
                document = self.measure("w", expected=1)
                self.assert_incomplete(document, ["cycle"])
                self.assertEqual(document["cycles"], [["rules/a.md", "rules/a.md"]] if self_loop else
                                 [["rules/a.md", "rules/b.md", "rules/a.md"]])

    def test_cycle_traversal_continues_in_declaration_order(self) -> None:
        self.write_rule("a", (("rules/c.md", None), ("rules/b.md", None)))
        self.write_rule("b", (("rules/a.md", None),))
        self.write_rule("c", (("rules/a.md", None),))
        self.write_workflow("w", (("rules/a.md", None),))
        document = self.measure("w", expected=1)
        self.assert_incomplete(document, ["cycle", "cycle"])
        self.assertEqual(document["cycles"], [["rules/a.md", "rules/c.md", "rules/a.md"],
                                             ["rules/a.md", "rules/b.md", "rules/a.md"]])

    def test_unselected_missing_conditional_target_still_nulls_all_counts(self) -> None:
        self.write_workflow("w", conditional=(("quick", "task.flow == quick", "rules/missing.md", None),))
        self.assert_incomplete(self.measure("w", "--feature", "task.flow=full", expected=1), ["target-missing"])

    def test_measure_excludes_unrelated_and_check_only_defects(self) -> None:
        self.write("workflows/unrelated.md", b"\xff")
        self.write_rule("orphan", body="word " * 701)
        self.write("rules/reference/orphan.md", "**stop**\n")
        self.write_workflow("w")
        path = self.root / "workflows/w.md"
        path.write_text(path.read_text().replace(CITATION, ""), encoding="utf-8")
        document = self.measure("w")
        self.assertTrue(document["complete"])
        self.assertEqual(document["findings"], [])

    def test_harness_filter_and_sorted_default_results(self) -> None:
        self.write("harness/codex/capabilities.md", "hooks: no\n")
        self.write("harness/codex/always-on.md", "Load `contract-loads` at session start.\nAdditional words.\n")
        self.assertEqual([r["harness"] for r in self.measure()["results"]], ["claude", "codex"])
        self.assertEqual([r["harness"] for r in self.measure("spec-run", "--harness", "codex")["results"]], ["codex"])

    def test_textual_commands_supply_exact_backing_lines(self) -> None:
        self.write_rule("target")
        self.write_workflow("w", (("rules/target.md", None),), body=(
            "Load `target`.\n```text\nLoad `target`.\n```\nRead `rule-target`.\n"
        ))
        lines = (self.root / "workflows/w.md").read_text().splitlines()
        expected = [lines.index("Load `target`.") + 1, lines.index("Read `rule-target`.") + 1]
        document = self.measure("w")
        self.assertEqual(self.file_record(document, "rules/target.md")["reasons"], [{
            "kind": "mandatory", "from": "workflows/w.md", "condition_id": None, "backing_lines": expected,
        }])

    def test_crlf_nested_sections_ignore_fences_and_stop_at_sibling(self) -> None:
        text = "---\ndescription: Select regions\nload: on-demand\n---\n## A\nFirst.\n### B\nNested.\n```text\n## A\n```\n## C\nOther.\n## D\nOne.\n## D\nTwo.\n"
        self.write("rules/regions.md", text.replace("\n", "\r\n"))
        for selector, code in (("## A", None), ("## A → ### B", None),
                               ("## D", "section-ambiguous"), ("## E", "section-missing"),
                               ("## A → ## C", "section-missing")):
            with self.subTest(selector=selector):
                self.write_workflow("w", (("rules/regions.md", [selector]),))
                document = self.measure("w", expected=int(code is not None))
                if code:
                    self.assert_incomplete(document, [code])
                else:
                    self.assertEqual(self.file_record(document, "rules/regions.md")["bytes"],
                                     len(text.replace("\n", "\r\n").encode()))

    def test_utf8_words_and_raw_bytes_include_front_matter_and_fences(self) -> None:
        content = "---\ndescription: Unicode policy\nload: on-demand\n---\n## Résumé\nα\u00a0β\u2003γ\n~~~\ncode words\n~~~\n"
        self.write("rules/unicode.md", content)
        self.write_workflow("w", (("rules/unicode.md", None),))
        row = self.file_record(self.measure("w"), "rules/unicode.md")
        self.assertEqual(row["words"], 16)
        self.assertEqual(row["bytes"], len(content.encode("utf-8")))

    def test_manifest_digest_binds_exact_supplied_bytes_and_supported_revision_fields(self) -> None:
        manifest = self.directory / "manifest.json"
        for contents, revision in ((b'{"source_revision":"revision"}\n', "revision"),
                                   (b'{"source":{"commit":"revision"}}', "revision"),
                                   (b'[]', None), (b'{}', None)):
            with self.subTest(contents=contents):
                manifest.write_bytes(contents)
                document = self.measure("spec-run", "--deployed-manifest", str(manifest))
                self.assertEqual(document["deployed_manifest_digest"], hashlib.sha256(contents).hexdigest())
                self.assertEqual(document["deployed_manifest_revision"], revision)

    def test_inputs_digest_changes_when_any_scanned_source_changes(self) -> None:
        self.write("principles/unreached.md", "# Quality\nOriginal.\n")
        before = self.measure()
        self.write("principles/unreached.md", "# Quality\nModified.\n")
        after = self.measure()
        self.assertNotEqual(before["inputs_digest"], after["inputs_digest"])
        self.assertEqual(before["results"], after["results"])

    def test_false_parent_branch_does_not_activate_true_descendant_condition(self) -> None:
        self.write_rule("parent", conditional=(("leaf", "leaf.type == leaf", "rules/child.md", None),))
        self.write_rule("child")
        self.write_workflow("w", conditional=(("quick", "task.flow == quick", "rules/parent.md", None),))
        document = self.measure("w", "--feature", "task.flow=full", "--feature", "leaf.type=leaf")
        result = document["results"][0]
        self.assertEqual(result["selected_words"], result["mandatory_words"])
        self.assertEqual(result["conditional_words"], sum(self.file_record(document, path)["words"]
                         for path in ("rules/parent.md", "rules/child.md")))

    def test_multiple_conditional_paths_select_their_shared_descendants_once(self) -> None:
        self.write_rule("a", (("rules/shared.md", None),))
        self.write_rule("b", (("rules/shared.md", None),))
        self.write_rule("shared")
        self.write_workflow("w", conditional=(
            ("quick", "task.flow == quick", "rules/a.md", None),
            ("leaf", "leaf.type == leaf", "rules/b.md", None),
        ))
        document = self.measure("w", "--feature", "task.flow=full", "--feature", "leaf.type=leaf")
        result = document["results"][0]
        selected = sum(self.file_record(document, path)["words"] for path in ("rules/b.md", "rules/shared.md"))
        self.assertEqual(result["selected_words"], result["mandatory_words"] + selected)
        self.assertEqual(result["upper_bound_words"], result["selected_words"] + self.file_record(document, "rules/a.md")["words"])

    def test_unrelated_cycle_does_not_invalidate_selected_workflow(self) -> None:
        self.write_rule("unrelated", (("rules/unrelated.md", None),))
        document = self.measure()
        self.assertTrue(document["complete"])
        self.assertEqual(document["cycles"], [])
        self.assertEqual(document["findings"], [])


class SourceCheckTests(LauncherFixture):
    def test_exact_rule_and_always_on_size_boundaries(self) -> None:
        self.write("rules/small.md", sized_text("---\ndescription: Apply policy\nload: on-demand\n---\n", 700))
        self.write("rules/large.md", sized_text("---\ndescription: Apply policy\nload: on-demand\n---\n", 701))
        self.write_workflow("sizing", (("rules/small.md", None), ("rules/large.md", None)))
        existing = sum(len((self.root / path).read_text().split()) for path in (
            "rules/contract-loads.md", "harness/claude/always-on.md"))
        for number in range(9):
            self.append("harness/claude/always-on.md", f"Load `budget-{number}`.\n")
        remaining = 6000 - existing - 18
        for number in range(9):
            words = min(650, remaining - (8 - number) * 10)
            self.write(f"rules/budget-{number}.md", sized_text(
                "---\ndescription: Apply policy\nload: always\n---\n", words))
            remaining -= words
        self.assertEqual(remaining, 0)
        document = self.check_codes(["rule-size-exceeded"], "rules/large.md")
        self.assertEqual(document["harnesses"], [{"harness": "claude", "always_on_words": 6000}])
        self.append("rules/budget-0.md", "extra\n")
        document = self.check_codes(["rule-size-exceeded", "always-on-size-exceeded"])
        self.assertEqual(document["harnesses"], [{"harness": "claude", "always_on_words": 6001}])
        self.assertEqual(len([f for f in document["findings"] if f["code"] == "always-on-size-exceeded"]), 1)

    def test_all_report_anchors_must_match_verbatim_in_their_sections(self) -> None:
        for boundary, fields in REPORT_FORMS.items():
            with self.subTest(boundary=boundary):
                line = f"Report fields — {boundary}: {fields}"
                self.write("rules/contract-reports.md", report_rule().replace(line, line + " Changed."))
                self.check_codes(["report-form-anchor-invalid"], "rules/contract-reports.md")
        for line in REPORT_SHARED:
            with self.subTest(anchor=line.split(":", 1)[0]):
                self.write("rules/contract-reports.md", report_rule().replace(line, line + " Changed."))
                self.check_codes(["report-form-anchor-invalid"], "rules/contract-reports.md")

    def test_report_anchor_moved_to_another_form_is_invalid(self) -> None:
        delta = REPORT_SHARED[2]
        moved = report_rule().replace(delta + "\n", "").replace("## RED report\n", "## RED report\n" + delta + "\n")
        self.write("rules/contract-reports.md", moved)
        self.check_codes(["report-form-anchor-invalid"], "rules/contract-reports.md")

    def test_report_anchors_inside_fences_do_not_satisfy_the_contract(self) -> None:
        line = REPORT_SHARED[5]
        self.write("rules/contract-reports.md", report_rule().replace(line, "```text\n" + line + "\n```"))
        self.check_codes(["report-form-anchor-invalid"], "rules/contract-reports.md")

    def test_each_boundary_requires_both_form_and_consuming_regions(self) -> None:
        for identifier, boundary in BOUNDARY_FORMS.items():
            original = (self.root / f"workflows/{identifier}.md").read_bytes()
            for omitted in (f"## {boundary} report", "## Consuming reports"):
                with self.subTest(workflow=identifier, omitted=omitted):
                    sections = [s for s in (f"## {boundary} report", "## Consuming reports") if s != omitted]
                    entries = [("rules/contract-reports.md", sections)]
                    if boundary == "RED":
                        entries.append(("rules/contract-phases.md", None))
                    self.write_workflow(identifier, tuple(entries), body=(
                        f"Apply `contract-reports → ## {boundary} report`.\n"
                        "Apply `contract-reports → ## Consuming reports`.\n"
                    ))
                    self.check_codes(["report-form-missing"], f"workflows/{identifier}.md")
            self.write(f"workflows/{identifier}.md", original)

    def test_mandatory_whole_file_and_separate_region_entries_cover_reports(self) -> None:
        for entries in ((("rules/contract-reports.md", None),),
                        (("rules/contract-reports.md", ["## Check report"]),
                         ("rules/contract-reports.md", ["## Consuming reports"]))):
            with self.subTest(entries=entries):
                self.write_workflow("atomic-validation-check", entries,
                                    body="Apply `contract-reports → ## Check report`.\n")
                self.check_codes([])

    def test_conditional_region_does_not_inherit_mandatory_file_coverage(self) -> None:
        self.write_workflow("atomic-validation-check", (("rules/contract-reports.md", ["## Check report"]),),
                            (("quick", "task.flow == quick", "rules/contract-reports.md", ["## Consuming reports"]),),
                            body="Apply `contract-reports → ## Check report`.\n")
        self.check_codes(["report-form-missing"], "workflows/atomic-validation-check.md")

    def test_conditionally_reached_rule_does_not_promote_its_mandatory_report_regions(self) -> None:
        self.write_rule("reports", (("rules/contract-reports.md", ["## Consuming reports"]),))
        self.write_workflow("atomic-validation-check", (("rules/contract-reports.md", ["## Check report"]),),
                            (("quick", "task.flow == quick", "rules/reports.md", None),),
                            body="Apply `contract-reports → ## Check report`.\n")
        self.check_codes(["report-form-missing"], "workflows/atomic-validation-check.md")

    def test_rule_reached_mandatorily_and_conditionally_retains_mandatory_report_coverage(self) -> None:
        self.write_rule("reports", (("rules/contract-reports.md", ["## Check report", "## Consuming reports"]),))
        self.write_workflow("atomic-validation-check", (("rules/reports.md", ["## Policy"]),),
                            (("quick", "task.flow == quick", "rules/reports.md", None),),
                            body="Apply `contract-reports → ## Check report`.\n")
        self.check_codes([])

    def test_report_form_body_citations_are_required_for_boundaries_and_consumer(self) -> None:
        for identifier, heading in tuple((key, f"## {value} report") for key, value in BOUNDARY_FORMS.items()) + (
                ("spec-run", "## Consuming reports"),):
            with self.subTest(workflow=identifier):
                path = f"workflows/{identifier}.md"
                original = (self.root / path).read_text()
                self.write(path, original.replace(f"`contract-reports → {heading}`", "the report form"))
                self.check_codes(["report-form-not-cited"], path)
                self.write(path, original)

    def test_workflow_and_rule_undeclared_loads_report_exact_source_lines(self) -> None:
        self.write_rule("reader", body="## Policy\nRead `ref-y` for examples.\n")
        self.write("rules/reference/y.md", "---\ndescription: Explain policy\n---\n## Examples\nAn example.\n")
        self.write_workflow("w", (("rules/reader.md", None),), body="Load the `contract-phases` rule.\n")
        document = self.check_codes(["textual-load-undeclared", "textual-load-undeclared"])
        self.assertEqual([(item["path"], item["line"]) for item in document["findings"]], [
            ("rules/reader.md", 6), ("workflows/w.md", 12),
        ])
        self.write_rule("reader", (("rules/reference/y.md", None),), body="## Policy\nRead `ref-y` for examples.\n")
        self.write_workflow("w", (("rules/reader.md", None), ("rules/contract-phases.md", None)),
                            body="Load the `contract-phases` rule.\n")
        self.check_codes([])

    def test_project_paths_fenced_examples_and_always_loaded_citation_need_no_declaration(self) -> None:
        self.write_rule("reader", body=(
            "## Policy\n`principles/coding.md` must be loaded.\n"
            "Read `task/description.md`.\n~~~text\nLoad the `contract-phases` rule.\n~~~\n"
            "```text\nRead `contract-phases`.\n```\n"
        ))
        self.write_workflow("w", (("rules/reader.md", None),))
        self.check_codes([])

    def test_reference_names_nested_paths_collision_and_orphan_are_distinct(self) -> None:
        cases = (("rules/reference/Alpha_1.md", "reference-name-invalid"),
                 ("rules/reference/Beta.md", "reference-name-invalid"),
                 ("rules/reference/sub/x.md", "reference-name-invalid"),
                 ("rules/reference/orphan.md", "reference-orphan"))
        for path, code in cases:
            with self.subTest(path=path):
                self.write(path, "---\ndescription: Explain policy\n---\n## Examples\nExample.\n")
                if "Beta" in path:
                    self.write("rules/reference/beta.md", "---\ndescription: Explain policy\n---\nExample.\n")
                    self.append("workflows/spec-run.md", "See `ref-beta`.\n")
                if code != "reference-orphan":
                    self.append("workflows/spec-run.md", f"See `{path}`.\n")
                self.check_codes([code], path)
                (self.root / path).unlink()
        self.write_workflow("ref-tool")
        self.check_codes(["ref-skill-collision"], "workflows/ref-tool.md")

    def test_on_demand_rule_outside_every_upper_bound_is_unreachable(self) -> None:
        self.write_rule("unreachable")
        self.check_codes(["rule-unreachable"], "rules/unreachable.md")

    def test_rule_reached_only_by_a_conditional_edge_is_not_unreachable(self) -> None:
        self.write_rule("conditional")
        self.write_workflow("w", conditional=(("quick", "task.flow == quick", "rules/conditional.md", None),))
        self.check_codes([])

    def test_always_rule_must_be_named_and_on_demand_name_is_not_always_reachable(self) -> None:
        self.write_rule("unnamed", load="always")
        self.check_codes(["always-on-rule-not-named"], "rules/unnamed.md")
        (self.root / "rules/unnamed.md").unlink()
        self.append("harness/claude/always-on.md", "Load `contract-phases`.\n")
        self.check_codes(["always-on-load-unreachable"], "harness/claude/always-on.md")

    def test_always_on_mandatory_closure_satisfies_textual_load_coverage(self) -> None:
        self.write_rule("always", (("rules/target.md", None),), load="always")
        self.write_rule("target")
        self.append("harness/claude/always-on.md", "Load `always` and `target`.\n")
        self.write_workflow("w", body="Read `target`.\n")
        self.check_codes([])

    def test_ambiguous_rule_and_principle_names_fail_with_exact_location(self) -> None:
        self.write_rule("code-quality")
        self.write("principles/code-quality.md", "# Quality\nCheck work.\n")
        self.write_workflow("w", (("rules/code-quality.md", None),), body="Load `code-quality`.\n")
        self.check_codes(["instruction-source-ambiguous"], "workflows/w.md")

    def test_harness_with_capabilities_requires_always_on_source(self) -> None:
        self.write("harness/codex/capabilities.md", "hooks: no\n")
        self.check_codes(["harness-always-on-missing"])

    def test_rule_requires_valid_load_mode(self) -> None:
        self.write("rules/mode.md", "---\ndescription: Apply policy\n---\n## Policy\nApply it.\n")
        self.write_workflow("w", (("rules/mode.md", None),))
        self.check_codes(["rule-load-mode-invalid"], "rules/mode.md")

    def test_invalid_utf8_and_all_four_control_separators_are_findings(self) -> None:
        for content, code in ((b"\xff", "invalid-utf8"),) + tuple(
                (workflow(load_block()).encode() + bytes([value]), "control-character")
                for value in range(0x1C, 0x20)):
            with self.subTest(content=content[-1:]):
                self.write("workflows/bad.md", content)
                self.check_codes([code], "workflows/bad.md")

    def test_missing_status_vocabulary_and_duplicate_feature_registry_are_distinct(self) -> None:
        self.write_workflow("w", conditional=(("red", "leaf.atomic-tests == red", "rules/contract-phases.md", None),))
        path = "rules/contract-phases.md"
        original = (self.root / path).read_text()
        self.write(path, "\n".join(line for line in original.splitlines() if not line.startswith("Status values for `atomic-tests`")) + "\n")
        self.check_codes(["vocabulary-anchor-invalid"])
        self.write(path, original)
        self.write("rules/contract-loads.md", runtime_rule().replace(FEATURE_LINES[1], FEATURE_LINES[1] + "\n" + FEATURE_LINES[1]))
        self.check_codes(["feature-registry-invalid"])

    def test_runtime_anchor_mutation_is_checked_by_public_command(self) -> None:
        self.write("rules/contract-loads.md", runtime_rule().replace(RUNTIME_LINES[1], RUNTIME_LINES[1] + " Changed."))
        self.check_codes(["loads-contract-anchor-invalid"], "rules/contract-loads.md")

    def test_findings_sort_by_path_line_and_code(self) -> None:
        self.write_workflow("z", body="Load `contract-phases`.\n")
        self.write_workflow("a", body="Read `contract-phases`.\nLoad `contract-reports`.\n")
        document = self.check_codes(["textual-load-undeclared"] * 3)
        keys = [(f["path"] or "", -1 if f["line"] is None else f["line"], f["code"]) for f in document["findings"]]
        self.assertEqual(keys, sorted(keys))

    def test_off_root_symlinks_are_rejected_before_reading_external_fifos(self) -> None:
        fifo = self.directory / "outside.md"
        os.mkfifo(fifo)
        paths = ("workflows/escape.md", "rules/escape.md", "rules/reference/escape.md",
                 "principles/escape.md", "harness/claude/always-on.md", "harness/claude/capabilities.md")
        for path in paths:
            with self.subTest(path=path):
                target = self.root / path
                previous = target.read_bytes() if target.exists() else None
                target.parent.mkdir(parents=True, exist_ok=True)
                if target.exists():
                    target.unlink()
                target.symlink_to(fifo)
                document = self.document("check", expected=1)
                self.assertIn("symlink-escape", [f["code"] for f in document["findings"]])
                target.unlink()
                if previous is not None:
                    target.write_bytes(previous)

    def test_textual_load_verbs_and_supported_source_names_are_recognized(self) -> None:
        self.write_rule("target")
        self.write("principles/quality.md", "# Quality\nCheck work.\n")
        self.write("rules/reference/example.md", "---\ndescription: Explain policy\n---\nExample.\n")
        self.write_workflow("owner", (("rules/target.md", None), ("rules/reference/example.md", None)))
        names = ("target", "rule-target", "rules/target.md", "target → ## Policy",
                 "ref-example", "rules/reference/example.md", "quality", "principle-quality")
        for verb in ("Load", "loads", "LOADED", "loading", "Read", "reads", "reading"):
            for name in names:
                with self.subTest(verb=verb, name=name):
                    self.write_workflow("w", body=f"{verb} `{name}`.\n")
                    self.check_codes(["textual-load-undeclared"], "workflows/w.md")

    def test_load_verbs_inside_backticks_are_not_commands(self) -> None:
        self.write_rule("target")
        self.write_workflow("owner", (("rules/target.md", None),))
        self.write_workflow("w", body="The words `load` and `target` are examples.\n")
        self.check_codes([])


REFERENCE_DEFECTS = {
    "stop_marker": ("---\ndescription: Explain policy\n---\n**stop**\n", "reference-stop-marker"),
    "loads_key": ("---\ndescription: Explain policy\nloads:\n  schema_version: 1\n  mandatory: []\n---\n", "reference-loads-forbidden"),
    "load_command": ("---\ndescription: Explain policy\n---\nLoad the `contract-phases` rule.\n", "reference-load-command"),
    "extra_front_matter": ("---\ndescription: Explain policy\nextra: value\n---\n", "reference-front-matter-invalid"),
}


def reference_defect_test(contents: str, code: str):
    def test(self: SourceCheckTests) -> None:
        self.write("rules/reference/example.md", contents)
        self.append("workflows/spec-run.md", "See `ref-example`.\n")
        self.check_codes([code], "rules/reference/example.md")
    return test


for label, (contents, code) in REFERENCE_DEFECTS.items():
    setattr(SourceCheckTests, f"test_reference_rejects_{label}", reference_defect_test(contents, code))


class LauncherInvocationTests(LauncherFixture):
    def test_invalid_invocations_return_two(self) -> None:
        cases = (("unknown",), ("measure",), ("measure", "--workflow", "absent"),
                 ("measure", "--workflow", "spec-run", "--harness", "absent"),
                 ("check", "--unknown"), ("check", "--format", "yaml"),
                 ("measure", "--workflow", "../spec-run"),
                 ("measure", "--workflow", "spec-run", "--feature", "leaf.type=leaf", "--feature", "leaf.type=leaf"),
                 ("measure", "--workflow", "spec-run", "--feature", "leaf.unknown=leaf"),
                 ("measure", "--workflow", "spec-run", "--feature", "leaf.type=other"))
        for args in cases:
            with self.subTest(args=args):
                self.cli(*args, expected=2)

    def test_root_missing_required_directories_returns_two(self) -> None:
        for directory in ("rules", "workflows", "harness"):
            with self.subTest(directory=directory):
                original = self.root / directory
                parked = self.directory / directory
                original.rename(parked)
                self.cli("check", expected=2)
                parked.rename(original)

    def test_explicit_root_ignores_orchestrail_home(self) -> None:
        result = self.cli("check", "--format", "json", environment={"ORCHESTRAIL_HOME": str(self.directory / "absent")})
        self.assertTrue(json.loads(result.stdout)["passed"])

    def test_default_root_is_the_launcher_tree_from_an_unrelated_working_directory(self) -> None:
        scripts = self.root / "scripts"
        scripts.mkdir()
        # Copy the actual public entry point and engine without editing either.
        self.assertTrue(LAUNCHER.is_file(), "Public measure-context.sh launcher is not implemented.")
        (scripts / LAUNCHER.name).write_bytes(LAUNCHER.read_bytes())
        (scripts / ENGINE.name).write_bytes(ENGINE.read_bytes())
        result = subprocess.run(["bash", str(scripts / LAUNCHER.name), "check", "--format", "json"],
            cwd=self.directory, env={"PATH": TOOLS["RESTRICTED_PATH"], "ORCHESTRAIL_HOME": str(SOURCE),
                "HOME": str(self.directory / "home"), "XDG_CONFIG_HOME": str(self.directory / "config"),
                "XDG_STATE_HOME": str(self.directory / "state")},
            capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)["passed"])
        self.assertIn(f"root: {self.root.resolve()}\n", result.stderr)

    def test_unavailable_python_returns_three_with_one_line_diagnostic(self) -> None:
        binaries = self.directory / "bin"
        binaries.mkdir()
        (binaries / "bash").symlink_to(TOOLS["BASH"])
        (binaries / "dirname").symlink_to("/usr/bin/dirname")
        result = self.cli("check", expected=3, environment={"PATH": str(binaries)})
        self.assertEqual(len(result.stderr.splitlines()), 1)
        self.assertIn("python", result.stderr.lower())

    def test_missing_manifest_is_an_io_error(self) -> None:
        self.cli("measure", "--workflow", "spec-run", "--deployed-manifest", str(self.directory / "missing.json"), expected=3)

    def test_unsupported_python_returns_three_with_one_line_diagnostic(self) -> None:
        binaries = self.directory / "bin"
        binaries.mkdir()
        (binaries / "bash").symlink_to(TOOLS["BASH"])
        python = binaries / "python3"
        python.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        python.chmod(0o755)
        result = self.cli("check", expected=3, environment={"PATH": str(binaries) + ":/usr/bin:/bin"})
        self.assertEqual(len(result.stderr.splitlines()), 1)
        self.assertIn("python", result.stderr.lower())


def comparable_record(words: int = 1000) -> dict:
    row = {"harness": "claude", **{key: 0 for key in COUNT_KEYS}, "files": [{
        "path": "rules/policy.md", "sha256": "a" * 64, "bytes": words * 5,
        "words": words, "reasons": [{"kind": "mandatory", "from": "workflows/example.md",
                                      "condition_id": None, "backing_lines": [12]}],
    }]}
    for kind in ("mandatory", "selected", "upper_bound"):
        row[f"{kind}_words"] = words
        row[f"{kind}_bytes"] = words * 5
    return {"schema_version": 1, "counter_version": 1, "engine_sha256": "b" * 64,
            "workflow_id": "example", "source_revision": "c" * 40, "source_dirty": False,
            "deployed_manifest_digest": "d" * 64, "deployed_manifest_revision": "c" * 40,
            "inputs_digest": "e" * 64, "features": {}, "complete": True,
            "findings": [], "cycles": [], "results": [row]}


class ComparisonTests(LauncherFixture):
    def compare(self, before: dict, after: dict, expected: int) -> dict:
        left, right = self.directory / "before.json", self.directory / "after.json"
        left.write_text(json.dumps(before), encoding="utf-8")
        right.write_text(json.dumps(after), encoding="utf-8")
        return self.document("compare", "--before", str(left), "--after", str(right), expected=expected, root=False)

    def test_exact_half_passes_and_one_word_more_fails_with_strict_schema(self) -> None:
        before = comparable_record()
        for words, target in ((500, True), (501, False)):
            with self.subTest(words=words):
                after = comparable_record(words)
                document = self.compare(before, after, int(not target))
                self.assertEqual(document, {
                    "schema_version": 1, "workflow_id": "example",
                    "before": {key: before[key] for key in ("source_revision", "inputs_digest")},
                    "after": {key: after[key] for key in ("source_revision", "inputs_digest")},
                    "target_met": target, "results": [{"harness": "claude", "before_mandatory_words": 1000,
                        "after_mandatory_words": words, "ratio": f"{words}/1000", "target_met": target, "reasons": []}],
                })

    def test_missing_harness_union_has_unknown_results_and_null_ratios(self) -> None:
        before, after = comparable_record(), comparable_record(500)
        after["results"][0]["harness"] = "codex"
        document = self.compare(before, after, 1)
        self.assertEqual(document["target_met"], "unknown")
        self.assertEqual(document["results"], [
            {"harness": "claude", "before_mandatory_words": 1000, "after_mandatory_words": None,
             "ratio": None, "target_met": "unknown", "reasons": ["harness-missing"]},
            {"harness": "codex", "before_mandatory_words": None, "after_mandatory_words": 500,
             "ratio": None, "target_met": "unknown", "reasons": ["harness-missing"]},
        ])

    def test_workflow_mismatch_marks_every_harness_unknown(self) -> None:
        before, after = comparable_record(), comparable_record(500)
        after["workflow_id"] = "different"
        for record in (before, after):
            other = copy.deepcopy(record["results"][0])
            other["harness"] = "codex"
            record["results"].append(other)
        document = self.compare(before, after, 1)
        self.assertEqual(document["target_met"], "unknown")
        self.assertEqual([row["reasons"] for row in document["results"]], [["workflow-mismatch"], ["workflow-mismatch"]])

    def test_reasons_accumulate_sorted_and_guarded_checks_do_not_cascade(self) -> None:
        before, after = comparable_record(), comparable_record(500)
        before.update(source_revision=None, source_dirty=None, deployed_manifest_digest=None,
                      deployed_manifest_revision=None, complete=False)
        after["counter_version"] = 2
        document = self.compare(before, after, 1)
        self.assertEqual(document["results"][0]["reasons"],
                         ["counter-mismatch", "incomplete-record", "manifest-missing", "revision-missing"])
        self.assertEqual(document["results"][0]["ratio"], "500/1000")

    def test_null_counts_do_not_add_baseline_zero_reason(self) -> None:
        before, after = comparable_record(), comparable_record(500)
        before["complete"] = False
        for key in COUNT_KEYS:
            before["results"][0][key] = None
        document = self.compare(before, after, 1)
        self.assertEqual(document["results"][0]["reasons"], ["incomplete-record"])
        self.assertIsNone(document["results"][0]["ratio"])
        self.assertIsNone(document["results"][0]["before_mandatory_words"])

    def test_unbacked_top_level_rule_mandatory_reason_is_unknown(self) -> None:
        before, after = comparable_record(), comparable_record(500)
        before["results"][0]["files"][0]["reasons"][0].update({"from": "rules/parent.md", "backing_lines": []})
        document = self.compare(before, after, 1)
        self.assertEqual(document["results"][0]["reasons"], ["baseline-edge-unbacked"])

    def test_after_unbacked_edges_and_before_conditional_edges_do_not_invalidate_baseline(self) -> None:
        before, after = comparable_record(), comparable_record(500)
        before["results"][0]["files"][0]["reasons"].append({"kind": "conditional-unknown",
            "from": "workflows/example.md", "condition_id": "optional", "backing_lines": []})
        after["results"][0]["files"][0]["reasons"][0]["backing_lines"] = []
        document = self.compare(before, after, 0)
        self.assertTrue(document["target_met"])

    def test_malformed_json_and_unsupported_schema_return_two(self) -> None:
        left, right = self.directory / "before.json", self.directory / "after.json"
        right.write_text(json.dumps(comparable_record(500)), encoding="utf-8")
        for contents in ("{not-json", json.dumps({**comparable_record(), "schema_version": 2})):
            with self.subTest(contents=contents[:20]):
                left.write_text(contents, encoding="utf-8")
                self.cli("compare", "--before", str(left), "--after", str(right), expected=2, root=False)

    def test_half_threshold_uses_exact_integer_arithmetic_for_large_counts(self) -> None:
        baseline = 2 ** 55
        for after_words, target in ((baseline // 2, True), (baseline // 2 + 1, False)):
            with self.subTest(words=after_words):
                document = self.compare(comparable_record(baseline), comparable_record(after_words), int(not target))
                self.assertEqual(document["target_met"], target)
                self.assertEqual(document["results"][0]["ratio"], f"{after_words}/{baseline}")

    def test_any_unknown_harness_takes_precedence_over_failed_target(self) -> None:
        before, after = comparable_record(), comparable_record(501)
        extra = copy.deepcopy(before["results"][0])
        extra["harness"] = "codex"
        before["results"].append(extra)
        document = self.compare(before, after, 1)
        self.assertEqual(document["target_met"], "unknown")
        self.assertEqual([row["target_met"] for row in document["results"]], [False, "unknown"])


COMPARISON_DEFECTS = {
    "manifest_missing": ("deployed_manifest_digest", None, "manifest-missing"),
    "manifest_revision": ("deployed_manifest_revision", "f" * 40, "manifest-revision-mismatch"),
    "dirty_source": ("source_dirty", True, "dirty-source"),
    "counter_version": ("counter_version", 2, "counter-mismatch"),
    "engine_version": ("engine_sha256", "f" * 64, "engine-mismatch"),
    "revision_missing": ("source_revision", None, "revision-missing"),
    "incomplete": ("complete", False, "incomplete-record"),
}


def comparison_defect_test(key: str, value, reason: str):
    def test(self: ComparisonTests) -> None:
        for side in ("before", "after"):
            with self.subTest(side=side):
                before, after = comparable_record(), comparable_record(500)
                (before if side == "before" else after)[key] = value
                document = self.compare(before, after, 1)
                self.assertEqual(document["target_met"], "unknown")
                self.assertEqual(document["results"], [{"harness": "claude", "before_mandatory_words": 1000,
                    "after_mandatory_words": 500, "ratio": "500/1000", "target_met": "unknown", "reasons": [reason]}])
    return test


for label, (key, value, reason) in COMPARISON_DEFECTS.items():
    setattr(ComparisonTests, f"test_comparison_rejects_{label}", comparison_defect_test(key, value, reason))


def baseline_defect_test(zero: bool):
    def test(self: ComparisonTests) -> None:
        before, after = comparable_record(0 if zero else 1000), comparable_record(500)
        if not zero:
            before["results"][0]["files"][0]["reasons"][0]["backing_lines"] = []
        document = self.compare(before, after, 1)
        result = document["results"][0]
        self.assertEqual(result["target_met"], "unknown")
        self.assertEqual(result["reasons"], ["baseline-zero" if zero else "baseline-edge-unbacked"])
        self.assertEqual(result["ratio"], None if zero else "500/1000")
    return test


ComparisonTests.test_zero_baseline_is_unknown = baseline_defect_test(True)
ComparisonTests.test_unbacked_workflow_edge_is_unknown = baseline_defect_test(False)


# Independent review repairs extend the frozen public-command contract.
import contextlib
import io
from unittest import mock


class GraphRepairTests(LauncherFixture):
    def alias_graph(self) -> tuple[dict, list[int]]:
        self.write_rule("target")
        (self.root / "rules/alias.md").symlink_to("target.md")
        self.write_workflow("w", (("rules/alias.md", None), ("rules/target.md", None)),
                            body="Load `alias`.\nRead `target`.\n")
        lines = (self.root / "workflows/w.md").read_text().splitlines()
        return self.measure("w"), [lines.index("Load `alias`.") + 1, lines.index("Read `target`.") + 1]

    def test_in_root_alias_records_only_the_canonical_target_path(self) -> None:
        document, _ = self.alias_graph()
        paths = [row["path"] for row in document["results"][0]["files"]]
        self.assertEqual(paths, sorted({"harness/claude/always-on.md",
                         "rules/contract-loads.md", "rules/target.md", "workflows/w.md"}))

    def test_in_root_alias_counts_physical_target_words_and_bytes_once(self) -> None:
        document, _ = self.alias_graph()
        expected_paths = {"harness/claude/always-on.md",
                          "rules/contract-loads.md", "rules/target.md", "workflows/w.md"}
        row = document["results"][0]
        self.assertEqual(row["mandatory_words"], sum(len((self.root / path).read_text().split()) for path in expected_paths))
        self.assertEqual(row["mandatory_bytes"], sum(len((self.root / path).read_bytes()) for path in expected_paths))

    def test_in_root_alias_merges_declaring_reasons_and_textual_backing_lines(self) -> None:
        document, lines = self.alias_graph()
        target = self.file_record(document, "rules/target.md")
        self.assertEqual(target["reasons"], [{"kind": "mandatory", "from": "workflows/w.md",
            "condition_id": None, "backing_lines": lines}])

    def test_aliased_rule_uses_its_canonical_path_as_the_declaring_source(self) -> None:
        self.write_rule("child")
        self.write_rule("parent", (("rules/child.md", None),), body="## Policy\nLoad `child`.\n")
        (self.root / "rules/alias.md").symlink_to("parent.md")
        self.write_workflow("w", (("rules/alias.md", None), ("rules/parent.md", None)))
        document = self.measure("w")
        number = (self.root / "rules/parent.md").read_text().splitlines().index("Load `child`.") + 1
        self.assertEqual(self.file_record(document, "rules/child.md")["reasons"], [{
            "kind": "mandatory", "from": "rules/parent.md", "condition_id": None, "backing_lines": [number],
        }])

    def test_conditional_branch_of_always_on_rule_is_reachable_for_check(self) -> None:
        self.write_rule("target")
        self.write_rule("always", conditional=(("quick", "task.flow == quick", "rules/target.md", None),), load="always")
        self.append("harness/claude/always-on.md", "Load `always`.\n")
        self.check_codes([])

    def test_duplicate_self_edges_report_the_same_cycle_once(self) -> None:
        self.write_rule("recursive", (("rules/recursive.md", None), ("rules/recursive.md", None)))
        self.write_workflow("w", (("rules/recursive.md", None),))
        document = self.measure("w", expected=1)
        self.assertEqual(document["cycles"], [["rules/recursive.md", "rules/recursive.md"]])
        self.assert_incomplete(document, ["cycle"])

    def test_zero_harness_record_still_validates_its_selected_workflow(self) -> None:
        harness = self.root / "harness/claude"
        for path in harness.iterdir():
            path.unlink()
        harness.rmdir()
        self.write_workflow("w")
        valid = self.measure("w")
        self.assertTrue(valid["complete"])
        self.assertEqual(valid["results"], [])
        self.write("workflows/w.md", "Missing declaration.\n")
        invalid = self.measure("w", expected=1)
        self.assertEqual(invalid["results"], [])
        self.assert_incomplete(invalid, ["loads-missing"])


class SourceRepairTests(LauncherFixture):
    def test_global_report_contract_does_not_replace_workflow_mandatory_declaration(self) -> None:
        self.write("rules/contract-reports.md", report_rule().replace("load: on-demand", "load: always"))
        self.append("harness/claude/always-on.md", "Load `contract-reports`.\n")
        self.write_workflow("atomic-validation-check", body=(
            "Apply `contract-reports → ## Check report`.\nApply `contract-reports → ## Consuming reports`.\n"
        ))
        self.check_codes(["report-form-missing"], "workflows/atomic-validation-check.md")

    def test_missing_report_source_does_not_suppress_workflow_citation_findings(self) -> None:
        (self.root / "rules/contract-reports.md").unlink()
        for identifier, heading in (("atomic-execution-implement", "## GREEN report"),
                                    ("spec-run", "## Consuming reports")):
            path = f"workflows/{identifier}.md"
            original = (self.root / path).read_text()
            self.write(path, original.replace(f"`contract-reports → {heading}`", "the report form"))
        document = self.document("check", expected=1)
        self.assertEqual({row["path"] for row in document["findings"] if row["code"] == "report-form-not-cited"},
                         {"workflows/atomic-execution-implement.md", "workflows/spec-run.md"})

    def test_reference_nested_below_markdown_named_directory_is_reported_as_a_file(self) -> None:
        self.write("rules/reference/sub.md/example.md", "---\ndescription: Explain policy\n---\nExample.\n")
        self.check_codes(["reference-name-invalid"], "rules/reference/sub.md/example.md")

    def test_reference_extra_metadata_and_forbidden_loads_are_independent_findings(self) -> None:
        self.write("rules/reference/example.md", (
            "---\ndescription: Explain policy\nextra: value\nloads:\n  schema_version: 1\n  mandatory: []\n---\nExample.\n"
        ))
        self.append("workflows/spec-run.md", "See `ref-example`.\n")
        self.check_codes(["reference-front-matter-invalid", "reference-loads-forbidden"], "rules/reference/example.md")

    def test_reference_ambiguous_load_reports_both_independent_defects(self) -> None:
        self.write_rule("quality")
        self.write("principles/quality.md", "# Quality\nCheck work.\n")
        self.write_workflow("owner", (("rules/quality.md", None),))
        self.write("rules/reference/example.md", "---\ndescription: Explain policy\n---\nRead `quality`.\n")
        self.append("workflows/spec-run.md", "See `ref-example`.\n")
        self.check_codes(["reference-load-command", "instruction-source-ambiguous"], "rules/reference/example.md")

    def remove_test_vocabulary(self) -> None:
        path = "rules/contract-phases.md"
        text = (self.root / path).read_text()
        self.write(path, "\n".join(line for line in text.splitlines()
                                  if not line.startswith("Status values for `atomic-tests`")) + "\n")

    def test_missing_status_namespace_does_not_invalidate_an_independent_condition(self) -> None:
        self.remove_test_vocabulary()
        self.write_rule("target")
        self.write_workflow("w", conditional=(("leaf", "leaf.type == leaf", "rules/target.md", None),))
        document = self.measure("w")
        self.assertTrue(document["complete"])
        self.assertEqual(document["findings"], [])
        self.write_workflow("w", conditional=(("red", "leaf.atomic-tests == red", "rules/target.md", None),))
        self.assert_incomplete(self.measure("w", expected=1), ["vocabulary-anchor-invalid"])

    def test_independent_feature_assignment_survives_an_unrelated_status_namespace_error(self) -> None:
        self.remove_test_vocabulary()
        self.write_workflow("w")
        document = self.measure("w", "--feature", "leaf.type=leaf")
        self.assertEqual(document["features"], {"leaf.type": "leaf"})
        self.assertTrue(document["complete"])

    def test_duplicate_feature_anchor_does_not_invalidate_another_registered_feature(self) -> None:
        self.write("rules/contract-loads.md", runtime_rule().replace(FEATURE_LINES[-1], FEATURE_LINES[-1] + "\n" + FEATURE_LINES[-1]))
        self.write_rule("target")
        self.write_workflow("w", conditional=(("quick", "task.flow == quick", "rules/target.md", None),))
        document = self.measure("w", "--feature", "task.flow=full")
        self.assertTrue(document["complete"])
        self.assertEqual(document["findings"], [])

    def test_independent_entry_path_section_and_condition_violations_are_all_reported(self) -> None:
        self.write_rule("target")
        self.write_workflow("w", (("rules/missing.md", None), ("rules/target.md", ["## Missing"])), (
            ("unknown", "leaf.unknown == leaf", "rules/target.md", None),
            ("value", "task.flow == other", "rules/target.md", None),
        ))
        document = self.measure("w", expected=1)
        self.assert_incomplete(document, ["target-missing", "section-missing", "condition-feature-unknown", "condition-value-unknown"])

    def test_semantic_schema_and_entry_violations_survive_valid_structural_parsing(self) -> None:
        self.write_rule("target")
        declaration = load_block((("rules/missing.md", None),), (
            ("skip", "task.flow == full", "rules/target.md", None),
            ("value", "leaf.type == other", "rules/target.md", None),
        )).replace("schema_version: 1", "schema_version: 2").replace("on_unknown: load", "on_unknown: skip", 1)
        self.write("workflows/w.md", workflow(declaration))
        self.assert_incomplete(self.measure("w", expected=1), [
            "schema-version-unsupported", "target-missing", "on-unknown-invalid", "condition-value-unknown",
        ])


class ComparisonRepairTests(LauncherFixture):
    def test_negative_counts_are_malformed_while_zero_baseline_remains_a_valid_record(self) -> None:
        baseline = ComparisonTests.compare(self, comparable_record(0), comparable_record(500), 1)
        self.assertEqual(baseline["results"][0]["reasons"], ["baseline-zero"])
        left, right = self.directory / "before.json", self.directory / "after.json"
        for side in ("before", "after"):
            for location, key in [("result", key) for key in sorted(COUNT_KEYS)] + [("file", "words"), ("file", "bytes")]:
                with self.subTest(side=side, location=location, key=key):
                    before, after = comparable_record(), comparable_record(500)
                    row = (before if side == "before" else after)["results"][0]
                    target = row if location == "result" else row["files"][0]
                    target[key] = -1
                    left.write_text(json.dumps(before), encoding="utf-8")
                    right.write_text(json.dumps(after), encoding="utf-8")
                    self.cli("compare", "--before", str(left), "--after", str(right), expected=2, root=False)


class ProvenanceRepairTests(LauncherFixture):
    def fake_repository(self) -> dict:
        # These are inert metadata fixtures; no repository program is executed.
        self.write(".git/HEAD", "ref: refs/heads/fixture\n")
        self.write(".git/refs/heads/fixture", "c" * 40 + "\n")
        self.write(".git/config", "[core]\nrepositoryformatversion = 0\nbare = false\n")
        self.write(".git/info/attributes", "*.md filter=fixture\n")
        (self.root / ".git/objects").mkdir()
        return runpy.run_path(str(ENGINE))

    def captured_git_reads(self) -> list[tuple[list[str], dict]]:
        engine = self.fake_repository()
        calls = []

        def inert_run(command, **options):
            calls.append((list(command), dict(options.get("env", {}))))
            return subprocess.CompletedProcess(command, 0, "c" * 40 + "\n" if "rev-parse" in command else "", "")

        inherited = {"GIT_INDEX_FILE": "inherited-index", "GIT_OBJECT_DIRECTORY": "inherited-objects",
                     "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "fixture.inherited", "GIT_CONFIG_VALUE_0": "inherited-value",
                     "GIT_DIR": "inherited-git-dir", "GIT_COMMON_DIR": "inherited-common-dir",
                     "GIT_WORK_TREE": "inherited-work-tree", "GIT_NAMESPACE": "inherited-namespace"}
        environment = {"PATH": TOOLS["RESTRICTED_PATH"], "HOME": str(self.directory / "home"),
                       "XDG_CONFIG_HOME": str(self.directory / "config"), "XDG_STATE_HOME": str(self.directory / "state"),
                       **inherited}
        with mock.patch.dict(os.environ, environment, clear=True), mock.patch.object(engine["subprocess"], "run", side_effect=inert_run):
            self.assertEqual(engine["source_revision"](self.root), ("c" * 40, False))
        self.assertTrue(calls, "The controlled repository fixture should obtain provenance through inert Git reads.")
        return calls

    def test_git_reads_remove_inherited_repository_and_configuration_redirects(self) -> None:
        for _, environment in self.captured_git_reads():
            leaked = sorted(name for name, value in environment.items() if name.startswith("GIT_") and value.startswith("inherited-"))
            self.assertEqual(leaked, [])

    def test_git_reads_disable_callbacks_attribute_filters_and_lazy_fetch(self) -> None:
        for command, environment in self.captured_git_reads():
            settings = {command[index + 1] for index, value in enumerate(command[:-1]) if value == "-c"}
            self.assertTrue({"core.fsmonitor=false", "core.hooksPath=/dev/null", "core.attributesFile=/dev/null", "status.renames=false"}.issubset(settings), command)
            self.assertEqual(environment.get("GIT_OPTIONAL_LOCKS"), "0")
            self.assertEqual(environment.get("GIT_NO_LAZY_FETCH"), "1")
            self.assertEqual(environment.get("GIT_ATTR_NOSYSTEM"), "1")
            self.assertEqual(environment.get("GIT_ATTR_SOURCE"), "4b825dc642cb6eb9a060e54bf8d69288fbee4904")
            configured = {environment.get(f"GIT_CONFIG_KEY_{index}"): environment.get(f"GIT_CONFIG_VALUE_{index}")
                          for index in range(int(environment.get("GIT_CONFIG_COUNT", "0")))}
            for key, value in (("filter.fixture.clean", ""), ("filter.fixture.process", ""), ("filter.fixture.required", "false")):
                self.assertTrue(configured.get(key) == value or f"{key}={value}" in settings, (command, configured))

    def run_with_source_change_at_provenance_observation(self, command: str) -> tuple[int, dict | None, Path]:
        engine = self.fake_repository()
        self.write_rule("target")
        self.write_workflow("w", (("rules/target.md", None),))
        target = self.root / "rules/target.md"
        changed = False

        def inert_run(arguments, **options):
            nonlocal changed
            if "rev-parse" in arguments:
                if not changed:
                    target.write_bytes(target.read_bytes() + b"Additional measured words.\n")
                    changed = True
                return subprocess.CompletedProcess(arguments, 0, "d" * 40 + "\n", "")
            return subprocess.CompletedProcess(arguments, 0, "", "")

        arguments = [command, "--root", str(self.root), "--format", "json"]
        if command == "measure":
            arguments.extend(("--workflow", "w"))
        output = io.StringIO()
        environment = {"PATH": TOOLS["RESTRICTED_PATH"], "HOME": str(self.directory / "home"),
                       "XDG_CONFIG_HOME": str(self.directory / "config"), "XDG_STATE_HOME": str(self.directory / "state")}
        with mock.patch.dict(os.environ, environment, clear=True), mock.patch.object(engine["subprocess"], "run", side_effect=inert_run), contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            status = engine["main"](arguments)
        self.assertTrue(changed, "The controlled provenance boundary must be exercised.")
        return status, json.loads(output.getvalue()) if output.getvalue() else None, target

    def test_measure_does_not_label_stale_source_bytes_as_a_clean_revision(self) -> None:
        status, document, target = self.run_with_source_change_at_provenance_observation("measure")
        if status != 0:
            self.assertIn(status, (1, 3))
            return
        self.assertIsInstance(document, dict)
        if document["source_revision"] is None or document["source_dirty"] is not False:
            return
        row = self.file_record(document, "rules/target.md")
        self.assertEqual(row["sha256"], hashlib.sha256(target.read_bytes()).hexdigest())
        self.assertEqual(row["words"], len(target.read_text().split()))

    def test_check_does_not_bind_stale_counts_to_the_observed_revision(self) -> None:
        status, document, target = self.run_with_source_change_at_provenance_observation("check")
        if status != 0:
            self.assertIn(status, (1, 3))
            return
        self.assertIsInstance(document, dict)
        if document["source_revision"] is None:
            return
        row = next(row for row in document["rules"] if row["path"] == "rules/target.md")
        self.assertEqual(row["words"], len(target.read_text().split()))


# Recheck regressions preserve local diagnostics and exact executing bytes.
class SourceBoundaryRepairTests(LauncherFixture):
    def test_invalid_workflow_link_does_not_hide_later_valid_workflows(self) -> None:
        self.write_workflow("z")
        outside = self.directory / "outside.md"
        os.mkfifo(outside)
        (self.root / "workflows/a.md").symlink_to(outside)
        with self.subTest(command="check"):
            self.check_codes(["symlink-escape"], "workflows/a.md")
        with self.subTest(command="measure"):
            document = self.measure("z")
            self.assertTrue(document["complete"])
            self.assertEqual(document["findings"], [])
            self.file_record(document, "workflows/z.md")

    def test_visible_invalid_reference_alias_is_rejected_after_canonical_deduplication(self) -> None:
        self.write("rules/reference/example.md", "---\ndescription: Explain policy\n---\nExample.\n")
        (self.root / "rules/reference/Alpha_1.md").symlink_to("example.md")
        self.append("workflows/spec-run.md", "See `ref-example`.\n")
        self.check_codes(["reference-name-invalid"], "rules/reference/Alpha_1.md")

    def test_engine_replacement_during_inert_provenance_cannot_claim_replacement_digest(self) -> None:
        self.write(".git/HEAD", "ref: refs/heads/fixture\n")
        self.write(".git/refs/heads/fixture", "c" * 40 + "\n")
        self.write(".git/config", "[core]\nrepositoryformatversion = 0\nbare = false\n")
        (self.root / ".git/objects").mkdir()
        copied = self.directory / "measure-context.py"
        original = ENGINE.read_bytes()
        copied.write_bytes(original)
        engine = runpy.run_path(str(copied))
        replaced = False

        def inert_run(arguments, **options):
            nonlocal replaced
            if "rev-parse" in arguments:
                if not replaced:
                    copied.write_bytes(original + b"\n# Controlled replacement of the disposable engine.\n")
                    replaced = True
                return subprocess.CompletedProcess(arguments, 0, "c" * 40 + "\n", "")
            return subprocess.CompletedProcess(arguments, 0, "", "")

        output = io.StringIO()
        environment = {"PATH": TOOLS["RESTRICTED_PATH"], "HOME": str(self.directory / "home"),
                       "XDG_CONFIG_HOME": str(self.directory / "config"), "XDG_STATE_HOME": str(self.directory / "state")}
        with mock.patch.dict(os.environ, environment, clear=True), mock.patch.object(engine["subprocess"], "run", side_effect=inert_run), contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            status = engine["main"](["measure", "--workflow", "spec-run", "--root", str(self.root), "--format", "json"])
        self.assertTrue(replaced, "The inert provenance boundary must replace only the disposable engine.")
        if status != 0:
            self.assertIn(status, (1, 3))
            return
        self.assertEqual(json.loads(output.getvalue())["engine_sha256"], hashlib.sha256(original).hexdigest())


# Non-instruction entries do not participate in the source inventory.
class NonInstructionInventoryTests(LauncherFixture):
    def test_non_markdown_external_file_links_are_ignored_in_each_instruction_directory(self) -> None:
        outside = self.directory / "outside.txt"
        os.mkfifo(outside)
        for directory in ("workflows", "rules", "principles", "rules/reference"):
            link = self.root / directory / "auxiliary.txt"
            link.parent.mkdir(parents=True, exist_ok=True)
            link.symlink_to(outside)
            with self.subTest(directory=directory, command="check"):
                self.check_codes([])
            with self.subTest(directory=directory, command="measure"):
                document = self.measure("spec-run")
                self.assertTrue(document["complete"])
                self.assertEqual(document["findings"], [])
                self.file_record(document, "workflows/spec-run.md")
            link.unlink()


# Exact evidence and obligation checks exercise the installed public command boundary.
import ast
import shutil
import stat


class EvidenceFixture(LauncherFixture):
    def setUp(self) -> None:
        super().setUp()
        self.work = self.directory / "work"
        self.task = self.directory / "task"
        self.work.mkdir()
        self.task.mkdir()
        self.report_bytes = (
            b"---\r\ndescription: Evidence fixture\r\n---\r\n# Report\r\n"
            b"## Result  \r\nExact caf\xc3\xa9 bytes.\r\n### Checks\r\nPassed.\r\n"
            b"```text\r\n## Result\r\n```\r\n~~~text\r\n## Result\r\n~~~\r\n"
            b"## Other\r\nOutside selected scope.\r\n"
        )
        (self.work / "report.md").write_bytes(self.report_bytes)
        (self.task / "report.md").write_bytes(self.report_bytes)
        self.scope_bytes = self.report_bytes.split(b"## Result  \r\n", 1)[1].split(b"## Other", 1)[0]
        self.scope_bytes = b"## Result  \r\n" + self.scope_bytes

    def reference(self, path: str = "work:report.md", scope: str = "file",
                  data: bytes | None = None) -> str:
        digest = hashlib.sha256(self.report_bytes if data is None else data).hexdigest()
        return f"EVIDENCE {path} | {scope} | sha256:{digest} | format:text@1"

    def make(self, path: str = "work:report.md", section: str | None = None,
             expected: int = 0, bases: tuple[str, ...] | None = None) -> subprocess.CompletedProcess:
        arguments = ["evidence", "make", "--path", path]
        if section is not None:
            arguments.extend(("--section", section))
        arguments.extend(bases if bases is not None else ("--work", str(self.work), "--task", str(self.task)))
        return self.cli(*arguments, expected=expected, root=False)

    def verify(self, reference: str, expected: int = 0,
               bases: tuple[str, ...] | None = None) -> subprocess.CompletedProcess:
        arguments = ["evidence", "verify", reference]
        arguments.extend(bases if bases is not None else ("--work", str(self.work), "--task", str(self.task)))
        return self.cli(*arguments, expected=expected, root=False)

    def unavailable(self, result: subprocess.CompletedProcess) -> None:
        self.assertEqual(result.stdout, "")
        self.assertRegex(result.stderr, r"\A[a-z][a-z0-9-]*: [^\r\n]+\n\Z")


class EvidenceReferenceTests(EvidenceFixture):
    def test_whole_work_file_and_external_task_section_have_exact_reference_bytes(self) -> None:
        self.assertFalse(self.task.is_relative_to(self.work))
        cases = (("work:report.md", None, self.report_bytes),
                 ("task:report.md", "## Result", self.scope_bytes))
        for path, section, data in cases:
            with self.subTest(path=path):
                result = self.make(path, section)
                reference = self.reference(path, section or "file", data)
                self.assertEqual(result.stdout.encode(), (reference + "\n").encode())
                self.verify(reference)

    def test_nested_heading_hash_preserves_crlf_trailing_space_and_fenced_bytes(self) -> None:
        data = self.scope_bytes.split(b"### Checks", 1)[1]
        data = b"### Checks" + data
        scope = "## Result → ### Checks"
        result = self.make("task:report.md", scope)
        self.assertEqual(result.stdout, self.reference("task:report.md", scope, data) + "\n")
        self.verify(result.stdout.rstrip("\n"))

    def test_hash_is_stable_outside_scope_and_fails_after_one_in_scope_byte_changes(self) -> None:
        reference = self.make("task:report.md", "## Result").stdout.rstrip("\n")
        path = self.task / "report.md"
        path.write_bytes(self.report_bytes.replace(b"Outside", b"Changed"))
        self.verify(reference)
        path.write_bytes(path.read_bytes().replace(b"Passed.", b"Failed."))
        self.unavailable(self.verify(reference, expected=1))

    def test_final_section_hash_includes_no_invented_newline(self) -> None:
        data = "## Last\nExact Ω".encode()
        (self.work / "end.md").write_bytes(b"# Report\n" + data)
        result = self.make("work:end.md", "## Last")
        self.assertEqual(result.stdout, self.reference("work:end.md", "## Last", data) + "\n")
        self.verify(result.stdout.rstrip("\n"))

    def test_empty_text_file_is_referenceable(self) -> None:
        (self.task / "empty.txt").write_bytes(b"")
        result = self.make("task:empty.txt")
        self.assertEqual(result.stdout, self.reference("task:empty.txt", data=b"") + "\n")
        self.verify(result.stdout.rstrip("\n"))

    def test_duplicate_leaf_heading_resolves_only_under_its_exact_parent(self) -> None:
        data = b"## First\n### Checks\nFirst.\n## Second\n### Checks\nSecond.\n"
        (self.work / "nested.md").write_bytes(data)
        result = self.make("work:nested.md", "## Second → ### Checks")
        self.assertEqual(result.stdout, self.reference("work:nested.md", "## Second → ### Checks",
                                                     b"### Checks\nSecond.\n") + "\n")
        self.unavailable(self.make("work:nested.md", "### Checks", expected=1))
        self.unavailable(self.verify(self.reference("work:nested.md", "### Checks"), expected=1))

    def test_missing_files_and_sections_are_unavailable_on_make_and_verify(self) -> None:
        self.make()
        for path, scope in (("work:missing.md", "file"), ("task:report.md", "## Missing"),
                            ("task:report.md", "## Other → ### Checks")):
            with self.subTest(path=path, scope=scope):
                self.unavailable(self.make(path, None if scope == "file" else scope, expected=1))
                self.unavailable(self.verify(self.reference(path, scope), expected=1))

    def test_duplicate_section_is_unavailable_even_when_first_hash_matches(self) -> None:
        self.make()
        data = b"## Repeated\nOne.\n## Repeated\nTwo.\n"
        (self.task / "duplicate.md").write_bytes(data)
        self.unavailable(self.make("task:duplicate.md", "## Repeated", expected=1))
        self.unavailable(self.verify(self.reference("task:duplicate.md", "## Repeated",
                                                    b"## Repeated\nOne.\n"), expected=1))

    def test_invalid_utf8_and_nul_scope_bytes_are_unavailable(self) -> None:
        self.make()
        for data in (b"not UTF-8: \xff", b"## Invalid\nNUL \x00 byte.\n", b"\xc0\xaf"):
            with self.subTest(data=data):
                (self.work / "invalid.md").write_bytes(data)
                self.unavailable(self.make("work:invalid.md", expected=1))
                self.unavailable(self.verify(self.reference("work:invalid.md", data=data), expected=1))

    def test_reference_base_is_explicit_and_work_does_not_substitute_for_task(self) -> None:
        reference = self.make("task:report.md").stdout.rstrip("\n")
        for bases in ((), ("--work", str(self.work))):
            with self.subTest(bases=bases):
                self.unavailable(self.make("task:report.md", bases=bases, expected=2))
                self.unavailable(self.verify(reference, bases=bases, expected=2))
        self.unavailable(self.make("work:report.md", bases=("--task", str(self.task)), expected=2))
        self.unavailable(self.verify(self.reference(), bases=("--task", str(self.task)), expected=2))

    def test_invalid_path_text_is_rejected_before_resolution(self) -> None:
        self.make()
        for path in ("other:report.md", "report.md", "work:", "work:/report.md", "work:../report.md",
                     "work:sub/../report.md", "task:report|part.md"):
            with self.subTest(path=path):
                self.unavailable(self.make(path, expected=2))
                self.unavailable(self.verify(self.reference(path), expected=2))

    def test_in_base_symbolic_link_preserves_reference_path_and_target_bytes(self) -> None:
        (self.work / "alias.md").symlink_to("report.md")
        reference = self.reference("work:alias.md")
        self.assertEqual(self.make("work:alias.md").stdout, reference + "\n")
        self.verify(reference)

    def test_off_base_file_and_directory_links_are_rejected_without_reading_fifos(self) -> None:
        self.make()
        outside = self.directory / "outside"
        outside.mkdir()
        os.mkfifo(outside / "blocked.md")
        (self.work / "file.md").symlink_to(outside / "blocked.md")
        (self.work / "directory").symlink_to(outside, target_is_directory=True)
        for path in ("work:file.md", "work:directory/blocked.md"):
            with self.subTest(path=path):
                self.unavailable(self.make(path, expected=2))
                self.unavailable(self.verify(self.reference(path), expected=2))

    def test_off_base_link_to_missing_target_is_invalid_rather_than_unavailable(self) -> None:
        self.make()
        (self.task / "escape.md").symlink_to(self.directory / "does-not-exist.md")
        self.unavailable(self.make("task:escape.md", expected=2))
        self.unavailable(self.verify(self.reference("task:escape.md"), expected=2))

    def test_malformed_hashes_formats_and_reference_lines_are_rejected(self) -> None:
        good = self.make().stdout.rstrip("\n")
        digest = hashlib.sha256(self.report_bytes).hexdigest()
        malformed = (good.replace(digest, digest[:-1]), good.replace(digest, digest + "a"),
                     good.replace(digest, digest.upper()), good.replace(digest, "g" * 64),
                     good.replace("text@1", "bin@1"), good.replace("text@1", "text@2"),
                     good.replace("EVIDENCE ", "evidence ", 1), "prefix " + good, good + " | extra",
                     good + "\n" + good, good.replace(" | file | ", " |  | "))
        for reference in malformed:
            with self.subTest(reference=reference):
                self.unavailable(self.verify(reference, expected=2))

    def test_pipe_delimited_heading_cannot_be_referenced(self) -> None:
        self.make()
        (self.task / "pipe.md").write_text("## A | B\nBody.\n", encoding="utf-8")
        self.unavailable(self.make("task:pipe.md", "## A | B", expected=2))
        self.unavailable(self.verify(self.reference("task:pipe.md", "## A | B"), expected=2))

    def test_wrong_well_formed_hash_is_unavailable(self) -> None:
        reference = self.make().stdout.rstrip("\n")
        digest = hashlib.sha256(self.report_bytes).hexdigest()
        self.unavailable(self.verify(reference.replace(digest, "0" * 64), expected=1))

    def test_text_format_accepts_utf8_control_separators_that_instruction_counts_reject(self) -> None:
        data = b"UTF-8 text: \x1c\x1d\x1e\x1f\n"
        (self.task / "text.txt").write_bytes(data)
        reference = self.reference("task:text.txt", data=data)
        self.assertEqual(self.make("task:text.txt").stdout, reference + "\n")
        self.verify(reference)

    def test_paths_are_literal_data_with_spaces_and_shell_metacharacters(self) -> None:
        name = "report $(touch injected); quoted 'file'.md"
        (self.work / name).write_bytes(self.report_bytes)
        reference = self.reference("work:" + name)
        self.assertEqual(self.make("work:" + name).stdout, reference + "\n")
        self.verify(reference)
        self.assertFalse((self.directory / "injected").exists())
        self.assertFalse((self.work / "injected").exists())

    def test_run_log_files_are_not_referenceable_but_task_journals_are(self) -> None:
        journal = self.task / "journal.jsonl"
        journal.write_bytes(b'{"status":"complete"}\n')
        reference = self.make("task:journal.jsonl").stdout.rstrip("\n")
        self.verify(reference)
        path = self.work / "logs/runs/session.jsonl"
        path.parent.mkdir(parents=True)
        path.write_bytes(b'{"event":"run-start"}\n')
        self.unavailable(self.make("work:logs/runs/session.jsonl", expected=2))
        self.unavailable(self.verify(self.reference("work:logs/runs/session.jsonl", data=path.read_bytes()), expected=2))

    def test_recognized_run_log_is_rejected_before_reading_its_contents(self) -> None:
        self.make()
        path = self.work / "logs/runs/blocked.jsonl"
        path.parent.mkdir(parents=True)
        os.mkfifo(path)
        self.unavailable(self.make("work:logs/runs/blocked.jsonl", expected=2))
        self.unavailable(self.verify(self.reference("work:logs/runs/blocked.jsonl"), expected=2))

    def test_evidence_command_lifecycle_rejects_missing_operands_and_unknown_options(self) -> None:
        reference = self.make().stdout.rstrip("\n")
        cases = (("evidence",), ("evidence", "unknown"), ("evidence", "make"),
                 ("evidence", "verify"), ("evidence", "make", "--path", "work:report.md", "--unknown"),
                 ("evidence", "verify", reference, "--work", str(self.work), "--section", "## Result"))
        for arguments in cases:
            with self.subTest(arguments=arguments):
                result = self.cli(*arguments, root=False, expected=2)
                self.assertEqual(result.stdout, "")
                self.assertTrue(result.stderr.strip())


class ObligationFixture(LauncherFixture):
    sections = ("## Prohibition", "## Stop", "## Action", "## Vocabulary", "## Explanation")

    def setUp(self) -> None:
        super().setUp()
        self.baseline = self.directory / "baseline"
        self.map_path = self.directory / "obligations.json"
        self.policy = "rules/contract-policy.md"
        self.condition = "leaf.type == composite"
        body = "Policy preamble.\n" + "".join(section + "\nOriginal text.\n" for section in self.sections)
        self.write_rule("contract-policy", body=body)
        self.write_workflow("consumer", ((self.policy, list(self.sections[:3])),),
                            (("composite", self.condition, self.policy, [self.sections[3]]),))
        shutil.copytree(self.root, self.baseline, symlinks=True)
        self.write_rule("contract-policy", body=body.replace("Original", "Updated"))
        kinds = ("prohibition", "stop", "mandatory-action", "vocabulary", "rationale")
        self.rows = [self.row(index + 1, section, kind=kind) for index, (section, kind)
                     in enumerate(zip(self.sections, kinds))]
        self.rows[3]["load_condition"] = self.condition
        self.rows[4].update(load_condition="on-demand", consumers=[])

    def row(self, number: int, section: str = "## Action", kind: str = "mandatory-action",
            path: str | None = None) -> dict:
        source_path = self.policy if path is None else path
        return {"id": f"OBL-{number:03}", "kind": kind, "statement": "Apply the documented policy.",
                "source": {"path": source_path, "section": section}, "disposition": "rewritten",
                "destination": {"path": source_path, "section": section}, "consumers": ["consumer"],
                "load_condition": "mandatory", "verification": "review", "reason": None, "narrowing": None}

    def map_data(self, rows: list | None = None) -> dict:
        return {"schema_version": 1, "baseline_revision": "b" * 40,
                "rows": self.rows if rows is None else rows}

    def obligations(self, codes: list[str] | None = None, changed: int = 5,
                    rows: list | None = None) -> dict:
        rows = self.rows if rows is None else rows
        self.map_path.write_text(json.dumps(self.map_data(rows)), encoding="utf-8")
        expected = [] if codes is None else codes
        document = self.document("obligations", "--map", str(self.map_path), "--baseline", str(self.baseline),
                                 expected=int(bool(expected)))
        self.assertEqual(set(document), {"schema_version", "passed", "rows_checked", "changed_sections", "findings"})
        self.assertEqual(document["schema_version"], 1)
        self.assertIs(document["passed"], not expected)
        self.assertEqual(document["rows_checked"], len(rows))
        self.assertEqual(document["changed_sections"], changed)
        self.assertEqual(sorted(f["code"] for f in document["findings"]), sorted(expected), document)
        for item in document["findings"]:
            self.assertEqual(set(item), {"code", "path", "line", "detail"})
            self.assertTrue(item["path"] is None or isinstance(item["path"], str))
            self.assertTrue(item["line"] is None or type(item["line"]) is int)
            self.assertTrue(isinstance(item["detail"], str) and item["detail"].strip())
            if item["path"] is not None:
                self.assertFalse(Path(item["path"]).is_absolute())
        key = lambda item: (item["path"] or "", item["line"] if item["line"] is not None else -1, item["code"])
        self.assertEqual(document["findings"], sorted(document["findings"], key=key))
        return document

    def load_change(self, delivered_load: str = "on-demand") -> None:
        body = "Preamble obligation.\n## A\nApply A.\n## B\nApply B.\n"
        self.write_rule("contract-global", load="always", body=body)
        self.append("harness/claude/always-on.md", "Load `contract-global` at session start.\n")
        self.write_workflow("global-consumer", (("rules/contract-global.md", None),))
        shutil.rmtree(self.baseline)
        shutil.copytree(self.root, self.baseline, symlinks=True)
        self.write_rule("contract-global", load=delivered_load, body=body)
        self.rows = []
        for index, section in enumerate(("(preamble)", "## A", "## B"), 1):
            row = self.row(index, section, path="rules/contract-global.md")
            row.update(consumers=["global-consumer"], narrowing="Only this workflow applies the project policy.")
            if section == "(preamble)":
                row["destination"] = {"path": "rules/contract-global.md"}
            self.rows.append(row)


class ObligationCoverageTests(ObligationFixture):
    def test_complete_five_section_map_accepts_exact_conditional_reach(self) -> None:
        self.obligations()

    def test_changed_section_without_row_is_reported_once(self) -> None:
        document = self.obligations(["obligation-section-unmapped"], rows=self.rows[:-1])
        self.assertIn(self.sections[-1], document["findings"][0]["detail"])

    def test_obligation_destination_in_reference_is_rejected(self) -> None:
        self.write("rules/reference/explanation.md", "---\ndescription: Explain policy\n---\n## Policy\nExplanation.\n")
        self.rows[0].update(disposition="moved", destination={"path": "rules/reference/explanation.md", "section": "## Policy"})
        self.write_workflow("consumer", ((self.policy, None), ("rules/reference/explanation.md", None)))
        self.obligations(["obligation-in-reference"])

    def test_stop_outside_mandatory_closure_is_unreachable(self) -> None:
        self.write_rule("contract-other", body="## Halt\nStop here.\n")
        self.rows[1].update(disposition="moved", destination={"path": "rules/contract-other.md", "section": "## Halt"})
        self.obligations(["obligation-unreachable"])

    def test_removed_obligation_is_rejected_even_with_a_reason(self) -> None:
        self.rows[2].update(disposition="removed", reason="Claimed obsolete.")
        del self.rows[2]["destination"]
        self.obligations(["obligation-removed"])

    def test_similar_true_condition_does_not_prove_identical_condition_reach(self) -> None:
        for condition in ("leaf.type != leaf", "task.flow == full", "leaf.type == composite and task.flow == full"):
            with self.subTest(condition=condition):
                self.write_workflow("consumer", ((self.policy, list(self.sections[:3])),),
                                    (("other", condition, self.policy, [self.sections[3]]),))
                self.obligations(["obligation-unreachable"])

    def test_condition_comparison_order_does_not_prove_byte_identical_reach(self) -> None:
        self.rows[3]["load_condition"] = "leaf.type == composite and task.flow == full"
        self.write_workflow("consumer", ((self.policy, list(self.sections[:3])),),
                            (("other", "task.flow == full and leaf.type == composite", self.policy, [self.sections[3]]),))
        self.obligations(["obligation-unreachable"])

    def test_different_section_of_same_file_does_not_cover_destination(self) -> None:
        self.write_workflow("consumer", ((self.policy, [self.sections[0], self.sections[2]]),),
                            (("composite", self.condition, self.policy, [self.sections[3]]),))
        self.obligations(["obligation-unreachable"])

    def test_missing_destination_file_and_heading_have_specific_findings(self) -> None:
        for destination in ({"path": "rules/missing.md", "section": "## Action"},
                            {"path": self.policy, "section": "## Missing"}):
            with self.subTest(destination=destination):
                self.rows[2].update(disposition="moved", destination=destination)
                self.obligations(["obligation-destination-missing"])

    def test_ambiguous_destination_heading_is_not_accepted_as_coverage(self) -> None:
        self.write_rule("contract-duplicate", body="## Target\nOne.\n## Target\nTwo.\n")
        self.write_workflow("consumer", ((self.policy, None), ("rules/contract-duplicate.md", None)))
        self.rows[0].update(disposition="moved", destination={"path": "rules/contract-duplicate.md", "section": "## Target"})
        self.obligations(["obligation-destination-missing"])

    def test_each_consumer_must_reach_destination(self) -> None:
        self.write_workflow("other-consumer")
        self.rows[0]["consumers"].append("other-consumer")
        self.obligations(["obligation-unreachable"])
        self.write_workflow("other-consumer", ((self.policy, [self.sections[0]]),))
        self.obligations()

    def test_mandatory_closure_satisfies_a_conditional_map_row(self) -> None:
        self.write_workflow("consumer", ((self.policy, None),))
        self.obligations()

    def test_conditional_branch_follows_transitive_mandatory_declarations(self) -> None:
        self.write_rule("contract-bridge", ((self.policy, [self.sections[3]]),))
        self.write_workflow("consumer", ((self.policy, list(self.sections[:3])),),
                            (("composite", self.condition, "rules/contract-bridge.md", None),))
        self.obligations()

    def test_nested_conditional_branch_retains_its_own_condition(self) -> None:
        self.write_rule("contract-bridge", conditional=(("inner", self.condition, self.policy, [self.sections[3]]),))
        self.write_workflow("consumer", ((self.policy, list(self.sections[:3])),),
                            (("outer", "task.flow == quick", "rules/contract-bridge.md", None),))
        self.obligations()

    def test_conditional_branch_of_always_rule_reaches_each_consumer(self) -> None:
        self.write_rule("contract-global-branch", conditional=(("composite", self.condition, self.policy, [self.sections[3]]),), load="always")
        self.write_workflow("consumer", ((self.policy, list(self.sections[:3])),))
        self.obligations()

    def test_whole_file_destination_requires_whole_file_coverage(self) -> None:
        self.rows[0].update(disposition="moved", destination={"path": self.policy})
        self.obligations(["obligation-unreachable"])
        self.write_workflow("consumer", ((self.policy, None),))
        self.obligations()

    def test_parent_extent_covers_nested_destination_but_child_does_not_cover_parent(self) -> None:
        self.write_rule("contract-nested", body="## Parent\nIntro.\n### Child\nApply.\n## Other\nEnd.\n")
        self.rows[0].update(disposition="moved", destination={"path": "rules/contract-nested.md", "section": "## Parent → ### Child"})
        self.write_workflow("consumer", ((self.policy, None), ("rules/contract-nested.md", ["## Parent"])))
        self.obligations()
        self.rows[0]["destination"]["section"] = "## Parent"
        self.write_workflow("consumer", ((self.policy, None), ("rules/contract-nested.md", ["## Parent → ### Child"])))
        self.obligations(["obligation-unreachable"])

    def test_alias_destination_uses_canonical_coverage_without_duplicate_reads(self) -> None:
        (self.root / "rules/contract-alias.md").symlink_to("contract-policy.md")
        self.rows[0].update(disposition="moved", destination={"path": "rules/contract-alias.md", "section": self.sections[0]})
        self.obligations()

    def test_explanatory_removal_deduplication_and_on_demand_are_valid(self) -> None:
        self.rows[4].update(disposition="removed", reason="The outdated example is no longer useful.")
        del self.rows[4]["destination"]
        self.obligations()
        self.rows[4].update(disposition="deduplicated", reason="The canonical explanation survives.",
                            destination={"path": self.policy, "section": self.sections[0]})
        self.obligations()

    def test_five_invalid_rows_report_one_field_finding_per_row(self) -> None:
        self.rows[1]["id"] = self.rows[0]["id"]
        self.rows[2]["kind"] = "unknown"
        self.rows[3].update(kind="history", disposition="removed", reason=None)
        self.rows[3].pop("destination")
        self.rows[4].update(disposition="moved")
        self.rows[4].pop("destination")
        self.rows[0]["consumers"] = []
        self.obligations(["map-invalid"] * 5)

    def test_schema_errors_and_invalid_map_json_return_two_without_partial_output(self) -> None:
        self.obligations()
        for data in ("not JSON", "[]", '{"schema_version":2,"rows":[]}', '{"schema_version":true,"rows":[]}'):
            with self.subTest(data=data):
                self.map_path.write_text(data, encoding="utf-8")
                result = self.cli("obligations", "--map", str(self.map_path), "--baseline", str(self.baseline),
                                  "--format", "json", expected=2)
                self.assertEqual(result.stdout, "")
                self.assertTrue(result.stderr.strip())

    def test_map_missing_and_unreadable_as_file_return_io_error(self) -> None:
        self.obligations()
        for path in (self.directory / "missing-map.json", self.directory):
            with self.subTest(path=path):
                result = self.cli("obligations", "--map", str(path), "--baseline", str(self.baseline), expected=3)
                self.assertEqual(result.stdout, "")
                self.assertIn("io-error:", result.stderr)

    def test_obligations_lifecycle_requires_map_baseline_and_supported_options(self) -> None:
        self.obligations()
        for arguments in (("obligations",), ("obligations", "--map", str(self.map_path)),
                          ("obligations", "--baseline", str(self.baseline)),
                          ("obligations", "--map", str(self.map_path), "--baseline", str(self.baseline), "--dry-run")):
            with self.subTest(arguments=arguments):
                result = self.cli(*arguments, expected=2)
                self.assertEqual(result.stdout, "")

    def test_unrelated_check_only_defects_do_not_fail_obligation_validation(self) -> None:
        self.append("workflows/spec-run.md", "Load `contract-unreachable`.\n")
        with (self.baseline / "workflows/spec-run.md").open("a") as stream:
            stream.write("Load `contract-unreachable`.\n")
        self.write_rule("contract-unreachable", body="## Policy\n" + "word " * 500)
        self.obligations()

    def test_consumer_declaration_defect_is_reported_with_coverage_failure(self) -> None:
        self.write_workflow("consumer", (("rules/missing.md", None), (self.policy, None)))
        self.obligations(["target-missing"])

    def test_changed_sections_ignore_unchanged_front_matter_and_out_of_scope_sources(self) -> None:
        shutil.copy2(self.baseline / self.policy, self.root / self.policy)
        self.append("harness/claude/capabilities.md", "adapter: changed\n")
        self.write("rules/reference/background.md", "## Background\nNew reference.\n")
        text = (self.root / self.policy).read_text().replace("description: Apply policy", "description: Updated metadata")
        self.write(self.policy, text)
        self.obligations(changed=0, rows=[])

    def test_rule_load_change_requires_preamble_and_every_level_two_section(self) -> None:
        self.load_change()
        document = self.obligations(["obligation-section-unmapped"] * 3, changed=3, rows=[])
        for section in ("(preamble)", "## A", "## B"):
            self.assertEqual(sum(section in item["detail"] for item in document["findings"]), 1)
        self.obligations(changed=3)

    def test_unchanged_rule_load_mode_requires_no_rows(self) -> None:
        self.load_change("always")
        self.obligations(changed=0, rows=[])

    def test_load_change_without_narrowing_has_one_scope_finding_per_row(self) -> None:
        self.load_change()
        for row in self.rows:
            row["narrowing"] = None
        self.obligations(["obligation-scope-narrowed"] * 3, changed=3)

    def test_every_workflow_consumer_still_requires_explicit_scope_narrowing(self) -> None:
        self.load_change()
        self.write_workflow("another-consumer", (("rules/contract-global.md", None),))
        self.rows[1]["narrowing"] = None
        for row in self.rows:
            row["consumers"].append("another-consumer")
        self.obligations(["obligation-scope-narrowed"], changed=3)
        self.rows[1]["narrowing"] = "The policy only applies while a workflow runs."
        self.obligations(changed=3)

    def test_omitted_narrowing_equals_null_for_a_global_obligation(self) -> None:
        self.load_change()
        self.rows[1].pop("narrowing")
        self.obligations(["obligation-scope-narrowed"], changed=3)

    def test_always_reach_needs_no_narrowing_and_may_have_no_consumers(self) -> None:
        self.load_change("always")
        for row in self.rows:
            row.update(load_condition="always", consumers=[], narrowing=None)
        self.obligations(changed=0)

    def test_explanatory_rows_do_not_require_narrowing(self) -> None:
        self.load_change()
        for row in self.rows:
            row.update(kind="rationale", load_condition="on-demand", consumers=[], narrowing=None)
        self.obligations(changed=3)

    def test_baseline_always_on_obligation_requires_narrowing(self) -> None:
        path = "harness/claude/always-on.md"
        with (self.baseline / path).open("a") as stream:
            stream.write("## Commit policy\nNever modify published history.\n")
        self.append(path, "## Commit policy\nApply the workflow commit policy.\n")
        row = self.row(6, "## Commit policy", kind="prohibition", path=path)
        row.update(disposition="moved", destination={"path": self.policy, "section": self.sections[0]})
        self.rows.append(row)
        self.obligations(["obligation-scope-narrowed"], changed=6)
        row["narrowing"] = "The consumer owns commit creation."
        self.obligations(changed=6)

    def test_always_destination_must_be_covered_for_every_harness(self) -> None:
        self.write("harness/codex/deploy.env", "skills_dir=$HOME/.codex/skills\nalways_on_path=$HOME/.codex/AGENTS.md\nproject_skills_link_dir=.agents/skills\n")
        self.write("harness/codex/always-on.md", "Load `contract-loads` at session start.\n## Policy\nApply policy.\n")
        self.write("harness/codex/capabilities.md", "hooks: no\n")
        self.rows[0].update(disposition="moved", load_condition="always", consumers=[],
                            destination={"path": "harness/codex/always-on.md", "section": "## Policy"})
        self.obligations(["obligation-unreachable"])

    def test_deleted_baseline_files_map_all_sections_in_all_source_namespaces(self) -> None:
        paths = ("rules/contract-deleted.md", "workflows/deleted.md", "principles/deleted.md",
                 "harness/claude/always-on.md")
        for path in paths:
            target = self.baseline / path
            target.parent.mkdir(parents=True, exist_ok=True)
            header = "---\ndescription: Historical text\n"
            if path.startswith("rules/"):
                header += "load: on-demand\n"
            elif path.startswith("workflows/"):
                header += load_block()
            target.write_text(header + "---\nPreamble.\n## One\nOld.\n## Two\nOld.\n", encoding="utf-8")
            if (self.root / path).exists():
                (self.root / path).unlink()
        # Keep the current harness valid while its baseline sections have disappeared.
        self.write("harness/claude/always-on.md", "Load `contract-loads` at session start.\n\nhooks: no\n")
        self.obligations(["obligation-section-unmapped"] * 12, changed=17)

    def test_changed_section_bytes_preserve_crlf_and_ignore_fenced_headings(self) -> None:
        body = b"---\ndescription: Explain policy\nload: on-demand\n---\nPreamble.\n## A\r\nOld.\r\n```text\r\n## Fake\r\n```\r\n## B\r\nSame.\r\n"
        path = "rules/contract-bytes.md"
        (self.baseline / path).write_bytes(body)
        self.write(path, body.replace(b"Old.\r\n", b"Old.\n"))
        document = self.obligations(["obligation-section-unmapped"], changed=6)
        self.assertIn("## A", document["findings"][0]["detail"])

    def test_off_root_baseline_and_destination_links_are_never_read(self) -> None:
        self.obligations()
        outside = self.directory / "outside.md"
        os.mkfifo(outside)
        (self.baseline / "rules/contract-external.md").symlink_to(outside)
        result = self.document("obligations", "--map", str(self.map_path), "--baseline", str(self.baseline), expected=1)
        self.assertIn("symlink-escape", [item["code"] for item in result["findings"]])
        (self.baseline / "rules/contract-external.md").unlink()
        (self.root / "rules/contract-external.md").symlink_to(outside)
        self.rows[0].update(disposition="moved", destination={"path": "rules/contract-external.md", "section": "## A"})
        self.map_path.write_text(json.dumps(self.map_data()), encoding="utf-8")
        result = self.document("obligations", "--map", str(self.map_path), "--baseline", str(self.baseline), expected=1)
        self.assertIn("symlink-escape", [item["code"] for item in result["findings"]])
        self.assertFalse(result["passed"])


OBLIGATION_ROW_DEFECTS = {
    "identifier": ("id", "OBL-1"),
    "statement": ("statement", ""),
    "kind": ("kind", "unknown"),
    "source_path": ("source", {"path": "rules/missing.md", "section": "## Action"}),
    "source_section": ("source", {"path": "rules/contract-policy.md", "section": "### Invalid"}),
    "disposition": ("disposition", "unknown"),
    "rewritten_destination": ("destination", {"path": "rules/contract-policy.md", "section": "## Stop"}),
    "consumers_empty": ("consumers", []),
    "consumer_unknown": ("consumers", ["missing-consumer"]),
    "consumer_type": ("consumers", "consumer"),
    "on_demand_obligation": ("load_condition", "on-demand"),
    "invalid_condition": ("load_condition", "leaf.type = composite"),
    "unknown_condition_feature": ("load_condition", "unknown.type == leaf"),
    "verification": ("verification", ""),
    "unexpected_reason": ("reason", "Not null for a rewritten row."),
    "empty_narrowing": ("narrowing", ""),
    "invalid_narrowing": ("narrowing", False),
}


def obligation_row_defect_test(field: str, value):
    def test(self: ObligationFixture) -> None:
        row = copy.deepcopy(self.rows[2])
        row["id"] = "OBL-006"
        row[field] = copy.deepcopy(value)
        self.rows.append(row)
        self.obligations(["map-invalid"])
    return test


for label, (field, value) in OBLIGATION_ROW_DEFECTS.items():
    setattr(ObligationCoverageTests, f"test_invalid_map_row_{label}", obligation_row_defect_test(field, value))


class ReadOnlyCommandTests(EvidenceFixture):
    def snapshot(self) -> dict:
        result = {}
        for path in [self.directory, *sorted(self.directory.rglob("*"))]:
            metadata = path.lstat()
            contents = path.read_bytes() if stat.S_ISREG(metadata.st_mode) else (
                os.readlink(path) if stat.S_ISLNK(metadata.st_mode) else None)
            result[str(path.relative_to(self.directory))] = (metadata.st_mode, metadata.st_mtime_ns, contents)
        return result

    def test_every_command_is_byte_deterministic_and_preserves_all_fixture_metadata(self) -> None:
        reference = self.make("task:report.md", "## Result").stdout.rstrip("\n")
        baseline = self.directory / "baseline"
        shutil.copytree(self.root, baseline)
        map_path = self.directory / "map.json"
        map_path.write_text(json.dumps({"schema_version": 1, "baseline_revision": "b" * 40, "rows": []}), encoding="utf-8")
        before, after = self.directory / "before.json", self.directory / "after.json"
        before.write_text(json.dumps(comparable_record()), encoding="utf-8")
        after.write_text(json.dumps(comparable_record(500)), encoding="utf-8")
        environment = {"PATH": TOOLS["RESTRICTED_PATH"], "HOME": str(self.directory / "home"),
                       "XDG_CONFIG_HOME": str(self.directory / "config"), "XDG_STATE_HOME": str(self.directory / "state"),
                       "LC_ALL": "C.UTF-8"}
        environment.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_SYSTEM="/dev/null", GIT_CONFIG_GLOBAL="/dev/null")
        for arguments in (("init", "--quiet", "--template="), ("add", "."),
                          ("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "-c", "core.hooksPath=/dev/null", "commit", "--quiet", "-m", "test: Create fixture")):
            result = subprocess.run(["git", *arguments], cwd=self.root, env=environment, capture_output=True, check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
        index = self.root / ".git/index"
        self.assertTrue(index.is_file())
        (self.work / "report.md").chmod(0o440)
        commands = (
            ("check", "--root", str(self.root), "--format", "json"),
            ("measure", "--workflow", "spec-run", "--root", str(self.root), "--format", "json"),
            ("compare", "--before", str(before), "--after", str(after), "--format", "json"),
            ("obligations", "--map", str(map_path), "--baseline", str(baseline), "--root", str(self.root), "--format", "json"),
            ("evidence", "make", "--path", "work:report.md", "--work", str(self.work)),
            ("evidence", "verify", reference, "--task", str(self.task)),
        )
        original = self.snapshot()
        for arguments in commands:
            with self.subTest(command=arguments[0:2]):
                outputs = []
                for _ in range(2):
                    result = subprocess.run(["bash", str(LAUNCHER), *arguments], cwd=self.directory,
                                            env=environment, capture_output=True, timeout=10, check=False)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(self.snapshot(), original)
                    outputs.append(result.stdout)
                self.assertEqual(outputs[0], outputs[1])

    def test_evidence_and_obligations_do_not_expand_process_or_import_capabilities(self) -> None:
        self.make()
        tree = ast.parse(ENGINE.read_text(encoding="utf-8"))
        forbidden = {"socket", "ssl", "http", "urllib", "ftplib", "smtplib", "yaml"}
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                self.assertFalse({alias.name.split(".")[0] for alias in node.names} & forbidden)
            if isinstance(node, ast.ImportFrom):
                self.assertNotIn((node.module or "").split(".")[0], forbidden)
            if isinstance(node, ast.Call):
                self.assertFalse(isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"})
        process_functions = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                calls = [item for item in ast.walk(node) if isinstance(item, ast.Call)
                         and isinstance(item.func, ast.Attribute) and isinstance(item.func.value, ast.Name)
                         and item.func.value.id == "subprocess"]
                if calls:
                    process_functions.append(ast.get_source_segment(ENGINE.read_text(encoding="utf-8"), node))
        self.assertTrue(process_functions)
        for source in process_functions:
            self.assertIn('"rev-parse"', source)
            self.assertIn('"status"', source)
        self.assertIn('"GIT_OPTIONAL_LOCKS": "0"', ENGINE.read_text(encoding="utf-8"))


class ObligationInputBoundaryTests(ObligationFixture):
    def test_invalid_map_metadata_and_row_container_are_findings(self) -> None:
        self.obligations()
        for key, value in (("baseline_revision", "b" * 39), ("baseline_revision", "B" * 40),
                           ("baseline_revision", None), ("rows", None), ("rows", {})):
            with self.subTest(key=key, value=value):
                document = self.map_data()
                document[key] = value
                self.map_path.write_text(json.dumps(document), encoding="utf-8")
                result = self.document("obligations", "--map", str(self.map_path), "--baseline", str(self.baseline), expected=1)
                self.assertFalse(result["passed"])
                self.assertIn("map-invalid", [item["code"] for item in result["findings"]])

    def test_legacy_map_rows_may_omit_optional_narrowing(self) -> None:
        for row in self.rows:
            row.pop("narrowing")
        self.obligations()

    def test_missing_required_row_fields_are_all_reported_without_tracebacks(self) -> None:
        self.obligations()
        for field in ("id", "kind", "statement", "source", "disposition", "destination", "consumers", "load_condition", "verification", "reason"):
            with self.subTest(field=field):
                row = copy.deepcopy(self.rows[2])
                row["id"] = "OBL-006"
                del row[field]
                self.obligations(["map-invalid"], rows=[*self.rows, row])

    def test_non_object_rows_report_each_invalid_row_and_preserve_other_validation(self) -> None:
        self.obligations(["map-invalid"] * 3, rows=[*self.rows, None, "invalid", []])

    def test_map_paths_cannot_escape_into_external_fifo_sources(self) -> None:
        self.obligations()
        external = self.directory / "outside.md"
        os.mkfifo(external)
        for location in ("source", "destination"):
            for path in (str(external), "../outside.md"):
                with self.subTest(location=location, path=path):
                    row = copy.deepcopy(self.rows[2])
                    row.update(id="OBL-006", disposition="moved")
                    row[location] = {"path": path, "section": "## Action"}
                    self.obligations(["map-invalid"], rows=[*self.rows, row])

    def test_load_mode_change_counts_empty_preamble_and_empty_sections(self) -> None:
        path = "rules/contract-empty.md"
        self.write_rule("contract-empty", body="## A\n## B\n", load="always")
        self.write_workflow("empty-consumer", ((path, None),))
        shutil.copytree(self.root, self.baseline, dirs_exist_ok=True)
        self.write_rule("contract-empty", body="## A\n## B\n", load="on-demand")
        self.obligations(["obligation-section-unmapped"] * 3, changed=3, rows=[])

    def test_renamed_baseline_heading_is_changed_even_when_body_is_identical(self) -> None:
        shutil.copy2(self.baseline / self.policy, self.root / self.policy)
        text = (self.root / self.policy).read_text().replace("## Action", "## Revised action")
        self.write(self.policy, text)
        self.write_workflow("consumer", ((self.policy, None),))
        row = self.row(1, "## Action")
        row.update(disposition="moved", destination={"path": self.policy, "section": "## Revised action"})
        self.obligations(changed=1, rows=[row])

    def test_text_and_json_obligation_modes_share_outcomes(self) -> None:
        self.obligations()
        result = self.cli("obligations", "--map", str(self.map_path), "--baseline", str(self.baseline))
        self.assertTrue(result.stdout.strip())
        self.obligations(["obligation-section-unmapped"], rows=self.rows[:-1])
        result = self.cli("obligations", "--map", str(self.map_path), "--baseline", str(self.baseline), expected=1)
        self.assertIn("obligation-section-unmapped", result.stdout)


class EvidenceFailureAuditTests(EvidenceFixture):
    def test_failure_outputs_are_deterministic_and_do_not_modify_any_input(self) -> None:
        reference = self.make().stdout.rstrip("\n")
        digest = hashlib.sha256(self.report_bytes).hexdigest()
        commands = (
            (1, ("evidence", "verify", reference.replace(digest, "0" * 64), "--work", str(self.work))),
            (1, ("evidence", "make", "--path", "task:missing.md", "--task", str(self.task))),
            (2, ("evidence", "verify", reference.replace("text@1", "bin@1"), "--work", str(self.work))),
            (2, ("evidence", "make", "--path", "work:../report.md", "--work", str(self.work))),
        )
        def snapshot() -> dict:
            return {str(path.relative_to(self.directory)): (path.stat().st_mode, path.stat().st_mtime_ns,
                    path.read_bytes() if path.is_file() else None)
                    for path in [self.directory, *sorted(self.directory.rglob("*"))]}
        original = snapshot()
        for code, arguments in commands:
            with self.subTest(arguments=arguments):
                results = [self.cli(*arguments, expected=code, root=False) for _ in range(2)]
                for result in results:
                    self.unavailable(result)
                self.assertEqual(results[0].stdout, results[1].stdout)
                self.assertEqual(results[0].stderr, results[1].stderr)
                self.assertEqual(snapshot(), original)

    def test_unavailable_runtime_never_accepts_a_previous_reference(self) -> None:
        reference = self.make().stdout.rstrip("\n")
        binaries = self.directory / "restricted-bin"
        binaries.mkdir()
        (binaries / "bash").symlink_to(TOOLS["BASH"])
        (binaries / "dirname").symlink_to("/usr/bin/dirname")
        result = self.cli("evidence", "verify", reference, "--work", str(self.work), root=False,
                          expected=3, environment={"PATH": str(binaries)})
        self.assertEqual(result.stdout, "")
        self.assertEqual(len(result.stderr.splitlines()), 1)
        self.assertIn("python", result.stderr.lower())


# Review cases distinguish baseline path obligations from physical graph identity.
class ObligationPathRepairTests(ObligationFixture):
    def alias_policy(self) -> tuple[str, str, str]:
        owner = "rules/contract-owner.md"
        alias = "rules/contract-alias.md"
        body = "Original preamble.\n## First\nOriginal first.\n## Second\nOriginal second.\n"
        self.write_rule("contract-owner", body=body)
        (self.baseline / owner).write_bytes((self.root / owner).read_bytes())
        (self.baseline / alias).symlink_to("contract-owner.md")
        (self.root / alias).symlink_to("contract-owner.md")
        self.write_workflow("consumer", ((self.policy, None), (owner, None), (alias, None)))
        measurement = self.measure("consumer")
        files = measurement["results"][0]["files"]
        self.assertEqual(sum(row["path"] == owner for row in files), 1)
        self.assertNotIn(alias, [row["path"] for row in files])
        self.assertEqual(self.file_record(measurement, owner)["bytes"], len((self.root / owner).read_bytes()))
        return owner, alias, body

    def alias_rows(self, source: str, destination: str, *, disposition: str = "moved", start: int = 6) -> list[dict]:
        rows = []
        for index, section in enumerate(("(preamble)", "## First", "## Second"), start):
            row = self.row(index, section, path=source)
            target = {"path": destination}
            if section != "(preamble)":
                target["section"] = section
            row.update(disposition=disposition, destination=target)
            rows.append(row)
        return rows

    def test_removed_alias_requires_its_own_preamble_and_heading_rows(self) -> None:
        owner, alias, _ = self.alias_policy()
        (self.root / alias).unlink()
        self.write_workflow("consumer", ((self.policy, None), (owner, None)))
        document = self.obligations(["obligation-section-unmapped"] * 3, changed=8)
        self.assertEqual([item["path"] for item in document["findings"]], [alias] * 3)
        for section in ("(preamble)", "## First", "## Second"):
            self.assertEqual(sum(section in item["detail"] for item in document["findings"]), 1)
        # Rows for an unchanged physical owner cannot stand in for the removed path.
        owner_rows = self.alias_rows(owner, owner, disposition="rewritten")
        self.obligations(["obligation-section-unmapped"] * 3, changed=8, rows=[*self.rows, *owner_rows])
        self.obligations(changed=8, rows=[*self.rows, *self.alias_rows(alias, owner)])

    def test_alias_replaced_by_regular_file_compares_bytes_at_the_same_path(self) -> None:
        owner, alias, body = self.alias_policy()
        original_owner = (self.root / owner).read_bytes()
        (self.root / alias).unlink()
        self.write_rule("contract-alias", body=body.replace("Original", "Updated"))
        document = self.obligations(["obligation-section-unmapped"] * 3, changed=8)
        self.assertEqual([item["path"] for item in document["findings"]], [alias] * 3)
        self.assertEqual((self.root / owner).read_bytes(), original_owner)
        self.obligations(changed=8, rows=[*self.rows, *self.alias_rows(alias, alias, disposition="rewritten")])

    def test_redirected_alias_compares_sections_without_replacing_its_original_owner(self) -> None:
        owner, alias, body = self.alias_policy()
        original_owner = (self.root / owner).read_bytes()
        self.write_rule("contract-replacement", body=body.replace("Original", "Updated"))
        (self.root / alias).unlink()
        (self.root / alias).symlink_to("contract-replacement.md")
        document = self.obligations(["obligation-section-unmapped"] * 3, changed=8)
        self.assertEqual([item["path"] for item in document["findings"]], [alias] * 3)
        self.assertEqual((self.root / owner).read_bytes(), original_owner)
        self.obligations(changed=8, rows=[*self.rows, *self.alias_rows(alias, alias, disposition="rewritten")])
        measurement = self.measure("consumer")
        files = measurement["results"][0]["files"]
        self.assertEqual(sum(row["path"] == "rules/contract-replacement.md" for row in files), 1)
        self.assertNotIn(alias, [row["path"] for row in files])

    def test_unregistered_baseline_always_on_files_still_require_section_mapping(self) -> None:
        path = "harness/retired/always-on.md"
        target = self.baseline / path
        target.parent.mkdir(parents=True)
        target.write_text("Historical session policy.\n## Commits\nKeep published history.\n", encoding="utf-8")
        self.write(path, target.read_bytes())
        self.assertEqual([row["harness"] for row in self.measure()["results"]], ["claude"])
        (self.root / path).unlink()
        document = self.obligations(["obligation-section-unmapped"] * 2, changed=7)
        self.assertEqual([item["path"] for item in document["findings"]], [path] * 2)
        rows = []
        for number, section in enumerate(("(preamble)", "## Commits"), 6):
            row = self.row(number, section, path=path)
            row.update(disposition="moved", destination={"path": self.policy, "section": "## Action"},
                       narrowing="The consumer now owns this historical session policy.")
            rows.append(row)
        self.obligations(changed=7, rows=[*self.rows, *rows])
        self.assertEqual([row["harness"] for row in self.measure()["results"]], ["claude"])


class ConditionalBranchRepairTests(ObligationFixture):
    def test_nested_identical_conditions_cannot_pool_partial_branch_coverage(self) -> None:
        principle = "principles/branch-policy.md"
        self.write(principle, "## First\nFirst half.\n## Second\nSecond half.\n")
        self.write_rule("contract-bridge", ((principle, ["## First"]),),
                        (("inner", self.condition, principle, ["## Second"]),))
        self.write_workflow("consumer", ((self.policy, None),),
                            (("outer", self.condition, "rules/contract-bridge.md", None),))
        self.rows[0].update(disposition="moved", load_condition=self.condition, destination={"path": principle})
        self.obligations(["obligation-unreachable"])
        # Each edge's own complete scope remains independently reachable.
        for section in ("## First", "## Second"):
            with self.subTest(section=section):
                self.rows[0]["destination"] = {"path": principle, "section": section}
                self.obligations()
        self.rows[0]["destination"] = {"path": principle}
        self.write_rule("contract-bridge", ((principle, ["## First"]),),
                        (("inner", self.condition, principle, None),))
        self.write_workflow("consumer", ((self.policy, None),),
                            (("outer", "task.flow == quick", "rules/contract-bridge.md", None),))
        self.obligations()
        self.write_rule("contract-bridge", ((principle, None),))
        self.write_workflow("consumer", ((self.policy, None),),
                            (("outer", self.condition, "rules/contract-bridge.md", None),))
        self.obligations()


class EvidenceRunDigestRepairTests(EvidenceFixture):
    def test_human_run_digest_is_not_referenceable_by_make_or_verify(self) -> None:
        data = b"# Run digest\nCompleted the recorded steps.\n"
        target = self.work / "logs/runs/session.md"
        target.parent.mkdir(parents=True)
        target.write_bytes(data)
        path = "work:logs/runs/session.md"
        for operation in ("make", "verify"):
            with self.subTest(operation=operation):
                result = (self.make(path, expected=2) if operation == "make" else
                          self.verify(self.reference(path, data=data), expected=2))
                self.unavailable(result)
        # Ordinary Markdown evidence remains admissible outside the run store.
        (self.task / "summary.md").write_bytes(data)
        reference = self.make("task:summary.md").stdout.rstrip("\n")
        self.verify(reference)

    def test_human_run_digest_aliases_cannot_bypass_evidence_exclusion(self) -> None:
        data = b"# Run digest\nCompleted the recorded steps.\n"
        target = self.work / "logs/runs/session.md"
        target.parent.mkdir(parents=True)
        target.write_bytes(data)
        (self.work / "digest.md").symlink_to("logs/runs/session.md")
        ordinary = self.work / "ordinary.md"
        ordinary.write_bytes(data)
        (self.work / "logs/runs/alias.md").symlink_to("../../ordinary.md")
        for path in ("work:digest.md", "work:logs/runs/alias.md"):
            for operation in ("make", "verify"):
                with self.subTest(path=path, operation=operation):
                    result = (self.make(path, expected=2) if operation == "make" else
                              self.verify(self.reference(path, data=data), expected=2))
                    self.unavailable(result)


class DeliveredInstructionLoadingTests(unittest.TestCase):
    """Check the delivered source without freezing later instruction reorganizations."""

    def source_document(self, *arguments: str) -> tuple[int, dict]:
        environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        environment.update(PATH=TOOLS["RESTRICTED_PATH"], LC_ALL="C.UTF-8", PYTHONDONTWRITEBYTECODE="1")
        result = subprocess.run(
            ["bash", str(LAUNCHER), *arguments, "--root", str(SOURCE), "--format", "json"],
            cwd=SOURCE, env=environment, capture_output=True, text=True, timeout=30, check=False,
        )
        self.assertIn(result.returncode, (0, 1), result.stderr + result.stdout)
        document = json.loads(result.stdout)
        self.assertIsInstance(document, dict)
        return result.returncode, document

    def test_every_delivered_workflow_declares_loading_and_cites_runtime_resolution(self) -> None:
        validator = runpy.run_path(str(ENGINE))["validate_load_declaration"]
        workflows = sorted((SOURCE / "workflows").glob("*.md"))
        self.assertGreater(len(workflows), 0)
        findings = [finding for path in workflows
                    for finding in validator(SOURCE, path.relative_to(SOURCE).as_posix())]
        _, document = self.source_document("check")
        findings.extend(finding for finding in document["findings"]
                        if finding["code"] == "loads-not-cited")
        self.assertEqual(findings, [])

    def test_delivered_textual_loads_and_global_rule_names_have_declared_reach(self) -> None:
        _, document = self.source_document("check")
        inventory_codes = {
            "textual-load-undeclared", "instruction-source-ambiguous",
            "always-on-rule-not-named",
        }
        findings = [finding for finding in document["findings"]
                    if finding["code"] in inventory_codes]
        self.assertEqual(findings, [])

    def assert_complete_workflow_measurement(self, identifier: str) -> None:
        code, document = self.source_document("measure", "--workflow", identifier)
        self.assertEqual((code, document["complete"], document["findings"]), (0, True, []))
        self.assertEqual(document["cycles"], [])
        self.assertEqual(document["workflow_id"], identifier)
        self.assertEqual(document["engine_sha256"], hashlib.sha256(ENGINE.read_bytes()).hexdigest())
        harnesses = sorted(path.parent.name for path in (SOURCE / "harness").glob("*/deploy.env"))
        self.assertGreater(len(harnesses), 0)
        self.assertEqual([row["harness"] for row in document["results"]], harnesses)
        for row in document["results"]:
            with self.subTest(harness=row["harness"]):
                for key in COUNT_KEYS:
                    self.assertIs(type(row[key]), int, key)
                    self.assertGreaterEqual(row[key], 0, key)
                self.assertGreater(row["mandatory_words"], 0)
                paths = [entry["path"] for entry in row["files"]]
                self.assertIn(f"workflows/{identifier}.md", paths)
                self.assertEqual(paths, sorted(set(paths)))
                for entry in row["files"]:
                    contents = (SOURCE / entry["path"]).read_bytes()
                    self.assertEqual((entry["sha256"], entry["bytes"], entry["words"]),
                                     (hashlib.sha256(contents).hexdigest(), len(contents),
                                      len(contents.decode("utf-8").split())))

    def test_delivered_atomic_tests_measurement_is_complete_for_every_harness(self) -> None:
        self.assert_complete_workflow_measurement("atomic-execution-tests")

    def test_delivered_atomic_implementation_measurement_is_complete_for_every_harness(self) -> None:
        self.assert_complete_workflow_measurement("atomic-execution-implement")


class DeliveredReportContractTests(unittest.TestCase):
    """Apply the existing checker to shipped reports, preserving lifecycle gates."""

    source_document = DeliveredInstructionLoadingTests.source_document

    def report_lines(self, heading: str) -> list[str]:
        path = SOURCE / "rules/contract-reports.md"
        self.assertTrue(path.is_file(), "The delivered canonical report rule is missing.")
        text = path.read_text(encoding="utf-8")
        engine = runpy.run_path(str(ENGINE))
        regions = engine["resolve_sections"](text, heading)
        self.assertEqual(len(regions), 1, f"Expected one canonical section: {heading}")
        return [line for number, line in engine["body_lines"](text)
                if regions[0].start < number <= regions[0].end]

    def test_delivered_report_forms_have_exact_ordered_field_anchors(self) -> None:
        for boundary, fields in REPORT_FORMS.items():
            with self.subTest(boundary=boundary):
                lines = self.report_lines(f"## {boundary} report")
                self.assertEqual([line for line in lines if line.startswith("Report fields — ")],
                                 [f"Report fields — {boundary}: {fields}"])
        _, document = self.source_document("check")
        self.assertEqual([item for item in document["findings"]
                          if item["code"] == "report-form-anchor-invalid"], [])

    def test_delivered_boundaries_and_coordinator_mandatorily_load_assigned_sections(self) -> None:
        engine = runpy.run_path(str(ENGINE))
        consumers = {identifier: [f"## {boundary} report", "## Consuming reports"]
                     for identifier, boundary in BOUNDARY_FORMS.items()}
        consumers["spec-run"] = ["## Consuming reports"]
        for identifier, headings in consumers.items():
            with self.subTest(workflow=identifier):
                relative = f"workflows/{identifier}.md"
                declaration = engine["parse_load_declaration"](
                    (SOURCE / relative).read_text(encoding="utf-8"), relative)
                entries = [entry for entry in declaration.mandatory
                           if entry.path == "rules/contract-reports.md"]
                self.assertTrue(entries, f"{relative} must declare mandatory report loading.")
                if not any(entry.sections is None for entry in entries):
                    covered = {heading for entry in entries for heading in entry.sections}
                    self.assertTrue(set(headings) <= covered, (relative, headings, covered))
                code, document = self.source_document("measure", "--workflow", identifier)
                self.assertEqual((code, document["complete"], document["findings"]), (0, True, []))
                self.assertTrue(document["results"])
                for result in document["results"]:
                    records = [row for row in result["files"] if row["path"] == "rules/contract-reports.md"]
                    self.assertEqual(len(records), 1, (identifier, result["harness"]))
                    self.assertIn("mandatory", [reason["kind"] for reason in records[0]["reasons"]])
        _, document = self.source_document("check")
        self.assertEqual([item for item in document["findings"]
                          if item["code"] == "report-form-missing"], [])

    def test_delivered_form_citations_preserve_tdd_review_and_handoff_markers(self) -> None:
        markers = {
            "atomic-execution-tests": (
                "T-XX | <name> | atomic-tests: red | atomic-execution: <current> | atomic-validation: <current>",
                "T-XX | <name> | atomic-tests: pinned | atomic-execution: <current> | atomic-validation: <current>",
                "Batch display suppression never bypasses these gates.",
            ),
            "atomic-execution-implement": (
                "T-XX | <name> | atomic-tests: green | atomic-execution: complete | atomic-validation: <current>",
                'Report: "Step 2 (Implementation) complete. Verification: <results>."',
                "Any failure → preserve the entry test status, set `atomic-execution: blocked` and",
            ),
            "atomic-validation-check": (
                "- On **DONE**: do NOT mark `atomic-validation: complete` yet (that happens in `/atomic-validation-close`). Update `last_action: pav-check DONE` and preserve `notes`.",
                "**If NEEDS WORK** → present the list of unmet criteria and bugs to the user. **Stop.** Do not proceed to Step 2.",
                'Report: "Step 1 (Final Check) complete. Verdict: DONE / NEEDS WORK."',
            ),
            "atomic-validation-close": (
                'If `atomic-validation: failed` → **stop**: "Cannot close: verdict is NEEDS WORK."',
                "   - Set `atomic-validation: complete`.",
                "   - Preserve `atomic-tests:` (`green` or `n-a`). Never remove or downgrade it.",
                '6. Report: "Task T-XX closed. Status: reviewed. Parent `plan.md` and `## Subtask Progress` updated (or returned as deltas)."',
            ),
            "spec-run": (
                '   final response. Use the exact retained tuple with `"outcome":"ok","tests":"red"`,',
                "   The GREEN batch must never reuse the RED marker or envelope for its return; retain",
            ),
        }
        engine = runpy.run_path(str(ENGINE))
        for identifier, required in markers.items():
            with self.subTest(workflow=identifier):
                text = (SOURCE / f"workflows/{identifier}.md").read_text(encoding="utf-8")
                for marker in required:
                    self.assertIn(marker, text.splitlines())
                heading = (f"## {BOUNDARY_FORMS[identifier]} report" if identifier in BOUNDARY_FORMS
                           else "## Consuming reports")
                citation = f"`contract-reports → {heading}`"
                self.assertTrue(any(citation in line for _, line in engine["body_lines"](text)), citation)
        _, document = self.source_document("check")
        self.assertEqual([item for item in document["findings"]
                          if item["code"] == "report-form-not-cited"], [])

    def test_delivered_consumer_contract_rejects_truncated_deltas_and_unverified_evidence(self) -> None:
        lines = self.report_lines("## Consuming reports")
        for anchor in REPORT_SHARED:
            with self.subTest(anchor=anchor):
                self.assertEqual(lines.count(anchor), 1)

    def test_delivered_coordinator_checks_reports_before_applying_shared_deltas(self) -> None:
        text = (SOURCE / "workflows/spec-run.md").read_text(encoding="utf-8")
        shared_step = text.split("**4.6 Shared state.**", 1)[1].split("\n---", 1)[0]
        self.assertIn("`contract-reports → ## Consuming reports`", shared_step)
        self.assertIn("Boundary:", shared_step)
        self.assertIn("delta", shared_step)
        self.assertRegex(shared_step.lower(), r"reject|rejection")


    def test_exempt_test_level_renders_the_form_after_skipping_red_steps(self) -> None:
        text = (SOURCE / "workflows/atomic-execution-tests.md").read_text(encoding="utf-8")
        exempt = text.split("**If the gate returns `none`:**", 1)[1].split(
            "For every testable level", 1)[0]
        self.assertIn("atomic-tests: n-a", exempt)
        self.assertIn("Skip Steps 2–4", exempt)
        self.assertTrue("`contract-reports → ## RED report`" in exempt or "## Report" in exempt,
                        "The exempt path must reach the canonical report after skipping RED steps.")

    def test_exempt_coordinator_keeps_the_form_without_red_checkpoint_side_effects(self) -> None:
        text = (SOURCE / "workflows/spec-run.md").read_text(encoding="utf-8")
        exempt = text.split("When the test-level gate returned `none`", 1)[1].split(
            "Follow `contract-git-flow → ## Commits`", 1)[0]
        prose = " ".join(exempt.split())
        self.assertIn("no RED timing row", prose)
        self.assertIn("no RED checkpoint", prose)
        self.assertIn("no `test:` commit", prose)
        self.assertIn("single implementation commit", prose)
        self.assertNotIn("emit no RED report", prose)
        self.assertIn("`contract-reports → ## RED report`", prose)
        self.assertIn("no RED marker", prose)

    def test_exempt_report_values_explicitly_distinguish_legacy_test_fields(self) -> None:
        lines = self.report_lines("## RED report")
        prose = " ".join(lines)
        for value in (
            "Mode: n-a",
            "Expected: not applicable — <justification location>",
            "Observed: not applicable — <justification location>",
            "Test commit: not applicable — <justification location>",
        ):
            with self.subTest(value=value):
                self.assertIn(value, prose)
        self.assertIn("not applicable — pre-TDD task", prose)


class DeliveredGitLoggingStateContractTests(unittest.TestCase):
    """Bound split policy sources while preserving their existing reader contracts."""

    def unique_rule_section(self, heading: str, canonical: str | None = None) -> tuple[Path, str]:
        engine = runpy.run_path(str(ENGINE))
        candidates = [SOURCE / canonical] if canonical else sorted((SOURCE / "rules").glob("*.md"))
        matches = []
        for path in candidates:
            text = path.read_text(encoding="utf-8")
            for section in engine["resolve_sections"](text, heading):
                body = "\n".join(text.splitlines()[section.start - 1:section.end])
                matches.append((path, body))
        self.assertEqual(len(matches), 1, f"Expected one normative section: {heading}")
        return matches[0]

    def assert_rule_budgets(self, *paths: Path) -> None:
        oversized = {str(path.relative_to(SOURCE)): len(path.read_text(encoding="utf-8").split())
                     for path in set(paths) if len(path.read_text(encoding="utf-8").split()) > 700}
        self.assertEqual(oversized, {}, "Every canonical and split top-level rule must fit 700 words.")

    def test_compact_git_contract_keeps_grouped_safety_and_owner_approval_readers(self) -> None:
        canonical = SOURCE / "rules/contract-git-flow.md"
        self.assertIn("load: always", canonical.read_text(encoding="utf-8").splitlines())
        owner, section = self.unique_rule_section("## Safety rails")
        lines = section.splitlines()
        self.assertEqual(lines.count("| Operation | Policy | Enforcement |"), 1)
        self.assertEqual(lines.count(
            "Enforcement values for the safety rails: `hook: deny` | `hook: ask` | `hook: allow with restack journal` | `hook: allow with composite journal` | `text only`."), 1)
        rows = [line.split("|")[1:-1] for line in lines if line.startswith("| ")
                and line != "| Operation | Policy | Enforcement |"]
        self.assertEqual(len(rows), 24, "Preserve every existing row alongside verified cleanup.")
        allowed = {"`hook: deny`", "`hook: ask`", "`hook: allow with restack journal`", "`hook: allow with composite journal`", "`text only`"}
        for row in rows:
            self.assertEqual(len(row), 3, row)
            self.assertTrue(all(cell.strip() for cell in row), row)
            self.assertIn(row[2].strip(), allowed)
        expected = {
            "`git push` to a subtask branch": "`text only`",
            "any protected branch": "`hook: ask`",
            "`git push --force`": "`hook: ask`",
            "git push --force-with-lease=refs/heads/<b>:<sha> origin <b>": "`hook: allow with restack journal`",
            "git update-ref -d refs/heads/<child> <full-sha>": "`hook: allow with composite journal`",
            "Branch deletion": "`hook: ask`",
            "`gh pr merge`": "`hook: ask`",
            "`git add -A`": "`hook: deny`",
            "`git rebase` outside": "`hook: ask`",
            "git rebase --onto <new-sha> <old-sha> <branch>": "`hook: allow with restack journal`",
            "`git reset --hard`": "`hook: ask`",
        }
        for operation, enforcement in expected.items():
            matches = [row for row in rows if operation in row[0]]
            self.assertEqual(len(matches), 1, operation)
            self.assertEqual(matches[0][2].strip(), enforcement, operation)
        self.assertIn("owner approval required",
                      " ".join(cell for row in rows if "Branch deletion" in row[0]
                               for cell in row).lower())
        flat = " ".join(section.split())
        for phrase in (
            "### Owner approval protocol", "A `hook: ask` row grants no right",
            "explain in chat: the exact command, which rail it crosses, why it is needed, what can be lost, and how to undo it",
            "Approval covers that one execution only", "A rejection is final for that operation",
            "do not retry or rephrase the command", "`owner-approval-unavailable`",
            "give the owner the explanation and the exact command", "`! <command>`",
            "or gives other instructions", "Never wrap or rephrase a denied command to evade the check.",
        ):
            self.assertIn(phrase, flat)
        self.assert_rule_budgets(canonical, owner)

    def test_compact_run_log_contract_keeps_exact_runtime_and_legacy_vocabulary(self) -> None:
        canonical = SOURCE / "rules/contract-run-log.md"
        self.assertIn("load: always", canonical.read_text(encoding="utf-8").splitlines())
        owner, section = self.unique_rule_section("## Field vocabulary", "rules/contract-run-log.md")
        expected = {
            "count.fields": ["stops", "escalations", "decisions", "questions", "fix_tasks", "amendments", "files"],
            "count.maximum": "9007199254740991",
            "hook.required": ["session_id", "agent_id", "checkpoint_id", "span_start_ms", "span_end_ms", "timing_source", "boundary"],
            "hook.identity_pattern": "^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$",
            "hook.timing_source": ["hook"], "hook.boundary": ["session", "subagent"],
            "hook.span_kind": ["work", "waiting"],
            "run-end.outcome": ["completed", "stopped", "failed", "abandoned"],
            "step.gate": ["pass", "fail", "n-a", "needs-work", "ready"],
            "step.outcome": ["ok", "blocked", "failed", "skipped", "deferred"],
            "step.promoted": ["yes", "no"], "step.synthetic": ["batch-gate", "subtask", "dry-run", "leaf-quality"],
            "step.tests": ["red", "green", "n-a", "failed", "not-run", "pinned"],
            "alias.gate.NEEDS_WORK_EXACT": "needs-work",
            "alias.gate.NEEDS_WORK_PREFIX": "^NEEDS WORK([[:space:]:-].*)$",
            "alias.gate.PASS": "pass", "alias.gate.escalated": "fail",
            "alias.outcome.completed": "ok", "alias.outcome.implemented": "ok",
            "alias.outcome.needs-work": "failed", "alias.outcome.restarted": "failed",
        }
        actual = []
        for line in section.splitlines():
            if not line.startswith("| `"):
                continue
            cells = line.split("|")
            key = cells[1].strip().strip("`")
            if key.startswith(("count.", "hook.", "run-end.", "step.", "alias.")):
                actual.append((key, json.loads(cells[2].strip())))
        self.assertEqual(len(actual), len(expected), "Duplicate or missing canonical vocabulary row.")
        self.assertEqual(dict(actual), expected)
        self.assert_rule_budgets(canonical, owner)

    def test_compact_state_contract_keeps_protected_fields_and_model_guidance(self) -> None:
        canonical = SOURCE / "rules/contract-state-files.md"
        protected_owner, section = self.unique_rule_section("## Protected Sections Contract")
        for marker in (
            "`## Phases`", "`## Task Analysis`", "`## Solution Design`", "`## Model Selection`",
            "`## Repositories`", "`cross_repo_dependencies:`", "`## Subtask Progress`", "`repo:`",
            "`branch:`", "`pr:`", "`state_receipts:`", "`scripts/state-tool.py`",
            "`## Contract Check`", "`## Code Review`", "`## Fix-Tasks`", "`## Deferred`",
            "`## Spec Phases`", "`### Description Amendments`", "`## Contract (quick)`",
            "`## TDD (quick)`", "`## Flow Escalation`", "`## Improvement Proposals (T-XX)`",
            "`## Integration Issues (T-XX)`", "`## Open Questions (batch)`", "`spec_path:`",
            "`flow:`", "`active_phase:`", "`spec_phase_count:`",
        ):
            self.assertIn(marker, section)
        self.assertIn("never be removed, renamed, or summarized", " ".join(section.split()))
        guidance = []
        for path in sorted((SOURCE / "rules").glob("*.md")):
            text = path.read_text(encoding="utf-8")
            for remainder in text.split("```bash model-catalog-guidance\n")[1:]:
                guidance.append((path, remainder.split("\n```", 1)[0]))
        self.assertEqual(len(guidance), 1, "Keep one normative model guidance preflight.")
        self.assertEqual(hashlib.sha256(guidance[0][1].encode("utf-8")).hexdigest(),
                         "47646b51088b559f883df8a9293d43991478be2c69bcc0fa908b3f0ebdfae339")
        self.assert_rule_budgets(canonical, protected_owner, guidance[0][0])

    def test_compact_phase_contract_keeps_canonical_status_templates_and_receipts(self) -> None:
        canonical = SOURCE / "rules/contract-phases.md"
        owner, section = self.unique_rule_section("## Canonical Status Formats", "rules/contract-phases.md")
        expected = [
            "Status values for atomic-execution / atomic-validation: `not-started` | `in-progress` | `complete` | `blocked` | `skipped` | `failed`.",
            "Status values for `atomic-tests`: `not-started` | `red` | `pinned` | `green` | `n-a` | `failed`.",
            "Status values for `rollup`: `not-started` | `in-progress` | `done` | `blocked`.",
            "Status values for `integration-validation`: `not-started` | `in-progress` | `complete` | `failed`.",
        ]
        self.assertEqual([line for line in section.splitlines() if line.startswith("Status values for ")], expected)
        for line in (
            "T-XX | <name> | atomic-tests: <status> | atomic-execution: <status> | atomic-validation: <status>",
            "[composite] T-XX | <name> | rollup: <status> | integration-validation: <status>",
            "  repo: <participating repository directory name — multi-repository orchestrated mode only>",
            "Tool-managed field state_receipts: <operation_id>#<16-hex digest>, … — at most 20 entries, oldest first; written only by scripts/state-tool.py; never edited or removed by hand or by /compress-state.",
        ):
            self.assertEqual(section.splitlines().count(line), 1, line)
        self.assertIn("pre-TDD task, TDD step skipped", section)
        self.assertIn("a block without a `state_receipts:` line is valid", section)
        self.assert_rule_budgets(canonical, owner)


class DeliveredRuleScopeRecoveryTests(unittest.TestCase):
    """Keep ownership, temporal approval gates and relocated references explicit."""

    unique_rule_section = DeliveredGitLoggingStateContractTests.unique_rule_section

    def owner_approval(self) -> str:
        _, body = self.unique_rule_section(
            "## Safety rails → ### Owner approval protocol", "rules/contract-git-flow.md")
        return " ".join(body.split())

    def test_state_preamble_matches_declared_loading_and_current_authorities(self) -> None:
        state = (SOURCE / "rules/contract-state-files.md").read_text(encoding="utf-8")
        preamble = state.split("\n---\n", 1)[1].split("\n## ", 1)[0]
        phases = (SOURCE / "rules/contract-phases.md").read_text(encoding="utf-8")
        modes = [line.removeprefix("load: ") for line in phases.split("\n---\n", 1)[0].splitlines()
                 if line.startswith("load: ")]
        self.assertEqual(len(modes), 1)
        self.assertIn(modes[0], ("always", "on-demand"))
        expected = "always-on" if modes[0] == "always" else "on-demand"
        obsolete = "on-demand" if expected == "always-on" else "always-on"
        defects = []
        if expected not in preamble or obsolete in preamble:
            defects.append(f"The phase-status loading label must be {expected}.")
        for authority in ("contract-task-description", "protocol-autonomous-decision"):
            if authority not in preamble:
                defects.append(f"The moved authority must be identified: {authority}.")
        if "This file owns file responsibilities" in preamble:
            defects.append("The state protection contract must not claim the moved file-role authority.")
        self.assertEqual(defects, [])

    def test_owner_approval_explanation_precedes_the_command(self) -> None:
        approval = self.owner_approval()
        self.assertIn("the exact command, which rail it crosses, why it is needed, "
                      "what can be lost, and how to undo it", approval)
        self.assertRegex(
            approval,
            r"(?i)(?:\bbefore\b[^.!?]*\bcommand\b[^.!?]*\bexplain in chat:|"
            r"\bexplain in chat:[^.!?]*\bbefore\b[^.!?]*\bcommand\b)",
            "The explanation must be required before issuing the command, not merely somewhere in chat.")

    def test_owner_refusal_requires_both_stopping_and_reporting(self) -> None:
        approval = self.owner_approval()
        self.assertIn("A rejection is final for that operation", approval)
        refusal = approval.split("A rejection is final for that operation", 1)[1].split(
            "`owner-approval-unavailable`", 1)[0]
        self.assertIn("do not retry or rephrase the command", refusal)
        self.assertRegex(
            refusal, r"(?i)\b(?:stop\b[^.]*\breport|report\b[^.]*\bstop)\b",
            "A refusal must stop and report before the separate unavailable-approval branch.")

    def test_mode_override_identifies_the_relocated_trust_stop_rule(self) -> None:
        text = (SOURCE / "rules/contract-phase-control.md").read_text(encoding="utf-8")
        marker = "**Workflow-declared mode overrides.**"
        self.assertEqual(text.count(marker), 1)
        override = text.split(marker, 1)[1].split("\n\n", 1)[0]
        self.assertIn("for the duration of that workflow only", override)
        self.assertIn("`contract-execution-control → ## Execution control`", override)
        self.assertNotIn("Trust-mechanism stop rule below", override)


class DeliveredInstructionTierTests(unittest.TestCase):
    """Require bounded, reachable delivered policy and reviewable scoped evidence."""

    source_document = DeliveredInstructionLoadingTests.source_document
    obligation_path = SOURCE / "docs/analysis/2026-12-02-context-tiering-obligations.json"
    summary_path = SOURCE / "docs/analysis/2026-12-02-context-tiering-measurement.md"

    def test_every_delivered_rule_meets_the_hard_word_budget(self) -> None:
        _, document = self.source_document("check")
        self.assertGreater(len(document["rules"]), 0)
        oversized = {row["path"]: row["words"] for row in document["rules"] if row["words"] > 700}
        self.assertEqual(oversized, {}, "Every top-level rule must fit 700 words.")
        self.assertFalse(any(row["code"] == "rule-size-exceeded" for row in document["findings"]))

    def test_every_delivered_harness_closure_meets_the_hard_word_budget(self) -> None:
        _, document = self.source_document("check")
        harnesses = sorted(path.parent.name for path in (SOURCE / "harness").glob("*/deploy.env"))
        self.assertGreater(len(harnesses), 0)
        self.assertEqual([row["harness"] for row in document["harnesses"]], harnesses)
        oversized = {row["harness"]: row["always_on_words"] for row in document["harnesses"]
                     if row["always_on_words"] > 6000}
        self.assertEqual(oversized, {}, "Each harness's complete always-on closure must fit 6000 words.")
        self.assertFalse(any(row["code"] == "always-on-size-exceeded" for row in document["findings"]))

    def test_delivered_instruction_check_accepts_all_active_rule_and_reference_paths(self) -> None:
        code, document = self.source_document("check")
        self.assertEqual((code, document["passed"], document["findings"]), (0, True, []))

    def test_delivered_obligation_map_has_reviewable_scoped_destinations(self) -> None:
        self.assertTrue(self.obligation_path.is_file(), "Deliver the obligation map for the instruction changes.")
        engine = runpy.run_path(str(ENGINE))
        record = engine["read_obligation_map"](self.obligation_path)
        self.assertEqual(set(record), {"schema_version", "baseline_revision", "rows"})
        self.assertEqual(record["baseline_revision"], "c7c7c8b144cb6912fce3241a1bd0ab0cb3606042")
        self.assertIsInstance(record["rows"], list)
        self.assertGreater(len(record["rows"]), 0)
        graph = engine["InstructionGraph"](engine["SourceInputs"](SOURCE))
        reach = engine["ObligationReach"](graph)
        retired_consumer = "pipeline"
        retired_path = f"workflows/{retired_consumer}.md"
        self.assertNotIn(retired_path, graph.sources.names)
        historical_source = (SOURCE / "docs/audits/workflow-retirement-source.txt").read_bytes()
        source_digest = hashlib.sha256(historical_source).hexdigest()
        self.assertEqual(source_digest, "d6d95180243771818f1733712fa50a61ae63fc91cf7d034fc85ddc4822b49b9e")
        historical_inputs = engine["SourceInputs"](SOURCE)
        historical_inputs.names.append(retired_path)
        historical_inputs.paths.append(retired_path)
        historical_inputs.files[retired_path] = engine["SourceFile"](
            historical_source, historical_source.decode("utf-8"), source_digest)
        historical_graph = engine["InstructionGraph"](historical_inputs)
        historical_reach = engine["ObligationReach"](historical_graph)
        identifiers = set()
        narrowed = []
        historical_rows = []
        for row in record["rows"]:
            with self.subTest(row=row.get("id")):
                required = {"id", "kind", "statement", "source", "disposition", "consumers",
                            "load_condition", "verification", "reason"}
                self.assertLessEqual(required, set(row))
                self.assertLessEqual(set(row), required | {"destination", "narrowing"})
                self.assertRegex(row["id"], r"^OBL-[0-9]{3,}$")
                self.assertNotIn(row["id"], identifiers)
                identifiers.add(row["id"])
                self.assertIn(row["kind"], engine["OBLIGATION_KINDS"] | engine["EXPLANATORY_KINDS"])
                self.assertTrue(engine["map_location"](row["source"], source=True), row["source"])
                self.assertIn(row["disposition"], {"rewritten", "moved", "deduplicated", "removed"})
                for field in ("statement", "verification"):
                    self.assertIsInstance(row[field], str)
                    self.assertTrue(row[field].strip())
                self.assertIsInstance(row["consumers"], list)
                active_consumers = [consumer for consumer in row["consumers"] if consumer != retired_consumer]
                has_historical_consumer = retired_consumer in row["consumers"]
                if has_historical_consumer:
                    historical_rows.append(row["id"])
                    self.assertEqual(row["consumers"].count(retired_consumer), 1)
                for consumer in active_consumers:
                    self.assertIn(f"workflows/{consumer}.md", graph.sources.names)
                condition = row["load_condition"]
                self.assertIsInstance(condition, str)
                if condition not in {"always", "mandatory", "on-demand"}:
                    for feature, _, value in engine["condition_terms"](condition, 0):
                        self.assertIn(feature, graph.registry)
                        self.assertIn(value, graph.registry[feature])
                if condition not in {"always", "on-demand"}:
                    self.assertGreater(len(row["consumers"]), 0)
                if condition == "on-demand" or row["disposition"] == "removed":
                    self.assertIn(row["kind"], engine["EXPLANATORY_KINDS"])
                if row["disposition"] in {"removed", "deduplicated"}:
                    self.assertIsInstance(row["reason"], str)
                    self.assertTrue(row["reason"].strip())
                else:
                    self.assertIsNone(row["reason"])
                if row.get("narrowing") is not None:
                    self.assertIsInstance(row["narrowing"], str)
                    self.assertTrue(row["narrowing"].strip())
                    narrowed.append(row["id"])
                if row["disposition"] == "removed":
                    continue
                destination = row.get("destination")
                self.assertTrue(engine["map_location"](destination), destination)
                path = destination["path"]
                if path == retired_path:
                    self.assertEqual(row["consumers"], [retired_consumer])
                    self.assertNotIn(path, graph.sources.files)
                sources = historical_inputs if path == retired_path else graph.sources
                self.assertIn(path, sources.files)
                target = sources.files[path]
                region = (1, len(target.text.splitlines()))
                if "section" in destination:
                    matches = engine["resolve_sections"](target.text, destination["section"])
                    self.assertEqual(len(matches), 1, destination)
                    region = (matches[0].start, matches[0].end)
                if row["kind"] in engine["OBLIGATION_KINDS"]:
                    self.assertFalse(path.startswith("rules/reference/"))
                    if has_historical_consumer:
                        historical = {**row, "consumers": [retired_consumer]}
                        self.assertEqual(historical_reach.missing(historical, path, region), [], row)
                    if active_consumers or not has_historical_consumer:
                        active = {**row, "consumers": active_consumers}
                        self.assertEqual(reach.missing(active, path, region), [], row)
        self.assertEqual(historical_rows, [
            f"OBL-{number:03d}" for number in (28, 30, 31, 32, 33, 34, 36, 38, 39, 40,
                                              53, 55, 57, 65, 66, 74, 82, 85, 154, 155)
        ])
        self.assertTrue(self.summary_path.is_file(), "Record scoped changes in the measurement summary.")
        summary = self.summary_path.read_text(encoding="utf-8")
        for identifier in narrowed:
            self.assertIn(identifier, summary, "Every narrowed obligation must be disclosed for review.")

    def test_measurement_summary_disposes_of_every_assigned_audit_finding(self) -> None:
        import re

        self.assertTrue(self.summary_path.is_file(), "Deliver the audit dispositions with the measurement summary.")
        lines = self.summary_path.read_text(encoding="utf-8").splitlines()
        assigned = (10, 13, 18, 24, 25, 26, 28, 37, 38, 39, 40, 41, 42, 43, 44, 58, 59, 60, 61)
        for number in assigned:
            identifier = f"AUD-08-{number:03d}"
            with self.subTest(finding=identifier):
                entries = [line for line in lines if identifier in line and re.search(
                    r"\b(?:implemented|declined|already resolved)\b", line, re.IGNORECASE)]
                self.assertEqual(len(entries), 1, f"Record one disposition and its evidence or reason for {identifier}.")
                entry = entries[0]
                detail = re.sub(r"\b(?:implemented|declined|already resolved)\b", "", entry,
                                flags=re.IGNORECASE).replace(identifier, "").strip(" |-*`:. ")
                self.assertTrue(detail, "A disposition needs supporting evidence or a reason.")
                if re.search(r"\balready resolved\b", entry, re.IGNORECASE):
                    self.assertRegex(entry, r"[A-Za-z0-9_./-]+\.(?:md|py|sh|json):[1-9][0-9]*")


class DeliveredValidationScopeRecoveryTests(unittest.TestCase):
    """Preserve completed characterization audits and delegated completion fields."""

    source_document = DeliveredInstructionLoadingTests.source_document

    def test_validation_selects_characterization_for_pinned_and_completed_tests(self) -> None:
        documents = {}
        for status in ("green", "pinned"):
            code, document = self.source_document(
                "measure", "--workflow", "atomic-validation-check",
                "--feature", f"leaf.atomic-tests={status}", "--feature", "task.flow=full",
                "--feature", "leaf.type=leaf", "--feature", "leaf.atomic-execution=complete",
                "--feature", "invocation.mode=standalone", "--feature", "run.orchestrator=none",
                "--feature", "flag.characterize=no",
            )
            self.assertEqual((code, document["complete"], document["findings"]), (0, True, []))
            self.assertGreater(len(document["results"]), 0)
            documents[status] = {row["harness"]: row for row in document["results"]}
            for result in document["results"]:
                with self.subTest(status=status, harness=result["harness"]):
                    rows = [row for row in result["files"]
                            if row["path"] == "rules/contract-tdd-characterization.md"]
                    self.assertEqual(len(rows), 1)
                    self.assertTrue(any(reason["kind"] in {"always-on", "mandatory", "conditional-true"}
                                        for reason in rows[0]["reasons"]), rows[0]["reasons"])
        self.assertEqual(set(documents["green"]), set(documents["pinned"]))
        for harness in documents["green"]:
            with self.subTest(harness=harness):
                self.assertEqual(
                    (documents["green"][harness]["selected_words"], documents["green"][harness]["selected_bytes"]),
                    (documents["pinned"][harness]["selected_words"], documents["pinned"][harness]["selected_bytes"]),
                    "Finishing characterization must not remove its audit contract from selected context.",
                )

    def test_green_validation_audits_recorded_characterization_and_amendments(self) -> None:
        import re

        text = (SOURCE / "workflows/atomic-validation-check.md").read_text(encoding="utf-8")
        branches = re.split(r"(?m)^- `([^`]+)`", text)
        green_branches = [branches[index + 1] for index in range(1, len(branches) - 1, 2)
                          if branches[index] == "green"]
        self.assertEqual(len(green_branches), 1)
        green = " ".join(green_branches[0].split())
        self.assertRegex(green, r"(?i)\b(?:if|when)\b[^.]*`tdd: characterize`")
        for evidence in ("tdd: red digest", "preserved behaviour", "tdd: test amended",
                         "accepted behaviour change"):
            self.assertIn(evidence, green)
        self.assertRegex(green, r"(?i)amend[^.]*no recorded behaviour change[^.]*critical")
        parent = "contract-tdd-characterization → ## Characterization mode — behaviour-preserving work"
        citations = re.findall(r"`([^`\n]+)`", green_branches[0])
        self.assertTrue(any(citation in {parent, parent + " → ### During the change"}
                            for citation in citations), citations)
        engine = runpy.run_path(str(ENGINE))
        rule = (SOURCE / "rules/contract-tdd-characterization.md").read_text(encoding="utf-8")
        self.assertEqual(len(engine["resolve_sections"](
            rule, "## Characterization mode — behaviour-preserving work → ### During the change")), 1)

    def test_validation_finalizer_owns_final_status_once_and_parent_reuses_it(self) -> None:
        import re

        child = (SOURCE / "workflows/validation-finalize.md").read_text(encoding="utf-8")
        parent = (SOURCE / "workflows/validation.md").read_text(encoding="utf-8")
        child_reports = [match.group() for match in re.finditer(r"\bReport\b[^.]*\.", child)
                         if re.search(r"\bfinal status\b", match.group(), re.IGNORECASE)]
        self.assertEqual(len(child_reports), 1,
                         "The finalizer must explicitly report final status once before its parent reuses that report.")
        parent_flat = " ".join(parent.split())
        self.assertRegex(parent_flat, r"Reuse `/validation-finalize`[^.]*\bfinal status\b")
        parent_reports = [match.group() for match in re.finditer(r"\bReport\b[^.]*\.", parent)
                          if re.search(r"\bfinal status\b", match.group(), re.IGNORECASE)]
        self.assertEqual(parent_reports, [], "The parent reuses final status instead of requiring a duplicate report.")


class ReferenceDeploymentFixture(LauncherFixture):
    """Run the real sync and ownership engine with disposable provider roots."""

    preflights = (
        "check-phase-finalize.py", "check-finalization-safety.py", "check-finalization-workflow.py",
    )
    harnesses = ("claude", "codex")
    reference = "rules/reference/alpha.md"
    consumer = "reference-deployment-probe"
    reference_bytes = b"---\ndescription: Explain a deployment example\n---\n## Example\nReference bytes stay exact.\n"
    hook_result = '{"reason":"fixture","status":"unavailable"}'

    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.root)
        for directory in ("rules", "workflows", "principles", "harness", "templates"):
            shutil.copytree(SOURCE / directory, self.root / directory, symlinks=True)
        for name in ("sync.sh", "physical-tmpdir.sh", "deploy-skills.py", "retired-workflows.txt",
                     "report-legacy-artifacts.sh", "measure-context.sh", "measure-context.py",
                     "codegraph-navigation.py", "codegraph_cache.py", "codegraph_provider.py",
                     "codegraph_release.py", "codegraph_scope.py", "atomic_filesystem.py",
                     "delivery_locks.py", "delivery_state.py", "delivery_workspace.py", "finalization_support.py",
                     *runpy.run_path(str(SOURCE / "scripts/check-delivery-deployment.py"))["SESSION_MODULES"]):
            self.write(f"scripts/{name}", (SOURCE / "scripts" / name).read_bytes())
        # This fixture mutates the load graph to exercise the independent meter gate.
        self.write("scripts/gen-docs.py", "raise SystemExit(0)\n")
        self.write("scripts/validate-contracts.sh", "#!/bin/bash\nexit 0\n")
        for name in self.preflights:
            self.write(f"scripts/{name}", "raise SystemExit(0)\n")
        self.write("scripts/install-hooks.sh", (
            '#!/bin/bash\nmkdir -p "$HOME/hook-probe"\n'
            'printf "%s\\n" invoked > "$HOME/hook-probe/installed"\n'
            f"printf '%s\\n' '{self.hook_result}'\n"
        ))
        self.home = self.directory / "home"
        self.config = self.directory / "config"
        self.state = self.directory / "state"
        self.stage = self.directory / "stage"
        self.environment = {
            "PATH": TOOLS["RESTRICTED_PATH"], "LC_ALL": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1",
            "HOME": str(self.home), "XDG_CONFIG_HOME": str(self.config),
            "XDG_STATE_HOME": str(self.state), "ORCHESTRAIL_HOME": str(self.directory / "unused"),
        }
        self.add_reference_source()

    def add_reference_source(self) -> None:
        self.write(self.reference, self.reference_bytes)
        self.write_workflow(self.consumer, ((self.reference, None),))

    def remove_reference_source(self) -> None:
        (self.root / self.reference).unlink()
        (self.root / "workflows" / f"{self.consumer}.md").unlink()

    def sync(self, *, staged: bool = False, trace: bool = False) -> subprocess.CompletedProcess:
        arguments = ["bash", *(["-x"] if trace else []), str(self.root / "scripts/sync.sh"),
                     "--from", str(self.root)]
        if staged:
            arguments.extend(("--stage", str(self.stage)))
        return subprocess.run(arguments, cwd=self.directory, env=self.environment,
                              capture_output=True, text=True, timeout=30, check=False)

    def deploy(self, *arguments: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["python3", "-I", str(self.root / "scripts/deploy-skills.py"), "deploy",
             "--from", str(self.root), "--hook-result", self.hook_result, *arguments],
            cwd=self.directory, env=self.environment, capture_output=True,
            text=True, timeout=30, check=False,
        )

    def skill(self, harness: str, name: str = "ref-alpha") -> Path:
        return self.home / f".{harness}" / "skills" / name / "SKILL.md"

    def manifest_path(self, harness: str) -> Path:
        return self.config / "orchestrail/deploy" / f"{harness}.json"

    def manifest(self, harness: str) -> dict:
        return json.loads(self.manifest_path(harness).read_bytes())

    def snapshot(self) -> dict:
        entries = {}
        for root in (self.home, self.config, self.state, self.stage):
            for path in (root, *root.rglob("*")):
                if not path.exists() and not path.is_symlink():
                    continue
                info = path.lstat()
                payload = os.readlink(path) if path.is_symlink() else path.read_bytes() if path.is_file() else None
                entries[path] = (info.st_mode, info.st_mtime_ns, payload)
        return entries

    def initialize_without_reference(self) -> None:
        self.remove_reference_source()
        self.cli("check")
        result = self.sync()
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.add_reference_source()

    def seed_owned_reference(self) -> None:
        # Freeze the existing manifest format independently of new source discovery.
        self.initialize_without_reference()
        for harness in self.harnesses:
            path = self.skill(harness)
            path.parent.mkdir(parents=True)
            path.write_bytes(self.reference_bytes)
            manifest = self.manifest(harness)
            manifest["objects"].append({
                "kind": "skill", "name": "ref-alpha", "path": str(path),
                "sha256": hashlib.sha256(self.reference_bytes).hexdigest(),
            })
            manifest["objects"].sort(key=lambda item: item["path"])
            self.manifest_path(harness).write_text(json.dumps(manifest) + "\n", encoding="utf-8")

    def assert_gate_closed(self, *, staged: bool, code: int) -> None:
        before = self.snapshot()
        result = self.sync(staged=staged, trace=True)
        with self.subTest(boundary="exit"):
            self.assertEqual(result.returncode, 1, "Sync must reject the source before deployment.")
        with self.subTest(boundary="diagnostic"):
            expected_error = f"ERROR: context tiering check failed (exit {code}); see the diagnostics above"
            self.assertTrue(expected_error in (result.stdout + result.stderr).splitlines(),
                            f"Missing exact gate diagnostic: {expected_error}")
        with self.subTest(boundary="gate invocation and order"):
            commands = result.stderr.splitlines()
            expected = [f"+ bash {self.root}/scripts/validate-contracts.sh",
                        *(f"+ python3 {self.root}/scripts/{name}" for name in self.preflights),
                        f"+ bash {self.root}/scripts/measure-context.sh check --root {self.root}"]
            self.assertTrue(all(command in commands for command in expected),
                            "Sync must invoke the direct Bash check after every existing preflight.")
            positions = [commands.index(command) for command in expected]
            self.assertEqual(positions, sorted(positions))
            self.assertEqual(commands.count(expected[-1]), 1)
            recheck = f"+ python3 -I {self.root}/scripts/deploy-skills.py stage-target --from {self.root} --stage {self.stage}"
            self.assertEqual(commands.count("+" + recheck), int(staged))
            self.assertEqual(commands.count(recheck), 0,
                             "A failed gate must precede the second staging destination check.")
            forbidden = (
                f"++ bash {self.root}/scripts/install-hooks.sh ",
                f"+ bash {self.root}/scripts/report-legacy-artifacts.sh ",
                f"+ python3 -I {self.root}/scripts/deploy-skills.py deploy ",
            )
            self.assertFalse(any(command.startswith(forbidden) for command in commands),
                             "A failed gate must precede hooks, legacy reporting, and deployment.")
        with self.subTest(boundary="provider and hook side effects"):
            after = self.snapshot()
            changed = [str(path.relative_to(self.directory)) for path in before.keys() | after.keys()
                       if before.get(path) != after.get(path)]
            self.assertTrue(not changed, f"Gate failure changed protected paths: {sorted(changed)[:8]}")


class ReferenceDeploymentTests(ReferenceDeploymentFixture):
    def test_deployment_source_package_preserves_retired_workflow_inventory(self) -> None:
        inputs = (
            "scripts/retired-workflows.txt",
            "scripts/codegraph-navigation.py",
            "scripts/codegraph_cache.py",
            "scripts/codegraph_provider.py",
            "scripts/codegraph_release.py",
            "scripts/codegraph_scope.py",
            "scripts/atomic_filesystem.py",
            "scripts/delivery_locks.py",
            "scripts/delivery_state.py",
            "scripts/delivery_workspace.py",
            "scripts/finalization_support.py",
            "rules/contract-codegraph-navigation.md",
        )
        for relative in inputs:
            with self.subTest(path=relative):
                packaged = self.root / relative
                self.assertTrue(packaged.is_file(), f"The exported deployment fixture lacks {relative}.")
                self.assertEqual(packaged.read_bytes(), (SOURCE / relative).read_bytes())

    def test_sync_copies_reference_bytes_and_records_both_harness_owners(self) -> None:
        self.cli("check")
        result = self.sync()
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        for harness in self.harnesses:
            with self.subTest(harness=harness):
                path = self.skill(harness)
                self.assertTrue(path.is_file(), f"Missing installed reference: {path}")
                self.assertEqual(path.read_bytes(), (self.root / self.reference).read_bytes())
                objects = [item for item in self.manifest(harness)["objects"] if item["name"] == "ref-alpha"]
                self.assertEqual(objects, [{
                    "kind": "skill", "name": "ref-alpha", "path": str(path),
                    "sha256": hashlib.sha256(self.reference_bytes).hexdigest(),
                }])
                for name in ("rule-alpha", "rule-reference"):
                    self.assertFalse(self.skill(harness, name).parent.exists())

    def test_removed_reference_removes_byte_matching_existing_owned_copies(self) -> None:
        self.seed_owned_reference()
        self.remove_reference_source()
        self.cli("check")
        result = self.sync()
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        for harness in self.harnesses:
            with self.subTest(harness=harness):
                self.assertFalse(self.skill(harness).exists())
                self.assertFalse(any(item["name"] == "ref-alpha" for item in self.manifest(harness)["objects"]))
                self.assertIn(f"remove {self.skill(harness)}", result.stdout.splitlines())

    def test_removed_reference_preserves_and_reports_modified_owned_copy(self) -> None:
        self.seed_owned_reference()
        changed = self.skill("claude")
        custom = b"Locally edited reference bytes.\n"
        changed.write_bytes(custom)
        self.remove_reference_source()
        self.cli("check")
        result = self.sync()
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual(changed.read_bytes(), custom)
        self.assertFalse(self.skill("codex").exists())
        self.assertIn(f"release-modified {changed}", result.stdout.splitlines())
        for harness in self.harnesses:
            self.assertFalse(any(item["name"] == "ref-alpha" for item in self.manifest(harness)["objects"]))

    def test_foreign_reference_conflict_is_reported_without_transaction_writes(self) -> None:
        self.initialize_without_reference()
        self.cli("check")
        path = self.skill("codex")
        path.parent.mkdir(parents=True)
        custom = b"Foreign reference bytes.\n"
        path.write_bytes(custom)
        before = self.snapshot()
        for arguments in ((), ("--force",)):
            with self.subTest(arguments=arguments):
                result = self.deploy(*arguments)
                self.assertEqual(result.returncode, 1, "A foreign reference must fail closed even with --force.")
                self.assertIn(f"ERROR ownership-conflict {path}: ", result.stderr)
                self.assertIn(str(path), result.stderr)
                self.assertEqual(path.read_bytes(), custom)
                self.assertEqual(self.snapshot(), before)

    def test_reference_prefix_collides_with_existing_workflow_name(self) -> None:
        self.write_workflow("ref-alpha")
        result = self.deploy()
        self.assertEqual(result.returncode, 1, "Reference and workflow installed names must share collision checks.")
        self.assertIn("ERROR name-collision:", result.stderr)
        snapshot = self.snapshot()
        lock = self.config / "orchestrail/deploy.lock"
        directories = {self.config, lock.parent}
        self.assertEqual(set(snapshot), {*directories, lock})
        self.assertTrue(stat.S_ISREG(snapshot[lock][0]))
        self.assertEqual(snapshot[lock][2], b"")
        for directory in directories:
            self.assertTrue(stat.S_ISDIR(snapshot[directory][0]))


class ContextDeploymentGateTests(ReferenceDeploymentFixture):
    def remove_runtime_line(self) -> None:
        path = self.root / "rules/contract-loads.md"
        text = path.read_text(encoding="utf-8")
        line = RUNTIME_LINES[1] + "\n"
        self.assertEqual(text.count(line), 1)
        path.write_text(text.replace(line, "", 1), encoding="utf-8")
        document = self.document("check", expected=1)
        self.assertEqual([item["code"] for item in document["findings"]], ["loads-contract-anchor-invalid"])

    def test_missing_runtime_line_blocks_normal_sync_before_side_effects(self) -> None:
        self.remove_runtime_line()
        self.assert_gate_closed(staged=False, code=1)

    def test_missing_runtime_line_blocks_staged_sync_before_side_effects(self) -> None:
        self.remove_runtime_line()
        self.assert_gate_closed(staged=True, code=1)

    def test_missing_launcher_blocks_normal_sync_with_exit_127_diagnostic(self) -> None:
        self.cli("check")
        (self.root / "scripts/measure-context.sh").unlink()
        self.assert_gate_closed(staged=False, code=127)

    def test_missing_launcher_blocks_staged_sync_with_exit_127_diagnostic(self) -> None:
        self.cli("check")
        (self.root / "scripts/measure-context.sh").unlink()
        self.assert_gate_closed(staged=True, code=127)


class LegacyReferenceSourceTests(LauncherFixture):
    def test_deployment_accepts_older_source_without_reference_directory(self) -> None:
        self.cli("check")
        self.assertFalse((self.root / "rules/reference").exists())
        environment = {
            "PATH": TOOLS["RESTRICTED_PATH"], "HOME": str(self.directory / "home"),
            "XDG_CONFIG_HOME": str(self.directory / "config"),
            "XDG_STATE_HOME": str(self.directory / "state"),
        }
        result = subprocess.run(
            ["python3", "-I", str(SOURCE / "scripts/deploy-skills.py"), "deploy", "--from", str(self.root),
             "--hook-result", '{"reason":"fixture","status":"unavailable"}'],
            cwd=self.directory, env=environment, capture_output=True, text=True, timeout=30, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertTrue((self.directory / "home/.claude/skills/rule-contract-loads/SKILL.md").is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)
