#!/usr/bin/env python3
"""Offline contract tests for the repair command line."""
import hashlib
import json
import os
from pathlib import Path
import runpy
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



class ReservationCase(RepairCase):
    strong = dict(provider="anthropic", id="example-strong")
    ordinary = dict(provider="anthropic", id="example")

    def begin(self, start: str = "", *, effort: str | None = None, model: bool = True) -> None:
        self.policy = self.root / "repair-policy.json"
        self.local = self.root / "local.json"
        write(self.local, self.model.read_bytes())
        self.config = ["--no-policy"]
        if start:
            self.entry = dict(model=self.strong if model else None, effort=effort)
            write(self.policy, canonical(dict(schema_version=1, policy_id="owner-repair", policy_version="1",
                                              start=start, escalation={"claude": self.entry})))
            self.config = ["--policy", self.policy]
        self.append(self.invoke("open", *self.open_args[:-1], *self.config)["line"])
        response = self.classify()
        self.save(response)
        self.classification = response["record"]
        self.leaf = [*self.work, "--leaf", "T-01", "--harness", "claude"]
        self.attempt = [*self.work, "--attempt", AT]

    def status(self, action: str) -> dict:
        result = self.invoke("status", *self.leaf, *self.config)
        self.assertEqual(result["kind"], "repair_status")
        self.assertEqual(result["leaf_id"], "T-01")
        self.assertEqual(result["next_action"], action)
        return result

    def book(self, *options: object, slot: str = "local", reason: str = "", invalid: bool = False) -> dict:
        before = self.state.read_bytes()
        args = [*self.episode, "--slot", slot, "--harness", "claude", *self.config, "--model", self.model]
        if slot == "escalated":
            args.extend(["--local-model", self.local])
        result = self.invoke("reserve", *args, *options, status=2 if invalid else int(bool(reason)), reason=reason)
        self.assertEqual(self.state.read_bytes(), before)
        if invalid:
            self.assertEqual(result["error"], "json-invalid")
        if invalid or reason:
            self.assertTrue({"line", "record"}.isdisjoint(result))
        else:
            record = result["record"]
            key = (record["dispatch"]["effort"] or {}).get("decision_key", "none")
            identity = record["dispatch"]["model"]["resolved"]
            name = f"{identity['provider']}/{identity['id']}" if identity else "session-default"
            self.assertEqual(result["line"], f"- {record['attempt_id']} | reserved | slot {slot} | model {name}"
                             f" | effort {key} | record {digest(canonical(record))}")
            self.assertEqual(result["record_path"], f"repairs/contracts/{record['attempt_id']}.json")
            self.assertFalse((self.task / result["record_path"]).exists())
            expected = record.copy()
            seal(expected)
            self.assertEqual(record, expected)
        return result

    def resolve(self, identity: dict) -> None:
        write(self.model, canonical(dict(requested=identity, resolved=identity, status="resolved")))

    def cancel(self, why: str, at: str = AT) -> None:
        result = self.invoke("cancel", *self.work, "--attempt", at, "--reason", why)
        self.assertEqual(result["line"], f"- {at} | cancelled | {why}")
        self.append(result["line"])

    def unchanged(self, slot: str) -> dict:
        # The caller supplies a completed attempt to exercise reservation independently of outcome generation.
        self.append(f"- {AT} | dispatched")
        done = slot == "escalated"
        outcome = dict(schema_version=1, kind="repair_outcome", episode_id=EP, attempt_id=AT, slot=slot,
                       worker="reported", blocker=None, commits=[], tree_clean=True, frozen_tests="intact",
                       review={k: self.classification["review"][k] for k in ("seq", "file_sha256", "verdict")} |
                       dict(scope="full-leaf", minimum_scope=self.record["minimum_scope"]),
                       verdict_source="unchanged-tree", outcome="no-change", progress="not-assessed",
                       resolved=[], remains=[], withdrawn=[], owner_accepted=[], new=[], repeats=[],
                       regressed_obligations=[], terminal="exhausted" if done else None, detail=slot if done else None,
                       next_action="stop" if done else "reserve-escalated")
        seal(outcome)
        sha = digest(canonical(outcome))
        self.save(dict(record=outcome, record_path=f"repairs/outcomes/{AT}.json",
                       line=f"- {AT} | outcome no-change | review #1 | source unchanged-tree | progress not-assessed | record {sha}"))
        return dict(attempt_id=AT, slot=slot, outcome="no-change", progress="not-assessed", record_sha256=sha)


