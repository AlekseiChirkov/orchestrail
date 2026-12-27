#!/usr/bin/env python3
"""Integration coverage for the additive producer contract export."""

import importlib.util
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASH = shutil.which('bash') or '/bin/bash'
SCRIPT = ROOT / "scripts" / "log-step.sh"
MODULE = ROOT / "scripts" / "usage_telemetry_contract.py"

LEGACY = {
    "hook.required": "session_id agent_id checkpoint_id span_start_ms span_end_ms timing_source boundary",
    "hook.identity_pattern": "^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$",
    "hook.timing_source": "hook", "hook.boundary": "session|subagent",
    "hook.span_kind": "work|waiting", "step.outcome": "ok|blocked|failed|skipped|deferred",
    "step.gate": "pass|fail|n-a|needs-work|ready",
    "step.tests": "red|green|n-a|failed|not-run|pinned", "step.promoted": "yes|no",
    "run-end.outcome": "completed|stopped|failed|abandoned",
    "count.fields": "stops escalations decisions questions fix_tasks amendments files",
    "count.maximum": "9007199254740991", "alias.outcome.completed": "ok",
    "alias.outcome.implemented": "ok", "alias.outcome.restarted": "failed",
    "alias.outcome.needs-work": "failed", "alias.gate.PASS": "pass",
    "alias.gate.NEEDS_WORK_EXACT": "needs-work",
    "alias.gate.NEEDS_WORK_PREFIX": "^NEEDS WORK([[:space:]:-].*)$",
    "alias.gate.escalated": "fail", "step.synthetic": "batch-gate|subtask|dry-run|leaf-quality",
}


def invoke(script=SCRIPT, args=("contract",), env=None):
    return subprocess.run([BASH, str(script), *args], env=env, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)


def entries(result):
    rows = result.stdout.splitlines()
    assert all("=" in row for row in rows), rows
    pairs = [row.split("=", 1) for row in rows]
    assert len({key for key, _ in pairs}) == len(pairs), pairs
    return dict(pairs)


def isolated_path(directory, *, python):
    for name in ("dirname", "sort", "mkdir", "date", "tr", "od", "sed", "cat", "rm",
                 "mktemp", "sleep", "flock", "basename", "wc", "chmod", "head",
                 "touch", "mv", "grep"):
        source = shutil.which(name)
        if source:
            (directory / name).symlink_to(source)
    if python:
        (directory / "python3").symlink_to(shutil.which("python3"))
    return str(directory)


class LeafQuality(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.store = Path(directory.name)
        self.env = dict(os.environ, ORCHESTRAIL_HOME=str(ROOT), ORCHESTRAIL_LOG_ROOT=str(self.store))
        self.run_id = self.log("run-start", "--pipeline", "spec-run", "--task", ".ai/private",
                               "--project", "/private").stdout.strip()
        self.assertRegex(self.run_id, r"^[0-9a-f]{8}$")

    def log(self, *args):
        result = invoke(args=args, env=self.env)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def quality(self, leaf, outcome, *args):
        return self.log("step", "--run", self.run_id, "--step", "leaf-quality",
                        "--subtask", leaf, "--outcome", outcome, *args)

    def dataset(self):
        source = (ROOT / "workflows/retro.md").read_text()
        script = source.split("# Retrospective corpus loader.", 1)[1].split("```", 1)[0]
        result = subprocess.run([BASH, "-c", script], capture_output=True, text=True,
                                env=dict(self.env, STORE=str(self.store), HELPER=str(SCRIPT),
                                         SINCE="", LIMIT="", PIPELINE="", PROJECT=""))
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["status"], "ok", data)
        return data

    def test_separate_denominators_last_transition_and_legacy_metric_parity(self):
        self.log("step", "--run", self.run_id, "--step", "subtask", "--outcome", "ok", "--stops", "1")
        before = self.dataset()
        self.quality("T-01", "blocked", "--red-first-pass", "no", "--rework", "2")
        self.quality("T-01", "ok", "--green-first-pass", "yes", "--rework", "3", "--closure-words", "24")
        self.quality("T-02", "blocked", "--green-first-pass", "no", "--reviewer-spawns", "0")
        path, = (self.store / "runs").glob("*.jsonl")
        events = [json.loads(line) for line in path.read_text().splitlines()][2:]
        self.assertEqual([row["outcome"] for row in events], ["blocked", "ok", "blocked"])
        self.assertEqual(events[1]["closure_words"], 24)
        self.assertFalse(any({"project", "task", "note", "duration_s"} & row.keys() for row in events))
        after = self.dataset()
        self.assertEqual(before["usable_records"], after["usable_records"])
        self.assertEqual(after["leaf_quality"], {
            "red_first_pass": {"n": 0, "rate": None}, "green_first_pass": {"n": 2, "rate": .5},
            "rework": {"n": 1, "sum": 3}, "closure_words": {"n": 1, "sum": 24},
            "reviewer_spawns": {"n": 1, "sum": 0}})
        self.log("run-end", "--run", self.run_id, "--outcome", "completed")
        self.run_id = self.log("run-start", "--pipeline", "spec-run").stdout.strip()
        self.quality("T-01", "ok", "--red-first-pass", "yes", "--rework", "0")
        self.assertEqual(self.dataset()["leaf_quality"]["rework"], {"n": 2, "sum": 3})

    def test_invalid_arguments_and_unwritable_log_are_nonblocking(self):
        path, = (self.store / "runs").glob("*.jsonl")
        initial = path.read_bytes()
        self.quality("T-02", "ok", "--green-first-pass", "sometimes")
        self.quality("T-02", "failed")
        self.quality("../private", "ok")
        self.quality("T-02", "ok", "--note", "reviewer")
        self.quality("T-02", "blocked", "--rework", "-1")
        self.log("step", "--run", self.run_id, "--step", "subtask", "--outcome", "ok", "--rework", "1")
        self.env["ORCHESTRAIL_LOG_ROOT"] = str(path)
        self.quality("T-02", "ok")
        self.assertEqual(path.read_bytes(), initial)


