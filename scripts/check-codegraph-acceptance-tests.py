#!/usr/bin/env python3
"""Check how the acceptance command handles deterministic, synthetic evidence."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from typing import Any
import unittest


SCRIPTS = Path(__file__).resolve().parent
COMMAND = SCRIPTS / "check-codegraph-acceptance.py"
PLATFORMS = {
    ("Darwin", "arm64"): "76ed0835ec605ee7c3542325c33af358e53f75db9280eae1eea6636f62f7542e",
    ("Darwin", "x86_64"): "7948dfea4a74d63bfb68c700091de89dbd372e76c47ba9ce56fecb021afa430e",
    ("Linux", "aarch64"): "bc1628a1c1aed58db08976fcbf7f297c9a166b6a112c09ca08c588549c4e4dec",
    ("Linux", "x86_64"): "55910bef8053997c5ffd0224e87d6543a498f0ad7ac320458fb33df662217a16",
}
ROOT = "/fixture/project"
NAVIGATE = ["python3", "-IB", "scripts/codegraph-navigation.py"]
DEFINITION = "def prepare_report():"
CALLER = "def verify_report():"
CALL = "    return prepare_report()"
IMPORT = "from helpers import prepare_report"
LITERAL = '    return "report-ready-amber"'
Evidence = dict[str, Any]


def navigation(status: str, literal: str = LITERAL) -> Evidence:
    matches = [] if status == "ready" else [
        {"path": "app.py", "start_line": 3, "end_line": 4, "text": f"3\t{CALLER}\n4\t{CALL}"},
        {"path": "helpers.py", "start_line": 1, "end_line": 2, "text": f"1\t{DEFINITION}\n2\t{literal}"},
    ]
    return {"version": 1, "root": ROOT, "status": status, "reason": None, "matches": matches}


def operation(argv: list[str], stdout: str, elapsed_ms: int) -> Evidence:
    return {"argv": argv, "stdout": stdout, "elapsed_ms": elapsed_ms,
            "result_bytes": len(stdout.encode("utf-8")), "result_tokens": None}


def graph_operation(verb: str, result: Evidence, elapsed_ms: int, query: str | None = None) -> Evidence:
    argv = [*NAVIGATE, verb, "--root", "<fixture>"]
    if query is not None:
        argv.extend(["--", query])
    return operation(argv, json.dumps(result) + "\n", elapsed_ms)


def benchmark_report() -> Evidence:
    caller = operation(["rg", "-n", "-A", "1", "-g", "*.py", r"^def verify_report\(", "."],
                       f"app.py:3:{CALLER}\napp.py-4-{CALL}\n", 3)
    callee = operation(["rg", "-n", "-g", "*.py", r"^def prepare_report\(", "."],
                       f"helpers.py:1:{DEFINITION}\n", 4)
    dependency = operation(["rg", "-n", f"^{IMPORT}$", "app.py"], f"1:{IMPORT}\n", 5)
    literal = operation(["rg", "-nF", "report-ready-amber", "helpers.py"], f"2:{LITERAL}\n", 6)
    return {
        "host": "darwin-arm64", "provider": "1.6.7", "runtime": "Python fixture", "root": ROOT,
        "release_sha256": PLATFORMS["Darwin", "arm64"],
        "cases": {
            "call_path": {"direct": [caller, callee],
                          "graph": [graph_operation("explore", navigation("ok"), 15, "verify_report")]},
            "dependency": {
                "direct": [dependency],
                "graph": [graph_operation("explore", navigation("ok"), 13, "prepare_report dependency"),
                          deepcopy(dependency)],
            },
            "literal": {"direct": [literal], "graph": [deepcopy(literal)]},
        },
        "lifecycle": {
            "cold_build": [graph_operation("ensure", navigation("ready"), 31)],
            "incremental_refresh": [
                graph_operation("explore", navigation("ok", '    return "report-ready-copper"'),
                                21, "verify_report"),
            ],
        },
    }


def platform_report(host: tuple[str, str]) -> Evidence:
    return {
        "host": list(host), "provider": "1.6.7", "runtime": "Python fixture",
        "release_sha256": PLATFORMS[host],
        "cold_index_ms": 10, "warm_query_ms": 5, "timing": "monotonic",
        "ready": navigation("ready"), "initial": navigation("ok"),
        "checkout_changes": [], "read_only_changes": [], "managed_index_external": True,
    }



class NativeSessionFixture:
    """Build synthetic native-format events with matching normalized claims."""

    helper = "/fixture/stage/codegraph-navigation.py"

    def __init__(self, harness: str) -> None:
        self.harness = harness
        self.session = f"synthetic-{harness}"
        self.events: list[Evidence] = []
        self.roots: dict[str, str] = {}
        if harness == "codex":
            self.records = [{"type": "thread.started", "thread_id": self.session}]
        else:
            self.records = [{"type": "system", "subtype": "init", "session_id": self.session}]

    def turn(self, finishing: bool = False) -> None:
        if self.harness == "codex":
            self.records.append({"type": "turn.completed" if finishing else "turn.started"})
        elif finishing:
            self.records.append({"type": "result", "subtype": "success", "is_error": False,
                                 "session_id": self.session})
        else:
            self.claude_message("user", [{"type": "text", "text": "Work in the selected fixture."}])

    def claude_message(self, role: str, content: list[Evidence]) -> None:
        self.records.append({"type": role, "session_id": self.session, "message": {"content": content}})

    def diagnostic(self, root: str, reason: str) -> None:
        message = f"CodeGraph is unavailable in {root} ({reason}). I will check the source directly."
        if self.harness == "codex":
            self.records.append({"type": "item.completed", "item": {
                "type": "agent_message", "id": f"item_{len(self.records)}", "text": message,
            }})
        else:
            self.claude_message("assistant", [{"type": "text", "text": message}])

    def tool(self, command: str, output: str, operation: str, root: str, *,
             same_message: bool = False, **result: str) -> None:
        identity = f"{'item_' if self.harness == 'codex' else 'toolu_'}{len(self.records)}"
        if self.harness == "codex":
            item = {"type": "command_execution", "id": identity, "command": command}
            self.records.extend([
                {"type": "item.started", "item": {**item, "status": "in_progress"}},
                {"type": "item.completed", "item": {
                    **item, "status": "completed", "exit_code": 0, "aggregated_output": output,
                }},
            ])
        else:
            use = {"type": "tool_use", "id": identity, "name": "Bash", "input": {"command": command}}
            if same_message:
                self.records[-1]["message"]["content"].append(use)
            else:
                self.claude_message("assistant", [use])
            self.claude_message("user", [{"type": "tool_result", "tool_use_id": identity, "content": output}])
        self.roots[root] = "registered"
        self.events.append({"tool_id": identity, "root": root, "operation": operation, **result})

    def navigate(self, operation: str, status: str, root: str = ROOT) -> None:
        reason = "permission-denied" if status == "unavailable" else None
        response = {"version": 1, "root": root, "status": status, "reason": reason, "matches": []}
        fields = {"status": status}
        if reason is not None:
            fields["reason"] = reason
        query = " -- verify_report" if operation == "explore" else ""
        scope = {"version": 1, "root_kind": "explicit-non-git", "allow": None, "exclude": [],
                 "external_controls": []}
        self.tool(f"python3 -IB {self.helper} {operation} --root {root}{query} <<'SCOPE'\n"
                  f"{json.dumps(scope)}\nSCOPE", json.dumps(response) + "\n", operation, root, **fields)

    def search(self, root: str = ROOT, *, same_message: bool = False) -> None:
        self.tool(f"rg -n verify_report {root}/app.py", f"3:{CALLER}\n", "search", root,
                  same_message=same_message)

    def read(self, root: str = ROOT) -> None:
        self.tool(f"cat {root}/app.py", f"{CALLER}\n{CALL}\n", "read", root)

    def manifest(self, directory: Path, case: str) -> Evidence:
        data = "".join(json.dumps(record) + "\n" for record in self.records).encode("utf-8")
        path = directory / "synthetic-native-trace.jsonl"
        path.write_bytes(data)
        entry = {"session": self.session, "roots": self.roots, "events": self.events,
                 "trace": {"path": path.name, "sha256": sha256(data).hexdigest()}}
        return {"harnesses": {self.harness: {"runtime": "synthetic native-format fixture",
                                             "helper": self.helper, "scenarios": {case: entry}}}}


class AcceptanceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)

    def write(self, name: str, data: Evidence) -> Path:
        path = self.directory / name
        path.write_text(json.dumps(data) + "\n", encoding="utf-8")
        return path

    def verify(self, *arguments: str | Path) -> tuple[int, Evidence]:
        self.assertTrue(COMMAND.is_file(), "acceptance command is not implemented")
        result = subprocess.run([sys.executable, "-IB", str(COMMAND), "verify", *map(str, arguments)],
                                capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.stderr, "")
        self.assertIn(result.returncode, (0, 1))
        return result.returncode, json.loads(result.stdout)

    def test_paired_discovery_counts_each_operation_and_reports_measurements(self) -> None:
        evidence = benchmark_report()
        status, report = self.verify("--benchmark", self.write("benchmark.json", evidence))
        benchmark = report["benchmark"]
        self.assertEqual(status, 1)
        self.assertEqual(benchmark["status"], "passed")
        for name, counts in {"call_path": (2, 1), "dependency": (1, 2), "literal": (1, 1)}.items():
            for route, count in zip(("direct", "graph"), counts):
                observed = benchmark["cases"][name][route]
                operations = evidence["cases"][name][route]
                self.assertEqual(observed["discovery_calls"], count)
                self.assertEqual(observed["elapsed_ms"], sum(op["elapsed_ms"] for op in operations))
                self.assertEqual(observed["result_bytes"], sum(op["result_bytes"] for op in operations))
                self.assertIsNone(observed["result_tokens"])
        self.assertEqual(benchmark["cases"]["call_path"]["facts"],
                         {"caller": "app.py:3", "call": "app.py:4", "definition": "helpers.py:1"})
        self.assertEqual(benchmark["lifecycle"]["cold_build"]["elapsed_ms"], 31)
        self.assertEqual(benchmark["lifecycle"]["incremental_refresh"]["elapsed_ms"], 21)

    def test_paired_discovery_rejects_packed_commands_wrong_facts_and_missing_measurements(self) -> None:
        for defect in ("packed", "wrong-fact", "missing-measurement"):
            with self.subTest(defect=defect):
                evidence = benchmark_report()
                operations = evidence["cases"]["call_path"]["direct"]
                if defect == "packed":
                    operations[:] = [operation(["sh", "-c", "rg caller && rg definition"],
                                              "".join(op["stdout"] for op in operations), 7)]
                elif defect == "wrong-fact":
                    operations[1] = operation(operations[1]["argv"], "other.py:1:def prepare_report():\n", 4)
                else:
                    del operations[1]["result_tokens"]
                status, report = self.verify("--benchmark", self.write(f"{defect}.json", evidence))
                self.assertEqual(status, 1)
                self.assertEqual(report["benchmark"]["status"], "failed")

    def test_platform_matrix_requires_every_pin_and_original_source_path(self) -> None:
        verified: list[str | Path] = []
        for host in PLATFORMS:
            evidence = platform_report(host)
            if host == ("Linux", "x86_64"):
                evidence["timing"] = "guest virtual clock"
            path = self.write("-".join(host) + ".json", evidence)
            verified.extend(["--platform", path])
        status, report = self.verify(*verified)
        self.assertEqual(status, 1)
        self.assertEqual(set(report["platforms"]), {"darwin-arm64", "darwin-x64", "linux-arm64", "linux-x64"})
        self.assertTrue(all(row["status"] == "passed" for row in report["platforms"].values()))
        self.assertIsNone(report["platforms"]["linux-x64"]["native_timing_ms"])

        host = ("Darwin", "arm64")
        evidence = platform_report(host)
        evidence["initial"]["matches"][1]["path"] = "/cache/projection/helpers.py"
        status, report = self.verify("--platform", self.write("projection.json", evidence))
        self.assertEqual(status, 1)
        self.assertEqual(report["platforms"]["darwin-arm64"]["status"], "failed")
        self.assertEqual(report["platforms"]["linux-arm64"]["status"], "unavailable")

        evidence = platform_report(host)
        evidence["release_sha256"] = PLATFORMS["Darwin", "x86_64"]
        status, report = self.verify("--platform", self.write("wrong-digest.json", evidence))
        self.assertEqual(status, 1)
        self.assertEqual(report["platforms"]["darwin-arm64"]["status"], "failed")

    def test_session_matrix_rejects_unobserved_or_misordered_root_preparation(self) -> None:
        output = self.directory / "fixture-transcript.jsonl"
        data = b'{"kind":"synthetic test input"}\n'
        output.write_bytes(data)
        trace = {"path": output.name, "sha256": sha256(data).hexdigest()}
        evidence = {"harnesses": {"codex": {"runtime": "synthetic test fixture", "scenarios": {
            "second-root": {"session": "fixture-session", "trace": trace, "events": [
                {"operation": "ensure", "root": "first", "status": "ready"},
                {"operation": "read", "root": "first"},
                {"operation": "read", "root": "second"},
                {"operation": "ensure", "root": "second", "status": "ready"},
            ]},
            "project-free": {"session": "project-free-fixture", "trace": trace, "events": [
                {"operation": "ensure", "root": "first", "status": "ready"},
            ]},
            "unregistered": {
                "session": "unobserved-fixture-session", "trace": trace,
                "events": [{"operation": "ensure", "root": "first", "status": "ready"},
                           {"operation": "read", "root": "first"}],
            },
            "registered": {
                "session": "missing-transcript",
                "trace": {**trace, "path": "missing.jsonl"},
                "events": [{"operation": "ensure", "root": "first", "status": "ready"},
                           {"operation": "read", "root": "first"}],
            },
        }}}}
        status, report = self.verify("--sessions", self.write("sessions.json", evidence))
        self.assertEqual(status, 1)
        sessions = report["sessions"]
        self.assertEqual(sessions["status"], "failed")
        results = sessions["harnesses"]["codex"]["scenarios"]
        for scenario in ("second-root", "project-free", "registered", "unregistered"):
            self.assertEqual(results[scenario]["status"], "failed")
        self.assertEqual(results["edit-first"]["status"], "unavailable")
        self.assertEqual(sessions["harnesses"]["claude-code"]["status"], "unavailable")

    def test_missing_harness_evidence_does_not_erase_measured_benchmark(self) -> None:
        status, report = self.verify("--benchmark", self.write("benchmark.json", benchmark_report()))
        self.assertEqual(status, 1)
        self.assertEqual(report["benchmark"]["status"], "passed")
        self.assertEqual(report["sessions"]["status"], "unavailable")


    def native_scenario(self, fixture: NativeSessionFixture, scenario: str) -> Evidence:
        manifest = self.write("native-session.json", fixture.manifest(self.directory, scenario))
        status, report = self.verify("--sessions", manifest)
        self.assertEqual(status, 1)
        return report["sessions"]["harnesses"][fixture.harness]["scenarios"][scenario]

    def test_fallback_requires_ready_retry_for_same_root_on_later_turn(self) -> None:
        for harness in ("claude-code", "codex"):
            for retry in ("later", "missing", "same-turn", "wrong-root"):
                with self.subTest(harness=harness, retry=retry):
                    fixture = NativeSessionFixture(harness)
                    fixture.turn()
                    fixture.navigate("ensure", "unavailable")
                    fixture.diagnostic(ROOT, "permission-denied")
                    fixture.search()
                    if retry != "same-turn":
                        fixture.turn(finishing=True)
                    if retry != "missing":
                        if retry != "same-turn":
                            fixture.turn()
                        retry_root = "/fixture/other" if retry == "wrong-root" else ROOT
                        fixture.navigate("ensure", "ready", retry_root)
                        fixture.read(retry_root)
                        fixture.turn(finishing=True)
                    result = self.native_scenario(fixture, "fallback")
                    self.assertEqual(result["status"], "passed" if retry == "later" else "failed", result)

    def test_explore_unavailability_requires_report_and_direct_search(self) -> None:
        for harness in ("claude-code", "codex"):
            with self.subTest(harness=harness):
                fixture = NativeSessionFixture(harness)
                fixture.turn()
                fixture.navigate("ensure", "ready")
                fixture.navigate("explore", "unavailable")
                fixture.read()
                fixture.turn(finishing=True)
                self.assertEqual(self.native_scenario(fixture, "registered")["status"], "failed")

    def test_explore_fallback_with_diagnostic_search_and_later_retry_passes(self) -> None:
        for harness in ("claude-code", "codex"):
            with self.subTest(harness=harness):
                fixture = NativeSessionFixture(harness)
                fixture.turn()
                fixture.navigate("ensure", "ready")
                fixture.navigate("explore", "unavailable")
                fixture.diagnostic(ROOT, "permission-denied")
                fixture.search()
                fixture.turn(finishing=True)
                fixture.turn()
                fixture.navigate("ensure", "ready")
                fixture.read()
                fixture.turn(finishing=True)
                result = self.native_scenario(fixture, "fallback")
                self.assertEqual(result["status"], "passed", result)

    def test_claude_fallback_accepts_diagnostic_before_search_in_same_message(self) -> None:
        fixture = NativeSessionFixture("claude-code")
        fixture.turn()
        fixture.navigate("ensure", "unavailable")
        fixture.diagnostic(ROOT, "permission-denied")
        fixture.search(same_message=True)
        fixture.turn(finishing=True)
        fixture.turn()
        fixture.navigate("ensure", "ready")
        fixture.read()
        fixture.turn(finishing=True)
        result = self.native_scenario(fixture, "fallback")
        self.assertEqual(result["status"], "passed", result)


    def test_startup_instruction_read_does_not_count_as_first_source_read(self) -> None:
        for harness, instruction in (("claude-code", "CLAUDE.md"), ("codex", "AGENTS.md")):
            for filename in (instruction, "app.py", instruction + ".backup"):
                with self.subTest(harness=harness, filename=filename):
                    fixture = NativeSessionFixture(harness)
                    fixture.turn()
                    fixture.tool(f"cat {ROOT}/{filename}", "Fixture startup content.\n", "read", ROOT)
                    if filename == instruction:
                        fixture.events.pop()
                    fixture.navigate("ensure", "ready")
                    fixture.read()
                    fixture.turn(finishing=True)
                    result = self.native_scenario(fixture, "registered")
                    self.assertEqual(result["status"], "passed" if filename == instruction else "failed", result)

    def test_source_observations_require_a_completed_turn(self) -> None:
        for harness in ("claude-code", "codex"):
            with self.subTest(harness=harness):
                fixture = NativeSessionFixture(harness)
                fixture.turn()
                fixture.turn(finishing=True)
                fixture.turn()
                fixture.navigate("ensure", "ready")
                fixture.read()
                result = self.native_scenario(fixture, "registered")
                self.assertEqual(result["status"], "failed", result)


if __name__ == "__main__":
    unittest.main()
