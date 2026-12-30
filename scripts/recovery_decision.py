"""Decide after an interruption whether an operation is reused, runs again or stops.

The module is pure. It opens no file and uses no clock or network: the caller supplies the
record, every other fact and the time. An invalid argument raises ValueError and changes nothing.

A matching digest proves equal bytes and never who wrote them, so whoever can write the
records can also forge them.

What the caller has to ensure, because the facts cannot show it:

- The receipt in a request is the one of the launch that the record describes. A usable
  receipt of an earlier launch beside an open record would count as its evidence. A receipt
  that is not usable is supplied with its state, because a counted launch without a record
  and without any receipt may have started and stops the check.
- The record is the latest attempt of its operation, and the counters and used grants cover
  all earlier attempts.
- `map_reference` gets only the records that may be reconciled. Two attempts of one request
  share their external reference, so together they are ambiguous.
- Evidence is observed after the last step of the record was saved. An earlier observation
  may precede the request itself and is refused.

The rows of a runtime measurement are checked for their fields, their component, its state
and the reason. What was measured or pinned there is neither checked nor used.
"""
from __future__ import annotations

from collections.abc import Callable, Iterable
import copy
from datetime import datetime
import hashlib
import json
import re
from typing import Any

Json = dict[str, Any]
Verdict = tuple[str, str, str]

SCHEMA_VERSION = 1
MAXIMUM_ATTEMPTS = 3
MAXIMUM_LAUNCHES = 2
MAXIMUM_INPUT_CHANGES = 1
TYPES = ("worker", "check", "provider")
OPEN_STATES = ("prepared", "uncertain")
SETTLED_STATES = ("applied", "verified-unapplied")
PURPOSES = ("ordinary", "research", "protective")
RECEIPT_STATES = ("usable", "damaged", "conflicting", "refused")
RUNTIME_STATES = ("unchanged", "changed", "unknown")
DIFFERENCE_REASONS = ("target_moved", "loaded_elsewhere", "bytes_changed", "version_changed",
                      "target_missing", "unreadable", "unmeasured")
SNAPSHOT_FIELDS = ("inputs", "dependencies", "requirements", "policy", "command",
                   "environment", "runtime")
IDENTITY_FIELDS = ("project_id", "task_id", "assignment_id", "role", "attempt_id", "operation_id")

_DIGEST = re.compile(r"[0-9a-f]{64}")
_TIME = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})(?:\.([0-9]+))?Z")
_AMOUNT = re.compile(r"[0-9]+(?:\.[0-9]+)?")
_PREPARED_FIELDS = {"identity", "operation", "grant", "expected_effect", "snapshot",
                    "policy_generation", "artifact", "obligations", "repair_budget", "review", "pin",
                    "lineage", "cost_reference", "reason", "measurements", "prepared_at"}
_RECORD_FIELDS = _PREPARED_FIELDS | {"schema_version", "kind", "revision", "state",
                                     "observed_effect", "evidence", "updated_at"}
_REQUEST_FIELDS = {"schema_version", "kind", "project_id", "operation", "record", "used_grant_ids",
                   "snapshot", "policy_generation", "runtime", "receipt", "grants", "counters",
                   "purpose", "remaining_reservation", "new_risk", "now"}
_GRANT_FIELDS = {"schema_version", "kind", "grant_id", "operation", "project_id", "target",
                 "policy_generation", "issued_at", "expires_at", "revoked", "authority"}
_RUNTIME_FIELDS = {"schema_version", "kind", "state", "reason", "pin_digest", "release",
                   "components", "differences"}
_EVIDENCE_FIELDS = {"source", "reference", "digest", "authoritative", "target", "payload_digest",
                    "external_reference", "observed_at"}


def _require(holds: bool, message: str) -> None:
    if not holds:
        raise ValueError(message)


def _fields(value: Any, expected: Iterable[str]) -> None:
    _require(isinstance(value, dict) and value.keys() == set(expected),
             f"expected an object with the fields {sorted(expected)}")