class ReservationTests(ReservationCase):
    def test_contract_stages(self) -> None:
        self.fixture()
        self.begin()
        packet, task_hash = digest(b"packet"), digest(b"task")
        result = self.book("--packet-digest", packet, "--task-contract-hash", task_hash)
        record = result["record"]
        self.assertEqual(set(record), set(("schema_version kind episode_id attempt_id slot task_id leaf_id policy "
            "contract_digest description design_sha256 packet review classification start test_mode frozen_tests "
            "frozen_tests_digest allowed_paths required_checks findings evidence_refs dispatch slots previous_attempts "
            "blocker_codes report_forms record_digest").split()))
        self.assertEqual(record["allowed_paths"], ["src/a.py"])
        self.assertEqual(record["frozen_tests"], [dict(path=TEST, sha256=digest((self.repo / TEST).read_bytes()))])
        self.assertEqual(record["frozen_tests_digest"], digest(canonical(record["frozen_tests"])))
        self.assertEqual(record["packet"], dict(packet_digest=packet, task_contract_hash=task_hash))
        self.assertEqual(record["required_checks"], ["test"])
        self.assertEqual(record["classification"], dict(seq=1, record_digest=self.classification["record_digest"]))
        self.assertEqual(record["report_forms"], ["GREEN"])
        self.assertEqual(record["start"], dict(branch="feat/alpha", head=self.c2, worktree_id=digest(os.fsencode(self.repo))))
        self.assertEqual(record["review"], dict(seq=1, file_sha256=digest(self.review.read_bytes()), verdict="NEEDS WORK"))
        self.assertEqual(record["dispatch"]["model"], dict(status="session-default", requested=None, resolved=None, actual=None))
        self.assertEqual(record["policy"], dict(name="bounded-local", version=1, file=None))
        self.assertEqual(record["blocker_codes"], self.invoke("version")["registries"]["Repair blockers"])
        self.save(result)
        self.append(f"- {AT} | dispatched")
        def stage(name: str, dirty: list, violations: list) -> None:
            result = self.invoke("check", *self.attempt, "--stage", name)
            self.assertEqual(result, dict(ok=True, subcommand="check", schema_version=1, kind="repair_stage_check",
                                          stage=name, attempt_id=AT, dirty=dirty, violations=violations,
                                          frozen_tests="intact", stage_paths=[] if violations else dirty))
        stage("green", [], ["nothing-to-stage"])
        new = "tests/test_b.py"
        write(self.repo / new, "def test_g(): assert 1 == 2\n")
        stage("red", [new], [])
        stage("green", [new], ["scope-exceeded"])
        (self.repo / new).unlink()
        write(self.repo / "src/a.py", "def f(): return 2\n")
        stage("red", ["src/a.py"], ["scope-exceeded"])
        stage("green", ["src/a.py"], [])
        write(self.repo / "src/b.py", "B = 2\n")
        stage("green", ["src/a.py", "src/b.py"], ["scope-exceeded"])

    def test_stage_drift(self) -> None:
        self.fixture()
        self.begin()
        self.save(self.book())
        self.append(f"- {AT} | dispatched")
        write(self.repo / "src/a.py", "def f(): return 2\n")
        for path, violation in ((self.description, "contract-changed"), (self.state, "contract-changed"),
                                (self.repo / TEST, "frozen-tests-changed")):
            old = path.read_bytes()
            write(path, old.replace(b"Use f.", b"Use g.") if path == self.state else old + b" ")
            check = self.invoke("check", *self.attempt, "--stage", "green")
            self.assertIn(violation, check["violations"])
            self.assertEqual(check["stage_paths"], [])
            self.assertEqual(check["frozen_tests"], "changed" if path == self.repo / TEST else "intact")
            write(path, old)

    def test_evidence(self) -> None:
        for mode in ("direct", "capture-output"):
            self.fixture()
            env = self.env.copy()
            if mode == "capture-output":
                env["ORCHESTRAIL_HOME"] = str(SCRIPTS.parent)
            response = json.loads(subprocess.check_output([sys.executable, "-IB", SCRIPTS / "scoped-verification.py",
                                  "run", "--check", "test", *self.work], cwd=self.repo, env=env))
            path = Path(response["receipt_path"])
            output = json.loads(path.read_bytes())["output"]
            self.assertEqual(output["mode"], mode)
            self.record["checks"][0].update(receipt_id=response["receipt_id"], command_status=response["command_status"])
            self.publish()
            notes = [f"tdd: {stage} output — OUTPUT {stage}" for stage in ("red", "green")]
            self.replace(self.note, "; ".join([*notes, self.note]))
            self.begin()
            gap = dict(check="test", receipt_id=response["receipt_id"], mode=None, stdout_sha256=None,
                       stderr_sha256=None, reference=None, artifact_id=None, manifest_sha256=None)
            evidence = gap | dict(mode=mode)
            if mode == "direct":
                evidence.update(stdout_sha256=output["stdout"]["sha256"], stderr_sha256=output["stderr"]["sha256"])
            else:
                evidence.update({k: output[k] for k in ("reference", "artifact_id", "manifest_sha256")})
            self.assertEqual(self.book()["record"]["evidence_refs"], dict(tdd_output=notes, checks=[evidence]))
            write(path, canonical({}))
            self.assertEqual(self.book()["record"]["evidence_refs"], dict(tdd_output=notes, checks=[gap]))

    def test_context(self) -> None:
        self.fixture()
        question = "Which example defines f?"
        self.draft["findings"][0].update({"class": "missing-context", "question": question})
        self.publish()
        self.begin()
        self.book(reason="context-answer-missing")
        answers = self.task / f"repairs/context/{AT}.json"
        good = dict(finding="T-01/F1", question=question, answer="Example one", source="README.md")
        for bad in ([], [good, good], [good | dict(source="")], [good | dict(question="Which?")],
                    [good | dict(answer="one\ntwo")], [good | dict(finding="T-01/F2")]):
            write(answers, canonical(bad))
            self.book("--context-answers", answers, reason="context-answer-missing")
        write(answers, canonical([good]))
        finding = self.book("--context-answers", answers)["record"]["findings"][0]
        self.assertEqual(finding["context_answer"], {k: good[k] for k in ("question", "answer", "source")})

    def test_save_conflict(self) -> None:
        self.fixture()
        self.begin()
        self.resolve(self.ordinary)
        result = self.book()
        final = self.task / result["record_path"]
        temp = final.with_suffix(".json.tmp")
        write(temp, canonical(result["record"]))
        write(final, b"other bytes")
        source = (SCRIPTS.parent / "rules/contract-checkpoints.md").read_text()
        program = "checkpoint_save()" + source.split("checkpoint_save()", 1)[1].split("```", 1)[0]
        verdict = subprocess.check_output(["/bin/sh", "-c", program + '\ncheckpoint_save "$1" "$2" no',
                                           "save", temp, final], env=self.env, cwd=self.repo)
        self.assertEqual(verdict, b"conflict\n")
        self.assertEqual(final.read_bytes(), b"other bytes")
        self.assertNotIn(" | reserved | ", self.state.read_text())

    def test_dispatch(self) -> None:
        self.fixture()
        self.begin()
        self.invoke("dispatch", *self.attempt, status=1, reason="attempt-unknown")
        self.save(self.book())
        self.assertEqual(self.invoke("dispatch", *self.attempt)["line"], f"- {AT} | dispatched")
        line = self.invoke("dispatch", *self.attempt, "--worker-ref", "run:alpha")["line"]
        self.assertEqual(line, f"- {AT} | dispatched | worker run:alpha")
        self.append(line)
        self.status("dispatched-pending")
        self.invoke("dispatch", *self.attempt, status=1, reason="attempt-state")
        self.invoke("cancel", *self.attempt, "--reason", "spawn-refused", status=1, reason="attempt-state")

    def test_cancellation(self) -> None:
        self.fixture()
        self.begin()
        self.save(self.book())
        self.assertEqual(self.status("stop")["detail"], "dispatch-unknown")
        reason = "owner-confirmed-undispatched"
        self.invoke("cancel", *self.attempt, "--reason", reason, status=1, reason="cancel-unauthorized")
        self.replace("### Assumptions", f"### Assumptions\n- repair-cancel: {AT} — not dispatched (source: user)")
        self.status("cancel")
        self.cancel(reason)
        for number in (2, 3):
            ident = f"{EP}.A{number}"
            self.assertEqual(self.status("reserve-local")["next_attempt_id"], ident)
            self.save(self.book())
            self.cancel("spawn-refused", ident)
        self.status("close")
        self.book(reason="attempt-state")
        self.assertEqual(self.invoke("close", *self.episode)["line"], f"- {EP} | closed | stopped | dispatch-refused")

    def test_denied(self) -> None:
        for reason, detail in (("provider-limit", "provider-stopped"), ("permission-denied", "permission-denied")):
            self.fixture()
            self.begin()
            self.save(self.book())
            self.cancel(reason)
            self.status("close")
            self.book(reason="attempt-state")
            self.assertEqual(self.invoke("close", *self.episode)["line"], f"- {EP} | closed | stopped | {detail}")

    def test_slots(self) -> None:
        self.fixture()
        self.begin("local")
        self.book(slot="escalated", reason="slot-order")
        self.save(self.book())
        self.book(slot="escalated", reason="attempt-pending")
        previous = self.unchanged("local")
        self.book(reason="slot-exhausted")
        self.resolve(self.strong)
        self.save(self.book(slot="escalated"))
        self.cancel("spawn-refused", EP + ".A2")
        retry = self.book(slot="escalated")
        self.assertEqual(retry["record"]["attempt_id"], EP + ".A3")
        self.assertEqual(retry["record"]["previous_attempts"], [previous])
        self.assertEqual(retry["record"]["slots"], {slot: dict(used=1, limit=1) for slot in ("local", "escalated")})
        write(self.task / retry["record_path"], canonical(retry["record"]))
        self.assertEqual(self.status("reserve-escalated")["next_attempt_id"], EP + ".A4")
        self.assertEqual(self.book(slot="escalated")["record"]["attempt_id"], EP + ".A4")

    def test_escalated_first(self) -> None:
        self.fixture()
        self.begin("escalated")
        self.book(reason="slot-order")
        self.status("reserve-escalated")
        self.resolve(self.strong)
        result = self.book(slot="escalated")
        self.assertEqual(result["record"]["dispatch"]["escalation"], self.entry)
        self.save(result)
        self.book(reason="attempt-pending")
        self.unchanged("escalated")
        self.book(reason="slot-order")
        self.book(slot="escalated", reason="slot-exhausted")
        self.append(f"- {EP} | closed | exhausted | escalated")
        ledger = self.state.read_bytes()
        self.fixture()
        write(self.state, ledger)
        (self.task / "repairs").rename(self.root / "removed")
        slots = self.status("open")["episode"]["slots"]
        self.assertEqual(slots, dict(local=dict(used=0, limit=1), escalated=dict(used=1, limit=1)))

    def test_policy_binding(self) -> None:
        for start in ("", "local"):
            self.fixture()
            self.begin(start)
            expected = self.status("reserve-local")
            original = self.config
            alternate = self.root / "other.json"
            write(alternate, canonical(dict(schema_version=1, policy_id="owner-repair", policy_version="1",
                                            start="local", escalation={})))
            for config in ([["--policy", alternate], ["--no-policy"]] if start else [["--policy", alternate]]):
                self.config = config
                self.invoke("status", *self.leaf, *config, status=1, reason="policy-changed")
                self.book(reason="policy-changed")
            self.config = original
            self.assertEqual(self.status("reserve-local"), expected)
            result = self.book()
            for key in ("probability", "cost", "saving", "duration"):
                self.assertNotIn(f'"{key}":'.encode(), canonical([expected, result, self.classification]))

    def test_models(self) -> None:
        self.fixture()
        self.begin("escalated")
        self.resolve(self.strong)
        report = json.loads(self.model.read_bytes())
        for changes in (dict(status="fallback"), dict(requested=self.ordinary), dict(resolved=self.ordinary)):
            write(self.model, canonical(report | changes))
            self.book(slot="escalated", reason="model-unresolved")
        write(self.model, canonical(report))
        write(self.local, canonical(report))
        self.book(slot="escalated", reason="escalation-identical")
        self.assertEqual(self.invoke("close", *self.episode, "--terminal", "escalation-unavailable",
                                     "--detail", "model-unresolved")["line"],
                         f"- {EP} | closed | escalation-unavailable | model-unresolved")

    def test_effort(self) -> None:
        fixtures = runpy.run_path(str(SCRIPTS / "check-effort-policy.py"))
        for state, baseline, reason in (("unknown", "medium", "effort-not-applied"),
                                        ("yes", "high", "escalation-identical"), ("yes", "medium", "")):
            self.fixture()
            self.begin("escalated", effort="high", model=False)
            self.resolve(self.ordinary)
            write(self.local, self.model.read_bytes())
            setup = fixtures["Fixtures"](self.root)
            setup.declare(state)
            request = fixtures["request"]()
            request["dispatch"]["scope"] = "T-01"
            request["recommendation"]["value"] = baseline
            request["escalation"] = dict(reference=AT, value="high")
            setup.write_request(request)
            decision = json.loads(subprocess.check_output([sys.executable, "-IB", SCRIPTS / "effort-policy.py",
                                  *setup.resolve, "--no-policy"], cwd=self.repo, env=self.env))
            row = fixtures["dispatch_checks"]["decision"](decision)
            self.replace("## Repair Episodes", "## Effort Decisions\n" + row + "\n\n## Repair Episodes")
            key = row.split()[1]
            envelope = dict(schema_version=1, request=request, decision=decision, key=key)
            path = self.root / "decision.json"
            write(path, canonical(envelope))
            result = self.book("--effort", path, slot="escalated", reason=reason)
            if reason:
                self.assertEqual(self.invoke("close", *self.episode, "--terminal", "escalation-unavailable",
                                             "--detail", reason)["line"], f"- {EP} | closed | escalation-unavailable | {reason}")
                continue
            self.assertEqual(result["record"]["dispatch"]["effort"],
                             dict(decision_key=key, envelope_sha256=digest(path.read_bytes()), outcome="requested", resolved="high"))
            for change in (dict(extra=True), dict(key="bad"), dict(decision=decision | dict(extra=True))):
                write(path, canonical(envelope | change))
                self.book("--effort", path, slot="escalated", invalid=True)
            for change in (dict(key="T-01.implementer.2"),
                           dict(request=request | dict(escalation=dict(reference=EP + ".A2", value="high")))):
                write(path, canonical(envelope | change))
                self.book("--effort", path, slot="escalated", reason="effort-not-applied")
            write(path, canonical(envelope))
            self.replace(row, row.replace(decision["session_runtime_sha256"], "a" * 64))
            self.book("--effort", path, slot="escalated", reason="effort-not-applied")
            self.replace("a" * 64, decision["session_runtime_sha256"])
            saved = self.task / f"repairs/effort/{AT}.json"
            write(saved, path.read_bytes())
            self.save(result)
            self.status("stop")
            write(saved, path.read_bytes() + b" ")
            self.invoke("status", *self.leaf, *self.config, status=1, reason="ledger-invalid")


