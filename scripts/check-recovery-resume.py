#!/usr/bin/env python3
"""Offline checks for the view that a resumed coordinator gets of all open work."""
from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
import copy
import functools
import hashlib
import importlib.util
import itertools
import json
from pathlib import Path
import re
import sys
from types import ModuleType
from typing import Any
import unittest
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent
MODULE = SCRIPTS / "recovery_resume.py"
Json = dict[str, Any]
# The modules import each other by name, also under an isolated interpreter.
sys.path.insert(0, str(SCRIPTS))


def load_module(path: Path) -> ModuleType | None:
    """Load a script by path, or return None while its file does not exist."""
    if not path.exists():
        return None
    name = path.stem.replace("-", "_")
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


recovery: Any = load_module(SCRIPTS / "recovery_decision.py")
resume: Any = load_module(MODULE)

PROJECT = "sample-project"
TASK = "sample-task"
PREPARED = "2026-01-31T10:10:00Z"
LATER = "2026-01-31T10:10:00.5Z"
UNCERTAIN = "2026-01-31T10:11:00Z"
OBSERVED = "2026-01-31T10:20:00Z"
SETTLED = "2026-01-31T10:21:00Z"
NOW = "2026-01-31T10:30:00Z"
EXPIRES = "2026-01-31T11:00:00Z"
SNAPSHOT_FIELDS = ("inputs", "dependencies", "requirements", "policy", "command", "environment",
                   "runtime")
RESULT_FIELDS = {"schema_version", "kind", "project_id", "task_id", "sources", "operations",
                 "checkpoints", "verified_references", "delivery", "repair", "runtime", "coverage",
                 "obligations", "holds", "next_actions", "input_digest", "authorizes_retry"}


def canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(value: Any) -> str:
    return hashlib.sha256((value if isinstance(value, str) else canonical(value)).encode()).hexdigest()


def known(value: Any) -> Json:
    return {"value": value, "reason": None}


def unknown(reason: str = "not measured") -> Json:
    return {"value": None, "reason": reason}


# Saved output of the real status commands. Digests and paths are shortened, and SourceTests
# compares each of them with the output of the present commands.

def event(attempt: str, expected: str, state: str = "dispatched",
          action: str = "await-or-recreate", *, reported: bool = False,
          reasons: Iterable[str] = ()) -> Json:
    return {"attempt_id": attempt, "event_id": f"{attempt}.{expected}" if reported else None,
            "expected": expected, "state": state, "next_action": action,
            "details": {"reasons": list(reasons), "commit": None}}


def reconciliation(*events: Json, journal: str = "present") -> Json:
    return {"schema_version": 1, "kind": "checkpoint_reconciliation", "journal": journal,
            "events": list(events)}


IMPLEMENTER, VALIDATOR = "T-01.implementer.1", "T-01.validator.1"
QUIET = reconciliation(event(IMPLEMENTER, "green", "receipted", "none", reported=True))
TWO_ROLES = reconciliation(event(IMPLEMENTER, "test-boundary"), event(VALIDATOR, "review"))
ONE_PROVEN = reconciliation(event(IMPLEMENTER, "red", "receipted", "none", reported=True),
                            event(IMPLEMENTER, "green"), event(VALIDATOR, "review"))
PROPOSED = reconciliation(event(IMPLEMENTER, "green", "proposed", "render-and-apply", reported=True))
CONFLICTED = reconciliation(event(IMPLEMENTER, "green", "conflicted", "stop", reported=True,
                                  reasons=["conflict"]))
SECOND_WORKER = reconciliation(*QUIET["events"],
                               event("T-01.implementer.2", "green", "manual-route", "none"))
SECOND_BY_HAND = reconciliation(event("T-01.implementer.2", "green", "manual-route", "none"))
SECOND_REVIEW_BY_HAND = reconciliation(event("T-01.implementer.2", "green"),
                                       event("T-01.validator.2", "review", "manual-route", "none"))
ABSENT = reconciliation(journal="absent")

EPISODE = "T-01.E1"
RECORD = "record sha256:" + "0" * 64
UNCHANGED_TREE = (f"{EPISODE}.A1 | outcome no-change | review #1 | source unchanged-tree"
                  f" | progress not-assessed | {RECORD}")


def slots(local: int = 0, escalated: int = 0, limit: int = 1) -> Json:
    return {"local": {"used": local, "limit": limit},
            "escalated": {"used": escalated, "limit": limit}}


def opened(episode: str = EPISODE, earlier: str = "none") -> str:
    """Return the first line of an episode as the ledger writes it."""
    sha = "sha256:" + "0" * 64
    return (f"{episode} | opened | contract {sha} | review #1 {sha} | policy bounded-local@1 file none"
            f" | branch topic | worktree {sha} | prior {earlier}")


def repair_status(action: str, line: str | None = None, *, local: int = 0, escalated: int = 0,
                  detail: str | None = None, following: str | None = None, leaf: str = "T-01") -> Json:
    episode = None if line is None else {
        "episode_id": line.split(" ")[0].split(".A")[0], "slots": slots(local, escalated),
        "last_line": f"- {line}"}
    return {"ok": True, "subcommand": "status", "schema_version": 1, "kind": "repair_status",
            "leaf_id": leaf, "episode": episode, "detail": detail, "next_action": action,
            "next_attempt_id": following}


NO_REPAIR = repair_status("none")
DISPATCHED = repair_status("dispatched-pending", f"{EPISODE}.A1 | dispatched | worker repair", local=1)
RESERVED = repair_status("stop", f"{EPISODE}.A1 | reserved | slot local | model session-default"
                         f" | effort none | {RECORD}", local=1, detail="dispatch-unknown")
CANCELLED = repair_status("reserve-local", f"{EPISODE}.A1 | cancelled | spawn-refused",
                          following=f"{EPISODE}.A2")
CLASSIFIED = repair_status("reserve-local", f"{EPISODE} | classified | C1 {RECORD} | review #1"
                           " | eligible yes | reasons none", following=f"{EPISODE}.A1")
EXHAUSTED = repair_status("close", UNCHANGED_TREE, local=1, detail="local")
CLOSED = repair_status("open", f"{EPISODE} | closed | exhausted | local", local=1)
ONE_LEFT = repair_status("reserve-escalated", UNCHANGED_TREE.replace(".A1", ".A2"), local=1,
                         following=f"{EPISODE}.A3")
RESOLVED = repair_status("close", f"{EPISODE}.A1 | outcome accepted | review #2 | source review"
                         f" | progress resolved | {RECORD}", local=1, detail="recheck-done")
ACCEPTED = repair_status("finalize", f"{EPISODE} | closed | accepted | recheck-done", local=1)
REFUSED = {"ok": False, "subcommand": "status", "reasons": ["policy-changed"]}


def sealed(record: Json) -> Json:
    content = {name: value for name, value in record.items() if name != "record_digest"}
    return {**content, "record_digest": "sha256:" + digest(content)}


CLASSIFICATION = sealed({
    "schema_version": 1, "kind": "repair_classification", "episode_id": EPISODE, "seq": 1,
    "eligible": True, "reasons": [], "test_mode": "ordinary", "unmet_obligations": ["AC-1"],
    "findings": [{"finding": "T-01/F1", "class": "local-defect", "draft_class": "local-defect",
                  "severity": "important", "overrides": [], "question": None,
                  "expected": "f returns two per AC-1",
                  "reproduction": {"kind": "failing-check", "test": None, "check": "test"}}],
    "review": {"contract_digest": "sha256:" + "0" * 64, "file_sha256": "sha256:" + "0" * 64,
               "seq": 1, "subject_head": "0" * 40, "verdict": "NEEDS WORK"}})
FINDING = {"finding": "T-01/F1", "class": "local-defect", "severity": "important"}

EFFECT = {"stage": "integration", "action": "merge", "repository": "example/delivery", "number": 1,
          "branch": "feature/change-1", "head": "a" * 40, "original_base": "dev", "target": "dev",
          "target_tip": "b" * 40, "tree": "c" * 40}
OTHER_EFFECT = {**EFFECT, "number": 2, "branch": "feature/change-2"}
IDLE = {"schema_version": 1, "root": "/work", "checkout": ".", "starting_tip": "b" * 40,
        "identity": {"base": "dev", "origin": "example/delivery", "repository_id": 12,
                     "spec": ".ai/specs/change.md"},
        "original_blob": "d" * 40, "original_digest": "0" * 64, "testing_policy": "off",
        "stage": "integration", "intent": None, "receipts": [], "pending_provider_effects": {},
        "provider_retry_deadlines": {}}
STAGE_INTENT = {"destination": "dev", "expected_tree": "c" * 40, "head": "a" * 40, "number": 1,
                "original_base": "dev", "target_tip": "b" * 40}


def provider_key(value: Json) -> str:
    """Return the key that a delivery record uses for its identity and its effects."""
    text = json.dumps(value, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode()).hexdigest()


DELIVERY_KEY = provider_key(IDLE["identity"])


def delivery(*records: Json, effects: Iterable[Json] = (), **changes: Any) -> Json:
    """Return the status of a delivery with recovery records and pending effects."""
    pending = {provider_key(effect): effect for effect in effects}
    saved = {recovery.operation_key(record["identity"]): record for record in records}
    return {**IDLE, "intent": STAGE_INTENT if pending else None,
            "pending_provider_effects": pending, "recovery_operations": saved, **changes}


# Recovery records, made by the module that owns them

def provider_fields(ordinal: int = 1, effect: Json = EFFECT, **changes: Any) -> Json:
    request = digest({name: effect[name] for name in ("stage", "action", "repository", "number",
                                                      "branch", "head", "target")})
    target = f"{effect['repository']}#{effect['number']}:{effect['target']}"
    return fields(
        {"assignment_id": DELIVERY_KEY, "role": "provider", "attempt_id": f"{request}.{ordinal}",
         "operation_id": request},
        {"type": "provider", "target": target, "payload_digest": provider_key(effect),
         "external_reference": known(f"{effect['action']}:{target}:{effect['head']}")}, **changes)


def local_fields(kind: str = "worker", role: str = "implementer", **changes: Any) -> Json:
    identity = {"assignment_id": "assignment-1", "role": role, "attempt_id": "1", "operation_id": "1"}
    return fields({**identity, **changes.pop("identity", {})},
                  {"type": kind, "target": "leaf T-01", "payload_digest": digest("payload"),
                   "external_reference": unknown("no external request")}, **changes)


def fields(identity: Json, operation: Json, **changes: Any) -> Json:
    absent = unknown()
    return {"identity": {"project_id": PROJECT, "task_id": TASK, **identity},
            "operation": operation, "grant": None, "expected_effect": known(digest("effect")),
            "snapshot": {**{name: known(digest(name)) for name in SNAPSHOT_FIELDS},
                         "runtime": known(digest("pin"))},
            "policy_generation": known(3),
            "artifact": known({"reference": "artifacts/1", "digest": digest("artifact")}),
            "obligations": [], "repair_budget": absent, "review": absent,
            "pin": known({"digest": digest("pin"), "release": "release-1"}), "lineage": None,
            "cost_reference": absent, "reason": None,
            "measurements": {"coverage": absent, "duration": absent, "expense_references": []},
            "prepared_at": PREPARED, **changes}


def record(state: str, prepared: Json) -> Json:
    """Bring a prepared operation to one state through the real steps."""
    result = recovery.prepare(prepared)
    if state == "prepared":
        return result
    result = recovery.transition(result, 1, "uncertain", None, UNCERTAIN)
    if state == "uncertain":
        return result
    operation = result["operation"]
    evidence = {"source": "observation", "reference": "observations/1", "digest": digest("observation"),
                "authoritative": True, "target": operation["target"],
                "payload_digest": operation["payload_digest"],
                "external_reference": operation["external_reference"], "observed_at": OBSERVED}
    return recovery.transition(result, 2, state, evidence, SETTLED)


def key_of(saved: Json) -> str:
    return recovery.operation_key(saved["identity"])


def obligation(name: str, role: str) -> Json:
    return {"obligation_id": name, "role": role}


def grant(allowed: str = "read-back", grant_id: str = "grant-1") -> Json:
    return {"schema_version": 1, "kind": "recovery_grant", "grant_id": grant_id,
            "operation": allowed, "project_id": PROJECT, "target": "example/delivery#1:dev",
            "policy_generation": 3, "issued_at": PREPARED, "expires_at": EXPIRES, "revoked": False,
            "authority": {"reference": "approvals/1", "digest": digest("approval")}}


def saved_grant(grant_id: str) -> Json:
    return {name: grant(grant_id=grant_id)[name] for name in ("grant_id", "expires_at", "authority")}


def measurement(state: str = "unchanged", **changes: Any) -> Json:
    difference = {"component_id": "helper", "pinned": digest("helper"), "effective": None,
                  "reason": "bytes_changed" if state == "changed" else "unmeasured"}
    component = {"component_id": "helper", "state": state, "resolved": known("/tools/helper"),
                 "digest": known(digest("helper")), "version": unknown("not versioned")}
    return {"schema_version": 1, "kind": "runtime_measurement", "state": state, "reason": None,
            "pin_digest": digest("pin"), "release": "release-1", "components": [component],
            "differences": [] if state == "unchanged" else [difference], **changes}


def request(saved: Json, *, submit: Json | None = None, read_back: Json | None = None,
            attempts: int = 1, launches: int = 0, **changes: Any) -> Json:
    return {"schema_version": 1, "kind": "recovery_request", "project_id": PROJECT,
            "operation": saved["operation"], "record": saved, "used_grant_ids": [],
            "snapshot": saved["snapshot"], "policy_generation": known(3), "runtime": measurement(),
            "receipt": None, "grants": {"submit": submit, "read_back": read_back},
            "counters": {"launches": launches, "input_changes": 0, "attempts": attempts},
            "purpose": "ordinary", "remaining_reservation": unknown(), "new_risk": False,
            "now": NOW, **changes}


# Documents of one resume

def supplied(document: Any) -> Json:
    return {"document": document, "digest": digest(canonical(document)), "reason": None}


def missing(reason: str = "unreadable") -> Json:
    return {"document": None, "digest": None, "reason": reason}


NOT_SUPPLIED = missing("not_supplied")


def leaf_repair(status: Json | None = NO_REPAIR, classification: Json | None = None,
                leaf: str = "T-01") -> Json:
    return {"leaf_id": leaf, "status": missing() if status is None else supplied(status),
            "classification": missing("no classification") if classification is None
            else supplied(classification)}


def documents(**changes: Any) -> Json:
    """Return the documents of a task in which nothing is open."""
    return {"schema_version": 1, "kind": "recovery_documents", "project_id": PROJECT,
            "task_id": TASK, "checkpoint": supplied(QUIET), "delivery": supplied(IDLE),
            "journal": supplied([]), "repair": [leaf_repair()], "coverage": NOT_SUPPLIED,
            "runtime": NOT_SUPPLIED, "requests": [], **changes}


def reasons(result: Json) -> list[str]:
    return sorted(hold["reason"] for hold in result["holds"])


def actions(result: Json) -> list[tuple[str, str]]:
    return [(row["step"], row["action"]) for row in result["next_actions"]]


class ResumeCase(unittest.TestCase):
    maxDiff = None

    def setUp(self) -> None:
        if resume is None:
            self.fail("recovery_resume.py does not exist")

    def project(self, **changes: Any) -> Json:
        return resume.project(documents(**changes))

    def hold(self, result: Json, reason: str) -> Json:
        found = [hold for hold in result["holds"] if hold["reason"] == reason]
        self.assertEqual(len(found), 1, result["holds"])
        return found[0]

    def row(self, result: Json, saved: Json) -> Json:
        found = [row for row in result["operations"] if row["operation_key"] == key_of(saved)]
        self.assertEqual(len(found), 1, result["operations"])
        return found[0]

    def repair(self, result: Json) -> Json:
        self.assertEqual(len(result["repair"]), 1, result["repair"])
        return result["repair"][0]


# The commands whose output is joined

HEX = re.compile(r"\b(?:[0-9a-f]{64}|[0-9a-f]{40})\b")


def shortened(value: Any, *paths: Path) -> Any:
    """Replace what differs between two runs of a command."""
    text = canonical(value)
    for path in paths:
        text = text.replace(str(path), "/work")
    return json.loads(HEX.sub("0", text))


