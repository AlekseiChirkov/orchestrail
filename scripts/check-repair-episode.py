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
# Persisted validation markers are fixture data, independent of the helper.
LEGACY_PREFIX = "pav-"
CHECK_NEEDS_WORK = LEGACY_PREFIX + "check NEEDS WORK"
CHECK_DONE = LEGACY_PREFIX + "check DONE"
PROPOSAL_DONE = LEGACY_PREFIX + "propose done"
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
  last_action: """ + CHECK_NEEDS_WORK + """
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
        self.git("init", "--initial-branch=feat/alpha", "--object-format=" + getattr(self, "object_format", "sha1"))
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


    def test_history_titles_in_every_object_format(self) -> None:
        for self.object_format in ("sha1", "sha256"):
            with self.subTest(object_format=self.object_format):
                self.fixture()
                self.opening()
                self.save(self.classify())
                current = self.commits
                for value, valid in ((f"{self.c1} test: f returns two, three, {self.c2} feat: f, g", True),
                                     (f"{self.c1} test(f)!: f returns two, {self.c2} feat!: f, g", True),
                                     (f"{self.c1} test: f, {self.c2}", True),
                                     (f"{self.c1} test: f, , {self.c2}", False),
                                     (f"{self.c1}, loose words, {self.c2}", False)):
                    self.replace(current, value)
                    current = value
                    if valid:
                        self.assertEqual(self.invoke("reserve", *self.reserve_args)["record"]["frozen_tests"][0]["path"], TEST)
                    else:
                        self.invoke("reserve", *self.reserve_args, status=1, reason="commits-invalid")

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



class Driver(OutcomeCase):
    """A fresh session has only durable files and the explicit observations supplied at each gate."""

    def setUp(self):
        self.calls = []
        self.session = 0

    def restart(self):
        self.session += 1
        self.event = self.root / f"event-{self.session}.json"
        self.base_args = [*self.work, "--leaf", "T-01"]
        self.store = self.task / "repairs"
        self.plan = self.task / "plan.md"

    def invoke(self, command, *args, **kwargs):
        before = self.snapshot()
        result = super().invoke(command, *args, **kwargs)
        self.assertEqual(self.snapshot(), before, command)
        return result

    def gate(self, action, decision="permit", reason=None, *, owner="not-started", delivery=None,
             worker=None, permission="allowed", attempt=AT):
        self.restart()
        event = dict(schema_version=1, action=action, attempt_id=attempt, permission=permission,
                     ownership=owner, delivery=delivery, worker_ref=worker)
        write(self.event, canonical(event))
        result = self.invoke("next-action", *self.base_args, "--event", self.event)
        phase = action.split("-")[-1]
        if result["decision"] == "permit" and (action.startswith("spawn-") or action == "continue-red"):
            self.calls.append((action, worker))
        self.assertEqual((result["decision"], result["reason"], result["phase"]),
                         (decision, reason, phase if phase in ("check", "propose", "close") else None), event)

    def pending(self, leaves=("T-01",), stops=()):
        self.restart()
        response = self.invoke("pending", "--task", self.task)
        self.assertEqual((response["pending_leaves"], response["composite_stops"]), (list(leaves), list(stops)))

    def persist(self, path, data):
        self.assertFalse(path.exists())
        write(path, canonical(data))
        self.restart()
        return digest(path.read_bytes())

    def phase(self, name, ref, *, ident=AT):
        start = dict(branch="feat/alpha", head=self.candidate, worktree_id=digest(os.fsencode(self.repo)))
        self.prefix = self.store / "validation" / f"{ident}.{name}.1"
        key = "episode_id" if ident == EP else "attempt_id"
        intent = dict(start, schema_version=1, phase=name, seq=1, review=ref, **{key: ident})
        self.intent_hash = self.persist(Path(f"{self.prefix}.intent.json"), intent)

    def acknowledge(self, worker="validator"):
        self.dispatch_hash = self.persist(Path(f"{self.prefix}.dispatch.json"),
            dict(schema_version=1, intent_sha256=self.intent_hash, worker_ref=worker))

    def result(self, review, delta, proposal=None, close=None):
        return self.persist(Path(f"{self.prefix}.result.json"),
            dict(schema_version=1, dispatch_sha256=self.dispatch_hash, review=review,
                 leaf_delta=delta, proposal=proposal, close=close))

    def arm(self):
        self.fixture()
        self.begin()
        self.assertEqual(self.status("reserve-local")["next_attempt_id"], AT)
        self.gate("spawn-implementer", "stop", "repair-state")
        self.gate("prepare-implementer")
        self.save(self.book())
        self.gate("spawn-implementer")

    def inactive(self, available=True):
        if not self.store.exists() and "## Repair Episodes" not in self.state.read_text():
            return "NEEDS WORK"
        if not available:
            return "repair-recovery-required"
        self.pending()
        probe = self.invoke("status", *self.base_args, "--recovery-only")
        self.assertEqual(probe["next_action"], "stop")
        self.gate("inactive-resume", "stop", "repair-recovery-required", attempt=None)
        return probe["detail"]