class ReservationRegressionTests(ReservationCase):
    def test_intent_to_add(self) -> None:
        self.fixture()
        new = "src/new.py"
        self.replace("target_files: src/a.py", f"target_files: {new}, src/a.py")
        self.begin()
        result = self.book()
        self.save(result)
        self.append(f"- {AT} | dispatched")
        write(self.repo / new, "new = 1\n")
        self.git("add", "-N", "--", new)
        stage = self.invoke("check", *self.attempt, "--stage", "green")
        self.assertEqual(stage["dirty"], [new])
        self.assertEqual(stage["violations"], ["scope-exceeded"])
        self.assertEqual(stage["stage_paths"], [])
        self.assertEqual(result["record"]["allowed_paths"], ["src/a.py"])

    def test_required_check_placeholders(self) -> None:
        self.fixture()
        self.begin()
        runbook = self.repo / ".ai/context/runbook.md"
        for lint, check, expected in (("<command>", "(not defined)", ["test"]),
                                      ("", "mypy src", ["test", "typecheck"]),
                                      ("ruff check", "mypy src", ["test", "lint", "typecheck"])):
            write(runbook, f"## Commands\ntypecheck:  {check}\nlint:\t{lint} \ntest: python3 -m unittest\n"
                  "lint: ignored\ntypecheck: ignored\nbuild: ignored\n")
            self.assertEqual(self.book()["record"]["required_checks"], expected)

    def test_malformed_receipts(self) -> None:
        for defect in ("incomplete", "status", "stream", "manifest"):
            with self.subTest(defect=defect):
                self.fixture()
                response = json.loads(subprocess.check_output([sys.executable, "-IB", SCRIPTS / "scoped-verification.py",
                                      "run", "--check", "test", *self.work], cwd=self.repo, env=self.env))
                path = Path(response["receipt_path"])
                receipt = json.loads(path.read_bytes())
                receipt.pop("receipt_id")
                if defect == "incomplete":
                    receipt = dict(schema_version=1, kind="check_receipt", check="test",
                                   inputs=dict(inputs_digest=receipt["inputs"]["inputs_digest"]),
                                   output=dict(mode="direct", capture_status="invalid", stdout={}, stderr={}, fallback=None))
                elif defect == "status":
                    receipt["output"]["capture_status"] = "invalid"
                elif defect == "stream":
                    receipt["output"]["stderr"]["bytes"] = -1
                else:
                    receipt["output"] = dict(mode="capture-output", reference="OUTPUT invalid", artifact_id="a" * 32,
                                             manifest_sha256="b" * 64, manifest={})
                rid = digest(canonical(receipt)[:-1])
                write(path.with_name(rid[7:] + ".json"), canonical(receipt | dict(receipt_id=rid)))
                self.record["checks"][0].update(receipt_id=rid, command_status=response["command_status"])
                self.publish()
                self.begin()
                self.assertEqual(self.book()["record"]["evidence_refs"]["checks"], [
                    dict(check="test", receipt_id=rid, mode=None, stdout_sha256=None, stderr_sha256=None,
                         reference=None, artifact_id=None, manifest_sha256=None)])


