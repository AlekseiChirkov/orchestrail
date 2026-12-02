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
        self.write("harness/claude/always-on.md", "Load `contract-loads` at session start.\n")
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
        env.update(PATH="/usr/bin:/bin", LC_ALL="C.UTF-8", PYTHONDONTWRITEBYTECODE="1",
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
                "rules/contract-loads.md", "harness/claude/always-on.md", "harness/claude/capabilities.md"))}])

    def test_overlapping_regions_duplicate_paths_and_features_count_whole_files_once(self) -> None:
        self.write_rule("x", load="always")
        self.append("harness/claude/always-on.md", "Load `x`.\n")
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
        always_paths = {"rules/contract-loads.md", "rules/x.md", "harness/claude/always-on.md",
                        "harness/claude/capabilities.md"}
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
            "rules/contract-loads.md", "harness/claude/always-on.md", "harness/claude/capabilities.md"))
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
            cwd=self.directory, env={"PATH": "/usr/bin:/bin", "ORCHESTRAIL_HOME": str(SOURCE),
                "HOME": str(self.directory / "home"), "XDG_CONFIG_HOME": str(self.directory / "config"),
                "XDG_STATE_HOME": str(self.directory / "state")},
            capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)["passed"])
        self.assertIn(f"root: {self.root.resolve()}\n", result.stderr)

    def test_unavailable_python_returns_three_with_one_line_diagnostic(self) -> None:
        binaries = self.directory / "bin"
        binaries.mkdir()
        for name in ("bash", "dirname"):
            (binaries / name).symlink_to(Path("/usr/bin") / name)
        result = self.cli("check", expected=3, environment={"PATH": str(binaries)})
        self.assertEqual(len(result.stderr.splitlines()), 1)
        self.assertIn("python", result.stderr.lower())

    def test_missing_manifest_is_an_io_error(self) -> None:
        self.cli("measure", "--workflow", "spec-run", "--deployed-manifest", str(self.directory / "missing.json"), expected=3)

    def test_unsupported_python_returns_three_with_one_line_diagnostic(self) -> None:
        binaries = self.directory / "bin"
        binaries.mkdir()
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
        self.assertEqual(paths, sorted({"harness/claude/always-on.md", "harness/claude/capabilities.md",
                         "rules/contract-loads.md", "rules/target.md", "workflows/w.md"}))

    def test_in_root_alias_counts_physical_target_words_and_bytes_once(self) -> None:
        document, _ = self.alias_graph()
        expected_paths = {"harness/claude/always-on.md", "harness/claude/capabilities.md",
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
        environment = {"PATH": "/usr/bin:/bin", "HOME": str(self.directory / "home"),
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
        environment = {"PATH": "/usr/bin:/bin", "HOME": str(self.directory / "home"),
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
        environment = {"PATH": "/usr/bin:/bin", "HOME": str(self.directory / "home"),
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
