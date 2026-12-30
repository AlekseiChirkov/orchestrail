"""Map every expected obligation of one task and check its reading receipts before an action.

The transform is pure. It opens no file and uses no clock or network: the caller
supplies the record, a reader for the live sources and a condition evaluator. A
matching digest proves equal bytes and never who wrote them, so a result grants no
authority. Whatever cannot be resolved stays expected and is reported with a reason.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Hashable, Iterable, Mapping
import copy
from datetime import datetime
import functools
import json
import re
from typing import Any, NamedTuple, Protocol, runtime_checkable

Json = dict[str, Any]
Key = tuple[str, str, str]
Evaluator = Callable[[str, Mapping[str, str]], bool | None]
Resolver = Callable[[Json, Json], tuple[Json, str | None]]
Deliveries = dict[str, Json | None]

SCHEMA_VERSION = 1
PHASES = ("research", "specification", "planning", "tests", "implementation", "review",
          "repair", "closure", "memory")
BOUNDARIES = ("entry", "worker_start", "continuation", "decision")
PURPOSES = ("ordinary", "research", "protective")
PROOFS = ("reading", "check", "decision", "approval")
LOAD_PREFIX = "load:"

_PATH = re.compile(r"(?:root|work|task):(?P<relative>[^\x00-\x1f\x7f]+)")
_HEADING = re.compile(r"#{1,6} [^\x00-\x1f\x7f]+")
_DIGEST = re.compile(r"[0-9a-f]{64}")
_TIME = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})(?:\.([0-9]+))?Z")
_AMOUNT = re.compile(r"[0-9]+(?:\.[0-9]+)?")
_CONDITION_RESULTS = {True: "true", False: "false", None: "unknown"}
_SECTION_REASONS = {"found": None, "missing": "source_missing", "repeated": "source_repeated",
                    "unavailable": "source_unavailable"}
_CHANGED_SOURCE = "source_changed"
_CONFLICTING_TRANSFER = "transfer_conflict"
# The worst state of its sections decides an item, the best receipt decides a section.
_WORST_FIRST = ("conflicting", "missing", "stale", "current")
_BEST_FIRST = ("current", "conflicting", "stale", "missing")

# Only the presence of these fields and the outer shape of these lists are checked here.
_LATER_LISTS = {"interfaces", "changes", "evidence"}
_RECORD_FIELDS = {"schema_version", "kind", "project_id", "task_id", "record_id", "revision",
                  "cutoff", "delivered_revision", "action", "scopes", "features", "author",
                  "review", "receipts", "transfer_observation", "transfers", "waivers",
                  "measurements", *_LATER_LISTS}
_ACTION_FIELDS = {"action_id", "boundary", "role", "phase", "purpose", "authority",
                  "remaining_reservation"}
_SCOPE_FIELDS = {"role", "phase", "attempt_id", "epoch", "actor", "workflow", "harness",
                 "authorized_paths", "pin", "effective"}
_RELEASE_FIELDS = ("policy", "release", "model")
_AUTHOR_FIELDS = {"actor", "shared_at", "obligations"}
_REVIEW_FIELDS = {"actor", "sealed_at", "work_started_at", "assignment_id", "revisions",
                  "digest", "obligations"}
_OBLIGATION_FIELDS = {"obligation_id", "role", "phase", "source", "condition", "proof",
                      "interfaces", "depends_on", "surfaces"}
_RECEIPT_FIELDS = {"receipt_id", "role", "phase", "attempt_id", "epoch", "source", "transfer_id",
                   "observed_at"}
_TRANSFER_FIELDS = {"transfer_id", "role", "attempt_id", "epoch", "path", "start", "end", "digest",
                    "observed_at"}
_WAIVER_FIELDS = {"waiver_id", "role", "phase", "obligation_id", "nonapplicability", "authority"}


@runtime_checkable
class SourceReader(Protocol):
    """Read live sources. Paths carry their base, for example `root:rules/name.md`."""

    def section(self, path: str, heading: str | None) -> Json:
        """Return `status`, `digest`, `start` and `end` of one section or the whole file.

        The status is found, missing, repeated or unavailable. The digest is the SHA-256
        of the exact bytes of the zero-based half-open range. All three are null unless
        the section was found.
        """

    def range_digest(self, path: str, start: int, end: int) -> str | None:
        """Return the SHA-256 of a byte range, or null when it cannot be read."""

    def loads(self, workflow: str, harness: str, features: Mapping[str, str]) -> list[Json]:
        """Return one row for each load path that a workflow declares.

        A row has `path`, `condition` and `result`. When the workflow declares a path more
        than once, the reader merges its conditions into one expression and gives the one
        result true, false or null of that expression.
        """


class _Claim(NamedTuple):
    """One statement of a list or a load declaration about an obligation."""

    key: Key
    source: Json
    condition: str | None
    result: bool | None
    proof: str
    origin: str
    links: Json


class _Reading(NamedTuple):
    """The state of one section for one role, with the receipt and reason that decided it."""

    state: str
    receipt: str | None
    reason: str | None


Read = Callable[[Json, Json], _Reading]


# Input validation

def _fields(value: Any, expected: set[str]) -> None:
    if not isinstance(value, dict) or value.keys() != expected:
        raise ValueError(f"expected an object with the fields {sorted(expected)}")


def _text(value: Any) -> None:
    if not isinstance(value, str) or not value.strip() or re.search(r"[\x00-\x1f\x7f]", value):
        raise ValueError("expected a nonempty line of text")


def _choice(value: Any, choices: Iterable[str]) -> None:
    if not isinstance(value, str) or value not in choices:
        raise ValueError(f"unsupported value: {value!r}")


def _positive(value: Any) -> None:
    if type(value) is not int or value < 1:
        raise ValueError("expected a positive integer")


def _digest(value: Any) -> None:
    if not isinstance(value, str) or not _DIGEST.fullmatch(value):
        raise ValueError("expected a lowercase SHA-256 digest")


def _time(value: Any) -> tuple[str, str]:
    """Return a sortable form of a UTC time after checking it."""
    match = _TIME.fullmatch(value) if isinstance(value, str) else None
    if match is None:
        raise ValueError("expected a UTC time such as 2026-01-31T00:00:00Z")
    datetime.fromisoformat(match[1])
    return match[1], (match[2] or "").rstrip("0")


def _condition_answer(value: Any) -> bool | None:
    if value is not None and type(value) is not bool:
        raise ValueError("expected the condition result true, false or null")
    return value


def _range(start: Any, end: Any) -> None:
    if type(start) is not int or type(end) is not int or not 0 <= start <= end:
        raise ValueError("expected a zero-based half-open byte range")


def _list(value: Any, validate: Callable[[Any], None]) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError("expected a list")
    for item in value:
        validate(item)
    return value


def _object(value: Any) -> None:
    if not isinstance(value, dict):
        raise ValueError("expected an object")


def _unique(values: Iterable[Hashable]) -> None:
    items = list(values)
    if len(set(items)) != len(items):
        raise ValueError("repeated identity")


def _observation(value: Any) -> None:
    _fields(value, {"value", "reason"})
    if (value["value"] is None) == (value["reason"] is None):
        raise ValueError("a null value requires a reason and a known value forbids it")
    if value["value"] is None:
        _text(value["reason"])


def _path(value: Any) -> None:
    match = _PATH.fullmatch(value) if isinstance(value, str) else None
    if match is None or {"", ".", ".."} & set(match["relative"].split("/")):
        raise ValueError("expected a relative path below root:, work: or task:")


def _location(value: Json) -> None:
    _path(value["path"])
    heading = value["heading"]
    if heading is not None and (not isinstance(heading, str) or not all(
            _HEADING.fullmatch(part) for part in heading.split(" → "))):
        raise ValueError("expected an exact heading path or null")


def _reference(value: Any) -> None:
    _fields(value, {"path", "heading"})
    _location(value)


def _pinned_reference(value: Any) -> None:
    _fields(value, {"path", "heading", "digest"})
    _location(value)
    _digest(value["digest"])


def _role_and_phase(value: Json) -> None:
    _text(value["role"])
    _choice(value["phase"], PHASES)


def _validate_action(action: Any) -> None:
    _fields(action, _ACTION_FIELDS)
    _text(action["action_id"])
    _role_and_phase(action)
    _choice(action["boundary"], BOUNDARIES)
    _choice(action["purpose"], PURPOSES)
    if action["authority"] is not None:
        _pinned_reference(action["authority"])
    remaining = action["remaining_reservation"]
    if remaining is not None and (not isinstance(remaining, str)
                                  or not _AMOUNT.fullmatch(remaining)):
        raise ValueError("expected a decimal text or null as the remaining reservation")


def _validate_scope(scope: Any) -> None:
    _fields(scope, _SCOPE_FIELDS)
    _role_and_phase(scope)
    for field in ("attempt_id", "actor", "workflow", "harness"):
        _text(scope[field])
    _positive(scope["epoch"])
    _unique(_list(scope["authorized_paths"], _path))
    _fields(scope["pin"], {*_RELEASE_FIELDS, "sources"})
    _fields(scope["effective"], {*_RELEASE_FIELDS, "revoked"})
    for release in (scope["pin"], scope["effective"]):
        for field in _RELEASE_FIELDS:
            _text(release[field])
    _unique(map(_place, _list(scope["pin"]["sources"], _pinned_reference)))
    _list(scope["effective"]["revoked"], _reference)


def _validate_obligation(item: Any) -> None:
    _fields(item, _OBLIGATION_FIELDS)
    _text(item["obligation_id"])
    _role_and_phase(item)
    _reference(item["source"])
    if item["condition"] is not None:
        _text(item["condition"])
    _choice(item["proof"], PROOFS)
    _unique(_list(item["interfaces"], _text))
    _list(item["depends_on"], _reference)
    _list(item["surfaces"], _object)


def _validate_obligations(value: Any) -> None:
    items = _list(value, _validate_obligation)
    _unique((*_key(item), _canonical(item["source"]), item["condition"], item["proof"])
            for item in items)


def _validate_waiver(waiver: Any) -> None:
    _fields(waiver, _WAIVER_FIELDS)
    for field in ("waiver_id", "obligation_id", "nonapplicability"):
        _text(waiver[field])
    _role_and_phase(waiver)
    _pinned_reference(waiver["authority"])


def _validate_receipt(receipt: Any) -> None:
    _fields(receipt, _RECEIPT_FIELDS)
    _text(receipt["receipt_id"])
    _role_and_phase(receipt)
    _text(receipt["attempt_id"])
    _positive(receipt["epoch"])
    _pinned_reference(receipt["source"])
    if receipt["transfer_id"] is not None:
        _text(receipt["transfer_id"])


def _validate_transfer(transfer: Any) -> None:
    _fields(transfer, _TRANSFER_FIELDS)
    for field in ("transfer_id", "role", "attempt_id"):
        _text(transfer[field])
    _positive(transfer["epoch"])
    _path(transfer["path"])
    _range(transfer["start"], transfer["end"])
    _digest(transfer["digest"])


def _validate_deliveries(record: Json) -> None:
    """Check receipts and transfers. One transfer may be recorded more than once."""
    _observation(record["transfer_observation"])
    observed = record["transfer_observation"]["value"]
    if observed is not None and observed is not True:
        raise ValueError("expected true or null as the transfer observation")
    receipts = _list(record["receipts"], _validate_receipt)
    _unique(receipt["receipt_id"] for receipt in receipts)
    cutoff = _time(record["cutoff"])
    for item in receipts + _list(record["transfers"], _validate_transfer):
        if _time(item["observed_at"]) > cutoff:
            raise ValueError("observed after the cutoff")


def validate_input(record: Any) -> None:
    """Raise ValueError unless the record is a supported coverage input."""
    _fields(record, _RECORD_FIELDS)
    if type(record["schema_version"]) is not int or record["schema_version"] != SCHEMA_VERSION:
        raise ValueError("unsupported schema version")
    _choice(record["kind"], ("coverage_input",))
    for field in ("project_id", "task_id", "record_id"):
        _text(record[field])
    _positive(record["revision"])
    _time(record["cutoff"])
    _observation(record["delivered_revision"])
    _validate_deliveries(record)
    for field in _LATER_LISTS:
        _list(record[field], _object)

    _object(record["features"])
    for name, observation in record["features"].items():
        _text(name)
        _observation(observation)
        if observation["value"] is not None:
            _text(observation["value"])

    _validate_action(record["action"])
    scopes = [_scope_key(scope) for scope in _list(record["scopes"], _validate_scope)]
    _unique(scopes)
    if _scope_key(record["action"]) not in scopes:
        raise ValueError("the action has no scope that authorizes it")

    _fields(record["author"], _AUTHOR_FIELDS)
    _text(record["author"]["actor"])
    _time(record["author"]["shared_at"])
    _validate_obligations(record["author"]["obligations"])
    if record["review"] is not None:
        _validate_review(record["review"])
    _unique(waiver["waiver_id"] for waiver in _list(record["waivers"], _validate_waiver))


def _validate_review(review: Any) -> None:
    _fields(review, _REVIEW_FIELDS)
    _text(review["actor"])
    _text(review["assignment_id"])
    _time(review["sealed_at"])
    _time(review["work_started_at"])
    _unique(_list(review["revisions"], _text))
    _digest(review["digest"])
    _validate_obligations(review["obligations"])


# Obligation map

def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _scope_key(item: Json) -> tuple[str, str]:
    return item["role"], item["phase"]


def _key(item: Json) -> Key:
    return item["role"], item["phase"], item["obligation_id"]


def _place(source: Json) -> tuple[str, bool, str]:
    """Return a sortable identity of a reference, with the whole file first."""
    return source["path"], source["heading"] is not None, source["heading"] or ""


def _identity(key: Key) -> Json:
    return dict(zip(("role", "phase", "obligation_id"), key))


def _listed_claims(record: Json, features: Mapping[str, str], evaluate: Evaluator) -> list[_Claim]:
    return [_Claim(_key(item), item["source"], item["condition"],
                   True if item["condition"] is None
                   else _condition_answer(evaluate(item["condition"], features)),
                   item["proof"], origin,
                   {name: item[name] for name in ("interfaces", "depends_on", "surfaces")})
            for origin in ("author", "review") if record[origin] is not None
            for item in record[origin]["obligations"]]


def _derived_claims(scopes: list[Json], features: Mapping[str, str],
                    reader: SourceReader) -> list[_Claim]:
    claims = []
    for scope in scopes:
        for load in reader.loads(scope["workflow"], scope["harness"], features):
            _fields(load, {"path", "condition", "result"})
            _path(load["path"])
            _condition_answer(load["result"])
            if load["condition"] is None and load["result"] is not True:
                raise ValueError("a load without a condition always applies")
            claims.append(_Claim((*_scope_key(scope), LOAD_PREFIX + load["path"]),
                                 {"path": load["path"], "heading": None}, load["condition"],
                                 load["result"], "reading", "derived",
                                 {"interfaces": [], "depends_on": [], "surfaces": []}))
    return claims


def _conflicts(claims: list[_Claim]) -> dict[str, list[str]]:
    """Return the reasons of every obligation ID whose claims contradict each other.

    An obligation has one owner and one condition for all roles. Only a load may have a
    different condition in each workflow. The proof kind belongs to one role and phase.
    """
    variants: dict[tuple[str, Hashable], set[Any]] = defaultdict(set)
    ids: dict[tuple[str, Hashable], str] = {}
    for claim in claims:
        obligation_id = claim.key[2]
        is_load = obligation_id.startswith(LOAD_PREFIX)
        for reason, subject, value in (
                ("owner_conflict", obligation_id, _canonical(claim.source)),
                ("condition_conflict", claim.key if is_load else obligation_id, claim.condition),
                ("proof_conflict", claim.key, claim.proof)):
            variants[reason, subject].add(value)
            ids[reason, subject] = obligation_id
    found: dict[str, set[str]] = defaultdict(set)
    for (reason, subject), values in variants.items():
        if len(values) > 1:
            found[ids[reason, subject]].add(reason)
    return {obligation_id: sorted(reasons) for obligation_id, reasons in found.items()}


def _merged(claims: list[_Claim]) -> Json:
    """Return the shared part of one row for claims that agree with each other."""
    first = claims[0]
    return {**_identity(first.key), "source": first.source, "condition": first.condition,
            "proof": first.proof, "origins": sorted({claim.origin for claim in claims})}


def _links(claims: list[_Claim]) -> Json:
    """Unite the interfaces, dependencies and surfaces of all claims about one item."""
    return {name: [json.loads(text) for text in sorted(
                {_canonical(value) for claim in claims for value in claim.links[name]})]
            for name in ("interfaces", "depends_on", "surfaces")}


def _condition_result(claims: list[_Claim]) -> str:
    """Return one result, which is unknown when the evaluations of a condition differ."""
    results = {_CONDITION_RESULTS[claim.result] for claim in claims}
    return results.pop() if len(results) == 1 else "unknown"


def _resolver(scopes: list[Json], reader: SourceReader) -> Resolver:
    """Return a lookup that gives the section of an item's source and why it is unresolved."""
    authorized = {_scope_key(scope): set(scope["authorized_paths"]) for scope in scopes}
    read = functools.cache(reader.section)
    unread = {"digest": None, "start": None, "end": None}

    def resolve(item: Json, source: Json) -> tuple[Json, str | None]:
        paths = authorized.get(_scope_key(item))
        if paths is None:
            return unread, "scope_missing"
        if source["path"] not in paths:
            return unread, "source_unauthorized"
        answer = read(source["path"], source["heading"])
        _fields(answer, {"status", *unread})
        _choice(answer["status"], _SECTION_REASONS)
        section = {name: answer[name] for name in unread}
        if answer["status"] != "found":
            if section != unread:
                raise ValueError("a section that was not found has no digest and range")
            return unread, _SECTION_REASONS[answer["status"]]
        _digest(section["digest"])
        _range(section["start"], section["end"])
        return section, None

    return resolve


