"""Judge the reading, the handoff and one optional lookup at a boundary of a task.

The module opens no file. The caller supplies the record and a function that returns the
present digest of a whole file. Mandatory reading is the same for every strategy, and no
supplemental receipt completes it. Whatever is unknown or changed counts against the reading.

A reviewer sees only the first kinds of a handoff until the first verdict is saved. A receipt of
the sender and an unknown kind are never shown. Only the list for the coordinator names what was
withheld.

The caller answers for what the record cannot prove:

- The content of an item. Only its form is checked, so a conclusion in the text of a fact, or a
  link to a file with a conclusion, is shown.
- The bounds of a section or of a file that was read in pages. If bounds and pages leave out the
  same part, nothing shows it. A mandatory file therefore needs one delivery of the whole file,
  whose digest proves that it is complete.
- A coverage record that was created directly before the check. Its rows are copied and not
  compared with live files again.

Equal digests prove equal bytes and never who wrote them, so a result grants no authority. The
coverage module checks every text, path, time, receipt and transfer and counts the deliveries.
"""
from __future__ import annotations

from collections.abc import Callable, Hashable, Iterable, Iterator, Mapping
import copy
import functools
import itertools
from pathlib import Path
import sys
from typing import Any, NamedTuple

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import obligation_coverage as coverage
import usage_telemetry_contract as contract

Json = dict[str, Any]
Digest = Callable[[str], str | None]
Deliveries = dict[str, Json | None]  # Null for an ID of different deliveries

SCHEMA_VERSION = 1
STRATEGIES = ("full", "targeted")
REQUIREMENT_KINDS = ("packet", "load", "direct_read")
# Every other role counts as an independent assessment, so a new or misspelled one opens nothing.
WORKING_ROLES = ("implementer", "orchestrator")
NO_ASSESSMENT = "none"
OPENING_ASSESSMENTS = (NO_ASSESSMENT, "blind", "independent")
# Closed lists. A new kind needs a change here with a test and never comes from the input.
FIRST_KINDS = ("fact", "version", "link", "open_question")
LATER_KINDS = ("conclusion", "hypothesis", "advice")
PACKET_PREFIX = "packet:"
ROOT_PREFIX = "root:"

_RECORD_FIELDS = {"schema_version", "kind", "project_id", "task_id", "record_id", "revision",
                  "boundary", "strategy", "scope", "assessment", "coverage", "required",
                  "receipts", "transfers", "discounts", "handoff", "lookup"}
_IDENTITY_FIELDS = ("project_id", "task_id", "record_id", "revision")
_PLACE_FIELDS = ("role", "phase", "attempt_id", "epoch")
_RECEIPT_ROW_FIELDS = {"receipt", "transfer_ids", "start", "end", "file_digest", "dependencies",
                       "rules"}
# Lists without a meaning in their order. The pages of a receipt are no such list.
_SET_PATHS = (("required",), ("receipts",), ("receipts", "dependencies"), ("receipts", "rules"),
              ("transfers",), ("discounts",), ("handoff", "items"))
_CHARGES = ("deliveries", "repeats", "transmitted_bytes")

_CURRENT, _MISSING, _STALE = "current", "missing", "stale"
_SOURCE_CHANGED = "source_changed"
_TRANSFER_CONFLICT = "transfer_conflict"  # Also the reason of the coverage module

# Values of a coverage input that this check does not use
_UNUSED = "unused"
_LAST_TIME = "9999-12-31T23:59:59Z"
_ANY_REFERENCE = {"path": f"{ROOT_PREFIX}{_UNUSED}", "heading": None, "digest": "0" * 64}


class _Finding(NamedTuple):
    """Why a reading does not count, with the state that it gives to a mandatory row."""

    state: str
    reason: str


