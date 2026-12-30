"""Keep one durable event for each verified finish, with leases and one result per version.

A private directory holds the events of one project. `registry.json` is the whole state, and
proofs and results are immutable files named by their digest. Each accepted change replaces
the registry file once, under one exclusive kernel lock, after the bytes that it names are
durable. A crash therefore leaves the complete old or the complete new registry.

Every operation answers with a status. A refused operation changes nothing. The first sight of
a clock that went back is stored with the next accepted change, and by a claim, a recovery or a
sweep that it suspends, so that a later normal time cannot hide it. A refusal by token, digest
or reopening stores no time.

The lock file gets one byte before the second change. A registry file that is missing beside
this mark was lost. Before the mark it held one change without a lease, which the evidence or
the next sweep gives again.
`ValueError` means malformed input, `Blocked` an unsafe directory, and `OSError` a failed
read or write. After an `OSError` the change may already be stored, so the caller looks again.
"""
from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
import copy
from datetime import datetime, timedelta
import errno
import fcntl
import hashlib
import os
from pathlib import Path
import secrets
import stat
import sys
from typing import Any

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import delivery_closure
from delivery_locks import Blocked, check_directory, open_private
from delivery_state import replace_durably, sync_directory
import retro_delivery_report as delivery_report
import usage_telemetry_contract as contract

Json = dict[str, Any]
Action = Callable[[Json, datetime], Json]

REGISTRY_LIMIT = 32 * 1024 * 1024
FILE_LIMIT = 16 * 1024 * 1024
TEXT_LIMIT = 4096

_REGISTRY, _PROOFS, _RESULTS = "registry.json", "proofs", "results"
_FACTS = frozenset({"closure", "command_attempt", "stage_receipt", "terminal_report",
                    "abandonment", "correction"})
_ROLES = frozenset({"response", "delivery_record", "journal", "state", "archive_manifest"})
_DELIVERY = frozenset({"not_managed", "provisional", "complete", "abandoned"})
_PARENT = frozenset({"open", "closed"})
_PROOF_FIELDS = {"schema_version", "kind", "project_id", "task_id", "mode", "spec_path",
                 "task_path", "finish", "facts", "delivery", "parent_run", "corrections",
                 "evidence"}
_CORRECTION_FIELDS = {"correction_id", "decision", "finish_revision", "authority",
                      "evidence_digest", "recorded_at"}
_REGISTRY_LISTS = ("events", "reconciliation", "triage", "links", "cursors")
_EVENT_FIELDS = {"event_id", "project_id", "task_id", "generation", "versions", "effects"}
_VERSION_FIELDS = {"version", "state", "proof_digest", "finish_revision", "closure_id", "facts",
                   "mode", "spec_path", "delivery_status", "parent_status", "cost_status",
                   "registered_at", "lease", "result_digest"}
_EFFECT_FIELDS = {"effect_id", "version", "started_at", "settled_at", "evidence_digest"}
_LINK_FIELDS = {"project_id", "result_id", "task_id", "finish_revision"}
_ITEM_FIELDS = {"event_id", "generation", "version", "reason", "proof_digest",
                "finish_revision", "recorded_at"}


class _Refusal(Exception):
    """End an operation before it changes anything."""

    def __init__(self, status: str, file: str | None = None) -> None:
        super().__init__(status)
        self.answer = _answer(status) if file is None else _answer(status, file=file)


def _answer(status: str, event: Json | None = None, **fields: Any) -> Json:
    """Name the outcome and, for an event, its latest version."""
    return {"status": status, "event_id": event["event_id"] if event else None,
            "generation": event["generation"] if event else None,
            "version": event["versions"][-1]["version"] if event else None, **fields}


# Values

def _require(condition: bool) -> None:
    if not condition:
        raise ValueError("invalid input")


def _instant(value: Any) -> datetime:
    contract._timestamp(value)
    return datetime.fromisoformat(value[:-1] + "+00:00")


def _stamp(value: datetime) -> str:
    return value.isoformat().replace("+00:00", "Z")


