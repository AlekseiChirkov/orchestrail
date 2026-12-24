#!/usr/bin/env python3
"""Offline contract tests for the repair command line."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parent
EP = "T-01.E1"
AT = EP + ".A1"
TEST = "tests/test_a.py"
STATE = """## Task Analysis
### Assumptions

## Solution Design
### Decision
Use f.
### Invariants
- f is pure
### Off-limits
- no network

## Subtask Progress
T-01 | alpha | atomic-tests: green | atomic-execution: complete | atomic-validation: failed
  last_action: pav-check NEEDS WORK
  target_files: src/a.py, tests/test_a.py
  blocker: none
  notes: tdd: red digest — AC-1 → test_f
  branch: feat/alpha
  base_commit: {base}
  commits: {commits}
T-02 | beta | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: none
  target_files: src/b.py
  blocker: none
  notes:
"""
AUDIT = """
import os, runpy, sys
def guard(event, args):
    if event == 'subprocess.Popen':
        executable, argv, *_ = args
        if os.path.basename(executable) == 'git' and isinstance(argv, (list, tuple)):
            cmd = [arg for arg in argv[1:] if arg != '--no-pager']
            if cmd and (cmd[0] in ('rev-parse','status','diff-tree','rev-list','cat-file','ls-files')
                        or cmd[:2] == ['merge-base','--is-ancestor']):
                return
    elif event not in ('os.exec','os.spawn','os.system','os.posix_spawn','os.fork',
                       'os.forkpty','pty.spawn','_posixsubprocess.fork_exec'):
        return
    os._exit(97)
sys.addaudithook(guard)
sys.argv.pop(0)
runpy.run_path(sys.argv[0], run_name='__main__')
"""


def canonical(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def digest(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def seal(value: dict) -> None:
    value.pop("record_digest", None)
    value["record_digest"] = digest(canonical(value)[:-1])


def write(path: Path, data: bytes | str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data if isinstance(data, bytes) else data.encode())


class RepairCase(unittest.TestCase):
    def fixture(self, *, stub: bool = False, amended: bool = False) -> None:
        temp = tempfile.TemporaryDirectory(prefix="repair-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.repo = self.root / "R"
        self.repo.mkdir()
        home = self.root / "home"
        home.mkdir()
        self.env = dict(PATH=os.environ["PATH"], HOME=str(home), XDG_CONFIG_HOME=str(home / ".config"),
                        GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                        GIT_AUTHOR_NAME="Fixture", GIT_COMMITTER_NAME="Fixture",
                        GIT_AUTHOR_EMAIL="fixture@example.invalid", GIT_COMMITTER_EMAIL="fixture@example.invalid")
        self.git("init", "--initial-branch=feat/alpha")
        write(self.repo / "src/a.py", "def f():\n    return 1\n")
        write(self.repo / "src/b.py", "B = 1\n")
        write(self.repo / ".gitignore", "/.ai/tasks/*/*/repairs/\n/.ai/tasks/*/*/verification/\n")
        write(self.repo / ".ai/context/runbook.md", "## Commands\ntest: python3 -m unittest\nlint: (none)\n")
        self.base = self.commit("chore: initialize")
        write(self.repo / TEST, "from src.a import f\n\ndef test_f():\n    assert f() == 2\n")
        if stub:
            write(self.repo / "src/c.py", "def g(): ...\n")
        self.c1 = self.commit("test: f returns two")
        write(self.repo / "src/a.py", "def f():\n    return 2\n")
        if stub:
            write(self.repo / "src/c.py", "def g(): return 2\n")
        if amended:
            with (self.repo / TEST).open("a") as output:
                output.write("    assert f() != 1\n")
        self.c2 = self.commit("feat: f returns two")
        self.task = self.repo / ".ai/tasks/todo/task-01-demo"
        self.state = self.task / "state.md"
        self.commits = f"{self.c1} test: f returns two, {self.c2} feat: f returns two"
        write(self.state, STATE.format(base=self.base, commits=self.commits))
        write(self.task / "plan.md", """## Subtasks