class _Parts:
    """Collect all texts and pinned references, so that the coverage module checks them."""

    def __init__(self) -> None:
        self.texts: list[Any] = []
        self.references: list[Any] = []

    def text(self, *values: Any) -> None:
        self.texts += values

    def reference(self, value: Any, *, whole: bool = True) -> None:
        _fields(value, {"path", "heading", "digest"})
        _require(not whole or value["heading"] is None, "expected a reference to a whole file")
        self.references.append(_with_known_base(value))

    def observation(self, value: Any) -> Any:
        """Return the value of an observation, which is null only with a reason."""
        _fields(value, {"value", "reason"})
        _require((value["value"] is None) != (value["reason"] is None),
                 "a null value requires a reason and a known value forbids it")
        if value["value"] is None:
            self.text(value["reason"])
        return value["value"]


class _NoSources:
    """A reader for a coverage input that names no obligation and no workflow."""

    def section(self, path: str, heading: str | None) -> Json:
        return {"status": "unavailable", "digest": None, "start": None, "end": None}

    def range_digest(self, path: str, start: int, end: int) -> str | None:
        return None

    def loads(self, workflow: str, harness: str, features: Mapping[str, str]) -> list[Json]:
        return []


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


def _unique(values: Iterable[Hashable]) -> None:
    items = list(values)
    _require(len(set(items)) == len(items), "repeated identity")


def _with_known_base(item: Any) -> Any:
    """Return an item with a packet path in a form that the coverage module supports.

    Different paths stay different, because the first part after `root:` names the old base and
    the rest is unchanged. Therefore `root:` itself is mapped too. Any other base stays as it is,
    and the coverage module still refuses every malformed path.
    """
    path = item.get("path") if isinstance(item, dict) else None
    base, separator, relative = path.partition(":") if isinstance(path, str) else ("", "", "")
    if f"{base}{separator}" not in (PACKET_PREFIX, ROOT_PREFIX):
        return item
    return {**item, "path": f"{ROOT_PREFIX}{base}/{relative}"}


def _validate_required(row: Any, parts: _Parts) -> None:
    _fields(row, {"requirement_id", "kind", "source", "receipt_id"})
    parts.text(row["requirement_id"])
    _choice(row["kind"], REQUIREMENT_KINDS)
    parts.reference(row["source"])
    path = row["source"]["path"]
    _require(isinstance(path, str)
             and path.startswith(PACKET_PREFIX) == (row["kind"] == "packet"),
             "a packet and nothing else has a packet path")
    if row["receipt_id"] is not None:
        parts.text(row["receipt_id"])


def _validate_receipt_row(row: Any, parts: _Parts) -> Json:
    """Check the fields next to a receipt and return the receipt for the coverage module."""
    _fields(row, _RECEIPT_ROW_FIELDS)
    receipt = row["receipt"]
    _require(isinstance(receipt, dict), "expected a receipt")
    source = receipt.get("source")
    start, end = row["start"], row["end"]
    whole = isinstance(source, dict) and source.get("heading") is None
    # A section holds at least its heading, so only an empty file has an empty range.
    _require(type(start) is int and type(end) is int and start >= 0
             and (start < end or whole and end == 0), "expected a zero-based half-open byte range")
    parts.text(*_list(row["transfer_ids"]))
    parts.reference({**_ANY_REFERENCE, "digest": row["file_digest"]})
    for reference in (*_list(row["dependencies"]), *_list(row["rules"])):
        parts.reference(reference)
    return {**receipt, "source": _with_known_base(source)}


def _validate_discount(row: Any, parts: _Parts) -> None:
    _fields(row, {"transfer_id", "amount", "unit", "basis", "evidence"})
    parts.text(row["transfer_id"], row["unit"], row["basis"])
    contract.validate_decimal(row["amount"])
    parts.reference(row["evidence"])