class OutcomeCase(ReservationCase):
    def start(self, policy: str = "") -> None:
        self.fixture()
        self.begin(policy)
        if policy == "escalated":
            self.resolve(self.strong)
        booking = self.book(slot=policy or "local")
        self.contract = booking["record"]
        self.save(booking)
        self.append(self.invoke("dispatch", *self.attempt, "--worker-ref", "repair")["line"])
        self.candidate = self.c2
        self.committed = []
        self.params = [*self.attempt, "--harness", "claude", *self.config]

    def change(self, path="src/a.py", kind="fix", listed=True):
        write(self.repo / path, "def f(): return 2\n")
        self.git("add", "--", path)
        self.git("commit", "-qm", kind + ": revise function")
        self.candidate = self.git("rev-parse", "HEAD")
        self.committed.append(dict(sha=self.candidate, type=kind, paths=[path]))
        if listed:
            self.replace(self.commits, self.commits + ", " + self.candidate)
            self.commits += ", " + self.candidate

    def candidate_review(self, verdict="DONE", outcome="resolved", extra=None):
        import copy
        result = copy.deepcopy(self.record)
        result["subject"]["head"] = self.candidate
        result["recheck"].update(open_findings=["T-01/F1"], prior=dict(
            path="verification/reviews/T-01/1.json", seq=1, file_sha256=digest(self.review.read_bytes()),
            verdict="NEEDS WORK", record_digest=self.record["record_digest"]))
        result.update(seq=2, verdict=verdict, outcomes=[dict(finding="T-01/F1", outcome=outcome,
                                                          evidence=["Inspected return."], decision=None)])
        if outcome == "resolved":
            result["findings"][0]["status"] = "resolved"
            for obligation in result["obligations"]:
                obligation["state"] = "verified"
            result["checks"][0]["command_status"]["code"] = 0
        if extra:
            result["findings"].append(dict(self.finding, id="T-01/F2",
                                           same_as="T-01/F1" if extra == "repeat" else None))
        return result

    def publish_check(self, record, receipt=True):
        seal(record)
        data = canonical(record)
        path = self.review.with_name(f"{record['seq']}.json")
        write(path, data)
        marker = f"verification: review T-01 check #{record['seq']} full-leaf {digest(data)}"
        self.replace("\n  branch:", "; " + marker + "\n  branch:")
        if receipt:
            self.prefix = self.task / "repairs/validation" / f"{AT}.check.1"
            intent = dict(self.contract["start"], schema_version=1, attempt_id=AT, phase="check",
                          seq=1, head=self.candidate, review="#1 " + self.contract["review"]["file_sha256"])
            dispatch = dict(schema_version=1, intent_sha256=digest(canonical(intent)), worker_ref="validator")
            result = dict(schema_version=1, dispatch_sha256=digest(canonical(dispatch)),
                          review=f"#{record['seq']} {digest(data)}", leaf_delta=None, proposal=None, close=None)
            for key, obj in (("intent", intent), ("dispatch", dispatch), ("result", result)):
                write(Path(f"{self.prefix}.{key}.json"), canonical(obj))
        return path

    def outcome(self, *options, reason=""):
        result = self.invoke("outcome", *self.params, *options, status=int(bool(reason)), reason=reason)
        if reason:
            self.assertTrue({"line", "close_line", "record"}.isdisjoint(result))
        return result

    def expect(self, reply, name, terminal=None, detail=None, action="stop", progress="not-assessed"):
        r = reply["record"]
        self.assertEqual((r["outcome"], r["terminal"], r["detail"], r["next_action"], r["progress"]),
                         (name, terminal, detail, action, progress))
        self.assertEqual(r["commits"], self.committed)
        self.assertEqual((r["schema_version"], r["kind"], r["episode_id"], r["attempt_id"], r["slot"]),
                         (1, "repair_outcome", EP, AT, self.contract["slot"]))
        self.assertEqual(reply["record_path"], f"repairs/outcomes/{AT}.json")
        self.assertEqual(reply["close_line"], f"- {EP} | closed | {terminal} | {detail}" if terminal else None)
        expected = r.copy()
        seal(expected)
        self.assertEqual(r, expected)
        ref = "#" + str(r["review"]["seq"]) if r["review"] else "none"
        self.assertEqual(reply["line"], f"- {AT} | outcome {name} | review {ref} | source {r['verdict_source']}"
                         f" | progress {progress} | record {digest(canonical(r))}")
        return r

    def snapshot(self):
        return {p: (p.stat().st_mode, p.stat().st_mtime_ns, p.read_bytes() if p.is_file() else None)
                for p in self.repo.rglob("*")}


