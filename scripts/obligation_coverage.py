"""Check the reading receipts and the evidence of every expected obligation of one task.

The check before an action requires current receipts. The check after it also requires
passing evidence and an independent list. Two finished records can be compared.

The transform is pure. It opens no file and uses no clock or network: the caller
supplies the record, a reader for the live sources and a condition evaluator. A
matching digest proves equal bytes and never who wrote them, so a result grants no
authority. Whatever cannot be resolved stays expected and is reported with a reason.

A recorded change expands the expected map. Every role from the implementation on must
read the contracts and restrictions of a changed interface, and from the review on each
surface of the change needs an obligation or a recorded exclusion. The code and the
documentation route have separate results, and no obligation closes a surface of both. A
publication is a surface of a code change unless it is known that none is required. An
exclusion closes it only through a waiver, and only if none is required.

A change that contradicts itself is refused. What it leaves unknown, or what contradicts
the obligations and interfaces of the record, is a gap. So a change must name every
recorded interface whose contract file it touches, and every interface that an obligation
for one of its surfaces names or whose party lists this obligation.

A heading path may leave out levels, so one section has several spellings. The live byte
ranges decide whether a part of a file holds another one or is the same one. The headings
decide only if a part cannot be read. Two arms are compared without any file. There an
exclusion counts for every heading that can mean the same contract, unless the arm is known
to require this contract under another heading.

Limits, because the record cannot show it or no rule decides with it:

- A change, interface or restriction that nobody records is not discovered.
- A surface of a deleted file closes only through a waiver or a condition that is known to
  be false, because an obligation for a surface depends on the changed file.
- Nothing records an interface as unaffected, so only naming it closes its gap.
- An obligation that is for no surface may name an interface whose parties do not list it.
- A change of the file that holds a restriction, but no contract, need not name the interface.
- A waiver for an obligation that nobody records is ignored.
- One change may follow a finding on one route alone, and a repair phase needs no finding.
- All parties of an interface are treated alike, whatever their part in it is.
- New behavior adds no surface to a code change.
- An owner whose heading is missing or repeated is followed by its text alone. This blocks no
  check for which the owner is excluded or belongs to a later phase.
- Two arms do not show that a heading holds a whole contract file, so an exclusion of one
  does not count for the other.
- The text of a finding decides nothing, except the reserved value `unknown`.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Callable, Hashable, Iterable, Mapping
import copy
from datetime import datetime
import functools
import hashlib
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
EVIDENCE_KINDS = ("check", "decision", "approval", "carried")
VERDICTS = ("pass", "fail", "inconclusive")
CHECKS = ("before", "after")
CONTRACT_PREFIX = "contract:"
_LIST_STATES = ("independent", "absent", "changed", "empty", "dependent", "late")
ARMS = ("control", "candidate")

_PATH = re.compile(r"(?:root|work|task):(?P<relative>[^\x00-\x1f\x7f]+)")
_HEADING = re.compile(r"#{1,6} [^\x00-\x1f\x7f]+")
_DIGEST = re.compile(r"[0-9a-f]{64}")
_TIME = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})(?:\.([0-9]+))?Z")
_AMOUNT = re.compile(r"[0-9]+(?:\.[0-9]+)?")
_CONDITION_RESULTS = {True: "true", False: "false", None: "unknown"}
_SECTION_REASONS = {"found": None, "missing": "source_missing", "repeated": "source_repeated",
                    "unavailable": "source_unavailable"}
_CHANGED_SOURCE = "source_changed"
_OLD_EPOCH = "epoch_old"
_REVOKED_SOURCE = "source_revoked"
_CONFLICTING_TRANSFER = "transfer_conflict"
_CONFLICTING_EVIDENCE = "evidence_conflict"
_DISPUTED_READINGS = (_CONFLICTING_TRANSFER, "dependency_conflicting")
# The worst state of its sections decides an item, the best receipt decides a section.
_WORST_FIRST = ("conflicting", "missing", "stale", "current")
_WORST_SURFACE_FIRST = ("conflicting", "missing", "stale", "pending", "covered", "excluded")
_BEST_FIRST = ("current", "conflicting", "stale", "missing")

# Every proof except reading needs evidence, which is either technical or procedural.
_SIDES = ("technical", "procedural")
_PROOF_SIDES = {"check": "technical", "decision": "procedural", "approval": "procedural"}
_VERDICT_STATES = {"pass": "passed", "fail": "failed", "inconclusive": "inconclusive"}
# A negative or disputed result outweighs a pass, and a pass outweighs what no longer counts.
_STRONGEST_FIRST = ("failed", "inconclusive", "conflicting", "passed", "stale", "missing",
                    "not_required")
_UNPROVEN = {"failed": "missing", "inconclusive": "missing", "conflicting": "conflicting",
             "stale": "stale", "missing": "missing"}
# Evidence of these states counts against an item whatever proof the item needs.
_WITHHOLDING = ("failed", "inconclusive", "conflicting")
_WORKING_PHASES = ("implementation", "repair")

# Every change needs the surfaces of its route, and one that follows a finding the repair ones too.
_IMPLEMENTATION = "implementation"
_PUBLICATION = "publication"
_REUSE_SITES = "reuse_sites"
_ROUTE_SURFACES = {
    "code": ("interface_consumers", "tests", "integration"),
    "documentation": ("audience", "page", "parser", "help_text", "rendered_examples",
                      "incoming_links", "generation", _PUBLICATION)}
_REPRODUCTION = "reproduction"
_REPAIR_SURFACES = (_REPRODUCTION, _REUSE_SITES, "integrated_revision", "memory",
                    _PUBLICATION)
_SURFACES = {_IMPLEMENTATION, *_REPAIR_SURFACES, *_ROUTE_SURFACES["code"],
             *_ROUTE_SURFACES["documentation"]}
ROUTES = tuple(_ROUTE_SURFACES)
_SURFACE_PHASES = PHASES[PHASES.index("review"):]
# From this phase on every role reads the contracts and restrictions of a changed interface.
_EXPANDED_PHASES = PHASES[PHASES.index("implementation"):]
_UNLISTED = "obligation_unlisted"
UNKNOWN_FINDING = "unknown"  # Reserved value of `after_finding`
# Between the parts of a heading path, of a contract ID and of the subject of a gap
_SEPARATOR = " → "

_RECORD_FIELDS = {"schema_version", "kind", "project_id", "task_id", "record_id", "revision",
                  "cutoff", "delivered_revision", "action", "scopes", "features", "author",
                  "review", "receipts", "transfer_observation", "transfers", "evidence",
                  "waivers", "measurements", "interfaces", "changes"}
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
_INTERFACE_FIELDS = {"interface_id", "producer", "consumers", "verification_owner", "parties"}
_CHANGE_FIELDS = {"change_id", "route", "path", "interfaces", "promises_behavior", "after_finding",
                  _REUSE_SITES, "publication_required"}
_SURFACE_FIELDS = {"change_id", "route", "surface", "site"}
_WAIVER_FIELDS = {"waiver_id", "role", "phase", "obligation_id", "nonapplicability", "authority"}
_EVIDENCE_FIELDS = {"evidence_id", "revision", "role", "phase", "obligation_id", "attempt_id",
                    "epoch", "actor", "kind", "verdict", "delivered_revision", "inputs",
                    "authority", "observed_at"}
# A later revision of evidence may change its result, but not whose result about what it is.
_EVIDENCE_IDENTITY = ("role", "phase", "obligation_id", "attempt_id", "epoch", "actor", "kind",
                      "delivered_revision")
_AMOUNTS = ("token_count", "byte_size", "duration_ms")
_MEASUREMENT_FIELDS = {"reason", "expense_ids", *_AMOUNTS}

# Fields of a finished record
_COPIED_FIELDS = ("schema_version", "project_id", "task_id", "record_id", "revision", "cutoff",
                  "delivered_revision", "action", "measurements")
_SETS = ("covered", "missing", "conflicting", "stale", "pending")
_COVERAGE_FIELDS = {*_COPIED_FIELDS, *_SETS, "kind", "check", "decision", "expected", "observed",
                    "excluded", "gaps", "for_review", "independent_list", "review_digest",
                    "scopes", "interfaces", "routes", "transfers", "protective_action_allowed",
                    "input_digest", "record_digest"}
_KEY_FIELDS = {"role", "phase", "obligation_id"}
_SURFACE_ROW_FIELDS = {"surface", "site", "state", "reason", "obligations"}
_SET_ROW_FIELDS = {*_KEY_FIELDS, "source", "reasons"}
_MAP_ROW_FIELDS = {*_KEY_FIELDS, "source", "condition", "proof", "origins"}
_READING_FIELDS = {"reading", "receipt", "reason"}
_EXPECTED_FIELDS = {*_MAP_ROW_FIELDS, *_READING_FIELDS, "condition_result", "interfaces",
                    "depends_on", "surfaces", "digest", "start", "end", "dependencies",
                    "technical", "procedural", "evidence", "evidence_reason"}
_COMPARISON_FIELDS = {"schema_version", "kind", "baseline", "arms", "treatment_differences",
                      "resources"}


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
    listed: bool = True  # False for a restriction that no list and no load names


class _Part(NamedTuple):
    """One section or file, with its live byte range if it can be read."""

    source: Json
    span: tuple[int, int] | None


class _Input(NamedTuple):
    """One source that evidence names, with its live section or the reason why it has none."""

    source: Json
    section: Json
    reason: str | None


class _Proof(NamedTuple):
    """The state that one side of an item has, with the evidence and reason that decided it."""

    state: str
    evidence: str | None
    reason: str | None


class _Rules(NamedTuple):
    """What every piece of evidence of one record is judged against."""

    scopes: dict[tuple[str, str], Json]
    delivered: str | None
    implementing: set[str]
    disputed: list[str]
    revoked: list[Json]
    resolve: Resolver


class _Reading(NamedTuple):
    """The state of one section for one role, with the receipt and reason that decided it."""

    state: str
    receipt: str | None
    reason: str | None


# Change ID, route, surface and site
Target = tuple[str, str, str, str | None]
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


def _boolean(value: Any) -> None:
    if type(value) is not bool:
        raise ValueError("expected true or false")


def _require(holds: bool, message: str) -> None:
    if not holds:
        raise ValueError(message)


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
            _HEADING.fullmatch(part) for part in heading.split(_SEPARATOR))):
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
    _validate_surfaces(item["surfaces"])


def _validate_surface(surface: Any) -> None:
    """Check one surface of a change that an obligation covers."""
    _fields(surface, _SURFACE_FIELDS)
    _text(surface["change_id"])
    _choice(surface["route"], ROUTES)
    _choice(surface["surface"], _SURFACES)
    if surface["site"] is not None:
        _text(surface["site"])
        _require(surface["surface"] == _REUSE_SITES, "only a reuse site names a site")


def _validate_surfaces(value: Any) -> None:
    _unique(map(_target, _list(value, _validate_surface)))


def _validate_party(party: Any) -> None:
    _fields(party, {"party_id", "contract", "obligation_ids"})
    _text(party["party_id"])
    _reference(party["contract"])
    _require(_SEPARATOR not in party["contract"]["path"],
             "the path of a contract cannot hold the separator of its ID")
    _unique(_list(party["obligation_ids"], _text))


def _validate_interface(interface: Any) -> None:
    """Check that producer, consumers and verification owner are exactly the parties."""
    _fields(interface, _INTERFACE_FIELDS)
    for field in ("interface_id", "producer", "verification_owner"):
        _text(interface[field])
    users = [interface["producer"], *_list(interface["consumers"], _text)]
    _unique(users)
    parties = [party["party_id"] for party in _list(interface["parties"], _validate_party)]
    _unique(parties)
    _require(set(parties) == {*users, interface["verification_owner"]},
             "every party has a contract and a part in the interface")


def _validate_change(change: Any) -> None:
    _fields(change, _CHANGE_FIELDS)
    _text(change["change_id"])
    _choice(change["route"], ROUTES)
    _path(change["path"])
    _unique(_list(change["interfaces"], _text))
    if change["after_finding"] is not None:
        _text(change["after_finding"])
    for field in ("promises_behavior", "publication_required"):
        _observation(change[field])
        if change[field]["value"] is not None:
            _boolean(change[field]["value"])
    _observation(change[_REUSE_SITES])
    if change[_REUSE_SITES]["value"] is not None:
        _unique(_list(change[_REUSE_SITES]["value"], _text))
    _require(change["after_finding"] is not None or not change[_REUSE_SITES]["value"],
             "reuse sites need a finding")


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


def _validate_evidence(evidence: Any) -> None:
    _fields(evidence, _EVIDENCE_FIELDS)
    for field in ("evidence_id", "obligation_id", "attempt_id", "actor", "delivered_revision"):
        _text(evidence[field])
    _role_and_phase(evidence)
    _positive(evidence["revision"])
    _positive(evidence["epoch"])
    _choice(evidence["kind"], EVIDENCE_KINDS)
    _choice(evidence["verdict"], VERDICTS)
    _unique(map(_place, _list(evidence["inputs"], _pinned_reference)))
    if evidence["authority"] is not None:
        _pinned_reference(evidence["authority"])


def _validate_count(observation: Any) -> None:
    _observation(observation)
    value = observation["value"]
    if value is not None and (type(value) is not int or value < 0):
        raise ValueError("expected a nonnegative count")


def _validate_measurements(measurements: Any) -> None:
    """Check the optional measurements, which are shown and never decide anything."""
    _object(measurements)
    if not measurements.keys() <= _MEASUREMENT_FIELDS:
        raise ValueError(f"expected only the measurements {sorted(_MEASUREMENT_FIELDS)}")
    if "reason" in measurements:
        _text(measurements["reason"])
    _unique(_list(measurements.get("expense_ids", []), _text))
    for name in _AMOUNTS:
        if name in measurements:
            _validate_count(measurements[name])


def _validate_deliveries(record: Json) -> None:
    """Check receipts, transfers and evidence. Only receipts may not be recorded twice."""
    _observation(record["transfer_observation"])
    observed = record["transfer_observation"]["value"]
    if observed is not None and observed is not True:
        raise ValueError("expected true or null as the transfer observation")
    receipts = _list(record["receipts"], _validate_receipt)
    _unique(receipt["receipt_id"] for receipt in receipts)
    cutoff = _time(record["cutoff"])
    for item in (receipts + _list(record["transfers"], _validate_transfer)
                 + _list(record["evidence"], _validate_evidence)):
        if _time(item["observed_at"]) > cutoff:
            raise ValueError("observed after the cutoff")


def _validate_version(record: Json, kind: str) -> None:
    if type(record["schema_version"]) is not int or record["schema_version"] != SCHEMA_VERSION:
        raise ValueError("unsupported schema version")
    _choice(record["kind"], (kind,))


def _validate_copied(record: Json) -> None:
    """Check the fields that an input and its finished record share."""
    for field in ("project_id", "task_id", "record_id"):
        _text(record[field])
    _positive(record["revision"])
    _time(record["cutoff"])
    _observation(record["delivered_revision"])
    if record["delivered_revision"]["value"] is not None:
        _text(record["delivered_revision"]["value"])
    _validate_action(record["action"])
    _validate_measurements(record["measurements"])


def validate_input(record: Any) -> None:
    """Raise ValueError unless the record is a supported coverage input."""
    _fields(record, _RECORD_FIELDS)
    _validate_version(record, "coverage_input")
    _validate_copied(record)
    _validate_deliveries(record)
    _unique(item["interface_id"] for item in _list(record["interfaces"], _validate_interface))
    _unique(map(_change_key, _list(record["changes"], _validate_change)))

    _object(record["features"])
    for name, observation in record["features"].items():
        _text(name)
        _observation(observation)
        if observation["value"] is not None:
            _text(observation["value"])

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
    _sha256(record)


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


def _normalized(value: Any) -> Any:
    """Return a copy in which the order of every list is fixed, because no order has a meaning."""
    if isinstance(value, dict):
        return {name: _normalized(item) for name, item in value.items()}
    if isinstance(value, list):
        return sorted(map(_normalized, value), key=_canonical)
    return value


def _sha256(value: Any) -> str:
    """Return the digest of a JSON value, or raise ValueError when it has no UTF-8 form."""
    try:
        return hashlib.sha256(_canonical(value).encode()).hexdigest()
    except (TypeError, UnicodeEncodeError) as error:
        raise ValueError("expected JSON values with text that UTF-8 can encode") from error


def _obligations_digest(obligations: list[Json]) -> str:
    return _sha256(sorted(obligations, key=_canonical))


def _scope_key(item: Json) -> tuple[str, str]:
    return item["role"], item["phase"]


def _key(item: Json) -> Key:
    return item["role"], item["phase"], item["obligation_id"]


def _change_key(item: Json) -> tuple[str, str]:
    return item["change_id"], item["route"]


def _target(surface: Json) -> Target:
    return (*_change_key(surface), surface["surface"], surface["site"])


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


def _changed_interfaces(record: Json) -> list[Json]:
    named = _changed_names(record["changes"])
    return [item for item in record["interfaces"] if item["interface_id"] in named]


def _contract_id(contract: Json) -> str:
    return CONTRACT_PREFIX + _SEPARATOR.join(
        part for part in (contract["path"], contract["heading"]) if part is not None)


def _reading_claim(key: Key, source: Json, *, listed: bool = True) -> _Claim:
    return _Claim(key, source, None, True, "reading", "change",
                  {"interfaces": [], "depends_on": [], "surfaces": []}, listed)


def _any_condition(records: list[_Claim]) -> tuple[str | None, bool | None]:
    """Return one condition and result that hold when any of the recorded ones holds.

    An unknown result stays unknown unless another one is true. The evaluator never gets
    the joined text.
    """
    conditions = {claim.condition for claim in records}
    results = {claim.result for claim in records}
    result = True if True in results else None if None in results else False
    if None in conditions:
        return None, result
    if len(conditions) == 1:
        return conditions.pop(), result
    return " or ".join(f"({condition})" for condition in sorted(conditions)), result


def _restriction_claims(key: Key, contract: Json, records: list[_Claim]) -> list[_Claim]:
    """Return what a role must know about one restriction of a changed interface.

    The role keeps its own record of the restriction. It must read what is recorded for
    another role. A load may have another condition in each workflow, so a role without
    this load must read it unless every recorded condition is known to be false. Without
    any record only the contract shows where the restriction is.
    """
    own = [claim for claim in records if claim.key == key]
    if own:
        return [claim._replace(origin="change") for claim in own]
    if records and key[2].startswith(LOAD_PREFIX):
        condition, result = _any_condition(records)
        records = [claim._replace(condition=condition, result=result) for claim in records]
    if records:
        return [claim._replace(key=key, proof="reading", origin="change",
                               links={**claim.links, "surfaces": []}) for claim in records]
    return [_reading_claim(key, contract, listed=False)]


def _expanded_claims(record: Json, claims: list[_Claim]) -> list[_Claim]:
    """Return the contracts and restrictions of every changed interface for each later role."""
    records: dict[str, list[_Claim]] = defaultdict(list)
    for claim in claims:
        records[claim.key[2]].append(claim)
    parties = sorted((party for interface in _changed_interfaces(record)
                      for party in interface["parties"]),
                     key=lambda party: _place(party["contract"]))
    contracts = {_contract_id(party["contract"]): party["contract"] for party in parties}
    # The last contract in a fixed order stands for a restriction that several of them name.
    restrictions = {obligation_id: party["contract"] for party in parties
                    for obligation_id in party["obligation_ids"]}
    expanded = []
    for scope in record["scopes"]:
        if scope["phase"] not in _EXPANDED_PHASES:
            continue
        owner = _scope_key(scope)
        for name, contract in contracts.items():
            expanded.append(_reading_claim((*owner, name), contract))
        for name, contract in restrictions.items():
            expanded += _restriction_claims((*owner, name), contract, records[name])
    return expanded


def _spot(item: Json, source: Json, resolve: Resolver) -> Hashable:
    """Return the live range of a source as its identity, or its text if it cannot be read."""
    section, reason = resolve(item, source)
    return (source["path"], section["start"], section["end"]) if reason is None else _place(source)


def _holds(outer: _Part, inner: _Part) -> bool:
    """Return whether a part of a file holds another part of the same file or is the same one.

    The live ranges show it for every spelling. The headings decide if a part cannot be read.
    """
    if outer.span is not None and inner.span is not None:
        return outer.span[0] <= inner.span[0] and inner.span[1] <= outer.span[1]
    heading, other = outer.source["heading"], inner.source["heading"]
    return heading in (None, other) or (other or "").startswith(heading + _SEPARATOR)


def _reachable(sources: list[Json], needs: Callable[[str, str | None], list[Json]]) -> list[Json]:
    """Return the sources and everything that the owners of a part of them depend on."""
    found = {_place(source): source for source in sources}
    waiting = list(sources)
    while waiting:
        outer = waiting.pop()
        added = {_place(source): source for source in needs(outer["path"], outer["heading"])
                 if _place(source) not in found}
        found.update(added)
        waiting += added.values()
    return list(found.values())


def _with_dependencies(record: Json, claims: list[_Claim], resolve: Resolver) -> list[_Claim]:
    """Add the sections that a claim depends on because of the recorded changes.

    An obligation for a surface depends on the changed file, and every dependency brings
    those of the obligations that own a part of it. Without a change nothing is added. A file
    is read if any scope may read it, because the owner can belong to another role.
    """
    changes = record["changes"]
    if not changes:
        return claims
    files = {_change_key(change): {"path": change["path"], "heading": None}
             for change in changes}
    readers = {path: scope for scope in record["scopes"] for path in scope["authorized_paths"]}

    def part(source: Json) -> _Part:
        if source["path"] not in readers:
            return _Part(source, None)
        section, reason = resolve(readers[source["path"]], source)
        return _Part(source, None if reason else (section["start"], section["end"]))

    owners: dict[str, list[tuple[_Part, list[Json]]]] = defaultdict(list)
    for claim in claims:
        if claim.links["depends_on"]:
            owners[claim.source["path"]].append((part(claim.source), claim.links["depends_on"]))

    @functools.cache
    def needs(path: str, heading: str | None) -> list[Json]:
        outer = part({"path": path, "heading": heading})
        return [source for owned, depends_on in owners.get(path, []) if _holds(outer, owned)
                for source in depends_on]

    def extended(claim: _Claim) -> _Claim:
        changed = [files[_change_key(surface)] for surface in claim.links["surfaces"]
                   if _change_key(surface) in files]
        depends_on = _reachable([*claim.links["depends_on"], *changed], needs)
        return claim._replace(links={**claim.links, "depends_on": depends_on})

    return [extended(claim) for claim in claims]


def _claims(record: Json, reader: SourceReader, evaluate: Evaluator,
            resolve: Resolver) -> list[_Claim]:
    """Return every claim of the lists, the load declarations and the changes."""
    features = {name: observation["value"] for name, observation in record["features"].items()
                if observation["value"] is not None}
    claims = _listed_claims(record, features, evaluate)
    claims += _derived_claims(record["scopes"], features, reader)
    return _with_dependencies(record, claims + _expanded_claims(record, claims), resolve)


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


def _distinct(item: Json, sources: list[Json], resolve: Resolver) -> list[Json]:
    """Return one spelling of each section. The whole file is preferred to a heading."""
    found: dict[Hashable, Json] = {}
    for source in sorted(sources, key=_place):
        found.setdefault(_spot(item, source, resolve), source)
    return sorted(found.values(), key=_canonical)


def _disputed_links(claims: list[_Claim], built: Json) -> list[Json]:
    """Return what the lists name for each conflicting key, whose rows do not show it."""
    disputed: dict[Key, list[_Claim]] = {_key(row): [] for row in built["conflicting"]}
    for claim in claims:
        if claim.key in disputed:
            disputed[claim.key].append(claim)
    return [{**_identity(key), **_links(group)} for key, group in disputed.items()]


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
    resolve = _resolver(record["scopes"], reader)
    return _obligation_map(record, _claims(record, reader, evaluate, resolve), resolve)


def _obligation_map(record: Json, claims: list[_Claim], resolve: Resolver) -> Json:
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
    revoked = _revoked_references(record["scopes"])

    def is_current(waiver: Json) -> bool:
        return _authority_reason(waiver, waiver["authority"], resolve, []) is None

    def is_revoked(waiver: Json) -> bool:
        return _is_revoked(waiver["authority"], revoked)

    result: dict[str, list[Json]] = {
        "expected": [],
        "conflicting": [{**_merged(group), "reasons": conflicts[group[0].key[2]]}
                        for group in disputed.values()],
        "unresolved": [], "excluded": []}
    for key, group in items.items():
        row = {**_merged(group), "condition_result": _condition_result(group)}
        waiver = None
        if row["condition_result"] != "false":
            # A revoked waiver is the last choice. It still excludes, and the pin blocks it.
            waiver = min(filter(is_current, waivers[key]), key=is_revoked, default=None)
            if waiver is None:
                section, reason = resolve(row, row["source"])
                links = _links(group)
                result["expected"].append({**row, **links, "depends_on": _distinct(
                    row, links["depends_on"], resolve), **section})
                if reason is None and not all(claim.listed for claim in group):
                    reason = _UNLISTED
                if reason is not None:
                    result["unresolved"].append({**_identity(key), "source": row["source"],
                                                 "reason": reason})
                continue
        links = _links(group)
        result["excluded"].append({**row, "interfaces": links["interfaces"],
                                   "surfaces": links["surfaces"], "waiver": waiver,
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
        return "stale", _OLD_EPOCH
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
                    deliveries: Deliveries, unlisted: set[Key]) -> Read:
    """Return a lookup that gives the reading of one section for an item's role and phase."""
    scopes = {_scope_key(scope): scope for scope in record["scopes"]}
    receipts: dict[tuple[Any, ...], list[Json]] = defaultdict(list)
    for receipt in sorted(record["receipts"], key=lambda item: item["receipt_id"]):
        receipts[*_scope_key(receipt), receipt["attempt_id"],
                 _spot(receipt, receipt["source"], resolve)].append(receipt)

    def read(item: Json, source: Json) -> _Reading:
        section, reason = resolve(item, source)
        if reason is None and _key(item) in unlisted:
            reason = _UNLISTED
        if reason is not None:
            return _Reading("missing", None, reason)
        scope = scopes[_scope_key(item)]
        readings = []
        for receipt in receipts[*_scope_key(item), scope["attempt_id"],
                                _spot(item, source, resolve)]:
            if receipt["epoch"] <= scope["epoch"]:
                state, reason = _judge(receipt, scope["epoch"], section, deliveries, reader)
                readings.append(_Reading(state, receipt["receipt_id"], reason))
        return min(readings, key=lambda reading: _BEST_FIRST.index(reading.state),
                   default=_Reading("missing", None, "receipt_missing"))

    return read