class RecoveryTests(Driver):
    def test_permission(self):
        self.fixture()
        self.begin()
        for permission in ("denied", "unknown"):
            self.gate("prepare-implementer", "stop", "repair-permission-unavailable", permission=permission)
        self.assertEqual(self.calls, [])
        self.arm()
        self.cancel("permission-denied")
        line = self.invoke("close", *self.episode)["line"]
        self.assertEqual(line, f"- {EP} | closed | stopped | permission-denied")
        self.append(line)
        self.pending(())
        self.assertEqual(self.state.read_text().count(" | cancelled | "), 1)
        self.assertEqual(self.calls, [("spawn-implementer", None)])

    def test_dispatch_recovery(self):
        self.arm()
        before = self.snapshot()
        self.assertEqual(self.status("stop")["detail"], "dispatch-unknown")
        # A host acknowledgment for a different contract supplies no matching evidence.
        for contract in (None, digest(b"other"), digest((self.store / f"contracts/{AT}.json").read_bytes())):
            matched = contract == digest((self.store / f"contracts/{AT}.json").read_bytes())
            if not matched:
                self.gate("recover-dispatch", "stop", "repair-dispatch-unknown", owner="unknown", delivery="unknown")
                self.assertEqual(before, self.snapshot())
                continue
            self.gate("recover-dispatch", "record", owner="live", worker="repair", delivery="acknowledged")
            self.append(self.invoke("dispatch", *self.attempt, "--worker-ref", "repair")["line"])
        self.status("dispatched-pending")
        self.assertEqual(self.state.read_text().count(f"- {AT} | dispatched | worker repair"), 1)
        self.assertEqual(self.calls, [("spawn-implementer", None)])

    def test_ownership(self):
        self.start()
        self.gate("prepare-check", "wait", owner="live", worker="repair")
        self.gate("prepare-check", "stop", "repair-worker-unknown", owner="unknown")
        self.assertEqual(self.outcome("--worker", "lost")["record"]["verdict_source"], "unchanged-tree")
        self.change()
        self.gate("prepare-check", "stop", "repair-permission-unavailable", owner="ended", permission="denied")
        self.gate("prepare-check", owner="ended")
        self.gate("spawn-check", "stop", "repair-state")
        self.phase("check", "#1 " + digest(self.review.read_bytes()))
        self.gate("spawn-check", "stop", "repair-worker-unknown", owner="unknown", delivery="unknown")
        self.gate("spawn-check", "stop", "repair-permission-unavailable", permission="denied")
        self.assertEqual(self.calls, [])
        self.gate("spawn-check", delivery="not-sent")
        self.acknowledge()
        self.gate("spawn-check", "wait", owner="live", worker="validator")
        self.gate("spawn-check", "stop", "repair-worker-unknown", owner="unknown")
        reply = self.outcome("--recheck-unrecorded")
        self.assertEqual(reply["record"]["outcome"], "recheck-unrecorded")
        self.assertEqual(self.calls, [("spawn-check", None)])

    def test_red(self):
        for delivered in (True, False):
            self.fixture()
            row = self.draft["findings"][0]
            row.update({"class": "test-missing", "reproduction": dict(kind="coverage", test=None, check=None)})
            self.publish()
            self.begin()
            self.save(self.book())
            self.append(self.invoke("dispatch", *self.attempt, "--worker-ref", "repair")["line"])
            new = "tests/test_extra.py"
            write(self.repo / new, "from src.a import f\n\ndef test_callable(): assert callable(f)\ntest_callable()\n")
            subprocess.run([sys.executable, "-B", "-c", "import runpy; runpy.run_path('tests/test_extra.py')"], cwd=self.repo, env=self.env, check=True)
            self.assertEqual(self.invoke("check", *self.attempt, "--stage", "red")["stage_paths"], [new])
            sha = self.commit("test: cover callable")
            self.replace(self.commits, self.commits + ", " + sha)
            self.status("red-checkpoint")
            live = dict(worker="repair", owner="live", delivery="not-sent")
            self.gate("continue-red", "stop", "repair-state", **live)
            prefix = self.store / "continuations" / AT
            intent = self.persist(Path(f"{prefix}.intent.json"), dict(schema_version=1, attempt_id=AT,
                                  worker_ref="repair", test_commit=sha))
            self.gate("continue-red", "stop", "repair-permission-unavailable", permission="denied", **live)
            self.gate("continue-red", "stop", "repair-continuation-unknown", **dict(live, delivery="unknown"))
            self.gate("continue-red", "stop", "repair-state", **dict(live, owner="ended"))
            self.gate("continue-red", **live)
            if delivered:
                self.gate("continue-red", "record", **dict(live, delivery="acknowledged"))
            self.persist(Path(f"{prefix}.sent.json"), dict(schema_version=1, intent_sha256=intent))
            self.gate("continue-red", "wait", **dict(live, delivery="acknowledged"))
            self.replace(self.note, self.note + f"; tdd: repair green — {AT} — T-01/F1")
            self.assertEqual(self.invoke("check", *self.attempt, "--stage", "green")["violations"], ["nothing-to-stage"])
            self.status("recheck")
            self.gate("prepare-check", owner="ended")
            self.candidate = sha
            self.phase("check", "#1 " + digest(self.review.read_bytes()))
            self.gate("spawn-check")
            self.assertEqual(self.git("rev-list", f"{self.c2}..HEAD"), sha)
        self.assertEqual(self.calls, [("continue-red", "repair"), ("spawn-check", None)] * 2)

    def test_inactive(self):
        self.fixture()
        self.restart()
        self.draft_path.unlink()
        self.draft_path.parent.rmdir()
        self.store.rmdir()
        self.assertEqual(self.inactive(), "NEEDS WORK")
        self.start()
        self.restart()
        for accepted in (False, True):
            if accepted:
                self.change()
                self.save(self.outcome("--review", self.publish_check(self.candidate_review())))
                self.append(self.invoke("close", *self.episode)["line"])
            before = self.snapshot()
            for mode in ("", "off", "unavailable"):
                self.env["ORCHESTRAIL_REPAIR_POLICY"] = mode
                self.assertEqual(self.inactive(mode != "unavailable"), "repair-recovery-required")
            del self.env["ORCHESTRAIL_REPAIR_POLICY"]
            self.assertEqual(before, self.snapshot())
        self.assertEqual(self.calls, [])

    def test_outside_location(self):
        self.fixture()
        self.opening()
        self.pending()
        self.replace("atomic-validation: failed", "atomic-validation: complete")
        self.invoke("close", *self.episode, status=1, reason="attempt-state")
        self.candidate = self.c2
        path = self.publish_check(self.candidate_review(), receipt=False)
        write(self.plan, self.plan.read_text().replace("| done |", "| reviewed |"))
        self.replace("### Assumptions", "### Assumptions\n" +
                     f"- repair-resolved-outside: {EP} — {self.c2} — review #2 {digest(path.read_bytes())} (source: user)")
        self.assertEqual(self.invoke("close", *self.episode)["line"], f"- {EP} | closed | resolved-outside | leaf-complete")
        self.git("switch", "-qc", "another")
        self.invoke("close", *self.episode, status=1, reason="attempt-state")
        self.git("switch", "-q", "feat/alpha")
        moved = self.root / "moved"
        self.repo.rename(moved)
        self.repo = moved
        self.invoke("close", "--work", moved, "--task", moved / self.task.relative_to(self.root / "R"),
                    "--episode", EP, status=1, reason="attempt-state")

    def test_finalization_fence(self):
        self.start()
        self.change()
        path = self.publish_check(self.candidate_review())
        self.gate("prepare-propose", "stop", "repair-state", owner="ended")
        self.save(self.outcome("--review", path))
        self.gate("prepare-propose", "stop", "repair-state", owner="ended")
        self.status("close")
        self.append(self.invoke("close", *self.episode)["line"])
        self.status("finalize")
        self.invoke("finalize", *self.episode, status=1, reason="attempt-state")
        self.replace("atomic-validation: failed", "atomic-validation: complete")
        self.invoke("finalize", *self.episode, status=1, reason="attempt-state")
        self.pending()
        self.change("src/b.py")
        self.gate("prepare-propose", "stop", "repair-state", owner="ended")
        self.assertEqual(self.calls, [])


    def test_effort_binding(self):
        self.fixture()
        self.begin("escalated", effort="high", model=False)
        self.resolve(self.ordinary)
        write(self.local, self.model.read_bytes())
        fixtures = runpy.run_path(str(SCRIPTS / "check-effort-policy.py"))
        setup = fixtures["Fixtures"](self.root)
        req = fixtures["request"]()
        req["dispatch"]["scope"] = "T-01"
        req["escalation"] = dict(reference=AT, value="high")

        def resolve(request):
            setup.write_request(request)
            result = subprocess.run([sys.executable, "-IB", SCRIPTS / "effort-policy.py",
                                    *setup.resolve, "--no-policy"], cwd=self.repo, env=self.env, capture_output=True)
            self.assertEqual(result.returncode, 1 if "retry_floor" in request else 0, result.stderr)
            return json.loads(result.stdout)

        decision = resolve(req)
        row = fixtures["dispatch_checks"]["decision"](decision)
        key = row.split()[1]
        self.replace("## Repair Episodes", "## Effort Decisions\n" + row + "\n\n## Repair Episodes")
        env = dict(schema_version=1, key=key, request=req, decision=decision)
        path = self.root / "effort.json"
        for patch in (dict(harness="codex"), dict(model="anthropic/other"),
                      dict(dispatch=dict(req["dispatch"], scope="T-02")),
                      dict(dispatch=dict(req["dispatch"], role="validator", stage="validation"), recommendation=None),
                      dict(escalation=dict(value="medium", reference=AT)),
                      dict(escalation=dict(value="high", reference=EP + ".A2"))):
            write(path, canonical(dict(env, request=req | patch)))
            self.book("--effort", path, slot="escalated", reason="effort-not-applied")
        write(path, canonical(dict(env, key="T-01.implementer.2")))
        self.book("--effort", path, slot="escalated", reason="effort-not-applied")
        write(path, canonical(env))
        self.gate("prepare-implementer")
        booked = self.book("--effort", path, slot="escalated")
        self.persist(self.store / f"effort/{AT}.json", env)
        self.save(booked)
        self.gate("spawn-implementer")
        rejection = f"- {key} | rejected-by-harness"
        self.replace(row, row + "\n" + rejection)
        self.cancel("spawn-refused")
        self.assertEqual(self.state.read_text().count(rejection), 1)
        self.assertEqual(self.status("reserve-escalated")["next_attempt_id"], EP + ".A2")
        retry = dict(req, session=dict(req["session"], parameter="absent", parameter_name=None, values=None),
                     retry_floor=row.split()[-1], escalation=dict(reference=EP + ".A2", value="high"))
        self.assertEqual(retry["retry_floor"], decision["baseline_resolved"])
        self.assertNotEqual(retry["retry_floor"], decision["resolved"])
        refused = resolve(retry)
        self.assertEqual(refused["outcome"], "stop")
        self.assertIn("baseline-would-lower", refused["reasons"])
        self.replace(row, row.split(" | audit ")[0])
        self.gate("prepare-implementer", "stop", "repair-state", attempt=EP + ".A2")
        self.assertEqual(self.calls, [("spawn-implementer", None)])

    def test_repository_boundary(self):
        self.start()
        self.pending()
        suite = runpy.run_path(str(SCRIPTS / "check-repo-set.py"))
        with tempfile.TemporaryDirectory() as base:
            fixture = suite["Fixture"](Path(base))
            repos = [fixture.repo(name) for name in ("backend", "frontend")]
            state = fixture.task / "state.md"
            write(state, self.state.read_bytes())
            for repo in repos:
                readme = repo / "README.md"
                original = readme.read_bytes()
                write(readme, "unrelated tracked edits\n")
                code, doc = suite["run_helper"](fixture, "preflight", "--root", str(fixture.root),
                                              "--repo", "backend=dev", "--repo", "frontend=dev")
                self.assertEqual((code, suite["failures"](doc)), (1, {(repo.name, "clean-tree")}))
                write(readme, original)

    def test_invalid_event(self):
        self.start()
        self.restart()
        event = dict(schema_version=1, action="prepare-check", attempt_id=AT, permission="allowed",
                     ownership="ended", delivery=None, worker_ref=None)
        for patch in (dict(extra=True), dict(ownership="missing"), dict(permission=True), dict(attempt_id=None)):
            write(self.event, canonical(event | patch))
            result = self.invoke("next-action", *self.base_args, "--event", self.event, status=2)
            self.assertEqual(result["error"], "json-invalid")
        self.assertEqual(self.calls, [])