class ReplayTests(OutcomeCase):
    def invoke(self, command, *args, **kwargs):
        before = self.snapshot()
        first = super().invoke(command, *args, **kwargs)
        self.assertEqual(before, self.snapshot())
        self.assertEqual(first, super().invoke(command, *args, **kwargs))
        self.assertEqual(before, self.snapshot())
        return first

    def test_read_only_replay(self):
        self.fixture()
        self.invoke("version")
        self.begin("local")
        self.invoke("check-policy", "--policy", self.policy, "--harness", "claude")
        self.save(self.book())
        self.cancel("provider-limit")
        self.status("close")
        self.invoke("close", *self.episode)
        self.start()
        self.invoke("check", *self.attempt, "--stage", "green")
        self.outcome("--worker", "lost")


class InputPreservationTests(RepairCase):
    def test_size_and_runtime(self):
        self.fixture()
        self.opening()
        write(self.draft_path, b"x" * 1048577)
        response = self.invoke("classify", *self.classify_args, status=2)
        self.assertEqual(response["error"], "input-too-large")
        guard = AUDIT.replace("sys.argv.pop(0)", "sys.argv.pop(0)\nsys.version_info = (3, 10)")
        result = subprocess.run([sys.executable, "-IB", "-c", guard, SCRIPTS / "repair-episode.py", "version"],
                                cwd=self.repo, env=self.env, capture_output=True)
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertEqual(json.loads(result.stdout)["error"], "runtime-unavailable")