def _text(value: Any) -> None:
    _require(isinstance(value, str) and bool(value.strip())
             and not re.search(r"[\x00-\x1f\x7f]", value), "expected a nonempty line of text")


def _choice(value: Any, choices: tuple[str, ...]) -> None:
    _require(isinstance(value, str) and value in choices,
             f"expected one of {choices}")


def _boolean(value: Any) -> None:
    _require(type(value) is bool, "expected true or false")


def _count(value: Any) -> None:
    _require(type(value) is int and value >= 0, "expected a nonnegative count")


def _positive(value: Any) -> None:
    _require(type(value) is int and value > 0, "expected a positive integer")


def _digest(value: Any) -> None:
    _require(isinstance(value, str) and _DIGEST.fullmatch(value) is not None,
             "expected a lowercase SHA-256 digest")


def _amount(value: Any) -> None:
    _require(isinstance(value, str) and _AMOUNT.fullmatch(value) is not None,
             "expected a decimal text")


def _time(value: Any) -> tuple[str, str]:
    """Return a sortable form of a UTC time after checking it."""
    match = _TIME.fullmatch(value) if isinstance(value, str) else None
    if match is None:
        raise ValueError("expected a UTC time such as 2026-01-31T00:00:00Z")
    datetime.fromisoformat(match[1])
    return match[1], (match[2] or "").rstrip("0")


def _list(value: Any, validate: Callable[[Any], None]) -> list[Any]:
    _require(isinstance(value, list), "expected a list")
    for item in value:
        validate(item)
    return value


def _unique(values: Iterable[Any]) -> None:
    items = list(values)
    _require(len(set(items)) == len(items), "repeated identity")


def _observation(value: Any, validate: Callable[[Any], object]) -> None:
    _fields(value, ("value", "reason"))
    _require((value["value"] is None) != (value["reason"] is None),
             "a null value requires a reason and a known value forbids it")
    if value["value"] is None:
        _text(value["reason"])
    else:
        validate(value["value"])


def _version(value: Any, kind: str) -> None:
    """Refuse another schema version before any other field is judged."""
    _require(isinstance(value, dict) and type(value.get("schema_version")) is int,
             "expected an object with an integer schema version")
    _require(value["schema_version"] == SCHEMA_VERSION, "unsupported-version")
    _require(value.get("kind") == kind, f"expected the kind {kind}")


def _reference(value: Any) -> None:
    _fields(value, ("reference", "digest"))
    _text(value["reference"])
    _digest(value["digest"])


def _identity(value: Any) -> None:
    _fields(value, IDENTITY_FIELDS)
    for part in value.values():
        _text(part)


def _operation(value: Any) -> None:
    _fields(value, ("type", "target", "payload_digest", "external_reference"))
    _choice(value["type"], TYPES)
    _text(value["target"])
    _digest(value["payload_digest"])
    _observation(value["external_reference"], _text)
    _require(value["type"] != "provider" or value["external_reference"]["value"] is not None,
             "a provider operation needs its external reference")


def _snapshot(value: Any) -> None:
    _fields(value, SNAPSHOT_FIELDS)
    for part in value.values():
        _observation(part, _digest)


def _saved_grant(value: Any) -> None:
    if value is not None:
        _fields(value, ("grant_id", "expires_at", "authority"))
        _text(value["grant_id"])
        _time(value["expires_at"])
        _reference(value["authority"])


def _obligation(value: Any) -> None:
    _fields(value, ("obligation_id", "role"))
    _text(value["obligation_id"])
    _text(value["role"])


def _slots(value: Any) -> None:
    _fields(value, ("used", "limit"))
    _count(value["used"])
    _count(value["limit"])
    _require(value["used"] <= value["limit"], "more slots used than the limit allows")


def _repair_budget(value: Any) -> None:
    _fields(value, ("local", "escalated"))
    _slots(value["local"])
    _slots(value["escalated"])