class TransactionTests(Driver):
    def proof(self, pending=(), bad=False):
        self.restart()
        reply = self.invoke("recover-bookkeeping", *self.base_args, status=int(bad), reason="tree-changed" if bad else "")
        if bad:
            return
        self.assertEqual((reply["branch"], reply["head"], reply["worktree_id"]),
                         ("feat/alpha", self.candidate, digest(os.fsencode(self.repo))))
        self.assertEqual(reply["pending_writes"], list(pending))
        self.assertEqual(reply["authorized_paths"], sorted(self.paths))
        self.assertEqual(self.git("rev-parse", "HEAD"), self.candidate)

    def journal(self, kind, after, *, path=None, **source):
        import base64
        path = path or self.state
        self.paths.add(path.name)
        folder = self.store / "bookkeeping/T-01"
        self.latest = folder / f"{len(list(folder.glob('*.json'))) + 1}.json"
        self.intent = dict(schema_version=1, leaf_id="T-01", episode_id=EP, attempt_id=self.identity,
                           branch="feat/alpha", worktree_id=digest(os.fsencode(self.repo)), head=self.candidate,
                           path=path.name, source=dict(kind=kind, **source),
                           before_sha256=digest(path.read_bytes()), after_sha256=digest(after.encode()),
                           after_base64=base64.b64encode(after.encode()).decode())
        return self.persist(self.latest, self.intent)

    def resume(self):
        import base64
        self.pending()
        relative = self.latest.relative_to(self.task).as_posix()
        self.proof([relative])
        # Replay from the saved record in a fresh session, then require zero remaining writes.
        entry = json.loads(self.latest.read_bytes())
        file = self.task / entry["path"]
        self.assertEqual(digest(file.read_bytes()), entry["before_sha256"])
        temp = file.with_suffix(".tmp")
        write(temp, base64.b64decode(entry["after_base64"], validate=True))
        temp.chmod(file.stat().st_mode)
        temp.replace(file)
        self.proof()
        self.assertEqual(digest(file.read_bytes()), entry["after_sha256"])

    def initialize(self, initial=True, blocker="verification check test failed"):
        self.restart()
        self.identity = None if initial else AT
        self.paths = set()
        if initial:
            self.replace("; " + self.note, "")
            self.replace(", " + self.c2 + " feat: f returns two", "")
            self.replace("blocker: none", "blocker: " + blocker)
            self.review.unlink()
            self.draft_path.unlink()
            write(self.repo / "src/a.py", "def f():\n    return 2  # Verified\n")
            self.candidate = self.commit("feat: verify return value")
            self.prepare()
            self.commits = self.c1 + " test: f returns two, " + self.candidate + " feat: verify return value"
            self.replace(self.c1 + " test: f returns two", self.commits)
        state = self.state.read_text().replace("atomic-validation: failed", "atomic-validation: in-progress")
        state = state.replace("last_action: " + CHECK_NEEDS_WORK, "last_action: verification check pending")
        if blocker.startswith("verification check "):
            state = state.replace("blocker: " + blocker, "blocker: none")
        self.init_hash = self.journal("check-init", state, commit=self.commits.split(", ")[-1])
        self.resume()

    def initial(self, missing=False):
        self.fixture()
        self.initialize()
        self.initial_verdict(missing)

    def initial_verdict(self, missing=False):
        self.phase("check", None, ident=EP)
        self.pending()
        self.calls.append(("initial-check", "validator"))
        self.acknowledge()
        self.pending()
        self.invoke("reserve", *self.reserve_args, status=1, reason="leaf-state")
        ref = None
        marker = "verification: review T-01 check none — unavailable"
        if not missing:
            seal(self.record)
            sha = self.persist(self.review, self.record)
            ref = "#1 " + sha
            marker = "verification: review T-01 check #1 full-leaf " + sha
            self.draft["review"] = dict(seq=1, file_sha256=sha)
            self.persist(self.draft_path, self.draft)
        delta = {"atomic-validation": "failed", "last_action": "verification check NEEDS WORK", "notes": marker}
        result = self.result(ref, delta)
        after = self.state.read_text().replace("atomic-validation: in-progress", "atomic-validation: failed")
        after = after.replace("verification check pending", delta["last_action"]).replace("→ test_f", "→ test_f; " + marker)
        if missing:
            self.journal("check-result", after, result_sha256=result)
            self.resume()
            self.persist(Path(f"{self.prefix}.retired.json"), dict(schema_version=1, result_sha256=result,
                         applied_sha256=self.intent["after_sha256"]))
            self.pending(())
            self.assertEqual(self.invoke("status", *self.base_args, "--recovery-only")["next_action"], "none")
            self.assertNotIn("## Repair Episodes", self.state.read_text())
            return
        self.invoke("open", *self.open_args, status=1, reason="leaf-state")
        file = self.root / "verdict.json"
        verdict = dict(schema_version=1, leaf_id="T-01", branch="feat/alpha", head=self.candidate,
                       worktree_id=digest(os.fsencode(self.repo)), review=ref, verdict_delta=delta,
                       validator_ref=result, initialization_sha256=self.init_hash)
        args = [*self.open_args, "--initial-verdict", file]
        for invalid in (dict(validator_ref=digest(b"other")), dict(verdict_delta=dict(delta, notes=self.note))):
            write(file, canonical(verdict | invalid))
            self.invoke("open", *args, status=1, reason="leaf-state")
        write(file, canonical(verdict))
        reply = self.invoke("open", *args)
        self.assertIn(f"- {EP} | opened |", reply["line"])
        self.journal("opening", after + "\n## Repair Episodes\n" + reply["line"] + "\n",
                     verdict=verdict, output=reply)
        self.resume()
        self.pending()
        self.assertEqual(self.state.read_text().count(" | opened | "), 1)
        self.assertEqual(self.invoke("status", *self.base_args, "--harness", "claude", "--no-policy")["next_action"],
                         "classify")

    def test_opening(self):
        self.initial()
        self.assertEqual(self.calls, [("initial-check", "validator")])
        saved = self.latest.read_bytes()
        write(self.latest, canonical(dict(self.intent, source=dict(self.intent["source"], kind="check-init"))))
        self.proof(bad=True)
        write(self.latest, saved)
        write(self.review, self.review.read_bytes() + b" ")
        self.proof(bad=True)

    def test_retired(self):
        self.initial(missing=True)
        self.assertEqual(self.calls, [("initial-check", "validator")])

    def test_preflight(self):
        self.fixture()
        self.initialize(blocker="owner decision")
        self.assertIn("blocker: owner decision", self.state.read_text())
        original = self.latest.read_bytes()
        self.latest.unlink()
        self.proof(bad=True)
        write(self.latest, original)
        import base64
        previous = self.state.read_bytes()
        forged = previous.replace(b"owner decision", b"none")
        write(self.state, forged)
        write(self.latest, canonical(dict(self.intent, after_sha256=digest(forged),
                                          after_base64=base64.b64encode(forged).decode())))
        self.proof(bad=True)
        write(self.latest, original)
        write(self.state, previous)
        for file in (self.repo / "src/a.py", self.state, self.latest):
            before = file.read_bytes()
            write(file, before + b" ")
            self.proof(bad=True)
            write(file, before)
        self.git("switch", "-qc", "other")
        self.proof(bad=True)
        self.git("switch", "-q", "feat/alpha")
        self.git("add", "--", str(self.state))
        self.proof(bad=True)
        write(self.repo / "src/b.py", "B = 3\n")
        self.commit("fix: update unrelated file")
        self.proof(bad=True)
        self.assertEqual(self.calls, [])

    def test_plan_carry(self):
        self.reserve_blocked_leaf()
        plan_record = self.latest
        response = self.invoke("dispatch", *self.attempt, "--worker-ref", "repair")
        self.journal("dispatched", self.state.read_text() + response["line"] + "\n", output=response)
        self.resume()
        write(self.repo / "src/a.py", "def f(value=None): return 2\n")
        checked = self.invoke("check", *self.attempt, "--stage", "green")
        self.assertEqual(checked["stage_paths"], ["src/a.py"])
        delta = dict(notes=[f"tdd: repair red — {AT} — T-01/F1 — failing-check → test fails",
                            f"tdd: repair green — {AT} — T-01/F1"],
                     last_action=f"repair {AT} complete — callable verified", target_files=["src/a.py", TEST])
        state = self.state.read_text().replace("verification check NEEDS WORK", delta["last_action"])
        state = state.replace("\n  branch:", "; " + "; ".join(delta["notes"]) + "\n  branch:")
        self.journal("worker-green", state, worker_ref="repair", check=checked, leaf_delta=delta,
                     contract_sha256=digest((self.store / f"contracts/{AT}.json").read_bytes()), sent_sha256=None)
        write(self.state, state)
        self.git("add", "--", "src/a.py", str(self.plan), str(self.state))
        self.git("commit", "-qm", "fix: accept the optional input")
        self.candidate = self.git("rev-parse", "HEAD")
        self.replace(self.commits, self.commits + ", " + self.candidate)
        self.paths = {"state.md"}
        self.proof()
        self.assertEqual(self.plan.read_text().count("| T-01 | alpha | — | leaf | done |"), 1)
        saved = plan_record.read_bytes()
        invalid = json.loads(saved)
        invalid["source"]["contract_sha256"] = digest(b"other")
        write(plan_record, canonical(invalid))
        self.proof(bad=True)
        write(plan_record, saved)
        self.gate("prepare-check", owner="ended")

    def prepare_effort(self):
        self.initial()
        self.leaf = [*self.base_args, "--harness", "claude"]
        self.config = ["--no-policy"]
        self.resolve(self.ordinary)
        classified = self.classify()
        self.persist(self.task / classified["record_path"], classified["record"])
        self.journal("classified", self.state.read_text() + classified["line"] + "\n", output=classified)
        self.resume()
        self.effort_lib = runpy.run_path(str(SCRIPTS / "check-effort-policy.py"))
        self.resolver = self.effort_lib["Fixtures"](self.root)

    def resolve_effort(self, n):
        req = self.effort_lib["request"]()
        req["dispatch"]["scope"] = "T-01"
        if n > 1:
            req["session"].update(parameter="absent", parameter_name=None, values=None)
        self.resolver.write_request(req)
        result = json.loads(subprocess.check_output([sys.executable, "-IB", SCRIPTS / "effort-policy.py",
                            *self.resolver.resolve, "--no-policy"], cwd=self.repo, env=self.env))
        self.assertEqual(result["outcome"], "requested" if n == 1 else "not-requested")
        row = self.effort_lib["dispatch_checks"]["decision"](result, n)
        return dict(schema_version=1, request=req, decision=result, key=row.split()[1]), row

    def effort_rejects(self, kind, state, source):
        self.journal(kind, state, **source)
        self.proof(bad=True)
        self.latest.unlink()

    def test_tracked_effort_binding(self):
        self.prepare_effort()
        self.gate("prepare-implementer")
        env, row = self.resolve_effort(1)
        state = self.state.read_text() + "\n## Effort Decisions\n" + row + "\n"
        self.journal("effort-decision", state, prospective=AT, envelope=env, envelope_sha256=digest(canonical(env)))
        write(self.state, state)
        changed = dict(env, request=dict(env["request"], complexity=dict(quality_floor=3, hard_constraints=[])))
        path = self.root / "different.json"
        write(path, canonical(changed))
        self.book("--effort", path, reason="effort-not-applied")
        self.book(reason="effort-not-applied")
        self.assertNotIn(" | reserved | ", self.state.read_text())

    def test_tracked_effort_retry(self):
        self.prepare_effort()
        for n in (1, 2):
            ident = EP + f".A{n}"
            self.assertEqual(self.status("reserve-local")["next_attempt_id"], ident)
            self.gate("prepare-implementer", attempt=ident)
            env, row = self.resolve_effort(n)
            source = dict(prospective=ident, envelope=env, envelope_sha256=digest(canonical(env)))
            self.identity = None
            state = self.state.read_text() + ("\n## Effort Decisions\n" if n == 1 else "") + row + "\n"
            for bad in (dict(prospective=EP + ".A3"), dict(envelope_sha256=digest(b"wrong")), dict(extra="unknown")):
                self.effort_rejects("effort-decision", state, source | bad)
            self.effort_rejects("effort-decision", state.replace("beta", "other"), source)
            self.effort_rejects("effort-decision", state + "- extra\n", source)
            stale = dict(env, key="T-01.implementer.1" if n == 2 else "T-01.implementer.2")
            self.effort_rejects("effort-decision", state.removesuffix(row + "\n") +
                                row.replace(env["key"], stale["key"]) + "\n",
                                dict(source, envelope=stale, envelope_sha256=digest(canonical(stale))))
            self.journal("effort-decision", state, **source)
            self.resume()
            self.assertEqual(self.state.read_text().count(row), 1)
            path = self.root / f"effort-{n}.json"
            write(path, canonical(env))
            booked = self.book("--effort", path)
            self.assertEqual(booked["record"]["dispatch"]["effort"]["envelope_sha256"], source["envelope_sha256"])
            self.persist(self.store / f"effort/{ident}.json", env)
            sha = self.persist(self.task / booked["record_path"], booked["record"])
            self.identity = ident
            self.effort_append("reserved", booked)
            self.gate("spawn-implementer", attempt=ident)
            rejection = f"- {env['key']} | rejected-by-harness\n"
            state = self.state.read_text() + rejection
            rejected = dict(key=env["key"], contract_sha256=sha)
            if n == 2:
                self.effort_rejects("effort-rejected", state, rejected)
                continue
            for bad in (dict(key="T-01.implementer.2"), dict(contract_sha256=digest(b"wrong"))):
                self.effort_rejects("effort-rejected", state, rejected | bad)
            self.journal("effort-rejected", state, **rejected)
            self.resume()
            self.gate("spawn-implementer", "stop", "repair-state")
            self.effort_rejects("effort-rejected", state + rejection, rejected)
            self.effort_append("cancelled", self.invoke("cancel", *self.work, "--attempt", ident,
                                                        "--reason", "spawn-refused"))
            self.assertEqual(self.state.read_text().count(rejection), 1)
        self.assertEqual(self.calls, [("initial-check", "validator"), ("spawn-implementer", None),
                                      ("spawn-implementer", None)])

    def effort_append(self, kind, output):
        state = self.state.read_text().replace("\n\n## Effort Decisions", "\n" + output["line"] + "\n\n## Effort Decisions")
        self.journal(kind, state, output=output)
        self.resume()

    def test_plan_done_after_reservation(self):
        self.reserve_blocked_leaf()

    def reserve_blocked_leaf(self):
        self.reserve_plan()
        self.restore_plan("reserved", None)
        self.gate("spawn-implementer")

    def reserve_plan(self, document=None):
        self.fixture()
        plan = self.task / "plan.md"
        write(plan, document if document is not None else plan.read_text().replace("| done |", "| blocked |"))
        self.initialize()
        self.initial_verdict()
        self.leaf = [*self.base_args, "--harness", "claude"]
        self.config = ["--no-policy"]
        self.attempt = [*self.work, "--attempt", AT]
        for kind in ("classified", "reserved"):
            if kind == "reserved":
                self.gate("prepare-implementer")
                self.identity = AT
            result = self.classify() if kind == "classified" else self.book()
            self.persist(self.task / result["record_path"], result["record"])
            self.journal(kind, self.state.read_text() + result["line"] + "\n", output=result)
            self.resume()

    @staticmethod
    def ordinary_plan(models=False):
        columns = ["ID", "Name", "Key Steps (summary)", "Depends On", "Status"]
        first = ["T-01", "alpha", "implement → check", "—", "done"]
        second = ["T-02", "beta", "verify", "T-01", "not-started"]
        if models:
            columns.extend(["Model", "Model (Claude)", "Model (Codex)"])
            first.extend(["default", "example", "alternate"])
            second.extend(["default", "other", "different"])
        rows = [columns, ["---"] * len(columns), first, second]
        return "## Subtasks\n\n" + "".join("| " + " | ".join(row) + " |\n" for row in rows)

    def test_ordinary_plan_spawn(self):
        for models in (False, True):
            with self.subTest(models=models):
                self.calls = []
                plan = self.ordinary_plan(models)
                self.reserve_plan(plan)
                self.gate("spawn-implementer")
                self.assertEqual(self.plan.read_text(), plan)

    def test_ordinary_plan_transition(self):
        for models in (False, True):
            with self.subTest(models=models):
                self.calls = []
                done = self.ordinary_plan(models)
                self.reserve_plan(done.replace("| done |", "| blocked |"))
                source = dict(phase="reserved", commit=None,
                              contract_sha256=digest((self.store / f"contracts/{AT}.json").read_bytes()))
                self.journal("plan-done", done.replace("verify", "rewritten"), path=self.plan, **source)
                self.proof(bad=True)
                self.latest.unlink()
                self.journal("plan-done", done, path=self.plan, **source)
                self.resume()
                self.assertEqual(self.plan.read_text(), done)
                self.gate("spawn-implementer")

    def test_ordinary_plan_ambiguous_or_composite(self):
        ordinary = self.ordinary_plan()
        for name, plan in (
            ("missing status", ordinary.replace("Status", "Progress")),
            ("duplicate status", ordinary.replace("Name", "Status")),
            ("duplicate ID", ordinary.replace("Name", "ID")),
            ("duplicate header", ordinary + ordinary.splitlines()[2] + "\n"),
            ("explicit composite", ordinary.replace("Key Steps (summary)", "Type")
             .replace("implement → check", "composite").replace("verify", "leaf")),
        ):
            with self.subTest(name=name):
                self.calls = []
                self.reserve_plan(plan)
                self.gate("spawn-implementer", "stop", "repair-state")
                self.assertEqual(self.calls, [("initial-check", "validator")])

    def test_plan_done_before_recheck(self):
        self.start()
        self.restart()
        write(self.plan, self.plan.read_text().replace("| done |", "| blocked |"))
        self.replace(self.note, self.note + f"; tdd: repair green — {AT} — T-01/F1")
        write(self.repo / "src/a.py", "def f(): return 2\n")
        self.candidate = self.commit("fix: revise function")
        self.replace(self.commits, self.commits + ", " + self.candidate)
        self.commits += ", " + self.candidate
        self.paths = {"state.md"}
        self.identity = AT
        self.restore_plan("recheck", self.candidate)
        self.gate("prepare-check", owner="ended")
        self.phase("check", "#1 " + digest(self.review.read_bytes()))
        state = self.state.read_text().replace("atomic-validation: failed", "atomic-validation: in-progress")
        self.journal("check-init", state.replace(CHECK_NEEDS_WORK, "verification check pending"),
                     commit=self.candidate)
        self.resume()
        self.gate("spawn-check")

    def restore_plan(self, phase, commit):
        source = dict(phase=phase, commit=commit,
                      contract_sha256=digest((self.store / f"contracts/{AT}.json").read_bytes()))
        before = self.plan.read_text()
        after = before.replace("| T-01 | alpha | — | leaf | blocked |", "| T-01 | alpha | — | leaf | done |")
        self.assertNotEqual(before, after)
        for wrong, change in ((after.replace("beta", "other"), {}),
                              (after.replace("| done |", "| reviewed |"), {}),
                              (after, {"contract_sha256": digest(b"unrelated")}),
                              (after, {"phase": "reserved" if phase == "recheck" else "recheck"})):
            self.journal("plan-done", wrong, path=self.plan, **(source | change))
            self.proof(bad=True)
            self.latest.unlink()
        self.journal("plan-done", after, path=self.plan, **source)
        self.resume()
        self.assertEqual(self.plan.read_text(), after)
        self.assertEqual(self.calls, [("initial-check", "validator")] if phase == "reserved" else [])

    def test_tracked_close(self):
        self.tracked_close((False, True))

    def test_tracked_proposal(self):
        self.tracked_close((False,), proposal=True)

    def tracked_close(self, variants, *, proposal=False):
        for stopped in variants:
            self.calls = []
            self.start()
            self.restart()
            parent = "T-03" if stopped else "none"
            if stopped:
                write(self.plan, self.plan.read_text() + "| T-03 | group | — | composite | done |\n")
                write(self.task / "T-03-group/description.md", "## Context\ntype: composite\nchildren: T-01\n")
                self.replace("## Subtask Progress", "## Subtask Progress\nT-03 | group | integration-validation: not-started")
            self.replace(self.note, self.note + f"; tdd: repair green — {AT} — T-01/F1")
            write(self.repo / "src/a.py", "def f(): return 2\n")
            self.candidate = self.commit("fix: revise function")
            self.replace(self.commits, self.commits + ", " + self.candidate)
            self.commits += ", " + self.candidate
            self.gate("prepare-check", owner="ended")
            self.phase("check", "#1 " + digest(self.review.read_bytes()))
            self.initialize(initial=False)
            self.gate("spawn-check")
            self.acknowledge()
            review = self.review.with_name("2.json")
            record = self.candidate_review()
            seal(record)
            sha = self.persist(review, record)
            ref = "#2 " + sha
            marker = "verification: review T-01 check #2 full-leaf " + sha
            receipt = self.result(ref, {"atomic-validation": "in-progress", "last_action": CHECK_DONE, "notes": marker})
            state = self.state.read_text().replace("verification check pending", CHECK_DONE)
            state = state.replace("\n  branch:", "; " + marker + "\n  branch:")
            self.journal("check-result", state, result_sha256=receipt)
            self.resume()
            out = self.outcome("--review", review)
            self.assertEqual(out["record"]["outcome"], "accepted")
            self.persist(self.task / out["record_path"], out["record"])
            for kind, line in (("outcome", out["line"]), ("closed", out["close_line"])):
                output = out if kind == "outcome" else self.invoke("close", *self.episode)
                self.journal(kind, self.state.read_text() + line + "\n", output=output)
                self.resume()
            self.status("finalize")
            for name in ("propose", "close"):
                self.gate("prepare-" + name, owner="ended")
                self.gate("spawn-" + name, "stop", "repair-state")
                self.phase(name, ref)
                self.pending()
                self.gate("spawn-" + name)
                self.acknowledge(worker=name)
                self.pending()
                if name == "propose":
                    after = self.state.read_text().replace(CHECK_DONE, PROPOSAL_DONE)
                    if proposal:
                        heading = "## Improvement Proposals (T-01)"
                        lines = ["### Do Now", "None", "### Do Later", "Expand examples.",
                                 "### Optional", "Document alternatives."]
                        notes = "Do Later: Expand examples.; Optional: Document alternatives."
                        op = dict(op="section-append", section=heading, lines=lines)
                        delta = {"last_action": PROPOSAL_DONE, "notes": notes}
                        receipt = self.result(ref, delta, proposal=[op])
                        after = after.replace("\n  branch:", "; " + notes + "\n  branch:")
                        after += "\n" + heading + "\n" + "\n".join(lines) + "\n"
                        for invalid in (after.replace("beta", "other"), after.replace(heading, "## Solution Design"),
                                        after.replace(notes, "Do Later: forged"), after.split(heading)[0]):
                            self.composite_effect("propose", invalid, self.state, receipt, reject=True)
                    else:
                        receipt = self.result(ref, {"last_action": PROPOSAL_DONE}, proposal=[])
                else:
                    returned = {"id": parent, "integration-validation": "failed"} if stopped else None
                    close = dict(reviewed_delta={"T-01": "reviewed"}, composite=returned)
                    receipt = self.result(ref, {"atomic-validation": "complete", "last_action": "DoD verified"}, close=close)
                    after = self.state.read_text().replace(PROPOSAL_DONE, "DoD verified")
                    after = after.replace("atomic-validation: in-progress", "atomic-validation: complete")
                self.journal(name, after, result_sha256=receipt)
                self.resume()
            self.journal("reviewed", self.plan.read_text().replace("| done |", "| reviewed |", 1),
                         path=self.plan, result_sha256=receipt)
            self.resume()
            before = self.snapshot()
            self.assertEqual(self.inactive(), "repair-recovery-required")
            self.assertEqual(before, self.snapshot())
            if stopped:
                after = self.state.read_text().replace("integration-validation: not-started", "integration-validation: failed")
                self.journal("composite", after, result_sha256=receipt)
                self.resume()
            self.invoke("finalize", *self.episode, status=1, reason="attempt-state")
            release = "composite-stop" if stopped else "ready"
            evidence = self.persist(Path(f"{self.prefix}.applied.json"), dict(schema_version=1, result_sha256=receipt,
                plan_sha256=digest(self.plan.read_bytes()), task_state_sha256=digest(self.state.read_bytes()),
                release=release, composite_id=parent))
            self.pending()
            final = self.invoke("finalize", *self.episode)
            self.assertEqual(final["line"], f"- {EP} | finalized | head {self.candidate} | release {release}"
                             f" | composite {parent} | evidence {evidence}")
            final_state = self.state.read_text()
            if proposal:
                self.assertEqual(final_state.count(heading), 1)
                self.assertEqual(final_state.count(notes), 1)
                final_state = final_state.replace("\n\n" + heading, "\n" + final["line"] + "\n\n" + heading)
            else:
                final_state += final["line"] + "\n"
            self.journal("finalized", final_state, output=final)
            self.resume()
            self.pending((), ["T-01"] if stopped else [])
            self.proof()
            self.assertEqual(self.state.read_text().count(" | finalized | "), 1)
            self.assertIn(self.commits, self.state.read_text())
            self.assertEqual(self.git("rev-list", f"{self.c2}..HEAD"), self.candidate)
            self.assertEqual(self.calls, [("spawn-" + name, None) for name in ("check", "propose", "close")])



    def test_regression_retired_history(self):
        self.initial(missing=True)
        self.replace("last_action: none", "last_action: ordinary sibling reviewed")
        self.pending(())
        self.assertEqual(self.invoke("status", *self.base_args, "--recovery-only")["next_action"], "none")
        self.assertEqual(self.calls, [("initial-check", "validator")])

    def test_regression_retired_rerun(self):
        self.initial(missing=True)
        before = self.state.read_text()
        after = before.replace("atomic-validation: failed", "atomic-validation: in-progress")
        after = after.replace("last_action: verification check NEEDS WORK", "last_action: verification check pending")
        self.journal("check-init", after, commit=None)
        self.resume()
        self.pending()
        first = json.loads(Path(f"{self.prefix}.intent.json").read_bytes())
        self.prefix = self.store / "validation" / f"{EP}.check.2"
        self.intent_hash = self.persist(Path(f"{self.prefix}.intent.json"), dict(first, seq=2))
        self.acknowledge("second")
        self.pending()
        self.proof()
        self.assertNotIn("## Repair Episodes", self.state.read_text())

    def test_regression_initial_blocked(self):
        self.fixture()
        self.initialize()
        self.phase("check", None, ident=EP)
        self.acknowledge()
        delta = {"blocker": "verification check test could not complete — unavailable",
                 "atomic-validation": "in-progress", "notes": "verification: review T-01 check none — blocked"}
        result = self.result(None, delta)
        after = self.state.read_text().replace("blocker: none", "blocker: " + delta["blocker"], 1)
        after = after.replace("→ test_f", "→ test_f; " + delta["notes"])
        self.journal("check-result", after, result_sha256=result)
        self.resume()
        self.persist(Path(f"{self.prefix}.retired.json"), dict(schema_version=1, result_sha256=result,
                     applied_sha256=self.intent["after_sha256"]))
        self.pending(())
        self.assertEqual(self.state.read_text(), after)
        self.assertNotIn("## Repair Episodes", after)

    def tracked_recheck(self):
        self.replace(self.note, self.note + f"; tdd: repair green — {AT} — T-01/F1")
        write(self.repo / "src/a.py", "def f(): return 2\n")
        self.candidate = self.commit("fix: revise function")
        self.replace(self.commits, self.commits + ", " + self.candidate)
        self.commits += ", " + self.candidate
        self.gate("prepare-check", owner="ended")
        self.phase("check", "#1 " + digest(self.review.read_bytes()))
        self.initialize(initial=False)

    def test_regression_dispatch_preflight(self):
        for change in ("missing", "staged", "unrelated"):
            with self.subTest(change=change):
                self.calls = []
                self.start()
                self.tracked_recheck()
                if change == "staged":
                    self.git("add", "--", str(self.state))
                if change == "unrelated":
                    self.replace("last_action: none", "last_action: unexpected change")
                self.latest.unlink()
                self.proof(bad=True)
                self.gate("spawn-check", "stop", "repair-state")
                self.assertEqual(self.calls, [])

    def composite_effect(self, kind, after, path, receipt, *, reject=False):
        import base64
        relative = str(path.relative_to(self.task))
        folder = self.store / "bookkeeping/T-01"
        self.latest = folder / f"{len(list(folder.glob('*.json'))) + 1}.json"
        self.intent = dict(schema_version=1, leaf_id="T-01", episode_id=EP, attempt_id=AT,
                           branch="feat/alpha", worktree_id=digest(os.fsencode(self.repo)), head=self.candidate,
                           path=relative, source=dict(kind=kind, result_sha256=receipt),
                           before_sha256=digest(path.read_bytes()), after_sha256=digest(after.encode()),
                           after_base64=base64.b64encode(after.encode()).decode())
        self.persist(self.latest, self.intent)
        if reject:
            self.proof(bad=True)
            self.latest.unlink()
        else:
            self.paths.add(relative)
            self.resume()

    def composite_return(self, approved):
        self.start()
        self.restart()
        parent = "T-03"
        description = self.task / "T-03-group/description.md"
        write(description, "## Context\n- type: composite\n- children: T-01, T-03a\n"
              "## Acceptance Criteria\n- The two functions agree.\n")
        write(self.task / "T-03a-peer/description.md", "## Scope\nTarget files: src/b.py\n")
        write(self.plan, self.plan.read_text() + "| T-03a | peer | — | leaf | reviewed |\n"
              "| T-03 | group | — | composite | done |\n")
        self.replace("## Subtask Progress", """## Subtask Progress
T-03a | peer | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DoD verified
  target_files: src/b.py
  blocker: none
  notes: reviewed
[composite] T-03 | group | rollup: in-progress | integration-validation: not-started
  children: T-01, T-03a
  blocker: verification check test interrupted
  notes: grouped by interface""")
        self.tracked_recheck()
        self.gate("spawn-check")
        self.acknowledge()
        record = self.candidate_review()
        seal(record)
        review = self.review.with_name("2.json")
        sha = self.persist(review, record)
        ref = "#2 " + sha
        marker = "verification: review T-01 check #2 full-leaf " + sha
        receipt = self.result(ref, {"atomic-validation": "in-progress", "last_action": CHECK_DONE, "notes": marker})
        after = self.state.read_text().replace("verification check pending", CHECK_DONE)
        after = after.replace("\n  branch:", "; " + marker + "\n  branch:")
        self.journal("check-result", after, result_sha256=receipt)
        self.resume()
        out = self.outcome("--review", review)
        self.persist(self.task / out["record_path"], out["record"])
        for kind, line in (("outcome", out["line"]), ("closed", out["close_line"])):
            output = out if kind == "outcome" else self.invoke("close", *self.episode)
            self.journal(kind, self.state.read_text() + line + "\n", output=output)
            self.resume()
        for name in ("propose", "close"):
            self.gate("prepare-" + name, owner="ended")
            self.phase(name, ref)
            self.gate("spawn-" + name)
            self.acknowledge(name)
            if name == "propose":
                receipt = self.result(ref, {"last_action": PROPOSAL_DONE}, proposal=[])
                after = self.state.read_text().replace(CHECK_DONE, PROPOSAL_DONE)
                self.journal("propose", after, result_sha256=receipt)
                self.resume()
        integration = "not-started" if approved else "complete"
        rollup = "in-progress" if approved else "done"
        note = "important integration AC-1 — functions disagree" if approved else "integration validation passed — both agree"
        note += f"; verification: integration T-03 subject_digest={digest(b'candidate')} active_children=T-01,T-03a"
        note += "; verification: review T-03 integration none — native-required"
        returned = {"id": parent, "integration-validation": integration, "rollup": rollup, "blocker": "none",
                    "notes": note, "children": ["T-01", "T-03a"], "description": "T-03-group/description.md",
                    "plan_status": "in-progress" if approved else "reviewed", "fixes": [], "issues": None}
        if approved:
            fix = self.task / "T-03b-fix-align/description.md"
            fix_data = ("## Goal\nAlign return values\n## Context\n- Integration fix for: T-03\n"
                        "## Scope\nTarget files: src/b.py\n## Steps\n1. Align the functions.\n"
                        "## Acceptance Criteria\n- Values agree.\n## Test Plan\n- Compare both values.\n")
            returned["issues"] = ("## Integration Issues (T-03)\n\n### Approved\n1. Align return values\n"
                                  "    Reason: important interface mismatch\n\n### Deferred\nNone\n")
            returned["fixes"] = [dict(id="T-03b", title="Align return values", description=str(fix.relative_to(self.task)),
                                      sha256=digest(fix_data.encode()))]
        receipt = self.result(ref, {"atomic-validation": "complete", "last_action": "DoD verified"},
                              close=dict(reviewed_delta={"T-01": "reviewed"}, composite=returned))
        after = self.state.read_text().replace(PROPOSAL_DONE, "DoD verified")
        after = after.replace("atomic-validation: in-progress", "atomic-validation: complete")
        self.journal("close", after, result_sha256=receipt)
        self.resume()
        self.journal("reviewed", self.plan.read_text().replace("| done |", "| reviewed |", 1),
                     path=self.plan, result_sha256=receipt)
        self.resume()
        after = self.state.read_text().replace("rollup: in-progress", f"rollup: {rollup}")
        after = after.replace("integration-validation: not-started", f"integration-validation: {integration}")
        after = after.replace("blocker: verification check test interrupted", "blocker: none")
        after = after.replace("grouped by interface", "grouped by interface; " + note)
        if approved:
            after += "\n" + returned["issues"]
        self.composite_effect("composite", after.replace("notes: reviewed", "notes: forged"), self.state, receipt, reject=True)
        self.composite_effect("composite", after, self.state, receipt)
        if approved:
            self.assertFalse(fix.exists())
            write(fix, fix_data)
            desc = description.read_text().replace("T-01, T-03a", "T-01, T-03a, T-03b")
            self.composite_effect("composite-description", desc + "unrelated\n", description, receipt, reject=True)
            self.composite_effect("composite-description", desc, description, receipt)
            sibling = ("T-03b | Align return values | atomic-tests: not-started | atomic-execution: not-started"
                       " | atomic-validation: not-started\n  last_action: not-started\n  target_files:\n"
                       "  blocker: none\n  notes:\n")
            after = after.replace("children: T-01, T-03a", "children: T-01, T-03a, T-03b")
            after = after.replace("\n## Repair Episodes", sibling + "\n## Repair Episodes")
            self.composite_effect("composite-fixes", after, self.state, receipt)
        plan = self.plan.read_text().replace("| composite | done |", "| composite | " + returned["plan_status"] + " |")
        if approved:
            plan += "| T-03b | Align return values | — | leaf | not-started |\n"
        release = "composite-stop" if approved else "ready"
        applied = Path(f"{self.prefix}.applied.json")
        data = dict(schema_version=1, result_sha256=receipt, task_state_sha256=digest(self.state.read_bytes()),
                    release=release, composite_id=parent)
        # Matching receipt hashes alone cannot authorize a missing parent plan update.
        self.persist(applied, dict(data, plan_sha256=digest(self.plan.read_bytes())))
        self.invoke("finalize", *self.episode, status=1, reason="attempt-state")
        applied.unlink()
        self.composite_effect("composite-plan", plan.replace("beta", "other"), self.plan, receipt, reject=True)
        self.composite_effect("composite-plan", plan, self.plan, receipt)
        evidence = self.persist(applied, dict(data, plan_sha256=digest(self.plan.read_bytes())))
        final = self.invoke("finalize", *self.episode)
        self.assertEqual(final["line"], f"- {EP} | finalized | head {self.candidate} | release {release}"
                         f" | composite {parent} | evidence {evidence}")
        before = self.state.read_text()
        if approved:
            self.journal("finalized", before + final["line"] + "\n", output=final)
            self.proof(bad=True)
            self.latest.unlink()
        self.assertEqual(before.count(out["close_line"]), 1)
        after = before.replace(out["close_line"], out["close_line"] + "\n" + final["line"], 1)
        self.journal("finalized", after, output=final)
        self.resume()
        self.pending(())
        self.proof()
        if approved:
            self.assertEqual(fix.read_text(), fix_data)
            write(fix, fix_data + "unrelated\n")
            self.proof(bad=True)
            self.pending((), ["T-01"])
        self.assertEqual(self.calls, [("spawn-check", None), ("spawn-propose", None), ("spawn-close", None)])

    def test_regression_composite_ready(self):
        self.composite_return(False)

    def test_regression_composite_approved(self):
        self.composite_return(True)



    def test_recheck_tracked_coverage(self):
        for stage_state in (True, False):
            with self.subTest(stage_state=stage_state):
                self.calls = []
                self.initial()
                self.leaf = [*self.base_args, "--harness", "claude"]
                self.config = ["--no-policy"]
                self.attempt = [*self.work, "--attempt", AT]
                self.draft["findings"][0].update({"class": "test-missing",
                                                  "reproduction": dict(kind="coverage", test=None, check=None)})
                write(self.draft_path, canonical(self.draft))
                for kind in ("classified", "reserved", "dispatched"):
                    if kind == "classified":
                        result = self.classify()
                    elif kind == "reserved":
                        self.gate("prepare-implementer")
                        self.identity = AT
                        result = self.book()
                    else:
                        self.gate("spawn-implementer")
                        result = self.invoke("dispatch", *self.attempt, "--worker-ref", "repair")
                    if "record" in result:
                        self.persist(self.task / result["record_path"], result["record"])
                    self.journal(kind, self.state.read_text() + result["line"] + "\n", output=result)
                    self.resume()
                path = "tests/test_callable.py"
                write(self.repo / path, "from src.a import f\n\ndef test_callable(): assert callable(f)\ntest_callable()\n")
                subprocess.run([sys.executable, "-B", "-c", "import runpy; runpy.run_path('tests/test_callable.py')"],
                               cwd=self.repo, env=self.env, check=True)
                self.assertEqual(self.invoke("check", *self.attempt, "--stage", "red")["stage_paths"], [path])
                self.git("add", "--", path)
                if stage_state:
                    self.git("add", "--", str(self.state))
                self.git("commit", "-qm", "test: verify callable")
                self.candidate = self.git("rev-parse", "HEAD")
                self.replace(self.commits, self.commits + ", " + self.candidate)
                self.status("red-checkpoint")
                prefix = self.store / "continuations" / AT
                intent = self.persist(Path(f"{prefix}.intent.json"), dict(schema_version=1, attempt_id=AT,
                                      worker_ref="repair", test_commit=self.candidate))
                self.gate("continue-red", worker="repair", owner="live", delivery="not-sent")
                sent = Path(f"{prefix}.sent.json")
                receipt = self.persist(sent, dict(schema_version=1, intent_sha256=intent))
                self.assertEqual(self.invoke("check", *self.attempt, "--stage", "green")["violations"], ["nothing-to-stage"])
                marker = f"tdd: repair green — {AT} — T-01/F1"
                after = self.state.read_text().replace("\n  branch:", "; " + marker + "\n  branch:")
                self.journal("green-no-fix", after, commit=self.candidate, sent_sha256=receipt)
                self.resume()
                self.status("recheck")
                self.gate("prepare-check", owner="ended")
                self.phase("check", "#1 " + digest(self.review.read_bytes()))
                self.gate("spawn-check", "stop", "repair-state")
                after = after.replace("atomic-validation: failed", "atomic-validation: in-progress")
                after = after.replace("verification check NEEDS WORK", "verification check pending")
                self.journal("check-init", after, commit=None)
                self.resume()
                acknowledged = sent.read_bytes()
                sent.unlink()
                self.proof(bad=True)
                self.gate("spawn-check", "stop", "repair-state")
                write(sent, acknowledged)
                self.gate("spawn-check")
                self.assertEqual(self.calls, [("initial-check", "validator"), ("spawn-implementer", None),
                                             ("continue-red", "repair"), ("spawn-check", None)])
                self.assertEqual(self.state.read_text().count(marker), 1)
                self.assertEqual(self.git("rev-parse", "HEAD"), self.candidate)

    def test_recheck_active_sibling(self):
        self.composite_return(True)
        fix = self.task / "T-03b-fix-align/description.md"
        self.assertTrue(fix.read_text().endswith("unrelated\n"))
        write(fix, fix.read_text().removesuffix("unrelated\n"))
        self.pending(())
        self.replace("T-03b | Align return values | atomic-tests: not-started",
                     "T-03b | Align return values | atomic-tests: red")
        self.replace("  last_action: not-started\n  target_files:\n  blocker: none\n  notes:\n",
                     "  last_action: RED reached\n  target_files: tests/test_alignment.py\n"
                     "  blocker: none\n  notes: tdd: red digest — AC-1 → test_alignment\n")
        write(self.plan, self.plan.read_text().replace("T-03b | Align return values | — | leaf | not-started",
                                                     "T-03b | Align return values | — | leaf | in-progress"))
        self.pending(())
        self.replace("1. Align return values", "1. Different assignment")
        self.pending((), ["T-01"])
        self.replace("1. Different assignment", "1. Align return values")
        self.replace("children: T-01, T-03a, T-03b", "children: T-01, T-03a")
        self.pending((), ["T-01"])

    def test_recheck_multiline_notes(self):
        self.fixture()
        self.replace("notes: tdd: red digest", "notes: tdd: unit — 1 test, AC coverage 1/1\n         tdd: red digest")
        self.initialize()
        self.phase("check", None, ident=EP)
        self.acknowledge()
        delta = {"blocker": "verification check test could not complete — unavailable",
                 "atomic-validation": "in-progress", "notes": "verification: review T-01 check none — blocked"}
        result = self.result(None, delta)
        after = self.state.read_text().replace("blocker: none", "blocker: " + delta["blocker"], 1)
        after = after.replace("→ test_f", "→ test_f; " + delta["notes"])
        self.journal("check-result", after, result_sha256=result)
        self.resume()
        self.assertEqual(self.state.read_text(), after)
        self.assertEqual(after.count(delta["notes"]), 1)



    def worker_fixture(self, reproduction):
        self.initial()
        self.leaf = [*self.base_args, "--harness", "claude"]
        self.config = ["--no-policy"]
        self.attempt = [*self.work, "--attempt", AT]
        if reproduction != "failing-check":
            row = self.draft["findings"][0]
            if reproduction == "coverage":
                row["class"] = "test-missing"
            row["reproduction"] = dict(kind=reproduction, test=None, check=None)
            write(self.draft_path, canonical(self.draft))
        for kind in ("classified", "reserved", "dispatched"):
            if kind == "classified":
                result = self.classify()
            elif kind == "reserved":
                self.gate("prepare-implementer")
                self.identity = AT
                result = self.book()
            else:
                self.gate("spawn-implementer")
                result = self.invoke("dispatch", *self.attempt, "--worker-ref", "repair")
            if "record" in result:
                self.persist(self.task / result["record_path"], result["record"])
            self.journal(kind, self.state.read_text() + result["line"] + "\n", output=result)
            self.resume()
        self.targets = ["src/a.py", TEST]
        self.new_test = "tests/test_callable.py"
        self.test_sha = None
        self.sent = None
        self.red_marker = f"tdd: repair red — {AT} — T-01/F1 — {reproduction} → "
        self.red_marker += {"coverage": "test_callable passed", "new-test": "test_callable fails",
                            "failing-check": "test fails"}[reproduction]

    def worker_commit(self, stage, paths):
        self.git("add", "--", *paths, str(self.state))
        title = "test: verify callable" if stage == "red" else "fix: accept the optional input"
        suffix = getattr(self, "title_suffix", None)
        title += suffix or ""
        self.git("commit", "-qm", title)
        self.candidate = self.git("rev-parse", "HEAD")
        self.assertEqual(self.git("diff-tree", "-r", "--no-commit-id", "--name-only", "HEAD").splitlines(),
                         sorted([str(self.state.relative_to(self.repo)), *paths]))
        entry = self.candidate if suffix is None else f"{self.candidate} {title}"
        self.replace(self.commits, self.commits + ", " + entry)
        self.commits += ", " + entry
        if stage == "red":
            self.test_sha = self.candidate
            self.status("red-checkpoint")
            self.continuation = self.store / "continuations" / AT
            self.delivery = self.persist(Path(f"{self.continuation}.intent.json"),
                        dict(schema_version=1, attempt_id=AT, worker_ref="repair", test_commit=self.test_sha))

    def worker_report(self, stage, paths):
        checked = self.invoke("check", *self.attempt, "--stage", stage)
        self.assertEqual(checked["stage_paths"], paths)
        self.assertEqual(checked["violations"], [] if paths else ["nothing-to-stage"])
        before = self.state.read_text()
        entries = [] if self.test_sha else [self.red_marker]
        delta = {"notes": entries}
        after = before
        if stage == "green":
            entries.append(f"tdd: repair green — {AT} — T-01/F1")
            action = f"repair {AT} complete — callable verified"
            targets = self.targets + ([self.new_test] if self.test_sha else [])
            delta.update(last_action=action, target_files=targets)
            after = after.replace("verification check NEEDS WORK", action)
            after = after.replace("target_files: " + ", ".join(self.targets), "target_files: " + ", ".join(targets))
        after = after.replace("\n  branch:", "; " + "; ".join(entries) + "\n  branch:")
        source = dict(worker_ref="repair", contract_sha256=digest((self.store / f"contracts/{AT}.json").read_bytes()),
                      check=checked, leaf_delta=delta, sent_sha256=self.sent)
        self.journal("worker-" + stage, after, **source)
        record = self.latest
        if stage == "green" and paths:
            # A dirty product remains ineligible for clean-tree recovery. Apply the live report only.
            self.proof(bad=True)
            write(self.state, after)
        else:
            self.resume()
        self.assertEqual(self.state.read_text(), after)
        if paths:
            self.worker_commit(stage, paths)
        self.proof()
        original = record.read_bytes()
        for invalid in (dict(worker_ref="different"), dict(contract_sha256=digest(b"other")),
                        dict(leaf_delta=dict(delta, notes=entries + ["unrelated"]))):
            write(record, canonical(dict(self.intent, source=self.intent["source"] | invalid)))
            self.proof(bad=True)
        write(record, original)
        self.proof()

    def worker_route(self, reproduction):
        self.worker_fixture(reproduction)
        if reproduction != "failing-check":
            expression = "callable(f)" if reproduction == "coverage" else "f(None) == 2"
            write(self.repo / self.new_test, f"from src.a import f\n\ndef test_callable(): assert {expression}\ntest_callable()\n")
            check = [sys.executable, "-B", "-c", "import runpy; runpy.run_path('tests/test_callable.py')"]
            result = subprocess.run(check, cwd=self.repo, env=self.env, capture_output=True)
            self.assertEqual(result.returncode, 0 if reproduction == "coverage" else 1)
            if reproduction == "new-test":
                self.assertIn(b"TypeError", result.stderr)
            self.worker_report("red", [self.new_test])
            self.gate("continue-red", worker="repair", owner="live", delivery="not-sent")
            self.sent = self.persist(Path(f"{self.continuation}.sent.json"),
                                     dict(schema_version=1, intent_sha256=self.delivery))
        else:
            check = [sys.executable, "-B", "-c", "from src.a import f; assert f(None) == 2"]
            result = subprocess.run(check, cwd=self.repo, env=self.env, capture_output=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn(b"TypeError", result.stderr)
        if reproduction != "coverage":
            write(self.repo / "src/a.py", "def f(value=None): return 2\n")
        subprocess.run(check, cwd=self.repo, env=self.env, check=True)
        subprocess.run([sys.executable, "-B", "-c", "from tests.test_a import test_f; test_f()"],
                       cwd=self.repo, env=self.env, check=True)
        self.worker_report("green", [] if reproduction == "coverage" else ["src/a.py"])
        self.assertEqual(self.state.read_text().count(self.red_marker), 1)
        self.assertEqual(self.state.read_text().count(f"tdd: repair green — {AT}"), 1)
        self.status("recheck")
        self.gate("prepare-check", owner="ended")
        self.phase("check", "#1 " + digest(self.review.read_bytes()))
        self.gate("spawn-check", "stop", "repair-state")
        after = self.state.read_text().replace("atomic-validation: failed", "atomic-validation: in-progress")
        after = after.replace(f"repair {AT} complete — callable verified", "verification check pending")
        self.journal("check-init", after, commit=self.candidate if reproduction != "coverage" else None)
        self.resume()
        self.gate("spawn-check")
        self.acknowledge()
        self.pending()
        self.assertEqual(self.calls.count(("spawn-check", None)), 1)
        self.assertEqual(self.git("rev-parse", "HEAD"), self.candidate)

    def test_worker_coverage(self):
        self.worker_route("coverage")

    def test_worker_direct_fix(self):
        self.worker_route("failing-check")

    def test_worker_new_test_then_fix(self):
        self.worker_route("new-test")

    def test_worker_missing_report_with_commas_in_the_title(self):
        for self.object_format in ("sha1", "sha256"):
            for self.title_suffix in ("", ", its default, and its result"):
                with self.subTest(object_format=self.object_format, suffix=self.title_suffix):
                    self.calls = []
                    self.worker_fixture("failing-check")
                    write(self.repo / "src/a.py", "def f(value=None): return 2\n")
                    self.worker_commit("green", ["src/a.py"])
                    self.gate("prepare-check", owner="ended")
                    self.phase("check", "#1 " + digest(self.review.read_bytes()))
                    after = self.state.read_text().replace("atomic-validation: failed", "atomic-validation: in-progress")
                    after = after.replace("verification check NEEDS WORK", "verification check pending")
                    entry = self.commits[self.commits.index(self.candidate):]
                    self.journal("check-init", after, commit=entry)
                    self.resume()
                    self.gate("spawn-check")
                    self.assertEqual(self.calls.count(("spawn-check", None)), 1)

    def test_worker_mode(self):
        self.worker_fixture("coverage")
        write(self.repo / self.new_test, "from src.a import f\n\ndef test_callable(): assert callable(f)\n")
        self.assertEqual(self.invoke("check", *self.attempt, "--stage", "red")["stage_paths"], [self.new_test])
        self.worker_commit("red", [self.new_test])
        self.proof()
        self.state.chmod(0o755)
        with self.subTest(boundary="proof"):
            self.proof(bad=True)
        with self.subTest(boundary="gate"):
            self.gate("continue-red", "stop", "repair-state", worker="repair", owner="live", delivery="not-sent")
            self.assertNotIn(("continue-red", "repair"), self.calls)
        self.state.chmod(0o644)
        self.proof()



    def test_boundary_colocated_test(self):
        self.worker_fixture("coverage")
        self.new_test = "src/test_callable.py"
        write(self.repo / self.new_test, "from src.a import f\n\ndef test_callable(): assert callable(f)\ntest_callable()\n")
        check = [sys.executable, "-B", "-c", "import runpy; runpy.run_path('src/test_callable.py')"]
        subprocess.run(check, cwd=self.repo, env=self.env, check=True)
        self.worker_report("red", [self.new_test])
        self.gate("continue-red", worker="repair", owner="live", delivery="not-sent")
        self.sent = self.persist(Path(f"{self.continuation}.sent.json"), dict(schema_version=1, intent_sha256=self.delivery))
        subprocess.run(check, cwd=self.repo, env=self.env, check=True)
        self.worker_report("green", [])
        self.assertIn("target_files: src/a.py, tests/test_a.py, src/test_callable.py\n", self.state.read_text())
        self.gate("prepare-check", owner="ended")
        self.phase("check", "#1 " + digest(self.review.read_bytes()))
        after = self.state.read_text().replace("atomic-validation: failed", "atomic-validation: in-progress")
        after = after.replace(f"repair {AT} complete — callable verified", "verification check pending")
        self.journal("check-init", after, commit=None)
        self.resume()
        self.gate("spawn-check")
        self.assertEqual(self.calls.count(("spawn-check", None)), 1)
        self.assertEqual(self.git("rev-parse", "HEAD"), self.test_sha)

    def test_boundary_committed_mode(self):
        self.worker_fixture("coverage")
        write(self.repo / self.new_test, "from src.a import f\n\ndef test_callable(): assert callable(f)\n")
        checked = self.invoke("check", *self.attempt, "--stage", "red")
        self.assertEqual(checked["stage_paths"], [self.new_test])
        after = self.state.read_text().replace("\n  branch:", "; " + self.red_marker + "\n  branch:")
        self.journal("worker-red", after, worker_ref="repair",
                     contract_sha256=digest((self.store / f"contracts/{AT}.json").read_bytes()),
                     check=checked, leaf_delta={"notes": [self.red_marker]}, sent_sha256=None)
        self.resume()
        self.state.chmod(0o755)
        self.worker_commit("red", [self.new_test])
        self.assertIn("mode change 100644 => 100755", self.git("diff-tree", "--summary", "-r", "HEAD"))
        with self.subTest(boundary="proof"):
            self.proof(bad=True)
        with self.subTest(boundary="gate"):
            self.gate("continue-red", "stop", "repair-state", worker="repair", owner="live", delivery="not-sent")
            self.assertNotIn(("continue-red", "repair"), self.calls)

    def test_boundary_missing_report(self):
        for reported in (False, True):
            self.calls = []
            self.worker_fixture("failing-check")
            write(self.repo / "src/a.py", "def f(value=None): return 2\n")
            if reported:
                self.worker_report("green", ["src/a.py"])
                self.latest.unlink()
                self.proof(bad=True)
                with self.subTest(boundary="prepare"):
                    self.gate("prepare-check", "stop", "repair-state", owner="ended")
                last = f"repair {AT} complete — callable verified"
            else:
                # The worker ended without a report. Only the original dispatch is present.
                self.worker_commit("green", ["src/a.py"])
                self.gate("prepare-check", owner="ended")
                last = "verification check NEEDS WORK"
            self.phase("check", "#1 " + digest(self.review.read_bytes()))
            after = self.state.read_text().replace("atomic-validation: failed", "atomic-validation: in-progress")
            after = after.replace(last, "verification check pending")
            self.journal("check-init", after, commit=self.candidate)
            if not reported:
                self.resume()
                self.gate("spawn-check")
                self.assertEqual(self.calls.count(("spawn-check", None)), 1)
                continue
            with self.subTest(boundary="before"):
                self.proof(bad=True)
            # Neither a pre-existing phase intent nor its exact postimage restores a missing report.
            write(self.state, after)
            with self.subTest(boundary="after"):
                self.proof(bad=True)
            with self.subTest(boundary="spawn"):
                self.gate("spawn-check", "stop", "repair-state")
                self.assertNotIn(("spawn-check", None), self.calls)



class WorkflowTests(RepairCase):
    def read(self, path):
        file = SCRIPTS.parent / path
        self.assertTrue(file.is_file(), path)
        return file.read_text()

    def rule(self, suffix):
        return self.read("rules/contract-repair" + suffix + ".md")

    def includes(self, text, *tokens):
        for token in tokens:
            self.assertTrue(token in text, token)

    def once(self, text, line):
        self.assertEqual(text.splitlines().count(line), 1, line)

    def test_split_sections(self):
        main = self.rule("")
        self.once(main, "description: Repair contract — bounded local repair after NEEDS WORK, escalation and ledger")
        for suffix, title in (("-loop", "Repair loop"), ("-classification", "Classification"),
                              ("-attempt", "Repair attempt"), ("-ledger", "Ledger"),
                              ("-stop-classes", "Stop classes")):
            self.once(self.rule(suffix), "## " + title)
            self.includes(main, "contract-repair" + suffix)
        for path in (SCRIPTS.parent / "rules").glob("contract-repair*.md"):
            self.once(path.read_text(), "load: on-demand")
            self.assertLessEqual(len(path.read_text().split()), 700, path)
        self.once(self.rule("-classification"), "Classify conservatively: when you cannot show that a finding is local, use contract-divergence.")
        self.once(self.rule("-attempt"), "Never edit a frozen test, the description, plan.md or another leaf; create new files only as new test files before any fix; never run git.")

    def test_registry_drift_names_line(self):
        self.fixture()
        registries = self.invoke("version")["registries"]

        def check(text):
            for name, values in registries.items():
                rows = [line for line in text.splitlines() if line.startswith(name + ": ")]
                self.assertEqual(rows, [name + ": " + " | ".join(values)], name)

        main = self.rule("")
        check(main)
        copy = self.repo / "changed.md"
        copy.write_text(main.replace("Repair slots: local 1", "Repair slots: local 2"))
        with self.assertRaisesRegex(AssertionError, "Repair slots"):
            check(copy.read_text())

    def test_tracked_audit_precedence(self):
        loop = self.rule("-loop")
        self.includes(loop, "takes precedence over", "context-packet:", "context-receipt:", "context-expansion:",
                      "effort", "private", "outside `repairs/`", "before dispatch", "defer", "tracked state")
        self.includes(self.read("workflows/atomic-validation-check.md"), "private", "context-receipt:")

    def test_tracked_verdict_marker(self):
        check = self.read("workflows/atomic-validation-check.md")
        self.includes(check, "only the exact DM-8 marker", "finding summaries", "immutable review", "report")

    def test_tracked_initial_done_order(self):
        loop = self.rule("-loop")
        self.includes(loop, "overrides", "4.3", "batch", "only `/atomic-validation-check`", "initial DONE",
                      "check-result", "retired", "ordinary proposal and close")
        self.assertLess(loop.index("check-result"), loop.index("retired"))
        self.assertLess(loop.index("retired"), loop.index("ordinary proposal and close"))
        self.includes(self.read("workflows/atomic-validation-check.md"), "initial DONE", "return after check")

    def test_loop_lines(self):
        loop = self.rule("-loop")
        for line in """Scope: the repair loop applies only to a NEEDS WORK verdict of a leaf validated through /spec-run step 4.3, including fix-task leaves and composite children run in the stack, never to a composite integration verdict.
Dependents: start no leaf that depends on the repaired leaf before its episode closes accepted or resolved-outside.
End: when an episode closes with any terminal other than accepted or resolved-outside, stop the run with the step 4.3 NEEDS WORK stop and report the repair lines.
Class B: an Arbiter answer without a citation is a class-B question; record it in ## Open Questions (batch), close the episode ineligible with detail intent-unresolved, and stop.
Saving: if saving a repair record ends with conflict or link-failed, append no line, spawn nothing, and stop with repair-save-failed.
Provider: a provider limit never leads to switching accounts, providers or models.
Dry run: with --dry-run, report the repair policy as active, inactive with its cause, or invalid, and append no ledger line and save no record.
Unlisted: any other helper refusal or failure stops the run with repair-state and leaves the episode open.
repair <attempt_id> slot <slot> model <requested> resolved <resolved|none> actual unknown effort <key|none> outcome <outcome> progress <progress> review <#seq|none>
repair <episode_id> closed <terminal> (<detail>)""".splitlines():
            self.once(loop, line)

    def test_loop_order_and_permissions(self):
        loop = self.rule("-loop")
        steps = [line for line in loop.splitlines() if line.partition(". ")[0].isdigit()]
        self.assertEqual([line.split(". ")[0] for line in steps], list(map(str, range(15))))
        for i, title in enumerate(("Resolve", "Pre-dispatch and packet", "Reserve", "Plan row and attempt record",
                                   "Spawn", "RED", "GREEN", "Recheck"), 5):
            self.assertIn(title, steps[i])

        def step(i):
            return loop[loop.index(steps[i]):loop.index(steps[i + 1])]

        self.includes(step(0), "pending", "recover-bookkeeping", "check-policy", "version")
        self.includes(step(1), "Repair policy active: on NEEDS WORK, write the classification draft per `contract-repair → ## Classification` before stopping.")
        self.includes(step(6), "prepare-implementer", "--predecessor")
        self.includes(step(9), "description path", "WORK_DIR", "branch", "contract path", "packet path",
                      "spawn-implementer", "affirmative", "immediately", "dispatched", "- <key> | rejected-by-harness",
                      'session.parameter: "absent"', "spawn-refused")
        self.includes(step(10), "check --stage red", "continue-red")
        self.includes(step(11), "check --stage green")
        self.includes(step(12), "prepare-check", "spawn-check", "second", "review-required", "repair-state")

    def test_tables(self):
        ledger = self.rule("-ledger")
        for table, names in (
            ("Resume table", "none open classify reserve-local reserve-escalated cancel dispatched-pending red-checkpoint recheck finalize outcome close stop"),
            ("Reserve-refusal table", "escalation-unauthorized escalation-identical model-unresolved effort-not-applied tree-changed context-answer-missing policy-invalid policy-changed slot-exhausted slot-order attempt-pending leaf-state ledger-invalid commits-invalid"),
        ):
            self.assertIn(table, ledger)
            rows = ledger.split(table, 1)[1].strip().split("\n\n", 1)[0]
            for name in names.split():
                self.assertIn("`" + name + "`", rows)
        stops = self.rule("-stop-classes")
        for code, message in (
            ('repair-policy-unknown', 'Unknown repair policy <value>. Use --repair-policy bounded-local or omit it.'),
            ('repair-policy-invalid', 'Repair policy file <path> is invalid: <errors>. Correct it, move it aside, or set ORCHESTRAIL_REPAIR_POLICY=off, and resume.'),
            ('repair-save-failed', 'Repair record <path> could not be saved (<result>). Inspect <task>/repairs/ and resume.'),
            ('repair-ledger-invalid', 'Repair ledger of <leaf> is invalid: <reasons>. Restore the section or records and resume.'),
            ('repair-dispatch-unknown', 'Repair attempt <attempt_id> may have been dispatched. Confirm with a repair-cancel line if it was not, and resume.'),
            ('repair-permission-unavailable', 'Repair action <action> is unavailable for <leaf> (<reason>). Preserve the checkpoint and resume when the action is authorized and supported.'),
            ('repair-worker-unknown', 'Worker for <attempt_id> may still write to <leaf>. Reconcile positive lifecycle evidence before resuming.'),
            ('repair-policy-changed', 'Policy identity differs from the open episode <episode_id>. Restore the recorded policy or its recorded absence to continue.'),
            ('repair-recovery-required', 'Leaf <leaf> has an unfinished repair checkpoint. Re-enable repair to reconcile it or use existing owner recovery.'),
            ('repair-continuation-unknown', 'Delivery of the RED continuation for <attempt_id> is uncertain. Reconcile that delivery before proceeding.'),
            ('repair-close-recovery-required', 'Canonical close effects for <attempt_id> cannot be established. Recover the bound original worker response to resume this repair route.'),
            ('repair-reopen-required', 'Leaf <leaf> already used episode <episode_id>. Record a repair-reopen decision to allow a new episode.'),
            ('repair-state', 'Repair helper <subcommand> refused for <leaf>: <exit code> <reasons>. The episode stays open; correct the cause named and resume.'),
        ):
            self.assertTrue(any(code in line and message in line for line in stops.splitlines()), code)

    def test_worker(self):
        self.fixture()
        worker = self.read("workflows/atomic-execution-repair.md")
        self.once(worker, "Invocation: `/atomic-execution-repair <path-to-atomic-description> --contract <path>`")
        self.once(worker, "Called by: `/spec-run` (repair loop)")
        fields = {line.partition(":")[0] for line in worker.split("---", 2)[1].splitlines()
                  if line and not line.startswith(" ")}
        expected = {"description", "phase", "step", "loads"}
        if "called_by:" in self.read("workflows/atomic-execution-implement.md"):
            expected.update(("reads", "writes", "called_by"))
            self.once(worker, "called_by: [spec-run]")
        self.assertEqual(fields, expected)
        for line in """RED wait: report RED and wait only when this attempt wrote new test files; otherwise continue to the fix without a RED report.
Status fields: keep atomic-tests, atomic-execution: complete and atomic-validation: failed unchanged.
Infrastructure: a command that ends with launch-error, timeout, interrupted or signal is blocker infrastructure, and one without a known outcome is blocker evidence-gap; change no code to make it pass.
Order: observe every reproduction before editing any allowed path.""".splitlines():
            self.once(worker, line)
        self.includes(worker, "## Guard", "## Reproduce", "## Fix", "tdd: repair red — ", "tdd: repair green — ",
                      *self.invoke("version")["registries"]["Repair blockers"])
        self.assertLess(worker.index("## Reproduce"), worker.index("## Fix"))
        self.includes(worker.split("## Guard")[1].split("## Reproduce")[0], "contract-mismatch", "atomic-execution: complete",
                      "atomic-validation: failed", "missing", "another leaf", "description.sha256")

    def test_caller_sentences_and_handoffs(self):
        for name, line in (
            ('spec-run', 'Repair policy: resolve per `contract-repair → ## Repair loop` step 0; on resume scan task-wide repair checkpoints before choosing any leaf, then reconcile the pending leaf under the recovery fence after existing preflight and owner gates.'),
            ('spec-run', 'For a non-child leaf on NEEDS WORK with an active repair policy on this sequential path, follow `contract-repair → ## Repair loop` before the stop below. Only its accepted or owner-resolved continuation skips that stop.'),
            ('spec-run', 'Never starts a repair attempt without an active repair policy, or beyond the slots `contract-repair` permits.'),
            ('atomic-validation-check', 'Under `/spec-run` with an active repair policy (the spawn instruction says so), after the NEEDS WORK writes and before stopping, write the repair classification draft per `contract-repair → ## Classification`.'),
            ('protocol-orchestration-escalation', '- A repair outcome classified stop by `contract-repair → ## Stop classes`.'),
            ('contract-orchestration-state', 'Repair classification drafts are written by the Validator under `<task>/repairs/drafts/`; repair records and `## Repair Episodes` lines are written only by the Orchestrator.'),
            ('contract-orchestration-roles', 'A repair attempt is a fresh Implementer running `/atomic-execution-repair` under `contract-repair → ## Repair attempt`.'),
            ('contract-tdd-lifecycle', '**Repair attempts.** A repair after NEEDS WORK keeps the frozen set and adds reproducing tests in new files before any fix; see `contract-repair → ## Repair attempt`.'),
            ('contract-phase-control', '`/spec-run --repair-policy bounded-local` defers the step 4.3 NEEDS WORK stop for the bounded repair loop of `contract-repair`; the stop applies when the loop ends without acceptance.'),
            ('contract-state-progress', '`## Repair Episodes` — repair ledger lines, written only by `/spec-run`.'),
        ):
            with self.subTest(name=name, line=line):
                folder = "workflows" if name in ("spec-run", "atomic-validation-check") else "rules"
                self.once(self.read(f"{folder}/{name}.md"), line)
        spec_run = self.read("workflows/spec-run.md")
        self.includes(spec_run, """For a child use Sequential child handoff first. Otherwise, if the verdict is NEEDS WORK → the subtask does not close. Record the findings, leave the
branch and commits intact, and **stop the run**: the stack is sequential and nothing above
this subtask can be built on a failing base.""", "Never start N+1 before N is `reviewed`",
                      "[--repair-policy bounded-local]", "concurrent", "no repair classification")
        self.includes(spec_run.split("## Guard")[1].split("## Repository mode")[0], "repair-policy-unknown")
        self.assertLess(spec_run.index("For a non-child leaf on NEEDS WORK"), spec_run.index("For a child use Sequential child handoff first."))
        self.includes(spec_run.split("### Sequential child handoff")[1].split("### Integration checkpoints")[0],
                      "repair", "episode", "merged", "accepted", "cleaned")
        for name in ("atomic-validation-check", "atomic-validation-propose", "atomic-validation-close", "composite-validation"):
            self.includes(self.read(f"workflows/{name}.md"), "repair", "delta", "Orchestrator")
        self.includes(self.read("rules/contract-state-files.md"), "- `## Repair Episodes`")

    def test_public_contract(self):
        self.once(self.read(".gitignore"), "/.ai/tasks/*/*/repairs/")
        self.includes(self.read("scripts/setup-new-project.sh"), ".ai/tasks/*/*/repairs/")
        for name in ("USAGE", "PIPELINE", "SPEC-RUN-QUICKSTART"):
            self.includes(self.read(f"docs/{name}.md"), "--repair-policy bounded-local", "ORCHESTRAIL_REPAIR_POLICY=off",
                          "repair-policy.json", "/atomic-execution-repair", ".ai/tasks/*/*/repairs/",
                          "No quality, token, cost or time effect of the repair policy has been measured.",
                          "Comparison belongs to spec 012.")
        self.includes(self.read("scripts/README.md"), "check-repair-episode.py")
        for name in ("validate-contracts.sh", "sync.sh"):
            self.assertNotIn("check-repair-episode", self.read("scripts/" + name))


if __name__ == "__main__":
    unittest.main()