def _require_text(value: Any) -> None:
    _require(isinstance(value, str) and 0 < len(value) <= TEXT_LIMIT)


def _require_positive(value: Any) -> None:
    _require(type(value) is int and value > 0)


def _items(value: Any, fields: set[str]) -> list[Json]:
    _require(isinstance(value, list))
    for item in value:
        contract._fields(item, fields)
    return value


def _fact_set(value: Any) -> set[tuple[str, str]]:
    for item in _items(value, {"kind", "digest"}):
        contract._choice(item["kind"], _FACTS)
        contract._hash(item["digest"])
    facts = {(item["kind"], item["digest"]) for item in value}
    _require(len(facts) == len(value))
    return facts


# Closure proofs

def _validate_proof(proof: Any) -> None:
    """Check the shape. Who owns the project and the task is a statement of the caller."""
    contract._fields(proof, _PROOF_FIELDS)
    contract._version(proof["schema_version"])
    contract._choice(proof["kind"], frozenset({"closure_proof"}))
    contract._choice(proof["mode"], frozenset({"standalone", "managed"}))
    for field in ("project_id", "task_id", "spec_path", "task_path"):
        _require_text(proof[field])
    _require(not os.path.isabs(proof["spec_path"]) and not os.path.isabs(proof["task_path"]))
    _validate_finish(proof["finish"], proof["facts"])
    _validate_status(proof["delivery"], _DELIVERY)
    _validate_status(proof["parent_run"], _PARENT, is_optional=True)
    for item in _items(proof["corrections"], _CORRECTION_FIELDS):
        contract._choice(item["decision"], frozenset({"defect", "reopened"}))
        _require_text(item["correction_id"])
        _require_text(item["authority"])
        contract._hash(item["finish_revision"])
        contract._hash(item["evidence_digest"])
        _instant(item["recorded_at"])
    for item in _items(proof["evidence"], {"role", "digest", "path"}):
        contract._choice(item["role"], _ROLES)
        contract._hash(item["digest"])
        _require_text(item["path"])
        _require(os.path.isabs(item["path"]))


def _validate_finish(finish: Any, facts: Any) -> None:
    contract._fields(finish, {"closure_id", "created_at", "revision", "source_digest"})
    for field in ("closure_id", "revision", "source_digest"):
        contract._hash(finish[field])
    _instant(finish["created_at"])
    closures = [digest for kind, digest in _fact_set(facts) if kind == "closure"]
    _require(closures == [finish["closure_id"]])


def _validate_status(value: Any, choices: frozenset[str], *, is_optional: bool = False) -> None:
    contract._fields(value, {"status", "reason"})
    if value["status"] is not None or not is_optional:
        contract._choice(value["status"], choices)
    if value["reason"] is not None:
        _require_text(value["reason"])


def _is_reopened(proof: Json, event: Json, created: datetime) -> bool:
    """Tell whether a proof reopens a finish of its event before another closure was created."""
    finishes = {version["finish_revision"] for version in event["versions"]}
    return any(item["decision"] == "reopened" and item["finish_revision"] in finishes
               and _instant(item["recorded_at"]) < created for item in proof["corrections"])


# Registry format

def _empty_registry() -> Json:
    return {"schema_version": 1, "kind": "event_registry", "revision": 0, "project_id": None,
            "last_time": None, "clock": "ok", **{name: [] for name in _REGISTRY_LISTS}}


def _event_id(project_id: str, task_id: str, generation: int) -> str:
    return contract.content_id({"project_id": project_id, "task_id": task_id,
                                "generation": generation})


def _observation(proof: Json, digest: str) -> Json:
    """Return the fields of a version that repeat its proof."""
    return {"proof_digest": digest, "finish_revision": proof["finish"]["revision"],
            "closure_id": proof["finish"]["closure_id"], "facts": proof["facts"],
            "mode": proof["mode"], "spec_path": proof["spec_path"],
            "delivery_status": proof["delivery"]["status"],
            "parent_status": proof["parent_run"]["status"], "cost_status": "provisional"}