def _pin(value: Any) -> None:
    _fields(value, ("digest", "release"))
    _digest(value["digest"])
    _text(value["release"])


def _cost(value: Any) -> None:
    _fields(value, ("reference", "amount", "unit", "basis"))
    _amount(value["amount"])
    for name in ("reference", "unit", "basis"):
        _text(value[name])


def _measurements(value: Any) -> None:
    _fields(value, ("coverage", "duration", "expense_references"))
    _observation(value["coverage"], _text)
    _observation(value["duration"], _count)
    _unique(_list(value["expense_references"], _text))


def _evidence(value: Any) -> None:
    _fields(value, _EVIDENCE_FIELDS)
    for name in ("source", "reference", "target"):
        _text(value[name])
    _digest(value["digest"])
    _digest(value["payload_digest"])
    _boolean(value["authoritative"])
    _observation(value["external_reference"], _text)
    _time(value["observed_at"])


def _proves(evidence: Json, operation: Json) -> bool:
    return (evidence["authoritative"] and evidence["target"] == operation["target"]
            and evidence["payload_digest"] == operation["payload_digest"]
            and evidence["external_reference"]["value"] == operation["external_reference"]["value"])


def _settlement(record: Json) -> None:
    """The state, the evidence and the observed effect of a record have to agree."""
    evidence, effect = record["evidence"], record["observed_effect"]["value"]
    _require(record["state"] == "applied" or effect is None,
             "only an applied operation has an observed effect")
    if record["state"] in OPEN_STATES:
        _require(evidence is None, "an open operation has no evidence")
        return
    _evidence(evidence)
    _require(_proves(evidence, record["operation"]), "the evidence does not prove this operation")
    _require(record["state"] != "applied" or effect == evidence["digest"],
             "the observed effect is not the one of the evidence")
    _require(_time(record["prepared_at"]) < _time(evidence["observed_at"])
             <= _time(record["updated_at"]), "the evidence was not observed after the preparation")


def validate_record(record: Any) -> None:
    """Accept exactly one recovery record, or raise ValueError."""
    _version(record, "recovery_operation")
    _fields(record, _RECORD_FIELDS)
    _positive(record["revision"])
    _choice(record["state"], OPEN_STATES + SETTLED_STATES)
    _identity(record["identity"])
    _operation(record["operation"])
    _saved_grant(record["grant"])
    _snapshot(record["snapshot"])
    for name, validate in (("expected_effect", _digest), ("observed_effect", _digest),
                           ("policy_generation", _positive), ("artifact", _reference),
                           ("repair_budget", _repair_budget), ("review", _text), ("pin", _pin),
                           ("cost_reference", _cost)):
        _observation(record[name], validate)
    _unique((row["obligation_id"], row["role"])
            for row in _list(record["obligations"], _obligation))
    _measurements(record["measurements"])
    if record["reason"] is not None:
        _text(record["reason"])
    if record["lineage"] is not None:
        _digest(record["lineage"])
        _require(record["lineage"] != operation_key(record["identity"]),
                 "an attempt cannot precede itself")
    _require(_time(record["prepared_at"]) <= _time(record["updated_at"]),
             "updated before the preparation")
    _settlement(record)


def operation_key(identity: Any) -> str:
    """Return the digest of the canonical JSON of all six identity fields."""
    _identity(identity)
    text = json.dumps(identity, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode()).hexdigest()


def prepare(fields: Any) -> Json:
    """Return the first revision of a record in state prepared."""
    _fields(fields, _PREPARED_FIELDS)
    record = {**fields, "schema_version": SCHEMA_VERSION,
              "kind": "recovery_operation", "revision": 1, "state": "prepared",
              "observed_effect": {"value": None, "reason": "not_observed"}, "evidence": None,
              "updated_at": fields["prepared_at"]}
    validate_record(record)
    return copy.deepcopy(record)