class OutcomeTests(OutcomeCase):
    def test_review_required(self):
        self.start()
        self.change()
        self.outcome(reason="review-required")
        self.status("recheck")

    def test_unchanged(self):
        for policy, worker in (("local", "reported"), ("local", "lost"), ("", "lost"), ("", "reported")):
            with self.subTest(policy=policy, worker=worker):
                self.start(policy)
                reply = self.outcome("--worker", worker)
                end = (None, None, "reserve-escalated") if policy else ("exhausted", "local", "stop")
                r = self.expect(reply, "no-change" if worker == "reported" else "worker-lost", *end)
                self.assertEqual((r["worker"], r["verdict_source"], r["review"]["seq"]), (worker, "unchanged-tree", 1))
                self.save(reply)
                self.status("reserve-escalated" if policy else "close")
                self.outcome(reason="attempt-state")

    def test_foreign(self):
        for case in ("unlisted", "feat", "branch"):
            with self.subTest(case=case):
                self.start()
                self.change(kind="feat" if case == "feat" else "fix", listed=case != "unlisted")
                if case == "branch":
                    self.git("switch", "-qc", "other")
                self.expect(self.outcome(), "foreign-change", "violation", "foreign-change")

    def test_violations(self):
        for path, name in ((TEST, "frozen-tests-changed"), ("src/b.py", "scope-exceeded"),
                           ("src/new.py", "scope-exceeded"), ("tests/new.py", "frozen-tests-changed"),
                           ("design", "contract-changed"), ("dirty", "scope-exceeded")):
            with self.subTest(path=path):
                self.start()
                if path == "design":
                    self.replace("f is pure", "f is deterministic")
                elif path == "dirty":
                    write(self.repo / "src/a.py", "dirty")
                elif path == "tests/new.py":
                    self.change(path, "test")
                    write(self.repo / path, "changed")
                else:
                    self.change(path)
                self.expect(self.outcome("--worker", "reported"), name,
                            name if name == "contract-changed" else "violation", name)

    def test_stops(self):
        for worker, detail in (("blocked", "worker-blocked-repair-scope"), ("lost", "worker-lost-dirty"),
                               ("provider-stopped", "provider-stopped")):
            with self.subTest(worker=worker):
                self.start("local")
                if worker == "lost":
                    write(self.repo / "src/a.py", "dirty")
                opts = ["--blocker", "repair-scope"] if worker == "blocked" else []
                reply = self.outcome("--worker", worker, *opts)
                self.expect(reply, worker if not opts and worker != "lost" else "worker-" + worker, "stopped", detail)
                self.save(reply)
                self.assertEqual(self.invoke("close", *self.episode)["line"], reply["close_line"])

    def test_recheck_stops(self):
        for marker, name in (("blocked", "recheck-blocked"), ("helper-error", "recheck-unrecorded"),
                             ("intent", "recheck-unrecorded")):
            with self.subTest(marker=marker):
                self.start()
                self.change()
                if marker == "intent":
                    intent = dict(self.contract["start"], schema_version=1, attempt_id=AT, phase="check",
                                  seq=1, head=self.candidate, review="#1 " + self.contract["review"]["file_sha256"])
                    write(self.task / f"repairs/validation/{AT}.check.1.intent.json", canonical(intent))
                    reply = self.outcome("--recheck-unrecorded")
                else:
                    self.replace(self.note, self.note + "; verification: review T-01 check none — " + marker)
                    if marker == "blocked":
                        self.replace("blocker: none", "blocker: verification check test could not complete — x")
                    reply = self.outcome()
                self.expect(reply, name, "stopped", name)

    def test_progress(self):
        import ast
        source = ast.parse((SCRIPTS / "repair-episode.py").read_text())
        for node in ast.walk(source):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else (
                [node.module or ""] if isinstance(node, ast.ImportFrom) else [])
            self.assertTrue({n.split(".")[0] for n in names}.isdisjoint({"socket", "http", "urllib", "ssl"}))
        for extra, progress in (("new", "regression"), ("repeat", "no-progress"), (None, "progress"),
                                ("obligation", "regression")):
            with self.subTest(extra=extra):
                self.start("local")
                self.change()
                repeat = extra == "repeat"
                record = self.candidate_review("NEEDS WORK", "remains" if repeat else "resolved",
                                               extra if extra != "obligation" else None)
                if extra == "obligation":
                    next(o for o in record["obligations"] if o["id"] == "AC-2")["state"] = "unverified"
                review = self.publish_check(record)
                before = self.snapshot()
                reply = self.outcome("--review", review)
                self.assertEqual(reply, self.outcome("--review", review))
                self.assertEqual(before, self.snapshot())
                r = self.expect(reply, "rejected", action="classify", progress=progress)
                self.assertEqual(r["resolved"], [] if repeat else ["T-01/F1"])
                self.assertEqual(r["remains"], ["T-01/F1"] if repeat else [])
                self.assertEqual(r["new"], ["T-01/F2"] if extra in ("new", "repeat") else [])
                self.assertEqual(r["repeats"], ["T-01/F2"] if repeat else [])
                self.assertEqual(r["regressed_obligations"], ["AC-2"] if extra == "obligation" else [])

    def test_rejection(self):
        for policy in ("", "escalated"):
            with self.subTest(policy=policy):
                self.start(policy)
                self.change()
                path = self.publish_check(self.candidate_review("NEEDS WORK", "remains"))
                reply = self.outcome("--review", path)
                self.expect(reply, "rejected", "exhausted", policy or "local", progress="no-progress")

    def test_accepted(self):
        self.start()
        self.change()
        self.replace(self.note, self.note + f"; tdd: repair green — {AT} — T-01/F1")
        record = self.candidate_review()
        review = self.publish_check(record)
        reply = self.outcome("--review", review)
        r = self.expect(reply, "accepted", "accepted", "recheck-done", "continue", "resolved")
        self.assertEqual((r["worker"], r["verdict_source"], r["resolved"]), ("reported", "review", ["T-01/F1"]))
        self.assertEqual(r["review"], dict(seq=2, file_sha256=digest(review.read_bytes()), verdict="DONE",
                                           scope="full-leaf", minimum_scope=record["minimum_scope"]))
        self.save(reply)
        self.assertEqual(self.invoke("close", *self.episode)["line"], reply["close_line"])
        self.append(reply["close_line"])
        self.replace("atomic-validation: failed", "atomic-validation: complete")
        self.status("finalize")

    def test_resume(self):
        self.start()
        pending = self.status("dispatched-pending")
        self.env["ORCHESTRAIL_REPAIR_POLICY"] = "off"
        before = self.snapshot()
        self.invoke("status", *self.leaf, *self.config, status=4)
        self.assertEqual(before, self.snapshot())
        del self.env["ORCHESTRAIL_REPAIR_POLICY"]
        self.assertEqual(pending, self.status("dispatched-pending"))
        self.change("tests/new.py", "test")
        self.status("red-checkpoint")
        self.change()
        self.status("recheck")
        self.publish_check(self.candidate_review())
        self.status("outcome")

    def test_outside(self):
        self.start("local")
        self.save(self.outcome("--worker", "reported"))
        self.replace("atomic-validation: failed", "atomic-validation: complete")
        self.invoke("close", *self.episode, status=1, reason="attempt-state")
        self.change()
        path = self.publish_check(self.candidate_review(), receipt=False)
        line = f"- repair-resolved-outside: {EP} — {self.candidate} — review #2 {digest(path.read_bytes())} (source: user)"
        self.replace("### Assumptions", "### Assumptions\n" + line)
        self.invoke("close", *self.episode, status=1, reason="attempt-state")
        plan = self.task / "plan.md"
        write(plan, plan.read_text().replace("| done |", "| reviewed |"))
        self.assertEqual(self.status("close")["detail"], "resolved-outside")
        self.assertEqual(self.invoke("close", *self.episode)["line"], f"- {EP} | closed | resolved-outside | leaf-complete")

    def test_candidate(self):
        for field in ("head", "seq", "prior", "digest"):
            with self.subTest(field=field):
                self.start()
                self.change()
                record = self.candidate_review()
                if field == "head":
                    record["subject"]["head"] = self.c2
                elif field == "seq":
                    record["seq"] = 1
                elif field == "prior":
                    record["recheck"]["prior"]["seq"] = 3
                else:
                    record["recheck"]["prior"]["record_digest"] = digest(b"other")
                self.outcome("--review", self.publish_check(record), reason="review-invalid")

    def test_receipt(self):
        for case in ("intent", "dispatch", "result", "worker", "other"):
            with self.subTest(case=case):
                self.start()
                self.change()
                record = self.candidate_review()
                path = self.publish_check(record)
                if case == "other":
                    record["seq"] = 3
                    path = self.publish_check(record, receipt=False)
                elif case == "worker":
                    dispatch = Path(f"{self.prefix}.dispatch.json")
                    write(dispatch, canonical(dict(json.loads(dispatch.read_bytes()), worker_ref="other")))
                else:
                    Path(f"{self.prefix}.{case}.json").unlink()
                self.outcome("--review", path, reason="review-invalid")