def _postponement(item: Json, action: Json, check: str) -> str | None:
    """Return why a check does not require an item, or null when it does.

    Only the check before an action leaves out the other roles of the same phase.
    """
    distance = PHASES.index(item["phase"]) - PHASES.index(action["phase"])
    if distance > 0:
        return "phase_later"
    return ("other_role" if check == "before" and distance == 0
            and item["role"] != action["role"] else None)


def _reading_columns(reading: _Reading) -> Json:
    """Return the reading view of a section. A disputed receipt proves no reading."""
    state = "missing" if reading.state == "conflicting" else reading.state
    return {"reading": state, "receipt": reading.receipt, "reason": reading.reason}


def _item_reading(item: Json, postponed: str | None, read: Read) -> tuple[_Reading, list[Json]]:
    """Return the reading of an item and of each section that it depends on."""
    owner = read(item, item["source"])
    others = [(source, read(item, source)) for source in item["depends_on"]]
    worst = min([owner, *(reading for _, reading in others)],
                key=lambda reading: _WORST_FIRST.index(reading.state))
    if worst is not owner:
        worst = _Reading(worst.state, owner.receipt, f"dependency_{worst.state}")
    if postponed == "phase_later" or (postponed and worst.state in ("missing", "stale")):
        worst = _Reading("pending", None, postponed)
    return worst, [{"source": source, **_reading_columns(reading)} for source, reading in others]