def transition(record: Any, expected_revision: Any, state: Any, evidence: Any, now: Any) -> Json:
    """Return the next revision, or the saved record when the same step is repeated."""
    validate_record(record)
    _positive(expected_revision)
    _choice(state, OPEN_STATES + SETTLED_STATES)
    if evidence is not None:
        _evidence(evidence)
    _time(now)
    if expected_revision == record["revision"] - 1 and (state, evidence) == (
            record["state"], record["evidence"]):
        return copy.deepcopy(record)
    _require(expected_revision == record["revision"], "revision-conflict")
    _require(state in SETTLED_STATES and record["state"] in OPEN_STATES
             or (record["state"], state) == ("prepared", "uncertain"),
             f"no step from {record['state']} to {state}")
    result = {**copy.deepcopy(record), "revision": record["revision"] + 1, "state": state,
              "evidence": copy.deepcopy(evidence), "updated_at": now}
    if state in SETTLED_STATES:
        # An observation from before the last saved step may precede the request itself.
        _require(evidence is not None
                 and _time(evidence["observed_at"]) > _time(record["updated_at"]),
                 "a settlement needs evidence from after the last saved step")
        result["observed_effect"] = (
            {"value": evidence["digest"], "reason": None} if state == "applied"
            else {"value": None, "reason": "not_applied"})
    validate_record(result)
    return result


def map_reference(records: Any, external_reference: Any) -> Json:
    """Return the only record of an external request reference."""
    _list(records, validate_record)
    _text(external_reference)
    found = [record for record in records
             if record["operation"]["external_reference"]["value"] == external_reference]
    _require(bool(found), "reference-missing")
    _require(len(found) == 1, "reference-ambiguous")
    return copy.deepcopy(found[0])


# Decision

def _validate_grant(value: Any) -> None:
    if value is None:
        return
    _version(value, "recovery_grant")
    _fields(value, _GRANT_FIELDS)
    for name in ("grant_id", "project_id", "target"):
        _text(value[name])
    _choice(value["operation"], ("submit", "read-back"))
    _positive(value["policy_generation"])
    _time(value["issued_at"])
    _time(value["expires_at"])
    _boolean(value["revoked"])
    _reference(value["authority"])


def _component(value: Any) -> None:
    _fields(value, ("component_id", "state", "resolved", "digest", "version"))
    _text(value["component_id"])
    _choice(value["state"], RUNTIME_STATES)


def _difference(value: Any) -> None:
    _fields(value, ("component_id", "reason", "pinned", "effective"))
    _text(value["component_id"])
    _choice(value["reason"], DIFFERENCE_REASONS)


def _validate_runtime(value: Any) -> None:
    if value is None:
        return
    _version(value, "runtime_measurement")
    _fields(value, _RUNTIME_FIELDS)
    _choice(value["state"], RUNTIME_STATES)
    for name, validate in (("reason", _text), ("pin_digest", _digest), ("release", _text)):
        if value[name] is not None:
            validate(value[name])
    states = {row["state"] for row in _list(value["components"], _component)}
    _list(value["differences"], _difference)
    if value["state"] == "unchanged":
        _require(value["pin_digest"] is not None and not value["differences"]
                 and states <= {"unchanged"},
                 "an unchanged runtime names its pin and no difference")


def _validate_receipt(value: Any, kind: str) -> None:
    if value is None:
        return
    _require(kind == "check", "only a check has a receipt")
    _fields(value, ("reference", "digest", "state"))
    _text(value["reference"])
    _digest(value["digest"])
    _choice(value["state"], RECEIPT_STATES)