def _validate_handoff(handoff: Any, parts: _Parts) -> None:
    """Check the form of a handoff. The module that creates an item checks its content."""
    _fields(handoff, {"sender", "reviewer", "items", "verdict"})
    parts.text(handoff["sender"], handoff["reviewer"])
    _require(handoff["sender"] != handoff["reviewer"], "a sender does not review its own work")
    for item in _list(handoff["items"]):
        _fields(item, {"item_id", "kind", "text", "source"})
        parts.text(item["item_id"], item["kind"], item["text"])
        if item["source"] is not None:
            parts.reference(item["source"], whole=False)
    if handoff["verdict"] is not None:
        _fields(handoff["verdict"], {"actor", "reference"})
        parts.text(handoff["verdict"]["actor"])
        parts.reference(handoff["verdict"]["reference"])


def _validate_lookup(lookup: Any, parts: _Parts) -> Any:
    """Return the reservation, whose form the coverage module checks."""
    _fields(lookup, {"purpose", "used", "reservation"})
    parts.text(lookup["purpose"])
    used = parts.observation(lookup["used"])
    _require(used is None or type(used) is bool, "expected true or false")
    return parts.observation(lookup["reservation"])


def _covered(validate: Callable[[Any], None], value: Any) -> None:
    """Let the coverage module check a value without repeating it in the message."""
    try:
        validate(value)
    except ValueError as error:
        raise ValueError("the coverage module does not support a value") from error


def _coverage_input(record: Json, receipts: list[Json], reservation: Any, parts: _Parts) -> Json:
    """Return an input of the coverage module that holds everything it has rules for.

    It names no obligation. Each text and reference is part of an unused waiver, so that its
    form is checked, and the receipts and transfers are those of the record.
    """
    scope = record["scope"]
    release = dict.fromkeys(("policy", "release", "model"), _UNUSED)
    waived = [*((text, _ANY_REFERENCE) for text in parts.texts),
              *((_UNUSED, reference) for reference in parts.references)]
    return {
        **{name: record[name] for name in _IDENTITY_FIELDS},
        "schema_version": coverage.SCHEMA_VERSION, "kind": "coverage_input",
        "cutoff": _LAST_TIME, "delivered_revision": {"value": None, "reason": _UNUSED},
        "action": {"action_id": _UNUSED, "boundary": record["boundary"], "role": scope["role"],
                   "phase": scope["phase"], "purpose": "ordinary", "authority": None,
                   "remaining_reservation": reservation},
        "scopes": [{**{name: scope[name] for name in _PLACE_FIELDS}, "actor": scope["caller"],
                    "workflow": _UNUSED, "harness": _UNUSED, "authorized_paths": [],
                    "pin": {**release, "sources": []}, "effective": {**release, "revoked": []}}],
        "features": {},
        "author": {"actor": _UNUSED, "shared_at": _LAST_TIME, "obligations": []},
        "review": None, "interfaces": [], "changes": [], "receipts": receipts,
        "transfer_observation": {"value": True, "reason": None},
        "transfers": [_with_known_base(item) for item in record["transfers"]],
        "evidence": [],
        "waivers": [{"waiver_id": str(number), "role": _UNUSED, "phase": scope["phase"],
                     "obligation_id": _UNUSED, "nonapplicability": text, "authority": reference}
                    for number, (text, reference) in enumerate(waived)],
        "measurements": {}}


def _validate(record: Any) -> Json:
    """Return the coverage input of a supported record, or raise ValueError."""
    contract.canonical_bytes(record)  # Refuses every type and key that JSON does not have
    _fields(record, _RECORD_FIELDS)
    _require(type(record["schema_version"]) is int
             and record["schema_version"] == SCHEMA_VERSION, "unsupported schema version")
    _choice(record["kind"], ("context_boundary",))
    _choice(record["boundary"], coverage.BOUNDARIES)
    _choice(record["strategy"], STRATEGIES)
    _fields(record["scope"], {"caller", *_PLACE_FIELDS})
    _choice(record["scope"]["phase"], coverage.PHASES)

    parts = _Parts()
    parts.text(record["assessment"])
    for row in _list(record["required"]):
        _validate_required(row, parts)
    receipts = [_validate_receipt_row(row, parts) for row in _list(record["receipts"])]
    _list(record["transfers"])
    for row in _list(record["discounts"]):
        _validate_discount(row, parts)
    if record["handoff"] is not None:
        _validate_handoff(record["handoff"], parts)
    reservation = (None if record["lookup"] is None
                   else _validate_lookup(record["lookup"], parts))
    finished = parts.observation(record["coverage"])
    if finished is not None:
        _covered(coverage.validate_coverage, finished)
    checked = _coverage_input(record, receipts, reservation, parts)
    _covered(coverage.validate_input, checked)

    _unique(row["requirement_id"] for row in record["required"])
    _unique((row["transfer_id"], row["unit"], row["basis"]) for row in record["discounts"])
    if record["handoff"] is not None:
        _unique(item["item_id"] for item in record["handoff"]["items"])
    return checked