def _sections(item: Json) -> list[Json]:
    return [item["source"], *item["depends_on"]]


def _proof_set(state: str) -> str:
    """Return how a technical or procedural state counts next to a reading state."""
    return _UNPROVEN.get(state, "current")


def _placement(row: Json) -> tuple[str, list[str]]:
    """Return the set of an expected row and its reasons, which follow from its states."""
    reasons = [reason for reason in (row["reason"], row["evidence_reason"]) if reason is not None]
    if row["reading"] == "pending":
        return "pending", reasons
    reading = "conflicting" if row["reason"] in _DISPUTED_READINGS else row["reading"]
    states = [reading, *(_proof_set(row[side]) for side in _SIDES)]
    worst = min(states, key=_WORST_FIRST.index)
    return "covered" if worst == "current" else worst, reasons


def _sets(built: Json, action: Json, check: str, read: Read,
          prove: Callable[[Json], Json], resolve: Resolver,
          unlisted: set[Key]) -> dict[str, list[Json]]:
    """Return the states of every expected item and put each item into exactly one set."""
    sets: dict[str, list[Json]] = {"expected": [], **{name: [] for name in _SETS},
                                   "conflicting": list(built["conflicting"])}
    for item in built["expected"]:
        reading, dependencies = _item_reading(item, _postponement(item, action, check), read)
        judged = check == "after" and reading.state != "pending"
        row = {**item, **_reading_columns(reading), "dependencies": dependencies,
               **(prove(item) if judged else _unjudged(item))}
        sets["expected"].append(row)
        name, reasons = _placement(row)
        if name == "pending":
            found = {resolve(item, source)[1] for source in _sections(item)}
            if _key(item) in unlisted:
                found.add(_UNLISTED)
            reasons += sorted(reason for reason in found if reason is not None)
        sets[name].append({**_identity(_key(item)), "source": item["source"], "reasons": reasons})
    sets["conflicting"].sort(key=_order)
    return sets