class SourceTests(unittest.TestCase):
    """The saved output above is what the present commands print."""

    maxDiff = None

    def drive(self, suite: str, name: str, body: Callable[[Any], None]) -> None:
        """Run one scenario with the disposable repository of another suite."""
        module = load_module(SCRIPTS / f"{suite}.py")

        class Scenario(getattr(module, name)):  # type: ignore[misc]
            def runTest(self) -> None:
                body(self)

        outcome = unittest.TestResult()
        # Background maintenance of the repository would write while its directory is removed.
        with mock.patch.dict("os.environ", GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="maintenance.auto",
                             GIT_CONFIG_VALUE_0="false"):
            Scenario().run(outcome)
        self.assertEqual((outcome.testsRun, outcome.errors, outcome.failures), (1, [], []))

    def same(self, live: Json, saved: Json, *paths: Path) -> None:
        self.assertEqual(shortened(live, *paths), shortened(saved))

    def test_checkpoints_keep_the_attempts_of_two_roles_apart(self) -> None:
        def scenario(case: Any) -> None:
            self.same(case.document(case.command("reconcile")), ABSENT)
            case.configure("red")
            case.dispatch()
            case.dispatch("validator")
            self.same(case.document(case.command("reconcile")), TWO_ROLES)

        def proven(case: Any) -> None:
            case.seed_red_boundary()
            case.dispatch("validator")
            self.same(case.document(case.command("reconcile")), ONE_PROVEN)

        for body in (scenario, proven):
            self.drive("check-controller-step", "ControllerRecoveryTests", body)

    def test_checkpoints_call_a_second_worker_complete_by_the_proof_of_the_first(self) -> None:
        def scenario(case: Any) -> None:
            message, commit, proposal, patch = case.prepare_green()
            self.same(case.document(case.command("reconcile")), PROPOSED)
            case.apply(proposal, patch)
            case.seeded_receipt(message, commit)
            self.same(case.document(case.command("reconcile")), QUIET)
            case.dispatch()
            self.same(case.document(case.command("reconcile")), SECOND_WORKER)

        self.drive("check-controller-step", "ControllerRecoveryTests", scenario)

    def test_checkpoints_call_a_second_worker_complete_by_the_manual_work_of_the_first(self) -> None:
        def scenario(case: Any) -> None:
            suite, plan = sys.modules["check_controller_step"], ("T-02", "composite", "done", "\u2014")
            case.fixture = suite.ProjectFixture(case.root / "by-hand")
            case.configure()
            case.statuses("n-a", execution="in-progress")
            case.dispatch()
            suite.write(case.fixture.work / "outside.txt", "x\n")
            case.fixture.git("add", "--", "outside.txt")
            case.fixture.git("commit", "-qm", "feat: manual")
            case.append_commit(case.fixture.git("rev-parse", "HEAD").stdout.decode().strip())
            case.fixture.set_plan([("T-01", "leaf", "done", "\u2014"), plan], typed=True)
            case.statuses("n-a")
            case.dispatch()
            self.same(case.document(case.command("reconcile")), SECOND_BY_HAND)
            case.dispatch("validator")
            case.fixture.set_plan([("T-01", "leaf", "blocked", "\u2014"), plan], typed=True)
            case.statuses("n-a", validation="failed")
            case.dispatch("validator")
            self.same(case.document(case.command("reconcile")), SECOND_REVIEW_BY_HAND)

        self.drive("check-controller-step", "ControllerRecoveryTests", scenario)

    def test_ledger_keeps_the_spent_slot_and_offers_a_new_episode_after_the_close(self) -> None:
        def scenario(case: Any) -> None:
            def status() -> Json:
                return case.invoke("status", *case.leaf, *case.config)

            case.start()
            self.same(status(), DISPATCHED)
            self.same(case.classification, CLASSIFICATION)
            self.assertEqual(sealed(case.classification), case.classification)
            reply = case.outcome("--worker", "reported")
            case.save(reply)
            self.same(status(), EXHAUSTED)
            case.append(reply["close_line"])
            self.same(status(), CLOSED)
            self.assertEqual(status(), status())

        self.drive("check-repair-episode", "OutcomeCase", scenario)

    def test_ledger_gives_a_cancelled_slot_back_and_offers_the_second_only_with_its_policy(self) -> None:
        def scenario(case: Any) -> None:
            case.fixture()
            case.begin("local")
            self.same(case.status("reserve-local"), CLASSIFIED)
            case.save(case.book())
            self.same(case.status("stop"), RESERVED)
            case.cancel("spawn-refused")
            self.same(case.status("reserve-local"), CANCELLED)
            case.save(case.book())
            attempt = [*case.work, "--attempt", f"{EPISODE}.A2"]
            case.append(case.invoke("dispatch", *attempt, "--worker-ref", "repair")["line"])
            case.save(case.invoke("outcome", *attempt, "--harness", "claude", *case.config,
                                  "--worker", "reported"))
            self.same(case.status("reserve-escalated"), ONE_LEFT)
            self.same(case.invoke("status", *case.leaf, "--no-policy", status=1), REFUSED)

        self.drive("check-repair-episode", "OutcomeCase", scenario)

    def test_ledger_closes_an_accepted_repair_before_it_is_finalized(self) -> None:
        def scenario(case: Any) -> None:
            case.start()
            case.change()
            case.publish_check(case.candidate_review())
            reply = case.outcome()
            case.save(reply)
            self.same(case.status("close"), RESOLVED)
            case.append(reply["close_line"])
            self.same(case.status("finalize"), ACCEPTED)

        self.drive("check-repair-episode", "OutcomeCase", scenario)

    def test_delivery_status_holds_one_effect_until_it_is_settled(self) -> None:
        def scenario(case: Any) -> None:
            ready = case.ready(case.main, IDLE["identity"]["spec"], {"first.txt": "first\n"},
                               numbers=[1])
            session = case.session(ready)

            def status() -> Json:
                return {**session.ask("status"), "receipts": []}

            without_records = {name: value for name, value in delivery().items()
                               if name != "recovery_operations"}
            self.same(status(), without_records, case.main)
            case.requested(session, ready, ready.pulls[0])
            pending = status()
            expected = {**without_records, "intent": STAGE_INTENT,
                        "pending_provider_effects": {provider_key(EFFECT): EFFECT}}
            self.same(pending, expected, case.main)
            for key, effect in pending["pending_provider_effects"].items():
                self.assertEqual(provider_key(effect), key)
            self.assertEqual(provider_key(pending["identity"]), ready.binding.key)
            case.settle(session, ready, case.land(ready.pulls[0]))
            settled = {**without_records, "stage": "finalization"}
            self.same(status(), settled, case.main)
            session.kill()

        self.drive("check-delivery-integration", "IntegrationFixture", scenario)


# Every state that the ledger command can print, made by its own functions

class LedgerWriter:
    """Follow every episode that the commands of the ledger can write, and ask for its status.

    The commands, the reader of the ledger and the rules between them are the real ones. Invented
    are only the facts from outside: the repository, the reviews, the policy and the saved files.
    """

    TASK_DIRECTORY = SCRIPTS  # Any directory will do, because the state file is invented.
    BRANCH, HEAD, WORKTREE = "topic", "a" * 40, "sha256:" + "b" * 64
    CONTRACT, POLICY = "sha256:" + "c" * 64, f"team@1.0 sha256:{'d' * 64}"
    CONFIGURATIONS = (None, *({"start": start, "escalation": escalation} for start in ("local", "escalated")
                              for escalation in ((), ("claude",))))
    CANCELLATIONS = ("spawn-refused", "provider-limit", "owner-confirmed-undispatched",
                     "permission-denied")
    CLOSES = (("ineligible", "intent-unresolved"), ("stopped", "tree-changed"),
              *(("escalation-unavailable", detail) for detail in (
                  "escalation-unauthorized", "escalation-identical", "model-unresolved",
                  "effort-not-applied", "resolver-unusable")))
    RELEASES = (("ready", "none"), ("ready", "T-02"), ("composite-stop", "T-02"))

    def __init__(self) -> None:
        self.ledger: Any = load_module(SCRIPTS / "repair-episode.py")
        self.saved: dict[str, Json] = {}
        self.facts: Json = {}

    # Facts from outside

    def reference(self, number: int, verdict: str) -> Json:
        return {"seq": number, "file_sha256": "sha256:" + digest(number), "verdict": verdict,
                "contract_digest": self.CONTRACT, "subject_head": self.HEAD}

    def review(self, *_: Any) -> tuple[Json, Json]:
        """Return the review that the command has to answer: the opening one or that of the outcome."""
        record = {"verdict": "NEEDS WORK", "findings": [], "obligations": [], **self.facts.get("record", {})}
        return record, self.reference(self.facts["review"], "NEEDS WORK")

    def recheck(self, *_: Any) -> tuple[Json, Json | None, Json | None]:
        """Return the review before a repair and, if there is one, the review after it."""
        prior = {"findings": [{"id": "T-01/F1", "status": "open"}], "scope": [], "minimum_scope": [],
                 "obligations": [{"id": "AC-1", "state": "verified"}]}
        found = self.facts.get("recheck")
        if found is None:
            return prior, None, None
        verdict, contract, result, state = found
        record = {"seq": 2, "verdict": verdict, "contract": {"contract_digest": contract}, "findings": [],
                  "outcomes": [{"finding": "T-01/F1", "outcome": result}],
                  "obligations": [{"id": "AC-1", "state": state}]}
        return prior, record, self.reference(2, verdict)

    def attach(self, _task: Any, episode: str, entry: Json, _state: str) -> None:
        for directory, _, saved, _ in entry["files"]:
            entry["classification" if directory == "classifications" else directory] = self.saved[saved]

    def reserve(self, args: Any, _task: Any, episode: str, entry: Json, *_: Any) -> Json:
        """Write the line of a reservation whose rules the command has already applied."""
        name = f"{episode}.A{entry['attempt'] + 1}"
        model, effort = self.facts["dispatch"]
        record = {"slot": args.slot, "contract_digest": self.CONTRACT, "leaf_id": "T-01", "attempt_id": name,
                  "episode_id": episode, "review": entry["classification"]["review"]}
        return {"record": record, "line": f"- {name} | reserved | slot {args.slot} | model {model}"
                                          f" | effort {effort} | record {self.digest(record)}"}

    def digest(self, record: Json) -> str:
        return self.ledger.digest(self.ledger.canonical(record))

    def closing(self, _task: Any, _entry: Json, _current: Json, state: str) -> Json:
        release, parent = self.facts["release"]
        return {"result": {"leaf_delta": {}}, "result_hash": "r", "applied_hash": "sha256:" + "0" * 64,
                "applied": {"schema_version": 1, "result_sha256": "r", "plan_sha256": "p",
                            "task_state_sha256": self.ledger.digest(state.encode()),
                            "release": release, "composite_id": parent}}

    def outside(self, _work: Any, _task: Any, _state: Any, _episode: Any, entry: Json, _block: Any) -> bool:
        """Return whether the owner settled the work elsewhere, which never holds for a started attempt."""
        return entry["last"] not in ("reserved", "dispatched") and self.facts.get("outside", False)

    def outside_world(self) -> Any:
        facts = self.facts
        place = {"head": self.HEAD, "branch": self.BRANCH, "worktree_id": self.WORKTREE}
        return mock.patch.multiple(
            self.ledger, read=lambda *_: facts["state"].encode(), verify_saved=self.attach,
            blocks=lambda _: {"T-01": {"atomic-execution": "complete", "branch": self.BRANCH,
                                       "atomic-validation": facts.get("validation", "failed"),
                                       "blocker": facts.get("blocker", "")}},
            policy=lambda _: (facts["policy"], self.POLICY if facts["policy"] else "none"),
            git=lambda *_, **__: b"/", location=lambda *_, **__: place, review=self.review,
            reviewed_candidate=self.recheck, accepted_candidate=lambda *_: place, reserve=self.reserve,
            paths=lambda *_: (Path("/"), set(), {"allowed"}, set(), None, facts.get("tested", True)),
            draft=lambda *_: facts["draft"], mode=lambda _: "ordinary",
            outside=self.outside, owner_cancel=lambda *_: facts.get("owner", False),
            dispatched_status=lambda *_: facts["pending"],
            attempt_changes=lambda *_: (facts.get("commits", []), facts.get("foreign", []),
                                        facts.get("scope", [])),
            stage_check=lambda *_: {"dirty": facts.get("dirty", []),
                                    "violations": facts.get("violations", []),
                                    "frozen_tests": facts.get("frozen", "unchanged")},
            check_marker=lambda *_: (None, facts.get("marker")), verify_check=lambda *_: None,
            rejected_effort=lambda *_: False, plan_reviewed=lambda *_: True, file_hash=lambda _: "p",
            close_results=self.closing, parent_result=lambda *_: facts["release"])

    # Commands

    def run(self, command: str, text: str, harness: str = "claude", facts: Json | None = None,
            **options: Any) -> Json | None:
        """Return the answer of one command, or None where the ledger refuses it."""
        names = ("review", "slot", "attempt", "reason", "worker", "blocker", "worker_ref",
                 "terminal", "detail", "initial_verdict")
        arguments = self.ledger.argparse.Namespace(
            **{**dict.fromkeys(names), "task": str(self.TASK_DIRECTORY), "work": str(SCRIPTS), "leaf": "T-01",
               "episode": EPISODE, "draft": "draft", "harness": harness, "recovery_only": False,
               "recheck_unrecorded": False, **options})
        self.facts.clear()
        self.facts.update({"state": text, "policy": self.config, "review": 1, **(facts or {})})
        try:
            return self.ledger.decide(command, arguments)
        except self.ledger.Failure:
            return None

    def reviews(self) -> Iterator[Json]:
        """Return the facts for a classification: every mix of what makes a repair ineligible."""
        def finding(number: int, **changes: Any) -> Json:
            return {"id": f"T-01/F{number}", "status": "open", "severity": "important", "check": None,
                    "obligations": [], "locations": [{"path": "allowed"}], **changes}

        def row(kind: str = "missing-context", reproduction: str = "new-test") -> Json:
            return {"class": kind, "reproduction": {"kind": reproduction, "test": None, "check": None}}

        problems = ((finding(2), row("hard-stop")), (finding(3, locations=[{"path": "frozen"}]), row()),
                    (finding(4), row(reproduction="inspection")))
        mixes = [[(finding(1), row()), *chosen] for count in range(4)
                 for chosen in itertools.combinations(problems, count)]
        cases = [([item for item, _ in mix], [item for _, item in mix]) for mix in [*mixes, []]]
        cases += [([finding(1)], None), ([], None)]
        for (found, draft), unlinked, waiting, tested in itertools.product(cases, *([(False, True)] * 3)):
            findings = list(found)
            findings += [finding(9, status="owner-decision")] if waiting else []
            state = "failed" if unlinked else "verified"
            obligations = [{"id": "AC-1", "state": state, "risks": []}]
            yield {"record": {"findings": findings, "obligations": obligations},
                   "draft": draft, "tested": tested}

    def ends(self) -> Iterator[tuple[Json, Json]]:
        """Return the options and facts for an outcome: every finding about the work of a repair."""
        done = {"commits": [{"sha": "a", "type": "fix"}]}
        for facts in ({"foreign": ["a"]}, {"frozen": "changed"}, {"scope": ["file"]},
                      {"violations": ["contract-changed"]}, {"dirty": ["file"]}):
            yield {"worker": "reported"}, facts
        yield {"worker": "provider-stopped"}, {}
        for blocker in self.ledger.BLOCKERS:
            yield {"worker": "blocked", "blocker": blocker}, {}
        for worker in ("reported", "lost"):
            yield {"worker": worker}, {}
            yield {"worker": worker}, {"blocker": "verification check x"}
            yield {"worker": worker}, {**done, "marker": "none \u2014 unavailable"}
            yield {"worker": worker, "recheck_unrecorded": True}, done
            for found in itertools.product(("DONE", "NEEDS WORK"), (self.CONTRACT, "other"),
                                           ("resolved", "remains"), ("verified", "failed")):
                yield {"worker": worker}, {**done, "marker": "#2", "recheck": found}
        yield {"worker": "lost"}, {"dirty": ["file"]}

    @staticmethod
    def until_refused(answers: Iterator[Json | None]) -> Iterator[Json | None]:
        """Skip the other facts if the ledger refuses the first ones, which suit every open state."""
        first = next(answers)
        if first is not None:
            yield first
            yield from answers

    def steps(self, text: str, entry: Json) -> Iterator[Json | None]:
        """Try every command that writes a line after this one. The ledger refuses the wrong ones."""
        attempt = f"{EPISODE}.A{entry['attempt']}"
        last = entry.get("outcomes") or {}
        answered = {"review": (last.get("review") or {"seq": 1})["seq"]}
        after = {**answered, "recheck": ("NEEDS WORK", self.CONTRACT, "remains", "verified")}
        yield from self.until_refused(self.run("classify", text, facts={**after, **facts})
                                      for facts in self.reviews())
        dispatches = list(itertools.product(("session-default", "anthropic/model-1"),
                                            ("none", f"T-01.implementer.{entry['attempt'] + 1}")))
        for slot, harness in itertools.product(SLOT_NAMES, ("claude", "codex")):
            yield from self.until_refused(
                self.run("reserve", text, harness, {**answered, "dispatch": dispatch}, slot=slot)
                for dispatch in dispatches)
        for worker in (None, "repair"):
            yield self.run("dispatch", text, attempt=attempt, worker_ref=worker)
        for reason in self.CANCELLATIONS:
            yield self.run("cancel", text, facts={"owner": True}, attempt=attempt, reason=reason)
        yield from self.until_refused(
            self.run("outcome", text, harness, facts, attempt=attempt, **options)
            for (options, facts), harness in itertools.product(self.ends(), ("claude", "codex")))
        for facts in ({}, {"outside": True}):
            yield self.run("close", text, facts=facts)
        for terminal, detail in self.CLOSES:
            yield self.run("close", text, terminal=terminal, detail=detail)
        for release in self.RELEASES:
            yield self.run("finalize", text, facts={"release": release})

    def situation(self, entry: Json) -> str:
        """Return what decides about the next commands, so that equal situations are tried once."""
        ledger, last, classified = self.ledger, entry.get("outcomes"), entry.get("classification")
        if "closed" in entry:  # Nothing but the finalization can follow, and it looks at the close only.
            return canonical([entry["closed"], ledger.slots(entry), "finalized" in entry])
        return canonical([
            entry["last"], ledger.slots(entry), ledger.cancellation_stop(entry), ledger.terminal(entry),
            [entry["attempts"][name]["slot"] for name in entry["attempts"]
             if entry["attempts"][name].get("cancelled") == ("spawn-refused",)],
            [last[name] for name in ("terminal", "next_action")] if last else None,
            [classified["review"]["seq"],
             any(row["class"] == "missing-context" for row in classified["findings"]),
             classified["eligible"]] if classified else None])

    def states(self) -> Iterator[Json]:
        """Return what the status command prints for every episode, in every situation around it."""
        with self.outside_world():
            for self.config in self.CONFIGURATIONS:
                yield from self.episodes()

    def episodes(self) -> Iterator[Json]:
        heading = "## Repair Episodes\n\n"
        found = self.run("open", heading)
        assert found is not None
        waiting, known_situations, shown = [f"{heading}{found['line']}\n"], set(), set()
        while waiting:
            text = waiting.pop()
            self.facts.update(state=text)
            entry = self.ledger.ledger(self.TASK_DIRECTORY, text)[EPISODE]
            situation = self.situation(entry)
            look = ledger_form(entry["line"]), situation
            if look not in shown:
                shown.add(look)
                yield from self.statuses(text, entry["last"])
            if situation in known_situations:
                continue
            known_situations.add(situation)
            for answer in self.steps(text, entry):
                if answer is None:
                    continue
                if "record" in answer:
                    self.saved[self.digest(answer["record"])] = answer["record"]
                waiting.append(f"{text}{answer['line']}\n")

    def statuses(self, text: str, last: str) -> Iterator[Json]:
        """Ask for the status with every fact that the command looks at after this kind of line."""
        both = (False, True)
        around = {"dispatched": [{"pending": pending} for pending in (
                      "dispatched-pending", "outcome", "red-checkpoint", "recheck")],
                  "reserved": [{"owner": owner} for owner in both],
                  "closed": [{"validation": state} for state in ("failed", "complete")]}
        around["finalized"] = around["closed"]
        for facts, harness in itertools.product(
                around.get(last, [{"outside": outside} for outside in both]), ("claude", "codex")):
            result = self.run("status", text, harness, facts)
            if result is not None:
                yield {"ok": True, "subcommand": "status", **result}