# Receipts

def _instant(time: str) -> tuple[str, str]:
    """Return a sortable form of a time that is already checked."""
    return time[:19], time[20:-1].rstrip("0")


def _deliveries(transfers: list[Json], gaps: list[Json]) -> Deliveries:
    """Return the first record of each transfer, or null where the coverage module disagrees."""
    found: Deliveries = {}
    for transfer in sorted(transfers, key=lambda item: _instant(item["observed_at"])):
        found.setdefault(transfer["transfer_id"], transfer)
    return {**found, **{gap["subject"]: None for gap in gaps
                        if gap["reason"] == _TRANSFER_CONFLICT}}


def _belongs(page: Json, receipt: Json) -> bool:
    """Return whether a delivery went to the reader of a receipt before the receipt."""
    return (all(page[name] == receipt[name] for name in ("role", "attempt_id", "epoch"))
            and page["path"] == receipt["source"]["path"]
            and _instant(page["observed_at"]) <= _instant(receipt["observed_at"]))


def _covers(row: Json, pages: list[Json]) -> bool:
    """Return whether pages join to the exact bounds or one page holds the whole file."""
    source, first = row["receipt"]["source"], pages[0]
    exact = (first["start"], pages[-1]["end"]) == (row["start"], row["end"])
    if len(pages) > 1:
        return (exact and all(page["start"] < page["end"] for page in pages)
                and all(page["end"] == following["start"]
                        for page, following in itertools.pairwise(pages)))
    if first["start"] == 0 and first["digest"] == row["file_digest"]:
        return exact or source["heading"] is not None and row["end"] <= first["end"]
    return exact and first["digest"] == source["digest"]


def _pages_fit(row: Json, pages: list[Json | None]) -> bool:
    """Return whether the pages can be the reading. A disputed page is judged elsewhere."""
    receipt = row["receipt"]
    known = [page for page in pages if page is not None]
    return (receipt["transfer_id"] == row["transfer_ids"][-1]
            and (receipt["source"]["heading"] is not None or row["start"] == 0)
            and all(_belongs(page, receipt) for page in known)
            and (len(known) < len(pages) or _covers(row, known)))


def _receipt_checks(row: Json, scope: Json, deliveries: Deliveries,
                    live: Digest) -> Iterator[tuple[bool, str, str]]:
    """Yield whether a receipt fails, the state and the reason, in the fixed order.

    Each check may rely on the ones before it.
    """
    receipt, ids = row["receipt"], row["transfer_ids"]
    source = receipt["source"]
    yield receipt["role"] != scope["role"], _MISSING, "role_changed"
    yield receipt["attempt_id"] != scope["attempt_id"], _MISSING, "attempt_changed"
    yield receipt["epoch"] != scope["epoch"], _STALE, "epoch_changed"
    yield not ids or not deliveries.keys() >= set(ids), _MISSING, "transfer_missing"
    pages = [deliveries[name] for name in ids]
    yield not _pages_fit(row, pages), _MISSING, "transfer_mismatch"
    yield None in pages, _MISSING, _TRANSFER_CONFLICT
    present = live(source["path"])
    yield present is None, _MISSING, "source_missing"
    read = {row["file_digest"], *([source["digest"]] if source["heading"] is None else [])}
    yield read != {present}, _STALE, _SOURCE_CHANGED
    yield not _all_live(row["dependencies"], live), _STALE, "dependency_changed"
    yield not _all_live(row["rules"], live), _STALE, "rules_changed"


