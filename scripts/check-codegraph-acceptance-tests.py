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


if __name__ == "__main__":
    unittest.main()