def ledger_form(line: str) -> str:
    """Return a line of the ledger without its episode, numbers and digests."""
    text = HEX.sub("0", re.sub(rf"^- {re.escape(EPISODE)}(?:\.A[0-9]+)? \| ", "", line))
    return re.sub(r"(#|\bC|implementer\.)[0-9]+", r"\g<1>1", text)


@functools.cache
def written_states() -> tuple[Json, ...]:
    """Return all states of the ledger once, because following every episode takes seconds."""
    # Digests and the numbers of attempts differ between episodes that are equal otherwise.
    texts = {re.sub(r"\.A[0-9]+", ".A1", HEX.sub("0" * 64, canonical({**state, "next_attempt_id": None})))
             for state in LedgerWriter().states()}
    return tuple(json.loads(text) for text in sorted(texts))


SLOT_NAMES = ("local", "escalated")


class States(list[Json]):
    """Many states that can be searched quickly."""

    @functools.cached_property
    def texts(self) -> set[str]:
        return {canonical(state) for state in self}

    def __contains__(self, state: object) -> bool:
        return canonical(state) in self.texts


class LedgerTests(ResumeCase):
    """Only what the ledger itself can print is believed."""

    def setUp(self) -> None:
        super().setUp()
        # After a close, the state of the plan decides between nothing and a new episode.
        self.written = {canonical(state): state for state in written_states()
                        if state["next_action"] != "none"}

    # What the view answered for each state, because the tests ask for many states more than once
    answers: dict[str, bool] = {}

    def doubted(self, states: list[Json]) -> States:
        """Return the states that the view calls contradictory, asking for many leaves at once."""
        texts = [canonical(state) for state in states]
        new = [text for text in dict.fromkeys(texts) if text not in self.answers]
        for start in range(0, len(new), 40):
            batch = {f"T-{number:04}": text for number, text in enumerate(new[start:start + 40])}
            entries = [leaf_repair(json.loads(text.replace("T-01", leaf)), leaf=leaf)
                       for leaf, text in batch.items()]
            leaves = {hold["leaf_id"] for hold in self.project(repair=entries)["holds"]
                      if hold["reason"] == "repair_contradictory"}
            self.answers.update((text, leaf in leaves) for leaf, text in batch.items())
        return States(state for state, text in zip(states, texts) if self.answers[text])

    def test_every_state_that_the_ledger_prints_is_believed(self) -> None:
        self.assertEqual({state["episode"]["last_line"].split("|")[1].split()[0]
                          for state in self.written.values()},
                         {"opened", "classified", "reserved", "dispatched", "cancelled", "outcome",
                          "closed", "finalized"})
        self.assertEqual({state["next_action"] for state in self.written.values()},
                         {"classify", "reserve-local", "reserve-escalated", "close", "cancel", "stop",
                          "outcome", "red-checkpoint", "recheck", "dispatched-pending", "finalize", "open"})
        self.assertEqual(self.doubted(list(self.written.values()))[:3], [])

    def test_every_other_pair_of_a_last_line_and_an_action_is_a_stop(self) -> None:
        actions_of_ledger = {state["next_action"] for state in self.written.values()} | {"none"}
        lines = {canonical(state["episode"]): state for state in self.written.values()}
        details = {None, "resolved-outside", "recheck-done", "local", "provider-stopped", "hard-stop"}
        invented = []
        for state, action, detail in itertools.product(lines.values(), sorted(actions_of_ledger),
                                                       sorted(details, key=str)):
            changed = {**state, "next_action": action, "detail": detail, "next_attempt_id": None}
            # The state of the plan decides between the two, and both start nothing.
            same = {**changed, "next_action": "open" if action == "none" else action}
            if canonical(same) not in self.written:
                invented.append(changed)
        self.assertGreater(len(invented), 1000)
        doubted = self.doubted(invented)
        self.assertEqual([state for state in invented if state not in doubted][:3], [])

    @staticmethod
    def seen(state: Json) -> tuple[str, str | None, str, tuple[int, int]]:
        """Return the action, the detail, the form of the last line and the used slots."""
        episode = state["episode"]
        used = [episode["slots"][name]["used"] for name in SLOT_NAMES]
        return state["next_action"], state["detail"], ledger_form(episode["last_line"]), (used[0], used[1])

    @staticmethod
    def state(action: str, detail: str | None, form: str, used: tuple[int, int]) -> Json:
        number = ".A1" if form.split()[0] in ("reserved", "dispatched", "cancelled", "outcome") else ""
        line = re.sub(r"(?<=sha256:)0", "0" * 64, form).replace("head 0", "head " + "0" * 40)
        return repair_status(action, f"{EPISODE}{number} | {line}", local=used[0], escalated=used[1],
                             detail=detail)

    def invented_forms(self, printed: set[str]) -> set[str]:
        """Return the forms of all lines that could be made of the words of the ledger."""
        ledger: Any = load_module(SCRIPTS / "repair-episode.py")
        words = {form.split(" | ")[2] for form in printed if form.startswith("closed")}
        codes = sorted({code for form in printed if " reasons " in form
                        for code in form.split(" reasons ")[1].split(",")} | {"hard-stop"})
        forms = {f"closed | {terminal} | {detail}" for terminal in (*ledger.TERMINALS, "unheard-of")
                 for detail in (*words, "worker-blocked-other", "detail")}
        forms |= {f"outcome {name} | review {review} | source {source} | progress {progress}"
                  " | record sha256:0"
                  for name in ledger.OUTCOMES for review in ("none", "#1")
                  for source in ("review", "unchanged-tree", "none")
                  for progress in ("resolved", "progress", "no-progress", "regression", "not-assessed")}
        # Whether reasons can stand together, and in which order, depends on each pair of them.
        reasons = [*codes, *map(",".join, itertools.permutations(codes, 2)), "none,none"]
        forms |= {f"classified | C1 record sha256:0 | review #1 | eligible {eligible} | reasons {why}"
                  for eligible, whys in (("yes", codes), ("no", reasons)) for why in whys}
        forms |= {f"finalized | head 0 | release {release} | composite {parent} | evidence sha256:0"
                  for release in ("ready", "composite-stop", "other") for parent in ("none", "T-02")}
        forms |= {"dispatched | repair", "dispatched | worker ", "cancelled | hard-stop", "opened | contract",
                  "opened | contract sha256:0", "reserved | slot third", "finished | detail"}
        return forms | printed

    def test_believed_states_are_exactly_the_printed_ones(self) -> None:
        printed = {self.seen(state) for state in written_states()}
        pairs: dict[str, set[tuple[str, str | None]]] = {}
        for action, detail, form, _ in printed:
            pairs.setdefault(form.split()[0], set()).add((action, detail))
        everywhere = {(action, None) for action, *_ in printed} | {
            ("close", "detail"), ("close", "worker-blocked-other"), ("none", "detail")}
        candidates = {(action, detail, form, used)
                      for form in self.invented_forms({form for _, _, form, _ in printed})
                      for action, detail in pairs.get(form.split()[0], set()) | everywhere
                      for used in itertools.product((0, 1), repeat=2)}
        self.assertEqual(printed - candidates, set())
        order = sorted(candidates, key=str)
        states = [self.state(*candidate) for candidate in order]
        doubted = self.doubted(states)
        believed = {seen for seen, state in zip(order, states) if state not in doubted}
        self.assertEqual(sorted(believed - printed, key=str)[:5], [], "believed but never printed")
        self.assertEqual(sorted(printed - believed, key=str)[:5], [], "printed but not believed")

    def test_shortened_line_that_the_ledger_never_prints_is_a_stop(self) -> None:
        for status in (repair_status("none", f"{EPISODE} | closed | accepted | detail", local=1),
                       repair_status("none", f"{EPISODE} | closed | resolved-outside | detail", local=1),
                       repair_status("classify", f"{EPISODE} | opened | contract")):
            with self.subTest(status["episode"]["last_line"]):
                result = self.project(repair=[leaf_repair(status, CLASSIFICATION)])
                self.assertEqual(reasons(result), ["repair_contradictory", "repair_stopped"])
                self.assertEqual(self.repair(result)["decision"], "stop")

    def test_names_and_numbers_inside_a_line_have_the_form_of_the_ledger(self) -> None:
        head = (f"{EPISODE} | finalized | head {'a' * 64} | release ready | composite T-02b-fix-one-2"
                f" | evidence sha256:{'0' * 64}")
        full = next(state["episode"]["last_line"].removeprefix("- ") for state in self.written.values()
                    if "| opened |" in state["episode"]["last_line"] and "file none" in canonical(state))
        reserved, classified = (state["episode"]["last_line"].removeprefix("- ")
                                for state in (RESERVED, CLASSIFIED))
        dispatched = f"{EPISODE}.A1 | dispatched | worker repair"
        opened = [repair_status("classify", full.replace(old, new)) for old, new in (
            ("review #1", "review #12"), ("branch topic", "branch feature/x-1"),
            ("prior none", "prior T-01.E1"), ("prior none", "prior T-01.E1,T-01.E2"),
            ("file none", f"file team@2 sha256:{'1' * 64}"))]
        good = [*opened, repair_status("classify", full),
                *(repair_status("stop", reserved.replace(old, new), local=1, detail="dispatch-unknown")
                  for old, new in (("session-default", "openai/x.1"), (".A1", ".A12"),
                                   ("effort none", "effort T-01.implementer.12"))),
                repair_status("open", head, local=1),
                repair_status("reserve-local", classified.replace("C1", "C10")),
                repair_status("recheck", dispatched.replace("repair", "a:B_1.2-3"), local=1)]
        bad = [*(repair_status("classify", full.replace(old, new)) for old, new in (
                   ("review #1", "review #0"), ("branch topic", "branch a b"), ("prior none", "prior T-01"),
                   ("prior none", "prior T-1.E1"), ("prior none", "prior T-01.E0"),
                   ("prior none", "prior T-01.E1,T-1.E2"), ("prior none", "prior T-01.E1,T-01.E0"),
                   ("file none", "file team@2"), ("bounded-local@1", "other@1"),
                   ("worktree sha256:", "worktree "), ("prior none", "prior none | more"),
                   (EPISODE, f"{EPISODE}.A1"))),
               *(repair_status("stop", reserved.replace(old, new), local=1, detail="dispatch-unknown")
                 for old, new in (("session-default", "other/x"), ("effort none", "effort some"),
                                  ("effort none", "effort T-01.validator.1"), (RECORD, "record none"),
                                  (f"{EPISODE}.A1", EPISODE))),
               repair_status("reserve-local", classified.replace("C1", "C0")),
               repair_status("recheck", dispatched.replace("repair", "a b"), local=1),
               *(repair_status("open", head.replace("a" * 64, digits), local=1)
                 for digits in ("a" * 63 + "x", "x" + "a" * 63, "A" * 64, "a" * 63, "a" * 65,
                                "a" * 39 + "x")),
               repair_status("recheck", dispatched + "\n", local=1),
               *(repair_status("recheck", dispatched, local=local, escalated=escalated)
                 for local, escalated in ((2, 0), (1, 2), (0, 11), (11, 0))),
               *({**CLASSIFIED, "episode": {**CLASSIFIED["episode"], "slots": slots(limit=limit)}}
                 for limit in (0, 2))]
        doubted = self.doubted([*good, *bad])
        self.assertEqual([self.seen(state) for state in good if state in doubted], [])
        self.assertEqual([self.seen(state) for state in bad if state not in doubted], [])

    def test_damaged_name_or_number_is_noticed_in_every_line(self) -> None:
        damages = (("sha256:0", "sha256:x"), ("sha256:", ""), ("head 0", "head x"), ("#1", "#0"),
                   ("#2", "#0"), ("C1 ", "C0 "), (" none", " nothing"), ("team@", "Team@"),
                   ("composite T-02", "composite T-2"), ("implementer.1", "implementer.0"),
                   ("T-01.impl", "T-1.impl"),
                   (f"{EPISODE}.A1 |", f"{EPISODE} |"), (f"{EPISODE} |", f"{EPISODE}.A1 |"))
        damaged = []
        for state in written_states():
            line = state["episode"]["last_line"]
            damaged += [{**state, "episode": {**state["episode"],
                                              "last_line": line[:at.start()] + new + line[at.end():]}}
                        for old, new in damages for at in re.finditer(re.escape(old), line)]
        self.assertGreater(len(damaged), 2000)
        doubted = self.doubted(damaged)
        self.assertEqual([self.seen(state) for state in damaged if state not in doubted][:3], [])


# What the view returns