# Evidence

def _implementing_actors(record: Json) -> set[str]:
    """Return who cannot judge the work: its author and the workers that change it."""
    return {record["author"]["actor"], *(scope["actor"] for scope in record["scopes"]
                                         if scope["phase"] in _WORKING_PHASES)}


def _unjudged(item: Json) -> Json:
    """Return the evidence columns of an item whose evidence this check does not require."""
    required = _PROOF_SIDES.get(item["proof"])
    return {**{side: "pending" if side == required else "not_required"
               for side in _SIDES}, "evidence": None, "evidence_reason": None}


def _latest_evidence(evidence: list[Json]) -> tuple[list[Json], list[str]]:
    """Return the highest revision of each evidence ID and every ID in conflict.

    An ID is in conflict when its highest revision has different contents, when its
    revisions differ in more than the result, or when a later one was observed earlier.
    All records of such an ID are returned.
    """
    records: dict[str, dict[str, Json]] = defaultdict(dict)
    for item in map(_normalized, evidence):
        records[item["evidence_id"]][_canonical(item)] = item
    latest, disputed = [], []
    for evidence_id, distinct in sorted(records.items()):
        items = [distinct[text] for text in sorted(distinct)]
        highest = max(item["revision"] for item in items)
        current = [item for item in items if item["revision"] == highest]
        times = [_time(item["observed_at"])
                 for item in sorted(items, key=lambda item: (item["revision"],
                                                             _time(item["observed_at"])))]
        if (len(current) > 1 or times != sorted(times)
                or len({tuple(item[name] for name in _EVIDENCE_IDENTITY) for item in items}) > 1):
            disputed.append(evidence_id)
            current = items
        latest += current
    return latest, disputed


def _outdated(evidence: Json, scope: Json, inputs: list[_Input], rules: _Rules) -> str | None:
    """Return why evidence is known to be about an older state, or null."""
    if evidence["epoch"] < scope["epoch"]:
        return _OLD_EPOCH
    if rules.delivered is not None and evidence["delivered_revision"] != rules.delivered:
        return "revision_other"
    if any(item.reason is None and item.section["digest"] != item.source["digest"]
           for item in inputs):
        return "input_changed"
    return None


def _input_reason(item: Json, inputs: list[_Input], rules: _Rules) -> str | None:
    """Return why the inputs of evidence cannot support an item, or null when they do."""
    unread = next((entry.reason for entry in inputs if entry.reason is not None), None)
    if unread is not None:
        return unread
    if any(_is_revoked(entry.source, rules.revoked) for entry in inputs):
        return _REVOKED_SOURCE
    named = {_spot(item, entry.source, rules.resolve) for entry in inputs}
    needed = {_spot(item, source, rules.resolve) for source in _sections(item)}
    return None if needed <= named else "inputs_incomplete"


def _lacking(evidence: Json, item: Json, scope: Json, inputs: list[_Input],
             rules: _Rules) -> str | None:
    """Return what a pass lacks although nothing shows that it is outdated."""
    if evidence["epoch"] > scope["epoch"]:
        return "epoch_later"
    if rules.delivered is None:
        return "revision_unknown"
    reason = _input_reason(item, inputs, rules)
    if reason is not None:
        return reason
    if item["proof"] == "decision" and evidence["actor"] in rules.implementing:
        return "decision_dependent"
    if evidence["kind"] in ("approval", "carried"):
        return _authority_reason(item, evidence["authority"], rules.resolve, rules.revoked)
    return None


def _judge_evidence(evidence: Json, item: Json, scope: Json,
                    rules: _Rules) -> tuple[str, str | None]:
    """Return the state that one piece of evidence gives to an item, and the reason.

    A negative verdict needs none of the rules for a pass. It stops counting only when
    it is known to be outdated, so nobody can dismiss it by doubting its form.
    """
    if evidence["evidence_id"] in rules.disputed:
        return "conflicting", _CONFLICTING_EVIDENCE
    inputs = [_Input(source, *rules.resolve(item, source)) for source in evidence["inputs"]]
    outdated = _outdated(evidence, scope, inputs, rules)
    if evidence["verdict"] != "pass" and outdated is None:
        return _VERDICT_STATES[evidence["verdict"]], f"verdict_{evidence['verdict']}"
    if evidence["kind"] not in (item["proof"], "carried"):
        return "missing", "proof_mismatch"
    if outdated is not None:
        return "stale", outdated
    reason = _lacking(evidence, item, scope, inputs, rules)
    return ("passed", None) if reason is None else ("missing", reason)


def _decisive(proofs: list[_Proof], order: Callable[[_Proof], int]) -> _Proof:
    """Return the first proof in an order and prefer one that names its evidence."""
    return min(proofs, key=lambda proof: (order(proof), proof.evidence is None))


def _proof_columns(item: Json, evidence: list[Json], rules: _Rules) -> Json:
    """Return the evidence columns of an item from the latest evidence that names it."""
    required = _PROOF_SIDES.get(item["proof"])
    scope = rules.scopes.get(_scope_key(item))
    proofs = {side: [_Proof("missing", None, "evidence_missing") if side == required
                     else _Proof("not_required", None, None)] for side in _SIDES}
    for entry in evidence:
        if scope is None or entry["attempt_id"] != scope["attempt_id"]:
            continue
        state, reason = _judge_evidence(entry, item, scope, rules)
        side = _PROOF_SIDES.get(entry["kind"], required or "technical")
        if side == required or state in _WITHHOLDING:
            proofs[side].append(_Proof(state, entry["evidence_id"], reason))
    best = {side: _decisive(found, lambda proof: _STRONGEST_FIRST.index(proof.state))
            for side, found in proofs.items()}
    worst = _decisive(list(best.values()),
                      lambda proof: _WORST_FIRST.index(_proof_set(proof.state)))
    return {**{side: proof.state for side, proof in best.items()},
            "evidence": worst.evidence, "evidence_reason": worst.reason}