| ID | Name | Depends On | Type | Status |
|---|---|---|---|---|
| T-01 | alpha | — | leaf | done |
| T-02 | beta | T-01 | leaf | not-started |
""")
        self.description = self.task / "T-01-alpha/description.md"
        write(self.description, "## Scope\nTarget files: src/a.py, tests/test_a.py\n"
              "## Acceptance Criteria\n- f returns two\n- f is callable\n")
        self.review = self.task / "verification/reviews/T-01/1.json"
        self.draft_path = self.task / "repairs/drafts/T-01.classification.json"
        self.model = self.root / "model.json"
        write(self.model, canonical(dict(status="session-default", requested=None, resolved=None)))
        self.work = ["--work", self.repo, "--task", self.task]
        self.open_args = [*self.work, "--leaf", "T-01", "--review", self.review, "--no-policy"]
        self.episode = [*self.work, "--episode", EP]
        self.classify_args = [*self.episode, "--review", self.review, "--draft", self.draft_path]
        self.reserve_args = [*self.episode, "--slot", "local", "--harness", "codex", "--no-policy",
                             "--model", self.model]
        self.prepare()
        self.draft = {"schema_version": 1, "kind": "repair_classification_draft", "leaf_id": "T-01",
                      "findings": [{"finding": "T-01/F1", "class": "local-defect", "question": None,
                                    "expected": "f returns two per AC-1",
                                    "reproduction": dict(kind="failing-check", test=None, check="test")}]}
        self.publish()

    def git(self, *args: str) -> str:
        return subprocess.check_output(["git", *args], cwd=self.repo, env=self.env, text=True).strip()

    def commit(self, subject: str) -> str:
        self.git("add", ".")
        self.git("commit", "-qm", subject)
        return self.git("rev-parse", "HEAD")

    def prepare(self) -> None:
        result = subprocess.run([sys.executable, "-IB", SCRIPTS / "scoped-verification.py", "prepare",
                                 *self.work, "--level", "leaf", "--scope-key", "T-01",
                                 "--description", self.description, "--base", self.base,
                                 "--listed", "src/a.py", "--listed", TEST],
                                cwd=self.repo, env=self.env, capture_output=True)
        self.assertEqual(result.returncode, 0, (result.stdout, result.stderr))
        prep = json.loads(result.stdout)["preparation"]
        self.finding = dict(id="T-01/F1", severity="important", title="Unexpected function result",
                            obligations=["AC-1"], check="test", status="open", same_as=None, decision=None,
                            evidence=["Observed an unexpected return value."],
                            locations=[dict(path="src/a.py", line=2), dict(path=TEST, line=None)])
        self.record = {key: prep[key] for key in ("subject", "contract", "preparation_digest", "recheck")}
        self.record.update(schema_version=1, kind="review_record", level="leaf", step="check",
                           scope_key="T-01", seq=1, verdict="NEEDS WORK", tier="standard", scope="full-leaf",
                           minimum_scope=prep["recheck"]["minimum_scope"], expansion_reasons=prep["recheck"]["reasons"],
                           findings=[self.finding], outcomes=[], interface_impact=[], reviewed_paths=["src/a.py", TEST],
                           tdd_audit=dict(atomic_tests="green", outcome="performed"), created_at="2026-12-07T00:00:00Z",
                           checks=[dict(check="test", receipt_id=digest(b"test"), evidence="usable",
                                        command_status=dict(kind="exit", code=1), action="executed")],
                           obligations=[dict(id=o["id"], kind=o["kind"], text_sha256=o["text_sha256"],
                                             state="failed" if o["id"] == "AC-1" else "verified",
                                             method=["inspection"], evidence_paths=[], risks=[], note="Inspected f.")
                                        for o in prep["obligations"]])

    def replace(self, old: str, new: str) -> None:
        state = self.state.read_text()
        self.assertIn(old, state)
        write(self.state, state.replace(old, new, 1))

    def publish(self) -> None:
        seal(self.record)
        data = canonical(self.record)
        write(self.review, data)
        previous = getattr(self, "note", None)
        self.note = f"verification: review T-01 check #1 full-leaf {digest(data)}"
        if previous and previous in self.state.read_text():
            self.replace(previous, self.note)
        else:
            self.replace("→ test_f", "→ test_f; " + self.note)
        self.draft["review"] = dict(seq=1, file_sha256=digest(data))
        write(self.draft_path, canonical(self.draft))

    def invoke(self, command: str, *args: object, status: int = 0, reason: str = "") -> dict:
        helper = SCRIPTS / "repair-episode.py"
        flags = ["-c", AUDIT] if helper.exists() else []
        result = subprocess.run([sys.executable, "-IB", *flags, helper, command, *args],
                                cwd=self.repo, env=self.env, capture_output=True, timeout=20)
        self.assertEqual(result.returncode, status, (command, result.stdout, result.stderr))
        self.assertEqual(len(result.stdout.splitlines()), 1, result.stderr)
        body = json.loads(result.stdout)
        self.assertEqual(result.stdout, canonical(body))
        self.assertIs(body["ok"], status == 0)
        self.assertEqual(body["subcommand"], command)
        if reason:
            self.assertEqual(body["reasons"], [reason])
            self.assertTrue(result.stderr.startswith(f"{reason}: ".encode()))
        self.assertNotIn(self.finding["title"].encode(), result.stderr)
        return body

    def append(self, line: str) -> None:
        state = self.state.read_text()
        if "## Repair Episodes" not in state:
            state += "\n## Repair Episodes\n"
        write(self.state, state + line + "\n")

    def save(self, response: dict) -> None:
        path = self.task / response["record_path"]
        self.assertTrue(path.resolve().is_relative_to(self.task / "repairs"))
        self.assertFalse(path.exists())
        data = canonical(response["record"])
        self.assertIn("record " + digest(data), response["line"])
        write(path, data)
        self.append(response["line"])

    def opening(self) -> None:
        response = self.invoke("open", *self.open_args)
        self.assertEqual(response["line"], f"- {EP} | opened | contract {self.record['contract']['contract_digest']}"
                         f" | review #1 {digest(self.review.read_bytes())} | policy bounded-local@1 file none"
                         f" | branch feat/alpha | worktree {digest(os.fsencode(self.repo))} | prior none")
        self.append(response["line"])

    def classify(self, reason: str = "") -> dict:
        response = self.invoke("classify", *self.classify_args)
        record = response["record"]
        self.assertEqual(response["record_path"], f"repairs/classifications/{EP}.C1.json")
        self.assertEqual(record["kind"], "repair_classification")
        self.assertEqual(record["episode_id"], EP)
        self.assertIs(record["eligible"], not reason)
        self.assertEqual(record["reasons"], sorted(set(record["reasons"])))
        if reason:
            self.assertIn(reason, record["reasons"])
            self.assertEqual(response["close_line"], f"- {EP} | closed | ineligible | {record['reasons'][0]}")
        else:
            self.assertEqual(record["reasons"], [])
            self.assertIsNone(response["close_line"])
        self.assertEqual(response["line"], f"- {EP} | classified | C1 record {digest(canonical(record))}"
                         f" | review #1 | eligible {'no' if reason else 'yes'}"
                         f" | reasons {','.join(record['reasons']) or 'none'}")
        expected = record.copy()
        seal(expected)
        self.assertEqual(record, expected)
        return response


class EligibilityTests(RepairCase):
    def test_repeated_notes(self) -> None:
        self.fixture()
        self.replace("  notes: tdd:", "  notes: first group\n  notes: tdd:")
        self.opening()
        self.classify()
        self.fixture()
        self.replace("  notes: tdd:", "  notes: first group\n         tdd: characterize — original behavior\n  notes: tdd:")
        self.replace("; " + self.note, "\n         " + self.note)
        self.opening()
        self.assertEqual(self.classify()["record"]["test_mode"], "characterize")
        self.replace(self.note, self.note + "\n  notes: verification: review T-01 check none — unavailable")
        self.invoke("classify", *self.classify_args, status=1, reason="review-unavailable")

    def test_cross_leaf_fix_directory(self) -> None:
        self.fixture()
        self.replace("T-02 | beta", "T-02-fix-beta | beta")
        self.replace("target_files: src/b.py", "target_files: a.py")
        write(self.task / "T-02-fix-beta/description.md", f"## Context\nworking_dir: {self.repo}/src\n")
        self.opening()
        finding = self.classify("class-ineligible")["record"]["findings"][0]
        self.assertEqual(finding["class"], "contract-divergence")
        self.assertEqual(finding["overrides"], ["cross-leaf"])

    def test_own_fix_directory(self) -> None:
        self.fixture()
        leaf = "T-01-fix-alpha"
        self.description.parent.rename(self.task / leaf)
        self.replace("T-01 | alpha", leaf + " | alpha")
        description = self.task / leaf / "description.md"
        result = subprocess.run([sys.executable, "-IB", SCRIPTS / "scoped-verification.py", "prepare",
                                 *self.work, "--level", "leaf", "--scope-key", leaf,
                                 "--description", description, "--base", self.base,
                                 "--listed", "src/a.py", "--listed", TEST],
                                cwd=self.repo, env=self.env, capture_output=True)
        self.assertEqual(result.returncode, 0, (result.stdout, result.stderr))
        prepared = json.loads(result.stdout)["preparation"]
        self.record.update({key: prepared[key] for key in ("subject", "contract", "preparation_digest", "recheck")})
        self.record["scope_key"] = leaf
        self.finding["id"] = leaf + "/F1"
        seal(self.record)
        review = self.task / "verification/reviews" / leaf / "1.json"
        write(review, canonical(self.record))
        self.replace(self.note, f"verification: review {leaf} check #1 full-leaf {digest(review.read_bytes())}")
        self.draft["leaf_id"] = leaf
        self.draft["review"]["file_sha256"] = digest(review.read_bytes())
        self.draft["findings"][0]["finding"] = self.finding["id"]
        draft = self.task / "repairs/drafts" / (leaf + ".classification.json")
        write(draft, canonical(self.draft))
        self.append(self.invoke("open", *self.work, "--leaf", leaf, "--review", review, "--no-policy")["line"])
        result = self.invoke("classify", *self.work, "--episode", leaf + ".E1", "--review", review, "--draft", draft)
        self.assertIs(result["record"]["eligible"], True)
        self.save(result)
        contract = self.invoke("reserve", *self.work, "--episode", leaf + ".E1", "--slot", "local",
                               "--harness", "codex", "--no-policy", "--model", self.model)["record"]
        self.assertEqual(contract["description"]["path"], leaf + "/description.md")

    def test_fix_prefix_is_not_parent(self) -> None:
        self.fixture()
        write(self.task / "T-01-fix-other/description.md", "## Scope\nTarget files: src/unrelated.py\n")
        self.opening()
        self.save(self.classify())
        contract = self.invoke("reserve", *self.reserve_args)["record"]
        self.assertEqual(contract["description"]["path"], "T-01-alpha/description.md")
        self.assertEqual(contract["allowed_paths"], ["src/a.py"])

    def test_review_binding(self) -> None:
        self.fixture()
        state = self.state.read_bytes()
        self.opening()
        write(self.state, state)
        self.replace(self.note, "verification: review T-01 check none — unavailable")
        self.invoke("open", *self.open_args, status=1, reason="review-unavailable")
        write(self.state, state)
        data = self.review.read_bytes()
        write(self.review, data[:-1] + b" ")
        self.invoke("open", *self.open_args, status=1, reason="review-invalid")
        self.record["subject"]["head"] = self.base
        self.publish()
        self.invoke("open", *self.open_args, status=1, reason="review-invalid")

    def test_reopen(self) -> None:
        self.fixture()
        self.opening()
        self.invoke("open", *self.open_args, status=1, reason="episode-open")
        self.append(f"- {EP} | closed | exhausted | local")
        self.invoke("open", *self.open_args, status=1, reason="reopen-required")
        closed = self.state.read_bytes()
        self.replace("### Assumptions", f"### Assumptions\n- repair-reopen: {EP} — owner fixed the test data (source: user)")
        line = self.invoke("open", *self.open_args)["line"]
        self.assertTrue(line.startswith("- T-01.E2 | opened |"))
        self.assertTrue(line.endswith(f" | prior {EP}"))
        write(self.state, closed)
        write(self.description, self.description.read_text().replace("two", "three"))
        self.prepare()
        self.publish()
        self.assertTrue(self.invoke("open", *self.open_args)["line"].startswith("- T-01.E2 | opened |"))

    def test_draft(self) -> None:
        self.fixture()
        self.opening()
        self.classify()
        self.draft_path.unlink()
        self.classify("draft-invalid")
        for invalid in (b"{", canonical(self.draft | {"review": self.draft["review"] | {"seq": 2}}),
                        canonical(self.draft | {"findings": []}),
                        canonical(self.draft | {"findings": self.draft["findings"] * 2})):
            write(self.draft_path, invalid)
            self.classify("draft-invalid")

    def test_overrides(self) -> None:
        for code in ("critical-severity", "invariant-or-off-limits", "risk-hard", "risk-contract", "cross-leaf"):
            self.fixture()
            if code == "critical-severity":
                self.finding["severity"] = "critical"
            elif code == "invariant-or-off-limits":
                self.finding["obligations"].append("INV-1")
            elif code == "cross-leaf":
                self.finding["locations"] = [dict(path="src/b.py", line=1)]
            else:
                self.record["obligations"][0]["risks"] = ["security" if code == "risk-hard" else "uncertain"]
            self.publish()
            self.opening()
            finding = self.classify("class-ineligible")["record"]["findings"][0]
            self.assertEqual(finding["overrides"], [code])
            self.assertEqual(finding["class"], "contract-divergence" if code in ("cross-leaf", "risk-contract")
                             else "hard-stop")

    def test_obligations(self) -> None:
        self.fixture()
        self.record["obligations"][1]["state"] = "unverified"
        self.publish()
        self.opening()
        self.classify("unlinked-obligation")
        self.fixture()
        self.record["findings"].append(self.finding | dict(id="T-01/F2", status="owner-decision"))
        self.publish()
        self.opening()
        self.classify("owner-decision-pending")

    def test_reproduction(self) -> None:
        for mode in ("ordinary", "n-a", "characterize"):
            self.fixture()
            reproduction = dict(kind="new-test", test=None, check=None)
            if mode == "n-a":
                self.replace("atomic-tests: green", "atomic-tests: n-a")
            elif mode == "characterize":
                self.replace("tdd: red digest", "tdd: characterize")
            else:
                reproduction.update(kind="frozen-test", test="tests/test_z.py::test_x")
            self.draft["findings"][0]["reproduction"] = reproduction
            self.publish()
            self.opening()
            self.classify("reproduction-invalid")

    def test_close(self) -> None:
        self.fixture()
        self.opening()
        self.draft_path.unlink()
        invalid = self.classify("draft-invalid")
        self.save(invalid)
        self.assertEqual(self.invoke("close", *self.episode)["line"], invalid["close_line"])
        self.fixture()
        self.draft["findings"][0].update({"class": "missing-context", "question": "Which example defines f?"})
        self.publish()
        self.opening()
        self.save(self.classify())
        self.assertEqual(self.invoke("close", *self.episode, "--terminal", "ineligible",
                                     "--detail", "intent-unresolved")["line"],
                         f"- {EP} | closed | ineligible | intent-unresolved")

    def test_ledger_integrity(self) -> None:
        self.fixture()
        self.opening()
        valid = self.state.read_bytes()
        attempt = [*self.work, "--attempt", AT]
        leaf = [*self.work, "--leaf", "T-01"]
        event = self.root / "event.json"
        write(event, canonical(dict(schema_version=1, action="inactive-resume", attempt_id=None,
                                    permission="allowed", ownership="ended", delivery=None, worker_ref=None)))
        calls = {"open": self.open_args, "classify": self.classify_args, "reserve": self.reserve_args,
                 "status": [*leaf, "--harness", "codex", "--no-policy"], "pending": ["--task", self.task],
                 "recover-bookkeeping": leaf, "finalize": self.episode, "next-action": [*leaf, "--event", event],
                 "dispatch": attempt, "check": [*attempt, "--stage", "red"],
                 "outcome": [*attempt, "--harness", "codex", "--no-policy"],
                 "cancel": [*attempt, "--reason", "spawn-refused"], "close": self.episode}
        for suffix in (" | extra", "\n## Repair Episodes", f"\n- {AT} | dispatched", None):
            write(self.state, valid)
            if suffix is None:
                self.save(self.classify())
                response = self.invoke("reserve", *self.reserve_args)
                self.save(response)
                path = self.task / response["record_path"]
                write(path, path.read_bytes() + b" ")
            else:
                write(self.state, valid.rstrip() + suffix.encode() + b"\n")
            for command, args in calls.items():
                self.invoke(command, *args, status=1, reason="ledger-invalid")

    def test_history(self) -> None:
        self.fixture()
        self.opening()
        self.save(self.classify())
        legacy = f"{self.c1[:12]} test: f returns two, three and four"
        current = self.commits
        for value in (f"{legacy}, {self.c2[:12]} feat: f returns two", f"{self.c1}, {self.c2}",
                      f"{legacy}, {self.c2}", f"{self.c1}, {self.c2} feat: f returns two",
                      "zz test: x, " + self.c2, f"{self.c1} feat: hidden, {self.c2}"):
            self.replace(current, value)
            current = value
            if "hidden" in value or value.startswith("zz"):
                self.invoke("reserve", *self.reserve_args, status=1, reason="commits-invalid")
            else:
                record = self.invoke("reserve", *self.reserve_args)["record"]
                self.assertEqual(record["frozen_tests"], [dict(path=TEST, sha256=digest((self.repo / TEST).read_bytes()))])

    def test_frozen_paths(self) -> None:
        self.fixture(amended=True)
        self.opening()
        self.save(self.classify())
        record = self.invoke("reserve", *self.reserve_args)["record"]
        self.assertEqual(record["allowed_paths"], ["src/a.py"])
        self.assertEqual(record["frozen_tests"], [dict(path=TEST, sha256=digest((self.repo / TEST).read_bytes()))])
        self.fixture(stub=True)
        self.replace("target_files: src/a.py", "target_files: src/c.py, src/a.py")
        self.opening()
        self.save(self.classify())
        record = self.invoke("reserve", *self.reserve_args)["record"]
        self.assertEqual([item["path"] for item in record["frozen_tests"]], ["src/c.py", TEST])
        self.fixture(stub=True)
        self.replace("target_files: src/a.py", "target_files: src/c.py, src/a.py")
        self.finding["locations"] = [dict(path="src/c.py", line=1)]
        self.publish()
        self.opening()
        self.classify("frozen-location")

    def test_locations(self) -> None:
        for kind, paths, reason in (("local-defect", [], ""), ("local-defect", [TEST], "frozen-location"),
                                    ("test-missing", [TEST], "")):
            self.fixture()
            self.finding["locations"] = [dict(path=path, line=None) for path in paths]
            if kind == "test-missing":
                self.draft["findings"][0].update({"class": kind, "reproduction": dict(kind="coverage", test=None, check=None)})
            self.publish()
            self.opening()
            self.classify(reason)

    def test_policy(self) -> None:
        self.fixture()
        path = self.root / "policy.json"
        policy = dict(schema_version=1, policy_id="owner-repair", policy_version="1", start="local", escalation={})
        data = canonical(policy)
        write(path, data)
        self.invoke("check-policy", "--policy", path, "--harness", "codex")
        result = self.invoke("open", *self.open_args[:-1], "--policy", path)
        self.assertIn(f" | policy bounded-local@1 file owner-repair@1 {digest(data)} | ", result["line"])
        for invalid in (canonical(policy | {"extra": True}), b'{"start":"local",' + data[1:],
                        canonical(policy | {"start": "unknown"}), data + b" " * 1048576):
            write(path, invalid)
            self.invoke("check-policy", "--policy", path, status=1)
            self.invoke("open", *self.open_args[:-1], "--policy", path, status=1, reason="policy-invalid")

    def test_registry(self) -> None:
        self.fixture()
        result = self.invoke("version")
        self.assertEqual(result["schema_version"], 1)
        self.assertEqual(result["registries"]["Repair classes"], [
            "local-defect", "test-missing", "missing-context", "test-basis",
            "infrastructure", "contract-divergence", "hard-stop"])


if __name__ == "__main__":
    unittest.main()