class ResultTests(ResumeCase):
    def everything(self) -> Json:
        """Return documents in which every source has open work."""
        worker = record("uncertain", local_fields(obligations=[obligation("keep-evidence", "tester")]))
        check = record("verified-unapplied", local_fields("check", "validator"))
        effect = record("uncertain", provider_fields())
        return documents(
            checkpoint=supplied(ONE_PROVEN), journal=supplied([worker, check]),
            delivery=supplied(delivery(effect, effects=[EFFECT, OTHER_EFFECT])),
            repair=[leaf_repair(ONE_LEFT, CLASSIFICATION),
                    leaf_repair(repair_status("none", leaf="T-02"), leaf="T-02")],
            runtime=supplied(measurement()),
            requests=[request(effect, read_back=grant()), request(check, submit=None)])

    def test_result_has_the_recorded_shape(self) -> None:
        result = self.project()
        self.assertEqual(set(result), RESULT_FIELDS)
        self.assertEqual((result["schema_version"], result["kind"], result["project_id"],
                          result["task_id"], result["authorizes_retry"]),
                         (1, "recovery_resume", PROJECT, TASK, False))
        self.assertRegex(result["input_digest"], r"\A[0-9a-f]{64}\Z")
        for name in ("operations", "holds", "next_actions", "obligations", "verified_references"):
            self.assertEqual(result[name], [], name)

    def test_rows_have_the_recorded_shape(self) -> None:
        result = resume.project(self.everything())
        shapes = {
            "operations": {"operation_key", "identity", "type", "target", "external_reference",
                           "payload_digest", "state", "revision", "pending", "sources",
                           "verified_reference", "effect", "reason", "next_action"},
            "checkpoints": {"attempt_id", "event_id", "expected", "state", "next_action", "details",
                            "role", "phase", "leaf_id"},
            "repair": {"leaf_id", "episode_id", "slots", "remaining", "decision", "ledger_action",
                       "detail", "last_line", "unresolved_findings", "next_action"},
            "obligations": {"source", "operation_key", "role", "phase", "obligation_id", "set",
                            "reasons"},
            "next_actions": {"step", "action", "source", "subject", "role", "phase", "leaf_id"},
            "verified_references": {"operation_key", "role", "reference", "digest"}}
        for name, expected in shapes.items():
            with self.subTest(name):
                self.assertTrue(result[name])
                for row in result[name]:
                    self.assertEqual(set(row), expected)
        held = self.project(journal=missing())
        self.assertEqual(set(held["holds"][0]),
                         {"reason", "source", "role", "phase", "leaf_id", "subject"})

    def test_no_result_permits_an_effect(self) -> None:
        unapplied = record("verified-unapplied", provider_fields())
        permitted = documents(
            delivery=supplied(delivery(unapplied)), runtime=supplied(measurement()),
            requests=[request(unapplied, submit=grant("submit"))])
        cases = {"nothing open": documents(), "everything": self.everything(),
                 "valid submit grant": permitted,
                 "nothing readable": documents(**{name: missing() for name in (
                     "checkpoint", "delivery", "journal", "coverage", "runtime")}, repair=[])}
        for name, given in cases.items():
            with self.subTest(name):
                result = resume.project(given)
                self.assertIs(result["authorizes_retry"], False)
                text = canonical(result)
                for word in ("submission_allowed", "read_back_allowed", "retry_allowed",
                             "await-or-recreate"):
                    self.assertNotIn(word, text)
        row, = resume.project(permitted)["operations"]
        self.assertEqual((row["reason"], row["next_action"]), ("retry_authorized", "submit"))

    def test_equal_documents_give_the_equal_result_in_any_list_order(self) -> None:
        given = self.everything()
        expected = resume.project(given)
        turned = copy.deepcopy(given)
        for name in ("repair", "requests"):
            turned[name].reverse()
        turned["checkpoint"] = supplied({**ONE_PROVEN, "events": ONE_PROVEN["events"][::-1]})
        turned["journal"] = supplied(given["journal"]["document"][::-1])
        turned = dict(reversed(turned.items()))
        self.assertEqual(resume.project(turned), expected)
        self.assertEqual(resume.project(given), expected)

    def test_reasons_do_not_depend_on_the_order_of_contradictions(self) -> None:
        versions = [record(state, local_fields()) for state in ("prepared", "uncertain", "applied")]
        foreign = record("prepared", local_fields(identity={"task_id": "another-task"}))
        rows = [*versions, foreign, {"schema_version": 2}, "text"]
        entries = [leaf_repair(status, CLASSIFICATION) for status in (ONE_LEFT, EXHAUSTED, DISPATCHED)]
        results = {canonical(self.project(journal=supplied(list(order)), repair=list(repairs)))
                   for order in itertools.permutations(rows, len(rows))
                   if order[0] != foreign and order[-1] == "text"
                   for repairs in (entries, entries[::-1])}
        self.assertEqual(len(results), 1)

    def test_input_digest_covers_every_document(self) -> None:
        worker = record("prepared", local_fields())
        changed = {
            "checkpoint": supplied(TWO_ROLES), "delivery": supplied({**IDLE, "root": "/work/other"}),
            "journal": supplied([worker]), "repair": [leaf_repair(ONE_LEFT, CLASSIFICATION)],
            "coverage": missing(), "runtime": supplied(measurement()),
            "requests": [request(worker)], "task_id": "another-task", "project_id": "another-project"}
        found = [self.project()["input_digest"]]
        found += [self.project(**{name: value})["input_digest"] for name, value in changed.items()]
        found.append(self.project(journal={**supplied([]), "digest": "0" * 64})["input_digest"])
        self.assertEqual(len(set(found)), len(changed) + 2)

    def test_result_shares_no_part_with_the_documents(self) -> None:
        given = self.everything()
        before = copy.deepcopy(given)

        def spoil(value: Any) -> None:
            for item in list(value.values() if isinstance(value, dict) else value):
                if isinstance(item, (dict, list)):
                    spoil(item)
            value.clear()

        spoil(resume.project(given))
        self.assertEqual(given, before)

    def test_result_shares_no_part_with_itself(self) -> None:
        seen: set[int] = set()

        def visit(value: Any) -> None:
            if isinstance(value, (dict, list)):
                self.assertNotIn(id(value), seen)
                seen.add(id(value))
                for item in value.values() if isinstance(value, dict) else value:
                    visit(item)

        result = resume.project(self.everything())
        visit(result)


class ArgumentTests(ResumeCase):
    def refused(self, given: Any, message: str | None = None) -> None:
        with self.assertRaises(ValueError) as raised:
            resume.project(given)
        self.assertNotIn("secret", str(raised.exception))
        if message is not None:
            self.assertEqual(str(raised.exception), message)

    def test_other_outer_form_is_refused(self) -> None:
        good = documents()
        broken = [{name: good[name] for name in good if name != absent} for absent in good]
        broken += [{**good, "further": 1}, {**good, "kind": "secret"}, {**good, "schema_version": True},
                   {**good, "schema_version": 1.0}, {**good, "schema_version": "1"},
                   {**good, "project_id": ""}, {**good, "task_id": 7}, {**good, "repair": {}},
                   {**good, "requests": None}, None, [], "secret", 1]
        for number, given in enumerate(broken):
            with self.subTest(number):
                self.refused(given)
        self.refused({**good, "schema_version": 2, "further": 1}, "unsupported-version")

    def test_document_without_its_digest_or_reason_is_refused(self) -> None:
        envelopes = [None, [], "secret", {}, {"document": []}, missing(""), missing(" "),
                     {**missing(), "digest": "0" * 64}, {**supplied([]), "digest": None},
                     {**supplied([]), "reason": "secret"}, {**missing(), "reason": None},
                     {**supplied([]), "further": 1}]
        for name in ("checkpoint", "delivery", "journal", "coverage", "runtime"):
            for number, envelope in enumerate(envelopes):
                with self.subTest(name, number=number):
                    self.refused(documents(**{name: envelope}))
        for number, envelope in enumerate(envelopes):
            for name in ("status", "classification"):
                with self.subTest(name, number=number):
                    self.refused(documents(repair=[{**leaf_repair(), name: envelope}]))
        for entry in (None, [], {}, {**leaf_repair(), "leaf_id": []}, {**leaf_repair(), "further": 1}):
            self.refused(documents(repair=[entry]))

    def test_value_that_is_no_json_data_is_refused_wherever_it_is(self) -> None:
        deep: Any = []
        for _ in range(100_000):
            deep = [deep]
        endless: list[Any] = []
        endless.append(endless)
        values = {"set": {"secret"}, "tuple": ("secret",), "bytes": b"secret", "object": object(),
                  "generator": (item for item in ()), "not a number": float("nan"),
                  "infinite": float("inf"), "surrogate": "secret\ud800", "deep": deep,
                  "endless": endless, "huge": 10 ** 5000, "key": {1: "secret"},
                  "mixed keys": {1: 1, "1": 2}, "surrogate key": {"\ud800": 1}}
        for name, value in values.items():
            for place in ("journal", "delivery", "requests", "repair", "project_id"):
                with self.subTest(name, place=place):
                    envelope = {"document": [value], "digest": "0" * 64, "reason": None}
                    self.refused(documents(**{place: envelope if place in ("journal", "delivery")
                                              else value if place == "project_id" else [value]}))
            self.refused(value)

    def test_part_that_is_shared_too_often_is_refused_at_once(self) -> None:
        shared: Any = []
        for _ in range(21):
            shared = [shared, shared]
        self.refused(documents(requests=[shared]))

    def test_any_json_value_as_a_document_is_held_and_raises_nothing(self) -> None:
        values: list[Any] = [False, True, 0, -1, 1.5, 10 ** 400, "", "text", [], {}, [[]], [{}], [None],
                             {"schema_version": 1}, {"schema_version": []}, {"events": {}}]
        for name in ("checkpoint", "delivery", "coverage", "runtime"):
            for value in values:
                with self.subTest(name, value=str(value)[:20]):
                    result = self.project(**{name: supplied(value)})
                    self.assertEqual(reasons(result), [f"{name}_refused"])
        for value in values:
            with self.subTest("journal", value=str(value)[:20]):
                if not isinstance(value, list):
                    self.assertEqual(reasons(self.project(journal=supplied(value))), ["journal_refused"])
                self.assertEqual(reasons(self.project(journal=supplied([value]))), ["record_refused"])
                self.assertEqual(reasons(self.project(requests=[value])), ["request_refused"])
                self.assertEqual(reasons(self.project(repair=[leaf_repair(value)])), ["repair_refused"])
                self.assertEqual(reasons(self.project(repair=[leaf_repair(ONE_LEFT, value)])),
                                 ["classification_refused"])

    def test_damage_to_any_part_of_a_document_never_opens_the_way(self) -> None:
        """Put a wrong value at each place of each document. Nothing may fail or be permitted."""
        whole = {"checkpoint": ONE_PROVEN, "delivery": delivery(record("uncertain", provider_fields()),
                                                                effects=[EFFECT]),
                 "runtime": measurement("changed")}

        def damaged(value: Any) -> Iterator[Any]:
            for wrong in ([], {}, None, True, -1, "x"):
                if canonical(wrong) != canonical(value):
                    yield wrong
            for name in value if isinstance(value, dict) else range(len(value)) if isinstance(
                    value, list) else ():
                for part in damaged(value[name]):
                    changed = copy.copy(value)
                    changed[name] = part
                    yield changed

        for name, document in whole.items():
            for changed in damaged(document):
                if changed is not None:
                    self.assertIs(self.project(**{name: supplied(changed)})["authorizes_retry"], False)
        for changed in damaged(ONE_LEFT):
            if changed is not None:
                result = self.project(repair=[leaf_repair(changed, CLASSIFICATION)])
                self.assertTrue(all(row["remaining"] <= 1 for row in result["repair"]))


class SourceDocumentTests(ResumeCase):
    """A document that cannot be used never looks like nothing open."""

    def test_missing_document_is_a_hold_with_its_reason_shown(self) -> None:
        for name in ("checkpoint", "delivery", "journal"):
            for reason in ("not_supplied", "unreadable"):
                with self.subTest(name, reason=reason):
                    result = self.project(**{name: missing(reason)})
                    self.assertEqual(result["sources"][name], {"digest": None, "reason": reason})
                    hold = self.hold(result, f"{name}_missing")
                    self.assertEqual((hold["source"], hold["role"]),
                                     (name, "provider" if name == "delivery" else None))

    def test_optional_document_is_a_hold_unless_it_was_not_supplied(self) -> None:
        self.assertEqual(self.project()["sources"]["coverage"],
                         {"digest": None, "reason": "not_supplied"})
        for name in ("coverage", "runtime"):
            result = self.project(**{name: missing("failed")})
            self.assertEqual(reasons(result), [f"{name}_missing"])
            self.assertIsNone(result[name])

    def test_document_with_another_digest_is_damaged_and_not_used(self) -> None:
        worker = record("prepared", local_fields())
        for name, document in (("checkpoint", TWO_ROLES), ("delivery", delivery(effects=[EFFECT])),
                               ("journal", [worker]), ("runtime", measurement("changed"))):
            for wrong in ("0" * 64, "x", "sha256:" + digest(document), digest(document).upper()):
                with self.subTest(name, digest=wrong[:8]):
                    result = self.project(**{name: {**supplied(document), "digest": wrong}})
                    self.assertEqual(reasons(result), [f"{name}_damaged"])
                    self.assertEqual((result["operations"], result["next_actions"]), ([], []))
        entry = {**leaf_repair(), "status": {**supplied(ONE_LEFT), "digest": "0" * 64}}
        result = self.project(repair=[entry])
        self.assertEqual((reasons(result), result["repair"]), (["repair_damaged"], []))

    def test_other_version_of_a_document_is_named(self) -> None:
        for name, document in (("checkpoint", QUIET), ("delivery", IDLE), ("runtime", measurement())):
            with self.subTest(name):
                later = {**document, "schema_version": 2, "further": 1}
                self.assertEqual(reasons(self.project(**{name: supplied(later)})),
                                 [f"{name}_unsupported_version"])
        later = {**NO_REPAIR, "schema_version": 2}
        self.assertEqual(reasons(self.project(repair=[leaf_repair(later)])),
                         ["repair_unsupported_version"])

    def test_hold_for_a_missing_delivery_stops_only_provider_work(self) -> None:
        result = self.project(delivery=missing(), checkpoint=supplied(PROPOSED))
        self.assertEqual(actions(result), [("work", "render-and-apply")])
        for name in ("journal", "runtime"):
            result = self.project(**{name: missing()}, checkpoint=supplied(PROPOSED))
            self.assertEqual(actions(result), [], name)

    def test_unusable_delivery_stops_more_than_a_missing_one(self) -> None:
        """It may hold a refused record or a spent slot that nobody can read now."""
        damaged = {**supplied(IDLE), "digest": "0" * 64}
        for document in (damaged, supplied({**IDLE, "schema_version": 2}), supplied({"schema_version": 1})):
            result = self.project(delivery=document, checkpoint=supplied(PROPOSED))
            self.assertEqual(len(result["holds"]), 1)
            self.assertIsNone(result["holds"][0]["role"])
            self.assertEqual(result["next_actions"], [])

    def test_document_that_is_lost_or_damaged_never_makes_the_result_freer(self) -> None:
        spent = {"repair_budget": known(slots(local=1))}
        idle = record("verified-unapplied", local_fields(role="tester", **spent))
        whole = documents(checkpoint=supplied(PROPOSED), journal=supplied([idle]),
                          delivery=supplied(delivery(record("applied", provider_fields(**spent)))),
                          runtime=supplied(measurement()), repair=[leaf_repair(ONE_LEFT, CLASSIFICATION)])

        def startable(result: Json) -> set[str]:
            return {canonical(row) for row in result["next_actions"]
                    if row["action"] in ("submit", "render-and-apply", "reserve-escalated")}

        before = resume.project(whole)
        self.assertEqual((reasons(before), len(startable(before))), ([], 3))
        for name in ("checkpoint", "delivery", "journal", "runtime", "status", "classification"):
            holder = whole if name in whole else whole["repair"][0]
            for changed in (missing(), {**holder[name], "digest": "0" * 64},
                            supplied({**holder[name]["document"], "schema_version": 2}
                                     if name != "journal" else [*holder[name]["document"], {}])):
                with self.subTest(name, reason=changed["reason"], digest=changed["digest"]):
                    given = ({**whole, name: changed} if name in whole
                             else {**whole, "repair": [{**holder, name: changed}]})
                    after = resume.project(given)
                    self.assertIn(name if name in whole else "repair",
                                  {hold["source"] for hold in after["holds"]})
                    self.assertLessEqual(startable(after), startable(before))

    def test_delivery_that_does_not_name_its_pending_effects_is_refused(self) -> None:
        unnamed = {name: value for name, value in IDLE.items() if name != "pending_provider_effects"}
        self.assertEqual(reasons(self.project(delivery=supplied(unnamed))), ["delivery_refused"])

    def test_abandoned_delivery_is_a_hold(self) -> None:
        self.assertEqual(self.hold(self.project(delivery=supplied({**IDLE, "abandonment": {}})),
                                   "delivery_abandoned")["role"], "provider")

    def test_unknown_stage_of_the_delivery_is_a_hold(self) -> None:
        sent = record("uncertain", provider_fields())
        for stage in ("later", "Integration"):
            result = self.project(delivery=supplied(delivery(sent, effects=[EFFECT], stage=stage)),
                                  checkpoint=supplied(PROPOSED))
            hold = self.hold(result, "delivery_stage_unknown")
            self.assertEqual((hold["source"], hold["role"], hold["subject"]), ("delivery", None, stage))
            self.assertEqual([row["step"] for row in result["next_actions"]], ["read_back"])
        for stage in load_module(SCRIPTS / "delivery_state.py").STAGES:  # type: ignore[union-attr]
            self.assertEqual(reasons(self.project(delivery=supplied({**IDLE, "stage": stage}))), [])

    def test_stage_of_the_delivery_is_shown(self) -> None:
        self.assertEqual(self.project()["delivery"], {"stage": "integration", "open_intent": False})
        result = self.project(delivery=supplied({**IDLE, "intent": STAGE_INTENT}))
        self.assertEqual(result["delivery"], {"stage": "integration", "open_intent": True})
        self.assertIsNone(self.project(delivery=missing())["delivery"])