def _evidence_lookup(latest: list[Json], rules: _Rules) -> Callable[[Json], Json]:
    """Return a lookup that gives the evidence columns of an item."""
    found: dict[Key, list[Json]] = defaultdict(list)
    for evidence in latest:
        found[_key(evidence)].append(evidence)
    return lambda item: _proof_columns(item, found.get(_key(item), []), rules)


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
    differences += [_difference(_REVOKED_SOURCE, source, None, None)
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


# Changes

def _required_surfaces(change: Json) -> list[tuple[str, str | None]]:
    """Return each surface that a change needs, with one entry for each named reuse site."""
    names = list(_ROUTE_SURFACES[change["route"]])
    if change["route"] == "documentation" and change["promises_behavior"]["value"] is not False:
        names.append(_IMPLEMENTATION)
    if change["publication_required"]["value"] is not False:
        names.append(_PUBLICATION)
    if change["after_finding"] is not None:
        names += _REPAIR_SURFACES
    sites = sorted(change[_REUSE_SITES]["value"] or []) or [None]
    return [(name, site) for name in dict.fromkeys(names)
            for site in (sites if name == _REUSE_SITES else [None])]


def _fillers(claims: list[_Claim], built: Json) -> dict[Target, set[Key]]:
    """Return the items that need or excuse evidence for each surface.

    A reading obligation has no evidence and a conflicting one cannot be trusted.
    """
    kept = {_key(row) for name in ("expected", "excluded") for row in built[name]
            if row["proof"] != "reading"}
    found: dict[Target, set[Key]] = defaultdict(set)
    for claim in claims:
        if claim.key in kept:
            for surface in claim.links["surfaces"]:
                found[_target(surface)].add(claim.key)
    return found


def _shared_keys(changes: list[Json], fillers: Mapping[Target, set[Key]]) -> set[Key]:
    """Return the items that fill surfaces of both routes. Their evidence closes neither."""
    found: dict[str, set[Key]] = {route: set() for route in ROUTES}
    for change in changes:
        for surface in _required_surfaces(change):
            found[change["route"]] |= fillers.get((*_change_key(change), *surface), set())
    return set.intersection(*found.values())


def _refused(change: Json, surface: str, keys: set[Key], exclusions: Mapping[Key, str]) -> set[Key]:
    """Return the items whose exclusion does not excuse an absent publication."""
    if surface != _PUBLICATION:
        return set()
    required = change["publication_required"]["value"] is not False
    return {key for key in keys if key in exclusions
            and (required or exclusions[key] != "waived")}


def _open_reason(change: Json, surface: str, keys: set[Key], own: set[Key],
                 usable: set[Key]) -> str | None:
    """Return why no item can close a surface, or null when a usable one exists."""
    if surface == _REPRODUCTION and change["after_finding"] == UNKNOWN_FINDING:
        return "finding_unknown"
    if surface == _REUSE_SITES and change[_REUSE_SITES]["value"] is None:
        return "reuse_sites_unknown"
    if usable:
        return None
    if own:
        return "publication_excluded"
    return "surface_shared" if keys else "surface_missing"


def _surface_row(change: Json, surface: str, site: str | None, keys: set[Key],
                 shared: set[Key], record: Json) -> Json:
    """Return the state of one surface, with a reason when no item can close it."""
    exclusions = {_key(row): row["reason"] for row in record["excluded"]}
    own = keys - shared
    usable = own - _refused(change, surface, own, exclusions)
    reason = _open_reason(change, surface, keys, own, usable)
    if reason is None:
        states = {_key(row): name for name in _SETS for row in record[name]}
        state = min((states.get(key, "excluded") for key in usable),
                    key=_WORST_SURFACE_FIRST.index)
    else:
        state = "missing" if record["action"]["phase"] in _SURFACE_PHASES else "pending"
    return {"surface": surface, "site": site, "state": state, "reason": reason,
            "obligations": [_identity(key) for key in sorted(keys)]}


def _route_decision(changes: list[Json]) -> str:
    states = {row["state"] for change in changes for row in change["surfaces"]}
    if not changes:
        return "no_change"
    if states & {"missing", "stale", "conflicting"}:
        return "gaps"
    return "pending" if "pending" in states else "complete"


def _change_row(change: Json, fillers: Mapping[Target, set[Key]], shared: set[Key],
                record: Json) -> Json:
    surfaces = [_surface_row(change, surface, site, fillers.get(
        (*_change_key(change), surface, site), set()), shared, record)
                for surface, site in _required_surfaces(change)]
    return {**{name: value for name, value in _normalized(change).items() if name != "route"},
            "surfaces": surfaces}


def _route_rows(changes: list[Json], fillers: Mapping[Target, set[Key]],
                record: Json) -> list[Json]:
    """Return one result for each route, or none at all without a change.

    The record gives the sets, the excluded items and the action. A surface that nothing
    can close is open from the review on and pending before it.
    """
    if not changes:
        return []
    shared = _shared_keys(changes, fillers)
    rows = []
    for route in ROUTES:
        found = [_change_row(change, fillers, shared, record)
                 for change in sorted(changes, key=_change_key) if change["route"] == route]
        rows.append({"route": route, "decision": _route_decision(found), "changes": found})
    return rows


def _interface_changes(changes: list[Json], interface_id: str) -> list[Json]:
    return [{"change_id": change["change_id"], "route": change["route"]}
            for change in sorted(changes, key=_change_key)
            if interface_id in change["interfaces"]]


def _interface_rows(record: Json) -> list[Json]:
    """Return each changed interface with its parties and the changes that name it."""
    return [{**_normalized(interface),
             "changes": _interface_changes(record["changes"], interface["interface_id"])}
            for interface in sorted(_changed_interfaces(record),
                                    key=lambda item: item["interface_id"])]


def _subject(change: Json, *parts: str | None) -> str:
    return _SEPARATOR.join(part for part in (*_change_key(change), *parts) if part is not None)


def _surface_gaps(route: Json) -> list[Json]:
    """Return a gap for each surface of a route that no item can close."""
    return [_gap(row["reason"], subject=_subject({**change, "route": route["route"]},
                                                 row["surface"], row["site"]))
            for change in route["changes"] for row in change["surfaces"]
            if row["reason"] is not None and row["state"] != "pending"]


def _affected_interfaces(change: Json, interfaces: list[Json], rows: list[Json]) -> set[str]:
    """Return the interfaces that a changed contract or an obligation for a surface shows.

    An obligation shows an interface that it names and one whose party lists it.
    """
    own = [row for row in rows if _change_key(change) in map(_change_key, row["surfaces"])]
    listed = {row["obligation_id"] for row in own}
    shown = {interface["interface_id"] for interface in interfaces
             if any((party["contract"]["path"] + "/").startswith(change["path"] + "/")
                    or listed.intersection(party["obligation_ids"])
                    for party in interface["parties"])}
    return shown.union(*(row["interfaces"] for row in own))


def _unnamed_gaps(changes: list[Json], interfaces: list[Json], rows: list[Json]) -> list[Json]:
    """Return a gap for each affected interface that its change does not name."""
    unnamed = {_subject(change, name) for change in changes
               for name in _affected_interfaces(change, interfaces, rows)
               if name not in change["interfaces"]}
    return [_gap("interface_unnamed", subject=subject) for subject in sorted(unnamed)]


def _unknown_gaps(named: Iterable[str], interfaces: list[Json]) -> list[Json]:
    """Return a gap for each named interface that is not recorded."""
    unknown = set(named) - {interface["interface_id"] for interface in interfaces}
    return [_gap("interface_unknown", subject=name) for name in sorted(unknown)]


def _changed_names(changes: list[Json]) -> set[str]:
    return {name for change in changes for name in change["interfaces"]}


def _needs(change: Json, surface: Json) -> bool:
    """Return whether a change needs a surface, and the site if it names its sites."""
    required = _required_surfaces(change)
    sites = change[_REUSE_SITES]["value"]
    return (surface["surface"] in {name for name, _ in required}
            and (surface["site"] is None or sites is None or surface["site"] in sites))


def _named_gaps(changes: list[Json], named: Iterable[Json]) -> list[Json]:
    """Return a gap for each surface that an obligation names and no change explains."""
    recorded = {_change_key(change): change for change in changes}
    unknown, unexpected = set(), set()
    for surface in named:
        change = recorded.get(_change_key(surface))
        if change is None:
            unknown.add(_subject(surface))
        elif not _needs(change, surface):
            unexpected.add(_subject(surface, surface["surface"], surface["site"]))
    return [*(_gap("change_unknown", subject=subject) for subject in sorted(unknown)),
            *(_gap("surface_unexpected", subject=subject) for subject in sorted(unexpected))]


def _change_gaps(routes: list[Json], interfaces: list[Json], rows: list[Json]) -> list[Json]:
    """Return every gap of the recorded changes except those about unknown interfaces.

    `interfaces` holds the known interfaces. `rows` holds the ID of each obligation with the
    interfaces and surfaces that all lists together name for it.
    """
    changes = _recorded_changes(routes)
    return [*_unnamed_gaps(changes, interfaces, rows),
            *_named_gaps(changes, [surface for row in rows for surface in row["surfaces"]]),
            *(gap for route in routes for gap in _surface_gaps(route))]


def _recorded_changes(routes: list[Json]) -> list[Json]:
    """Return the changes of the route results in the shape of an input."""
    return [{**{name: value for name, value in change.items() if name != "surfaces"},
             "route": route["route"]} for route in routes for change in route["changes"]]


# Decision

def _gap(reason: str, role: str | None = None, phase: str | None = None,
         subject: str | None = None) -> Json:
    return {"reason": reason, "role": role, "phase": phase, "subject": subject}


def _map_gaps(built: Json, action: Json) -> list[Json]:
    """Return a gap for an acting role without obligations and for skipped tests.

    What a changed interface adds for every role is no obligation of the acting role.
    """
    gaps = []
    own = _scope_key(action)
    if not any(_scope_key(item) == own and item.get("origins") != ["change"]
               for name in ("expected", "excluded", "conflicting") for item in built[name]):
        gaps.append(_gap("obligations_missing", *own))
    implements = action["phase"] == "implementation" or (
        PHASES.index(action["phase"]) > PHASES.index("implementation")
        and any(item["phase"] == "implementation" for item in built["expected"]))
    if implements and not any(item["phase"] == "tests"
                              for name in ("expected", "excluded") for item in built[name]):
        gaps.append(_gap("phase_missing", phase="tests"))
    return gaps


def _authority_reason(item: Json, authority: Json | None, resolve: Resolver,
                      revoked: list[Json]) -> str | None:
    """Return why an item's scope has no current authority document, or null when it has one."""
    if authority is None:
        return "authority_missing"
    if _is_revoked(authority, revoked):
        return "authority_revoked"
    section, reason = resolve(item, authority)
    if reason is None and section["digest"] != authority["digest"]:
        return "authority_changed"
    return reason


def _reservation_reason(remaining: str | None) -> str | None:
    if remaining is None:
        return "reservation_unknown"
    return None if remaining.strip("0.") else "reservation_exhausted"


def _purpose_reasons(action: Json, check: str, resolve: Resolver,
                     revoked: list[Json]) -> list[str]:
    """Return what a research or protective action lacks in addition to its receipts.

    Only the check before an action needs a remaining reservation, because the action
    itself may use up the last of it.
    """
    if action["purpose"] == "ordinary":
        return []
    reasons = [_authority_reason(action, action["authority"], resolve, revoked)]
    if action["purpose"] == "research" and check == "before":
        reasons.append(_reservation_reason(action["remaining_reservation"]))
    return [reason for reason in reasons if reason is not None]


def _review_problems(record: Json) -> list[str]:
    """Return why the review list is no independent list, with the most basic reason first."""
    review = record["review"]
    if review is None:
        return ["absent"]
    problems = {
        "changed": review["digest"] != _obligations_digest(review["obligations"]),
        "empty": not review["obligations"],
        "dependent": review["actor"] in _implementing_actors(record),
        "late": _time(review["sealed_at"]) > _time(record["author"]["shared_at"])}
    return [problem for problem, applies in problems.items() if applies]


def _review_gap(problem: str) -> Json:
    return _gap(f"review_{problem}")


def _pin_gaps(scopes: list[Json]) -> list[Json]:
    return [_gap("pin_changed", *_scope_key(scope)) for scope in scopes if scope["differences"]]


def _observed(expected: list[Json], evidence: list[Json]) -> list[Json]:
    """Return each key with the receipt that decided it and all evidence that names it."""
    found = {_key(row): {**_identity(_key(row)), "receipt": row["receipt"], "evidence": []}
             for row in expected if row["receipt"] is not None}
    for item in evidence:
        row = found.setdefault(_key(item), {**_identity(_key(item)), "receipt": None,
                                            "evidence": []})
        row["evidence"] = sorted({*row["evidence"], item["evidence_id"]})
    return [found[key] for key in sorted(found)]


def _review_ids(record: Json) -> list[Json]:
    """Return every missing or contradictory key once, for an independent review."""
    return [_identity(key) for key in sorted(
        {_key(row) for name in ("missing", "conflicting") for row in record[name]})]


def _decision(record: Json) -> str:
    return ("gaps" if any(record[name] for name in ("gaps", "missing", "stale", "conflicting"))
            else "complete")


def _record_digest(record: Json) -> str:
    return _sha256({name: value for name, value in record.items() if name != "record_digest"})


def _check(record: Json, check: str, reader: SourceReader, evaluate: Evaluator) -> Json:
    """Return the finished record of one check."""
    validate_input(record)
    record = copy.deepcopy(record)
    action = record["action"]
    resolve = _resolver(record["scopes"], reader)
    claims = _claims(record, reader, evaluate, resolve)
    built = _obligation_map(record, claims, resolve)
    unlisted = {_key(row) for row in built["unresolved"] if row["reason"] == _UNLISTED}
    deliveries = _deliveries(record["transfers"])
    read = _receipt_lookup(record, reader, resolve, deliveries, unlisted)
    revoked = _revoked_references(record["scopes"])
    latest, disputed = _latest_evidence(record["evidence"])
    prove = _evidence_lookup(latest, _Rules(
        {_scope_key(scope): scope for scope in record["scopes"]},
        record["delivered_revision"]["value"], _implementing_actors(record), disputed, revoked,
        resolve))
    sets = _sets(built, action, check, read, prove, resolve, unlisted)
    scopes = [_compare_pin(scope, built, resolve, revoked)
              for scope in sorted(record["scopes"], key=_scope_key)]
    lacking = _purpose_reasons(action, check, resolve, revoked)
    problems = _review_problems(record)
    interfaces = _interface_rows(record)
    routes = _route_rows(record["changes"], _fillers(claims, built),
                         {**sets, "excluded": built["excluded"], "action": action})

    gaps = _map_gaps(built, action) + _pin_gaps(scopes)
    gaps += [_gap(_CONFLICTING_TRANSFER, subject=transfer_id)
             for transfer_id in sorted(deliveries) if deliveries[transfer_id] is None]
    gaps += [_gap(reason, *_scope_key(action)) for reason in lacking]
    rows = [*built["expected"], *built["excluded"], *_disputed_links(claims, built)]
    gaps += _unknown_gaps({*_changed_names(record["changes"]),
                           *(name for row in rows for name in row["interfaces"])},
                          record["interfaces"])
    gaps += _change_gaps(routes, record["interfaces"], rows)
    if check == "after":
        gaps += [_gap(_CONFLICTING_EVIDENCE, subject=evidence_id)
                 for evidence_id in disputed]
        gaps += map(_review_gap, problems)
    result = {
        **{name: record[name] for name in _COPIED_FIELDS}, "kind": "coverage", "check": check,
        **sets, "observed": _observed(sets["expected"], record["evidence"]),
        "excluded": built["excluded"], "gaps": gaps,
        "independent_list": problems[0] if problems else "independent",
        "review_digest": None if record["review"] is None
        else _sha256(_normalized(record["review"])),
        "scopes": scopes, "interfaces": interfaces, "routes": routes,
        "transfers": _transfer_summary(record, built["expected"], resolve, deliveries),
        "protective_action_allowed": action["purpose"] == "protective" and not lacking,
        "input_digest": _sha256(_normalized(record))}
    result.update(for_review=_review_ids(result), decision=_decision(result))
    return {**result, "record_digest": _record_digest(result)}


def check_before(record: Json, reader: SourceReader, evaluate: Evaluator) -> Json:
    """Decide whether every obligation that an action requires has a current receipt.

    An action requires the items of its own role and phase and of every role in earlier
    phases. The decision is complete only when none of them is missing, stale or
    conflicting and no gap remains. A protective action may be allowed by its own
    authority while the decision still reports the gaps. Evidence is not judged yet.
    """
    return _check(record, "before", reader, evaluate)


def check_after(record: Json, reader: SourceReader, evaluate: Evaluator) -> Json:
    """Decide whether every obligation up to the phase of an action is read and proven.

    Every role of the phase counts. From the review on both checks also need an item for
    each surface of every recorded change. In addition to a current receipt, each item needs the
    passing evidence that its proof kind names, and the record needs a review list that
    was sealed independently of the author list.
    """
    return _check(record, "after", reader, evaluate)


# Finished records

def _optional_text(value: Any) -> None:
    if value is not None:
        _text(value)


def _validate_map_row(row: Json) -> None:
    _role_and_phase(row)
    _text(row["obligation_id"])
    _reference(row["source"])
    _optional_text(row["condition"])
    _choice(row["proof"], PROOFS)
    _require(bool(_list(row["origins"], lambda origin: _choice(
        origin, ("author", "change", "derived", "review")))), "an item has an origin")


def _validate_reading(row: Json) -> None:
    _choice(row["reading"], ("current", "missing", "stale", "pending"))
    _optional_text(row["receipt"])
    _optional_text(row["reason"])
    _require((row["reading"] == "current") == (row["reason"] is None),
             "only a current reading has no reason")
    _require(row["reading"] != "current" or row["receipt"] is not None,
             "a current reading names its receipt")


def _validate_dependency(row: Any) -> None:
    _fields(row, {"source", *_READING_FIELDS})
    _reference(row["source"])
    _validate_reading(row)


def _validate_proof(row: Json, check: str) -> None:
    """Check the evidence columns of an expected row against its proof kind."""
    _optional_text(row["evidence"])
    _optional_text(row["evidence_reason"])
    required = _PROOF_SIDES.get(row["proof"])
    unjudged = check == "before" or row["reading"] == "pending"
    for side in _SIDES:
        allowed = () if unjudged else _WITHHOLDING
        if side != required:
            allowed += ("not_required",)
        else:
            allowed += ("pending",) if unjudged else ("passed", "stale", "missing")
        _choice(row[side], allowed)
    states = {row["technical"], row["procedural"]}
    _require(bool(states & _UNPROVEN.keys()) == (row["evidence_reason"] is not None),
             "only unproven evidence has a reason")
    _require("passed" not in states or row["evidence"] is not None,
             "a pass names its evidence")


def _validate_expected(row: Any, check: str) -> None:
    _fields(row, _EXPECTED_FIELDS)
    _validate_map_row(row)
    _choice(row["condition_result"], ("true", "unknown"))
    _list(row["interfaces"], _text)
    _list(row["depends_on"], _reference)
    _validate_surfaces(row["surfaces"])
    _validate_reading(row)
    _list(row["dependencies"], _validate_dependency)
    _require([item["source"] for item in row["dependencies"]] == row["depends_on"],
             "every dependency has one reading")
    if row["digest"] is None:
        _require(row["start"] is None and row["end"] is None, "an unread section has no range")
    else:
        _digest(row["digest"])
        _range(row["start"], row["end"])
    if row["reading"] == "current":
        _digest(row["digest"])
        _require(all(item["reading"] == "current" for item in row["dependencies"]),
                 "a current reading includes every dependency")
    _validate_proof(row, check)


def _validate_excluded(row: Any) -> None:
    _fields(row, {*_MAP_ROW_FIELDS, "condition_result", "interfaces", "surfaces", "reason",
                  "waiver"})
    _validate_map_row(row)
    _list(row["interfaces"], _text)
    _validate_surfaces(row["surfaces"])
    _choice(row["condition_result"], _CONDITION_RESULTS.values())
    waived = row["waiver"] is not None
    if waived:
        _validate_waiver(row["waiver"])
        _require(_key(row["waiver"]) == _key(row), "a waiver excludes its own obligation")
    _require(waived == (row["condition_result"] != "false")
             and row["reason"] == ("waived" if waived else "condition_false"),
             "an exclusion needs a false condition or a waiver")


def _validate_set_row(row: Any) -> None:
    _fields(row, _SET_ROW_FIELDS)
    _role_and_phase(row)
    _text(row["obligation_id"])
    _reference(row["source"])
    _list(row["reasons"], _text)


def _validate_conflict(row: Any) -> None:
    """Check a contradictory claim of the map, which keeps its whole row."""
    _fields(row, {*_MAP_ROW_FIELDS, "reasons"})
    _validate_map_row(row)
    _require(bool(_list(row["reasons"], _text)), "a conflict has a reason")


def _validate_difference(row: Any) -> None:
    _fields(row, {"reason", "source", "pinned", "effective"})
    _text(row["reason"])
    if row["source"] is not None:
        _reference(row["source"])
    _optional_text(row["pinned"])
    _optional_text(row["effective"])


def _validate_scope_row(row: Any) -> None:
    _fields(row, {"role", "phase", "attempt_id", "epoch", "pin_state", "differences",
                  "eligible_sources"})
    _role_and_phase(row)
    _text(row["attempt_id"])
    _positive(row["epoch"])
    _list(row["eligible_sources"], _pinned_reference)
    changed = bool(_list(row["differences"], _validate_difference))
    _require(row["pin_state"] == ("changed" if changed else "unchanged"),
             "the pin state follows from the differences")


def _validate_gap(gap: Any) -> None:
    _fields(gap, {"reason", "role", "phase", "subject"})
    _text(gap["reason"])
    for field in ("role", "phase", "subject"):
        _optional_text(gap[field])


def _validate_observed(row: Any) -> None:
    _fields(row, {*_KEY_FIELDS, "receipt", "evidence"})
    _role_and_phase(row)
    _text(row["obligation_id"])
    _optional_text(row["receipt"])
    _unique(_list(row["evidence"], _text))
    _require(row["receipt"] is not None or bool(row["evidence"]), "an observation is not empty")


def _validate_transfers(summary: Any) -> None:
    _fields(summary, {"deliveries", "repeats", "transmitted_bytes", "static_bytes"})
    for observation in summary.values():
        _validate_count(observation)
    deliveries, repeats = summary["deliveries"]["value"], summary["repeats"]["value"]
    _require((deliveries is None) == (repeats is None)
             and (deliveries is None or repeats <= max(deliveries - 1, 0)),
             "a repeat needs an earlier delivery")


def _validate_sets(record: Json) -> None:
    """Check that each expected row is in the one set that its own states name."""
    check, action = record["check"], record["action"]
    _list(record["expected"], lambda row: _validate_expected(row, check))
    _list(record["excluded"], _validate_excluded)
    sets: dict[str, list[Json]] = {name: [] for name in _SETS}
    for row in _list(record["conflicting"], _object):
        if row.keys() != _SET_ROW_FIELDS:
            _validate_conflict(row)
            sets["conflicting"].append(row)
    claims = Counter(row["obligation_id"] for row in sets["conflicting"])
    _require(1 not in claims.values(), "a contradiction needs two claims")
    claimed = {_key(row) for row in sets["conflicting"]}
    _unique([*map(_key, record["expected"]), *map(_key, record["excluded"]), *claimed])

    unresolved = {reason for reason in (*_SECTION_REASONS.values(), "source_unauthorized",
                                        "scope_missing", _UNLISTED) if reason is not None}
    postponed = {_key(row): row for row in _list(record["pending"], _validate_set_row)}
    for row in record["expected"]:
        name, reasons = _placement(row)
        reason = _postponement(row, action, check)
        _require(name == "pending" if reason == "phase_later"
                 else name != "pending" or reason is not None, "only a later item is pending")
        if name == "pending":
            _require(row["reason"] == reason, "a pending item names why it is not required")
            _require(_key(row) in postponed, "a pending item is not listed")
            extra = postponed[_key(row)]["reasons"][1:]
            _require(extra == sorted(set(extra)) and set(extra) <= unresolved,
                     "a pending item adds only the reasons of its sources")
            reasons = [*reasons, *extra]
        sets[name].append({**_identity(_key(row)), "source": row["source"], "reasons": reasons})
    for name in _SETS:
        _require(record[name] == sorted(sets[name], key=_order), f"contradictory set: {name}")
    for name in ("expected", "excluded"):
        _require(record[name] == sorted(record[name], key=_order), f"unsorted rows: {name}")


def _validate_scopes(record: Json) -> None:
    """Check that nothing was read or proven outside the scopes of the record."""
    scopes = [_scope_key(scope) for scope in _list(record["scopes"], _validate_scope_row)]
    _unique(scopes)
    _require(_scope_key(record["action"]) in scopes, "the action has no scope")
    for row in record["expected"]:
        if _scope_key(row) not in scopes:
            _require(row["reading"] == "pending" or row["reason"] == "scope_missing",
                     "an item without a scope is not read")
            _require(row["digest"] is None and row["receipt"] is None and row["evidence"] is None,
                     "an item without a scope has no receipt and no evidence")
        _require("passed" not in (row["technical"], row["procedural"])
                 or record["delivered_revision"]["value"] is not None,
                 "a pass needs a known delivered revision")


def _validate_surface_row(row: Any) -> None:
    _fields(row, _SURFACE_ROW_FIELDS)
    _choice(row["surface"], _SURFACES)
    _optional_text(row["site"])
    for key in _list(row["obligations"], lambda item: _fields(item, _KEY_FIELDS)):
        _role_and_phase(key)
        _text(key["obligation_id"])


def _validate_route(row: Any) -> None:
    _fields(row, {"route", "decision", "changes"})
    _choice(row["route"], ROUTES)
    for change in _list(row["changes"], _object):
        _fields(change, (_CHANGE_FIELDS - {"route"}) | {"surfaces"})
        _list(change["surfaces"], _validate_surface_row)


def _validate_routes(record: Json) -> None:
    """Check that the route results follow from their changes and the rows of the record."""
    routes = _list(record["routes"], _validate_route)
    changes = _recorded_changes(routes)
    _unique(map(_change_key, _list(changes, _validate_change)))
    fillers: dict[Target, set[Key]] = defaultdict(set)
    for row in (*record["expected"], *record["excluded"]):
        if row["proof"] != "reading":
            for surface in row["surfaces"]:
                fillers[_target(surface)].add(_key(row))
    _require(routes == _route_rows(changes, fillers, record), "contradictory route results")
    files = {_change_key(change): {"path": change["path"], "heading": None} for change in changes}
    _require(all(files[_change_key(surface)] in row["depends_on"] for row in record["expected"]
                 for surface in row["surfaces"] if _change_key(surface) in files),
             "an item for a surface depends on the changed file")


def _validate_interfaces(record: Json) -> None:
    """Check each changed interface and that every role has its contracts and restrictions."""
    changes = _recorded_changes(record["routes"])
    needed: set[Key] = set()
    for row in _list(record["interfaces"], _object):
        _fields(row, _INTERFACE_FIELDS | {"changes"})
        interface = {name: row[name] for name in _INTERFACE_FIELDS}
        _validate_interface(interface)
        _require(interface == _normalized(interface), "unsorted interface")
        _require(bool(row["changes"]) and row["changes"] == _interface_changes(
            changes, row["interface_id"]), "an interface names the changes that affect it")
        needed |= {(*_scope_key(scope), name) for party in row["parties"]
                   for name in (_contract_id(party["contract"]), *party["obligation_ids"])
                   for scope in record["scopes"] if scope["phase"] in _EXPANDED_PHASES}
    names = [row["interface_id"] for row in record["interfaces"]]
    _unique(names)
    _require(names == sorted(names), "unsorted rows: interfaces")
    expanded = {_key(row) for name in ("expected", "excluded", "conflicting")
                for row in record[name] if "change" in row.get("origins", [])}
    _require(expanded == needed, "the items of a change are not those of its interfaces")


def _validate_observations(record: Json) -> None:
    """Check that the observed set holds whatever decided an expected row."""
    observed = {_key(row): row for row in _list(record["observed"], _validate_observed)}
    _require(record["observed"] == [observed[key] for key in sorted(observed)],
             "the observed keys are unique and sorted")
    for row in record["expected"]:
        seen = observed.get(_key(row), {"receipt": None, "evidence": []})
        _require(seen["receipt"] == row["receipt"]
                 and (row["evidence"] is None or row["evidence"] in seen["evidence"]),
                 "the observed set names every deciding receipt and evidence")


def _validate_decision(record: Json) -> None:
    """Check that no gap which follows from the record is absent from its decision."""
    gaps = _list(record["gaps"], _validate_gap)
    needed = _map_gaps(record, record["action"]) + _pin_gaps(record["scopes"])
    needed += _unknown_gaps(_changed_names(_recorded_changes(record["routes"])),
                            record["interfaces"])
    needed += _change_gaps(record["routes"], record["interfaces"],
                           [*record["expected"], *record["excluded"]])
    _choice(record["independent_list"], _LIST_STATES)
    listed = record["independent_list"]
    _require((record["review_digest"] is None) == (listed == "absent"),
             "only an absent review list has no digest")
    if record["review_digest"] is not None:
        _digest(record["review_digest"])
    if record["check"] == "after" and listed != "independent":
        needed.append(_review_gap(listed))
    _require(all(gap in gaps for gap in needed), "a gap of the record is not listed")
    _require(record["for_review"] == _review_ids(record), "contradictory keys for review")
    _require(record["decision"] == _decision(record), "contradictory decision")
    _boolean(record["protective_action_allowed"])
    _require(not record["protective_action_allowed"]
             or record["action"]["purpose"] == "protective", "the action is not protective")


def validate_coverage(record: Any) -> None:
    """Raise ValueError unless the rows of a finished coverage record fit each other.

    The sets, the decision, the route results and the gaps that the rows show must follow
    from the rows. What only the input shows cannot be checked, such as the reason of a
    missing receipt or a gap about a conflicting transfer. The record holds only the
    interfaces that a change names and no surface of a conflicting obligation. So three
    absent gaps cannot be noticed: `interface_unnamed` about a contract or a party of any
    other interface, `interface_unknown` about an interface that obligations alone name, and
    any gap about what a conflicting obligation names, such as `change_unknown`. In the last
    case the decision stays gaps because of the conflict.

    This is no protection against a deliberate edit. The record does not hold its input, so
    an edit with a new digest that stays consistent is accepted. The digest shows an
    accidental change and does not prove who wrote the record.
    """
    _fields(record, _COVERAGE_FIELDS)
    _validate_version(record, "coverage")
    _validate_copied(record)
    _choice(record["check"], CHECKS)
    _validate_sets(record)
    _validate_scopes(record)
    _validate_observations(record)
    _validate_transfers(record["transfers"])
    _validate_routes(record)
    _validate_interfaces(record)
    _validate_decision(record)
    _digest(record["input_digest"])
    _require(record["record_digest"] == _record_digest(record), "the record was changed")


# Comparison of two arms

def _validate_treatment(difference: Any) -> None:
    _fields(difference, {"name", *ARMS})
    for value in difference.values():
        _text(value)


def _validate_comparison(record: Any) -> None:
    _fields(record, _COMPARISON_FIELDS)
    _validate_version(record, "coverage_comparison")
    if record["baseline"] is not None:
        _validate_review(record["baseline"])
    for name in ("arms", "resources"):
        _fields(record[name], set(ARMS))
    for arm in ARMS:
        validate_coverage(record["arms"][arm])
        _choice(record["arms"][arm]["check"], ("after",))
        _validate_measurements(record["resources"][arm])
    _unique(item["name"] for item in _list(record["treatment_differences"], _validate_treatment))
    _sha256(record)


def _baseline_reasons(baseline: Json | None) -> list[str]:
    """Return why a baseline cannot judge the arms."""
    if baseline is None:
        return ["baseline_missing"]
    checks = {
        "baseline_changed": baseline["digest"] != _obligations_digest(baseline["obligations"]),
        "baseline_empty": not baseline["obligations"],
        "baseline_late": _time(baseline["sealed_at"]) > _time(baseline["work_started_at"])}
    return [reason for reason, applies in checks.items() if applies]


def _pair_reasons(control: Json, candidate: Json) -> list[str]:
    """Return why two records do not describe two arms of one comparison."""
    def differ(select: Callable[[Json], Any]) -> bool:
        return select(control) != select(candidate)

    checks = {
        "task_differs": differ(lambda arm: (arm["project_id"], arm["task_id"])),
        "action_differs": differ(lambda arm: _scope_key(arm["action"])),
        "cutoff_differs": differ(lambda arm: _time(arm["cutoff"])),
        "arm_repeated": not differ(lambda arm: arm["record_id"])}
    return [reason for reason, applies in checks.items() if applies]


def _keys(record: Json, *names: str) -> set[Key]:
    return {_key(row) for name in names for row in record[name]}


def _can_be_same_contract(one: Key, other: Key) -> bool:
    """Return whether two IDs can name one contract, whose heading has several spellings.

    A heading path may leave out levels. Two paths can mean one section if they end in the
    same heading and agree on every level that both name.
    """
    (path, *headings), (other_path, *others) = (key[2].split(_SEPARATOR) for key in (one, other))
    if (one[:2], path) != (other[:2], other_path) or not headings or not others:
        return False
    levels, other_levels = ({heading.split(" ")[0]: heading for heading in found}
                            for found in (headings, others))
    return headings[-1] == others[-1] and all(
        levels[level] == other_levels[level] for level in levels.keys() & other_levels.keys())


def _is_same_contract(one: Json, other: Json) -> bool:
    """Return whether two rows are known to require one contract.

    Without the file only an equal ID, or equal bytes at an equal place, proves it. A
    conflicting row and one that was not read have no place.
    """
    def place(row: Json) -> tuple[Any, ...]:
        return (*_scope_key(row), row["source"]["path"], row["digest"], row["start"], row["end"])

    return _key(one) == _key(other) or (
        all(row["obligation_id"].startswith(CONTRACT_PREFIX) and row.get("digest") is not None
            for row in (one, other)) and place(one) == place(other))


def _excludes_needed(arm: Json, other: Json) -> bool:
    """Return whether an arm excludes something that the other arm alone requires.

    In doubt an excluded contract is the required one, and a contract that the arm still
    requires is another one. So a doubt denies and never hides a difference.
    """
    excluded = _keys(arm, "excluded")
    contracts = [key for key in excluded if key[2].startswith(CONTRACT_PREFIX)]
    own = [*arm["expected"], *arm["conflicting"]]

    def is_excluded(key: Key) -> bool:
        return key in excluded or any(_can_be_same_contract(contract, key)
                                      for contract in contracts)

    return any(is_excluded(_key(row)) and not any(_is_same_contract(kept, row) for kept in own)
               for row in (*other["expected"], *other["conflicting"]))


def _arm_view(arm: Json, baseline: Json | None) -> Json:
    """Return the missing, extra, disputed and stale keys of one arm.

    Extra keys are null without a baseline, because nothing shows what is extra then.
    """
    required = set() if baseline is None else {_key(item) for item in baseline["obligations"]}
    settled = _keys(arm, "covered", "excluded", "conflicting", "stale")
    keys = {"missing": _keys(arm, "missing") | (required - settled),
            "extra": None if baseline is None
            else _keys(arm, "expected", "conflicting", "excluded") - required,
            "disputed": _keys(arm, "conflicting"), "stale": _keys(arm, "stale")}
    return {"record_digest": arm["record_digest"], "decision": arm["decision"],
            **{name: None if found is None else [_identity(key) for key in sorted(found)]
               for name, found in keys.items()}}


def compare_arms(record: Json) -> Json:
    """Decide whether two arms fulfil one sealed baseline in the same way.

    The result is unknown when the baseline or the pair cannot support a comparison. It is
    denied when an arm has a gap, does not settle the baseline or excludes what the other
    arm requires. An obligation that one arm alone knows is shown as extra and does not
    decide, and neither do treatment differences and resources.
    """
    _validate_comparison(record)
    record = copy.deepcopy(record)
    baseline, arms = record["baseline"], record["arms"]
    views = {name: _arm_view(arms[name], baseline) for name in ARMS}

    def reason(code: str, arm: str | None = None) -> Json:
        return {"reason": code, "arm": arm}

    unknown = [reason(code) for code in (*_baseline_reasons(baseline),
                                         *_pair_reasons(*(arms[name] for name in ARMS)))]
    if baseline is not None:
        digest = _sha256(_normalized(baseline))
        unknown += [reason("baseline_not_used", name) for name in ARMS
                    if arms[name]["review_digest"] != digest]
    denied = []
    for name, other in zip(ARMS, reversed(ARMS)):
        if views[name]["missing"]:
            denied.append(reason("obligation_missing", name))
        if arms[name]["decision"] != "complete":
            denied.append(reason("arm_incomplete", name))
        if _excludes_needed(arms[name], arms[other]):
            denied.append(reason("exclusion_differs", name))
    return {
        "schema_version": SCHEMA_VERSION, "kind": "coverage_comparison_result",
        "equivalence": "unknown" if unknown else "denied" if denied else "equal",
        "reasons": unknown + denied,
        "baseline": None if baseline is None else {
            name: value for name, value in baseline.items() if name != "obligations"},
        "arms": views,
        "treatment_differences": sorted(record["treatment_differences"], key=_canonical),
        "resources": record["resources"]}
