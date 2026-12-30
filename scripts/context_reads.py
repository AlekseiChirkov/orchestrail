"""Report repeated optional reads as candidates for a controlled comparison.

The module works on a finished record. It opens no file, suppresses no read and claims no saving.
A read is a candidate only when it was optional, all its facts are known and proven, and an equal
read of the same worker came before it. A required read is excluded with its reason, a missing or
ambiguous fact makes a read unknown, and different records under one read ID are quarantined.
None of these reads is ever a part of a pair or of a total.

The totals count repeats only. They are a verified minimum while a read is unknown or conflicting,
and the elapsed time is a sum of read times and no saving in wall-clock time.

The caller answers for what the record cannot prove:

- The section that a receipt pins. A receipt fits a read by role, attempt, epoch and path. The
  digest of its source covers a section and not the read range, so the two are not compared. Only
  the transfer proves the bytes, and one delivery proves one read.
- The recorded times, necessity and purpose. Equal digests prove equal bytes and never why a
  worker read them.

The coverage module checks every text, path, time, digest, receipt and transfer. Like there, a
path starts with `root:`, `work:` or `task:`, so the caller leaves out deliveries of packets.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Hashable, Iterable, Mapping
import copy
from pathlib import Path
import sys
from typing import Any, NamedTuple

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import obligation_coverage as coverage
import usage_telemetry_contract as contract

Json = dict[str, Any]
Instant = tuple[str, str]
Place = tuple[str, int, int]
Spans = dict[tuple[Place, Instant], int | None]  # Null for an instant with different contents

SCHEMA_VERSION = 1
OPTIONAL = "optional"
REQUIRED_NECESSITIES = ("required_full_read", "direct_read_duty", "independent_assessment",
                        "successor_bootstrap", "compaction", "resume")
INTERFACE_STATES = ("unchanged", "changed")

_IDENTITY_FIELDS = ("project_id", "task_id", "record_id", "revision")
_RECORD_FIELDS = {"schema_version", "kind", *_IDENTITY_FIELDS, "reads", "receipts", "transfers",
                  "measurements"}
_READER_FIELDS = ("role", "attempt_id", "epoch")
_RANGE_FIELDS = ("path", "start", "end")
_DELIVERY_FIELDS = (*_READER_FIELDS, *_RANGE_FIELDS, "digest")
_READ_FIELDS = {*_DELIVERY_FIELDS, "read_id", "transfer_id", "receipt_id", "worker", "authority",
                "purpose", "dependencies", "interface", "necessity", "elapsed_ms", "observed_at"}
_MEASUREMENT_FIELDS = {"reason", "coverage", "duration_ms", "expense_ids"}
# Lists without a meaning in their order
_DEPENDENCIES = ("dependencies", "value")
_SET_PATHS = (("reads",), ("reads", *_DEPENDENCIES), ("receipts",), ("transfers",))

# Values of a coverage input that this diagnosis does not use
_UNUSED = "unused"
_LAST_TIME = "9999-12-31T23:59:59Z"
_ANY_REFERENCE = {"path": f"root:{_UNUSED}", "heading": None, "digest": "0" * 64}


class _Finding(NamedTuple):
    """Why a read cannot be a candidate, with the list of the result that names it."""

    status: str
    reason: str


class _Parts:
    """Collect all texts and pinned references, so that the coverage module checks them."""

    def __init__(self) -> None:
        self.texts: list[Any] = []
        self.references: list[Any] = []

    def observation(self, value: Any) -> Any:
        """Return the value of an observation, which is null only with a reason."""
        _fields(value, {"value", "reason"})
        _require((value["value"] is None) != (value["reason"] is None),
                 "a null value requires a reason and a known value forbids it")
        if value["value"] is None:
            self.texts.append(value["reason"])
        return value["value"]


# Input validation. No message quotes a value of the record.

def _require(holds: bool, message: str) -> None:
    if not holds:
        raise ValueError(message)


def _fields(value: Any, expected: set[str]) -> None:
    _require(isinstance(value, dict) and value.keys() == expected,
             f"expected an object with the fields {sorted(expected)}")


def _list(value: Any) -> list[Any]:
    _require(isinstance(value, list), "expected a list")
    return value


def _choice(value: Any, choices: Iterable[str]) -> None:
    _require(isinstance(value, str) and value in choices, "unsupported value")


def _validate_count(value: Any, parts: _Parts) -> None:
    count = parts.observation(value)
    if count is not None:
        contract.validate_counter(count)


def _validate_dependencies(value: Any, parts: _Parts) -> None:
    dependencies = parts.observation(value)
    if dependencies is None:
        return
    places = set()
    for reference in _list(dependencies):
        _fields(reference, {"path", "heading", "digest"})
        path, heading = reference["path"], reference["heading"]
        _require(isinstance(path, str) and (heading is None or isinstance(heading, str)),
                 "expected a path and a heading or null")
        places.add((path, heading))
    _require(len(places) == len(dependencies), "repeated dependency")
    parts.references += dependencies


def _validate_read(read: Any, parts: _Parts) -> Json:
    """Check a read and return its range as a transfer for the coverage module."""
    _fields(read, _READ_FIELDS)
    parts.texts += (read["read_id"], read["worker"], read["purpose"],
                    *(read[name] for name in ("receipt_id", "transfer_id")
                      if read[name] is not None))
    _fields(read["authority"], {"path", "digest"})
    parts.references.append({**read["authority"], "heading": None})
    contract.validate_counter(read["start"])
    contract.validate_counter(read["end"])
    _validate_dependencies(read["dependencies"], parts)
    for name, choices in (("interface", INTERFACE_STATES),
                          ("necessity", (OPTIONAL, *REQUIRED_NECESSITIES))):
        value = parts.observation(read[name])
        if value is not None:
            _choice(value, choices)
    _validate_count(read["elapsed_ms"], parts)
    return {"transfer_id": _UNUSED, "observed_at": read["observed_at"],
            **{name: read[name] for name in _DELIVERY_FIELDS}}


def _validate_measurements(measurements: Any, parts: _Parts) -> None:
    _fields(measurements, _MEASUREMENT_FIELDS)
    known = parts.observation(measurements["coverage"])
    if known is not None:
        parts.texts.append(known)
    _validate_count(measurements["duration_ms"], parts)


def _coverage_input(record: Json, ranges: list[Json], parts: _Parts) -> Json:
    """Return an input of the coverage module that holds everything it has rules for.

    It names no obligation. Each text and reference is part of an unused waiver, so that its
    form is checked, and each read stands beside the transfers of the record.
    """
    release = dict.fromkeys(("policy", "release", "model"), _UNUSED)
    place = {"role": _UNUSED, "phase": "review"}
    waived = [*((text, _ANY_REFERENCE) for text in parts.texts),
              *((_UNUSED, reference) for reference in parts.references)]
    return {
        **{name: record[name] for name in _IDENTITY_FIELDS},
        "schema_version": coverage.SCHEMA_VERSION, "kind": "coverage_input",
        "cutoff": _LAST_TIME, "delivered_revision": {"value": None, "reason": _UNUSED},
        "action": {**place, "action_id": _UNUSED, "boundary": "entry", "purpose": "ordinary",
                   "authority": None, "remaining_reservation": None},
        "scopes": [{**place, "attempt_id": _UNUSED, "epoch": 1, "actor": _UNUSED,
                    "workflow": _UNUSED, "harness": _UNUSED, "authorized_paths": [],
                    "pin": {**release, "sources": []}, "effective": {**release, "revoked": []}}],
        "features": {},
        "author": {"actor": _UNUSED, "shared_at": _LAST_TIME, "obligations": []},
        "review": None, "interfaces": [], "changes": [], "receipts": record["receipts"],
        "transfer_observation": {"value": True, "reason": None},
        "transfers": [*record["transfers"], *ranges], "evidence": [],
        "waivers": [{**place, "waiver_id": str(number), "obligation_id": _UNUSED,
                     "nonapplicability": text, "authority": reference}
                    for number, (text, reference) in enumerate(waived)],
        "measurements": {name: record["measurements"][name] for name in ("reason",
                                                                         "expense_ids")}}


def _validate(record: Any) -> None:
    """Raise ValueError unless the record is supported."""
    contract.canonical_bytes(record)  # Refuses every type and key that JSON does not have
    _fields(record, _RECORD_FIELDS)
    _require(type(record["schema_version"]) is int
             and record["schema_version"] == SCHEMA_VERSION, "unsupported schema version")
    _choice(record["kind"], ("context_reads",))
    parts = _Parts()
    ranges = [_validate_read(read, parts) for read in _list(record["reads"])]
    _list(record["receipts"])
    _list(record["transfers"])
    _validate_measurements(record["measurements"], parts)
    checked = _coverage_input(record, ranges, parts)
    try:
        coverage.validate_input(checked)
    except ValueError as error:  # Its message can quote a value
        raise ValueError("the coverage module does not support a value") from error


# Facts of the reads

def _instant(item: Json) -> Instant:
    """Return the sortable observation time of an item that is already checked."""
    time = item["observed_at"]
    return time[:19], time[20:-1].rstrip("0")


def _order(read: Json) -> tuple[Instant, str]:
    return _instant(read), read["read_id"]


def _place(read: Json) -> Place:
    return read["path"], read["start"], read["end"]


def _key(read: Json) -> Hashable:
    """Return everything that two equal reads share. The dependencies have to be known."""
    dependencies = frozenset((item["path"], item["heading"], item["digest"])
                             for item in read["dependencies"]["value"])
    return (read["worker"], read["authority"]["path"], read["authority"]["digest"],
            *(read[name] for name in _DELIVERY_FIELDS), read["purpose"], dependencies)


def _versions(reads: list[Json]) -> dict[str, list[Json]]:
    """Return the different records of each read ID. Equal copies count once."""
    found: dict[str, dict[bytes, Json]] = defaultdict(dict)
    for read in reads:
        content = contract.canonical_bytes(read, set_paths=(_DEPENDENCIES,))
        found[read["read_id"]].setdefault(content, read)
    return {name: list(contents.values()) for name, contents in found.items()}


def _deliveries(record: Json) -> dict[str, Json]:
    """Return the transfers that prove a read.

    A transfer ID of different deliveries proves nothing, and neither does one delivery that
    several reads claim. A transfer may be recorded again with another time.
    """
    contents: dict[str, set[Hashable]] = defaultdict(set)
    for transfer in record["transfers"]:
        contents[transfer["transfer_id"]].add(tuple(transfer[name] for name in _DELIVERY_FIELDS))
    claims: dict[str | None, set[str]] = defaultdict(set)
    for read in record["reads"]:
        claims[read["transfer_id"]].add(read["read_id"])
    return {transfer["transfer_id"]: transfer for transfer in record["transfers"]
            if len(contents[transfer["transfer_id"]]) == 1
            and len(claims[transfer["transfer_id"]]) == 1}


def _spans(reads: list[Json]) -> Spans:
    """Number the periods in which each place showed one content without a change.

    Every read is a witness, whoever made it and whatever its state. Different contents at one
    instant have no order, so such an instant belongs to no period.
    """
    seen: dict[tuple[Place, Instant], set[str]] = defaultdict(set)
    for read in reads:
        seen[_place(read), _instant(read)].add(read["digest"])
    spans: Spans = {}
    current, before = 0, None
    for place, instant in sorted(seen):
        digests = seen[place, instant]
        if (place, digests) != before:
            current += 1
        spans[place, instant] = current if len(digests) == 1 else None
        before = place, digests
    return spans


def _fits(item: Json | None, read: Json, names: Iterable[str]) -> bool:
    return item is not None and all(item[name] == read[name] for name in names)


def _finding(read: Json, receipts: Mapping[str, Json],
             deliveries: Mapping[str, Json]) -> _Finding | None:
    """Return the first reason against a read. Every exclusion comes before an unknown fact."""
    necessity, interface = read["necessity"]["value"], read["interface"]["value"]
    receipt = receipts.get(read["receipt_id"])
    has_receipt = (_fits(receipt, read, _READER_FIELDS)
                   and receipt["source"]["path"] == read["path"])
    checks = (
        ("excluded", necessity, necessity not in (OPTIONAL, None)),
        ("excluded", "changed_interface", interface == "changed"),
        ("unknown", "necessity_unknown", necessity is None),
        ("unknown", "interface_unknown", interface is None),
        ("unknown", "dependencies_unknown", read["dependencies"]["value"] is None),
        ("unknown", "receipt_missing", not has_receipt),
        ("unknown", "transfer_missing",
         not _fits(deliveries.get(read["transfer_id"]), read, _DELIVERY_FIELDS)))
    return next((_Finding(status, reason) for status, reason, applies in checks if applies), None)


# Result

def _pairs(reads: list[Json], spans: Spans) -> list[Json]:
    """Return a row for every read after the first of its group, in observation order."""
    firsts: dict[Hashable, Json] = {}
    pairs = []
    for read in reads:
        span = spans[_place(read), _instant(read)]
        if span is None:
            continue
        first = firsts.setdefault((span, _key(read)), read)
        if first is not read:
            pairs.append({"first": first["read_id"], "repeat": read["read_id"],
                          **{name: read[name] for name in ("worker", *_READER_FIELDS)},
                          "bytes": read["end"] - read["start"],
                          "elapsed_ms": read["elapsed_ms"]})
    return pairs


def _total(values: list[int | None], missing: str | None) -> Json:
    """Return the sum over all repeats. `missing` is the reason why no repeat says nothing."""
    if not values and missing is not None:
        return {"value": None, "reason": missing}
    if None in values:
        return {"value": None, "reason": "elapsed_unknown"}
    return {"value": sum(values), "reason": None}


def _rows(findings: Mapping[str, _Finding | None], status: str) -> list[Json]:
    return [{"read_id": name, "reason": finding.reason}
            for name, finding in sorted(findings.items())
            if finding is not None and finding.status == status]


def _assess(record: Json) -> Json:
    versions = _versions(record["reads"])
    conflicting = sorted(name for name, contents in versions.items() if len(contents) > 1)
    reads = sorted((contents[0] for contents in versions.values() if len(contents) == 1),
                   key=_order)
    receipts = {receipt["receipt_id"]: receipt for receipt in record["receipts"]}
    deliveries = _deliveries(record)
    findings = {read["read_id"]: _finding(read, receipts, deliveries) for read in reads}
    pairs = _pairs([read for read in reads if findings[read["read_id"]] is None],
                   _spans(record["reads"]))

    unknown = _rows(findings, "unknown")
    missing = "no_reads" if not versions else "reads_unknown" if unknown or conflicting else None
    repeats = {pair["repeat"] for pair in pairs}
    control = [read["read_id"] for read in reads]
    return {
        "schema_version": SCHEMA_VERSION, "kind": "context_reads_result",
        **{name: record[name] for name in _IDENTITY_FIELDS},
        "input_digest": contract.content_id(record, set_paths=_SET_PATHS),
        "assessed": len(versions), "pairs": pairs,
        "excluded": _rows(findings, "excluded"), "unknown": unknown, "conflicting": conflicting,
        "replay": {"control": control,
                   "candidate": [name for name in control if name not in repeats]},
        "for_review": {
            "excess_bytes": _total([pair["bytes"] for pair in pairs], missing),
            "elapsed_ms": _total([pair["elapsed_ms"]["value"] for pair in pairs], missing)},
        "measurements": record["measurements"]}


def assess_reads(record: Any) -> Json:
    """Return the diagnosis of a finished record, or raise ValueError for an unsupported one.

    The result shares no part with the record. It does not depend on the order of reads, receipts,
    transfers or dependencies. Reads at the same time are ordered by their IDs.
    """
    try:
        _validate(record)
        return _assess(copy.deepcopy(record))
    except RecursionError as error:
        raise ValueError("the record is nested too deeply") from error