class OperationTests(ResumeCase):
    def test_stop_after_preparation_returns_the_last_reference_and_every_obligation(self) -> None:
        owed = [obligation("keep-evidence", "implementer"), obligation("review-change", "reviewer"),
                obligation("keep-evidence", "reviewer")]
        for kind, role in (("worker", "implementer"), ("check", "validator"), ("provider", "provider")):
            with self.subTest(kind):
                if kind == "provider":
                    saved = record("prepared", provider_fields(obligations=owed))
                    given = {"delivery": supplied(delivery(saved, effects=[EFFECT]))}
                else:
                    saved = record("prepared", local_fields(kind, role, obligations=owed))
                    given = {"journal": supplied([saved])}
                result = self.project(**given)
                self.assertEqual(result["verified_references"], [
                    {"operation_key": key_of(saved), "role": role, "reference": "artifacts/1",
                     "digest": digest("artifact")}])
                self.assertCountEqual(
                    [(row["source"], row["operation_key"], row["obligation_id"], row["role"])
                     for row in result["obligations"]],
                    [("operation", key_of(saved), row["obligation_id"], row["role"]) for row in owed])
                row = self.row(result, saved)
                self.assertEqual((row["identity"], row["type"], row["state"], row["pending"],
                                  row["verified_reference"]),
                                 (saved["identity"], kind, "prepared", True, saved["artifact"]))

    def test_newest_reference_comes_first_and_an_unknown_one_stays_unknown(self) -> None:
        def saved(number: str, time: str, **changes: Any) -> Json:
            artifact = known({"reference": f"artifacts/{number}", "digest": digest(number)})
            return record("prepared", local_fields(identity={"attempt_id": number},
                                                   **{"artifact": artifact, "prepared_at": time,
                                                      **changes}))

        rows = [saved("whole", "2026-01-31T10:10:00Z"), saved("half", "2026-01-31T10:10:00.5Z"),
                saved("late", "2026-01-31T10:10:01Z"), saved("early", "2026-01-31T10:09:59.9Z"),
                saved("none", "2026-01-31T10:12:00Z", artifact=unknown("not produced"))]
        for order in (rows, rows[::-1]):
            result = self.project(journal=supplied(order))
            self.assertEqual([row["reference"] for row in result["verified_references"]],
                             ["artifacts/late", "artifacts/half", "artifacts/whole", "artifacts/early"])
        self.assertEqual(self.row(result, rows[-1])["verified_reference"], unknown("not produced"))

    def test_proof_for_one_role_leaves_the_equal_numbers_of_the_other_pending(self) -> None:
        proven = record("applied", local_fields(role="implementer"))
        pending = record("uncertain", local_fields(role="validator"))
        result = self.project(journal=supplied([proven, pending]))
        self.assertEqual(len(result["operations"]), 2)
        self.assertEqual((self.row(result, proven)["pending"], self.row(result, proven)["reason"]),
                         (False, None))
        row = self.row(result, pending)
        self.assertEqual((row["pending"], row["reason"], row["next_action"]),
                         (True, "effect_unknown", "read_back"))
        self.assertEqual([(row["action"], row["role"], row["subject"])
                          for row in result["next_actions"]],
                         [("read_back", "validator", key_of(pending))])

    def test_proof_for_any_other_identity_leaves_the_operation_pending(self) -> None:
        pending = record("uncertain", local_fields())
        others = {"task_id": "another-task", "project_id": "another-project",
                  "assignment_id": "assignment-2", "role": "validator", "attempt_id": "2",
                  "operation_id": "2"}
        for name, value in others.items():
            with self.subTest(name):
                proven = record("applied", local_fields(identity={name: value}))
                result = self.project(journal=supplied([proven, pending]))
                self.assertTrue(self.row(result, pending)["pending"])
                self.assertIn(("read_back", "read_back"), actions(result))

    def test_identities_that_look_alike_stay_apart(self) -> None:
        pairs = [({"attempt_id": "1.1", "operation_id": "1"}, {"attempt_id": "1", "operation_id": "1.1"}),
                 ({"attempt_id": "1|1", "operation_id": "1"}, {"attempt_id": "1", "operation_id": "1|1"}),
                 ({"role": "r\u00e9viseur"}, {"role": "re\u0301viseur"}),
                 ({"attempt_id": "1"}, {"attempt_id": "01"}), ({"attempt_id": "1"}, {"attempt_id": "1 "}),
                 ({"role": "Tester"}, {"role": "tester"})]
        for one, other in pairs:
            with self.subTest(str((one, other))):
                proven = record("applied", local_fields(identity=one))
                pending = record("prepared", local_fields(identity=other))
                result = self.project(journal=supplied([proven, pending]))
                self.assertEqual((self.row(result, proven)["pending"],
                                  self.row(result, pending)["pending"]), (False, True))
                self.assertEqual(reasons(result), [])

    def test_settled_merge_leaves_no_effect_and_exactly_one_repair(self) -> None:
        budget = known(slots(local=1))
        merged = record("applied", provider_fields(repair_budget=budget))
        result = self.project(delivery=supplied(delivery(merged)),
                              repair=[leaf_repair(ONE_LEFT, CLASSIFICATION)])
        self.assertEqual([row["pending"] for row in result["operations"]], [False])
        self.assertEqual((self.repair(result)["remaining"], self.repair(result)["slots"]),
                         (1, slots(local=1)))
        self.assertEqual((actions(result), reasons(result)), ([("work", "reserve-escalated")], []))

    def test_pending_merge_with_one_repair_left_is_read_back_first(self) -> None:
        sent = record("uncertain", provider_fields(repair_budget=known(slots(local=1))))
        result = self.project(delivery=supplied(delivery(sent, effects=[EFFECT])),
                              repair=[leaf_repair(ONE_LEFT, CLASSIFICATION)])
        self.assertEqual(actions(result), [("read_back", "obtain_read_back_grant"),
                                           ("work", "reserve-escalated")])
        self.assertEqual((len(result["operations"]), self.repair(result)["remaining"]), (1, 1))

    def test_records_of_all_three_types_are_read_and_an_unknown_version_is_held(self) -> None:
        rows = [record("prepared", local_fields("worker")),
                record("prepared", local_fields("check", "validator"))]
        effect = record("prepared", provider_fields())
        later = {**record("prepared", local_fields(role="tester")), "schema_version": 2, "further": 1}
        result = self.project(journal=supplied([*rows, later]),
                              delivery=supplied(delivery(effect, effects=[EFFECT])))
        self.assertEqual(sorted(row["type"] for row in result["operations"]),
                         ["check", "provider", "worker"])
        hold = self.hold(result, "record_unsupported_version")
        self.assertEqual((hold["source"], hold["subject"]), ("journal", key_of(later)))
        saved = {**delivery(), "recovery_operations": {key_of(effect): {**effect, "schema_version": 2}},
                 "pending_provider_effects": {provider_key(EFFECT): EFFECT}}
        result = self.project(delivery=supplied(saved))
        self.assertEqual(self.hold(result, "record_unsupported_version")["source"], "delivery")
        self.assertEqual([(row["state"], row["pending"]) for row in result["operations"]],
                         [("unrecorded", True)])

    def test_record_that_the_validator_refuses_is_held(self) -> None:
        good = record("applied", local_fields())
        for broken in ({**good, "evidence": None}, {**good, "further": 1}, {**good, "kind": "other"},
                       {**good, "observed_effect": unknown()}, None, 1, "text", []):
            with self.subTest(str(broken)[:30]):
                result = self.project(journal=supplied([broken]))
                self.assertEqual((reasons(result), result["operations"]), (["record_refused"], []))
                self.assertRegex(self.hold(result, "record_refused")["subject"], r"\A[0-9a-f]{64}\Z")

    def test_record_of_another_task_project_or_delivery_is_held(self) -> None:
        for change in ({"task_id": "another-task"}, {"project_id": "another-project"}):
            foreign = record("applied", local_fields(identity=change))
            result = self.project(journal=supplied([foreign]))
            self.assertEqual((reasons(result), result["operations"]), (["record_mismatch"], []))
            self.assertEqual(self.hold(result, "record_mismatch")["subject"], key_of(foreign))
        prepared = provider_fields()
        prepared["identity"]["assignment_id"] = "another-delivery"
        result = self.project(delivery=supplied(delivery(record("applied", prepared))))
        self.assertEqual((reasons(result), result["operations"]), (["record_mismatch"], []))

    def test_record_under_the_key_of_another_one_is_held(self) -> None:
        merged = record("applied", provider_fields())
        saved = {**delivery(), "recovery_operations": {"0" * 64: merged}}
        result = self.project(delivery=supplied(saved))
        self.assertEqual((reasons(result), result["operations"]), (["record_key_mismatch"], []))

    def test_record_in_the_wrong_place_is_held_and_still_shown(self) -> None:
        sent = record("uncertain", provider_fields())
        result = self.project(journal=supplied([sent]))
        self.assertEqual(self.hold(result, "record_misplaced")["source"], "journal")
        self.assertTrue(self.row(result, sent)["pending"])
        prepared = local_fields(identity={"assignment_id": DELIVERY_KEY})
        worker = record("uncertain", prepared)
        result = self.project(delivery=supplied(delivery(worker)))
        self.assertEqual(self.hold(result, "record_misplaced")["source"], "delivery")
        disguised = record("uncertain", local_fields(role="provider"))
        self.assertIn("record_misplaced", reasons(self.project(journal=supplied([disguised]))))

    def test_sources_that_disagree_about_one_operation_leave_it_open(self) -> None:
        sent, merged = record("uncertain", provider_fields()), record("applied", provider_fields())
        for one, other, effects in ((merged, sent, []), (sent, merged, [EFFECT])):
            result = self.project(journal=supplied([other]),
                                  delivery=supplied(delivery(one, effects=effects)))
            row = self.row(result, sent)
            self.assertEqual((row["state"], row["pending"], row["sources"]),
                             ("uncertain", True, ["delivery", "journal"]))
            found = [hold for hold in result["holds"] if hold["reason"] == "sources_disagree"
                     and hold["source"] == "operations"]
            self.assertEqual([hold["subject"] for hold in found], [key_of(sent)])

    def test_most_careful_state_and_every_obligation_of_a_disputed_operation_count(self) -> None:
        states = ("uncertain", "prepared", "verified-unapplied", "applied")
        for first, second in itertools.combinations(states, 2):
            for turn in (1, -1):
                rows = [record(first, local_fields(obligations=[obligation("one", "tester")])),
                        record(second, local_fields(obligations=[obligation("two", "tester")]))][::turn]
                with self.subTest(f"{first} {second} {turn}"):
                    result = self.project(journal=supplied(rows))
                    self.assertEqual(self.row(result, rows[0])["state"], first)
                    self.assertEqual(reasons(result), ["sources_disagree"])
                    self.assertEqual([row["obligation_id"] for row in result["obligations"]],
                                     ["one", "two"])

    def test_equal_copies_of_a_record_are_one_operation(self) -> None:
        saved = record("uncertain", local_fields())
        result = self.project(journal=supplied([saved, copy.deepcopy(saved)]))
        self.assertEqual((len(result["operations"]), reasons(result)), (1, []))


class EffectTests(ResumeCase):
    """Pending effects of the delivery beside its recovery records."""

    def test_effect_without_a_record_is_an_open_operation(self) -> None:
        plain = {name: value for name, value in delivery(effects=[EFFECT]).items()
                 if name != "recovery_operations"}
        row, = (result := self.project(delivery=supplied(plain)))["operations"]
        self.assertEqual((row["operation_key"], row["payload_digest"], row["effect"], row["state"],
                          row["pending"], row["reason"], row["next_action"]),
                         (None, provider_key(EFFECT), EFFECT, "unrecorded", True,
                          "effect_without_record", "read_back"))
        self.assertEqual((actions(result), reasons(result)), ([("read_back", "read_back")], []))

    def test_every_one_of_several_effects_is_shown_and_none_is_chosen(self) -> None:
        sent = record("uncertain", provider_fields())
        result = self.project(delivery=supplied(delivery(sent, effects=[EFFECT, OTHER_EFFECT])))
        self.assertEqual(sorted(row["payload_digest"] for row in result["operations"]),
                         sorted(map(provider_key, (EFFECT, OTHER_EFFECT))))
        self.assertTrue(all(row["pending"] for row in result["operations"]))
        self.assertEqual(self.hold(result, "effects_ambiguous")["role"], "provider")
        self.assertEqual(len(result["next_actions"]), 2)

    def test_open_record_without_its_effect_is_a_contradiction(self) -> None:
        sent = record("uncertain", provider_fields())
        for effects in ([], [OTHER_EFFECT]):
            result = self.project(delivery=supplied(delivery(sent, effects=effects)))
            self.assertIn(key_of(sent), [hold["subject"] for hold in result["holds"]
                                         if hold["reason"] == "sources_disagree"])
            self.assertTrue(self.row(result, sent)["pending"])

    def test_settled_record_does_not_close_an_effect_that_is_still_pending(self) -> None:
        for state in ("applied", "verified-unapplied"):
            with self.subTest(state):
                settled = record(state, provider_fields())
                result = self.project(delivery=supplied(delivery(settled, effects=[EFFECT])))
                self.assertEqual([row["state"] for row in result["operations"] if row["pending"]],
                                 ["unrecorded"])
                self.assertEqual(self.hold(result, "sources_disagree")["subject"], provider_key(EFFECT))

    def test_effect_that_is_unreadable_or_has_another_key_is_held_and_shown(self) -> None:
        for effects in ({"0" * 64: EFFECT}, {provider_key(EFFECT): {**EFFECT, "number": 9}},
                        {"0" * 64: None}, {"0" * 64: "text"},
                        {provider_key([]): []}):
            with self.subTest(str(effects)[:80]):
                result = self.project(delivery=supplied({**IDLE, "pending_provider_effects": effects}))
                self.assertEqual(reasons(result), ["effect_refused"])
                self.assertEqual([row["pending"] for row in result["operations"]], [True])

    def test_effect_with_text_outside_ascii_keeps_the_key_of_the_delivery(self) -> None:
        effect = {**EFFECT, "branch": "feature/\u00fcbung"}
        result = self.project(delivery=supplied(delivery(effects=[effect])))
        self.assertEqual(reasons(result), [])


