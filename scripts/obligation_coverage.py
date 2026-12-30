"""Map every expected obligation of one task to one live source, role and phase.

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
_TIME = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})(?:\.[0-9]+)?Z")
_CONDITION_RESULTS = {True: "true", False: "false", None: "unknown"}
_SECTION_REASONS = {"found": None, "missing": "source_missing", "repeated": "source_repeated",
                    "unavailable": "source_unavailable"}

# Only the presence of these fields and the outer shape of these lists are checked here.
_LATER_LISTS = {"interfaces", "changes", "receipts", "transfers", "evidence"}
_RECORD_FIELDS = {"schema_version", "kind", "project_id", "task_id", "record_id", "revision",
                  "cutoff", "delivered_revision", "action", "scopes", "features", "author",
                  "review", "transfer_observation", "waivers", "measurements", *_LATER_LISTS}
_ACTION_FIELDS = {"action_id", "boundary", "role", "phase", "purpose", "authority",
                  "remaining_reservation"}
_SCOPE_FIELDS = {"role", "phase", "attempt_id", "epoch", "actor", "workflow", "harness",
                 "authorized_paths", "pin", "effective"}
_RELEASE_FIELDS = {"policy", "release", "model"}
_AUTHOR_FIELDS = {"actor", "shared_at", "obligations"}
_REVIEW_FIELDS = {"actor", "sealed_at", "work_started_at", "assignment_id", "revisions",
                  "digest", "obligations"}
_OBLIGATION_FIELDS = {"obligation_id", "role", "phase", "source", "condition", "proof",
                      "interfaces", "depends_on", "surfaces"}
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
        """Return `path`, `condition` and the result true, false or null of every load."""


class _Claim(NamedTuple):
    """One statement of a list or a load declaration about an obligation."""

    key: Key
    source: Json
    condition: str | None
    result: bool | None
    proof: str
    origin: str
    links: Json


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


def _time(value: Any) -> None:
    match = _TIME.fullmatch(value) if isinstance(value, str) else None
    if match is None:
        raise ValueError("expected a UTC time such as 2026-01-31T00:00:00Z")
    datetime.fromisoformat(match[1])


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


def _validate_scope(scope: Any) -> None:
    _fields(scope, _SCOPE_FIELDS)
    _role_and_phase(scope)
    for field in ("attempt_id", "actor", "workflow", "harness"):
        _text(scope[field])
    _positive(scope["epoch"])
    _unique(_list(scope["authorized_paths"], _path))
    _fields(scope["pin"], _RELEASE_FIELDS | {"sources"})
    _fields(scope["effective"], _RELEASE_FIELDS | {"revoked"})
    for release in (scope["pin"], scope["effective"]):
        for field in _RELEASE_FIELDS:
            _text(release[field])
    _list(scope["pin"]["sources"], _pinned_reference)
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
    _observation(record["transfer_observation"])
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


def _identity(key: Key) -> Json:
    return dict(zip(("role", "phase", "obligation_id"), key))


def _listed_claims(record: Json, features: Mapping[str, str], evaluate: Evaluator) -> list[_Claim]:
    return [_Claim(_key(item), item["source"], item["condition"],
                   True if item["condition"] is None else evaluate(item["condition"], features),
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
        if answer["status"] != "found":
            return unread, _SECTION_REASONS[answer["status"]]
        _digest(answer["digest"])
        return {name: answer[name] for name in unread}, None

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
    features = {name: observation["value"] for name, observation in record["features"].items()
                if observation["value"] is not None}
    claims = _listed_claims(record, features, evaluate)
    claims += _derived_claims(record["scopes"], features, reader)
    conflicts = _conflicts(claims)
    resolve = _resolver(record["scopes"], reader)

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