def _order(row: Json) -> tuple[str, ...]:
    return (*_key(row), _canonical(row))


def build_map(record: Json, reader: SourceReader, evaluate: Evaluator) -> Json:
    """Return the expected, conflicting, unresolved and excluded items of one input.

    `evaluate` gets a condition and the known features, returns true, false or null and
    raises ValueError for a malformed condition. An unresolved item is also expected. A
    conflicting ID is in no other set, because no claim about it can be trusted yet.
    """
    validate_input(record)
    record = copy.deepcopy(record)
    return _obligation_map(record, reader, evaluate, _resolver(record["scopes"], reader))


def _obligation_map(record: Json, reader: SourceReader, evaluate: Evaluator,
                    resolve: Resolver) -> Json:
    features = {name: observation["value"] for name, observation in record["features"].items()
                if observation["value"] is not None}
    claims = _listed_claims(record, features, evaluate)
    claims += _derived_claims(record["scopes"], features, reader)
    conflicts = _conflicts(claims)

    items: dict[Key, list[_Claim]] = defaultdict(list)
    disputed: dict[tuple[Any, ...], list[_Claim]] = defaultdict(list)
    for claim in claims:
        if claim.key[2] in conflicts:
            disputed[*claim.key, _canonical(claim.source), claim.condition,
                     claim.proof].append(claim)
        else:
            items[claim.key].append(claim)
    waivers: dict[Key, list[Json]] = defaultdict(list)
    for waiver in sorted(record["waivers"], key=lambda item: item["waiver_id"]):
        waivers[_key(waiver)].append(waiver)

    def is_current(waiver: Json) -> bool:
        section, reason = resolve(waiver, waiver["authority"])
        return reason is None and section["digest"] == waiver["authority"]["digest"]

    result: dict[str, list[Json]] = {
        "expected": [],
        "conflicting": [{**_merged(group), "reasons": conflicts[group[0].key[2]]}
                        for group in disputed.values()],
        "unresolved": [], "excluded": []}
    for key, group in items.items():
        row = {**_merged(group), "condition_result": _condition_result(group)}
        waiver = None
        if row["condition_result"] != "false":
            waiver = next(filter(is_current, waivers[key]), None)
            if waiver is None:
                section, reason = resolve(row, row["source"])
                result["expected"].append({**row, **_links(group), **section})
                if reason is not None:
                    result["unresolved"].append({**_identity(key), "source": row["source"],
                                                 "reason": reason})
                continue
        result["excluded"].append({**row, "waiver": waiver,
                                   "reason": "waived" if waiver else "condition_false"})
    return {name: sorted(rows, key=_order) for name, rows in result.items()}