def _all_live(references: list[Json], live: Digest) -> bool:
    return all(live(item["path"]) == item["digest"] for item in references)


def _first(checks: Iterable[tuple[bool, str, str]]) -> _Finding | None:
    return next((_Finding(state, reason) for fails, state, reason in checks if fails), None)


# Mandatory reading

def _reading_checks(required: Json, row: Json, scope: Json) -> Iterator[tuple[bool, str, str]]:
    """Yield what an accepted receipt can lack as the reading of one whole file."""
    receipt, source = row["receipt"], required["source"]
    yield ((receipt["phase"], receipt["source"]["path"], receipt["source"]["heading"])
           != (scope["phase"], source["path"], None)), _MISSING, "receipt_mismatch"
    yield row["file_digest"] != source["digest"], _STALE, _SOURCE_CHANGED
    yield len(row["transfer_ids"]) > 1, _MISSING, "whole_file_unproven"


def _required_row(required: Json, scope: Json, receipts: Mapping[str, Json],
                  findings: Mapping[str, _Finding | None]) -> Json:
    name = required["receipt_id"]
    if name not in receipts:
        finding: _Finding | None = _Finding(_MISSING, "receipt_missing")
    else:
        finding = findings[name] or _first(_reading_checks(required, receipts[name], scope))
    return {"requirement_id": required["requirement_id"], "kind": required["kind"],
            "role": scope["role"], "phase": scope["phase"],
            "state": finding.state if finding else _CURRENT, "receipt_id": name,
            "reason": finding.reason if finding else None}


def _obligation_rows(finished: Json | None) -> list[Json]:
    return [{"requirement_id": row["obligation_id"], "kind": "obligation", "role": row["role"],
             "phase": row["phase"], "state": row["reading"], "receipt_id": row["receipt"],
             "reason": row["reason"]}
            for row in (finished["expected"] if finished else []) if row["reading"] != "pending"]


def _is_own_coverage(record: Json, finished: Json | None) -> bool:
    """Return whether a coverage record judged this action of this caller before it began."""
    if finished is None:
        return False
    scope, action = record["scope"], finished["action"]
    own = tuple(scope[name] for name in _PLACE_FIELDS)
    return (finished["check"] == "before"
            and all(finished[name] == record[name] for name in ("project_id", "task_id"))
            and (action["boundary"], action["role"], action["phase"])
            == (record["boundary"], scope["role"], scope["phase"])
            and any(tuple(row[name] for name in _PLACE_FIELDS) == own
                    for row in finished["scopes"]))


# Handoff and lookup

def _has_first_verdict(handoff: Json, live: Digest) -> bool:
    """Return whether the named reviewer saved a verdict whose file is unchanged."""
    verdict = handoff["verdict"]
    return (verdict is not None and verdict["actor"] == handoff["reviewer"]
            and _all_live([verdict["reference"]], live))


def _withholding(item: Json, opened: bool) -> str | None:
    """Return why the reviewer does not see an item, or null when it is shown."""
    if item["kind"] == "receipt":
        return "sender_receipt"
    if item["kind"] not in (*FIRST_KINDS, *LATER_KINDS):
        return "kind_unknown"
    if opened:
        return None
    if item["kind"] in LATER_KINDS:
        return "first_verdict_missing"
    return "fact_without_source" if item["kind"] == "fact" and item["source"] is None else None


def _split(handoff: Json, opened: bool) -> tuple[list[Json], list[Json]]:
    """Return what the reviewer sees and what only the coordinator learns.

    The view has an order of its own and no IDs, because a gap would hint at an item.
    """
    view, withheld = [], []
    for item in handoff["items"]:
        reason = _withholding(item, opened)
        if reason is None:
            view.append({name: item[name] for name in ("kind", "text", "source")})
        else:
            withheld.append({"item_id": item["item_id"], "reason": reason})
    return _sorted(view), _sorted(withheld)