class DecisionTests(ResumeCase):
    """Reason and next action come from the decision function."""

    def compared(self, result: Json, asked: Json) -> None:
        answer = recovery.decide(asked)
        row = self.row(result, asked["record"])
        self.assertEqual((row["reason"], row["next_action"]), (answer["reason"], answer["next_action"]))

    def test_supplied_facts_give_the_unchanged_answer(self) -> None:
        sent, unapplied = record("uncertain", provider_fields()), record("verified-unapplied",
                                                                         provider_fields())
        check, idle = record("uncertain", local_fields("check")), record("verified-unapplied",
                                                                        local_fields("check"))
        receipt = {"reference": "receipts/1", "digest": digest("receipt"), "state": "usable"}
        effects = {"delivery": supplied(delivery(sent, effects=[EFFECT]))}
        free = {"delivery": supplied(delivery(unapplied))}
        cases = [
            (request(sent, read_back=grant()), effects, "read_back"),
            (request(sent), effects, "obtain_read_back_grant"),
            (request(unapplied, submit=grant("submit")), free, "submit"),
            (request(unapplied, submit=grant("submit"), attempts=3), free, "owner_decision"),
            (request(unapplied), free, "obtain_submit_grant"),
            (request(check, launches=1, receipt=receipt), {"journal": supplied([check])}, "continue"),
            (request(check, launches=1), {"journal": supplied([check])}, "record_blocker"),
            (request(idle), {"journal": supplied([idle])}, "run_check"),
            (request(idle, launches=2), {"journal": supplied([idle])}, "record_blocker"),
            (request(idle, runtime=None), {"journal": supplied([idle])}, "restore_runtime")]
        for asked, sources, expected in cases:
            with self.subTest(expected, state=asked["record"]["state"]):
                result = self.project(**sources, requests=[asked])
                self.compared(result, asked)
                self.assertEqual([row["action"] for row in result["next_actions"]], [expected])
                self.assertEqual(reasons(result), [])

    def test_without_supplied_facts_no_permission_is_assumed(self) -> None:
        cases = [("uncertain", "provider", "effect_unknown", "obtain_read_back_grant"),
                 ("prepared", "worker", "effect_unknown", "read_back"),
                 ("uncertain", "check", "launch_uncertain", "record_blocker"),
                 ("verified-unapplied", "provider", "grant_missing", "obtain_submit_grant")]
        for state, kind, reason, action in cases:
            with self.subTest(f"{kind} {state}"):
                saved = record(state, provider_fields() if kind == "provider" else local_fields(kind))
                given = ({"delivery": supplied(delivery(saved, effects=[EFFECT] if state == "uncertain"
                                                        else []))}
                         if kind == "provider" else {"journal": supplied([saved])})
                result = self.project(**given, runtime=supplied(measurement()))
                row = self.row(result, saved)
                self.assertEqual((row["reason"], row["next_action"]), (reason, action))

    def test_unmeasured_or_changed_runtime_stops_an_operation_that_may_start_again(self) -> None:
        saved = record("verified-unapplied", local_fields())
        for runtime, reason in ((NOT_SUPPLIED, "runtime_unknown"),
                                (supplied(measurement("changed")), "runtime_changed"),
                                (supplied(measurement(pin_digest=digest("other"))), "runtime_changed"),
                                (supplied(measurement()), "retry_authorized")):
            result = self.project(journal=supplied([saved]), runtime=runtime)
            self.assertEqual(self.row(result, saved)["reason"], reason)

    def test_facts_that_contradict_the_sources_are_held_and_not_used(self) -> None:
        first = record("verified-unapplied", provider_fields(grant=saved_grant("grant-of-attempt-1")))
        second = record("verified-unapplied", provider_fields(
            2, lineage=key_of(first), prepared_at=LATER))
        submit = grant("submit")
        good = request(second, submit=submit, attempts=2, used_grant_ids=["grant-of-attempt-1"])
        sources = {"delivery": supplied(delivery(first, second)), "runtime": supplied(measurement())}
        self.assertEqual(reasons(self.project(**sources, requests=[good])), [])
        older = record("uncertain", provider_fields(2, lineage=key_of(first), prepared_at=LATER))
        wrong = {
            "fewer attempts": {**good, "counters": {**good["counters"], "attempts": 1}},
            "omitted grant": {**good, "used_grant_ids": []},
            "other record": {**good, "record": older},
            "other runtime": {**good, "runtime": measurement(release="release-2")}}
        for name, asked in wrong.items():
            with self.subTest(name):
                result = self.project(**sources, requests=[asked])
                self.assertEqual(self.hold(result, "request_disagrees")["subject"], key_of(second))
                self.assertEqual(self.row(result, second)["reason"], "grant_missing")
        result = self.project(**sources, requests=[good, {**good, "now": SETTLED}])
        self.assertEqual(reasons(result), ["request_disagrees"])
        self.assertEqual(self.row(result, second)["reason"], "grant_missing")

    def test_launches_that_the_caller_does_not_count_are_held(self) -> None:
        rows = [record("applied", local_fields("check", identity={"attempt_id": str(number)}))
                for number in (1, 2)]
        latest = record("verified-unapplied", local_fields("check", identity={"attempt_id": "3"},
                                                           prepared_at=LATER))
        sources = {"journal": supplied([*rows, latest]), "runtime": supplied(measurement())}
        result = self.project(**sources, requests=[request(latest, attempts=3, launches=1)])
        self.assertEqual(self.hold(result, "request_disagrees")["subject"], key_of(latest))
        self.assertEqual(self.row(result, latest)["reason"], "launch_limit")
        result = self.project(**sources, requests=[request(latest, attempts=3, launches=2)])
        self.assertEqual((reasons(result), self.row(result, latest)["reason"]), ([], "launch_limit"))

    def test_check_whose_earlier_launch_is_open_is_not_offered_again(self) -> None:
        latest = record("verified-unapplied", local_fields("check", identity={"attempt_id": "2"},
                                                           prepared_at=LATER))
        for state in ("prepared", "uncertain"):
            with self.subTest(state):
                earlier = record(state, local_fields("check"))
                result = self.project(journal=supplied([earlier, latest]),
                                      runtime=supplied(measurement()))
                self.assertEqual(self.hold(result, "attempts_disagree")["subject"], key_of(latest))
                self.assertNotIn(("check", "run_check"), actions(result))
                result = self.project(journal=supplied([earlier, latest]),
                                      requests=[request(latest, attempts=2)])
                self.assertIn("request_disagrees", reasons(result))

    def check_run(self, number: int, role: str = "validator", state: str = "applied", *, review: str = "1",
                  kind: str = "check", after: Json | None = None) -> Json:
        """Return an attempt as the journal saves it: numbered for one check of one review."""
        operation = digest({"check": "test", "review": f"reviews/{review}"})
        return record(state, local_fields(
            kind, role, identity={"assignment_id": f"assignment-{role}", "operation_id": operation,
                                  "attempt_id": f"{operation}.{number}"},
            review=known(f"reviews/{review}"), lineage=after and key_of(after),
            prepared_at=f"{PREPARED[:-1]}.{review}{number}Z"))

    def journal_of(self, *rows: Json, **changes: Any) -> Json:
        return self.project(journal=supplied(list(rows)), runtime=supplied(measurement()), **changes)

    def test_launches_of_one_check_count_across_roles_and_assignments(self) -> None:
        first = self.check_run(1)
        second = self.check_run(2, "reviewer", after=first)
        result = self.journal_of(first, second)
        self.assertEqual((reasons(result), actions(result)), ([], []))
        third = self.check_run(3, "arbiter", "verified-unapplied", after=second)
        result = self.journal_of(first, second, third)
        self.assertEqual((reasons(result), self.row(result, third)["reason"], actions(result)),
                         ([], "launch_limit", [("check", "record_blocker")]))
        for launches, expected in ((0, ["request_disagrees"]), (1, ["request_disagrees"]), (2, [])):
            asked = request(third, attempts=1, launches=launches)
            result = self.journal_of(first, second, third, requests=[asked])
            self.assertEqual((reasons(result), self.row(result, third)["reason"]),
                             (expected, "launch_limit"), launches)

    def test_attempt_of_another_role_replaces_or_blocks_the_earlier_one(self) -> None:
        idle = self.check_run(1, state="verified-unapplied")
        result = self.journal_of(idle, self.check_run(2, "reviewer", after=idle))
        self.assertEqual((reasons(result), actions(result), self.row(result, idle)["next_action"]),
                         ([], [], None))
        begun = self.check_run(1, state="uncertain")
        later = self.check_run(2, "reviewer", "verified-unapplied", after=begun)
        result = self.journal_of(begun, later)
        self.assertEqual(self.hold(result, "attempts_disagree")["subject"], key_of(later))
        self.assertNotIn(("check", "run_check"), actions(result))

    def test_lost_launch_of_a_check_is_held_whichever_role_started_the_others(self) -> None:
        first, third = self.check_run(1), self.check_run(3, "reviewer")
        for rows in ((first, third), (third,), (first, self.check_run(1, "arbiter"), third)):
            result = self.journal_of(*rows)
            self.assertEqual(self.hold(result, "attempt_missing")["subject"], key_of(third))

    def test_each_review_has_its_own_launches_of_a_check(self) -> None:
        first = self.check_run(1)
        second = self.check_run(2, "reviewer", after=first)
        fresh = self.check_run(1, "validator", "verified-unapplied", review="2", after=second)
        result = self.journal_of(first, second, fresh)
        self.assertEqual((reasons(result), self.row(result, fresh)["reason"]), ([], "receipt_missing"))
        result = self.journal_of(first, second, fresh, requests=[request(fresh, launches=0)])
        self.assertEqual(reasons(result), [])
        again = self.check_run(2, "reviewer", review="2", after=second)
        result = self.journal_of(first, second, fresh, again)
        self.assertEqual((reasons(result), actions(result)), ([], []))
        result = self.journal_of(first, fresh)
        self.assertEqual(self.hold(result, "attempt_missing")["subject"], key_of(fresh))

    def test_grant_counts_as_used_only_by_another_operation(self) -> None:
        def granted(number: int, name: str) -> Json:
            return record("uncertain", provider_fields(1, {**EFFECT, "number": number},
                                                       grant=saved_grant(name)))

        disagrees = ["request_disagrees"]
        for names, expected in ((("grant-1", "grant-2"), []), (("grant-1", "grant-1"), disagrees)):
            rows = [granted(number, name) for number, name in enumerate(names, 1)]
            for used, reason in ((["grant-2"], []), ([], disagrees)):
                asked = {**request(rows[0]), "used_grant_ids": used}
                found = reasons(self.project(delivery=supplied(delivery(*rows)), requests=[asked]))
                self.assertEqual([name for name in found if name == "request_disagrees"], expected or reason)

    def test_workers_keep_the_count_of_their_own_role_and_assignment(self) -> None:
        checks = [self.check_run(1), self.check_run(2, "reviewer")]
        workers = [self.check_run(number, role, kind="worker") for role in ("implementer", "tester")
                   for number in (1, 2)]
        result = self.journal_of(*checks, *workers)
        self.assertEqual((reasons(result), actions(result)), ([], []))
        lost = self.check_run(2, "auditor", kind="worker")
        result = self.journal_of(*checks, *workers, lost)
        self.assertEqual(self.hold(result, "attempt_missing")["subject"], key_of(lost))
        result = self.journal_of(self.check_run(1, kind="worker"), checks[1])
        self.assertEqual(self.hold(result, "attempt_missing")["subject"], key_of(checks[1]))

    def test_facts_without_a_saved_operation_are_held(self) -> None:
        unsaved = record("prepared", local_fields())
        result = self.project(requests=[request(unsaved)])
        self.assertEqual(self.hold(result, "request_unmatched")["subject"], key_of(unsaved))
        first = {**request(unsaved, attempts=0), "record": None}
        self.assertEqual(recovery.decide(first)["next_action"], "submit")
        self.assertEqual((reasons(self.project(requests=[first])), self.project()["next_actions"]),
                         (["request_refused"], []))

    def test_attempt_whose_named_predecessor_is_missing_is_held(self) -> None:
        for kind, state in itertools.product(("worker", "check"), ("uncertain", "applied")):
            lost = record(state, local_fields(kind, identity={"attempt_id": "first"}))
            later = record("verified-unapplied", local_fields(
                kind, identity={"attempt_id": "second"}, lineage=key_of(lost), prepared_at=LATER))
            sources = {"journal": supplied([later]), "runtime": supplied(measurement())}
            for requests in ([], [request(later)]):
                with self.subTest(kind, state=state, requests=len(requests)):
                    result = self.project(**sources, requests=requests)
                    hold = self.hold(result, "attempt_missing")
                    self.assertEqual((hold["source"], hold["role"], hold["subject"]),
                                     ("operations", None, key_of(later)))
                    self.assertEqual(actions(result), [])
            result = self.project(**{**sources, "journal": supplied([lost, later])})
            self.assertNotIn("attempt_missing", reasons(result))

    def test_attempt_with_a_higher_number_than_the_saved_attempts_is_held(self) -> None:
        def provider(number: int) -> Json:
            return record("verified-unapplied", provider_fields(
                number, prepared_at=LATER[:-2] + f"{number}Z"))

        def local(kind: str, number: int) -> Json:
            return record("verified-unapplied", local_fields(
                kind, identity={"attempt_id": f"T-01.implementer.{number}"},
                prepared_at=LATER[:-2] + f"{number}Z"))

        runtime = supplied(measurement())
        for numbers, lost in (((3,), True), ((2, 3), True), ((1, 3), True), ((1, 2), False), ((1,), False)):
            for kind in ("provider", "worker", "check"):
                with self.subTest(kind, numbers=numbers):
                    rows = [provider(number) if kind == "provider" else local(kind, number)
                            for number in numbers]
                    source = ({"delivery": supplied(delivery(*rows))} if kind == "provider"
                              else {"journal": supplied(rows)})
                    asked = request(rows[-1], attempts=len(rows),
                                    submit=grant("submit") if kind == "provider" else None)
                    result = self.project(**source, runtime=runtime, requests=[asked])
                    self.assertEqual([hold["subject"] for hold in result["holds"]
                                      if hold["reason"] == "attempt_missing"],
                                     [key_of(rows[-1])] if lost else [])
                    self.assertEqual(bool({"submit", "run_check"} & {row["action"] for row in
                                                                    result["next_actions"]}), not lost)
        fewer = request(provider(3), attempts=1, submit=grant("submit"))
        result = self.project(delivery=supplied(delivery(provider(3))), runtime=runtime, requests=[fewer])
        self.assertEqual(reasons(result), ["attempt_missing", "request_disagrees"])
        plain = record("applied", local_fields(identity={"attempt_id": "2"}))
        self.assertEqual(reasons(self.project(journal=supplied([plain]))), ["attempt_missing"])
        asked = request(provider(3), attempts=3, submit=grant("submit"))
        result = self.project(delivery=supplied(delivery(provider(3))), runtime=runtime, requests=[asked])
        self.assertEqual((reasons(result), result["operations"][0]["reason"]),
                         (["attempt_missing"], "attempt_limit"))

    def test_row_shows_whether_the_caller_supplied_its_facts(self) -> None:
        saved = record("verified-unapplied", local_fields())
        given = {"journal": supplied([saved]), "runtime": supplied(measurement())}
        self.assertEqual(self.row(self.project(**given), saved)["sources"], ["journal"])
        result = self.project(**given, requests=[request(saved)])
        self.assertEqual(self.row(result, saved)["sources"], ["journal", "requests"])
        refused = request(saved, runtime=measurement(release="release-2"))
        result = self.project(**given, requests=[refused])
        self.assertEqual(self.row(result, saved)["sources"], ["journal"])

    def test_submission_waits_for_the_saved_delay_of_the_provider(self) -> None:
        saved = record("verified-unapplied", provider_fields())
        asked = request(saved, submit=grant("submit"))
        moment = 1769855400  # the time of the request
        for value, waits in ((moment + 0.5, True), (moment, False), (moment - 60, False), ("soon", True),
                             (None, True), (True, True)):
            deadlines = {provider_key(EFFECT): value}
            result = self.project(delivery=supplied(delivery(saved, provider_retry_deadlines=deadlines)),
                                  runtime=supplied(measurement()), requests=[asked])
            with self.subTest(value=value):
                self.assertEqual((reasons(result), actions(result)),
                                 (["provider_retry_delayed"], []) if waits
                                 else ([], [("work", "submit")]))
        waiting = supplied(delivery(saved, provider_retry_deadlines={provider_key(EFFECT): moment + 0.4}))
        for now, waits in (("2026-01-31T10:30:00.3Z", True), ("2026-01-31T10:30:00.5Z", False)):
            result = self.project(delivery=waiting, runtime=supplied(measurement()),
                                  requests=[{**asked, "now": now}])
            self.assertEqual(reasons(result), ["provider_retry_delayed"] if waits else [])
        self.assertEqual(reasons(self.project(delivery=waiting, requests=[request(saved)])), [])
        broken = {**IDLE, "provider_retry_deadlines": []}
        self.assertEqual(reasons(self.project(delivery=supplied(broken))), ["delivery_refused"])
        other = delivery(saved, provider_retry_deadlines={provider_key(OTHER_EFFECT): moment + 60})
        result = self.project(delivery=supplied(other), runtime=supplied(measurement()), requests=[asked])
        self.assertEqual(reasons(result), [])

    def test_only_the_latest_attempt_of_a_request_has_an_action(self) -> None:
        first = record("verified-unapplied", provider_fields(1))
        for following in (record("applied", provider_fields(2, prepared_at=LATER,
                                                            lineage=key_of(first))),
                          record("uncertain", provider_fields(2, prepared_at=LATER,
                                                              lineage=key_of(first)))):
            for lineage in (key_of(first), None):
                saved = {**following, "lineage": lineage}
                effects = [EFFECT] if saved["state"] == "uncertain" else []
                result = self.project(delivery=supplied(delivery(first, saved, effects=effects)))
                self.assertEqual((self.row(result, first)["reason"],
                                  self.row(result, first)["next_action"]), (None, None))
                self.assertNotIn("submit", canonical(result["next_actions"]))
                self.assertEqual(reasons(result), [])

    def test_equal_times_never_hide_every_attempt_of_a_request(self) -> None:
        first = record("verified-unapplied", provider_fields(1))
        for lineage, shown in ((key_of(first), 1), (None, 2)):
            second = record("verified-unapplied", provider_fields(2, lineage=lineage))
            result = self.project(delivery=supplied(delivery(first, second)),
                                  runtime=supplied(measurement()))
            self.assertEqual(actions(result), [("work", "obtain_submit_grant")] * shown)
            self.assertIsNotNone(self.row(result, second)["reason"])

    def test_operation_that_names_a_foreign_predecessor_does_not_replace_it(self) -> None:
        first = record("verified-unapplied", local_fields(role="implementer"))
        for change in ({"role": "validator"}, {"operation_id": "2"}, {"assignment_id": "assignment-2"}):
            other = record("applied", local_fields(identity=change, lineage=key_of(first)))
            result = self.project(journal=supplied([first, other]), runtime=supplied(measurement()))
            self.assertEqual(self.row(result, first)["next_action"], "submit")
            latest = record("verified-unapplied", local_fields(
                identity={"attempt_id": "2"}, prepared_at=LATER))
            other = record("applied", local_fields(identity=change, lineage=key_of(latest)))
            result = self.project(journal=supplied([first, latest, other]),
                                  runtime=supplied(measurement()))
            self.assertEqual((self.row(result, first)["next_action"],
                              self.row(result, latest)["next_action"]), (None, "submit"))

    def test_replaced_attempt_with_an_unknown_outcome_stays_open(self) -> None:
        first = record("uncertain", local_fields(identity={"attempt_id": "1"}))
        second = record("applied", local_fields(identity={"attempt_id": "2"}, lineage=key_of(first)))
        result = self.project(journal=supplied([first, second]))
        self.assertEqual((self.row(result, first)["pending"], actions(result)),
                         (True, [("read_back", "read_back")]))

    def test_request_whose_earlier_attempt_is_open_or_applied_is_not_offered_again(self) -> None:
        latest = record("verified-unapplied", local_fields(identity={"attempt_id": "2"},
                                                           prepared_at=LATER))
        for state in ("prepared", "uncertain", "applied"):
            with self.subTest(state):
                earlier = record(state, local_fields(identity={"attempt_id": "1"}))
                result = self.project(journal=supplied([earlier, latest]),
                                      runtime=supplied(measurement()))
                self.assertEqual(self.hold(result, "attempts_disagree")["subject"], key_of(latest))
                self.assertNotIn(("work", "submit"), actions(result))
        check = {"identity": {"attempt_id": "1"}}
        rows = [record("applied", local_fields("check", **copy.deepcopy(check))),
                record("verified-unapplied", local_fields("check", identity={"attempt_id": "2"},
                                                          prepared_at=LATER))]
        self.assertEqual(reasons(self.project(journal=supplied(rows))), [])

    def test_known_launches_of_a_check_count_without_supplied_facts(self) -> None:
        rows = [record("applied", local_fields("check", identity={"attempt_id": str(number)}))
                for number in (1, 2)]
        latest = record("verified-unapplied", local_fields("check", identity={"attempt_id": "3"},
                                                           prepared_at=LATER))
        runtime = supplied(measurement())
        for saved, reason in ((rows, "launch_limit"), (rows[:1], "receipt_missing")):
            result = self.project(journal=supplied([*saved, latest]), runtime=runtime)
            self.assertEqual(self.row(result, latest)["reason"], reason)