def _append_version(event: Json, proof: Json, digest: str, now: datetime) -> None:
    event["versions"].append({
        "version": len(event["versions"]) + 1, "state": "pending", **_observation(proof, digest),
        "registered_at": _stamp(now), "lease": None, "result_digest": None})


def _validate_registry(document: Json) -> None:
    contract._fields(document, set(_empty_registry()))
    contract._choice(document["kind"], frozenset({"event_registry"}))
    contract._choice(document["clock"], frozenset({"ok", "uncertain"}))
    _require_positive(document["revision"])
    _require_text(document["project_id"])
    _instant(document["last_time"])
    _require(all(isinstance(document[name], list) for name in _REGISTRY_LISTS))
    generations: dict[str, list[int]] = {}
    for event in _items(document["events"], _EVENT_FIELDS):
        _validate_event(event, document["project_id"])
        generations.setdefault(event["task_id"], []).append(event["generation"])
    _require(all(sorted(found) == list(range(1, len(found) + 1))
                 for found in generations.values()))
    versions = {event["event_id"]: len(event["versions"]) for event in document["events"]}
    for item in _items(document["reconciliation"], _ITEM_FIELDS):
        contract._choice(item["reason"], frozenset({"finish_changed", "facts_incomparable"}))
        for field in ("event_id", "proof_digest", "finish_revision"):
            contract._hash(item[field])
        _require_positive(item["generation"])
        _require_positive(item["version"])
        _require(item["version"] <= versions.get(item["event_id"], 0))
        _instant(item["recorded_at"])
    _validate_triage(document)


def _validate_event(event: Json, project_id: str) -> None:
    _require_text(event["task_id"])
    _require_positive(event["generation"])
    _require(event["project_id"] == project_id and event["event_id"] == _event_id(
        project_id, event["task_id"], event["generation"]))
    versions = _items(event["versions"], _VERSION_FIELDS)
    _require(bool(versions))
    for number, version in enumerate(versions, 1):
        _require_positive(version["version"])
        _require(version["version"] == number
                 and version["closure_id"] == versions[0]["closure_id"]
                 and (version["state"] == "superseded") == (number < len(versions)))
        _validate_version(version)
    effects = _items(event["effects"], _EFFECT_FIELDS)
    for effect in effects:
        _validate_effect(effect, len(versions))
    _require(len({effect["effect_id"] for effect in effects}) == len(effects))


def _validate_version(version: Json) -> None:
    state, lease, result = version["state"], version["lease"], version["result_digest"]
    contract._choice(state, frozenset({"pending", "leased", "done", "superseded"}))
    contract._hash(version["proof_digest"])
    _instant(version["registered_at"])
    if lease is not None:
        contract._fields(lease, {"token", "claimed_at", "expires_at"})
        _require_text(lease["token"])
        _require(_instant(lease["claimed_at"]) < _instant(lease["expires_at"]))
    if result is not None:
        contract._hash(result)
    # A result needs a lease. A replaced version keeps whatever it had.
    _require(result is None or lease is not None)
    _require(state != "pending" or lease is None)
    _require(state != "leased" or lease is not None)
    _require(state != "done" or result is not None)


def _validate_effect(effect: Json, versions: int) -> None:
    _require_text(effect["effect_id"])
    _require_positive(effect["version"])
    _require(effect["version"] <= versions)
    _instant(effect["started_at"])
    _require((effect["settled_at"] is None) == (effect["evidence_digest"] is None))
    if effect["settled_at"] is not None:
        _instant(effect["settled_at"])
        contract._hash(effect["evidence_digest"])


def _validate_triage(document: Json) -> None:
    """Check what the sweep returned earlier.

    A review is a provisional finding and a cursor the progress over received signals. A link is
    derived from a registered finish. None of them is evidence, and gaps are never stored.
    """
    checks, project = delivery_closure._sweep_checks(), document["project_id"]
    reviews = [checks["review"](row)["key"] for row in document["triage"]]
    cursors = [checks["cursor"](row) for row in document["cursors"]]
    links = _items(document["links"], _LINK_FIELDS)
    finishes = {(event["task_id"], version["finish_revision"])
                for event in document["events"] for version in event["versions"]}
    for link in links:
        contract._identifier(link["result_id"])
        _require((link["task_id"], link["finish_revision"]) in finishes)
    _require(all(row["project_id"] == project for row in [*reviews, *cursors, *links]))
    streams = [{**row, "last_sequence": None} for row in cursors]
    for rows in (reviews, streams, links):
        _require(len({contract.content_id(row) for row in rows}) == len(rows))