def _validate_request(request: Any) -> None:
    _version(request, "recovery_request")
    _fields(request, _REQUEST_FIELDS)
    _text(request["project_id"])
    _operation(request["operation"])
    _list(request["used_grant_ids"], _text)
    _snapshot(request["snapshot"])
    _observation(request["policy_generation"], _positive)
    _validate_runtime(request["runtime"])
    _validate_receipt(request["receipt"], request["operation"]["type"])
    _fields(request["grants"], ("submit", "read_back"))
    _validate_grant(request["grants"]["submit"])
    _validate_grant(request["grants"]["read_back"])
    _fields(request["counters"], ("launches", "input_changes", "attempts"))
    for value in request["counters"].values():
        _count(value)
    _choice(request["purpose"], PURPOSES)
    _observation(request["remaining_reservation"], _amount)
    _boolean(request["new_risk"])
    _time(request["now"])
    if request["record"] is not None:
        validate_record(request["record"])
    _validate_record_of(request)


def _validate_record_of(request: Json) -> None:
    """Refuse facts that contradict each other, because an attempt could be hidden there."""
    record, operation = request["record"], request["operation"]
    kind, attempts = operation["type"], request["counters"]["attempts"]
    if record is None:
        _require(kind == "check" or attempts == 0, "the record of an earlier attempt is missing")
        return
    saved = record["operation"]
    _require(record["identity"]["project_id"] == request["project_id"]
             and saved["type"] == kind and saved["target"] == operation["target"],
             "the record belongs to another operation")
    if kind == "provider":
        _require(saved["external_reference"] == operation["external_reference"],
                 "the record belongs to another request")
        _require(attempts > 0, "the saved attempt is not counted")


def _grant_problem(request: Json, name: str) -> str | None:
    """Return why a grant does not count, with the first reason in the recorded order."""
    grant, now = request["grants"][name], _time(request["now"])
    if grant is None:
        return "grant_missing"
    if now < _time(grant["issued_at"]):
        return "grant_not_started"
    if now >= _time(grant["expires_at"]):
        return "grant_expired"
    if grant["revoked"]:
        return "grant_revoked"
    if (grant["operation"].replace("-", "_"), grant["project_id"], grant["target"],
            grant["policy_generation"]) != (name, request["project_id"],
                                            request["operation"]["target"],
                                            request["policy_generation"]["value"]):
        return "grant_mismatch"
    if name == "submit" and grant["grant_id"] in _used_grants(request):
        return "grant_used"
    return None


def _used_grants(request: Json) -> list[str]:
    """Return the used submit grants, also that of the saved attempt if the list omits it."""
    saved = request["record"] and request["record"]["grant"]
    return request["used_grant_ids"] + ([saved["grant_id"]] if saved else [])


def _runtime_state(request: Json) -> str:
    """Compare the runtime with its pin, and for an effect with the pin of the saved attempt.

    A check that ran under another pin has another snapshot, which leads to a fresh check.
    """
    runtime, record = request["runtime"], request["record"]
    if runtime is None:
        return "unknown"
    if runtime["state"] != "unchanged" or record is None or record["operation"]["type"] == "check":
        return runtime["state"]
    pin = record["pin"]["value"]
    if pin is None:
        return "unknown"
    return "unchanged" if pin["digest"] == runtime["pin_digest"] else "changed"


def _reservation_problem(request: Json) -> str | None:
    remaining = request["remaining_reservation"]["value"]
    if request["purpose"] != "research":
        return None
    if remaining is None:
        return "reservation_unknown"
    return None if remaining.strip("0.") else "reservation_exhausted"


def _snapshot_problem(request: Json) -> str | None:
    record = request["record"]
    if record is None:
        return "snapshot_unknown"
    pairs = [(record["snapshot"][name]["value"], request["snapshot"][name]["value"])
             for name in SNAPSHOT_FIELDS]
    pairs.append((record["policy_generation"]["value"], request["policy_generation"]["value"]))
    pairs.append((request["snapshot"]["runtime"]["value"], request["runtime"]["pin_digest"]))
    if any(None not in pair and pair[0] != pair[1] for pair in pairs):
        return "snapshot_changed"
    return "snapshot_unknown" if any(None in pair for pair in pairs) else None