# Reading receipts

def _deliveries(transfers: list[Json]) -> Deliveries:
    """Return the first record of each transfer, or null for an ID of different deliveries."""
    found: Deliveries = {}
    for transfer in sorted(transfers, key=lambda item: _time(item["observed_at"])):
        first = found.setdefault(transfer["transfer_id"], transfer)
        if first is not None and {**first, "observed_at": transfer["observed_at"]} != transfer:
            found[transfer["transfer_id"]] = None
    return found


def _covers(delivery: Json, receipt: Json, section: Json) -> bool:
    """Return whether a delivery brought the whole section to the role before its receipt."""
    return (_time(delivery["observed_at"]) <= _time(receipt["observed_at"])
            and all(delivery[name] == receipt[name] for name in ("role", "attempt_id", "epoch"))
            and delivery["path"] == receipt["source"]["path"]
            and delivery["start"] <= section["start"] and section["end"] <= delivery["end"])


def _live_digest(reader: SourceReader, delivery: Json) -> str | None:
    digest = reader.range_digest(delivery["path"], delivery["start"], delivery["end"])
    if digest is not None:
        _digest(digest)
    return digest


def _judge(receipt: Json, epoch: int, section: Json, deliveries: Deliveries,
           reader: SourceReader) -> tuple[str, str | None]:
    """Return the state that one receipt gives to a live section, and the reason."""
    if receipt["epoch"] < epoch:
        return "stale", "epoch_old"
    if receipt["source"]["digest"] != section["digest"]:
        return "stale", _CHANGED_SOURCE
    if receipt["transfer_id"] is None:
        return "current", None
    if receipt["transfer_id"] not in deliveries:
        return "missing", "transfer_missing"
    delivery = deliveries[receipt["transfer_id"]]
    if delivery is None:
        return "conflicting", _CONFLICTING_TRANSFER
    if not _covers(delivery, receipt, section):
        return "missing", "transfer_mismatch"
    if _live_digest(reader, delivery) != delivery["digest"]:
        return "stale", "transfer_changed"
    return "current", None