class OutcomeRegressionTests(OutcomeCase):
    def merge_change(self, kind, side, added):
        self.start()
        self.git("switch", "-qc", "side")
        self.change(side, kind)
        self.git("switch", "-q", "feat/alpha")
        self.git("merge", "--no-ff", "--no-commit", "side")
        self.change(added, kind)
        self.committed[-1]["paths"] = sorted([side, added])
        self.assertEqual(len(self.git("rev-list", "--parents", "-1", "HEAD").split()), 3)

    def test_merge_scope(self):
        self.merge_change("fix", "src/a.py", "src/b.py")
        path = self.publish_check(self.candidate_review())
        self.expect(self.outcome("--review", path), "scope-exceeded", "violation", "scope-exceeded")

    def test_merge_freeze(self):
        self.merge_change("test", "tests/side.py", "tests/merged.py")
        write(self.repo / "tests/merged.py", "changed")
        stage = self.invoke("check", *self.attempt, "--stage", "green")
        self.assertIn("frozen-tests-changed", stage["violations"])
        self.expect(self.outcome(), "frozen-tests-changed", "violation", "frozen-tests-changed")

    def test_check_sequence_gap(self):
        self.start()
        self.change()
        path = self.publish_check(self.candidate_review())
        previous = None
        for kind, field in (("intent", "seq"), ("dispatch", "intent_sha256"), ("result", "dispatch_sha256")):
            original = Path(f"{self.prefix}.{kind}.json")
            obj = json.loads(original.read_bytes())
            obj[field] = 9 if previous is None else digest(previous)
            previous = canonical(obj)
            original.unlink()
            write(original.with_name(f"{AT}.check.9.{kind}.json"), previous)
        self.outcome("--review", path, reason="review-invalid")


if __name__ == "__main__":
    unittest.main()
