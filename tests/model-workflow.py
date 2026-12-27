"""Validate cached model-selection callers and executable offline guide examples."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
from typing import Any
import unittest

# Any represents heterogeneous JSON CLI reports emitted by the executable guide.
# Assertions below check the specific report fields required by each caller contract.
ROOT = Path(__file__).resolve().parents[1]
GUIDE = "docs/MODEL-CATALOG.md"
REFERENCE = "contract-model-selection → ### Model columns and resolution"
EXECUTORS = ("spec-run", "execution-execute", "atomic-execution")
PRESERVERS = ("discovery-decompose", "discovery-design", "discovery-finalize")
DERIVED = ("docs/USAGE.md", "docs/SPEC-RUN-QUICKSTART.md", "docs/README.md",
           "docs/PIPELINE.md")
HELPERS = ("model-catalog.py", "model_selection.py", "model_plan.py")
GUIDE_CALLERS = ("workflows/discovery-select-model.md", *(f"workflows/{name}.md" for name in EXECUTORS),
                "rules/contract-model-selection.md")


def reachability_errors(root: Path) -> list[str]:
    errors = []
    for relative in (GUIDE, *(f"scripts/{name}" for name in HELPERS)):
        if not (root / relative).is_file():
            errors.append(f"missing {relative}")
    canonical = root / "rules/contract-model-selection.md"
    if not canonical.is_file() or "### Model columns and resolution" not in canonical.read_text():
        errors.append("missing canonical model resolution section")
    for reader in (*EXECUTORS, *PRESERVERS, "discovery-select-model"):
        path = root / f"workflows/{reader}.md"
        if not path.is_file() or REFERENCE not in path.read_text():
            errors.append(f"unreachable resolution contract: {reader}")
    for relative in DERIVED:
        path = root / relative
        if not path.is_file() or "MODEL-CATALOG.md" not in path.read_text():
            errors.append(f"unreachable catalog guide: {relative}")
    return errors


def installed_caller_fixtures(directory: Path) -> list[Path]:
    directory = directory.resolve()
    directory.mkdir(exist_ok=True)
    config = directory.parent / "deployment-config"
    state = directory.parent / "deployment-state"
    environment = dict(os.environ, HOME=str(directory), XDG_CONFIG_HOME=str(config),
                       XDG_STATE_HOME=str(state))
    result = subprocess.run(
        ["bash", str(ROOT / "scripts/install.sh"), "--from", str(ROOT),
         "--harness", "claude", "--harness", "codex"],
        cwd=directory.parent, env=environment, text=True, capture_output=True, timeout=15,
    )
    if result.returncode:
        raise ValueError(result.stderr or result.stdout)

    installed = []
    manifest = json.loads((config / "orchestrail/install-manifest.json").read_bytes())
    for harness in ("claude", "codex"):
        selected, = manifest["roots"][harness]
        skills = Path(selected["skills_dir"]).resolve()
        owned = {row["path"]: row["source"] for row in manifest["entries"]
                 if row["harness"] == harness and row["type"] == "file"}
        if not skills.is_relative_to(directory.resolve()):
            raise ValueError(f"{harness} deployment escaped the fixture HOME")
        for relative in GUIDE_CALLERS:
            source = ROOT / relative
            name = ("rule-" if relative.startswith("rules/") else "") + source.stem
            target = skills / name / "SKILL.md"
            if owned.get(str(target)) != relative or target.read_bytes() != source.read_bytes():
                raise ValueError(f"{harness} deployed different caller bytes for {relative}")
            installed.append(target)
    return installed


def guidance_source_fixture(directory: Path) -> Path:
    source = directory / "verified source checkout"
    for relative in (GUIDE, *(f"scripts/{helper}" for helper in HELPERS)):
        target = source / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, target)
    return source


class WorkflowContractTests(unittest.TestCase):
    _examples_cache: dict[str, dict[str, Any]] | None = None

    def read(self, relative: str) -> str:
        path = ROOT / relative
        self.assertTrue(path.is_file(), f"required caller documentation missing: {relative}")
        return path.read_text(encoding="utf-8")

    def patterns(self, content: str, patterns: tuple[str, ...]) -> None:
        for pattern in patterns:
            with self.subTest(contract=pattern):
                self.assertTrue(re.search(pattern, content, re.I | re.S) is not None,
                                f"missing caller contract: {pattern}")

    def canonical(self) -> str:
        text = self.read("rules/contract-model-selection.md")
        self.assertTrue("### Model columns and resolution" in text,
                        "canonical optional model columns and resolution are absent")
        parent = text.split("## Parent `plan.md` Table Format", 1)[1].split("\n## ", 1)[0]
        self.assertIn("### Model columns and resolution", parent,
                      "model columns belong to the canonical parent plan table definition")
        return parent.split("### Model columns and resolution", 1)[1]

    def examples(self) -> dict[str, dict[str, Any]]:
        cached = type(self)._examples_cache
        if cached is not None:
            return deepcopy(cached)
        text = self.read(GUIDE)
        blocks = re.findall(r"^```bash model-catalog-example\n(.*?)^```\s*$", text, re.M | re.S)
        self.assertEqual(len(blocks), 1, "provide one complete, independently runnable CLI fixture")
        with tempfile.TemporaryDirectory(prefix="workflow-guide-") as temporary:
            directory = Path(temporary)
            guard = directory / "guard"
            guard.mkdir()
            (guard / "sitecustomize.py").write_text(
                "import socket\n"
                "def denied(*args: object, **kwargs: object) -> None:\n"
                "    raise AssertionError('network forbidden in offline guide')\n"
                "socket.socket = denied\nsocket.create_connection = denied\n")
            environment = dict(os.environ, HOME=str(directory / "home"),
                               XDG_CONFIG_HOME=str(directory / "config"),
                               XDG_STATE_HOME=str(directory / "state"), TMPDIR=str(directory),
                               ORCHESTRAIL_HOME=str(ROOT), ORCHESTRAIL_LOG_ROOT=str(directory / "logs"),
                               PYTHONPATH=str(guard))
            result = subprocess.run(["bash", "-eu", "-c", blocks[0]], cwd=directory,
                                    env=environment, text=True, capture_output=True, timeout=30,
                                    check=False)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        reports = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
        self.assertTrue(reports, "CLI example must emit inspectable JSON scenario reports")
        self.assertEqual(len(reports), len({report["example"] for report in reports}))
        type(self)._examples_cache = {report["example"]: report for report in reports}
        return deepcopy(type(self)._examples_cache)

    def guidance_preflight(self, rule: Path) -> str:
        blocks = re.findall(r"^```bash model-catalog-guidance\n(.*?)^```\s*$",
                            rule.read_text(), re.M | re.S)
        self.assertEqual(len(blocks), 1,
                         "installed callers need one executable canonical source-guidance preflight")
        return blocks[0]

    def run_guidance(self, script: str, context: tuple[Path, dict[str, str]]) -> subprocess.CompletedProcess[str]:
        directory, settings = context
        environment = dict(os.environ, HOME=str(directory / "home"),
                           XDG_CONFIG_HOME=str(directory / "config"),
                           XDG_STATE_HOME=str(directory / "state"),
                           ORCHESTRAIL_LOG_ROOT=str(directory / "logs"))
        for name in ("ORCHESTRAIL_HOME", "SOURCE_ROOT"):
            environment.pop(name, None)
        environment.update(settings)
        return subprocess.run(["bash", "-eu", "-c", script], cwd=directory, env=environment,
                              capture_output=True, text=True, check=False, timeout=10)

    def test_provider_checkpoint_completion(self) -> None:
        finalizer = self.read("workflows/discovery-finalize.md")
        reasoning = self.read("rules/contract-model-reasoning.md")
        for text, terms in ((self.canonical(), ("@session-default", "observed_default", "selection-read")),
                            (finalizer, ("selection-read", "@session-default", "null", "stale")),
                            (reasoning, ("@session-default", "null", "configurable"))):
            for term in terms:
                self.assertTrue(term in text, f"missing inherited recommendation contract: {term}")

    def test_provider_dispatch_readers(self) -> None:
        for reader in EXECUTORS:
            text = self.read(f"workflows/{reader}.md")
            for term in ("selection-dispatch", "selection-reconcile", "overrides", "--resolve-plan"):
                self.assertTrue(term in text, f"{reader} missing dispatch contract: {term}")
        self.patterns(self.canonical(), (r"unknown.*outcome.*(?:block|stop)", r"explicit.*request.*eligib",
                                         r"observed_default.*reselect", r"execution_id.*receipt"))

    def test_offline_provider_workflow(self) -> None:
        fixtures = runpy.run_path(str(ROOT / "tests/model-selection.py"))
        providers = {"openai": "Codex", "anthropic": "Claude"}
        profiles = {p: {"default": fixtures["choice"]("fixture-small", p), "profiles": {"2": fixtures["choice"]("fixture-middle", p)}} for p in providers}
        for provider, harness in providers.items():
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                subprocess.run(["git", "init", "-q", str(root)], check=True)
                task = ".ai/tasks/todo/fixture"
                directory = root / task
                leaves = ("T-01", "T-02")
                for row in leaves:
                    description = directory / (row + "-read") / "description.md"
                    description.parent.mkdir(parents=True)
                    description.write_text("## Context\n- type: leaf\n")
                plan = directory / "plan.md"
                plan.write_text("## Subtasks\n\n| ID | Name | Key Steps (summary) | Depends On | Status | "
                                f"Model ({harness}) |\n| --- | --- | --- | --- | --- | --- |\n" +
                                "".join(f"| {row} | Read | Inspect | — | pending |  |\n" for row in leaves))
                (directory / "state.md").write_text("# Task\n")
                request = fixtures["automatic_request"](provider)
                today = datetime.now(timezone.utc).date().isoformat()
                request["harness"].update(date=today, session_default=fixtures["session"]())
                request["default_model"]["provider"] = provider
                (root / "request.json").write_text(json.dumps(request))
                config = root / "owner.json"
                owner = json.dumps({"providers": profiles}, indent=2).encode()
                config.write_bytes(owner)
                command = [sys.executable, "-IB", str(ROOT / "scripts/model-catalog.py"),
                           "--catalog", "catalog.md"]

                def catalog(*args: str) -> dict[str, Any]:
                    output = subprocess.run([*command, *args], cwd=root, stdin=subprocess.DEVNULL,
                                            text=True, capture_output=True, timeout=10)
                    self.assertEqual(output.returncode, 0, output.stderr + output.stdout)
                    return json.loads(output.stdout)

                def action(name: str, **fields: Any) -> dict[str, Any]:
                    payload = dict(action="selection-" + name, task=task, provider=provider, **fields)
                    result = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/delivery-session.py"),
                                             "--standalone", "--root", str(root)], cwd=root, text=True,
                                            input=json.dumps(payload) + "\n", capture_output=True, timeout=10)
                    self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
                    reply = json.loads(result.stdout.splitlines()[1])
                    self.assertTrue(reply["ok"], reply)
                    return reply["result"]

                lookup = catalog("--workflow-lookup")
                self.assertTrue(lookup["initialized"])
                self.assertIn(lookup["background_refresh"], ("fresh", "offline"))
                self.assertEqual({m["provider"] for m in lookup["catalog"]["models"]}, set(providers))
                for inherited in (False, True):
                    options = [] if inherited else ["--fallback-config", "owner.json"]
                    choices = {}
                    for row in leaves:
                        choice = catalog("--auto-select", "request.json", *options)
                        for key in ("catalog_status", "errors", "notice"):
                            choice.pop(key)
                        self.assertEqual(choice["provider"], provider)
                        self.assertEqual(choice["confidence"], "preliminary")
                        self.assertTrue(choice["unknowns"])
                        if inherited:
                            self.assertEqual(choice["kind"], "session-default")
                            self.assertIsNone(choice["effort"])
                            self.assertIsNone(choice["model"])
                        else:
                            self.assertEqual(choice["kind"], "configured-fallback")
                            self.assertEqual(choice["model"], {"provider": provider, "id": "fixture-middle"})
                        choices[row] = choice
                    written = action("write", decisions=choices)
                    self.assertEqual(action("read"), written)
                    self.assertEqual(written["selection"], "complete")
                self.assertEqual(plan.read_text().count("@session-default"), len(leaves))
                dispatch = dict(row=leaves[0], selection=request, catalog=lookup["catalog"])
                valid = plan.read_bytes()
                plan.write_bytes(valid.replace(b"@session-default", b"", 1))
                self.assertFalse(action("dispatch", **dispatch)["dispatch"])
                plan.write_bytes(valid)
                request["harness"]["session_default"]["permitted"] = False
                self.assertFalse(action("dispatch", **dispatch)["dispatch"])
                request["harness"]["session_default"]["permitted"] = True
                launch = action("dispatch", **dispatch)
                self.assertTrue(launch["dispatch"])
                self.assertEqual(launch["overrides"], {})
                self.assertIsNone(launch["actual"])
                self.assertFalse(action("dispatch", **dispatch)["dispatch"])
                self.assertEqual(config.read_bytes(), owner)
        selector = self.read("workflows/discovery-select-model.md")
        for term in ("--workflow-lookup", "--allow-network", "--auto-select", "--fallback-config",
                     "selection-write", "selection-recover", "catalog_status", "@session-default"):
            self.assertTrue(term in selector, f"missing bulk step: {term}")
        self.patterns(self.read(GUIDE), (r"--workflow-lookup.*--allow-network", r"providers.*profiles",
                                         r"selection-recover.*selection-read", r"selection-dispatch.*selection-reconcile"))

    def test_discovery_requires_verified_model_selection_and_recovery(self) -> None:
        discovery = self.read("workflows/discovery.md")
        selector = self.read("workflows/discovery-select-model.md")
        finalizer = self.read("workflows/discovery-finalize.md")
        guide = self.read("docs/MODEL-CATALOG.md")
        self.patterns(discovery, (r"discovery-decompose.*discovery-select-model.*discovery-design",
                                  r"selection.*incomplete.*stop", r"resume.*selection"))
        self.patterns(selector, (r"selection: complete", r"selection: incomplete",
                                 r"empty.*not.*(?:evidence|recommendation)",
                                 r"actual.*unknown"))
        self.patterns(finalizer, (r"selection: complete", r"scope.*(?:changed|stale)"))
        self.patterns(guide, (r"export ORCHESTRAIL_HOME", r"--refresh", r"independent.*evidence"))

    def test_selection_recommends_supported_reasoning_for_each_leaf(self) -> None:
        selector = self.read("workflows/discovery-select-model.md")
        finalizer = self.read("workflows/discovery-finalize.md")
        reference = self.canonical()
        self.patterns(selector, (r"reasoning.*(?:effort|level)", r"(?:current|actual).*supported.*(?:level|effort)",
                                 r"each leaf.*reasoning", r"reasoning.*(?:unavailable|unknown)",
                                 r"reasoning.*(?:actual|observed)"))
        self.patterns(finalizer, (r"reasoning.*(?:recommendation|level)",))
        self.patterns(reference, (r"reasoning.*(?:recommendation|level)", r"reasoning.*(?:actual|observed)"))

    def test_selector_contains_the_selection_rubric_and_input_contract(self) -> None:
        selector = self.read("workflows/discovery-select-model.md")
        self.patterns(selector, (r"0\.25\s*\*?\s*C.*0\.20\s*\*?\s*A",
                                 r"Score.*complexity.*ambiguity.*context.*verification",
                                 r"round half up.*RW.*Ver.*clamp",
                                 r"allowed_models.*excluded_models", r"harness.*reference.*date.*models",
                                 r"capability_evidence.*quality", r"total_cost_lower.*total_cost_upper",
                                 r"long-context.*heavy-reasoning.*cost-efficient-bulk.*mechanical",
                                 r"active provider.*allowed_models", r"empty.*active.*legacy",
                                 r"reasoning.*support.*incomplete"))

    def test_selector_does_not_require_the_companion_guide(self) -> None:
        selector = self.read("workflows/discovery-select-model.md")
        preflight = selector.split("### Step 0", 1)[1].split("Catalog:", 1)[0]
        self.patterns(preflight, (r"self-contained", r"optional companion.*not a prerequisite",
                                  r"scripts/model-catalog\.py.*scripts/model_selection\.py.*scripts/model_plan\.py"))
        self.assertNotIn("missing helper/siblings/guide/schema/rubric", preflight)

    def test_selector_preflight_succeeds_without_guide_and_rejects_missing_helper(self) -> None:
        selector = self.read("workflows/discovery-select-model.md")
        section = selector.split("### Step 0", 1)[1].split("Catalog:", 1)[0]
        script = re.search(r"```bash\n(.*?)\n```", section, re.S)
        self.assertIsNotNone(script)
        assert script is not None
        with tempfile.TemporaryDirectory(prefix="selector-preflight-") as temporary:
            directory = Path(temporary)
            source = guidance_source_fixture(directory)
            (source / GUIDE).unlink()
            result = self.run_guidance(script.group(1), (directory, {"ORCHESTRAIL_HOME": str(source)}))
            self.assertEqual(result.returncode, 0, result.stderr)
            (source / "scripts/model_selection.py").unlink()
            result = self.run_guidance(script.group(1), (directory, {"ORCHESTRAIL_HOME": str(source)}))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("selection unavailable", result.stderr)

    def test_selector_rubric_matches_catalog_guide(self) -> None:
        selector = self.read("workflows/discovery-select-model.md")
        guide = self.read(GUIDE)
        header = "| Score | C complexity"
        def table(text: str) -> str:
            return header + text.split(header, 1)[1].split("\n\n", 1)[0]
        self.assertEqual(table(selector), table(guide), "selection rubrics must not drift")

    def test_selector_cached_single_bulk_contract_is_compact_and_reachable(self) -> None:
        text = self.read("workflows/discovery-select-model.md")
        self.assertLessEqual(len(text.split()), 3000, "selector exceeds its invocation context budget")
        self.patterns(text, (r"Invocation:.*path-to-atomic-description.*task-directory.*--refresh",
                             r"Single.*chat", r"Bulk.*plan\.md", r"model-catalog\.py",
                             r"--catalog", r"--select", r"MODEL-CATALOG\.md"))
        self.assertTrue(REFERENCE in text, "selector must reach the canonical model contract")
        for obsolete in ("live web search (every run", "never read or write a catalog cache",
                         "rebuilt every run", "live sources on every invocation"):
            self.assertNotIn(obsolete, text.lower())

    def test_selector_explicit_refresh_research_preserves_failed_install(self) -> None:
        text = self.read("workflows/discovery-select-model.md")
        self.patterns(text, (r"only.*--refresh.*(?:research|brows)",
                             r"workflow.*(?:research|brows)", r"--refresh\s+(?:CANDIDATE|<candidate>)",
                             r"helper.*(?:never|does not).*brows", r"complete.*candidate",
                             r"validat.*atomic", r"fail.*(?:preserv|retain).*prior.*catalog"))

    def test_selector_unavailable_dependencies_preserve_session_without_eligibility_bypass(self) -> None:
        text = self.read("workflows/discovery-select-model.md")
        self.patterns(text, (r"Python.*3\.11", r"missing.*helper", r"selection unavailable",
                             r"preserv.*session", r"explicit.*request.*(?:eligib|verif)",
                             r"(?:must not|never|do not).*bypass", r"(?:no|never).*historical.*(?:log|store)"))

    def test_selector_explicit_refresh_recovers_catalog_before_selection_availability_guard(self) -> None:
        text = self.read("workflows/discovery-select-model.md")
        dependency_guard = text.split("### Step 0", 1)[1].split("Catalog:", 1)[0]
        self.assertNotIn("invalid catalog", dependency_guard,
                         "invalid catalog must not return before explicitly authorized repair")
        self.assertNotIn("absent current support", dependency_guard,
                         "refresh research must remain possible without selectable current support")
        self.patterns(text, (r"--refresh.*(?:missing|invalid).*catalog.*(?:initialize|repair|recover)",
                             r"refresh research.*does not require.*(?:support|selectable)"))

    def test_canonical_model_columns_define_empty_precedence_and_explicit_migration(self) -> None:
        text = self.canonical()
        self.patterns(text, (r"Model \(Claude\)", r"Model \(Codex\)", r"legacy.*`Model`",
                             r"present.*empty.*(?:overrid|precedence|default)",
                             r"missing.*(?:column|columns).*session", r"populated.*legacy",
                             r"explicit.*(?:value|decision).*every", r"null"))
        self.assertNotIn("Model (Claude)", self.read("rules/contract-phases.md"),
                         "the provider-column definition has one canonical owner")

    def test_canonical_resolution_requires_invocation_support_permissions_and_restrictions(self) -> None:
        text = self.canonical()
        self.patterns(text, (r"(?:fresh|current).*invocation", r"harness\.date", r"permission",
                             r"restriction", r"context", r"owner", r"quality", r"tools",
                             r"(?:TTL|catalog age).*not.*support", r"provider.*name.*not.*support",
                             r"logging.*(?:file|capabilit).*not.*support"))

    def test_canonical_resolution_separates_request_resolution_and_observed_actual(self) -> None:
        text = self.canonical()
        self.patterns(text, (r"requested", r"resolved", r"actual", r"execution.*null",
                             r"recommendation.*resolution", r"(?:separate|independent).*current.*receipt",
                             r"caller.*provenance", r"spawn.*(?:alone|insufficient|does not)",
                             r"fallback.*authorized", r"(?:fallback.*eligible|eligible.*fallback)",
                             r"(?:stop|stopped)", r"actual.*(?:unknown|null)"))

    def test_execution_readers_resolve_before_request_and_preserve_inline_session(self) -> None:
        for reader in EXECUTORS:
            with self.subTest(reader=reader):
                text = self.read(f"workflows/{reader}.md")
                self.assertTrue(REFERENCE in text, f"{reader} must reach the canonical model contract")
                self.patterns(text, (r"--resolve-plan", r"(?:before|prior to).*(?:spawn|request|execut)",
                                     r"(?:same|current).*session", r"requested.*resolved.*actual"))

    def test_spec_run_unavailable_model_override_preserves_worker_role_boundaries(self) -> None:
        text = self.read("workflows/spec-run.md")
        selection = text.split("## Step 2 — Model selection", 1)[1].split("\n---", 1)[0]
        self.assertNotIn("continue in the same session", selection,
                         "the orchestrator must not implement inline when model override is unavailable")
        self.patterns(selection, (r"spawn.*(?:default|override)", r"worker.*unavailable.*stop",
                                  r"(?:never|do not).*inline"))

    def test_quickstart_unavailable_override_requires_authorized_default_worker_or_stop(self) -> None:
        text = self.read("docs/SPEC-RUN-QUICKSTART.md")
        self.assertFalse("report inline execution" in text,
                         "the derived procedure must preserve the Orchestrator's fresh-worker boundary")
        self.patterns(text, (r"(?:fresh|separate).*default.*worker",
                             r"(?:missing/empty|no explicit).*model.*(?:intent|request)",
                             r"explicitly authorized.*independently suitable.*fallback.*verified default",
                             r"unknown.*default.*(?:without claiming|no).*selection",
                             r"worker.*(?:unavailable|cannot).*stop", r"(?:never|do not).*inline"))

    def test_installed_callers_resolve_guide_from_the_verified_helper_source_root(self) -> None:
        reference = r"(?:\$(?:\{SOURCE_ROOT\}|SOURCE_ROOT)|<source-root>)/docs/MODEL-CATALOG\.md"
        with tempfile.TemporaryDirectory(prefix="installed-model-guidance-") as temporary:
            directory = Path(temporary)
            source = guidance_source_fixture(directory)
            installed = installed_caller_fixtures(directory / "home")
            self.assertEqual(len(installed), 10)
            for skill in installed:
                with self.subTest(skill=str(skill.relative_to(directory.resolve()))):
                    self.assertFalse((skill.parent / "../docs/MODEL-CATALOG.md").is_file(),
                                     "sync does not package a shared docs directory beside skill directories")
                    content = skill.read_text()
                    self.assertTrue(re.search(reference, content) is not None,
                                    "installed instructions must name the guide under the helper source root")
                    self.patterns(content, (r"(?:verified|configured).*source.*root",
                                           r"same.*(?:root.*helper|helper.*root)"))
                    self.assertTrue((source / "docs/MODEL-CATALOG.md").is_file())
                    self.assertTrue((source / "scripts/model-catalog.py").is_file())

    def test_installed_guidance_preflight_uses_configured_or_known_source_not_cwd(self) -> None:
        with tempfile.TemporaryDirectory(prefix="source-guidance-") as temporary:
            directory = Path(temporary)
            source = guidance_source_fixture(directory)
            decoy = directory / "misleading project"
            shutil.copytree(source, decoy)
            installed = installed_caller_fixtures(directory / "home")
            rule = next(path for path in installed if path.parent.name == "rule-contract-model-selection")
            script = self.guidance_preflight(rule)
            self.patterns(rule.read_text(), (r"(?:never|do not).*CWD", r"schema.*rubric"))
            for settings in ({"ORCHESTRAIL_HOME": str(source), "SOURCE_ROOT": str(decoy)},
                             {"SOURCE_ROOT": str(source)}):
                with self.subTest(settings=settings):
                    result = self.run_guidance(script, (decoy, settings))
                    self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
                    self.assertIn("guidance: available", result.stdout)
                    self.assertIn(f"helper: {source}/scripts/model-catalog.py", result.stdout)
                    self.assertIn(f"guide: {source}/docs/MODEL-CATALOG.md", result.stdout)
                    self.assertNotIn(str(decoy), result.stdout)

    def test_installed_guidance_missing_root_guide_schema_or_rubric_preserves_inputs(self) -> None:
        with tempfile.TemporaryDirectory(prefix="missing-guidance-") as temporary:
            directory = Path(temporary)
            source = guidance_source_fixture(directory)
            decoy = directory / "misleading project"
            shutil.copytree(source, decoy)
            installed = installed_caller_fixtures(directory / "home")
            script = self.guidance_preflight(next(path for path in installed
                                                 if path.parent.name == "rule-contract-model-selection"))
            guide = source / GUIDE
            original = guide.read_text()
            protected = {name: source / name for name in ("plan.md", "catalog.md", "session.txt")}
            for path in protected.values():
                path.write_bytes(b"Preserve fictional input bytes.\n")
            cases = (({}, original), ({"SOURCE_ROOT": str(source)}, None),
                     ({"SOURCE_ROOT": str(source)}, original.replace("## Schema and public operations", "## Removed")),
                     ({"SOURCE_ROOT": str(source)}, original.replace("## Quality rubric, traits and uncertainty", "## Removed")))
            for settings, content in cases:
                with self.subTest(settings=settings, missing=content is None):
                    guide.unlink(missing_ok=True) if content is None else guide.write_text(content)
                    result = self.run_guidance(script, (decoy, settings))
                    self.assertEqual(result.returncode, 2, result.stderr + result.stdout)
                    self.assertIn("selection unavailable", result.stdout.lower())
                    self.assertIn("preserve", result.stdout.lower())
                    self.assertNotIn("guidance: available", result.stdout)
                    for path in protected.values():
                        self.assertEqual(path.read_bytes(), b"Preserve fictional input bytes.\n")
            self.patterns(self.canonical(), (r"(?:missing|absent).*guid(?:e|ance).*unavailable",
                                            r"(?:never|do not).*infer.*(?:score|rubric|schema|candidate)"))

    def test_spec_run_leaf_model_intent_excludes_arbiter_and_independent_validator_defaults(self) -> None:
        text = self.read("workflows/spec-run.md")
        selection = text.split("## Step 2 — Model selection", 1)[1].split("\n---", 1)[0]
        self.assertFalse("Before each model request or worker spawn" in selection,
                         "plan-row resolution cannot apply to every worker role")
        self.patterns(selection, (r"leaf execution workers.*Implementer", r"recreat",
                                  r"Arbiter.*before Step 2.*(?:no leaf|no plan row)",
                                  r"Validator.*(?:never|do not|must not).*inherit",
                                  r"(?:task-wide|default-role).*session.default.*capabilit"))
        validator = text.split("**4.3 Validator.**", 1)[1].split("\n---", 1)[0]
        self.patterns(validator, (r"session.default", r"(?:never|do not|must not).*inherit.*model"))

    def test_discovery_and_quickstart_readers_preserve_optional_columns_and_staleness(self) -> None:
        for reader in PRESERVERS:
            with self.subTest(reader=reader):
                self.assertTrue(REFERENCE in self.read(f"workflows/{reader}.md"),
                                f"{reader} must reach the canonical model contract")
        self.patterns(self.read("workflows/discovery-decompose.md"),
                      (r"preserv.*(?:optional|model).*column", r"composite.*(?:blank|empty)"))
        self.patterns(self.read("workflows/discovery-design.md"),
                      (r"(?:either|any).*provider.*(?:cell|column)", r"stale", r"bulk"))
        self.patterns(self.read("workflows/discovery-finalize.md"),
                      (r"(?:optional|provider).*model.*column", r"legacy"))
        quickstart = self.read("docs/SPEC-RUN-QUICKSTART.md")
        self.patterns(quickstart, (r"Model \(Claude\)", r"Model \(Codex\)", r"legacy", r"actual.*unknown"))

    def test_operating_documents_reach_cached_guide_and_drop_retired_contract(self) -> None:
        for relative in DERIVED:
            with self.subTest(document=relative):
                text = self.read(relative)
                self.assertTrue("MODEL-CATALOG.md" in text, f"{relative} must link the catalog guide")
                self.assertNotRegex(text.lower(), r"every (?:run|invocation).*live (?:web|search)")
        self.patterns(self.read("docs/USAGE.md"), (r"--refresh", r"Model \(Claude\)", r"Model \(Codex\)"))
        self.patterns(self.read("docs/PIPELINE.md"), (r"--refresh", r"session default"))

    def test_guide_documents_age_quality_economics_migration_and_ownership(self) -> None:
        text = self.read(GUIDE)
        self.patterns(text, (r"14.*30", r"31|over 30|more than 30", r"future.*(?:invalid|unavailable)",
                             r"rollback", r"disable", r"uncalibrated.*null", r"quality.*1.*5",
                             r"price_snapshot", r"comparable.*total.cost", r"cost_comparisons",
                             r"long-context.*heavy-reasoning", r"coding-heavy.*heavy-reasoning",
                             r"web-knowledge.*heavy-reasoning", r"cost-efficient-bulk.*mechanical",
                             r"general.*(?:none|empty|no trait)", r"telemetry.*owner",
                             r"calibration.*owner", r"historical.*(?:must not|never|do not|only)",
                             r"--model-workflow-only"))

    def test_guide_cli_refresh_success_and_rejection_preserve_prior_bytes(self) -> None:
        examples = self.examples()
        self.assertEqual(examples["refresh"]["exit_code"], 0)
        self.assertTrue(examples["refresh"]["report"]["refreshed"])
        rejected = examples["refresh-rejected"]
        self.assertEqual(rejected["exit_code"], 2)
        self.assertFalse(rejected["report"]["refreshed"])
        self.assertTrue(rejected["catalog_bytes_unchanged"])
        self.assertTrue(any("Refresh rejected" in error for error in rejected["report"]["errors"]))
        self.assertEqual(examples["inspect"]["report"]["status"], "fresh")

    def test_guide_cli_plan_compatibility_and_migration_are_explicit(self) -> None:
        examples = self.examples()
        legacy = examples["read-legacy"]["report"]["rows"][0]
        self.assertEqual(legacy["requested"], {"provider": "openai", "id": "fixture-middle"})
        self.assertEqual(legacy["source"], "Model")
        empty = examples["read-dual-empty"]["report"]["rows"][0]
        self.assertIsNone(empty["requested"])
        self.assertEqual(empty["source"], "Model (Codex)")
        self.assertIsNone(examples["read-missing"]["report"]["rows"][0]["requested"])
        self.assertEqual(examples["migration-rejected"]["exit_code"], 2)
        self.assertTrue(examples["migration-rejected"]["plan_bytes_unchanged"])
        self.assertEqual(examples["update"]["report"]["status"], "updated")
        self.assertTrue(examples["update"]["unrelated_bytes_preserved"])

    def test_guide_cli_resolution_surfaces_request_fallback_stop_and_unknown_actual(self) -> None:
        examples = self.examples()
        cases = (("resolve-requested", "resolved", "fixture-middle"),
                 ("resolve-fallback", "fallback", "fixture-strong"),
                 ("resolve-stop", "stopped", None),
                 ("resolve-default", "session-default", "fixture-strong"))
        for name, status, model in cases:
            with self.subTest(example=name):
                report = examples[name]["report"]
                self.assertEqual(report["status"], status)
                self.assertEqual(report["resolved"], None if model is None else
                                 {"provider": "openai", "id": model})
                self.assertIsNone(report["actual"])
        requested = examples["resolve-stop"]["report"]["requested"]
        self.assertEqual(requested, {"provider": "openai", "id": "fixture-absent"})
        self.assertEqual(examples["resolve-stop"]["exit_code"], 2)

    def test_guide_cli_default_path_and_missing_dependencies_preserve_session(self) -> None:
        examples = self.examples()
        self.assertEqual(examples["default-path"]["exit_code"], 0)
        self.assertEqual(examples["default-path"]["report"]["status"], "fresh")
        for name in ("missing-catalog", "missing-helper", "missing-python"):
            with self.subTest(example=name):
                case = examples[name]
                self.assertEqual(case["exit_code"], 2)
                self.assertEqual(case["report"]["status"], "unavailable")
                self.assertEqual(case["report"]["session_action"], "preserve")
                self.assertIsNone(case["report"].get("resolved"))
                self.assertIsNone(case["report"].get("actual"))
                self.assertTrue(case["report"]["errors"])

    def test_guide_cli_current_support_tools_and_unknown_quality_cannot_be_inferred(self) -> None:
        examples = self.examples()
        restricted = examples["restricted-tools"]["report"]
        self.assertEqual(restricted["status"], "stopped")
        self.assertIn("tools-unsupported", restricted["reasons"])
        self.assertIsNone(restricted["actual"])
        stale = examples["stale-support"]["report"]
        self.assertEqual(stale["status"], "unavailable")
        self.assertTrue(any("harness.date" in error for error in stale["errors"]))
        unknown = examples["unknown-quality"]["report"]
        excluded = next(model for model in unknown["excluded"] if model["id"] == "fixture-middle")
        self.assertIn("quality-unknown", excluded["reasons"])
        self.assertEqual(examples["select"]["report"]["selected"],
                         {"provider": "openai", "id": "fixture-strong"})

    def test_guide_timing_labels_measured_fixture_and_unmeasured_live_target(self) -> None:
        text = self.read(GUIDE)
        self.patterns(text, (r"measured.*(?:fictional|fixture)", r"60.second.*target",
                             r"live.*unmeasured", r"(?:no|not).*savings.*(?:measur|claim)"))
        timing = self.examples()["warm-fixture-latency"]
        self.assertEqual(timing["iterations"], 100)
        self.assertGreaterEqual(timing["elapsed_seconds"], 0)
        self.assertLess(timing["elapsed_seconds"], 1)
        self.assertFalse(timing["live_selection_measured"])

    def test_contract_gate_rejects_broken_helper_canonical_reader_and_guide_links(self) -> None:
        self.assertEqual(reachability_errors(ROOT), [])
        paths = (GUIDE, "rules/contract-model-selection.md", *DERIVED,
                 *(f"scripts/{helper}" for helper in HELPERS),
                 *(f"workflows/{reader}.md" for reader in (*EXECUTORS, *PRESERVERS, "discovery-select-model")))
        with tempfile.TemporaryDirectory(prefix="workflow-drift-") as temporary:
            directory = Path(temporary)
            for relative in paths:
                target = directory / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / relative, target)
            self.assertEqual(reachability_errors(directory), [])
            (directory / "scripts/model_plan.py").unlink()
            canonical = directory / "rules/contract-model-selection.md"
            canonical.write_text(canonical.read_text().replace("### Model columns and resolution", "### Removed"))
            reader = directory / "workflows/execution-execute.md"
            reader.write_text(reader.read_text().replace(REFERENCE, "removed reference"))
            guide = directory / "docs/USAGE.md"
            guide.write_text(guide.read_text().replace("MODEL-CATALOG.md", "REMOVED.md"))
            errors = reachability_errors(directory)
        self.assertIn("missing scripts/model_plan.py", errors)
        self.assertIn("missing canonical model resolution section", errors)
        self.assertIn("unreachable resolution contract: execution-execute", errors)
        self.assertIn("unreachable catalog guide: docs/USAGE.md", errors)

    def test_bulk_writes_active_provider_column(self) -> None:
        selector = self.read("workflows/discovery-select-model.md")
        paragraphs = [" ".join(block.split()) for block in selector.split("\n\n")]
        bulk = [block for block in paragraphs if "Bulk mode writes only explicit" in block
                and "selection-write" in block and "active provider" in block]
        self.assertEqual(len(bulk), 1, "bind explicit bulk writes to the active provider via selection-write")
        for provider, column in (("anthropic", "Claude"), ("openai", "Codex")):
            with self.subTest(provider=provider):
                self.assertRegex(bulk[0], rf"`{provider}` (?:→|to|uses|maps to) `Model \({column}\)`")


if __name__ == "__main__":
    unittest.main()