# Rules for events

def _find_event(document: Json, event_id: str) -> Json | None:
    return next((event for event in document["events"] if event["event_id"] == event_id), None)


def _find_effect(event: Json | None, effect_id: str) -> Json | None:
    effects = event["effects"] if event else []
    return next((effect for effect in effects if effect["effect_id"] == effect_id), None)


def _has_unsettled_effect(event: Json) -> bool:
    return any(effect["settled_at"] is None for effect in event["effects"])


def _is_expired(version: Json, now: datetime) -> bool:
    return now >= _instant(version["lease"]["expires_at"])


def _limit_lease(lease: Json, now: datetime) -> None:
    """Let a lease last at most its original duration after the confirmed time."""
    claimed, expires = _instant(lease["claimed_at"]), _instant(lease["expires_at"])
    if now < claimed:
        lease.update(claimed_at=_stamp(now), expires_at=_stamp(now + (expires - claimed)))


def _recover_version(event: Json) -> bool:
    """End an expired lease. Return False when an unsettled effect holds it."""
    current = event["versions"][-1]
    if current["result_digest"] is not None:
        current["state"] = "done"
    elif _has_unsettled_effect(event):
        return False
    else:
        current.update(state="pending", lease=None)
    return True


class _Token:
    """The claim of a caller to hold the lease of one version."""

    def __init__(self, event_id: Any, version: Any, token: Any) -> None:
        contract._hash(event_id)
        _require_positive(version)
        _require_text(token)
        self.event_id, self.version, self.token = event_id, version, token

    def find(self, document: Json, now: datetime, *, is_done_accepted: bool = False) -> Json:
        """Return the event whose latest version this token holds, or refuse."""
        event = _find_event(document, self.event_id)
        if event is not None:
            current = event["versions"][-1]
            # An earlier time must not revive a lease that had already expired.
            latest = max(now, _instant(document["last_time"]))
            if (current["version"] == self.version and current["lease"] is not None
                    and current["lease"]["token"] == self.token
                    and (current["state"] == "leased" and not _is_expired(current, latest)
                         or current["state"] == "done" and is_done_accepted)):
                return event
        raise _Refusal("stale_token")