def _receipt_lookup(record: Json, reader: SourceReader, resolve: Resolver,
                    deliveries: Deliveries) -> Read:
    """Return a lookup that gives the reading of one section for an item's role and phase."""
    scopes = {_scope_key(scope): scope for scope in record["scopes"]}
    receipts: dict[tuple[Any, ...], list[Json]] = defaultdict(list)
    for receipt in sorted(record["receipts"], key=lambda item: item["receipt_id"]):
        receipts[*_scope_key(receipt), receipt["attempt_id"],
                 _place(receipt["source"])].append(receipt)

    def read(item: Json, source: Json) -> _Reading:
        section, reason = resolve(item, source)
        if reason is not None:
            return _Reading("missing", None, reason)
        scope = scopes[_scope_key(item)]
        readings = []
        for receipt in receipts[*_scope_key(item), scope["attempt_id"], _place(source)]:
            if receipt["epoch"] <= scope["epoch"]:
                state, reason = _judge(receipt, scope["epoch"], section, deliveries, reader)
                readings.append(_Reading(state, receipt["receipt_id"], reason))
        return min(readings, key=lambda reading: _BEST_FIRST.index(reading.state),
                   default=_Reading("missing", None, "receipt_missing"))

    return read


def _postponement(item: Json, action: Json) -> str | None:
    """Return why an action does not require an item, or null when it does."""
    distance = PHASES.index(item["phase"]) - PHASES.index(action["phase"])
    if distance > 0:
        return "phase_later"
    return "other_role" if distance == 0 and item["role"] != action["role"] else None