class RepairTests(ResumeCase):
    def test_spent_slot_without_escalation_stops_with_its_finding(self) -> None:
        for name, status in (("before the close", EXHAUSTED), ("after the close", CLOSED)):
            with self.subTest(name):
                result = self.project(repair=[leaf_repair(status, CLASSIFICATION)])
                row = self.repair(result)
                self.assertEqual(row["slots"]["local"], {"used": 1, "limit": 1})
                self.assertEqual((row["decision"], row["remaining"], row["next_action"],
                                  row["ledger_action"]),
                                 ("stop", 0, "owner_decision", status["next_action"]))
                self.assertEqual(row["unresolved_findings"], known([FINDING]))
                self.assertEqual(actions(result), [("work", "owner_decision")])
                hold = self.hold(result, "repair_stopped")
                self.assertEqual((hold["leaf_id"], hold["subject"]), ("T-01", EPISODE))
                again = self.project(repair=[leaf_repair(copy.deepcopy(status), CLASSIFICATION)])
                self.assertEqual(again, result)

    def test_each_state_of_the_ledger_has_its_decision(self) -> None:
        cases = [(NO_REPAIR, "none", 0, "none"), (repair_status("open"), "continue", 0, "open"),
                 (CLASSIFIED, "continue", 1, "reserve-local"), (CANCELLED, "continue", 1, "reserve-local"),
                 (ONE_LEFT, "continue", 1, "reserve-escalated"), (RESERVED, "stop", 0, "owner_decision"),
                 (DISPATCHED, "stop", 0, "read_back"), (RESOLVED, "continue", 0, "close"),
                 (ACCEPTED, "continue", 0, "finalize")]
        for status, decision, remaining, action in cases:
            classification = None if status["episode"] is None else CLASSIFICATION
            if status is CLASSIFIED:
                line = CLASSIFIED["episode"]["last_line"].replace("0" * 64, digest(
                    canonical(CLASSIFICATION) + "\n"))
                status = {**status, "episode": {**status["episode"], "last_line": line}}
            with self.subTest(str(status["episode"] and status["episode"]["last_line"])):
                result = self.project(repair=[leaf_repair(status, classification)])
                row = self.repair(result)
                self.assertEqual((row["decision"], row["remaining"], row["next_action"]),
                                 (decision, remaining, action))
                self.assertEqual(row["slots"], status["episode"] and status["episode"]["slots"])
                self.assertEqual(reasons(result), ["repair_stopped"] if decision == "stop" else [])

    def test_unknown_outcome_of_a_repair_worker_is_read_back(self) -> None:
        result = self.project(repair=[leaf_repair(DISPATCHED, CLASSIFICATION)])
        self.assertEqual(actions(result), [("read_back", "read_back")])

    def test_only_a_resolved_close_has_no_open_finding(self) -> None:
        for terminal in ("exhausted", "ineligible", "escalation-unavailable", "violation",
                         "contract-changed", "stopped", "unheard-of"):
            status = repair_status("open", f"{EPISODE} | closed | {terminal} | detail", local=1)
            row = self.repair(self.project(repair=[leaf_repair(status, CLASSIFICATION)]))
            self.assertEqual((row["decision"], row["unresolved_findings"]["value"]),
                             ("stop", [FINDING]), terminal)
        finalized = (f"finalized | head {'a' * 40} | release ready | composite none"
                     f" | evidence sha256:{'0' * 64}")
        for line in (finalized, "closed | resolved-outside | leaf-complete"):
            for classification in (CLASSIFICATION, None):
                status = repair_status("none", f"{EPISODE} | {line}", local=1)
                result = self.project(repair=[leaf_repair(status, classification)])
                self.assertEqual((self.repair(result)["decision"], reasons(result),
                                  self.repair(result)["unresolved_findings"]), ("none", [], known([])))

    def test_missing_or_foreign_classification_leaves_the_findings_unknown(self) -> None:
        other = sealed({**CLASSIFICATION, "episode_id": "T-01.E2"})
        cases = [(None, "missing"), (other, "mismatch"), ({**CLASSIFICATION, "seq": 2}, "damaged"),
                 (sealed({**CLASSIFICATION, "findings": None}), "refused"),
                 (sealed({**CLASSIFICATION, "findings": [{"finding": "T-01/F1"}]}), "refused"),
                 ({**CLASSIFICATION, "schema_version": 2}, "unsupported_version")]
        for classification, reason in cases:
            with self.subTest(reason):
                result = self.project(repair=[leaf_repair(EXHAUSTED, classification)])
                self.assertEqual(self.hold(result, f"classification_{reason}")["leaf_id"], "T-01")
                self.assertEqual(self.repair(result)["unresolved_findings"],
                                 unknown(f"classification_{reason}"))
        result = self.project(repair=[leaf_repair(CLASSIFIED, CLASSIFICATION)])
        self.assertEqual(reasons(result), ["classification_mismatch"])

    def test_leaf_without_its_repair_status_is_held(self) -> None:
        two = reconciliation(*QUIET["events"], event("T-02.implementer.1", "green"))
        self.assertEqual(self.hold(self.project(checkpoint=supplied(two)), "repair_missing")["leaf_id"],
                         "T-02")
        self.assertEqual(self.hold(self.project(repair=[leaf_repair(None)]), "repair_missing")["leaf_id"],
                         "T-01")
        self.assertIsNone(self.hold(self.project(repair=[], checkpoint=supplied(reconciliation())),
                                    "repair_missing")["leaf_id"])

    def test_refused_command_or_status_of_another_leaf_is_held(self) -> None:
        for status, reason in ((REFUSED, "repair_refused"),
                               (repair_status("none", leaf="T-02"), "repair_mismatch"),
                               ({**ONE_LEFT, "next_action": "reserve-third"}, "repair_refused")):
            result = self.project(repair=[leaf_repair(status, CLASSIFICATION)])
            self.assertEqual((reasons(result), result["repair"]), ([reason], []))

    def test_offer_that_contradicts_the_count_is_a_stop(self) -> None:
        cases = [repair_status("reserve-local", UNCHANGED_TREE, local=1),
                 repair_status("reserve-local", UNCHANGED_TREE, escalated=1),
                 repair_status("reserve-escalated", UNCHANGED_TREE, local=1, escalated=1),
                 repair_status("classify", UNCHANGED_TREE, local=1, escalated=1),
                 repair_status("reserve-escalated", UNCHANGED_TREE, local=2)]
        for status in cases:
            result = self.project(repair=[leaf_repair(status, CLASSIFICATION)])
            row = self.repair(result)
            self.assertEqual((row["decision"], row["remaining"], row["slots"]),
                             ("stop", 0, status["episode"]["slots"]))
            self.assertIn("repair_contradictory", reasons(result))

    def test_action_that_does_not_follow_the_last_line_is_a_stop(self) -> None:
        closed = CLOSED["episode"]["last_line"].removeprefix("- ")
        reserved = RESERVED["episode"]["last_line"].removeprefix("- ")
        cases = [repair_status(action, f"{EPISODE}.A1 | dispatched | worker repair", local=1)
                 for action in ("none", "open", "finalize", "classify", "cancel")]
        cases += [repair_status("none", line, local=1) for line in (
            opened(), UNCHANGED_TREE, reserved, CANCELLED["episode"]["last_line"].removeprefix("- "),
            CLASSIFIED["episode"]["last_line"].removeprefix("- "), f"{EPISODE} | finished | detail")]
        cases += [repair_status("outcome", opened()), repair_status("classify", closed, local=1),
                  repair_status("close", UNCHANGED_TREE, local=1, detail="recheck-done"),
                  repair_status("cancel", reserved), repair_status("recheck", f"{EPISODE}.A1 | dispatched")]
        for status in cases:
            with self.subTest(status["next_action"], line=status["episode"]["last_line"]):
                result = self.project(repair=[leaf_repair(status, CLASSIFICATION)])
                self.assertIn("repair_contradictory", reasons(result))
                row = self.repair(result)
                self.assertEqual((row["decision"], row["remaining"], row["next_action"]),
                                 ("stop", 0, "owner_decision"))

    def test_last_line_that_forbids_the_action_or_needs_another_count_is_a_stop(self) -> None:
        accepted = f"{EPISODE} | closed | accepted | recheck-done"
        finalized = (f"{EPISODE} | finalized | head {'a' * 40} | release ready | composite none"
                     f" | evidence sha256:{'0' * 64}")
        reserved = RESERVED["episode"]["last_line"].removeprefix("- ")
        cases = [repair_status("finalize", accepted), repair_status("none", finalized),
                 repair_status("open", f"{EPISODE} | closed | exhausted | local"),
                 repair_status("open", f"{EPISODE} | closed | exhausted | local", escalated=1),
                 repair_status("open", f"{EPISODE} | closed | exhausted | escalated", local=1),
                 repair_status("open", f"{EPISODE} | closed | violation | foreign-change"),
                 repair_status("open", f"{EPISODE} | closed | contract-changed | contract-changed"),
                 repair_status("cancel", reserved, escalated=1),
                 repair_status("close", UNCHANGED_TREE, escalated=1, detail="local"),
                 repair_status("classify", opened(), local=1)]
        cases += [repair_status("reserve-escalated", UNCHANGED_TREE.replace("no-change", outcome), local=1)
                  for outcome in ("accepted", "rejected", "provider-stopped", "scope-exceeded",
                                  "frozen-tests-changed", "foreign-change", "contract-changed",
                                  "worker-blocked", "recheck-blocked", "recheck-unrecorded")]
        for status in cases:
            with self.subTest(status["episode"]["last_line"]):
                result = self.project(repair=[leaf_repair(status, CLASSIFICATION)])
                self.assertIn("repair_contradictory", reasons(result))
                row = self.repair(result)
                self.assertEqual((row["decision"], row["remaining"], row["next_action"]),
                                 ("stop", 0, "owner_decision"))

    def test_finalized_episode_was_accepted_and_has_no_open_finding(self) -> None:
        line = (f"{EPISODE} | finalized | head {'a' * 40} | release ready | composite none"
                f" | evidence sha256:{'0' * 64}")
        for action, decision, findings in (("none", "none", known([])),
                                           ("open", "continue", unknown("not_classified"))):
            for classification in (CLASSIFICATION, None):
                result = self.project(repair=[leaf_repair(repair_status(action, line, local=1),
                                                          classification)])
                self.assertEqual((reasons(result), self.repair(result)["decision"],
                                  self.repair(result)["unresolved_findings"]),
                                 ([], decision, findings))

    def test_findings_of_an_episode_that_is_not_classified_are_unknown(self) -> None:
        for status in (repair_status("open"), repair_status("classify", opened())):
            result = self.project(repair=[leaf_repair(status)])
            self.assertEqual((reasons(result), self.repair(result)["unresolved_findings"]),
                             ([], unknown("not_classified")))

    def test_leaf_with_one_unusable_status_is_a_stop(self) -> None:
        for other in (leaf_repair(None), leaf_repair(REFUSED)):
            row = self.repair(self.project(repair=[leaf_repair(ONE_LEFT, CLASSIFICATION), other]))
            self.assertEqual((row["decision"], row["remaining"]), ("stop", 0))
        renewed = leaf_repair(repair_status("classify", opened("T-01.E2", EPISODE)))
        saved = record("applied", local_fields(repair_budget=known(slots(local=1))))
        for turn in (1, -1):
            result = self.project(repair=[renewed, leaf_repair(None)][::turn], journal=supplied([saved]))
            row = self.repair(result)
            self.assertEqual((row["decision"], row["remaining"], row["slots"]),
                             ("stop", 0, slots(local=1)))
            self.assertEqual(reasons(result),
                             ["repair_budget_disagrees", "repair_missing", "repair_stopped"])

    def test_disputed_later_episode_does_not_excuse_a_lost_slot(self) -> None:
        saved = record("applied", local_fields(repair_budget=known(slots(local=1))))
        earlier = leaf_repair(CANCELLED, CLASSIFICATION)
        nine = ",".join(f"T-01.E{number}" for number in range(1, 10))
        for status in (repair_status("classify", opened("T-01.E2", EPISODE)),
                       repair_status("classify", opened("T-01.E10", nine)),
                       repair_status("none", "T-01.E2 | closed | accepted | recheck-done")):
            result = self.project(journal=supplied([saved]), repair=[earlier, leaf_repair(status)])
            self.assertEqual(self.repair(result)["slots"], slots(local=1))
            self.assertIn("repair_budget_disagrees", reasons(result))

    def test_count_of_a_doubtful_leaf_does_not_explain_a_lost_slot(self) -> None:
        saved = record("applied", local_fields(repair_budget=known(slots(local=1))))
        first = leaf_repair(CANCELLED, CLASSIFICATION)
        classified = sealed({**CLASSIFICATION, "episode_id": "T-02.E1"})

        def second(status: Json) -> Json:
            return leaf_repair(json.loads(canonical(status).replace("T-01", "T-02")), classified, "T-02")

        whole = self.project(journal=supplied([saved]), repair=[first, second(ONE_LEFT)])
        self.assertEqual((reasons(whole), whole["repair"][0]["remaining"]), ([], 1))
        contradictory = repair_status("none", UNCHANGED_TREE, local=1)
        for others in ([ONE_LEFT, CANCELLED], [contradictory], [ONE_LEFT, REFUSED]):
            result = self.project(journal=supplied([saved]), repair=[first, *map(second, others)])
            self.assertIn("repair_budget_disagrees", reasons(result))
            row = result["repair"][0]
            self.assertEqual((row["leaf_id"], row["slots"], row["remaining"], row["decision"]),
                             ("T-01", slots(local=1), 0, "stop"))

    def test_higher_limit_of_the_ledger_is_not_taken_over(self) -> None:
        saved = record("prepared", local_fields(repair_budget=known(slots(local=1))))
        wide = {**ONE_LEFT, "episode": {**ONE_LEFT["episode"], "slots": slots(local=1, limit=2)}}
        result = self.project(journal=supplied([saved]), repair=[leaf_repair(wide, CLASSIFICATION)])
        self.assertEqual((self.repair(result)["slots"], self.repair(result)["remaining"]),
                         (slots(local=1), 0))
        self.assertIn("repair_budget_disagrees", reasons(result))

    def test_two_states_without_known_findings_leave_them_unknown(self) -> None:
        row = self.repair(self.project(repair=[leaf_repair(ONE_LEFT), leaf_repair(CANCELLED)]))
        self.assertEqual(row["unresolved_findings"], unknown("classification_missing"))
        row = self.repair(self.project(repair=[leaf_repair(ONE_LEFT, CLASSIFICATION),
                                               leaf_repair(CANCELLED)]))
        self.assertEqual(row["unresolved_findings"], known([FINDING]))
        row = self.repair(self.project(repair=[leaf_repair(ONE_LEFT), leaf_repair(NO_REPAIR)]))
        self.assertEqual(row["unresolved_findings"], unknown("classification_missing"))

    def test_two_states_of_one_leaf_keep_the_higher_count(self) -> None:
        for turn in (1, -1):
            entries = [leaf_repair(ONE_LEFT, CLASSIFICATION),
                       leaf_repair(CANCELLED, CLASSIFICATION)][::turn]
            result = self.project(repair=entries)
            row = self.repair(result)
            self.assertEqual((row["slots"], row["remaining"], row["decision"]),
                             (slots(local=1), 0, "stop"))
            self.assertEqual(row["unresolved_findings"], known([FINDING]))
            self.assertEqual(self.hold(result, "sources_disagree")["leaf_id"], "T-01")
        second = {**CLASSIFICATION["findings"][0], "finding": "T-01/F2"}
        later = sealed({**CLASSIFICATION, "seq": 2, "findings": [second]})
        row = self.repair(self.project(repair=[leaf_repair(ONE_LEFT, CLASSIFICATION),
                                               leaf_repair(ONE_LEFT, later)]))
        self.assertEqual(row["unresolved_findings"], known([FINDING, {**FINDING, "finding": "T-01/F2"}]))
        entry = leaf_repair(ONE_LEFT, CLASSIFICATION)
        self.assertEqual(reasons(self.project(repair=[entry, copy.deepcopy(entry)])), [])

    def test_slot_that_only_a_saved_operation_knows_is_not_lost(self) -> None:
        for state in ("prepared", "applied"):
            for status in (CANCELLED, repair_status("open")):
                with self.subTest(state, episode=status["episode"] is not None):
                    saved = record(state, local_fields(repair_budget=known(slots(local=1))))
                    classification = CLASSIFICATION if status["episode"] else None
                    result = self.project(journal=supplied([saved]),
                                          repair=[leaf_repair(status, classification)])
                    row = self.repair(result)
                    self.assertEqual((row["slots"], row["remaining"], row["decision"]),
                                     (slots(local=1), 0, "stop"))
                    self.assertEqual(self.hold(result, "repair_budget_disagrees")["subject"],
                                     key_of(saved))

    def test_spent_slot_in_either_version_of_a_disputed_operation_counts(self) -> None:
        rows = [record("uncertain", local_fields(repair_budget=known(slots()))),
                record("applied", local_fields(repair_budget=known(slots(local=1))))]
        result = self.project(journal=supplied(rows), repair=[leaf_repair(CANCELLED, CLASSIFICATION)])
        self.assertEqual((self.repair(result)["slots"], self.repair(result)["remaining"]),
                         (slots(local=1), 0))

    def test_higher_limit_of_a_saved_operation_is_not_taken_over(self) -> None:
        wide = {"local": {"used": 1, "limit": 2}, "escalated": {"used": 0, "limit": 1}}
        saved = record("prepared", local_fields(repair_budget=known(wide)))
        result = self.project(journal=supplied([saved]), repair=[leaf_repair(ONE_LEFT, CLASSIFICATION)])
        self.assertEqual(self.repair(result)["slots"], slots(local=1))
        self.assertIn("repair_budget_disagrees", reasons(result))

    def test_count_that_grew_after_the_operation_is_no_contradiction(self) -> None:
        saved = record("applied", local_fields(repair_budget=known(slots())))
        result = self.project(journal=supplied([saved]), repair=[leaf_repair(ONE_LEFT, CLASSIFICATION)])
        self.assertEqual((reasons(result), self.repair(result)["remaining"]), ([], 1))
        second = repair_status("classify", opened("T-01.E2", EPISODE))
        for state, expected in (("applied", []), ("uncertain", ["repair_budget_disagrees",
                                                                "repair_stopped"])):
            saved = record(state, local_fields(repair_budget=known(slots(local=1))))
            result = self.project(journal=supplied([saved]), repair=[leaf_repair(second)])
            self.assertEqual(reasons(result), expected)

    def test_stop_of_one_leaf_leaves_the_work_of_another(self) -> None:
        other = repair_status("reserve-escalated", UNCHANGED_TREE.replace("T-01", "T-02"), local=1,
                              leaf="T-02")
        classified = sealed({**CLASSIFICATION, "episode_id": "T-02.E1"})
        result = self.project(repair=[leaf_repair(EXHAUSTED, CLASSIFICATION),
                                      leaf_repair(other, classified, "T-02")],
                              checkpoint=supplied(PROPOSED))
        self.assertEqual([(row["action"], row["leaf_id"]) for row in result["next_actions"]],
                         [("owner_decision", "T-01"), ("reserve-escalated", "T-02")])


