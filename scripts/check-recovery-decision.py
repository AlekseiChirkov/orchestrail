#!/usr/bin/env python3
"""Offline checks for the recovery record and the decision after an interruption."""
from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
import copy
import functools
import hashlib
import importlib.util
import itertools
import json
from pathlib import Path
import sys
from types import ModuleType
from typing import Any, NamedTuple
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "scripts/recovery_decision.py"
Json = dict[str, Any]


def load_module(path: Path) -> ModuleType | None:
    """Load a script by path, or return None while its file does not exist."""
    if not path.exists():
        return None
    spec = importlib.util.spec_from_file_location(path.stem, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[path.stem] = module
    spec.loader.exec_module(module)
    return module


recovery: Any = load_module(MODULE)

ISSUED = "2026-01-31T10:00:00Z"
PREPARED = "2026-01-31T10:10:00Z"
UNCERTAIN = "2026-01-31T10:11:00Z"
OBSERVED = "2026-01-31T10:20:00Z"
SETTLED = "2026-01-31T10:21:00Z"
NOW = "2026-01-31T10:30:00Z"
EXPIRES = "2026-01-31T11:00:00Z"

PROJECT = "sample-project"
TARGET = "owner/sample#7:main"
REQUEST = f"merge:{TARGET}:{'a' * 40}"
POLICY = 3
SNAPSHOT_FIELDS = ("inputs", "dependencies", "requirements", "policy", "command", "environment",
                   "runtime")
STATES = ("prepared", "uncertain", "applied", "verified-unapplied")
OPEN = ("prepared", "uncertain")
RECORD_FIELDS = {"schema_version", "kind", "revision", "identity", "operation", "state", "grant",
                 "expected_effect", "observed_effect", "snapshot", "policy_generation", "artifact",
                 "obligations", "repair_budget", "review", "pin", "lineage", "cost_reference",
                 "evidence", "reason", "measurements", "prepared_at", "updated_at"}
# What the module sets itself when it prepares a record.
SET_BY_PREPARE = {"schema_version", "kind", "revision", "state", "observed_effect", "evidence",
                  "updated_at"}
RESULT_FIELDS = {"schema_version", "kind", "decision", "reason", "next_action", "reference",
                 "operation_key", "submission_allowed", "read_back_allowed", "review_scope"}


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def known(value: Any) -> Json:
    return {"value": value, "reason": None}


def unknown(reason: str = "not measured") -> Json:
    return {"value": None, "reason": reason}


PIN = digest("pin")
OTHER_PIN = digest("another pin")


def identity(**changes: str) -> Json:
    return {"project_id": PROJECT, "task_id": "sample-task", "assignment_id": "delivery-1",
            "role": "provider", "attempt_id": "request-1.1", "operation_id": "request-1", **changes}


def operation(kind: str = "provider", **changes: Any) -> Json:
    reference = known(REQUEST) if kind == "provider" else unknown("no external request")
    return {"type": kind, "target": TARGET, "payload_digest": digest("payload"),
            "external_reference": reference, **changes}


def evidence(kind: str = "provider", **changes: Any) -> Json:
    judged = operation(kind)
    return {"source": "provider observation", "reference": "observations/1",
            "digest": digest("observation"), "authoritative": True, "target": judged["target"],
            "payload_digest": judged["payload_digest"],
            "external_reference": judged["external_reference"], "observed_at": OBSERVED, **changes}


def snapshot(**changes: Json) -> Json:
    values = {name: known(digest(name)) for name in SNAPSHOT_FIELDS}
    return {**values, "runtime": known(PIN), **changes}


def record(state: str = "prepared", kind: str = "provider", **changes: Any) -> Json:
    """Return a complete record of one state without any use of the module."""
    settled = state not in OPEN
    observed = known(digest("observation")) if state == "applied" else unknown("not observed")
    return {
        "schema_version": 1, "kind": "recovery_operation", "revision": min(STATES.index(state) + 1, 3),
        "identity": identity(), "operation": operation(kind), "state": state,
        "grant": {"grant_id": "grant-of-attempt-1", "expires_at": EXPIRES,
                  "authority": {"reference": "approvals/1", "digest": digest("approval")}},
        "expected_effect": known(digest("effect")), "observed_effect": observed,
        "snapshot": snapshot(), "policy_generation": known(POLICY),
        "artifact": known({"reference": "artifacts/1", "digest": digest("artifact")}),
        "obligations": [{"obligation_id": "keep-evidence", "role": "implementer"},
                        {"obligation_id": "review-change", "role": "reviewer"}],
        "repair_budget": known({"local": {"used": 1, "limit": 2},
                                "escalated": {"used": 0, "limit": 1}}),
        "review": known("reviews/1"), "pin": known({"digest": PIN, "release": "release-1"}),
        "lineage": None,
        "cost_reference": known({"reference": "costs/1", "amount": "0.25", "unit": "USD",
                                 "basis": "reserved"}),
        "evidence": evidence(kind) if settled else None, "reason": None,
        "measurements": {"coverage": known("complete"), "duration": known(1200),
                         "expense_references": ["expenses/1", "expenses/2"]},
        "prepared_at": PREPARED,
        "updated_at": {"prepared": PREPARED, "uncertain": UNCERTAIN}.get(state, SETTLED), **changes}


def preparation(**changes: Any) -> Json:
    fields = {name: value for name, value in record().items() if name not in SET_BY_PREPARE}
    return {**fields, **changes}


def grant(allowed: str = "submit", **changes: Any) -> Json:
    return {"schema_version": 1, "kind": "recovery_grant", "grant_id": f"new-{allowed}-grant",
            "operation": allowed, "project_id": PROJECT, "target": TARGET,
            "policy_generation": POLICY, "issued_at": ISSUED, "expires_at": EXPIRES,
            "revoked": False,
            "authority": {"reference": "approvals/2", "digest": digest("second approval")},
            **changes}


def measurement(state: str = "unchanged", **changes: Any) -> Json:
    differences = [] if state == "unchanged" else [
        {"component_id": "helper", "reason": "bytes_changed" if state == "changed" else "unmeasured",
         "pinned": digest("helper"), "effective": None}]
    return {"schema_version": 1, "kind": "runtime_measurement", "state": state, "reason": None,
            "pin_digest": PIN, "release": "release-1", "components": [],
            "differences": differences, **changes}


def component(**changes: Any) -> Json:
    return {"component_id": "helper", "state": "unchanged", "resolved": known("/opt/helper.py"),
            "digest": known(digest("helper")), "version": unknown("no version"), **changes}


def receipt(state: str = "usable") -> Json:
    return {"reference": "receipts/1", "digest": digest("receipt"), "state": state}


def request(kind: str = "provider", saved: Json | None = None, **changes: Any) -> Json:
    """Return a request that nothing forbids, before the changes of a test."""
    counters = {"launches": 0, "input_changes": 0, "attempts": 0 if saved is None else 1}
    fields = {
        "schema_version": 1, "kind": "recovery_request", "project_id": PROJECT,
        "operation": operation(kind), "record": saved, "used_grant_ids": [],
        "snapshot": snapshot(), "policy_generation": known(POLICY), "runtime": measurement(),
        "receipt": None, "grants": {"submit": grant(), "read_back": grant("read-back")},
        "purpose": "ordinary", "remaining_reservation": known("10.5"), "new_risk": False,
        "now": NOW}
    counters.update(changes.pop("counters", {}))
    fields["grants"].update(changes.pop("grants", {}))
    return {**fields, "counters": counters, **changes}


def check_request(state: str = "applied", **changes: Any) -> Json:
    """Return a request for a finished check with a receipt that can be reused."""
    return request("check", record(state, "check"), **{"receipt": receipt(), **changes})


def nested(depth: int) -> list[Any]:
    """Return empty lists inside each other, which JSON can hold but a deep copy cannot follow."""
    value: list[Any] = []
    for _ in range(depth):
        value = [value]
    return value


def parts(value: Any) -> set[int]:
    """Return the identity of every object and list inside a JSON value."""
    if not isinstance(value, (dict, list)):
        return set()
    inner = value.values() if isinstance(value, dict) else value
    return {id(value)}.union(*map(parts, inner))


class RecoveryCase(unittest.TestCase):
    def setUp(self) -> None:
        if recovery is None:
            self.fail("scripts/recovery_decision.py does not exist")

    def assert_refused(self, call: Callable[..., Any], *arguments: Any, code: str | None = None) -> None:
        """Expect a refusal that leaves every argument as it was."""
        before = copy.deepcopy(arguments)
        with self.assertRaises(ValueError) as caught:
            call(*arguments)
        if code is not None:
            self.assertEqual(str(caught.exception), code)
        self.assertEqual(arguments, before)

    def assert_refused_unread(self, call: Callable[..., Any], *arguments: Any) -> None:
        """Expect a refusal of arguments that can neither be copied nor printed."""
        try:
            call(*arguments)
        except ValueError:
            return
        except (RecursionError, TypeError) as error:
            self.fail(f"{type(error).__name__} instead of a refusal")
        self.fail("the argument was accepted")

    def assert_decision(self, asked: Json, decision: str, reason: str, next_action: str) -> Json:
        result = recovery.decide(asked)
        self.assertEqual((result["decision"], result["reason"], result["next_action"]),
                         (decision, reason, next_action))
        return result


class RecordShapeTests(RecoveryCase):
    def test_complete_record_of_every_state_and_type_is_valid(self) -> None:
        for state, kind in itertools.product(STATES, ("worker", "check", "provider")):
            with self.subTest(state=state, kind=kind):
                recovery.validate_record(record(state, kind))

    def test_every_fact_that_can_be_unknown_may_be_null_with_a_reason(self) -> None:
        saved = record(grant=None, reason="interrupted by the host", lineage=digest("predecessor"),
                       obligations=[], snapshot={name: unknown() for name in SNAPSHOT_FIELDS},
                       measurements={"coverage": unknown(), "duration": unknown(),
                                     "expense_references": []})
        for name in ("expected_effect", "observed_effect", "policy_generation", "artifact",
                     "repair_budget", "review", "pin", "cost_reference"):
            saved[name] = unknown()

        recovery.validate_record(saved)

    def test_missing_or_further_field_is_refused(self) -> None:
        places: dict[str, Callable[[Json], Json]] = {
            "record": lambda saved: saved, "identity": lambda saved: saved["identity"],
            "operation": lambda saved: saved["operation"],
            "observation": lambda saved: saved["review"],
            "grant": lambda saved: saved["grant"],
            "authority": lambda saved: saved["grant"]["authority"],
            "snapshot": lambda saved: saved["snapshot"],
            "artifact": lambda saved: saved["artifact"]["value"],
            "obligation": lambda saved: saved["obligations"][0],
            "repair budget": lambda saved: saved["repair_budget"]["value"],
            "slots": lambda saved: saved["repair_budget"]["value"]["local"],
            "pin": lambda saved: saved["pin"]["value"],
            "cost": lambda saved: saved["cost_reference"]["value"],
            "measurements": lambda saved: saved["measurements"],
            "evidence": lambda saved: saved["evidence"]}
        self.assertEqual(record().keys(), RECORD_FIELDS)
        for place, find in places.items():
            for name in find(record("applied")):
                with self.subTest(place=place, missing=name):
                    saved = copy.deepcopy(record("applied"))
                    del find(saved)[name]
                    self.assert_refused(recovery.validate_record, saved)
            with self.subTest(place=place, further=True):
                saved = copy.deepcopy(record("applied"))
                find(saved)["further"] = None
                self.assert_refused(recovery.validate_record, saved)

    def test_empty_part_of_the_identity_is_refused(self) -> None:
        for name in identity():
            for value in ("", " ", None, 1, "two\nlines"):
                with self.subTest(name=name, value=value):
                    broken = identity(**{name: value})  # type: ignore[arg-type]
                    self.assert_refused(recovery.validate_record, record(identity=broken))
                    self.assert_refused(recovery.operation_key, broken)

    def test_wrong_value_of_a_field_is_refused(self) -> None:
        slots = {"used": 0, "limit": 1}
        wrong: list[tuple[str, Any]] = [
            ("kind", "recovery_grant"), ("revision", 0), ("revision", True), ("revision", 1.0),
            ("state", "failed"), ("state", ["prepared"]), ("operation", operation(type="deploy")),
            ("operation", operation(target="")), ("operation", operation(payload_digest="ABC")),
            ("operation", operation(external_reference=REQUEST)),
            ("expected_effect", known(digest("effect").upper())),
            ("expected_effect", known("sha256:" + digest("effect"))),
            ("observed_effect", known("seen")), ("policy_generation", known(0)),
            ("policy_generation", known(True)), ("policy_generation", known("3")),
            ("snapshot", snapshot(inputs=known("inputs"))), ("artifact", known("artifacts/1")),
            ("obligations", None), ("obligations", ["keep-evidence"]),
            ("obligations", record()["obligations"][:1] * 2),
            ("repair_budget", known({"local": {"used": -1, "limit": 1}, "escalated": slots})),
            ("repair_budget", known({"local": {"used": 2, "limit": 1}, "escalated": slots})),
            ("review", known("")), ("lineage", "first attempt"),
            ("pin", known({"digest": PIN, "release": ""})),
            ("cost_reference", known({"reference": "costs/1", "amount": 0.25, "unit": "USD",
                                      "basis": "reserved"})),
            ("cost_reference", known({"reference": "costs/1", "amount": "-1", "unit": "USD",
                                      "basis": "reserved"})),
            ("reason", ""),
            ("measurements", {"coverage": known("complete"), "duration": known(-1),
                              "expense_references": []}),
            ("measurements", {"coverage": known("complete"), "duration": known(1),
                              "expense_references": ["expenses/1", "expenses/1"]})]
        for name, value in wrong:
            with self.subTest(name=name, value=value):
                self.assert_refused(recovery.validate_record, {**record(), name: value})
        for value in (None, [], "record"):
            with self.subTest(record=value):
                self.assert_refused(recovery.validate_record, value)

    def test_null_without_a_reason_and_value_with_a_reason_are_refused(self) -> None:
        for name in ("review", "artifact", "pin", "cost_reference", "expected_effect"):
            value = record()[name]["value"]
            for observed in ({"value": None, "reason": None}, {"value": value, "reason": "known"},
                             {"value": None, "reason": ""}, None, value):
                with self.subTest(name=name, observed=observed):
                    self.assert_refused(recovery.validate_record, record(**{name: observed}))

    def test_time_that_is_not_utc_is_refused(self) -> None:
        for value in ("2026-01-31T10:10:00", "2026-01-31T10:10:00+02:00", "2026-01-31",
                      "2026-02-30T10:10:00Z", "2026-01-31T25:10:00Z", "2026-01-31 10:10:00Z", "",
                      1769854200, None):
            with self.subTest(value=value):
                self.assert_refused(recovery.validate_record,
                                    record(prepared_at=value, updated_at=value))

    def test_record_that_is_updated_before_its_preparation_is_refused(self) -> None:
        self.assert_refused(recovery.validate_record, record(updated_at=ISSUED))

    def test_other_schema_version_is_named_even_with_unknown_fields(self) -> None:
        later = {**record(), "schema_version": 2, "further": 1}

        self.assert_refused(recovery.validate_record, later, code="unsupported-version")

    def test_schema_version_of_another_type_is_refused(self) -> None:
        for value in (True, 1.0, "1", None):
            with self.subTest(value=value):
                self.assert_refused(recovery.validate_record, record(schema_version=value))

    def test_settled_record_without_its_proof_is_refused(self) -> None:
        for state in ("applied", "verified-unapplied"):
            for proof in (None, *unfit_evidence().values()):
                with self.subTest(state=state, proof=proof):
                    self.assert_refused(recovery.validate_record, record(state, evidence=proof))

    def test_open_record_with_evidence_is_refused(self) -> None:
        for state in OPEN:
            with self.subTest(state):
                self.assert_refused(recovery.validate_record,
                                    record(state, evidence=evidence(), updated_at=SETTLED))

    def test_prepared_record_with_an_observed_effect_is_refused(self) -> None:
        self.assert_refused(recovery.validate_record,
                            record("prepared", observed_effect=known(digest("observation"))))

    def test_uncertain_record_with_an_observed_effect_is_refused(self) -> None:
        self.assert_refused(recovery.validate_record,
                            record("uncertain", observed_effect=known(digest("observation"))))

    def test_unapplied_record_with_an_observed_effect_is_refused(self) -> None:
        self.assert_refused(recovery.validate_record, record(
            "verified-unapplied", observed_effect=known(digest("observation"))))

    def test_unapplied_record_with_an_observed_effect_permits_no_submission(self) -> None:
        saved = record("verified-unapplied", observed_effect=known(digest("observation")))

        self.assert_refused(recovery.decide, request(saved=saved))

    def test_applied_record_without_an_observed_effect_is_refused(self) -> None:
        self.assert_refused(recovery.validate_record, record("applied", observed_effect=unknown()))

    def test_applied_record_with_the_effect_of_other_evidence_is_refused(self) -> None:
        other = known(digest("another observation"))

        self.assert_refused(recovery.validate_record, record("applied", observed_effect=other))

    def test_provider_operation_without_its_external_reference_is_refused(self) -> None:
        unmapped = operation(external_reference=unknown())

        self.assert_refused(recovery.validate_record, record(operation=unmapped))
        self.assert_refused(recovery.decide, request(operation=unmapped))


class UnreadableValueTests(RecoveryCase):
    """A value that cannot be copied or printed is refused like any other invalid value."""

    def test_nested_or_uncopyable_reason_is_not_prepared(self) -> None:
        for name, reason in (("nested", nested(500)), ("generator", (part for part in ()))):
            with self.subTest(name):
                self.assert_refused_unread(recovery.prepare, preparation(reason=reason))

    def test_nested_choice_is_refused_by_every_function(self) -> None:
        deep = nested(100_000)
        state = {**record(), "state": deep}
        kind = record(operation=operation(type=deep))
        calls: dict[str, tuple[Any, ...]] = {
            "purpose": (recovery.decide, request(purpose=deep)),
            "type in a request": (recovery.decide, request(operation=operation(type=deep))),
            "state in a request": (recovery.decide, request(saved=state)),
            "grant operation": (recovery.decide, request(grants={"submit": grant(operation=deep)})),
            "runtime state": (recovery.decide, request(runtime={**measurement(), "state": deep})),
            "receipt state": (recovery.decide,
                              check_request(receipt={**receipt(), "state": deep})),
            "validated state": (recovery.validate_record, state),
            "validated type": (recovery.validate_record, kind),
            "saved state": (recovery.transition, state, 1, "uncertain", None, NOW),
            "next state": (recovery.transition, record(), 1, deep, None, NOW),
            "mapped state": (recovery.map_reference, [state], REQUEST),
            "mapped type": (recovery.map_reference, [kind], REQUEST),
            "prepared type": (recovery.prepare, preparation(operation=operation(type=deep)))}
        for name, (call, *arguments) in calls.items():
            with self.subTest(name):
                self.assert_refused_unread(call, *arguments)

    def test_nested_value_in_any_field_or_argument_is_refused(self) -> None:
        deep = nested(100_000)
        for name in RECORD_FIELDS:
            with self.subTest(record=name):
                self.assert_refused_unread(recovery.validate_record, {**record(), name: deep})
        for name in preparation():
            with self.subTest(prepared=name):
                self.assert_refused_unread(recovery.prepare, preparation(**{name: deep}))
        for name in request():
            with self.subTest(request=name):
                self.assert_refused_unread(recovery.decide, {**request(), name: deep})
        for name in identity():
            with self.subTest(identity=name):
                self.assert_refused_unread(recovery.operation_key, {**identity(), name: deep})
        step = (record(), 1, "applied", evidence(), NOW)
        for position in range(len(step)):
            with self.subTest(argument=position):
                arguments = (*step[:position], deep, *step[position + 1:])
                self.assert_refused_unread(recovery.transition, *arguments)
        self.assert_refused_unread(recovery.map_reference, deep, REQUEST)
        self.assert_refused_unread(recovery.map_reference, [record()], deep)


def unfit_evidence() -> dict[str, Json]:
    """Return proofs that must not settle the operation, by what is wrong with them."""
    return {
        "not authoritative": evidence(authoritative=False),
        "another target": evidence(target="owner/sample#8:main"),
        "another payload": evidence(payload_digest=digest("another payload")),
        "another request": evidence(external_reference=known(REQUEST + "0")),
        "no request": evidence(external_reference=unknown()),
        "before the preparation": evidence(observed_at=ISSUED),
        "at the preparation": evidence(observed_at=PREPARED),
        "after the settlement": evidence(observed_at=NOW)}


class IdentityTests(RecoveryCase):
    def test_key_is_the_digest_of_the_canonical_identity(self) -> None:
        named = identity(task_id="aufgabe-ü")
        text = json.dumps(named, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

        self.assertEqual(recovery.operation_key(named), digest(text))

    def test_order_of_the_fields_does_not_change_the_key(self) -> None:
        reordered = dict(reversed(identity().items()))

        self.assertEqual(recovery.operation_key(reordered), recovery.operation_key(identity()))

    def test_every_field_changes_the_key(self) -> None:
        keys = {recovery.operation_key(identity(**{name: "other"})) for name in identity()}

        self.assertEqual(len(keys | {recovery.operation_key(identity())}), 7)

    def test_identity_with_another_field_set_has_no_key(self) -> None:
        self.assert_refused(recovery.operation_key, {**identity(), "further": "x"})
        self.assert_refused(recovery.operation_key, {"attempt_id": "1", "operation_id": "1"})

    def test_proof_for_one_role_leaves_the_record_of_the_other_role_pending(self) -> None:
        first = record("uncertain", "worker", identity=identity(role="implementer"))
        second = record("uncertain", "worker", identity=identity(role="reviewer"))
        before = json.dumps(second)

        settled = recovery.transition(first, 2, "applied", evidence("worker"), NOW)

        self.assertNotEqual(recovery.operation_key(first["identity"]),
                            recovery.operation_key(second["identity"]))
        self.assertEqual(settled["state"], "applied")
        self.assertEqual(json.dumps(second), before)
        self.assert_decision(request("worker", second), "stop", "effect_unknown", "read_back")


class PreparationTests(RecoveryCase):
    def test_prepared_record_is_the_first_revision_with_the_supplied_facts(self) -> None:
        fields = preparation()

        saved = recovery.prepare(fields)

        recovery.validate_record(saved)
        self.assertEqual({name: saved[name] for name in fields}, fields)
        self.assertEqual((saved["revision"], saved["state"], saved["evidence"], saved["updated_at"]),
                         (1, "prepared", None, PREPARED))
        self.assertIsNone(saved["observed_effect"]["value"])

    def test_equal_fields_give_the_equal_record(self) -> None:
        self.assertEqual(recovery.prepare(preparation()), recovery.prepare(preparation()))

    def test_fields_that_the_module_sets_cannot_be_supplied(self) -> None:
        for name in SET_BY_PREPARE:
            with self.subTest(name):
                self.assert_refused(recovery.prepare,
                                    {**preparation(), name: record("applied")[name]})

    def test_missing_or_invalid_field_is_refused(self) -> None:
        for name in preparation():
            with self.subTest(missing=name):
                fields = preparation()
                del fields[name]
                self.assert_refused(recovery.prepare, fields)
        self.assert_refused(recovery.prepare, preparation(identity=identity(role="")))
        self.assert_refused(recovery.prepare, None)

    def test_prepared_record_shares_no_part_with_the_supplied_fields(self) -> None:
        fields = preparation()
        saved = recovery.prepare(fields)

        saved["identity"]["role"] = "changed"
        saved["obligations"].clear()

        self.assertEqual(fields, preparation())

    def test_new_attempt_names_its_predecessor_and_never_itself(self) -> None:
        first = recovery.operation_key(identity())
        following = identity(attempt_id="request-1.2")

        saved = recovery.prepare(preparation(identity=following, lineage=first))

        self.assertEqual(saved["lineage"], first)
        self.assertNotEqual(recovery.operation_key(saved["identity"]), first)
        self.assert_refused(recovery.prepare, preparation(lineage=first))


class TransitionTests(RecoveryCase):
    STEPS = {("prepared", "uncertain"), ("prepared", "applied"),
             ("prepared", "verified-unapplied"), ("uncertain", "applied"),
             ("uncertain", "verified-unapplied")}

    def proof(self, state: str) -> Json | None:
        """Return evidence that is new enough also for a step from a settled record."""
        return None if state in OPEN else evidence(observed_at="2026-01-31T10:25:00Z")

    def test_only_the_recorded_steps_are_possible(self) -> None:
        for before, after in itertools.product(STATES, STATES):
            with self.subTest(before=before, after=after):
                saved = record(before)
                arguments = saved, saved["revision"], after, self.proof(after), NOW
                if (before, after) not in self.STEPS:
                    self.assert_refused(recovery.transition, *arguments)
                    continue
                moved = recovery.transition(*arguments)
                recovery.validate_record(moved)
                self.assertEqual((moved["state"], moved["revision"], moved["evidence"],
                                  moved["updated_at"]),
                                 (after, saved["revision"] + 1, self.proof(after), NOW))

    def test_step_changes_nothing_else_and_leaves_the_saved_record_alone(self) -> None:
        changing = {"state", "revision", "evidence", "updated_at", "observed_effect"}
        for state in ("uncertain", "applied", "verified-unapplied"):
            with self.subTest(state):
                saved = record()
                moved = recovery.transition(saved, 1, state, self.proof(state), NOW)
                self.assertEqual(saved, record())
                for name in RECORD_FIELDS - changing:
                    self.assertEqual(moved[name], saved[name], msg=name)

    def test_result_shares_no_part_with_the_record_or_the_evidence(self) -> None:
        for state in ("uncertain", "applied", "verified-unapplied"):
            with self.subTest(state):
                saved, proof = record(), self.proof(state)
                moved = recovery.transition(saved, 1, state, proof, NOW)
                self.assertFalse(parts(moved) & (parts(saved) | parts(proof)))
                repeated = recovery.transition(moved, 1, state, proof, NOW)
                self.assertFalse(parts(repeated) & (parts(moved) | parts(proof)))

    def test_only_an_applied_record_reports_an_observed_effect(self) -> None:
        proof = evidence()
        applied = recovery.transition(record(), 1, "applied", proof, NOW)
        unapplied = recovery.transition(record(), 1, "verified-unapplied", proof, NOW)

        self.assertEqual(applied["observed_effect"], known(proof["digest"]))
        self.assertIsNone(unapplied["observed_effect"]["value"])

    def test_unfit_evidence_never_settles_an_unknown_outcome(self) -> None:
        # The settlement happens before the time of the last proof.
        for before, after in itertools.product(OPEN, ("applied", "verified-unapplied")):
            for name, proof in {**unfit_evidence(), "none": None}.items():
                with self.subTest(before=before, after=after, proof=name):
                    saved = record(before)
                    self.assert_refused(recovery.transition, saved, saved["revision"], after, proof,
                                        SETTLED)

    def test_evidence_from_before_the_last_saved_step_does_not_settle(self) -> None:
        saved = record("uncertain")
        for observed_at in ("2026-01-31T10:10:30Z", UNCERTAIN):
            for state in ("applied", "verified-unapplied"):
                with self.subTest(state=state, observed_at=observed_at):
                    self.assert_refused(recovery.transition, saved, 2, state,
                                        evidence(observed_at=observed_at), NOW)

    def test_fractions_of_a_second_order_the_observation(self) -> None:
        saved = record(prepared_at="2026-01-31T10:10:00.5Z", updated_at="2026-01-31T10:10:00.5Z")

        for observed_at in ("2026-01-31T10:10:00Z", "2026-01-31T10:10:00.45Z",
                            "2026-01-31T10:10:00.500Z"):
            with self.subTest(observed_at):
                self.assert_refused(recovery.transition, saved, 1, "applied",
                                    evidence(observed_at=observed_at), NOW)
        moved = recovery.transition(saved, 1, "applied",
                                    evidence(observed_at="2026-01-31T10:10:00.51Z"), NOW)
        self.assertEqual(moved["state"], "applied")

    def test_uncertain_state_takes_no_evidence(self) -> None:
        self.assert_refused(recovery.transition, record(), 1, "uncertain", evidence(), NOW)

    def test_operation_without_an_external_request_settles_by_target_and_payload(self) -> None:
        saved = record("uncertain", "worker")
        other_reason = evidence("worker", external_reference=unknown("the host has none"))

        moved = recovery.transition(saved, 2, "applied", other_reason, NOW)

        self.assertEqual(moved["state"], "applied")
        self.assert_refused(recovery.transition, saved, 2, "applied",
                            evidence("worker", external_reference=known(REQUEST)), NOW)

    def test_wrong_revision_is_a_conflict(self) -> None:
        saved = record("uncertain")
        for revision in (1, 3, 99):
            with self.subTest(revision):
                self.assert_refused(recovery.transition, saved, revision, "applied", evidence(), NOW,
                                    code="revision-conflict")
        for revision in (0, True, "2", None):
            with self.subTest(revision):
                self.assert_refused(recovery.transition, saved, revision, "applied", evidence(), NOW)

    def test_equal_repeat_returns_the_saved_record(self) -> None:
        later = "2026-01-31T10:45:00Z"
        for state in ("uncertain", "applied", "verified-unapplied"):
            with self.subTest(state):
                saved = recovery.transition(record(), 1, state, self.proof(state), NOW)
                self.assertEqual(
                    recovery.transition(saved, 1, state, self.proof(state), later), saved)

    def test_other_content_at_a_saved_revision_is_a_conflict(self) -> None:
        saved = recovery.transition(record(), 1, "applied", evidence(), NOW)
        others = (("applied", evidence(reference="observations/2")),
                  ("verified-unapplied", evidence()), ("uncertain", None))
        for state, proof in others:
            with self.subTest(state=state, proof=proof):
                self.assert_refused(recovery.transition, saved, 1, state, proof, NOW,
                                    code="revision-conflict")

    def test_time_before_the_saved_record_is_refused(self) -> None:
        saved = record("uncertain", updated_at=NOW)

        self.assert_refused(recovery.transition, saved, 2, "applied", evidence(), SETTLED)
        self.assert_refused(recovery.transition, record(), 1, "uncertain", None, ISSUED)

    def test_invalid_argument_is_refused(self) -> None:
        self.assert_refused(recovery.transition, record(), 1, "failed", None, NOW)
        self.assert_refused(recovery.transition, record(), 1, "uncertain", None, "now")
        self.assert_refused(recovery.transition, {**record(), "schema_version": 2}, 1, "uncertain",
                            None, NOW, code="unsupported-version")


class ReferenceTests(RecoveryCase):
    def test_reference_names_its_only_record_in_any_order(self) -> None:
        wanted = record()
        other = record(identity=identity(operation_id="request-2"),
                       operation=operation(external_reference=known("merge:other")))
        worker = record(kind="worker", identity=identity(role="implementer"))
        for records in itertools.permutations((wanted, other, worker)):
            self.assertEqual(recovery.map_reference(list(records), REQUEST), wanted)

    def test_mapped_record_shares_no_part_with_the_supplied_one(self) -> None:
        saved = record("applied")

        self.assertFalse(parts(recovery.map_reference([saved], REQUEST)) & parts(saved))

    def test_reference_without_a_record_is_missing(self) -> None:
        for records in ([], [record(kind="worker")]):
            with self.subTest(count=len(records)):
                self.assert_refused(recovery.map_reference, records, REQUEST, code="reference-missing")

    def test_reference_of_two_records_is_ambiguous(self) -> None:
        records = [record("verified-unapplied"),
                   record(identity=identity(attempt_id="request-1.2"))]

        self.assert_refused(recovery.map_reference, records, REQUEST, code="reference-ambiguous")

    def test_invalid_argument_is_refused(self) -> None:
        self.assert_refused(recovery.map_reference, [record()], "")
        self.assert_refused(recovery.map_reference, [record(), {}], REQUEST)
        self.assert_refused(recovery.map_reference, record(), REQUEST)


# Every value of the facts that decide, under the name of the value.

SUBMIT_GRANTS: dict[str, Json | None] = {
    "valid": grant(), "grant_missing": None,
    "grant_not_started": grant(issued_at="2026-01-31T10:30:01Z"),
    "grant_expired": grant(expires_at=NOW), "grant_revoked": grant(revoked=True),
    "grant_mismatch": grant(target="owner/sample#8:main"),
    "grant_used": grant(grant_id="grant-of-another-request")}
READ_BACK_GRANTS: dict[str, Json | None] = {
    "valid": grant("read-back"), "missing": None, "expired": grant("read-back", expires_at=NOW)}
RUNTIMES: dict[str, Json | None] = {
    "unchanged": measurement(), "changed": measurement("changed"),
    "unknown": measurement("unknown"), "unmeasured": None}
FUNDS: dict[str, tuple[str, Json]] = {
    "ordinary": ("ordinary", unknown()), "protective": ("protective", known("0")),
    "research": ("research", known("0.01")), "reservation_unknown": ("research", unknown()),
    "reservation_exhausted": ("research", known("0.00"))}
SNAPSHOTS: dict[str, Json] = {
    "equal": snapshot(), "changed": snapshot(dependencies=known(digest("later"))),
    "unknown": snapshot(dependencies=unknown())}
RECEIPTS: dict[str, Json | None] = {
    "missing": None, **{state: receipt(state) for state in ("usable", "damaged", "conflicting",
                                                           "refused")}}


class Case(NamedTuple):
    """The named facts of one combination and what the function returned for them."""
    facts: Json
    result: Json


def combinations(**axes: Any) -> Iterator[Json]:
    for values in itertools.product(*axes.values()):
        yield dict(zip(axes, values))


@functools.cache
def effect_cases(kind: str) -> list[Case]:
    """Decide every combination of state, grant, limit and evidence of one effect."""
    records = {None: None, **{state: record(state, kind) for state in STATES}}
    cases = []
    for facts in combinations(state=records, submit=SUBMIT_GRANTS, read_back=READ_BACK_GRANTS,
                              runtime=RUNTIMES, attempts=(1, 2, 3), funds=FUNDS):
        if facts["state"] is None:
            if facts["attempts"] > 1:
                continue
            facts["attempts"] = 0
        purpose, remaining = FUNDS[facts["funds"]]
        asked = request(
            kind, records[facts["state"]], runtime=RUNTIMES[facts["runtime"]],
            grants={"submit": SUBMIT_GRANTS[facts["submit"]],
                    "read_back": READ_BACK_GRANTS[facts["read_back"]]},
            counters={"attempts": facts["attempts"]}, purpose=purpose,
            remaining_reservation=remaining, used_grant_ids=["grant-of-another-request"])
        cases.append(Case({**facts, "kind": kind}, recovery.decide(asked)))
    return cases


@functools.cache
def check_cases() -> list[Case]:
    """Decide every combination of record, receipt, snapshot, limits and permission of a check."""
    records = {None: None, **{state: record(state, "check") for state in STATES}}
    cases = []
    for facts in combinations(state=records, receipt=RECEIPTS, snapshot=SNAPSHOTS,
                              launches=(0, 1, 2, 3), input_changes=(0, 1, 2), new_risk=(False, True),
                              runtime=("unchanged", "changed", "unmeasured"),
                              permission=(("ordinary", "grant_missing"), ("research", "valid"),
                                          ("research", "grant_missing"))):
        funds, submit = facts.pop("permission")
        purpose, remaining = FUNDS[funds]
        asked = request(
            "check", records[facts["state"]], receipt=RECEIPTS[facts["receipt"]],
            snapshot=SNAPSHOTS[facts["snapshot"]], runtime=RUNTIMES[facts["runtime"]],
            counters={"launches": facts["launches"], "input_changes": facts["input_changes"]},
            new_risk=facts["new_risk"], purpose=purpose, remaining_reservation=remaining,
            grants={"submit": SUBMIT_GRANTS[submit], "read_back": None})
        cases.append(Case({**facts, "funds": funds, "submit": submit, "kind": "check"},
                          recovery.decide(asked)))
    return cases


def runtime_stop(facts: Json) -> tuple[str, str, str] | None:
    if facts["runtime"] == "unchanged":
        return None
    reason = "runtime_changed" if facts["runtime"] == "changed" else "runtime_unknown"
    return "stop", reason, "restore_runtime"


def permission_stop(facts: Json) -> tuple[str, str, str] | None:
    if facts["funds"].startswith("reservation"):
        return "stop", facts["funds"], "owner_decision"
    if (facts["kind"] == "provider" or facts["funds"] == "research") and facts["submit"] != "valid":
        return "stop", facts["submit"], "obtain_submit_grant"
    return None


def expected_for_effect(facts: Json) -> tuple[str, str, str]:
    """Read the recorded rows for a worker or provider operation from the top."""
    if facts["state"] in OPEN:
        readable = facts["kind"] == "worker" or facts["read_back"] == "valid"
        return "stop", "effect_unknown", "read_back" if readable else "obtain_read_back_grant"
    stopped = runtime_stop(facts)
    if stopped:
        return stopped
    if facts["state"] == "applied":
        return "reuse", "effect_applied", "continue"
    stopped = permission_stop(facts)
    if stopped:
        return stopped
    if facts["kind"] == "provider" and facts["attempts"] == 3:
        return "stop", "attempt_limit", "owner_decision"
    return "rerun", "retry_authorized" if facts["state"] else "first_attempt", "submit"


def reuse_obstacle(facts: Json) -> str | None:
    """Return the first recorded reason against reuse of a receipt."""
    # A receipt cannot come from a launch that provably did not happen.
    held = "missing" if facts["state"] == "verified-unapplied" and (
        facts["receipt"] == "usable") else facts["receipt"]
    if held != "usable":
        return f"receipt_{held}"
    if facts["state"] is None:
        return "snapshot_unknown"
    if facts["snapshot"] != "equal":
        return f"snapshot_{facts['snapshot']}"
    return "new_risk" if facts["new_risk"] else None


def expected_for_check(facts: Json) -> tuple[str, str, str]:
    """Read the recorded rows for a check from the top."""
    vanished = facts["launches"] > 0 and facts["state"] is None and facts["receipt"] == "missing"
    if vanished or (facts["state"] in OPEN and facts["receipt"] != "usable"):
        return "stop", "launch_uncertain", "record_blocker"
    stopped = runtime_stop(facts) or permission_stop(facts)
    if stopped:
        return stopped
    if facts["input_changes"] >= 2:
        return "stop", "inputs_changed_again", "record_blocker"
    obstacle = reuse_obstacle(facts)
    if obstacle is None:
        return "reuse", "receipt_current", "continue"
    if facts["launches"] >= 2:
        return "stop", "launch_limit", "record_blocker"
    return "rerun", obstacle, "run_check"


class CombinationTests(RecoveryCase):
    def assert_cases(self, cases: list[Case], holds: Callable[[Json, Json], bool]) -> None:
        """Expect a property of every case and show the first cases without it."""
        broken = [case for case in cases if not holds(case.facts, case.result)]
        self.assertEqual(broken[:3], [], msg=f"{len(broken)} of {len(cases)} cases")

    def effects(self) -> list[Case]:
        return effect_cases("provider") + effect_cases("worker")

    def test_unknown_outcome_never_permits_a_new_attempt(self) -> None:
        opened = [case for case in self.effects() if case.facts["state"] in OPEN]
        self.assertGreater(len(opened), 0)
        self.assert_cases(opened, lambda facts, result: (
            result["decision"], result["reason"], result["submission_allowed"])
            == ("stop", "effect_unknown", False))

    def test_submission_needs_every_condition_at_once(self) -> None:
        def permitted(facts: Json) -> bool:
            funded = not facts["funds"].startswith("reservation")
            granted = facts["submit"] == "valid" or (
                facts["kind"] == "worker" and facts["funds"] != "research")
            within = facts["kind"] == "worker" or facts["attempts"] < 3
            return (facts["state"] in (None, "verified-unapplied") and within and granted and funded
                    and facts["runtime"] == "unchanged")

        self.assertTrue({permitted(case.facts) for case in self.effects()} == {True, False})
        self.assert_cases(self.effects(), lambda facts, result: (
            result["submission_allowed"] is permitted(facts)
            and (result["decision"] == "rerun") is permitted(facts)))

    def test_every_effect_combination_gives_the_first_recorded_row(self) -> None:
        self.assert_cases(self.effects(), lambda facts, result: expected_for_effect(facts) == (
            result["decision"], result["reason"], result["next_action"]))

    def test_every_check_combination_gives_the_first_recorded_row(self) -> None:
        self.assert_cases(check_cases(), lambda facts, result: expected_for_check(facts) == (
            result["decision"], result["reason"], result["next_action"]))

    def test_check_never_runs_past_a_limit_or_an_uncertain_launch(self) -> None:
        def blocked(facts: Json) -> bool:
            uncertain = facts["state"] in OPEN and facts["receipt"] != "usable"
            return uncertain or facts["launches"] >= 2 or facts["input_changes"] >= 2

        self.assert_cases(check_cases(), lambda facts, result: (
            not blocked(facts) or result["decision"] != "rerun"))

    def test_read_back_needs_only_an_open_provider_effect_and_its_grant(self) -> None:
        self.assert_cases(self.effects() + check_cases(), lambda facts, result: (
            result["read_back_allowed"] is (facts["kind"] == "provider" and facts["state"] in OPEN
                                            and facts["read_back"] == "valid")))

    def test_every_result_has_all_fields_and_the_key_of_its_record(self) -> None:
        key = recovery.operation_key(identity())

        def complete(facts: Json, result: Json) -> bool:
            reference = {"effect_applied": "observations/1",
                         "receipt_current": "receipts/1"}.get(result["reason"])
            full = facts.get("receipt") == "damaged" or facts.get("new_risk", False)
            return result == {
                **result, "schema_version": 1, "kind": "recovery_decision", "reference": reference,
                "operation_key": key if facts["state"] else None,
                "submission_allowed": result["next_action"] == "submit",
                "review_scope": "full" if full else "helper"} and result.keys() == RESULT_FIELDS

        self.assert_cases(self.effects() + check_cases(), complete)


class VanishedLaunchTests(RecoveryCase):
    """A launch is counted, but neither a record nor a receipt of it exists."""

    def test_counted_launch_that_left_nothing_stops_the_check(self) -> None:
        for launches, runtime in itertools.product((1, 2), RUNTIMES.values()):
            with self.subTest(launches=launches, runtime=runtime and runtime["state"]):
                asked = request("check", counters={"launches": launches}, runtime=runtime)
                result = self.assert_decision(asked, "stop", "launch_uncertain", "record_blocker")
                self.assertIsNone(result["operation_key"])

    def test_check_without_a_counted_launch_or_with_a_trace_of_it_still_runs(self) -> None:
        self.assert_decision(request("check"), "rerun", "receipt_missing", "run_check")
        launched = {"launches": 1}
        for held, reason in (("usable", "snapshot_unknown"), ("damaged", "receipt_damaged"),
                             ("conflicting", "receipt_conflicting"), ("refused", "receipt_refused")):
            with self.subTest(receipt=held):
                asked = request("check", receipt=receipt(held), counters=launched)
                self.assert_decision(asked, "rerun", reason, "run_check")
        for state in ("applied", "verified-unapplied"):
            with self.subTest(state=state):
                asked = request("check", record(state, "check"), counters=launched)
                self.assert_decision(asked, "rerun", "receipt_missing", "run_check")

    def test_counted_launch_of_a_check_does_not_stop_another_operation(self) -> None:
        for kind in ("provider", "worker"):
            with self.subTest(kind):
                self.assert_decision(request(kind, counters={"launches": 1}),
                                     "rerun", "first_attempt", "submit")


class EffectDecisionTests(RecoveryCase):
    def test_only_fit_evidence_leads_from_an_unknown_outcome_to_a_new_attempt(self) -> None:
        opened = record("uncertain")
        stopped = self.assert_decision(request(saved=opened), "stop", "effect_unknown", "read_back")
        self.assertTrue(stopped["read_back_allowed"])
        self.assert_refused(recovery.transition, opened, 2, "verified-unapplied",
                            evidence(authoritative=False), NOW)

        settled = recovery.transition(opened, 2, "verified-unapplied", evidence(), NOW)

        self.assert_decision(request(saved=settled, grants={"submit": None}),
                             "stop", "grant_missing", "obtain_submit_grant")
        allowed = self.assert_decision(request(saved=settled), "rerun", "retry_authorized", "submit")
        self.assertTrue(allowed["submission_allowed"])

    def test_unusable_submit_grant_stops_an_unapplied_operation(self) -> None:
        for reason in set(SUBMIT_GRANTS) - {"valid"}:
            with self.subTest(reason):
                asked = request(saved=record("verified-unapplied"),
                                grants={"submit": SUBMIT_GRANTS[reason]},
                                used_grant_ids=["grant-of-another-request"])
                result = self.assert_decision(asked, "stop", reason, "obtain_submit_grant")
                self.assertFalse(result["submission_allowed"])
                self.assertEqual(result["operation_key"], recovery.operation_key(identity()))

    def test_expired_submit_grant_keeps_the_pending_key_and_the_read_back(self) -> None:
        asked = request(saved=record("uncertain"), runtime=None,
                        grants={"submit": SUBMIT_GRANTS["grant_expired"]})

        result = self.assert_decision(asked, "stop", "effect_unknown", "read_back")

        self.assertEqual(result["operation_key"], recovery.operation_key(identity()))
        self.assertEqual((result["submission_allowed"], result["read_back_allowed"]), (False, True))

    def test_read_back_grant_never_allows_a_submission(self) -> None:
        for saved in (None, record("verified-unapplied")):
            with self.subTest(first=saved is None):
                asked = request(saved=saved, grants={"submit": grant("read-back")})
                self.assert_decision(asked, "stop", "grant_mismatch", "obtain_submit_grant")

    def test_submit_grant_never_allows_a_read_back(self) -> None:
        asked = request(saved=record(), grants={"read_back": grant()})

        result = self.assert_decision(asked, "stop", "effect_unknown", "obtain_read_back_grant")

        self.assertFalse(result["read_back_allowed"])

    def test_grant_counts_only_for_its_project_target_and_policy(self) -> None:
        for name, value in (("project_id", "other-project"), ("target", "owner/sample#8:main"),
                            ("policy_generation", POLICY + 1)):
            with self.subTest(name):
                refused = request(grants={"submit": grant(**{name: value})})
                self.assert_decision(refused, "stop", "grant_mismatch", "obtain_submit_grant")
                reading = request(saved=record(),
                                  grants={"read_back": grant("read-back", **{name: value})})
                self.assert_decision(reading, "stop", "effect_unknown", "obtain_read_back_grant")
        self.assert_decision(request(policy_generation=unknown()),
                             "stop", "grant_mismatch", "obtain_submit_grant")

    def test_grant_counts_from_its_issue_until_just_before_its_end(self) -> None:
        moments = ((ISSUED, True), ("2026-01-31T09:59:59.9Z", False),
                   ("2026-01-31T10:59:59.9Z", True), (EXPIRES, False),
                   ("2026-01-31T11:00:00.0Z", False), ("2026-01-31T11:00:01Z", False))
        for now, counts in moments:
            with self.subTest(now):
                self.assertIs(recovery.decide(request(now=now))["submission_allowed"], counts)
                reading = recovery.decide(request(saved=record(), now=now))
                self.assertIs(reading["read_back_allowed"], counts)

    def test_revoked_or_not_started_read_back_grant_allows_no_read(self) -> None:
        for changes in ({"revoked": True}, {"issued_at": "2026-01-31T10:30:01Z"}):
            with self.subTest(changes):
                asked = request(saved=record(), grants={"read_back": grant("read-back", **changes)})
                self.assert_decision(asked, "stop", "effect_unknown", "obtain_read_back_grant")

    def test_grant_of_the_saved_attempt_is_used_even_if_the_list_omits_it(self) -> None:
        repeated = grant(grant_id="grant-of-attempt-1")
        asked = request(saved=record("verified-unapplied"), grants={"submit": repeated})

        self.assert_decision(asked, "stop", "grant_used", "obtain_submit_grant")

    def test_read_back_grant_can_be_used_again(self) -> None:
        asked = request(saved=record(), used_grant_ids=[grant("read-back")["grant_id"]])

        self.assertTrue(recovery.decide(asked)["read_back_allowed"])

    def test_protective_request_needs_a_submit_grant_too(self) -> None:
        asked = request(purpose="protective", grants={"submit": None})

        self.assert_decision(asked, "stop", "grant_missing", "obtain_submit_grant")

    def test_runtime_is_compared_with_the_pin_of_the_saved_attempt(self) -> None:
        moved = measurement(pin_digest=OTHER_PIN)
        for kind, state in itertools.product(("provider", "worker"),
                                             ("applied", "verified-unapplied")):
            with self.subTest(kind=kind, state=state):
                saved = record(state, kind)
                self.assert_decision(request(kind, saved, runtime=moved),
                                     "stop", "runtime_changed", "restore_runtime")
                self.assert_decision(request(kind, {**saved, "pin": unknown()}),
                                     "stop", "runtime_unknown", "restore_runtime")

    def test_unknown_runtime_stops_an_applied_record_without_losing_its_key(self) -> None:
        result = self.assert_decision(request(saved=record("applied"), runtime=None),
                                      "stop", "runtime_unknown", "restore_runtime")

        self.assertEqual(result["operation_key"], recovery.operation_key(identity()))
        self.assertIsNone(result["reference"])

    def test_effect_of_an_earlier_payload_is_not_requested_again(self) -> None:
        replanned = operation(payload_digest=digest("payload on a later base"))

        self.assert_decision(request(saved=record("applied"), operation=replanned),
                             "reuse", "effect_applied", "continue")
        self.assert_decision(request(saved=record("uncertain"), operation=replanned),
                             "stop", "effect_unknown", "read_back")

    def test_facts_that_hide_an_earlier_attempt_are_refused(self) -> None:
        self.assert_refused(recovery.decide, request(counters={"attempts": 1}))
        self.assert_refused(recovery.decide, request("worker", counters={"attempts": 1}))
        self.assert_refused(recovery.decide, request(saved=record("verified-unapplied"),
                                                     counters={"attempts": 0}))

    def test_record_of_another_operation_is_refused(self) -> None:
        others = (
            record("verified-unapplied", "worker"),
            record("verified-unapplied", identity=identity(project_id="other-project")),
            record("uncertain", operation=operation(target="owner/sample#8:main")),
            record("uncertain", operation=operation(external_reference=known("merge:other"))))
        for saved in others:
            with self.subTest(saved=saved["operation"], identity=saved["identity"]):
                self.assert_refused(recovery.decide, request(saved=saved))
        for kind in ("check", "provider"):
            with self.subTest(kind=kind):
                self.assert_refused(recovery.decide,
                                    request("worker", record("verified-unapplied", kind)))


class CheckDecisionTests(RecoveryCase):
    def test_equal_snapshot_reuses_the_validated_receipt(self) -> None:
        result = self.assert_decision(check_request(counters={"launches": 2}),
                                      "reuse", "receipt_current", "continue")

        self.assertEqual(result["reference"], "receipts/1")

    def test_each_changed_field_runs_the_check_again_within_the_launch_limit(self) -> None:
        for name in SNAPSHOT_FIELDS:
            earlier = known(OTHER_PIN if name == "runtime" else digest("earlier"))
            saved = record("applied", "check", snapshot=snapshot(**{name: earlier}))
            for launches, expected in ((0, ("rerun", "snapshot_changed", "run_check")),
                                       (1, ("rerun", "snapshot_changed", "run_check")),
                                       (2, ("stop", "launch_limit", "record_blocker"))):
                with self.subTest(name=name, launches=launches):
                    asked = check_request(record=saved, counters={"launches": launches})
                    self.assert_decision(asked, *expected)

    def test_receipt_of_another_pin_leads_to_a_fresh_check(self) -> None:
        saved = record("applied", "check", snapshot=snapshot(runtime=known(OTHER_PIN)),
                       pin=known({"digest": OTHER_PIN, "release": "release-0"}))

        self.assert_decision(check_request(record=saved), "rerun", "snapshot_changed", "run_check")

    def test_snapshot_that_names_another_pin_than_the_measurement_disables_reuse(self) -> None:
        asked = check_request(runtime=measurement(pin_digest=OTHER_PIN))

        self.assert_decision(asked, "rerun", "snapshot_changed", "run_check")

    def test_changed_or_unknown_policy_generation_disables_reuse(self) -> None:
        self.assert_decision(check_request(policy_generation=known(POLICY + 1)),
                             "rerun", "snapshot_changed", "run_check")
        self.assert_decision(check_request(policy_generation=unknown()),
                             "rerun", "snapshot_unknown", "run_check")

    def test_unknown_field_on_either_or_both_sides_disables_reuse(self) -> None:
        for name in SNAPSHOT_FIELDS:
            hidden = snapshot(**{name: unknown()})
            saved = record("applied", "check", snapshot=hidden)
            for asked in (check_request(snapshot=hidden), check_request(record=saved),
                          check_request(record=saved, snapshot=hidden)):
                with self.subTest(name):
                    self.assert_decision(asked, "rerun", "snapshot_unknown", "run_check")

    def test_measurements_change_no_decision(self) -> None:
        cached = {"coverage": known("token cache hit"), "duration": known(0),
                  "expense_references": ["expenses/token-cache-hit"]}
        for changes in ({}, {"snapshot": SNAPSHOTS["changed"]},
                        {"snapshot": SNAPSHOTS["changed"], "counters": {"launches": 2}}):
            with self.subTest(changes):
                saved = record("applied", "check", measurements=cached)
                self.assertEqual(recovery.decide(check_request(**changes, record=saved)),
                                 recovery.decide(check_request(**changes)))

    def test_damaged_receipt_or_new_risk_widens_the_review_and_refuses_reuse(self) -> None:
        for changes, reason in (({"receipt": receipt("damaged")}, "receipt_damaged"),
                                ({"new_risk": True}, "new_risk")):
            with self.subTest(reason):
                result = self.assert_decision(check_request(**changes), "rerun", reason, "run_check")
                self.assertEqual(result["review_scope"], "full")
                limited = check_request(**changes, counters={"launches": 2})
                result = self.assert_decision(limited, "stop", "launch_limit", "record_blocker")
                self.assertEqual(result["review_scope"], "full")

    def test_uncertain_launch_stops_even_when_launches_are_left(self) -> None:
        for state, held in itertools.product(OPEN, set(RECEIPTS) - {"usable"}):
            with self.subTest(state=state, receipt=held):
                asked = check_request(state, receipt=RECEIPTS[held])
                result = self.assert_decision(asked, "stop", "launch_uncertain", "record_blocker")
                self.assertEqual(result["operation_key"], recovery.operation_key(identity()))

    def test_second_input_change_blocks_every_launch(self) -> None:
        self.assert_decision(check_request(snapshot=SNAPSHOTS["changed"],
                                           counters={"launches": 1, "input_changes": 1}),
                             "rerun", "snapshot_changed", "run_check")

        for launches in (0, 1, 2):
            with self.subTest(launches):
                asked = check_request(snapshot=SNAPSHOTS["changed"],
                                      counters={"launches": launches, "input_changes": 2})
                result = self.assert_decision(asked, "stop", "inputs_changed_again",
                                              "record_blocker")
                self.assertFalse(result["submission_allowed"])


class RequestShapeTests(RecoveryCase):
    def test_equal_facts_in_any_list_order_give_the_equal_result(self) -> None:
        def listed(step: int) -> Json:
            saved = record("verified-unapplied")
            saved["obligations"] = saved["obligations"][::step]
            saved["measurements"]["expense_references"] = ["expenses/1", "expenses/2"][::step]
            parts = [component(component_id=name) for name in ("helper", "rules")][::step]
            return request(saved=saved, used_grant_ids=["first", "second"][::step],
                           runtime=measurement(components=parts))

        self.assertEqual(recovery.decide(listed(1)), recovery.decide(listed(-1)))
        self.assertEqual(recovery.decide(listed(1)), recovery.decide(listed(1)))

    def test_decision_leaves_the_request_unchanged(self) -> None:
        for asked in (request(saved=record("uncertain")), check_request(), request()):
            before = copy.deepcopy(asked)
            recovery.decide(asked)
            self.assertEqual(asked, before)

    def test_missing_or_further_field_is_refused(self) -> None:
        places: Mapping[str, Callable[[Json], Json]] = {
            "request": lambda asked: asked, "operation": lambda asked: asked["operation"],
            "grants": lambda asked: asked["grants"], "grant": lambda asked: asked["grants"]["submit"],
            "authority": lambda asked: asked["grants"]["submit"]["authority"],
            "counters": lambda asked: asked["counters"], "receipt": lambda asked: asked["receipt"],
            "runtime": lambda asked: asked["runtime"], "snapshot": lambda asked: asked["snapshot"]}
        for place, find in places.items():
            for name in find(check_request()):
                with self.subTest(place=place, missing=name):
                    asked = copy.deepcopy(check_request())
                    del find(asked)[name]
                    self.assert_refused(recovery.decide, asked)
            with self.subTest(place=place, further=True):
                asked = copy.deepcopy(check_request())
                find(asked)["further"] = None
                self.assert_refused(recovery.decide, asked)

    def test_wrong_value_of_a_field_is_refused(self) -> None:
        wrong: list[Json] = [
            {"kind": "recovery_operation"}, {"project_id": ""}, {"used_grant_ids": None},
            {"used_grant_ids": [1]}, {"purpose": "urgent"}, {"new_risk": 1}, {"new_risk": None},
            {"now": "2026-01-31T10:30:00"}, {"now": None}, {"policy_generation": POLICY},
            {"remaining_reservation": known(5)}, {"remaining_reservation": known("-1")},
            {"remaining_reservation": known("NaN")}, {"runtime": measurement("fine")},
            {"runtime": measurement(pin_digest=None)},
            {"runtime": measurement(differences=measurement("changed")["differences"])},
            {"counters": {"attempts": -1}}, {"counters": {"attempts": True}},
            {"counters": {"attempts": 1.0}}, {"grants": {"submit": {}}},
            {"grants": {"submit": grant("merge")}}, {"grants": {"submit": grant(revoked="no")}},
            {"grants": {"submit": grant(grant_id="")}},
            {"grants": {"submit": grant(policy_generation=0)}},
            {"grants": {"submit": grant(expires_at="2026-01-31T11:00:00+01:00")}}]
        for changes in wrong:
            with self.subTest(changes=copy.deepcopy(changes)):
                self.assert_refused(recovery.decide,
                                    request(saved=record("verified-unapplied"), **changes))
        self.assert_refused(recovery.decide, check_request(receipt=receipt("lost")))
        self.assert_refused(recovery.decide, None)

    def test_row_of_the_measurement_without_its_documented_shape_is_refused(self) -> None:
        difference = measurement("changed")["differences"][0]
        wrong: dict[str, list[Any]] = {
            "components": [None, "helper", {**component(), "further": 1}, component(component_id=""),
                           component(state="fine"), component(state=nested(100_000))],
            "differences": [None, "helper", {**difference, "further": 1},
                            {**difference, "component_id": ""}, {**difference, "reason": "moved"},
                            {**difference, "reason": nested(100_000)}]}
        for field, row in (("components", component()), ("differences", difference)):
            recovery.decide(request(runtime=measurement("changed", **{field: [row]})))
            shorter = [{name: row[name] for name in row if name != missing} for missing in row]
            for number, broken in enumerate(wrong[field] + shorter):
                with self.subTest(field=field, number=number):
                    asked = request(runtime=measurement("changed", **{field: [broken]}))
                    self.assert_refused_unread(recovery.decide, asked)

    def test_measurement_with_each_documented_difference_is_accepted(self) -> None:
        reasons = {"changed": ("target_moved", "loaded_elsewhere", "bytes_changed",
                               "version_changed", "target_missing"),
                   "unknown": ("unreadable", "unmeasured")}
        for state, reason in ((state, reason) for state in reasons for reason in reasons[state]):
            with self.subTest(reason):
                difference = {**measurement("changed")["differences"][0], "reason": reason}
                found = measurement(state, components=[component(state=state)],
                                    differences=[difference])
                self.assert_decision(request(runtime=found), "stop", f"runtime_{state}",
                                     "restore_runtime")

    def test_unchanged_measurement_with_another_component_state_is_refused(self) -> None:
        for state in ("changed", "unknown"):
            with self.subTest(state):
                rows = [component(), component(component_id="rules", state=state)]
                self.assert_refused(recovery.decide, request(runtime=measurement(components=rows)))

    def test_receipt_for_anything_but_a_check_is_refused(self) -> None:
        for kind in ("provider", "worker"):
            with self.subTest(kind):
                self.assert_refused(recovery.decide, request(kind, receipt=receipt()))

    def test_other_version_of_any_part_is_named(self) -> None:
        later = {"schema_version": 2, "further": 1}
        for asked in ({**request(), **later},
                      request(saved={**record(), **later}),
                      request(runtime={**measurement(), **later}),
                      request(grants={"submit": {**grant(), **later}}),
                      request(saved=record(), grants={"read_back": {**grant("read-back"), **later}})):
            with self.subTest(kind=asked["kind"]):
                self.assert_refused(recovery.decide, asked, code="unsupported-version")


if __name__ == "__main__":
    unittest.main()