def _reading_columns(reading: _Reading) -> Json:
    """Return the reading view of a section. A disputed receipt proves no reading."""
    state = "missing" if reading.state == "conflicting" else reading.state
    return {"reading": state, "receipt": reading.receipt, "reason": reading.reason}


def _item_reading(item: Json, action: Json, read: Read) -> tuple[_Reading, list[Json]]:
    """Return the reading of an item and of each section that it depends on."""
    owner = read(item, item["source"])
    others = [(source, read(item, source)) for source in item["depends_on"]]
    worst = min([owner, *(reading for _, reading in others)],
                key=lambda reading: _WORST_FIRST.index(reading.state))
    if worst is not owner:
        worst = _Reading(worst.state, owner.receipt, f"dependency_{worst.state}")
    postponed = _postponement(item, action)
    if postponed == "phase_later" or (postponed and worst.state in ("missing", "stale")):
        worst = _Reading("pending", None, postponed)
    return worst, [{"source": source, **_reading_columns(reading)} for source, reading in others]


def _sections(item: Json) -> list[Json]:
    return [item["source"], *item["depends_on"]]


def _reading_sets(built: Json, action: Json, read: Read,
                  resolve: Resolver) -> dict[str, list[Json]]:
    """Return the reading view and put each expected item into exactly one set."""
    sets: dict[str, list[Json]] = {"expected": [], "current": [], "missing": [], "stale": [],
                                   "conflicting": list(built["conflicting"]), "pending": []}
    for item in built["expected"]:
        reading, dependencies = _item_reading(item, action, read)
        sets["expected"].append({**item, **_reading_columns(reading),
                                 "dependencies": dependencies})
        reasons = [] if reading.reason is None else [reading.reason]
        if reading.state == "pending":
            reasons += sorted({reason for source in _sections(item)
                               if (reason := resolve(item, source)[1]) is not None})
        sets[reading.state].append({**_identity(_key(item)), "source": item["source"],
                                    "reasons": reasons})
    sets["conflicting"].sort(key=_order)
    sets["covered"] = sets.pop("current")
    return sets