def _receipt_problem(request: Json) -> str | None:
    receipt, record = request["receipt"], request["record"]
    if receipt is None:
        return "receipt_missing"
    if receipt["state"] != "usable":
        return f"receipt_{receipt['state']}"
    # A launch that provably did not happen left no receipt.
    never_ran = record is not None and record["state"] == "verified-unapplied"
    return "receipt_missing" if never_ran else None


def _is_open(request: Json) -> bool:
    return request["record"] is not None and request["record"]["state"] in OPEN_STATES


def _decide_check(request: Json) -> Verdict:
    counters = request["counters"]
    if counters["input_changes"] > MAXIMUM_INPUT_CHANGES:
        return "stop", "inputs_changed_again", "record_blocker"
    problem = (_receipt_problem(request) or _snapshot_problem(request)
               or ("new_risk" if request["new_risk"] else None))
    if problem is None:
        return "reuse", "receipt_current", "continue"
    if counters["launches"] >= MAXIMUM_LAUNCHES:
        return "stop", "launch_limit", "record_blocker"
    return "rerun", problem, "run_check"


def _permission_stop(request: Json) -> Verdict | None:
    """Return why a new effect or any research is not permitted now."""
    problem = _reservation_problem(request)
    if problem:
        return "stop", problem, "owner_decision"
    provider = request["operation"]["type"] == "provider"
    if provider or request["purpose"] == "research":
        problem = _grant_problem(request, "submit")
        if problem:
            return "stop", problem, "obtain_submit_grant"
    if provider and request["counters"]["attempts"] >= MAXIMUM_ATTEMPTS:
        return "stop", "attempt_limit", "owner_decision"
    return None


def _is_launch_uncertain(request: Json) -> bool:
    """Return whether a check may have started and left no usable evidence."""
    if _is_open(request):
        return _receipt_problem(request) is not None
    return (request["counters"]["launches"] > 0 and request["record"] is None
            and request["receipt"] is None)


def _judge(request: Json, readable: bool) -> Verdict:
    """Return the first verdict that applies. An unknown outcome comes before everything else."""
    kind, record = request["operation"]["type"], request["record"]
    if kind != "check" and _is_open(request):
        return "stop", "effect_unknown", (
            "read_back" if readable or kind == "worker" else "obtain_read_back_grant")
    if kind == "check" and _is_launch_uncertain(request):
        return "stop", "launch_uncertain", "record_blocker"
    runtime = _runtime_state(request)
    if runtime != "unchanged":
        return "stop", f"runtime_{runtime}", "restore_runtime"
    if kind != "check" and record is not None and record["state"] == "applied":
        return "reuse", "effect_applied", "continue"
    stopped = _permission_stop(request)
    if stopped:
        return stopped
    if kind == "check":
        return _decide_check(request)
    return "rerun", "first_attempt" if record is None else "retry_authorized", "submit"


def _reference_of(request: Json, reason: str) -> str | None:
    if reason == "effect_applied":
        return request["record"]["evidence"]["reference"]
    return request["receipt"]["reference"] if reason == "receipt_current" else None


def decide(request: Any) -> Json:
    """Return the one decision that the supplied facts allow."""
    _validate_request(request)
    readable = (request["operation"]["type"] == "provider" and _is_open(request)
                and _grant_problem(request, "read_back") is None)
    decision, reason, next_action = _judge(request, readable)
    record, receipt = request["record"], request["receipt"]
    damaged = receipt is not None and receipt["state"] == "damaged"
    return {"schema_version": SCHEMA_VERSION, "kind": "recovery_decision", "decision": decision,
            "reason": reason, "next_action": next_action,
            "reference": _reference_of(request, reason),
            "operation_key": None if record is None else operation_key(record["identity"]),
            "submission_allowed": next_action == "submit", "read_back_allowed": readable,
            "review_scope": "full" if damaged or request["new_risk"] else "helper"}
