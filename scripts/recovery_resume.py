"""Show a resumed coordinator what is open, spent and due, without granting anything.

The module is pure. It opens no file and uses no clock: the caller supplies every document.
An argument that is no JSON data or has another outer form raises ValueError, and so do
documents that are nested more than 100 deep or hold more than 1,000,000 values. A supplied
document that is missing, damaged or unknown becomes a hold and never counts as nothing open.

What the result cannot show, so that the caller has to know it:

- Obligations of an applied operation stay listed, because no record shows that they were met.
- The checkpoint and repair documents name no project or task, and the delivery names only its
  specification. Documents of another task are not detected there.
- A delivery that is passed as missing stops provider work only. If there was one, its refused
  records and the used repair slots that only it had saved are lost with it.
- Coverage that is passed as not supplied is no hold, and its open obligations are not shown.
- A row that was cut out of a document is noticed only if another row names it: a leaf by its
  checkpoint, an attempt by its successor or by a higher number at the end of an attempt ID.
- Launches of a check are counted by project, task and operation ID, which names the check and its
  review. Attempts of a worker or provider are counted by their whole identity.
- A repair status is believed only in a form that the ledger can print. Names, numbers and digests
  inside its last line are checked for their form only, and its next attempt ID not at all.
- A journal that is too large for one call must not be cut, because a missing row is noticed only
  as described above. The caller stops, starts nothing new and asks the owner.
- Without a request the counters, the purpose and the reservation of an operation are unknown.
  A shown next action may then be one that these facts would stop. It never permits anything.
  This concerns also an operation that was verified as unapplied. A row that was judged with a
  request names `requests` among its sources, and any other row does not.
- A saved slot count names no leaf. It is compared with the highest count of all leaves, and
  not at all for a settled operation once any leaf has a later repair episode. A leaf whose
  status is unusable, disputed or contradictory explains no used slot.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from datetime import datetime
import hashlib
import importlib
import itertools
import json
import math
import re
from typing import Any

import recovery_decision as decisions

Json = dict[str, Any]

SCHEMA_VERSION = 1
MAXIMUM_DEPTH = 100
MAXIMUM_VALUES = 1_000_000
NOT_SUPPLIED = "not_supplied"
SOURCES = ("checkpoint", "delivery", "journal", "coverage", "runtime")
OPTIONAL = ("coverage", "runtime")
COVERAGE_FAILURES = ("coverage_invalid", "coverage_unavailable")
STAGES = ("draft", "development", "integration", "finalization", "closure", "complete")
COVERAGE_SETS = ("missing", "stale", "conflicting", "pending")
SLOTS = ("local", "escalated")
OPEN_STATES = decisions.OPEN_STATES
CAUTION = ("uncertain", "prepared", "verified-unapplied", "applied")
STEPS = ("read_back", "check", "work")
# These actions start nothing, so no hold may hide them.
HARMLESS = ("read_back", "obtain_read_back_grant", "obtain_submit_grant", "owner_decision",
            "record_blocker", "restore_runtime")
SAME_ROLE = {"validator": "reviewer"}
CHECKPOINT_PHASES = {"test-boundary": "tests", "red": "tests", "pinned": "tests",
                     "green": "implementation", "review": "review"}
# The actions that the checkpoint command gives for each state
CHECKPOINT_ACTIONS = {
    "receipted": ("none",), "superseded": ("none",), "manual-route": ("none", "manual"),
    "dispatched": ("await-or-recreate",), "reported": ("compose",), "received": ("commit",),
    "commit-found": ("record-commit",), "committed": ("manual-then-render", "render-and-apply"),
    "proposed": ("render-and-apply",), "partially-applied": ("render-and-apply",),
    "applied-unreceipted": ("receipt",), "invalid": ("stop",), "conflicted": ("stop",),
    "receipt-contradicted": ("stop",)}
UNREPORTED_STATES = ("dispatched", "manual-route", "invalid")
OFFERS = {"classify": SLOTS, "reserve-local": ("local",), "reserve-escalated": ("escalated",)}
LEDGER_ACTIONS = (*OFFERS, "none", "open", "close", "stop", "cancel", "finalize", "outcome",
                  "red-checkpoint", "recheck", "dispatched-pending")


def _ineligible() -> str:
    """Return the lists of reasons that the ledger can give for a repair that is not allowed."""
    free = ("frozen-set-unknown", "owner-decision-pending", "unlinked-obligation")
    # A draft that is unusable or has no finding cannot have a wrong finding as well.
    parts = (("draft-invalid", "no-open-finding"),
             ("class-ineligible", "frozen-location", "reproduction-invalid"))
    names = {name for part in parts for count in range(len(free + part) + 1)
             for name in itertools.combinations(sorted(free + part), count)}
    return "|".join(",".join(name) for name in sorted(names) if name)


_NUMBER, _SHA = "[1-9][0-9]*", "sha256:[a-f0-9]{64}"
_LEAF = r"T-[0-9]{2,}[a-z]?(?:-fix-[a-z0-9]+(?:-[a-z0-9]+)*)?"
_POLICY = rf"[a-z0-9][a-z0-9-]{{0,63}}@[0-9]+(?:\.[0-9]+){{0,3}} {_SHA}"
_OPENED = (rf" \| opened \| contract {_SHA} \| review #{_NUMBER} {_SHA} \| policy bounded-local@1 file"
           rf" (?:none|{_POLICY}) \| branch [^\s|;]+ \| worktree {_SHA}"
           rf" \| prior (?:none|{_LEAF}\.E{_NUMBER}(?:,{_LEAF}\.E{_NUMBER})*)")
_CLASSIFIED = rf" \| classified \| C{_NUMBER} record {_SHA} \| review #{_NUMBER} \| eligible"
_RESERVED = (rf" \| model (?:(?:anthropic|openai)/[^\s|;]{{1,256}}|session-default)"
             rf" \| effort (?:none|{_LEAF}\.implementer\.{_NUMBER}) \| record {_SHA}")
_ATTEMPT = rf"\.A{_NUMBER} \|"
_REVIEWED = rf"\| review #{_NUMBER} \| source review \| progress"
_UNCHANGED = rf"\| review #{_NUMBER} \| source unchanged-tree \| progress not-assessed"
_UNREVIEWED = r"\| review none \| source none \| progress not-assessed"
_ASSESSED = "(?:progress|no-progress|regression)"
_BLOCKERS = ("(?:contract-mismatch|not-reproduced|infrastructure|evidence-gap|red-not-established"
             "|repair-scope|test-basis|contract-question)")
_FAILURES = ("provider-stopped|scope-exceeded|frozen-tests-changed|foreign-change|contract-changed"
             "|recheck-blocked|recheck-unrecorded")
_REPEATED = rf"(?:rejected {_REVIEWED} {_ASSESSED}|(?:no-change|worker-lost) {_UNCHANGED})"
_OUTCOME = (rf"(?:accepted {_REVIEWED} resolved|contract-changed {_REVIEWED} (?:resolved|{_ASSESSED})"
            rf"|{_REPEATED}|(?:worker-lost|worker-blocked|{_FAILURES}) {_UNREVIEWED})")
# Exactly what the repair ledger can print: used local and escalated slots, action, detail and last
# line. An episode uses the escalated slot last, and both only if the local one came first.
_UNUSED, _LOCAL, _ESCALATED, _BEFORE, _SPENT = "00", "10", "(?:01|11)", "(?:00|10)", "(?:10|01|11)"
LEDGER_STATES = re.compile("|".join((
    rf"{_UNUSED} (?:classify |close resolved-outside){_OPENED}",
    rf"(?:{_UNUSED} reserve-local|{_BEFORE} reserve-escalated) {_CLASSIFIED} yes \| reasons none",
    rf"{_BEFORE} close resolved-outside{_CLASSIFIED}"
    rf" (?:yes \| reasons none|no \| reasons (?:{_ineligible()}))",
    rf"{_BEFORE} close (?P<reason>[a-z-]+){_CLASSIFIED} no"
    rf" \| reasons (?=(?P=reason)(?:,|$))(?:{_ineligible()})",
    *(rf"{used} (?:cancel |stop dispatch-unknown){_ATTEMPT} reserved \| slot {slot}{_RESERVED}"
      for used, slot in ((_LOCAL, "local"), (_ESCALATED, "escalated"))),
    rf"{_SPENT} (?:outcome|red-checkpoint|recheck|dispatched-pending) {_ATTEMPT} dispatched"
    r"(?: \| worker [A-Za-z0-9._:-]{1,128})?",
    rf"(?:{_UNUSED} reserve-local|{_BEFORE} reserve-escalated) {_ATTEMPT} cancelled"
    r" \| (?:spawn-refused|owner-confirmed-undispatched)",
    rf"{_BEFORE} close resolved-outside{_ATTEMPT} cancelled"
    r" \| (?:spawn-refused|owner-confirmed-undispatched|provider-limit|permission-denied)",
    *(rf"{_BEFORE} close {detail}{_ATTEMPT} cancelled \| {reason}" for detail, reason in (
        ("dispatch-refused", "spawn-refused"), ("provider-stopped", "provider-limit"),
        ("permission-denied", "permission-denied"))),
    rf"{_SPENT} close resolved-outside{_ATTEMPT} outcome {_OUTCOME} \| record {_SHA}",
    rf"{_SPENT} close recheck-done{_ATTEMPT} outcome accepted {_REVIEWED} resolved \| record {_SHA}",
    rf"{_LOCAL} classify {_ATTEMPT} outcome rejected {_REVIEWED} {_ASSESSED} \| record {_SHA}",
    rf"{_LOCAL} reserve-escalated {_ATTEMPT} outcome (?:no-change|worker-lost) {_UNCHANGED} \| record {_SHA}",
    rf"(?:{_LOCAL} close local|{_ESCALATED} close escalated){_ATTEMPT} outcome {_REPEATED} \| record {_SHA}",
    rf"{_SPENT} close worker-lost-dirty{_ATTEMPT} outcome worker-lost {_UNREVIEWED} \| record {_SHA}",
    rf"{_SPENT} close worker-blocked-{_BLOCKERS}{_ATTEMPT} outcome worker-blocked {_UNREVIEWED}"
    rf" \| record {_SHA}",
    rf"{_SPENT} close (?P<failure>{_FAILURES}){_ATTEMPT} outcome (?P=failure) {_UNREVIEWED} \| record {_SHA}",
    rf"{_SPENT} close contract-changed{_ATTEMPT} outcome contract-changed {_REVIEWED}"
    rf" (?:resolved|{_ASSESSED}) \| record {_SHA}",
    rf"{_SPENT} finalize  \| closed \| accepted \| recheck-done",
    *(rf"{used} (?:none|open)  \| closed \| {closed}" for used, closed in (
        ("(?:00|10|01|11)", r"(?:resolved-outside \| leaf-complete|stopped \| provider-stopped)"),
        (_BEFORE, r"ineligible \| (?:intent-unresolved|draft-invalid|no-open-finding|frozen-set-unknown"
                  r"|owner-decision-pending|unlinked-obligation|class-ineligible|frozen-location"
                  r"|reproduction-invalid)"),
        (_BEFORE, r"stopped \| (?:tree-changed|dispatch-refused|permission-denied)"),
        (_BEFORE, r"escalation-unavailable \| (?:escalation-unauthorized|escalation-identical"
                  r"|model-unresolved|effort-not-applied|resolver-unusable)"),
        (_LOCAL, r"exhausted \| local"), (_ESCALATED, r"exhausted \| escalated"),
        (_SPENT, rf"stopped \| (?:worker-lost-dirty|worker-blocked-{_BLOCKERS}|recheck-blocked"
                 r"|recheck-unrecorded)"),
        (_SPENT, r"(?:violation \| (?:foreign-change|frozen-tests-changed|scope-exceeded)"
                 r"|contract-changed \| contract-changed)"))),
    rf"{_SPENT} (?:none|open)  \| finalized \| head (?:[a-f0-9]{{40}}|[a-f0-9]{{64}})"
    rf" \| release (?:ready \| composite none|(?:ready|composite-stop) \| composite {_LEAF})"
    rf" \| evidence {_SHA}")))
RESOLVED_TERMINALS = ("accepted", "resolved-outside")
RESOLVED_DETAILS = ("recheck-done", "resolved-outside")

_DOCUMENT_FIELDS = {"schema_version", "kind", "project_id", "task_id", "repair", "requests",
                    *SOURCES}
_STATUS_FIELDS = {"ok", "subcommand", "schema_version", "kind", "leaf_id", "episode", "detail",
                  "next_action", "next_attempt_id"}
_EVENT_FIELDS = {"attempt_id", "event_id", "expected", "state", "next_action", "details"}
_ATTEMPT = re.compile(r"(T-[0-9]{2,}[a-z]?(?:-fix-[a-z0-9]+(?:-[a-z0-9]+)*)?)"
                      r"\.(implementer|validator)\.([1-9][0-9]*)")


class _Refused(Exception):
    """A supplied document that cannot be used, with the reason of its hold."""


def _require(holds: bool, message: str) -> None:
    if not holds:
        raise ValueError(message)


def _accept(holds: bool, reason: str = "refused") -> None:
    if not holds:
        raise _Refused(reason)


def _plain(value: Any, count: Iterator[int], depth: int = 0) -> None:
    """Accept only what JSON can hold without a change. A shared part counts at each place."""
    _require(depth <= MAXIMUM_DEPTH, "the documents are nested too deeply")
    _require(next(count) < MAXIMUM_VALUES, "the documents have too many values")
    if type(value) is dict:
        _require(all(type(name) is str for name in value), "a field name is no text")
        for name, item in value.items():
            _plain(name, count, depth + 1)
            _plain(item, count, depth + 1)
    elif type(value) is list:
        for item in value:
            _plain(item, count, depth + 1)
    elif type(value) is float:
        _require(math.isfinite(value), "a number is not finite")
    else:
        _require(value is None or type(value) in (str, bool, int), "a value is no JSON data")


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode()).hexdigest()


def _copy(value: Any) -> Any:
    """Return an equal value that shares no part, or raise ValueError."""
    _plain(value, itertools.count())
    try:
        text = _canonical(value)
        text.encode()
        return json.loads(text)
    except ValueError:
        raise ValueError("the documents cannot be written as JSON") from None


def _is_text(value: Any) -> bool:
    return type(value) is str and bool(value.strip())


def _has_fields(value: Any, fields: Iterable[str]) -> bool:
    return type(value) is dict and value.keys() == set(fields)


def _is_version(value: Any, kind: str | None) -> None:
    _accept(type(value) is dict and type(value.get("schema_version")) is int)
    _accept(value["schema_version"] == 1, "unsupported_version")
    _accept(kind is None or value.get("kind") == kind)


def _hold(reason: str, source: str, *, role: str | None = None, phase: str | None = None,
          leaf_id: str | None = None, subject: str | None = None) -> Json:
    return {"reason": reason, "source": source, "role": role, "phase": phase,
            "leaf_id": leaf_id, "subject": subject}


def _action(step: str, action: str, source: str, subject: str, *, role: str | None = None,
            phase: str | None = None, leaf_id: str | None = None) -> Json:
    return {"step": step, "action": action, "source": source, "subject": subject, "role": role,
            "phase": phase, "leaf_id": leaf_id}


# Outer form

def _validate_envelope(value: Any) -> None:
    _require(_has_fields(value, ("document", "digest", "reason")),
             "expected a document with its digest and reason")
    if value["document"] is None:
        _require(value["digest"] is None and _is_text(value["reason"]),
                 "a missing document needs a reason and has no digest")
    else:
        _require(_is_text(value["digest"]) and value["reason"] is None,
                 "a supplied document needs its digest and has no reason")


def _validate_documents(value: Any) -> None:
    _require(type(value) is dict and type(value.get("schema_version")) is int,
             "expected an object with an integer schema version")
    _require(value["schema_version"] == SCHEMA_VERSION, "unsupported-version")
    _require(value.get("kind") == "recovery_documents", "expected the kind recovery_documents")
    _require(_has_fields(value, _DOCUMENT_FIELDS), "the documents have other fields")
    _require(_is_text(value["project_id"]) and _is_text(value["task_id"]),
             "the project and the task need a name")
    _require(type(value["repair"]) is list and type(value["requests"]) is list,
             "expected a list of repair documents and of requests")
    for name in SOURCES:
        _validate_envelope(value[name])
    for entry in value["repair"]:
        _require(_has_fields(entry, ("leaf_id", "status", "classification"))
                 and _is_text(entry["leaf_id"]), "expected the repair documents of one leaf")
        _validate_envelope(entry["status"])
        _validate_envelope(entry["classification"])


def _without_order(documents: Json) -> Json:
    """Sort the lists whose order says nothing, together with the digest over them."""
    result = {**documents, **{name: sorted(documents[name], key=_canonical)
                              for name in ("repair", "requests")}}
    for name in ("checkpoint", "journal"):
        envelope = documents[name]
        document = envelope["document"]
        if document is None or envelope["digest"] != _digest(document):
            continue
        if name == "journal" and type(document) is list:
            document = sorted(document, key=_canonical)
        elif name == "checkpoint" and type(document) is dict and type(document.get("events")) is list:
            document = {**document, "events": sorted(document["events"], key=_canonical)}
        result[name] = {"document": document, "digest": _digest(document), "reason": None}
    return result


def _open(envelope: Json, name: str) -> Any:
    """Return the document of an envelope, or None when an optional one was not supplied."""
    if envelope["document"] is None:
        reason = envelope["reason"]
        if name in OPTIONAL and reason == NOT_SUPPLIED:
            return None
        raise _Refused(reason.removeprefix("coverage_")
                       if name == "coverage" and reason in COVERAGE_FAILURES else "missing")
    _accept(envelope["digest"] == _digest(envelope["document"]), "damaged")
    return envelope["document"]


def _read(documents: Json, name: str, check: Callable[[Any], None], holds: list[Json],
          missing_role: str | None = None) -> Any:
    try:
        document = _open(documents[name], name)
        if document is not None:
            check(document)
        return document
    except _Refused as refusal:
        # A document that is there but cannot be used may hide what concerns every role.
        holds.append(_hold(f"{name}_{refusal}", name,
                           role=missing_role if str(refusal) == "missing" else None))
        return None


# Checkpoints

def _check_event(event: Any) -> None:
    _accept(_has_fields(event, _EVENT_FIELDS))
    attempt, name = event["attempt_id"], event["event_id"]
    _accept(type(attempt) is str and _ATTEMPT.fullmatch(attempt) is not None)
    _accept(event["expected"] in list(CHECKPOINT_PHASES))
    _accept(name is None or name == f"{attempt}.{event['expected']}")
    _accept(type(event["state"]) is str
            and event["next_action"] in list(CHECKPOINT_ACTIONS.get(event["state"], ())))
    _accept(name is not None or event["state"] in UNREPORTED_STATES)
    _accept(type(event["details"]) is dict)


def _check_reconciliation(document: Any) -> None:
    _is_version(document, "checkpoint_reconciliation")
    _accept(_has_fields(document, ("schema_version", "kind", "journal", "events"))
            and type(document["events"]) is list)
    for event in document["events"]:
        _check_event(event)
    names = [(event["attempt_id"], event["expected"]) for event in document["events"]]
    _accept(len(set(names)) == len(names))
    _accept(document["journal"] == "present"
            or document["journal"] == "absent" and not document["events"])


def _checkpoints(document: Json | None, holds: list[Json], actions: list[Json]) -> list[Json]:
    if document is None:
        return []
    if document["journal"] == "absent":
        holds.append(_hold("checkpoint_absent", "checkpoint"))
    rows = []
    for event in sorted(document["events"], key=lambda row: (row["attempt_id"], row["expected"])):
        match = _ATTEMPT.fullmatch(event["attempt_id"])
        assert match is not None
        place = {"role": match[2], "phase": CHECKPOINT_PHASES[event["expected"]],
                 "leaf_id": match[1]}
        subject = event["event_id"] or event["attempt_id"]
        action = event["next_action"]
        if event["state"] == "dispatched" or (
                event["state"] == "manual-route" and event["event_id"] is None and match[3] != "1"):
            # The outcome is unknown. The leaf may look complete by the work of an earlier worker.
            action = "read_back"
        if action == "stop":
            holds.append(_hold("checkpoint_" + event["state"].replace("-", "_"), "checkpoint",
                               subject=subject, **place))
        elif action != "none":
            actions.append(_action("read_back" if action == "read_back" else "work", action,
                                   "checkpoint", subject, **place))
        rows.append({**event, "next_action": action, **place})
    return rows


# Repair

def _check_status(status: Any, leaf: str) -> None:
    if type(status) is dict and status.get("ok") is not True:
        raise _Refused("refused")
    _is_version(status, "repair_status")
    _accept(_has_fields(status, _STATUS_FIELDS) and status["subcommand"] == "status")
    _accept(status["leaf_id"] == leaf, "mismatch")
    _accept(status["next_action"] in list(LEDGER_ACTIONS))
    _accept(status["detail"] is None or _is_text(status["detail"]))
    episode = status["episode"]
    if episode is None:
        _accept(status["next_action"] in ("open", "none"))
        return
    _accept(_has_fields(episode, ("episode_id", "slots", "last_line")))
    name, line = episode["episode_id"], episode["last_line"]
    _accept(type(name) is str and re.fullmatch(re.escape(leaf) + r"\.E[1-9][0-9]*", name) is not None)
    _accept(type(line) is str and re.match(rf"- {re.escape(name)}(?:\.A[1-9][0-9]*)? \| ", line)
            is not None)
    _accept(_has_fields(episode["slots"], SLOTS))
    for slot in episode["slots"].values():
        _accept(_has_fields(slot, ("used", "limit"))
                and all(type(count) is int and count >= 0 for count in slot.values()))


def _entry(episode: Json) -> str:
    """Return the last line without the name of its episode or attempt."""
    return episode["last_line"].split(" | ", 1)[1]


def _terminal(episode: Json | None) -> str | None:
    """Return how an episode was closed. The ledger offers a new one after every close."""
    if episode is None:
        return None
    if _entry(episode).startswith("finalized"):
        return "accepted"
    match = re.match(rf"- {re.escape(episode['episode_id'])} \| closed \| ([^|]+) \| ",
                     episode["last_line"])
    return match[1] if match else None


def _stops(status: Json) -> bool:
    terminal, action = _terminal(status["episode"]), status["next_action"]
    if terminal is not None:
        return terminal not in RESOLVED_TERMINALS
    return (action in ("stop", "dispatched-pending")
            or action == "close" and status["detail"] not in RESOLVED_DETAILS)


def _is_offered(status: Json) -> bool:
    slots = status["episode"] and status["episode"]["slots"]
    offered = OFFERS.get(status["next_action"], ())
    return any(slots[name]["used"] < slots[name]["limit"] for name in offered)


def _contradicts(status: Json) -> bool:
    """Return whether the ledger cannot have printed this status."""
    episode = status["episode"]
    if episode is None:
        return False
    slots = [episode["slots"][name] for name in SLOTS]
    if any(slot["used"] > 1 or slot["limit"] != 1 for slot in slots):
        return True
    used = "".join(str(slot["used"]) for slot in slots)
    line = episode["last_line"].removeprefix(f"- {episode['episode_id']}")
    text = f"{used} {status['next_action']} {status['detail'] or ''}{line}"
    return LEDGER_STATES.fullmatch(text) is None


def _check_classification(record: Any, episode: Json | None) -> None:
    _is_version(record, "repair_classification")
    content = {name: value for name, value in record.items() if name != "record_digest"}
    _accept(record.get("record_digest") == "sha256:" + _digest(content), "damaged")
    _accept(episode is not None and record.get("episode_id") == episode["episode_id"], "mismatch")
    assert episode is not None
    saved = re.search(r" \| classified \| C[0-9]+ record sha256:([0-9a-f]{64}) \| ",
                      episode["last_line"])
    whole = hashlib.sha256((_canonical(record) + "\n").encode()).hexdigest()
    _accept(saved is None or saved[1] == whole, "mismatch")
    _accept(type(record.get("findings")) is list)
    for row in record["findings"]:
        _accept(type(row) is dict and all(_is_text(row.get(name))
                                          for name in ("finding", "class", "severity")))


def _without_classification(status: Json) -> Json:
    """A failed review that has no classification yet leaves its findings unknown."""
    if status["next_action"] in ("open", "classify"):
        return {"value": None, "reason": "not_classified"}
    return {"value": [], "reason": None}


def _findings(entry: Json, status: Json, holds: list[Json]) -> Json:
    """Return the unresolved findings, or null with a reason while they are not known."""
    episode, envelope = status["episode"], entry["classification"]
    if envelope["document"] is None:
        if (episode is None or _terminal(episode) in RESOLVED_TERMINALS
                or _entry(episode).startswith("opened")):
            return _without_classification(status)
        problem = "missing"
    else:
        try:
            record = _open(envelope, "classification")
            _check_classification(record, episode)
            if _terminal(episode) in RESOLVED_TERMINALS:
                return _without_classification(status)
            rows = [{name: row[name] for name in ("finding", "class", "severity")}
                    for row in record["findings"]]
            return {"value": sorted(rows, key=_canonical), "reason": None}
        except _Refused as refusal:
            problem = str(refusal)
    holds.append(_hold(f"classification_{problem}", "repair", leaf_id=entry["leaf_id"]))
    return {"value": None, "reason": f"classification_{problem}"}


def _repair_row(entry: Json, doubted: set[str], holds: list[Json]) -> Json | None:
    leaf = entry["leaf_id"]
    try:
        status = _open(entry["status"], "repair")
        _check_status(status, leaf)
    except _Refused as refusal:
        holds.append(_hold(f"repair_{refusal}", "repair", leaf_id=leaf))
        doubted.add(leaf)
        return None
    episode = status["episode"]
    contradicts = _contradicts(status)
    if contradicts:
        holds.append(_hold("repair_contradictory", "repair", leaf_id=leaf))
        doubted.add(leaf)
    stops = contradicts or _stops(status)
    return {"leaf_id": leaf, "episode_id": episode and episode["episode_id"],
            "slots": episode and episode["slots"],
            "remaining": int(_is_offered(status)),
            "decision": "stop" if stops else
                        "none" if status["next_action"] == "none" else "continue",
            "ledger_action": status["next_action"], "detail": status["detail"],
            "last_line": episode and episode["last_line"],
            "unresolved_findings": _findings(entry, status, holds)}


def _strictest(one: Json | None, other: Json | None) -> Json | None:
    """Combine two counts so that no used slot is lost and no limit grows."""
    if one is None or other is None:
        return one or other
    return {name: {"used": max(one[name]["used"], other[name]["used"]),
                   "limit": min(one[name]["limit"], other[name]["limit"])} for name in SLOTS}


def _stopped(row: Json, slots: Json | None) -> Json:
    return {**row, "slots": _strictest(row["slots"], slots), "remaining": 0, "decision": "stop"}


def _joined_findings(one: Json, other: Json) -> Json:
    """Return all findings of two states. None at all is known only if both of them know it."""
    findings = _distinct([*(one["value"] or []), *(other["value"] or [])])
    reason = one["reason"] or other["reason"]
    if not findings and reason:
        return {"value": None, "reason": reason}
    return {"value": findings, "reason": None}


def _joined_repair(rows: list[Json], doubted: set[str], holds: list[Json]) -> list[Json]:
    result: dict[str, Json] = {}
    for row in sorted(rows, key=_canonical):
        saved = result.setdefault(row["leaf_id"], row)
        if saved == row:
            continue
        holds.append(_hold("sources_disagree", "repair", leaf_id=row["leaf_id"]))
        doubted.add(row["leaf_id"])
        result[row["leaf_id"]] = {**_stopped(saved, row["slots"]), "unresolved_findings":
                                  _joined_findings(saved["unresolved_findings"],
                                                   row["unresolved_findings"])}
    return [result[leaf] for leaf in sorted(result)]


def _loses_slot(budget: Json, rows: list[Json], doubted: set[str]) -> bool:
    """Return whether no leaf that is beyond doubt explains the used slots, or a limit differs."""
    counts = [(row["leaf_id"], row["slots"]) for row in rows if row["slots"] is not None]
    return any(budget[name]["used"] > max((slots[name]["used"] for leaf, slots in counts
                                           if leaf not in doubted), default=0)
               or any(budget[name]["limit"] != slots[name]["limit"] for _, slots in counts)
               for name in SLOTS)


def _with_budgets(rows: list[Json], doubted: set[str], operations: dict[str, list[Json]],
                  holds: list[Json]) -> list[Json]:
    """Compare the ledger with the count that each operation saved."""
    renewed = any(row["episode_id"] and not row["episode_id"].endswith(".E1")
                  and row["leaf_id"] not in doubted for row in rows)
    result = rows
    for key in sorted(operations):
        for record in operations[key]:
            budget = record["repair_budget"]["value"]
            # A settled operation of an earlier episode may have seen more used slots.
            if budget is None or renewed and record["state"] not in OPEN_STATES:
                continue
            if _loses_slot(budget, rows, doubted):
                holds.append(_hold("repair_budget_disagrees", "repair", subject=key))
                result = [_stopped(row, budget) for row in result]
    return result


def _repair(documents: Json, leaves: set[str], operations: dict[str, list[Json]],
            holds: list[Json], actions: list[Json]) -> list[Json]:
    entries = documents["repair"]
    for leaf in sorted(leaves - {entry["leaf_id"] for entry in entries}):
        holds.append(_hold("repair_missing", "repair", leaf_id=leaf))
    if not entries and not leaves:
        holds.append(_hold("repair_missing", "repair"))
    doubted: set[str] = set()
    read = [row for row in (_repair_row(entry, doubted, holds) for entry in entries)
            if row is not None]
    joined = _joined_repair(read, doubted, holds)
    joined = [_stopped(row, None) if row["leaf_id"] in doubted else row for row in joined]
    rows = _with_budgets(joined, doubted, operations, holds)
    for row in rows:
        leaf, action = row["leaf_id"], row["ledger_action"]
        if row["decision"] == "stop":
            holds.append(_hold("repair_stopped", "repair", leaf_id=leaf, subject=row["episode_id"]))
            action = "read_back" if action == "dispatched-pending" else "owner_decision"
        row["next_action"] = action
        if action != "none":
            actions.append(_action("read_back" if action == "read_back" else "work", action,
                                   "repair", row["episode_id"] or leaf, role="implementer",
                                   phase="repair", leaf_id=leaf))
    return rows


# Operations

def _check_delivery(document: Any) -> None:
    _is_version(document, None)
    _accept({"identity", "stage", "intent", "pending_provider_effects"} <= document.keys())
    _accept(type(document["identity"]) is dict and _is_text(document["stage"]))
    _accept(document["intent"] is None or type(document["intent"]) is dict)
    for name in ("pending_provider_effects", "recovery_operations", "provider_retry_deadlines"):
        _accept(type(document.get(name, {})) is dict)


def _check_journal(document: Any) -> None:
    _accept(type(document) is list)


def _provider_key(value: Any) -> str:
    """Return the key that the delivery record itself uses, which escapes non-ASCII text."""
    text = json.dumps(value, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode()).hexdigest()


def _subject(record: Any) -> str:
    """Name a refused record by its operation if possible, otherwise by its bytes."""
    try:
        return decisions.operation_key(record.get("identity") if type(record) is dict else None)
    except ValueError:
        return _digest(record)


def _record_problem(record: Any, saved_key: str | None, documents: Json,
                    delivery_key: str | None) -> str | None:
    try:
        decisions.validate_record(record)
    except ValueError as error:
        known = str(error) == "unsupported-version"
        return "record_unsupported_version" if known else "record_refused"
    identity = record["identity"]
    if saved_key is not None and saved_key != decisions.operation_key(identity):
        return "record_key_mismatch"
    if (identity["project_id"], identity["task_id"]) != (documents["project_id"],
                                                         documents["task_id"]):
        return "record_mismatch"
    if delivery_key is not None and identity["assignment_id"] != delivery_key:
        return "record_mismatch"
    return None


def _operations(documents: Json, delivery: Json | None, journal: list[Any] | None,
                holds: list[Json]) -> tuple[dict[str, list[Json]], dict[str, set[str]]]:
    """Return every accepted version of each operation and the sources that hold it."""
    delivery_key = None if delivery is None else _provider_key(delivery["identity"])
    saved = [("delivery", key, delivery_key, record)
             for key, record in (delivery or {}).get("recovery_operations", {}).items()]
    saved += [("journal", None, None, record) for record in journal or []]
    versions: dict[str, dict[str, Json]] = {}
    sources: dict[str, set[str]] = {}
    for source, key, assignment, record in saved:
        problem = _record_problem(record, key, documents, assignment)
        if problem:
            holds.append(_hold(problem, source, subject=_subject(record)))
            continue
        name = decisions.operation_key(record["identity"])
        provider = {record["operation"]["type"] == "provider",
                    record["identity"]["role"] == "provider"}
        if provider != {source == "delivery"}:
            holds.append(_hold("record_misplaced", source, subject=name))
        versions.setdefault(name, {})[_canonical(record)] = record
        sources.setdefault(name, set()).add(source)
    result = {}
    for name, found in versions.items():
        if len(found) > 1:
            holds.append(_hold("sources_disagree", "operations", subject=name))
        result[name] = [found[text] for text in sorted(
            found, key=lambda text: (CAUTION.index(found[text]["state"]), text))]
    return result, sources


def _number(record: Json) -> int:
    """Return the number at the end of an attempt ID, which counts the attempts of a request."""
    match = re.search(r"(?:^|\.)([0-9]{1,9})$", record["identity"]["attempt_id"], re.ASCII)
    return int(match[1]) if match else 0


def _instant(value: str) -> tuple[str, str]:
    whole, _, fraction = value.removesuffix("Z").partition(".")
    return whole, fraction.rstrip("0")


def _request_of(record: Json) -> str:
    """Name what all attempts of one request share.

    The operation ID of a check names the check and its review. The journal numbers and limits the
    launches under it, whichever role or assignment asked for them.
    """
    names = [name for name in decisions.IDENTITY_FIELDS if name != "attempt_id"]
    if record["operation"]["type"] == "check":
        names = ["project_id", "task_id", "operation_id"]
    return _canonical({name: record["identity"][name] for name in names})


class _Attempts:
    """The saved attempts of one request, in the order of their preparation."""

    def __init__(self, keys: list[str], records: dict[str, Json]) -> None:
        rows = [records[key] for key in keys]
        self.keys = keys
        self.states = {record["state"] for record in rows}
        # A higher number shows how many attempts there were. A lost one is not saved.
        self.lost = max(0, max(map(_number, rows)) - len({row["identity"]["attempt_id"] for row in rows}))
        # What may have started. A lost attempt is a hold and not counted here.
        self.launches = sum(record["state"] != "verified-unapplied" for record in rows)
        replaced = {record["lineage"] for record in rows}
        left = [key for key in keys if key not in replaced] or keys
        last = _instant(records[left[-1]]["prepared_at"])
        self.latest = {key for key in left if _instant(records[key]["prepared_at"]) == last}


class _Judge:
    """Ask the decision function about each saved operation."""

    def __init__(self, documents: Json, records: dict[str, Json], runtime: Json | None,
                 deadlines: Json, holds: list[Json]) -> None:
        self.documents, self.records, self.runtime = documents, records, runtime
        self.deadlines = deadlines
        self.holds = holds
        groups: dict[str, list[str]] = {}
        order = sorted(records, key=lambda key: (_instant(records[key]["prepared_at"]),
                                                 _instant(records[key]["updated_at"]), key))
        for key in order:
            groups.setdefault(_request_of(records[key]), []).append(key)
        self.requested = [_Attempts(keys, records) for keys in groups.values()]
        self.attempts = {key: group for group in self.requested for key in group.keys}
        self.grants = Counter(record["grant"]["grant_id"] for record in records.values()
                              if record["grant"] is not None)
        self._miss_attempts()
        self.requests = self._supplied()

    def _miss_attempts(self) -> None:
        """Hold everything while an attempt is lost, because its outcome is unknown."""
        for key, record in self.records.items():
            lineage = record["lineage"]
            if lineage is not None and lineage not in self.records:
                self.holds.append(_hold("attempt_missing", "operations", subject=key))
        for group in self.requested:
            if group.lost:
                latest = max(group.keys, key=lambda name: (_number(self.records[name]), name))
                self.holds.append(_hold("attempt_missing", "operations", subject=latest))

    def _refuse(self, reason: str, subject: str) -> None:
        self.holds.append(_hold(reason, "requests", subject=subject))

    def _supplied(self) -> dict[str, Json]:
        found: dict[str, Json] = {}
        refused = set()
        for request in self.documents["requests"]:
            record = request.get("record") if type(request) is dict else None
            try:
                decisions.decide(request)
                _require(record is not None, "a request needs its saved operation")
            except ValueError:
                self._refuse("request_refused", _subject(record))
                continue
            key = decisions.operation_key(record["identity"])
            if key not in self.records:
                self._refuse("request_unmatched", key)
            elif found.setdefault(key, request) != request or not self._agrees(key, request):
                self._refuse("request_disagrees", key)
                refused.add(key)
        return {key: request for key, request in found.items() if key not in refused}

    def _known_grants(self, key: str) -> list[str]:
        """Return the grants that other operations have used."""
        grant = self.records[key]["grant"]
        own = grant["grant_id"] if grant is not None and self.grants[grant["grant_id"]] == 1 else None
        return sorted(name for name in self.grants if name != own)

    def _count(self, key: str) -> int:
        return len(self.attempts[key].keys) + self.attempts[key].lost

    def _agrees(self, key: str, request: Json) -> bool:
        """Compare the facts of the caller with what the sources show."""
        omitted = self.documents["runtime"]["reason"] == NOT_SUPPLIED
        check, counters = request["operation"]["type"] == "check", request["counters"]
        return (request["record"] == self.records[key]
                and set(self._known_grants(key)) <= set(request["used_grant_ids"])
                and (counters["launches"] >= self.attempts[key].launches if check
                     else counters["attempts"] >= self._count(key))
                and (omitted or request["runtime"] == self.runtime))

    def _strict(self, key: str) -> Json:
        """Build the request that claims no permission and no evidence."""
        record = self.records[key]
        absent = {"value": None, "reason": NOT_SUPPLIED}
        check = record["operation"]["type"] == "check"
        return {"schema_version": 1, "kind": "recovery_request",
                "project_id": self.documents["project_id"], "operation": record["operation"],
                "record": record, "used_grant_ids": self._known_grants(key),
                "snapshot": dict.fromkeys(decisions.SNAPSHOT_FIELDS, absent),
                "policy_generation": absent, "runtime": self.runtime, "receipt": None,
                "grants": {"submit": None, "read_back": None},
                "counters": {"launches": self.attempts[key].launches if check else 0, "input_changes": 0,
                             "attempts": self._count(key)},
                "purpose": "ordinary", "remaining_reservation": absent, "new_risk": False,
                "now": record["updated_at"]}

    def _is_delayed(self, record: Json, now: str) -> bool:
        """Compare the saved delay of the provider with the time of the request."""
        payload = record["operation"]["payload_digest"]
        if record["operation"]["type"] != "provider" or payload not in self.deadlines:
            return False
        deadline = self.deadlines[payload]
        whole, fraction = _instant(now)
        moment = datetime.fromisoformat(whole + "+00:00").timestamp() + float(f"0.{fraction or 0}")
        return type(deadline) not in (int, float) or deadline > moment

    def verdict(self, key: str) -> tuple[str | None, str | None]:
        """Return the reason and next action, or nothing for a settled or replaced attempt."""
        record = self.records[key]
        group = self.attempts[key]
        if record["state"] not in OPEN_STATES:
            if record["state"] == "applied" or key not in group.latest:
                return None, None
            # A check may run again after a finished launch, but no request may.
            blocking = {*OPEN_STATES} if record["operation"]["type"] == "check" else {
                *OPEN_STATES, "applied"}
            if blocking & group.states:
                self.holds.append(_hold("attempts_disagree", "operations", subject=key,
                                        role=record["identity"]["role"]))
        request = self.requests.get(key) or self._strict(key)
        answer = decisions.decide(request)
        if answer["next_action"] == "submit" and self._is_delayed(record, request["now"]):
            self.holds.append(_hold("provider_retry_delayed", "delivery", role="provider", subject=key))
        return answer["reason"], answer["next_action"]


def _recorded_row(key: str, record: Json, sources: set[str], reason: str | None,
                  next_action: str | None) -> Json:
    operation = record["operation"]
    return {"operation_key": key, "identity": record["identity"], "type": operation["type"],
            "target": operation["target"], "external_reference": operation["external_reference"],
            "payload_digest": operation["payload_digest"], "state": record["state"],
            "revision": record["revision"], "pending": record["state"] in OPEN_STATES,
            "sources": sorted(sources), "verified_reference": record["artifact"], "effect": None,
            "reason": reason, "next_action": next_action}


def _unrecorded_row(payload: str, effect: Any) -> Json:
    absent = {"value": None, "reason": "effect_without_record"}
    return {"operation_key": None, "identity": None, "type": "provider", "target": None,
            "external_reference": absent, "payload_digest": payload, "state": "unrecorded",
            "revision": None, "pending": True, "sources": ["delivery"],
            "verified_reference": absent, "effect": effect, "reason": "effect_without_record",
            "next_action": "read_back"}


def _effects(delivery: Json | None, operations: dict[str, list[Json]],
             holds: list[Json]) -> list[Json]:
    """Compare the pending effects of the delivery with its records."""
    if delivery is None:
        return []
    if "abandonment" in delivery:
        holds.append(_hold("delivery_abandoned", "delivery", role="provider"))
    if delivery["stage"] not in STAGES:
        holds.append(_hold("delivery_stage_unknown", "delivery", subject=delivery["stage"]))
    effects = delivery.get("pending_provider_effects", {})
    if len(effects) > 1:
        holds.append(_hold("effects_ambiguous", "delivery", role="provider"))
    recorded = set()
    for key in sorted(operations):
        record = operations[key][0]
        if record["operation"]["type"] != "provider":
            continue
        payload, pending = record["operation"]["payload_digest"], record["state"] in OPEN_STATES
        if pending:
            recorded.add(payload)
        if pending and payload not in effects:
            holds.append(_hold("sources_disagree", "delivery", role="provider", subject=key))
    rows = []
    for payload in sorted(effects):
        if type(effects[payload]) is not dict or _provider_key(effects[payload]) != payload:
            holds.append(_hold("effect_refused", "delivery", role="provider", subject=payload))
        if payload in recorded:
            continue
        rows.append(_unrecorded_row(payload, effects[payload]))
        if any(versions[0]["operation"]["payload_digest"] == payload
               and versions[0]["operation"]["type"] == "provider"
               for versions in operations.values()):
            holds.append(_hold("sources_disagree", "delivery", role="provider", subject=payload))
    return rows


def _step(row: Json) -> str:
    if row["type"] == "check":
        return "check"
    return "read_back" if row["pending"] else "work"


# Coverage and runtime

def _check_runtime(document: Any) -> None:
    """Let the decision function judge the form of a measurement."""
    absent = {"value": None, "reason": NOT_SUPPLIED}
    request = {"schema_version": 1, "kind": "recovery_request", "project_id": "form",
               "operation": {"type": "check", "target": "form", "payload_digest": "0" * 64,
                             "external_reference": absent},
               "record": None, "used_grant_ids": [],
               "snapshot": dict.fromkeys(decisions.SNAPSHOT_FIELDS, absent),
               "policy_generation": absent, "runtime": document, "receipt": None,
               "grants": {"submit": None, "read_back": None},
               "counters": {"launches": 0, "input_changes": 0, "attempts": 0},
               "purpose": "ordinary", "remaining_reservation": absent, "new_risk": False,
               "now": "2000-01-01T00:00:00Z"}
    try:
        decisions.decide(request)
    except ValueError as error:
        raise _Refused("unsupported_version" if str(error) == "unsupported-version"
                       else "refused") from None


def _runtime(document: Json | None, holds: list[Json]) -> Json | None:
    if document is None:
        return None
    if document["state"] != "unchanged":
        holds.append(_hold(f"runtime_{document['state']}", "runtime"))
    return {name: document[name] for name in ("state", "reason", "pin_digest", "release",
                                              "differences")}


def _coverage_check(documents: Json) -> Callable[[Any], None]:
    def check(document: Any) -> None:
        try:
            coverage = importlib.import_module("obligation_coverage")
        except ImportError:
            raise _Refused("unavailable") from None
        try:
            coverage.validate_coverage(document)
        except ValueError:
            raise _Refused("refused") from None
        _accept((document["project_id"], document["task_id"])
                == (documents["project_id"], documents["task_id"]), "mismatch")
    return check


def _coverage(document: Json | None, obligations: list[Json], holds: list[Json]) -> Json | None:
    if document is None:
        return None
    for name in COVERAGE_SETS:
        obligations += [_obligation("coverage", row, phase=row["phase"], found_in=name,
                                    reasons=sorted(row["reasons"])) for row in document[name]]
    holds += [_hold(gap["reason"], "coverage", role=gap["role"], phase=gap["phase"],
                    subject=gap["subject"]) for gap in document["gaps"]]
    for scope in document["scopes"]:
        if scope["pin_state"] == "changed":
            holds.append(_hold("coverage_pin_changed", "coverage", role=scope["role"],
                               phase=scope["phase"], subject=scope["attempt_id"]))
    scopes = [{name: scope[name] for name in ("role", "phase", "attempt_id", "epoch", "pin_state",
                                              "differences")} for scope in document["scopes"]]
    return {**{name: document[name] for name in ("check", "decision", "input_digest",
                                                 "record_digest")},
            "scopes": sorted(scopes, key=_canonical)}


def _obligation(source: str, row: Json, *, operation_key: str | None = None,
                phase: str | None = None, found_in: str | None = None,
                reasons: Iterable[str] = ()) -> Json:
    return {"source": source, "operation_key": operation_key, "role": row["role"], "phase": phase,
            "obligation_id": row["obligation_id"], "set": found_in, "reasons": list(reasons)}


# Result

def _stops_action(hold: Json, action: Json) -> bool:
    """A hold stops the work of its leaf and phase, or of its role where no phase is known."""
    if None not in (hold["leaf_id"], action["leaf_id"]) and hold["leaf_id"] != action["leaf_id"]:
        return False
    if None not in (hold["phase"], action["phase"]):
        return hold["phase"] == action["phase"]
    roles = [SAME_ROLE.get(role, role) for role in (hold["role"], action["role"])]
    return None in roles or roles[0] == roles[1]


def _next_actions(actions: list[Json], holds: list[Json]) -> list[Json]:
    due = [action for action in actions if action["action"] in HARMLESS
           or not any(_stops_action(hold, action) for hold in holds)]
    return sorted(due, key=lambda row: (STEPS.index(row["step"]), _canonical(row)))


def _distinct(rows: list[Json]) -> list[Json]:
    found = {_canonical(row): row for row in rows}
    return [found[text] for text in sorted(found)]


def project(documents: Any) -> Json:
    """Return what the supplied documents show together. The result permits nothing."""
    documents = _copy(documents)
    _validate_documents(documents)
    documents = _without_order(documents)
    holds: list[Json] = []
    actions: list[Json] = []
    obligations: list[Json] = []

    checkpoint = _read(documents, "checkpoint", _check_reconciliation, holds)
    delivery = _read(documents, "delivery", _check_delivery, holds, missing_role="provider")
    journal = _read(documents, "journal", _check_journal, holds)
    measured = _read(documents, "runtime", _check_runtime, holds)
    covered = _read(documents, "coverage", _coverage_check(documents), holds)

    checkpoints = _checkpoints(checkpoint, holds, actions)
    operations, sources = _operations(documents, delivery, journal, holds)
    records = {key: versions[0] for key, versions in operations.items()}
    deadlines = (delivery or {}).get("provider_retry_deadlines", {})
    judge = _Judge(documents, records, measured, deadlines, holds)
    for key in judge.requests:
        sources[key].add("requests")
    rows = [_recorded_row(key, records[key], sources[key], *judge.verdict(key))
            for key in sorted(records)]
    rows += _effects(delivery, operations, holds)
    for row in rows:
        if row["next_action"] is not None:
            actions.append(_action(_step(row), row["next_action"], "operations",
                                   row["operation_key"] or row["payload_digest"],
                                   role=row["identity"]["role"] if row["identity"] else "provider"))
    for key, versions in operations.items():
        obligations += [_obligation("operation", row, operation_key=key)
                        for record in versions for row in record["obligations"]]
    newest = sorted(sorted(records), key=lambda key: _instant(records[key]["updated_at"]), reverse=True)
    result = {
        "schema_version": SCHEMA_VERSION, "kind": "recovery_resume",
        "project_id": documents["project_id"], "task_id": documents["task_id"],
        "sources": {name: {"digest": documents[name]["digest"], "reason": documents[name]["reason"]}
                    for name in SOURCES},
        "operations": rows, "checkpoints": checkpoints,
        "verified_references": [{"operation_key": key, "role": records[key]["identity"]["role"],
                                 **records[key]["artifact"]["value"]} for key in newest
                                if records[key]["artifact"]["value"] is not None],
        "delivery": delivery and {"stage": delivery["stage"],
                                  "open_intent": delivery["intent"] is not None},
        "repair": _repair(documents, {row["leaf_id"] for row in checkpoints}, operations, holds,
                          actions),
        "runtime": _runtime(measured, holds), "coverage": _coverage(covered, obligations, holds),
        "obligations": _distinct(obligations), "input_digest": _digest(documents),
        "authorizes_retry": False}
    result.update(holds=_distinct(holds), next_actions=_next_actions(actions, holds))
    return _copy(result)