# Task pin

def _difference(reason: str, source: Json | None, pinned: str | None,
                effective: str | None) -> Json:
    return {"reason": reason, "source": source, "pinned": pinned, "effective": effective}


def _revoked_references(scopes: list[Json]) -> list[Json]:
    """Return each reference that any scope revokes. A revocation counts for every scope."""
    revoked = {_place(source): source for scope in scopes
               for source in scope["effective"]["revoked"]}
    return [revoked[place] for place in sorted(revoked)]


def _is_revoked(source: Json, revoked: list[Json]) -> bool:
    """Return whether a file is revoked. Any revoked part of it revokes the whole file."""
    return any(source["path"] == reference["path"] for reference in revoked)


def _used_paths(scope: Json, built: Json) -> set[str]:
    """Return every path that the pin, the items or the waivers of a scope rely on."""
    sources = list(scope["pin"]["sources"])
    for item in built["expected"]:
        if _scope_key(item) == _scope_key(scope):
            sources += _sections(item)
    sources += [item["waiver"]["authority"] for item in built["excluded"]
                if item["waiver"] is not None and _scope_key(item) == _scope_key(scope)]
    return {source["path"] for source in sources}


def _compare_sources(scope: Json, resolve: Resolver,
                     revoked: list[Json]) -> tuple[list[Json], list[Json]]:
    """Return the differences of the pinned sources and those that stay eligible."""
    differences, eligible = [], []
    for pinned in sorted(scope["pin"]["sources"], key=_place):
        section, reason = resolve(scope, pinned)
        if reason is None and section["digest"] != pinned["digest"]:
            reason = _CHANGED_SOURCE
        if reason is not None:
            differences.append(_difference(
                reason, {"path": pinned["path"], "heading": pinned["heading"]},
                pinned["digest"], section["digest"]))
        elif not _is_revoked(pinned, revoked):
            eligible.append(pinned)
    return differences, eligible