class ProducerContractExport(unittest.TestCase):
    def test_legacy_vocabulary_is_preserved(self):
        result = invoke()
        self.assertEqual(result.returncode, 0)
        actual = entries(result)
        self.assertEqual({k: actual.get(k) for k in LEGACY}, LEGACY)

    def test_export_matches_shared_registry_and_validator_vocabulary(self):
        spec = importlib.util.spec_from_file_location("telemetry_contract", MODULE)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        registry = module.schema_registry()
        result = invoke()
        self.assertEqual(result.returncode, 0)
        actual = entries(result)
        self.assertEqual(actual["usage.availability"], "available")
        exported = json.loads(actual["usage.registry"])
        self.assertEqual(exported, registry)
        self.assertEqual(exported["schema_version"], 1)
        self.assertEqual(set(exported["measurement_states"]), module.MEASUREMENT_STATES)
        self.assertEqual(set(exported["measurement_reasons"]), module.MEASUREMENT_REASONS)
        self.assertTrue({"source_profile", "source_selection", "observation", "usage_bundle",
                         "inventory", "collection_segment", "diagnostic_measurement",
                         "price_snapshot", "pricing_scenario", "warning_policy",
                         "analysis_corpus", "usage_accepted", "lifecycle_projection",
                         "current_run_snapshot"}.issubset(exported["kinds"]))

    def test_no_jq_preserves_contract_and_existing_logging(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "bin"
            path.mkdir()
            env = {**os.environ, "PATH": isolated_path(path, python=True),
                   "ORCHESTRAIL_LOG_ROOT": str(root / "logs")}
            result = invoke(env=env)
            self.assertEqual(result.returncode, 0)
            actual = entries(result)
            self.assertEqual({k: actual.get(k) for k in LEGACY}, LEGACY)
            self.assertEqual(json.loads(actual["usage.registry"])["schema_version"], 1)
            start = invoke(args=("run-start", "--pipeline", "spec-run", "--project", str(root)), env=env)
            self.assertEqual(start.returncode, 0)
            self.assertRegex(start.stdout.strip(), r"^[0-9a-f]{8}$")
            self.assertTrue(list((root / "logs" / "runs").glob("*.jsonl")))

    def test_missing_python_does_not_claim_usage_is_available(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "bin"
            path.mkdir()
            env = {**os.environ, "PATH": isolated_path(path, python=False),
                   "ORCHESTRAIL_LOG_ROOT": str(root / "logs")}
            result = invoke(env=env)
            self.assertEqual(result.returncode, 0)
            actual = entries(result)
            self.assertEqual({k: actual.get(k) for k in LEGACY}, LEGACY)
            self.assertEqual(actual["usage.availability"], "unavailable")
            self.assertNotIn("usage.registry", actual)
            self.assertNotIn("usage_accepted", result.stdout)
            start = invoke(args=("run-start", "--pipeline", "spec-run", "--project", str(root)), env=env)
            self.assertEqual(start.returncode, 0)
            self.assertRegex(start.stdout.strip(), r"^[0-9a-f]{8}$")

    def test_broken_registry_cannot_assert_availability(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scripts = root / "scripts"
            scripts.mkdir()
            shutil.copyfile(SCRIPT, scripts / SCRIPT.name)
            (scripts / MODULE.name).write_text("this is not valid python syntax !!!\n", encoding="utf-8")
            result = invoke(script=scripts / SCRIPT.name)
            self.assertEqual(result.returncode, 0)
            actual = entries(result)
            self.assertEqual({k: actual.get(k) for k in LEGACY}, LEGACY)
            self.assertEqual(actual["usage.availability"], "unavailable")
            self.assertNotIn("usage.registry", actual)
            self.assertNotIn("usage_accepted", result.stdout)

    def test_exported_definitions_validate_without_repository_access(self):
        registry = json.loads(entries(invoke())["usage.registry"])
        source = registry["validator_source"]
        self.assertEqual(hashlib.sha256(source.encode("utf-8")).hexdigest(),
                         registry["validator_source_sha256"])
        profile = {
            "schema_version": 1, "kind": "source_profile",
            "profile_id": "synthetic-profile", "profile_version": "1",
            "provider": "synthetic-provider", "runtime": "synthetic-runtime",
            "format_version": "1",
            "counter_fields": [{"path": ["usage", "input"], "measurement": "input_uncached",
                                "counter_scope": "response_total"}],
            "identity_scope": {"account": "provider_account", "response": "response_id"},
            "finality": {"signals": ["complete"], "status": "verified"},
            "inventory": {"status": "verified", "evidence": "synthetic-inventory-evidence"},
            "capabilities": {"cache": "unknown", "effort": "unknown", "tools": "unknown"},
            "known_gaps": ["historical_prices"], "verified_at": "2026-01-02T03:04:05Z",
            "source": "https://example.invalid/synthetic-format",
        }
        consumer = '''
import hashlib, json, sys
data = json.load(sys.stdin)
registry, profile = data["registry"], data["profile"]
assert hashlib.sha256(registry["validator_source"].encode("utf-8")).hexdigest() == data["trusted_digest"]
assert registry["validator_source_sha256"] == data["trusted_digest"]
namespace = {"__name__": "exported_contract"}
exec(compile(registry["validator_source"], "<exported contract>", "exec"), namespace)
validate = namespace[registry["kinds"]["source_profile"]["validator"]]
encode = lambda obj: json.dumps(obj, separators=(",", ":")).encode()
assert validate(encode(profile)) == profile
for bad in ({**profile, "schema_version": 2}, {**profile, "unexpected": "secret"},
            {**profile, "counter_fields": []}):
    try:
        validate(encode(bad))
    except ValueError:
        continue
    raise AssertionError("invalid profile was accepted")
'''
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(["python3", "-I", "-c", consumer], cwd=tmp,
                                    input=json.dumps({"registry": registry, "profile": profile,
                                                      "trusted_digest": hashlib.sha256(MODULE.read_bytes()).hexdigest()}),
                                    text=True, capture_output=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_missing_required_kind_disables_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            scripts = Path(tmp) / "scripts"
            scripts.mkdir()
            shutil.copyfile(SCRIPT, scripts / SCRIPT.name)
            source = MODULE.read_text(encoding="utf-8")
            entry = '        "current_run_snapshot": (validate_current_run_snapshot_json, CURRENT_RUN_SNAPSHOT_LIMIT),\n'
            self.assertEqual(source.count(entry), 1)
            (scripts / MODULE.name).write_text(source.replace(entry, ""), encoding="utf-8")
            result = invoke(script=scripts / SCRIPT.name)
            self.assertEqual(result.returncode, 0)
            actual = entries(result)
            self.assertEqual(actual["usage.availability"], "unavailable")
            self.assertNotIn("usage.registry", actual)


if __name__ == "__main__":
    unittest.main()