class Registry:
    """The events of one project in one private directory. The caller passes the time.

    The guard runs before the first write of an operation and again before each file that it
    stores, and its exception prevents the write. With a project ID every operation refuses the
    registry of another project.
    """

    def __init__(self, directory: str | os.PathLike[str], *, project_id: str | None = None,
                 token_source: Callable[[], str] = lambda: secrets.token_hex(32),
                 guard: Callable[[], None] = lambda: None) -> None:
        self.directory = Path(directory)
        self.project_id, self._token_source, self._guard = project_id, token_source, guard
        self._check_place()

    def snapshot(self) -> Json:
        """Return the verified registry, which contains the tokens of open leases."""
        self._check_place()
        try:
            return _answer("unchanged", registry=self._load())
        except _Refusal as refusal:
            return refusal.answer

    def proof(self, digest: str) -> Json:
        """Return a stored proof that the registry names, or raise OSError without it."""
        try:
            proof = self._load_proof(digest)
        except _Refusal:
            raise OSError(errno.EIO, "a stored proof is missing or damaged") from None
        if self.project_id not in (None, proof["project_id"]):
            raise OSError(errno.EPERM, "the registry belongs to another project")
        return proof

    # Registration

    def register(self, proof: Json, now: str) -> Json:
        """Create an event, extend it, or keep it when the proof adds no verified fact."""
        _validate_proof(proof)
        proof = copy.deepcopy(proof)

        def action(document: Json, instant: datetime) -> Json:
            _require(document["project_id"] in (None, proof["project_id"]))
            document["project_id"] = proof["project_id"]
            family = sorted((event for event in document["events"]
                             if event["task_id"] == proof["task_id"]),
                            key=lambda event: event["generation"])
            for event in family:
                if event["versions"][-1]["closure_id"] == proof["finish"]["closure_id"]:
                    return self._extend(document, event, proof, instant)
            return self._create(document, family, proof, instant)

        return self._change(now, action)

    def _create(self, document: Json, family: list[Json], proof: Json, now: datetime) -> Json:
        if family:
            latest = self._load_proof(family[-1]["versions"][-1]["proof_digest"])
            if not _is_reopened(latest, family[-1], _instant(proof["finish"]["created_at"])):
                raise _Refusal("reopening_unproven")
        generation = len(family) + 1
        event = {"event_id": _event_id(proof["project_id"], proof["task_id"], generation),
                 "project_id": proof["project_id"], "task_id": proof["task_id"],
                 "generation": generation, "versions": [], "effects": []}
        _append_version(event, proof, self._store_proof(proof), now)
        document["events"].append(event)
        return _answer("created", event)

    def _extend(self, document: Json, event: Json, proof: Json, now: datetime) -> Json:
        """Order proofs by inclusion of their facts, never by their time of arrival."""
        current = event["versions"][-1]
        known, offered = _fact_set(current["facts"]), _fact_set(proof["facts"])
        revision = proof["finish"]["revision"]
        if offered < known or offered == known and revision == current["finish_revision"]:
            return _answer("unchanged", event)
        if offered > known:
            digest = self._store_proof(proof)
            current["state"] = "superseded"
            _append_version(event, proof, digest, now)
            return _answer("superseded", event)
        reason = "finish_changed" if offered == known else "facts_incomparable"
        key = {"event_id": event["event_id"], "generation": event["generation"],
               "version": current["version"], "reason": reason, "finish_revision": revision}
        # Each checkout gives the same contradiction a proof with other paths.
        if not any(key.items() <= item.items()
                   and _fact_set(self._load_proof(item["proof_digest"])["facts"]) == offered
                   for item in document["reconciliation"]):
            document["reconciliation"].append({
                **key, "proof_digest": self._store_proof(proof), "recorded_at": _stamp(now)})
        return _answer("reconciliation_required", event, reason=reason)

    # Leases and results

    def claim(self, event_id: str, version: int, now: str, lease_seconds: int) -> Json:
        """Lease the pending version under a fresh token."""
        contract._hash(event_id)
        _require_positive(version)
        _require_positive(lease_seconds)
        try:
            expires = _instant(now) + timedelta(seconds=lease_seconds)
        except OverflowError:
            raise ValueError("invalid lease duration") from None

        def action(document: Json, instant: datetime) -> Json:
            if document["clock"] == "uncertain":
                return _answer("clock_uncertain")
            event = _find_event(document, event_id)
            current = event["versions"][-1] if event else {}
            if (current.get("version"), current.get("state")) != (version, "pending"):
                raise _Refusal("not_pending")
            if _has_unsettled_effect(event):
                raise _Refusal("effects_outstanding")
            lease = {"token": self._token_source(), "claimed_at": _stamp(instant),
                     "expires_at": _stamp(expires)}
            current.update(state="leased", lease=lease)
            return _answer("leased", event, **lease)

        return self._change(now, action)

    def save_result(self, event_id: str, version: int, token: str, data: bytes,
                    now: str) -> Json:
        """Store the exact bytes of the only result that this version accepts."""
        holder = _Token(event_id, version, token)
        _require(isinstance(data, bytes) and 0 < len(data) <= FILE_LIMIT)
        digest = hashlib.sha256(data).hexdigest()

        def action(document: Json, instant: datetime) -> Json:
            event = holder.find(document, instant)
            current = event["versions"][-1]
            if current["result_digest"] is None:
                self._store(_RESULTS, digest, data)
                current["result_digest"] = digest
            elif current["result_digest"] != digest:
                raise _Refusal("digest_mismatch")
            return _answer("saved", event, result_digest=digest)

        return self._change(now, action)

    def acknowledge(self, event_id: str, version: int, token: str, result_digest: str,
                    now: str) -> Json:
        """Close the version whose stored result has this digest."""
        holder = _Token(event_id, version, token)
        contract._hash(result_digest)

        def action(document: Json, instant: datetime) -> Json:
            event = holder.find(document, instant, is_done_accepted=True)
            if event["versions"][-1]["result_digest"] != result_digest:
                raise _Refusal("digest_mismatch")
            event["versions"][-1]["state"] = "done"
            return _answer("acknowledged", event, result_digest=result_digest)

        return self._change(now, action)

    # Effects

    def start_effect(self, event_id: str, version: int, token: str, effect_id: str,
                     now: str) -> Json:
        """Record an effect before it happens. Only the answer `saved` permits it."""
        holder = _Token(event_id, version, token)
        _require_text(effect_id)

        def action(document: Json, instant: datetime) -> Json:
            event = holder.find(document, instant)
            effect = _find_effect(event, effect_id)
            if effect is None:
                event["effects"].append({
                    "effect_id": effect_id, "version": version, "started_at": _stamp(instant),
                    "settled_at": None, "evidence_digest": None})
                return _answer("saved", event)
            if effect["settled_at"] is None:
                raise _Refusal("effects_outstanding")
            return _answer("unchanged", event)

        return self._change(now, action)

    def settle_effect(self, event_id: str, effect_id: str, evidence_digest: str,
                      now: str) -> Json:
        """Close an effect with evidence, also after its lease has expired."""
        contract._hash(event_id)
        _require_text(effect_id)
        contract._hash(evidence_digest)

        def action(document: Json, instant: datetime) -> Json:
            event = _find_event(document, event_id)
            effect = _find_effect(event, effect_id)
            if effect is None:
                raise _Refusal("not_pending")
            if effect["settled_at"] is None:
                effect.update(settled_at=_stamp(instant), evidence_digest=evidence_digest)
            elif effect["evidence_digest"] != evidence_digest:
                raise _Refusal("digest_mismatch")
            return _answer("settled", event)

        return self._change(now, action)

    # Recovery

    def recover(self, now: str) -> Json:
        """End every expired lease and list the events that an unsettled effect holds."""
        def action(document: Json, instant: datetime) -> Json:
            if document["clock"] == "uncertain":
                return _answer("clock_uncertain")
            recovered, held = [], []
            for event in document["events"]:
                current = event["versions"][-1]
                if current["state"] != "leased" or not _is_expired(current, instant):
                    continue
                if _recover_version(event):
                    recovered.append({
                        "event_id": event["event_id"], "generation": event["generation"],
                        **{name: current[name] for name in ("version", "state", "result_digest")}})
                else:
                    held.append(event["event_id"])
            status = "recovered" if recovered else "effects_outstanding" if held else "unchanged"
            return _answer(status, events=recovered, held=held)

        return self._change(now, action)

    def confirm_clock(self, now: str, expected_revision: int) -> Json:
        """Accept a time that went back, as the owner saw it at the expected revision."""
        _require(type(expected_revision) is int and expected_revision >= 0)

        def action(document: Json, instant: datetime) -> Json:
            if document["clock"] == "ok":
                return _answer("unchanged")
            if document["revision"] != expected_revision:
                raise _Refusal("clock_uncertain")
            for event in document["events"]:
                if event["versions"][-1]["state"] == "leased":
                    _limit_lease(event["versions"][-1]["lease"], instant)
            document.update(clock="ok", last_time=_stamp(instant))
            return _answer("settled")

        return self._change(now, action)

    # Triage

    def sweep(self, project_id: str, roster: list[Json], signals: list[Json],
              watermarks: list[Json], now: str, deadline_seconds: int) -> Json:
        """Store new reviews with the next cursors and links in one replacement.

        The answer has every field of the sweep. An uncertain clock stores no finding, because an
        interruption is a statement about time.
        """
        def action(document: Json, _: datetime) -> Json:
            found = self._swept(document, project_id, roster, signals, watermarks, now,
                                deadline_seconds)
            if document["clock"] == "uncertain":
                return _answer("clock_uncertain", **found)
            following = {"triage": [*document["triage"], *found["reviews"]],
                         "cursors": found["cursors"], "links": found["links"]}
            if following.items() <= document.items():
                return _answer("unchanged", **found)
            document.update(following, project_id=project_id)
            return _answer("saved", **found)

        return self._change(now, action)

    def preview(self, project_id: str, roster: list[Json], signals: list[Json],
                watermarks: list[Json], now: str, deadline_seconds: int) -> Json:
        """Return what a sweep would find, without a lock and without a change."""
        self._check_place()
        try:
            return _answer("unchanged", **self._swept(self._load(), project_id, roster, signals,
                                                      watermarks, now, deadline_seconds))
        except _Refusal as refusal:
            return refusal.answer

    def _swept(self, document: Json, project_id: str, *inputs: Any) -> Json:
        """Sweep against the proof of the latest version of each event."""
        _require(document["project_id"] in (None, project_id))
        roster, signals, watermarks, now, deadline_seconds = inputs
        closures = [self._load_proof(event["versions"][-1]["proof_digest"])
                    for event in document["events"]]
        return delivery_closure.sweep_assignments(
            roster, signals, watermarks, closures, document["cursors"], document["triage"], now,
            deadline_seconds)

    # Files

    def _change(self, now: str, action: Action) -> Json:
        """Run an action under the lock and replace the registry once if it changed."""
        instant = _instant(now)
        self._check_place()
        self._guard()
        try:
            with self._lock() as lock:
                stored = self._load()
                document = copy.deepcopy(stored)
                last = document["last_time"]
                if last is not None and instant < _instant(last):
                    document["clock"] = "uncertain"
                answer = action(document, instant)
                if document != stored:
                    self._guard()
                    if stored["revision"] and not self._is_marked():
                        os.write(lock, b"\n")
                        os.fsync(lock)
                    self._replace(document, instant)
                return answer
        except _Refusal as refusal:
            return refusal.answer

    def _replace(self, document: Json, now: datetime) -> None:
        """Commit a changed registry. Its last time is the highest accepted one."""
        last = document["last_time"]
        if last is None or now > _instant(last):
            document["last_time"] = _stamp(now)
        document["revision"] += 1
        data = contract.canonical_bytes(document) + b"\n"
        if len(data) > REGISTRY_LIMIT:
            raise OSError(errno.EFBIG, "event registry exceeds its size limit")
        replace_durably(self.directory / _REGISTRY, data)

    def _check_place(self) -> None:
        """Require a private directory outside every log store, checkout and Git directory."""
        _require(self.directory.is_absolute())
        check_directory(self.directory, "event registry directory")
        path = str(self.directory)
        if stat.S_IMODE(self.directory.lstat().st_mode) != 0o700:
            raise Blocked("event registry directory needs mode 0700")
        if delivery_report._is_in_store(path, delivery_report._shared_stores()):
            raise Blocked("event registry directory is inside a log store")
        for place in map(Path, delivery_report._physical_places(path)):
            if os.path.lexists(place / ".git") or all(
                    os.path.lexists(place / name) for name in ("HEAD", "objects", "refs")):
                raise Blocked("event registry directory is inside a Git repository")

    @contextmanager
    def _lock(self) -> Iterator[int]:
        descriptor = open_private(self.directory / "lock", os.O_CREAT | os.O_RDWR,
                                  "event registry lock")
        try:
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise _Refusal("busy") from None
            yield descriptor
        finally:
            os.close(descriptor)

    def _is_marked(self) -> bool:
        """Tell whether the registry was changed more than once."""
        try:
            return (self.directory / "lock").lstat().st_size > 0
        except FileNotFoundError:
            return False

    def _load(self) -> Json:
        """Read the registry and verify every file that it names."""
        # The mark comes first, because a reader without the lock can see the first two changes.
        is_marked = self._is_marked()
        data = self._read(_REGISTRY, REGISTRY_LIMIT)
        if data is None:
            results = self.directory / _RESULTS
            # A result is stored only for a registered event, so a registry was lost here.
            if is_marked or os.path.lexists(results) and any(results.iterdir()):
                raise _Refusal("registry_damaged", _REGISTRY)
            return _empty_registry()
        try:
            document = contract.parse_json(data)
            contract._bounded_tree(document)
            _require(isinstance(document, dict) and type(document.get("schema_version")) is int)
            if document["schema_version"] != 1:
                raise _Refusal("unsupported_version", _REGISTRY)
            _validate_registry(document)
        except (ValueError, RecursionError):
            raise _Refusal("registry_damaged", _REGISTRY) from None
        if self.project_id not in (None, document["project_id"]):
            raise _Refusal("registry_unmapped")
        self._check_references(document)
        return document

    def _check_references(self, document: Json) -> None:
        for event in document["events"]:
            for version in event["versions"]:
                proof = self._load_proof(version["proof_digest"])
                expected = _observation(proof, version["proof_digest"])
                if (proof["project_id"] != event["project_id"]
                        or proof["task_id"] != event["task_id"]
                        or not expected.items() <= version.items()):
                    raise _Refusal("registry_damaged", _REGISTRY)
                if version["result_digest"] is not None:
                    self._read_named(_RESULTS, version["result_digest"])
        for item in document["reconciliation"]:
            self._load_proof(item["proof_digest"])

    def _load_proof(self, digest: str) -> Json:
        try:
            proof = contract.parse_json(self._read_named(_PROOFS, digest))
            _validate_proof(proof)
        except (ValueError, RecursionError):
            raise _Refusal("registry_damaged", f"{_PROOFS}/{digest}") from None
        return proof

    def _read_named(self, folder: str, digest: str) -> bytes:
        name = f"{folder}/{digest}"
        data = self._read(name, FILE_LIMIT)
        if data is None or hashlib.sha256(data).hexdigest() != digest:
            raise _Refusal("registry_damaged", name)
        return data

    def _read(self, name: str, limit: int, *, is_kept: bool = False) -> bytes | None:
        """Read a private file, or return None without one. Make it durable if it is kept."""
        path = self.directory / name
        try:
            if path.parent != self.directory:
                check_directory(path.parent, "event registry folder")
            descriptor = open_private(path, os.O_RDONLY, "event registry file")
        except FileNotFoundError:
            return None
        except Blocked:
            raise _Refusal("registry_damaged", name) from None
        except OSError as error:
            if error.errno == errno.ELOOP:
                raise _Refusal("registry_damaged", name) from None
            raise
        with os.fdopen(descriptor, "rb") as stream:
            data = stream.read(limit + 1)
            if len(data) > limit:
                raise _Refusal("registry_damaged", name)
            if is_kept:
                os.fsync(stream.fileno())
        return data

    def _store_proof(self, proof: Json) -> str:
        data = contract.canonical_bytes(proof)
        _require(len(data) <= FILE_LIMIT)
        digest = hashlib.sha256(data).hexdigest()
        self._store(_PROOFS, digest, data)
        return digest

    def _store(self, folder: str, digest: str, data: bytes) -> None:
        """Make bytes durable under their digest before the registry can name them.

        An earlier writer may have stopped between any two steps, so a file and its
        directories are synchronized again even when equal bytes are already there.
        """
        self._guard()
        path = self.directory / folder
        path.mkdir(mode=0o700, exist_ok=True)
        saved = self._read(f"{folder}/{digest}", FILE_LIMIT, is_kept=True)
        if saved is None:
            directory = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                delivery_report._install_new(directory, digest, data, self._check_place)
            finally:
                os.close(directory)
        elif saved != data:
            raise _Refusal("digest_mismatch", f"{folder}/{digest}")
        sync_directory(path)
        sync_directory(self.directory)