def _compare_pin(scope: Json, built: Json, resolve: Resolver, revoked: list[Json]) -> Json:
    """Compare the pin of one scope with what is in effect and live now."""
    pin, effective = scope["pin"], scope["effective"]
    differences = [_difference(f"{field}_changed", None, pin[field], effective[field])
                   for field in _RELEASE_FIELDS if pin[field] != effective[field]]
    used = _used_paths(scope, built)
    differences += [_difference("source_revoked", source, None, None)
                    for source in revoked if source["path"] in used]
    changed, eligible = _compare_sources(scope, resolve, revoked)
    differences += changed
    places = set(map(_place, pin["sources"]))
    differences += [_difference("load_unpinned", item["source"], None, item["digest"])
                    for item in built["expected"]
                    if _scope_key(item) == _scope_key(scope) and "derived" in item["origins"]
                    and _place(item["source"]) not in places]
    return {**{name: scope[name] for name in ("role", "phase", "attempt_id", "epoch")},
            "pin_state": "changed" if differences else "unchanged", "differences": differences,
            "eligible_sources": eligible}


# Transfers

def _transfer_summary(record: Json, items: list[Json], resolve: Resolver,
                      deliveries: Deliveries) -> Json:
    """Return counts and sent bytes of the deliveries, and the size of the needed sections."""
    reason = record["transfer_observation"]["reason"]
    if reason is None and None in deliveries.values():
        reason = _CONFLICTING_TRANSFER
    known = [delivery for delivery in deliveries.values() if delivery is not None]
    distinct = {tuple(delivery[name] for name in (
        "role", "attempt_id", "epoch", "path", "start", "end", "digest")) for delivery in known}
    values = {"deliveries": len(known), "repeats": len(known) - len(distinct),
              "transmitted_bytes": sum(item["end"] - item["start"] for item in known)}
    return {**{name: {"value": value if reason is None else None, "reason": reason}
               for name, value in values.items()},
            "static_bytes": _static_size(items, resolve)}