class CheckpointTests(ResumeCase):
    def test_equal_numbers_of_two_roles_stay_apart(self) -> None:
        result = self.project(checkpoint=supplied(ONE_PROVEN))
        self.assertEqual([(row["attempt_id"], row["expected"], row["state"], row["next_action"])
                          for row in result["checkpoints"]],
                         [(IMPLEMENTER, "green", "dispatched", "read_back"),
                          (IMPLEMENTER, "red", "receipted", "none"),
                          (VALIDATOR, "review", "dispatched", "read_back")])
        self.assertCountEqual([(row["action"], row["role"], row["phase"])
                               for row in result["next_actions"]],
                              [("read_back", "implementer", "implementation"),
                               ("read_back", "validator", "review")])

    def test_worker_without_an_outcome_is_never_recreated(self) -> None:
        result = self.project(checkpoint=supplied(TWO_ROLES))
        self.assertEqual(actions(result), [("read_back", "read_back")] * 2)

    def test_proof_of_the_first_worker_does_not_close_the_second(self) -> None:
        result = self.project(checkpoint=supplied(SECOND_WORKER))
        self.assertEqual([(row["action"], row["subject"]) for row in result["next_actions"]],
                         [("read_back", "T-01.implementer.2")])
        alone = reconciliation(event(IMPLEMENTER, "green", "manual-route", "none"))
        self.assertEqual(self.project(checkpoint=supplied(alone))["next_actions"], [])

    def test_later_worker_on_the_manual_route_without_a_report_is_read_back(self) -> None:
        for document, role, phase in ((SECOND_BY_HAND, "implementer", "implementation"),
                                      (SECOND_REVIEW_BY_HAND, "validator", "review")):
            result = self.project(checkpoint=supplied(document))
            self.assertIn(("read_back", f"T-01.{role}.2", role, phase),
                          [(row["action"], row["subject"], row["role"], row["phase"])
                           for row in result["next_actions"]])
        for role, expected in (("implementer", "green"), ("validator", "review")):
            for number, found in ((1, []), (2, [("read_back", "read_back")]),
                                  (10, [("read_back", "read_back")])):
                alone = reconciliation(event(f"T-01.{role}.{number}", expected, "manual-route", "none"))
                self.assertEqual(actions(self.project(checkpoint=supplied(alone))), found)
            answered = event(f"T-01.{role}.2", expected, "manual-route", "none", reported=True)
            self.assertEqual(actions(self.project(checkpoint=supplied(reconciliation(answered)))), [])

    def test_missing_journal_is_a_hold(self) -> None:
        self.assertEqual(reasons(self.project(checkpoint=supplied(ABSENT))), ["checkpoint_absent"])

    def test_checkpoint_that_stops_is_a_hold_of_its_role_and_leaf(self) -> None:
        for state in ("conflicted", "invalid", "receipt-contradicted"):
            document = reconciliation(event(IMPLEMENTER, "green", state, "stop", reported=True))
            result = self.project(checkpoint=supplied(document))
            hold = self.hold(result, "checkpoint_" + state.replace("-", "_"))
            self.assertEqual((hold["role"], hold["phase"], hold["leaf_id"], hold["subject"]),
                             ("implementer", "implementation", "T-01", IMPLEMENTER + ".green"))
            self.assertEqual(result["next_actions"], [])

    def test_action_that_does_not_belong_to_its_state_refuses_the_document(self) -> None:
        good = QUIET["events"][0]
        for changes in ({"state": "conflicted"}, {"state": "invalid"}, {"state": "proposed"},
                        {"state": "receipt-contradicted"}, {"state": "dispatched"},
                        {"state": "committed", "next_action": "none"}, {"next_action": "commit"},
                        {"event_id": None}):
            with self.subTest(str(changes)):
                result = self.project(checkpoint=supplied(reconciliation({**good, **changes})))
                self.assertEqual((reasons(result), result["checkpoints"]), (["checkpoint_refused"], []))

    def test_unknown_or_repeated_events_refuse_the_document(self) -> None:
        good = QUIET["events"][0]
        for events in ([{**good, "state": "finished"}], [{**good, "next_action": "submit"}],
                       [{**good, "expected": "later"}], [{**good, "event_id": VALIDATOR + ".green"}],
                       [{**good, "attempt_id": "T-01.tester.1"}], [{**good, "further": 1}], [good, good],
                       [{**good, "attempt_id": IMPLEMENTER + "\n"}]):
            result = self.project(checkpoint=supplied(reconciliation(*events)))
            self.assertEqual((reasons(result), result["checkpoints"]), (["checkpoint_refused"], []))
        contradiction = {**QUIET, "journal": "absent"}
        self.assertEqual(reasons(self.project(checkpoint=supplied(contradiction))), ["checkpoint_refused"])


@functools.cache
def coverage_suite() -> Any:
    """Return the suite whose builders give inputs for real coverage records."""
    return load_module(SCRIPTS / "check-obligation-coverage.py")


class CoverageTests(ResumeCase):
    def finished(self, given: Json, *, check: str = "before") -> Json:
        suite = coverage_suite()
        given = {**given, "project_id": PROJECT, "task_id": TASK}
        reader = suite.MemoryReader(suite.READING_FILES)
        finish = getattr(suite.coverage, f"check_{check}")
        return finish(given, reader, suite.engine.evaluate_condition)

    def resealed(self, document: Json) -> Json:
        return coverage_suite().sealed(document)

    def test_every_open_set_is_an_obligation_with_its_role_and_reasons(self) -> None:
        suite = coverage_suite()
        document = self.finished(suite.outcome_input(), check="after")
        result = self.project(coverage=supplied(document))
        expected = [(name, row["role"], row["phase"], row["obligation_id"], sorted(row["reasons"]))
                    for name in ("missing", "stale", "conflicting", "pending") for row in document[name]]
        self.assertTrue(expected)
        self.assertCountEqual([(row["set"], row["role"], row["phase"], row["obligation_id"],
                                row["reasons"]) for row in result["obligations"]], expected)
        self.assertEqual({(row["source"], row["operation_key"]) for row in result["obligations"]},
                         {("coverage", None)})
        shown = {name: document[name] for name in ("check", "decision", "input_digest", "record_digest")}
        self.assertEqual({name: result["coverage"][name] for name in shown}, shown)

    def test_each_set_alone_is_shown(self) -> None:
        suite = coverage_suite()
        chain = suite.CHAIN
        changed = suite.receipt(chain[0], source={**suite.receipt(chain[0])["source"],
                                                  "digest": digest("other")})
        clash = suite.obligation("keep-evidence", heading="## Limits")
        inputs = {"missing": suite.reading_input(),
                  "stale": suite.reading_input(changed, *map(suite.receipt, chain[1:])),
                  "conflicting": suite.coverage_input(suite.obligation(), clash,
                                                      scopes=suite.chain_scopes())}
        for name, given in inputs.items():
            with self.subTest(name):
                document = self.finished(given)
                self.assertTrue(document[name], document)
                result = self.project(coverage=supplied(document))
                self.assertCountEqual(
                    [(row["role"], row["phase"], row["obligation_id"])
                     for row in result["obligations"] if row["set"] == name],
                    {(row["role"], row["phase"], row["obligation_id"]) for row in document[name]})

    def test_pending_items_count_although_the_record_is_complete(self) -> None:
        suite = coverage_suite()
        planning = suite.complete_input(action=suite.acting("planner", "planning"))
        document = self.finished(planning)
        self.assertEqual(document["decision"], "complete")
        self.assertTrue(document["pending"])
        result = self.project(coverage=supplied(document))
        self.assertEqual([row["set"] for row in result["obligations"]],
                         ["pending"] * len(document["pending"]))

    def test_gaps_are_holds_without_an_obligation(self) -> None:
        document = self.finished(coverage_suite().outcome_input(review=None), check="after")
        self.assertTrue(document["gaps"])
        result = self.project(coverage=supplied(document))
        found = [tuple(hold[name] for name in ("reason", "role", "phase", "subject"))
                 for hold in result["holds"]]
        for gap in document["gaps"]:
            self.assertIn(tuple(gap[name] for name in ("reason", "role", "phase", "subject")), found)

    def test_changed_pin_of_a_scope_is_a_hold_of_its_role_and_phase(self) -> None:
        suite = coverage_suite()
        document = self.finished(suite.complete_input(
            scopes=suite.chain_scopes(suite.implementer(policy="policy-2"))))
        result = self.project(coverage=supplied(document))
        hold = self.hold(result, "coverage_pin_changed")
        self.assertEqual((hold["role"], hold["phase"], hold["subject"]),
                         ("implementer", "implementation", "implementer-implementation-1"))
        self.assertEqual(sorted(row["pin_state"] for row in result["coverage"]["scopes"]),
                         ["changed", "unchanged", "unchanged", "unchanged"])

    def test_record_of_another_task_or_an_earlier_form_is_a_hold_alone(self) -> None:
        document = self.finished(coverage_suite().reading_input())
        earlier = {name: value for name, value in document.items() if name != "routes"}
        cases = [({**document, "task_id": "another-task"}, "mismatch"),
                 ({**document, "project_id": "another-project"}, "mismatch"), (earlier, "refused"),
                 ({**document, "schema_version": 2}, "refused"), ({**document, "missing": []}, "refused")]
        for changed, reason in cases:
            with self.subTest(reason):
                result = self.project(coverage=supplied(self.resealed(changed)))
                self.assertEqual((reasons(result), result["obligations"], result["coverage"]),
                                 ([f"coverage_{reason}"], [], None))

    def test_command_without_a_record_leaves_its_reason(self) -> None:
        for reason in ("coverage_invalid", "coverage_unavailable"):
            result = self.project(coverage=missing(reason))
            self.assertEqual((reasons(result), result["sources"]["coverage"]["reason"]),
                             ([reason], reason))

    def test_coverage_module_is_needed_only_for_a_supplied_record(self) -> None:
        document = self.finished(coverage_suite().reading_input())
        with mock.patch.dict(sys.modules, {"obligation_coverage": None}):
            self.assertEqual(reasons(self.project()), [])
            self.assertEqual(reasons(self.project(coverage=supplied(document))),
                             ["coverage_unavailable"])


class RuntimeTests(ResumeCase):
    def test_measurement_is_shown_and_only_an_unchanged_one_is_no_hold(self) -> None:
        for state in ("unchanged", "changed", "unknown"):
            given = measurement(state)
            result = self.project(runtime=supplied(given), checkpoint=supplied(PROPOSED))
            self.assertEqual(result["runtime"], {name: given[name] for name in (
                "state", "reason", "pin_digest", "release", "differences")})
            stopped = state != "unchanged"
            self.assertEqual(reasons(result), [f"runtime_{state}"] if stopped else [])
            self.assertEqual(result["next_actions"] == [], stopped)

    def test_measurement_that_contradicts_itself_is_refused(self) -> None:
        broken = measurement(differences=measurement("changed")["differences"])
        result = self.project(runtime=supplied(broken))
        self.assertEqual((reasons(result), result["runtime"]), (["runtime_refused"], None))


class OrderTests(ResumeCase):
    def test_read_back_comes_before_checks_and_checks_before_new_work(self) -> None:
        worker = record("uncertain", local_fields())
        check = record("verified-unapplied", local_fields("check", "validator"))
        idle = record("verified-unapplied", local_fields(role="tester"))
        result = self.project(checkpoint=supplied(PROPOSED), journal=supplied([idle, check, worker]),
                              delivery=supplied(delivery(effects=[EFFECT])),
                              runtime=supplied(measurement()),
                              repair=[leaf_repair(ONE_LEFT, CLASSIFICATION)])
        self.assertEqual([row["step"] for row in result["next_actions"]],
                         ["read_back"] * 2 + ["check"] + ["work"] * 3)
        self.assertEqual({row["action"] for row in result["next_actions"] if row["step"] == "work"},
                         {"submit", "render-and-apply", "reserve-escalated"})

    def test_hold_never_hides_a_read_back_or_a_question_to_the_owner(self) -> None:
        worker = record("uncertain", local_fields())
        blocked = record("verified-unapplied", provider_fields())
        result = self.project(journal=supplied([worker, {"schema_version": 2}]),
                              delivery=supplied(delivery(blocked, effects=[OTHER_EFFECT])),
                              checkpoint=supplied(TWO_ROLES), runtime=supplied(measurement("changed")),
                              repair=[leaf_repair(EXHAUSTED, CLASSIFICATION)])
        self.assertEqual(actions(result), [("read_back", "read_back")] * 4 + [
            ("work", "owner_decision"), ("work", "restore_runtime")])

    def test_hold_stops_a_check_and_new_work(self) -> None:
        check = record("verified-unapplied", local_fields("check", "validator"))
        given = {"journal": supplied([check, {"schema_version": 2}]), "checkpoint": supplied(PROPOSED),
                 "runtime": supplied(measurement()), "repair": [leaf_repair(ONE_LEFT, CLASSIFICATION)]}
        self.assertEqual(self.project(**given)["next_actions"], [])

    def test_hold_of_a_phase_reaches_whoever_works_in_it(self) -> None:
        suite = coverage_suite()
        scopes = [*suite.chain_scopes()[:3], suite.reading_scope("reviewer", "review", policy="policy-2")]
        document = suite.coverage.check_before(
            {**suite.complete_input(scopes=scopes), "project_id": PROJECT, "task_id": TASK},
            suite.MemoryReader(suite.READING_FILES), suite.engine.evaluate_condition)
        working = reconciliation(
            event("T-01.implementer.1", "green", "proposed", "render-and-apply", reported=True),
            event("T-01.implementer.2", "review", "proposed", "render-and-apply", reported=True),
            event("T-01.validator.1", "review", "proposed", "render-and-apply", reported=True))
        result = self.project(checkpoint=supplied(working), coverage=supplied(document))
        self.assertEqual([(row["role"], row["phase"]) for row in result["next_actions"]],
                         [("implementer", "implementation")])

    def test_hold_reaches_only_the_work_of_its_role_and_phase(self) -> None:
        suite = coverage_suite()
        validator = record("verified-unapplied", local_fields("check", "validator"))
        tester = record("verified-unapplied", local_fields("check", "tester"))
        for role, phase, left in (("reviewer", "review", ["render-and-apply", "tester"]),
                                  ("implementer", "implementation", ["tester", "validator"]),
                                  ("planner", "planning", ["render-and-apply", "tester", "validator"])):
            with self.subTest(role):
                scopes = [scope if (scope["role"], scope["phase"]) != (role, phase) else
                          suite.reading_scope(role, phase, policy="policy-2")
                          for scope in suite.chain_scopes()]
                document = suite.coverage.check_before(
                    {**suite.complete_input(scopes=scopes), "project_id": PROJECT, "task_id": TASK},
                    suite.MemoryReader(suite.READING_FILES), suite.engine.evaluate_condition)
                result = self.project(journal=supplied([validator, tester]),
                                      checkpoint=supplied(PROPOSED), runtime=supplied(measurement()),
                                      coverage=supplied(document))
                self.assertEqual({(hold["role"], hold["phase"]) for hold in result["holds"]},
                                 {(role, phase)}, result["holds"])
                self.assertEqual(sorted(row["role"] if row["step"] == "check" else row["action"]
                                        for row in result["next_actions"]), left)


if __name__ == "__main__":
    unittest.main()