def _optional_lookup(record: Json, *, blind: bool, complete: bool, own: bool) -> Json:
    """Admit the one lookup only when no reason speaks against it."""
    finished, lookup = record["coverage"]["value"], record["lookup"]
    used = lookup and lookup["used"]["value"]
    reservation = lookup and lookup["reservation"]["value"]
    checks = (
        ("blind_assessment", blind),
        ("mandatory_incomplete", not complete),
        ("coverage_unknown", finished is None),
        ("coverage_mismatch", finished is not None and not own),
        ("coverage_gaps", finished is not None and finished["decision"] != "complete"),
        ("lookup_used", used is True),
        ("lookup_unknown", used is None),
        ("reservation_exhausted", reservation is not None and not reservation.strip("0.")),
        ("reservation_unknown", lookup is not None and reservation is None))
    reasons = [reason for reason, applies in checks if applies]
    return {"allowed": not reasons, "reasons": reasons}


# Result

def _sorted(rows: Iterable[Json]) -> list[Json]:
    return sorted(rows, key=contract.canonical_bytes)


def _decide(record: Json, checked: Json, live: Digest) -> Json:
    scope, handoff, finished = record["scope"], record["handoff"], record["coverage"]["value"]
    summary = coverage.check_before(checked, _NoSources(), lambda condition, features: None)
    deliveries = _deliveries(record["transfers"], summary["gaps"])
    receipts = {row["receipt"]["receipt_id"]: row for row in record["receipts"]}
    findings = {name: _first(_receipt_checks(row, scope, deliveries, live))
                for name, row in receipts.items()}
    rejected = [{"receipt_id": name, "reason": finding.reason}
                for name, finding in findings.items() if finding is not None]

    mandatory = [*(_required_row(row, scope, receipts, findings) for row in record["required"]),
                 *_obligation_rows(finished)]
    own = _is_own_coverage(record, finished)
    complete = (own and finished["decision"] == "complete"
                and all(row["state"] == _CURRENT for row in mandatory))

    judged = handoff is not None and _has_first_verdict(handoff, live)
    view, withheld = (None, []) if handoff is None else _split(
        handoff, judged and record["assessment"] in OPENING_ASSESSMENTS)
    blind = (record["assessment"] != NO_ASSESSMENT or scope["role"] not in WORKING_ROLES
             or handoff is not None and not judged)
    return {
        "schema_version": SCHEMA_VERSION, "kind": "context_boundary_result",
        **{name: record[name] for name in (*_IDENTITY_FIELDS, "boundary", "scope")},
        "decision": "incomplete" if not complete else _STALE if rejected else _CURRENT,
        "mandatory": _sorted(mandatory), "mandatory_complete": complete,
        "accepted": sorted(name for name, finding in findings.items() if finding is None),
        "rejected": _sorted(rejected),
        "optional_lookup": _optional_lookup(record, blind=blind, complete=complete, own=own),
        "reviewer_view": view, "withheld": withheld,
        "charges": {name: summary["transfers"][name] for name in _CHARGES},
        "discounts": _sorted(row for row in record["discounts"]
                             if deliveries.get(row["transfer_id"]) is not None
                             and _all_live([row["evidence"]], live)),
        "protective_action_allowed": own and finished["protective_action_allowed"],
        "input_digest": contract.content_id(record, set_paths=_SET_PATHS)}


def check_boundary(record: Any, digest_of: Digest) -> Json:
    """Return the decision of one boundary, or raise ValueError for an unsupported record.

    `digest_of` gets a path with its base and returns the SHA-256 of the whole present file,
    or null when the file cannot be verified. The result shares no part with the record.
    """
    _require(callable(digest_of), "expected a function that returns a digest")
    try:
        checked = _validate(record)
        return _decide(copy.deepcopy(record), checked, functools.cache(digest_of))
    except RecursionError as error:
        raise ValueError("the record is nested too deeply") from error