def _static_size(items: list[Json], resolve: Resolver) -> Json:
    """Return the size of all distinct sections that the items need, as an observation."""
    ranges = set()
    for item in items:
        for source in _sections(item):
            section, reason = resolve(item, source)
            if reason is not None:
                return {"value": None, "reason": "source_unresolved"}
            ranges.add((source["path"], section["start"], section["end"]))
    return {"value": sum(end - start for _, start, end in ranges), "reason": None}


# Decision before an action

def _gap(reason: str, role: str | None = None, phase: str | None = None,
         subject: str | None = None) -> Json:
    return {"reason": reason, "role": role, "phase": phase, "subject": subject}


def _map_gaps(built: Json, action: Json) -> list[Json]:
    """Return a gap for an acting role without obligations and for skipped tests."""
    gaps = []
    own = _scope_key(action)
    if not any(_scope_key(item) == own
               for name in ("expected", "excluded", "conflicting") for item in built[name]):
        gaps.append(_gap("obligations_missing", *own))
    implements = action["phase"] == "implementation" or (
        PHASES.index(action["phase"]) > PHASES.index("implementation")
        and any(item["phase"] == "implementation" for item in built["expected"]))
    if implements and not any(item["phase"] == "tests"
                              for name in ("expected", "excluded") for item in built[name]):
        gaps.append(_gap("phase_missing", phase="tests"))
    return gaps


def _authority_reason(action: Json, resolve: Resolver, revoked: list[Json]) -> str | None:
    """Return why the action has no current authority document, or null when it has one."""
    authority = action["authority"]
    if authority is None:
        return "authority_missing"
    if _is_revoked(authority, revoked):
        return "authority_revoked"
    section, reason = resolve(action, authority)
    if reason is None and section["digest"] != authority["digest"]:
        return "authority_changed"
    return reason


def _reservation_reason(remaining: str | None) -> str | None:
    if remaining is None:
        return "reservation_unknown"
    return None if remaining.strip("0.") else "reservation_exhausted"


def _purpose_reasons(action: Json, resolve: Resolver, revoked: list[Json]) -> list[str]:
    """Return what a research or protective action lacks in addition to its receipts."""
    if action["purpose"] == "ordinary":
        return []
    reasons = [_authority_reason(action, resolve, revoked)]
    if action["purpose"] == "research":
        reasons.append(_reservation_reason(action["remaining_reservation"]))
    return [reason for reason in reasons if reason is not None]


def check_before(record: Json, reader: SourceReader, evaluate: Evaluator) -> Json:
    """Decide whether every obligation that an action requires has a current receipt.

    An action requires the items of its own role and phase and of every role in earlier
    phases. The decision is complete only when none of them is missing, stale or
    conflicting and no gap remains. A protective action may be allowed by its own
    authority while the decision still reports the gaps.
    """
    validate_input(record)
    record = copy.deepcopy(record)
    action = record["action"]
    resolve = _resolver(record["scopes"], reader)
    built = _obligation_map(record, reader, evaluate, resolve)
    deliveries = _deliveries(record["transfers"])
    read = _receipt_lookup(record, reader, resolve, deliveries)
    sets = _reading_sets(built, action, read, resolve)
    revoked = _revoked_references(record["scopes"])
    scopes = [_compare_pin(scope, built, resolve, revoked)
              for scope in sorted(record["scopes"], key=_scope_key)]
    lacking = _purpose_reasons(action, resolve, revoked)

    gaps = _map_gaps(built, action)
    gaps += [_gap("pin_changed", *_scope_key(scope)) for scope in scopes if scope["differences"]]
    gaps += [_gap(_CONFLICTING_TRANSFER, subject=transfer_id)
             for transfer_id in sorted(deliveries) if deliveries[transfer_id] is None]
    gaps += [_gap(reason, *_scope_key(action)) for reason in lacking]
    blocked = gaps or sets["missing"] or sets["stale"] or sets["conflicting"]
    return {
        **{name: record[name] for name in ("schema_version", "project_id", "task_id", "record_id",
                                           "revision", "cutoff", "delivered_revision", "action")},
        "kind": "coverage", "check": "before", "decision": "gaps" if blocked else "complete",
        **sets, "excluded": built["excluded"], "gaps": gaps, "scopes": scopes,
        "transfers": _transfer_summary(record, built["expected"], resolve, deliveries),
        "protective_action_allowed": action["purpose"] == "protective" and not lacking}
